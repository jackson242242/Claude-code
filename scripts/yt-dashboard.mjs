#!/usr/bin/env node
/**
 * Daily channel dashboard data (owner 2026-11-29: daily monitoring + dashboard, goal = subscribers → brand deals).
 * Reads the channel totals and per-video stats from the YouTube Data API (≈3 quota units), appends today's
 * totals to automation/youtube/state/channel-daily.json, and writes the dashboard's data files:
 *   automation/youtube/dashboard/bundle.json  {summary, daily, videos, formats, weekly, plan, decisions, meta}
 *     summary  one row: headline numbers and pace      daily    one row per recorded day
 *     videos   Shorts of the last 21 days               formats  per format, last 14 days, aged >=48 h
 *     weekly   per publish week: median views at 48 h   plan/decisions  copied from plan.json / decisions.json
 * meta carries this script's own text so readers can check how numbers were made.
 * "Views at 48 h" comes from automation/youtube/state/view-snapshots.json (written by yt-postmortem.mjs),
 * interpolated between the two snapshots either side of 48 h (≤36 h apart), else the nearest within ±6 h.
 *
 * Usage: NODE_USE_ENV_PROXY=1 node scripts/yt-dashboard.mjs [--no-fetch]
 */
import { readFile, writeFile, mkdir } from 'node:fs/promises';

const NO_FETCH = process.argv.includes('--no-fetch');
const STATE = 'automation/youtube/state';
const OUT = 'automation/youtube/dashboard';
const HIST = `${STATE}/channel-daily.json`;
const now = new Date();
const today = now.toISOString().slice(0, 10);
const readJson = async (p, d) => { try { return JSON.parse(await readFile(p, 'utf8')); } catch { return d; } };
const median = (a) => { const s = a.filter(x => x != null).sort((x, y) => x - y); if (!s.length) return null; const m = s.length >> 1; return s.length % 2 ? s[m] : Math.round((s[m - 1] + s[m]) / 2); };
const dayDiff = (a, b) => Math.round((new Date(a + 'T00:00:00Z') - new Date(b + 'T00:00:00Z')) / 86400000);

const pub = (await readJson(`${STATE}/published.json`, { videos: [] })).videos.filter(v => v.videoId && v.date);
const snaps = (await readJson(`${STATE}/view-snapshots.json`, { snapshots: [] })).snapshots;
const hist = await readJson(HIST, { note: 'One row per day: channel totals from channels.list (Data API). Written by scripts/yt-dashboard.mjs. Rows marked source=weekly-review were backfilled from state/weekly-review.md.', days: [] });

const recent = pub.filter(v => dayDiff(today, v.date) <= 70 && dayDiff(today, v.date) >= 0);
const live = {};
if (!NO_FETCH) {
  const { YOUTUBE_CLIENT_ID: CID, YOUTUBE_CLIENT_SECRET: CS, YOUTUBE_REFRESH_TOKEN: RT } = process.env;
  if (!CID || !CS || !RT) { console.error('missing YOUTUBE_* env'); process.exit(1); }
  const tok = await (await fetch('https://oauth2.googleapis.com/token', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ client_id: CID, client_secret: CS, refresh_token: RT, grant_type: 'refresh_token' }) })).json();
  if (!tok.access_token) { console.error('token refresh failed', tok.error || ''); process.exit(1); }
  const auth = { Authorization: `Bearer ${tok.access_token}` };
  const ch = await (await fetch('https://www.googleapis.com/youtube/v3/channels?part=statistics&mine=true', { headers: auth })).json();
  const st = ch.items?.[0]?.statistics;
  if (!st) { console.error('channels.list failed', JSON.stringify(ch.error || ch).slice(0, 200)); process.exit(1); }
  const row = { date: today, subs: +st.subscriberCount, views: +st.viewCount, videos: +st.videoCount, at: now.toISOString(), source: 'data-api' };
  hist.days = hist.days.filter(d => d.date !== today).concat(row).sort((a, b) => a.date.localeCompare(b.date));
  await writeFile(HIST, JSON.stringify(hist, null, 1) + '\n');
  const ids = [...new Set(recent.filter(v => dayDiff(today, v.date) <= 28).map(v => v.videoId))];
  for (let i = 0; i < ids.length; i += 50) {
    const r = await (await fetch(`https://www.googleapis.com/youtube/v3/videos?part=statistics&id=${ids.slice(i, i + 50).join(',')}`, { headers: auth })).json();
    for (const it of r.items || []) live[it.id] = { views: +it.statistics.viewCount || 0, likes: +it.statistics.likeCount || 0, comments: +it.statistics.commentCount || 0 };
  }
}

// ---- views at 48 h per video, from snapshots (+ today's live read) ----
const byVid = new Map();
for (const s of snaps) { if (!byVid.has(s.videoId)) byVid.set(s.videoId, []); byVid.get(s.videoId).push(s); }
const pubAt = (v) => new Date(v.publishAt || v.date + 'T12:00:00Z');
const at48 = (v) => {
  const list = [...(byVid.get(v.videoId) || [])];
  if (live[v.videoId]) list.push({ ageHours: (now - pubAt(v)) / 3600000, views: live[v.videoId].views });
  list.sort((a, b) => a.ageHours - b.ageHours);
  const lo = list.filter(s => s.ageHours <= 48 && s.ageHours > 0).pop(), hi = list.find(s => s.ageHours > 48);
  if (lo && hi && hi.ageHours - lo.ageHours <= 36) return Math.round(lo.views + (hi.views - lo.views) * (48 - lo.ageHours) / (hi.ageHours - lo.ageHours));
  const near = list.filter(s => Math.abs(s.ageHours - 48) <= 6).sort((a, b) => Math.abs(a.ageHours - 48) - Math.abs(b.ageHours - 48))[0];
  return near ? near.views : null;
};
const latest = (v) => live[v.videoId] || (() => { const l = (byVid.get(v.videoId) || []).slice(-1)[0]; return l ? { views: l.views, likes: l.likes, comments: l.comments } : null; })();
const FORMAT_NAME = { WWM: 'Walk With Me: China', HCW: 'How China Works', EIW: 'Earth Is Weird', F1: 'F1 自拍素材重剪', F2: 'F2 授權第一人稱', F3: 'F3 價錢比較', F4: 'F4 地面實拍', M: 'M 結構圖解', E: 'E 四十秒講中國', explore: '探索題', L: '長片' };
const fmt = (v) => v.format || (/fmt:([A-Za-z0-9]+)/.exec(v.lane || '') || [])[1] || 'other';
const isShort = (v) => fmt(v) !== 'L' && v.slot !== 'L';

const vids = recent.filter(isShort).map(v => {
  const l = latest(v), age = (now - pubAt(v)) / 3600000;
  return { videoId: v.videoId, date: v.date, slot: v.slot, format: fmt(v), formatName: FORMAT_NAME[fmt(v)] || fmt(v), pillar: v.pillar || '',
    hook: v.hookType || '', title: v.title.replace(/\s*\|\s*China Travel Expert\s*$/, ''), url: v.url || `https://www.youtube.com/watch?v=${v.videoId}`,
    ageHours: Math.round(age), live: age > 0, views: l?.views ?? null, likes: l?.likes ?? null, comments: l?.comments ?? null, views48: age >= 48 ? at48(v) : null };
});

// ---- per format, last 14 days, aged ≥48 h ----
const pool14 = vids.filter(v => dayDiff(today, v.date) <= 14 && v.views48 != null);
const formats = [...new Set(pool14.map(v => v.format))].map(f => {
  const g = pool14.filter(v => v.format === f), tv = g.reduce((s, v) => s + (v.views || 0), 0), tl = g.reduce((s, v) => s + (v.likes || 0), 0);
  return { format: f, formatName: FORMAT_NAME[f] || f, videos: g.length, median48: median(g.map(v => v.views48)), best48: Math.max(...g.map(v => v.views48)),
    totalViews: tv, likeRatePct: tv ? +(100 * tl / tv).toFixed(2) : null, smallSample: g.length < 4 };
}).sort((a, b) => (b.median48 ?? 0) - (a.median48 ?? 0));

// ---- per publish week (Mon-start, UTC) ----
const weekOf = (d) => { const x = new Date(d + 'T00:00:00Z'); x.setUTCDate(x.getUTCDate() - ((x.getUTCDay() + 6) % 7)); return x.toISOString().slice(0, 10); };
const weekly = [...new Set(vids.map(v => weekOf(v.date)))].sort().map(w => {
  const g = vids.filter(v => weekOf(v.date) === w), m = g.filter(v => v.views48 != null);
  return { week: w, uploads: g.length, measured: m.length, median48: median(m.map(v => v.views48)), best48: m.length ? Math.max(...m.map(v => v.views48)) : null };
}).filter(w => w.measured >= 3);

// ---- daily rows with deltas ----
const days = hist.days.map((d, i, a) => {
  const p = a[i - 1], gap = p ? dayDiff(d.date, p.date) : null;
  return { date: d.date, subs: d.subs, views: d.views ?? null, videos: d.videos ?? null, source: d.source || '',
    daysSincePrev: gap, subsGained: p ? d.subs - p.subs : null, viewsGained: p && p.views != null && d.views != null ? d.views - p.views : null };
});

// ---- summary ----
const cur = hist.days[hist.days.length - 1];
const back = (n) => [...hist.days].reverse().find(d => dayDiff(cur.date, d.date) >= n) || null;
const w = back(7), m = back(28);
const pace = (ref) => ref ? (cur.subs - ref.subs) / dayDiff(cur.date, ref.date) : null;
const perDay = pace(m) ?? pace(w);
const med = (from, to) => median(vids.filter(v => { const a = dayDiff(today, v.date); return a >= from && a <= to; }).map(v => v.views48));
const viewsRef = [...hist.days].reverse().find(d => d.views != null && dayDiff(cur.date, d.date) >= 7);
const summary = {
  date: cur.date, subs: cur.subs, subs7dAgo: w?.subs ?? null, subsChange7d: w ? cur.subs - w.subs : null, subs7dRefDate: w?.date ?? null,
  subs28dAgo: m?.subs ?? null, subsChange28d: m ? cur.subs - m.subs : null,
  lifetimeViews: cur.views ?? null, videoCount: cur.videos ?? null,
  subsPer1kViews: viewsRef && cur.views > viewsRef.views ? +(1000 * (cur.subs - viewsRef.subs) / (cur.views - viewsRef.views)).toFixed(2) : null,
  subsPer1kRefDate: viewsRef?.date ?? null,
  subsPerDay: perDay != null ? +perDay.toFixed(2) : null,
  yearsTo1000: perDay > 0 ? +((1000 - cur.subs) / perDay / 365).toFixed(1) : null,
  goalPct: +(100 * cur.subs / 1000).toFixed(1),
  likes21d: vids.filter(v => dayDiff(today, v.date) <= 21).reduce((s, v) => s + (v.likes || 0), 0),
  comments21d: vids.filter(v => dayDiff(today, v.date) <= 21).reduce((s, v) => s + (v.comments || 0), 0),
  videos21d: vids.filter(v => dayDiff(today, v.date) <= 21).length,
  daysTo500: perDay > 0 ? Math.ceil((500 - cur.subs) / perDay) : null, daysTo1000: perDay > 0 ? Math.ceil((1000 - cur.subs) / perDay) : null,
  median48Last7: med(2, 8), median48Prev7: med(9, 15), uploadsLast7: vids.filter(v => dayDiff(today, v.date) <= 6).length,
  shortsViews28dPublished: vids.filter(v => dayDiff(today, v.date) <= 28).reduce((s, v) => s + (v.views || 0), 0),
};

const code = await readFile(new URL(import.meta.url), 'utf8');
await mkdir(OUT, { recursive: true });
// plan.json (today's uploads + the reasoning) and decisions.json (problems + options for the owner) are written by the
// daily manager session, not by this script; they are bundled as they are.
const plan = await readJson(`${OUT}/plan.json`, []);
const decisions = await readJson(`${OUT}/decisions.json`, []);
const bundle = {
  summary: [summary], daily: days, formats, weekly, plan, decisions,
  videos: vids.filter(v => dayDiff(today, v.date) <= 21).sort((a, b) => (b.date + b.slot).localeCompare(a.date + a.slot)),
  meta: [{ label: 'scripts/yt-dashboard.mjs', value: code, type: 'code', lang: 'javascript' },
    { label: 'Input', value: 'YouTube Data API (channels.list, videos.list) + published.json + view-snapshots.json; plan and decisions written by the daily manager session' },
    { label: 'Generated', value: now.toISOString() }],
};
await writeFile(`${OUT}/bundle.json`, JSON.stringify(bundle) + '\n');
console.log(JSON.stringify({ summary, formats, weekly: weekly.slice(-6) }, null, 1));
