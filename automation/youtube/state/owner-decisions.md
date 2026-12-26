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
- CONFIRMED by owner 2026-12-24 (imported 2026-12-25, see §3): Earth Is Weird alternates day by day between a worldwide place and a Chinese animal / natural wonder; a new series must also reach a median of 82 to count as good, because slot d is weak.
- Judge on 2027-01-08 with >=10 aged videos per series. Keep: median >= slot d, or >=3 videos with >=500. Drop: median below half of slot d and no video >=500. Otherwise 7 more days. Slot x extras are not counted.

## 2. Volume: option A (chosen 2026-11-29)
Keep 4 Shorts a day during the test; reopen the question on 2027-01-08.

## 3. 2026-12-21/24 decisions (imported 2026-12-25 by the upload run, §0i)
Carried over from `data/team/decisions` (slug 82d2f251); the matching dashboard questions were cleared.

- **d-2026-12-21-wildlife = A** (owner answered 2026-12-24): *Earth Is Weird* does a Chinese animal / natural wonder every other day, a worldwide wonder the other days. Confirms the §1 provisional. What changes: slot c (EIW) alternates by day; 12-24 = worldwide (Uyuni) → **12-25 = China natural wonder**. Metric: median 48 h views per series; judge 2027-01-08.
- **d-2026-12-21-control = A** (owner answered 2026-12-24): keep *China, Explained in 40 Seconds* (slot d) as the control for the 14-day test; when judging, a new series must also clear **82** (the trailing ground-footage 48 h median), not only beat slot d. Confirms the §1 provisional. Judge 2027-01-08.
- **d-2026-12-24-food = A** (owner answered 2026-12-24): *How China Works* (slot b) does one **food misconception every other day**, explained with the "why does it happen" three-step cause chain (because… / so… / which means…), real footage first. What changes: slot b alternates food-misconception / system-how-it-works. 12-24 b = delivery riders (system) → **12-25 b = food misconception** (MSG). Red lines, footage gate and two-source rule unchanged. Metric: median 48 h views; judge 2027-01-08 with the series test.
- **d-2026-11-29-comments = C** (owner answered 2026-12-24): "discuss later" — owner defers re-authorizing the YouTube token with comment + Analytics scopes for now. No action: comment-seed stays BLOCKED (no youtube.force-ssl) and the Analytics API stays off (403); the run keeps ending each narration with an either-or question for comments. Revisit when the owner re-mints the token.
