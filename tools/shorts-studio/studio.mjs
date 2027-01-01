#!/usr/bin/env node
/**
 * Shorts Studio: one episode JSON in, one finished 1080x1920 narrated Short out.
 *
 *   NODE_USE_ENV_PROXY=1 node tools/shorts-studio/studio.mjs <episode.json> --work <dir> --out <final.mp4>
 *        [--stills 0,5,12.5]   draw only these seconds as PNG-quality JPGs into <work>/stills and stop
 *        [--fps 30] [--jobs 4]
 *
 * Steps (each cached in --work, delete the file to redo it):
 *   1. vo.mp3        one narration take of all lines (scripts/tts-openai.mjs, with its transcript check)
 *   2. words.json    word times (whisper-1); script words are aligned to them, so captions use OUR spelling
 *   3. clips/        Pexels videos named by id (Pexels License); credits.json lists page URL and author
 *   4. frames        stage.html draws every frame in headless Chromium: footage, same-scale map race, bridge, captions
 *   5. final.mp4     frames + narration + music bed + arrival chimes, loudness -14 LUFS
 *
 * Cue references in an episode: "line", "line.end", "line:word", "end", each with +/- seconds.
 * Needs: ffmpeg, Playwright + Chromium, OPENAI_API_KEY, PEXELS_API_KEY; run `npm install` in this folder once.
 */
import { readFile, writeFile, mkdir, readdir, rename, rm } from 'node:fs/promises';
import { existsSync, createReadStream } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { spawn, spawnSync } from 'node:child_process';
import { availableParallelism } from 'node:os';
import { dirname, join, resolve, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { alignWords, resolveCue } from './timeline.mjs';

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = resolve(HERE, '../..');
const argv = process.argv.slice(2), opt = (k, d) => { const i = argv.indexOf(`--${k}`); return i < 0 ? d : argv[i + 1]; };
if (!argv[0] || argv[0].startsWith('--') || !opt('work')) { console.error('usage: studio.mjs <episode.json> --work <dir> --out <final.mp4> [--stills 0,5]'); process.exit(1); }
const WORK = resolve(opt('work')), FPS = Number(opt('fps', 30)), JOBS = Number(opt('jobs', Math.min(6, availableParallelism())));
const ep = JSON.parse(await readFile(argv[0], 'utf8'));
await mkdir(join(WORK, 'clips'), { recursive: true });
const run = (cmd, args, o = {}) => { const r = spawnSync(cmd, args, { encoding: 'utf8', maxBuffer: 1 << 28, ...o }); if (r.status !== 0) throw new Error(`${cmd} failed: ${(r.stderr || '').slice(-1500)}`); return r; };
const durationOf = (f) => Number(run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).stdout);

/* 1. narration */
const vo = join(WORK, 'vo.mp3');
if (!existsSync(vo)) {
  await writeFile(join(WORK, 'voiceover.txt'), ep.lines.map((l) => l.say).join('\n\n') + '\n');
  const r = run('node', [join(ROOT, 'scripts/tts-openai.mjs'), '--text-file', join(WORK, 'voiceover.txt'), '--out', vo, '--voice', ep.voice.voice, '--instructions', ep.voice.instructions, '--pause-ms', String(ep.voice.pauseMs ?? 260), '--lufs', '-16'], { cwd: ROOT });
  if (ep.voice.tempo) { // pitch-preserving speed-up; gpt-4o-mini-tts ignores its own speed setting
    const raw = join(WORK, 'vo-raw.mp3'); await rename(vo, raw); await rm(join(WORK, 'words.json'), { force: true });
    run('ffmpeg', ['-y', '-v', 'error', '-i', raw, '-af', `atempo=${ep.voice.tempo}`, '-b:a', '192k', vo]);
  }
  console.log(r.stdout.trim().split('\n').slice(-2).join('\n'), r.stderr.split('\n').filter((l) => /WER|QA/.test(l)).join('\n'));
}
const voDur = durationOf(vo), duration = voDur + (ep.tail ?? 0.9);

/* 2. word times */
const wf = join(WORK, 'words.json');
if (!existsSync(wf)) {
  const fd = new FormData(); fd.append('model', 'whisper-1'); fd.append('language', 'en'); fd.append('response_format', 'verbose_json'); fd.append('timestamp_granularities[]', 'word');
  fd.append('file', new Blob([await readFile(vo)], { type: 'audio/mpeg' }), 'vo.mp3');
  const j = await (await fetch('https://api.openai.com/v1/audio/transcriptions', { method: 'POST', headers: { Authorization: `Bearer ${process.env.OPENAI_API_KEY}` }, body: fd })).json();
  if (!j.words) throw new Error(`transcription failed: ${JSON.stringify(j.error || j).slice(0, 200)}`);
  await writeFile(wf, JSON.stringify(j.words));
}
const { words, matchRate } = alignWords(ep.lines, JSON.parse(await readFile(wf, 'utf8')), voDur);
if (matchRate < 0.7) throw new Error(`only ${(matchRate * 100).toFixed(0)}% of script words were heard in the narration; delete vo.mp3 and retry`);
const cue = (r) => resolveCue(r, words, duration);

/* 3. scenes and footage */
const credits = [];
for (const [i, s] of ep.scenes.entries()) {
  s.t0 = cue(s.from); s.t1 = cue(s.to); if (s.revealAt) s.tReveal = cue(s.revealAt);
  if (!(s.t1 > s.t0)) throw new Error(`scene ${i} (${s.type}) has no length`);
  if (i && Math.abs(s.t0 - ep.scenes[i - 1].t1) > 1 / FPS) throw new Error(`gap or overlap before scene ${i}`);
}
if (ep.race) {
  ep.race.clockT = ep.race.clock.map(([c, m]) => [cue(c), m]);
  if (ep.race.clockT.some((k, i, a) => i && (k[0] < a[i - 1][0] || k[1] < a[i - 1][1]))) throw new Error('race clock must move forward');
}
const getClip = async (id) => {
  const f = join(WORK, 'clips', `${id}.mp4`), mf = join(WORK, 'clips', `${id}.json`);
  if (!existsSync(f)) {
    const v = await (await fetch(`https://api.pexels.com/videos/videos/${id}`, { headers: { Authorization: process.env.PEXELS_API_KEY } })).json();
    const file = v.video_files.filter((x) => x.height >= 1080 || x.height > x.width && x.width >= 1080).sort((a, b) => a.width * a.height - b.width * b.height).find((x) => x.height >= 1440) || v.video_files.sort((a, b) => b.height - a.height)[0];
    await writeFile(f, Buffer.from(await (await fetch(file.link)).arrayBuffer())); await writeFile(mf, JSON.stringify({ id: `px-${id}`, url: v.url, by: v.user.name }));
  }
  const m = JSON.parse(await readFile(mf, 'utf8')); if (!credits.some((c) => c.id === m.id)) credits.push(m); return f;
};
const cut = async (x, s, dir, w, h) => {
  const f = await getClip(x.clip), len = s.t1 - s.t0, out = join(WORK, dir), have = durationOf(f), speed = Math.min(1, (have - x.in - 0.1) / len);
  if (speed < 0.5) throw new Error(`clip ${x.clip}: only ${(have - x.in).toFixed(1)} s after ${x.in}, scene needs ${len.toFixed(1)} s`);
  await rm(out, { recursive: true, force: true }); await mkdir(out, { recursive: true });
  run('ffmpeg', ['-y', '-v', 'error', '-ss', String(x.in), '-i', f, '-t', String(len + 0.1), '-vf', `setpts=(PTS-STARTPTS)/${speed.toFixed(4)},fps=${FPS},scale=${w}:${h}:force_original_aspect_ratio=increase:flags=lanczos,crop=${w}:${h}:(iw-ow)*${x.cx ?? 0.5}:(ih-oh)/2`, '-q:v', '3', join(out, '%05d.jpg')]);
  return { dir, frames: (await readdir(out)).length };
};
for (const [i, s] of ep.scenes.entries()) {
  if (s.type === 'footage') s.shot = await cut(s, s, `shot${i}`, 1134, 2016);
  if (s.type === 'split') for (const k of ['top', 'bottom']) s[k].shot = await cut(s[k], s, `shot${i}-${k}`, 1134, 1008);
}
await writeFile(join(WORK, 'credits.json'), JSON.stringify(credits, null, 1));
await writeFile(join(WORK, 'timeline.json'), JSON.stringify({ ...ep, fps: FPS, duration, words }));

/* 4. draw */
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.woff2': 'font/woff2' };
const server = createServer((q, r) => {
  const p = normalize(decodeURIComponent(q.url.split('?')[0])), f = p.startsWith('/work/') ? join(WORK, p.slice(6)) : join(HERE, p);
  if (!existsSync(f)) { r.writeHead(404).end(); return; }
  r.writeHead(200, { 'Content-Type': TYPES[extname(f)] || 'application/octet-stream' }); createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1');
await new Promise((r) => server.once('listening', r));
const { chromium } = createRequire(join(ROOT, 'package.json'))('playwright');
const browser = await chromium.launch();
const open = async () => {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', (e) => { console.error('stage error:', e.message); process.exitCode = 1; });
  await page.goto(`http://127.0.0.1:${server.address().port}/stage.html`); await page.waitForFunction(() => window.ready); await page.evaluate(() => window.ready); return page;
};
const grab = async (page, t, f) => writeFile(f, Buffer.from((await page.evaluate((x) => window.shot(x), t)).split(',')[1], 'base64'));
const total = Math.round(duration * FPS);
if (opt('stills')) {
  const d = join(WORK, 'stills'); await rm(d, { recursive: true, force: true }); await mkdir(d); const page = await open();
  const ts = opt('stills') === 'auto' ? ep.scenes.flatMap((s) => [s.t0 + 0.05, (s.t0 + s.t1) / 2, s.t1 - 0.1]) : opt('stills').split(',').map(Number);
  for (const t of ts) await grab(page, t, join(d, `${t.toFixed(2).padStart(6, '0')}.jpg`));
  console.log(`${ts.length} stills in ${d}; duration ${duration.toFixed(1)} s, words matched ${(matchRate * 100).toFixed(0)}%`);
  for (const s of ep.scenes) console.log(`${s.t0.toFixed(2)}-${s.t1.toFixed(2)} ${s.type}`);
  await browser.close(); server.close(); process.exit();
}
const fd = join(WORK, 'frames'); await rm(fd, { recursive: true, force: true }); await mkdir(fd);
const per = Math.ceil(total / JOBS), started = Date.now();
await Promise.all(Array.from({ length: JOBS }, async (_, j) => {
  const page = await open(); for (let n = j * per; n < Math.min(total, (j + 1) * per); n++) await grab(page, n / FPS, join(fd, `${String(n).padStart(5, '0')}.jpg`));
}));
await browser.close(); server.close(); console.log(`drew ${total} frames in ${((Date.now() - started) / 1000).toFixed(0)} s`);

/* 5. mix */
const bed = join(ROOT, 'automation/youtube/assets/music', ep.music.file);
if (!existsSync(bed)) throw new Error(`music bed missing: ${ep.music.file} (run scripts/music-vault.mjs decrypt --all)`);
const dings = ep.race ? ep.race.tracks.map((tr) => ep.race.clockT.find((k) => k[1] >= tr.min)?.[0]).filter((x) => x !== undefined) : [];
const chime = `aevalsrc='0.22*exp(-5*t)*(sin(2*PI*1046*t)+0.6*sin(2*PI*1568*t))':d=1.2:s=44100`;
const inputs = ['-framerate', String(FPS), '-i', join(fd, '%05d.jpg'), '-i', vo, '-stream_loop', '-1', '-i', bed, ...dings.flatMap(() => ['-f', 'lavfi', '-i', chime])];
const fc = [`[1:a]aresample=44100,apad,atrim=0:${duration},asplit=2[v1][v2]`, `[2:a]aresample=44100,atrim=0:${duration},volume=${ep.music.volume * 2.2},afade=t=out:st=${duration - 1.2}:d=1.2[m0]`,
  `[m0][v1]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[m]`,
  ...dings.map((d, i) => `[${3 + i}:a]adelay=${Math.round(d * 1000)}:all=1[d${i}]`),
  `[v2][m]${dings.map((_, i) => `[d${i}]`).join('')}amix=inputs=${2 + dings.length}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]`].join(';');
const out = resolve(opt('out', join(WORK, 'final.mp4')));
run('ffmpeg', ['-y', '-v', 'error', ...inputs, '-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-t', String(duration), '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]);
console.log(`${out}: ${durationOf(out).toFixed(1)} s`);
