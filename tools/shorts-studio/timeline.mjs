/** Pure timing helpers: script <-> spoken words, cue references, simulation clock. No I/O, unit-tested. */

export const norm = (w) => w.toLowerCase().replace(/[^a-z0-9]/g, '');

/** Every script word gets {text, line, start, end}. Matched words take the transcript's time, others are interpolated. */
export function alignWords(lines, spoken, duration) {
  const words = lines.flatMap((l) => l.say.split(/\s+/).filter(Boolean).map((text) => ({ text, line: l.id })));
  const a = words.map((w) => norm(w.text)), b = spoken.map((w) => norm(w.word));
  const n = a.length, m = b.length;
  const L = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    L[i][j] = a[i] && a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  let i = 0, j = 0, matched = 0;
  while (i < n && j < m) {
    if (a[i] && a[i] === b[j]) { words[i].start = spoken[j].start; words[i].end = spoken[j].end; matched++; i++; j++; }
    else if (L[i + 1][j] >= L[i][j + 1]) i++; else j++;
  }
  for (let k = 0; k < n; k++) {
    if (words[k].start !== undefined) continue;
    let e = k; while (e < n && words[e].start === undefined) e++;
    const t0 = k ? words[k - 1].end : 0, t1 = e < n ? words[e].start : duration;
    const step = Math.max(0, t1 - t0) / (e - k);
    for (let q = k; q < e; q++) { words[q].start = t0 + step * (q - k); words[q].end = t0 + step * (q - k + 1); }
    k = e - 1;
  }
  return { words, matchRate: n ? matched / n : 1 };
}

/** "l5" = start of line l5, "l5.end", "l5:Boston" = when that word starts, each with an optional +/- seconds. */
export function resolveCue(ref, words, duration) {
  if (typeof ref === 'number') return ref;
  const m = /^(end|[a-z]\w*?)(?:\.(end)|:([\w']+))?([+-]\d+(?:\.\d+)?)?$/i.exec(ref);
  if (!m) throw new Error(`bad cue "${ref}"`);
  const off = Number(m[4] || 0);
  if (m[1] === 'end') return duration + off;
  const own = words.filter((w) => w.line === m[1]);
  if (!own.length) throw new Error(`cue "${ref}": no line "${m[1]}"`);
  if (m[3]) {
    const hit = own.find((w) => norm(w.text) === norm(m[3]));
    if (!hit) throw new Error(`cue "${ref}": word not in line`);
    return hit.start + off;
  }
  return (m[2] ? own[own.length - 1].end : own[0].start) + off;
}

/** Piecewise-linear lookup over [[x, y], ...] sorted by x, clamped at both ends. */
export function lerpKeys(keys, x) {
  if (x <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (x <= keys[i][0]) {
    const [x0, y0] = keys[i - 1], [x1, y1] = keys[i];
    return x1 === x0 ? y1 : y0 + (y1 - y0) * (x - x0) / (x1 - x0);
  }
  return keys[keys.length - 1][1];
}

/** Caption chunks of at most maxChars characters, never crossing a line or a sentence end. */
export function chunkWords(words, maxChars = 17) {
  const out = []; let cur = null;
  for (const w of words) {
    const len = cur ? cur.words.reduce((s, x) => s + x.text.length + 1, 0) + w.text.length : 0;
    if (!cur || cur.line !== w.line || len > maxChars || /[.?!:]$/.test(cur.words[cur.words.length - 1].text)) {
      cur = { line: w.line, words: [] }; out.push(cur);
    }
    cur.words.push(w);
  }
  out.forEach((c, i) => {
    c.start = c.words[0].start;
    const e = c.words[c.words.length - 1].end, next = out[i + 1]?.words[0].start ?? Infinity;
    c.end = Math.min(next, e + 0.5);
  });
  return out;
}
