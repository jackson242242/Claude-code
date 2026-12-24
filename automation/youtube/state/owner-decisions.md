# Owner decisions in force
> Written from the owner's choices on the dashboard. The upload run reads this file before picking topics; it overrides the slot content rules in youtube-cycle.md §0c-§0h (rotation, trend, parody, explore, core wildlife).

## 1. Series test: option A (chosen 2026-11-29, applied from 2026-12-24)
Chosen: Walk With Me: China + How China Works + Earth Is Weird + China, Explained in 40 Seconds (control).
The choice was read 25 days late, so the 14 days run **2026-12-24 to 2027-01-06**.

| Slot | Series | fmt tag | Playlist | What it is |
|---|---|---|---|---|
| a 13:00Z | Walk With Me: China | `WWM` | Walk With Me: China 中国随行 | first-person walk/ride clip + second-person narration that explains the street. Clips: unused ids in assets/pov-library.json (city clips allowed), then newly verified ones |
| b 17:00Z | How China Works | `HCW` | How China Works 中国怎么运转 | one thing, a three-step cause chain, real footage first; `tools/shorts-studio` for maps, races, counters |
| c 20:00Z | Earth Is Weird | `EIW` | Earth Is Weird | one place that does not look like Earth + why it looks so (worldwide, China included) |
| d 23:00Z | China, Explained in 40 Seconds | `E` | as before | control |

- Rules per series: plans/audience-insight.md §3 and §4. All four are narrated. All red lines, the footage gate, two sources per number and the hook ledger stay.
- Write `format` = the fmt tag in published.json, plus `logic` and `expectation`.
- Paused while the test runs: trend, parody, explore and wildlife-core slots, Saturday M-Short. The Friday longform is not affected.
- A series with no compliant footage on a day: use the reserve order One Dish, One City -> China in One Object -> Same Trip, Two Countries, and log it.
- Do not repeat the 2026-12-14 and 2026-12-24 Beijing-Shanghai train topic during the test.
- Metric: median 48 h views per series. Baseline 2026-12-24 (last 14 days): E 21 (n=12), F4 82 (n=34).
- Provisional until the owner answers (questions of 2026-12-21, recommendation A): Earth Is Weird alternates day by day between a worldwide place and a Chinese animal / natural wonder; a new series must also reach a median of 82 to count as good, because slot d is weak.
- Judge on 2027-01-08 with >=10 aged videos per series. Keep: median >= slot d, or >=3 videos with >=500. Drop: median below half of slot d and no video >=500. Otherwise 7 more days. Slot x extras are not counted.

## 2. Volume: option A (chosen 2026-11-29)
Keep 4 Shorts a day during the test; reopen the question on 2027-01-08.
