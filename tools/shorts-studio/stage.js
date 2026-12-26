/** Draws one frame of the episode at time t. Deterministic: the same t always gives the same picture. */
import { lerpKeys, chunkWords } from './timeline.mjs';

const W = 1080, H = 1920, ctx = document.getElementById('c').getContext('2d');
const C = { sea: '#08151f', land: '#1b3a4b', coast: '#2f5d74', ink: '#fff', dim: '#9fb9c7', hot: '#ffd84a', zh: '#ffcf5c' };
const PX_PER_KM = 0.68;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (x) => 1 - (1 - clamp(x)) ** 3;
const mi = (km) => Math.round(km * 0.621371).toLocaleString('en-US');
const F = (w, s) => `${w} ${s}px Inter, "Noto Sans CJK SC", sans-serif`;

let ep, land, chunks; const images = new Map();
const imgAt = async (shot, t, from) => {
  const n = clamp(Math.floor((t - from) * ep.fps), 0, shot.frames - 1);
  const src = `/work/${shot.dir}/${String(n + 1).padStart(5, '0')}.jpg`;
  let i = images.get(shot.dir);
  if (i?.src0 !== src) { i = new Image(); i.src = src; i.src0 = src; await i.decode(); images.set(shot.dir, i); }
  return i;
};

const text = (s, x, y, { size = 40, weight = 800, color = C.ink, align = 'center', stroke = 0, base = 'alphabetic' } = {}) => {
  ctx.font = F(weight, size); ctx.textAlign = align; ctx.textBaseline = base;
  if (stroke) { ctx.lineJoin = 'round'; ctx.lineWidth = stroke; ctx.strokeStyle = 'rgba(0,0,0,.85)'; ctx.strokeText(s, x, y); }
  ctx.fillStyle = color; ctx.fillText(s, x, y);
};
const box = (x, y, w, h, r, fill) => { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fillStyle = fill; ctx.fill(); };
const chip = (s, x, y, { size = 32, fill = 'rgba(0,0,0,.62)', color = C.ink } = {}) => {
  ctx.font = F(600, size); const w = ctx.measureText(s).width + 36;
  box(x, y, w, size + 26, 12, fill); text(s, x + 18, y + (size + 26) / 2 + 1, { size, weight: 600, color, align: 'left', base: 'middle' });
};
const shade = (y0, y1, a0, a1) => {
  const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, `rgba(0,0,0,${a0})`); g.addColorStop(1, `rgba(0,0,0,${a1})`);
  ctx.fillStyle = g; ctx.fillRect(0, y0, W, y1 - y0);
};

/* ---------- captions ---------- */
function captions(t, y) {
  const c = chunks.find((k) => t >= k.start && t < k.end); if (!c) return;
  const size = 82, pop = 0.9 + 0.1 * ease((t - c.start) / 0.14);
  ctx.save(); ctx.translate(W / 2, y); ctx.scale(pop, pop); ctx.font = F(900, size);
  const words = c.words.map((w) => w.text), gap = 20, ws = words.map((w) => ctx.measureText(w).width);
  let total = ws.reduce((a, b) => a + b, 0) + gap * (ws.length - 1);
  const k = Math.min(1, 940 / total); ctx.scale(k, k);
  let x = -total / 2;
  c.words.forEach((w, i) => {
    const on = t >= w.start && (i === c.words.length - 1 || t < c.words[i + 1].start);
    text(words[i], x, 0, { size, weight: 900, align: 'left', stroke: 18, color: on ? C.hot : C.ink }); x += ws[i] + gap;
  });
  ctx.restore();
  const zh = ep.lines.find((l) => l.id === c.line)?.zh;
  if (zh) text(zh, W / 2, y + 66, { size: 42, weight: 700, color: C.zh, stroke: 10 });
}

/* ---------- footage ---------- */
const cover = (img, x, y, w, h, cx = 0.5, zoom = 1) => {
  const s = Math.max(w / img.width, h / img.height) * zoom, sw = w / s, sh = h / s;
  ctx.drawImage(img, clamp(cx * img.width - sw / 2, 0, img.width - sw), (img.height - sh) / 2, sw, sh, x, y, w, h);
};
async function footage(s, t) {
  const p = (t - s.t0) / (s.t1 - s.t0);
  cover(await imgAt(s.shot, t, s.t0), 0, 0, W, H, 0.5, 1 + 0.05 * p);
  shade(0, 420, 0.5, 0); shade(1000, 1500, 0, 0.45); shade(1500, H, 0.45, 0.6);
  if (s.label) chip(s.label, 60, 250);
  if (s.card) {
    const a = ease((t - s.t0 - 0.2) / 0.35), y = 560 + 40 * (1 - a); ctx.globalAlpha = a;
    box(70, y, W - 140, 220, 26, 'rgba(8,21,31,.9)');
    text(s.card[0], W / 2, y + 92, { size: 46 }); text(s.card[1], W / 2, y + 164, { size: 44, color: C.hot }); ctx.globalAlpha = 1;
  }
  if (s.vote) s.vote.forEach((v, i) => {
    const a = ease((t - s.t0 - 0.9 - i * 0.35) / 0.3); if (a <= 0) return;
    ctx.globalAlpha = a; const x = 90 + i * 460; box(x, 700 + 40 * (1 - a), 440, 170, 30, i ? '#57c7ff' : '#ff5a45');
    text(v, x + 220, 700 + 40 * (1 - a) + 110, { size: 74, weight: 900, color: '#08151f' }); ctx.globalAlpha = 1;
  });
  captions(t, 1300);
}
async function split(s, t) {
  const p = (t - s.t0) / (s.t1 - s.t0), half = H / 2;
  for (const [k, y] of [['top', 0], ['bottom', half]]) {
    ctx.save(); ctx.beginPath(); ctx.rect(0, y, W, half); ctx.clip();
    cover(await imgAt(s[k].shot, t, s.t0), 0, y, W, half, 0.5, 1 + 0.05 * p); ctx.restore();
  }
  shade(0, 330, 0.5, 0); shade(half - 210, half, 0, 0.55); shade(half, half + 210, 0.55, 0);
  ctx.fillStyle = '#fff'; ctx.fillRect(0, half - 4, W, 8);
  text(s.top.label, 60, 330, { size: 78, weight: 900, align: 'left', stroke: 14, color: '#57c7ff' });
  if (s.top.note) text(s.top.note, 62, 376, { size: 28, weight: 600, align: 'left', stroke: 8 });
  text(s.bottom.label, 60, 1470, { size: 78, weight: 900, align: 'left', stroke: 14, color: '#ff7a68' });
  box(W / 2 - 190, half - 200, 380, 110, 24, 'rgba(8,21,31,.92)'); text('9:00 AM', W / 2, half - 122, { size: 78, weight: 900 });
  captions(t, half + 105);
}

/* ---------- same-scale race ---------- */
const project = (tr, box0) => {
  const [lon0, lat0] = tr.center, k = 111.32 * PX_PER_KM, c = Math.cos(lat0 * Math.PI / 180);
  return ([lon, lat]) => [box0.x + box0.w / 2 + (lon - lon0) * k * c, box0.y + box0.h / 2 - (lat - lat0) * k * 1];
};
const landPath = (pr, b) => {
  const near = ([x, y]) => x > b.x - 900 && x < b.x + b.w + 900 && y > b.y - 900 && y < b.y + b.h + 900;
  ctx.beginPath();
  for (const poly of land) for (const ring of poly) {
    const pts = ring.map(pr); if (!pts.some(near)) continue;
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath();
  }
};
/** Give every path point a distance; points without one are spread by geometry. */
const measure = (tr) => {
  if (tr.path[tr.path.length - 1].length > 2) return tr.path.map((p) => p[2]);
  const c = Math.cos(tr.center[1] * Math.PI / 180); let d = 0; const cum = [0];
  for (let i = 1; i < tr.path.length; i++) { const [a, b] = [tr.path[i - 1], tr.path[i]]; d += Math.hypot((b[0] - a[0]) * c, b[1] - a[1]); cum.push(d); }
  return cum.map((x) => x / d * tr.km);
};
const pointAt = (tr, km) => { const m = tr.cum; return [lerpKeys(m.map((d, i) => [d, tr.path[i][0]]), km), lerpKeys(m.map((d, i) => [d, tr.path[i][1]]), km)]; };

function race(s, t) {
  const min = lerpKeys(ep.race.clockT, t), started = t >= ep.race.clockT[0][0];
  ctx.fillStyle = C.sea; ctx.fillRect(0, 0, W, H);
  const panels = [{ x: 0, y: 330, w: W, h: 390 }, { x: 0, y: 890, w: W, h: 740, down: 290 }];
  ep.race.tracks.forEach((tr, i) => {
    const b = panels[i], pr = project(tr, b), km = tr.km * clamp(min / tr.min), done = min >= tr.min;
    ctx.save(); ctx.beginPath(); ctx.rect(b.x, b.y, b.w, b.h + (b.down || 0)); ctx.clip();
    ctx.fillStyle = '#0c2130'; ctx.fillRect(b.x, b.y, b.w, b.h + (b.down || 0));
    landPath(pr, b); ctx.fillStyle = C.land; ctx.fill('evenodd'); ctx.strokeStyle = C.coast; ctx.lineWidth = 2; ctx.stroke();
    const line = (to) => { ctx.beginPath(); tr.path.forEach((p, j) => { if (tr.cum[j] <= to) ctx[j ? 'lineTo' : 'moveTo'](...pr(p)); }); ctx.lineTo(...pr(pointAt(tr, to))); };
    ctx.lineCap = ctx.lineJoin = 'round';
    line(tr.km); ctx.strokeStyle = 'rgba(255,255,255,.28)'; ctx.lineWidth = 6; ctx.stroke();
    if (km > 0) { line(km); ctx.save(); ctx.shadowColor = tr.color; ctx.shadowBlur = 26; ctx.strokeStyle = tr.color; ctx.lineWidth = 12; ctx.stroke(); ctx.restore(); }
    for (const c of tr.cities) {
      const [x, y] = pr(pointAt(tr, c.at)), end = c.at === 0 || c.at === tr.km, lit = km >= c.at && (started || c.at === 0);
      if (!end && !lit) continue;
      ctx.beginPath(); ctx.arc(x, y, end ? 12 : 8, 0, 7); ctx.fillStyle = lit ? '#fff' : '#7d98a6'; ctx.fill();
      const o = { left: [-24, 12, 'right'], right: [24, 12, 'left'], top: [10, -30, 'center'], below: [0, 62, 'center'] }[c.side];
      text(c.name, x + o[0], y + o[1], { size: end ? 40 : 30, weight: end ? 800 : 600, align: o[2], stroke: 9, color: lit ? '#fff' : C.dim });
    }
    const [x, y] = pr(pointAt(tr, km)), pulse = (t * 1.4 + i * .5) % 1;
    ctx.beginPath(); ctx.arc(x, y, 16 + 34 * pulse, 0, 7); ctx.strokeStyle = tr.color; ctx.globalAlpha = 1 - pulse; ctx.lineWidth = 5; ctx.stroke(); ctx.globalAlpha = 1;
    ctx.beginPath(); ctx.arc(x, y, 16, 0, 7); ctx.fillStyle = tr.color; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = '#fff'; ctx.stroke();
    ctx.restore();
    const rx = i ? W - 60 : 60, al = i ? 'right' : 'left', ty = b.y + (i ? 66 : 56);
    text(tr.title, rx, ty, { size: 34, align: al, color: tr.color, stroke: 8 });
    text(tr.train, rx, ty + 42, { size: 30, weight: 600, align: al, color: C.dim, stroke: 8 });
    text(`${mi(km)} mi`, rx, ty + 142, { size: 96, weight: 900, align: al, stroke: 14 });
    text(`${Math.round(km).toLocaleString('en-US')} km`, rx, ty + 190, { size: 36, weight: 600, align: al, color: C.dim, stroke: 8 });
    if (done) { ctx.font = F(900, 34); const w = 210; box(i ? W - 60 - w : 60, ty + 212, w, 56, 12, tr.color); text('ARRIVED', (i ? W - 60 - w : 60) + w / 2, ty + 252, { size: 34, weight: 900, color: '#08151f' }); }
  });
  const m = ep.race.startMin + min, h = Math.floor(m / 60), hh = ((h + 11) % 12) + 1;
  text(`${hh}:${String(Math.floor(m % 60)).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`, W / 2, 300, { size: 104, weight: 900 });
  // shared scale bar: proof that both maps are drawn at the same scale
  const len = 321.87 * PX_PER_KM; ctx.fillStyle = '#fff'; ctx.fillRect(60, 1596, len, 5); ctx.fillRect(60, 1586, 4, 20); ctx.fillRect(56 + len, 1586, 4, 20);
  text('200 mi, both maps', 60, 1572, { size: 28, weight: 600, align: 'left', color: C.dim });
  if (ep.race.note) text(ep.race.note, 60, 1650, { size: 26, weight: 600, align: 'left', color: C.dim });
  captions(t, 790);
}

/* ---------- one very long bridge ---------- */
function bridge(s, t) {
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#f6b26b'); g.addColorStop(.42, '#f9dcb0'); g.addColorStop(.62, '#8fb7a5'); g.addColorStop(1, '#3f7a63');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const dt = t - s.t0, base = 1010;
  for (const [amp, y, col, v] of [[70, 880, '#d9b48c', 14], [50, 960, '#a9b795', 34]]) {
    ctx.beginPath(); ctx.moveTo(0, H); for (let x = 0; x <= W; x += 12) ctx.lineTo(x, y + amp * Math.sin((x + dt * v) / 170) * Math.sin((x + dt * v) / 61 + 1)); ctx.lineTo(W, H); ctx.fillStyle = col; ctx.fill();
  }
  ctx.fillStyle = '#5d977f'; ctx.fillRect(0, base + 170, W, H);
  ctx.strokeStyle = 'rgba(255,255,255,.18)'; ctx.lineWidth = 4;
  for (let i = 0; i < 9; i++) { ctx.beginPath(); ctx.moveTo(0, base + 200 + i * i * 10); ctx.lineTo(W, base + 200 + i * i * 10); ctx.stroke(); }
  const off = (dt * 620) % 260;
  for (let x = -off - 60; x < W + 260; x += 260) { ctx.fillStyle = '#b9bdb8'; ctx.fillRect(x, base, 58, 330); ctx.fillStyle = '#9aa09b'; ctx.fillRect(x + 40, base, 18, 330); ctx.fillStyle = '#cfd3ce'; ctx.fillRect(x - 24, base - 4, 106, 26); }
  ctx.fillStyle = '#e4e6e2'; ctx.fillRect(0, base - 46, W, 46); ctx.fillStyle = '#a7ada8'; ctx.fillRect(0, base - 8, W, 12);
  for (let x = -((dt * 620) % 390); x < W + 390; x += 390) { ctx.fillStyle = '#6d7672'; ctx.fillRect(x, base - 300, 10, 256); ctx.fillRect(x, base - 290, 90, 6); }
  ctx.fillStyle = '#6d7672'; ctx.fillRect(0, base - 262, W, 4);
  // generic white train
  const nose = -200 + ease(dt / 1.3) * 1120 + dt * 12;
  ctx.fillStyle = '#fbfbf8'; ctx.beginPath(); ctx.moveTo(-60, base - 196); ctx.lineTo(nose - 190, base - 196); ctx.quadraticCurveTo(nose - 40, base - 180, nose, base - 76); ctx.quadraticCurveTo(nose, base - 54, nose - 40, base - 52); ctx.lineTo(-60, base - 52); ctx.fill();
  ctx.fillStyle = '#d23b2c'; ctx.fillRect(-60, base - 86, Math.max(0, nose + 10), 9);
  ctx.fillStyle = '#23323c'; for (let x = nose - 260; x > -80; x -= 74) { ctx.beginPath(); ctx.roundRect(x, base - 164, 48, 38, 8); ctx.fill(); }
  ctx.beginPath(); ctx.moveTo(nose - 176, base - 176); ctx.quadraticCurveTo(nose - 80, base - 166, nose - 46, base - 124); ctx.lineTo(nose - 150, base - 130); ctx.fill();
  const r = (t - s.tReveal) / 1.7, a = ease((t - s.tReveal) / 0.3);
  if (a > 0) {
    ctx.globalAlpha = a; box(70, 330, W - 140, 350, 30, 'rgba(8,21,31,.92)');
    text(`${mi(s.km * ease(r))} miles`, W / 2, 490, { size: 140, weight: 900, color: C.hot });
    text(`${(s.km * ease(r)).toFixed(1)} km. One bridge.`, W / 2, 560, { size: 46 });
    text(s.name, W / 2, 624, { size: 36, weight: 600, color: C.dim }); ctx.globalAlpha = 1;
  }
  chip('Illustration', 60, 250, { size: 28 });
  captions(t, 1450);
}

window.draw = async (t) => {
  const s = ep.scenes.find((x) => t >= x.t0 && t < x.t1) || ep.scenes[ep.scenes.length - 1];
  ctx.globalAlpha = 1; await ({ footage, split, race, bridge })[s.type](s, t);
  text(ep.series, W / 2, 178, { size: 34, weight: 800, color: 'rgba(255,255,255,.92)', stroke: 8 });
  const f = 1 - clamp((t - s.t0) / 0.12); if (s.t0 > 0 && f > 0) { ctx.fillStyle = `rgba(255,255,255,${0.45 * f})`; ctx.fillRect(0, 0, W, H); }
};
window.shot = async (t) => { await window.draw(t); return document.getElementById('c').toDataURL('image/jpeg', 0.94); };
window.ready = (async () => {
  ep = await (await fetch('/work/timeline.json')).json(); chunks = chunkWords(ep.words);
  const topo = await (await fetch('/node_modules/world-atlas/land-50m.json')).json();
  land = window.topojson.feature(topo, topo.objects.land).features.flatMap((f) => f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates);
  if (ep.race) for (const tr of ep.race.tracks) tr.cum = measure(tr);
  await Promise.all([600, 800, 900].map((w) => document.fonts.load(`${w} 40px Inter`))); return true;
})();
