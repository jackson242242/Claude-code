# Shorts Studio

Our own tool for narrated 9:16 Shorts. One episode JSON in, one finished 1080x1920 MP4 out.

```
cd tools/shorts-studio && npm install && cd ../..      # once per container
node scripts/music-vault.mjs decrypt --all             # once per container
export NODE_USE_ENV_PROXY=1
node tools/shorts-studio/studio.mjs tools/shorts-studio/episodes/two-trains.json --work <run dir> --stills auto   # look first
node tools/shorts-studio/studio.mjs tools/shorts-studio/episodes/two-trains.json --work <run dir> --out <run dir>/final.mp4
npm test --prefix tools/shorts-studio
```

A 50 s Short needs about 75 s to render on 4 cores and about $0.03 of narration. Changing `lines` or `voice`: delete `vo.mp3` and `words.json` in the work folder first.

## Episode file (see `episodes/two-trains.json`)
- `lines`: `{id, say, zh}`. `say` is spoken and captioned word by word, `zh` is the Chinese line under it. Write numbers as digits.
- `voice`: `voice`, `instructions`, `pauseMs`, `tempo` (pitch-preserving speed-up). `music`: `file`, `volume`.
- `scenes`: must follow each other without a gap; the first one must be real footage. `from`/`to` are cues: `line`, `line.end`, `line:word`, `end`, each with `+/-seconds`.

| type | what it draws | fields |
|---|---|---|
| `footage` | one Pexels clip | `clip`, `in`, `cx` (0-1 crop centre), `label`, `card` (2 lines), `vote` (2 words) |
| `split` | two clips, one above the other | `top`, `bottom`: `clip`, `in`, `cx`, `label`, `note` |
| `race` | two routes on maps of the same scale, running on one clock | top-level `race`: `clock` `[[cue, minutes]]`, two `tracks` with `path` `[lon, lat, km?]`, `km`, `min`, `cities` |
| `bridge` | illustrated train on a viaduct with a growing number | `km`, `name`, `revealAt` |

Maps draw land only, no borders. Add a scene type as a function in `stage.js` and register it in `window.draw`.
Clip authors and links are written to `credits.json` for the description.
