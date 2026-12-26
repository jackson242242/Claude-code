import test from 'node:test';
import assert from 'node:assert/strict';
import { alignWords, resolveCue, lerpKeys, chunkWords } from './timeline.mjs';

const lines = [{ id: 'a', say: 'Leave at nine a.m. now.' }, { id: 'b', say: 'Boston, then Shanghai.' }];
const spoken = [['Leave', 0, .3], ['at', .3, .4], ['9', .4, .7], ['now', 1, 1.3], ['Boston', 2, 2.5], ['then', 2.6, 2.8], ['Shanghai', 3, 3.6]]
  .map(([word, start, end]) => ({ word, start, end }));

test('unmatched words are interpolated between matched neighbours', () => {
  const { words, matchRate } = alignWords(lines, spoken, 4);
  assert.equal(words.length, 8);
  assert.ok(words[2].start >= 0.4 && words[3].end <= 1.0001);
  assert.ok(words.every((w, i) => !i || w.start >= words[i - 1].start));
  assert.equal(matchRate, 6 / 8);
});
test('cues resolve to line, word, end and offsets', () => {
  const { words } = alignWords(lines, spoken, 4);
  assert.equal(resolveCue('b', words, 4), 2);
  assert.equal(resolveCue('b:Shanghai-0.5', words, 4), 2.5);
  assert.equal(resolveCue('a.end+0.2', words, 4), 1.5);
  assert.equal(resolveCue('end', words, 4), 4);
  assert.throws(() => resolveCue('z', words, 4));
  assert.throws(() => resolveCue('b:Tokyo', words, 4));
});
test('lerpKeys clamps and interpolates', () => {
  const k = [[0, 0], [10, 100], [20, 100]];
  assert.deepEqual([-1, 5, 15, 99].map((x) => lerpKeys(k, x)), [0, 50, 100, 100]);
});
test('chunks stay inside a line and do not overlap', () => {
  const c = chunkWords(alignWords(lines, spoken, 4).words, 12);
  assert.ok(c.every((x) => x.words.every((w) => w.line === x.line)));
  assert.ok(c.every((x, i) => !i || x.start >= c[i - 1].end - 1e-9));
});
