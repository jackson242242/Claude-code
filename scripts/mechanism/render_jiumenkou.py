#!/usr/bin/env python3
"""arch-M-13: 'One Great Wall section stands ON a river: nine arches' (28 s, code-drawn, 1080x1920).
Child Short of M-Long #3 (Great Wall rammed earth + Jiumenkou). STAKES hook.
hook card -> STEP 1 a river ~100 m wide cuts the wall line -> STEP 2 stone piers rise in the
riverbed -> STEP 3 nine arches spring between them (water keeps flowing) -> STEP 4 the wall
walks across on top -> date card (Ming, around 1381) -> sources card. Everything is faded out
by 25 s so the routine can cut to its real slug-named Jiumenkou photo close (no slug-named
Jiumenkou footage -> map-format card, per the seed).
Facts only from plans/mechanism/great-wall-rammed-earth-jiumenkou/longform-script.md ledger:
G19 (crosses the Jiujiang River, 'about 100 m'), G20 (nine arched water gates - COUNT only; the
5 x 7 m size is medium -> not shown), G22 (Ming, 'around 1381'), G23 ('often described as the
only' Great Wall section built across a river - never 'the only' bare, never UNESCO/original).
G21 (granite slabs + molten iron) and G24 (wooden gates) are medium/low -> NOT used.
Drawing is schematic (pier count = 8 between 9 arches, proportions not to scale).
HARD: nothing but the background grid below y=1260 (caption band burned by assemble-video.mjs).
Usage: python3 -I render_jiumenkou.py <out_dir> [--preview t1,t2,...]
"""
import math, os, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_rammed_earth import C, W, H, FPS, text, rect, window, eo  # noqa: E402
import cairosvg  # noqa: E402

DUR = 28.0
END = 25.0
FCN = "Noto Sans CJK SC"            # falls back to any CJK font fontconfig finds
WATER, WATER_LT = "#2f6f8f", "#7fb8d4"
STONE, STONE_DK, STONE_LT = "#8a9199", "#5f666e", "#aeb6bf"
X0, X1 = 90, 990                    # river / bridge extent
BED = 1180                          # riverbed line (well above the 1260 band)
WL = 1080                           # water surface
SPRING = 980                        # arch springing line
NARCH = 9
SPAN = (X1 - X0) / NARCH            # 100 px per bay
PW = 26                             # pier width
CROWN = 905                         # arch crown
DECK = 860                          # top of the arch course
WALL_TOP = 760                      # top of the wall body
MERLON = 34


def chip(t, t0, t1, num, title, cn):
    op = window(t, t0, t1)
    if op <= 0:
        return ""
    return (f'<g opacity="{op:.3f}">' + rect(60, 150, 960, 116, "card", sw=3, rx=18, stroke="accent")
            + rect(60, 150, 16, 116, "accent", sw=0, rx=8) + text(104, 198, f"STEP {num}/4", 30, "accent")
            + text(104, 246, title, 40, "ink") + text(990, 200, cn, 34, "gold", anchor="end", font=FCN, weight="normal")
            + '</g>')


def river(t, op):
    """water band with drifting ripple dashes (flow continues through every step)."""
    if op <= 0:
        return ""
    o = [f'<g opacity="{op:.3f}">',
         f'<rect x="{X0-50}" y="{WL}" width="{X1-X0+100}" height="{BED-WL}" fill="{WATER}"/>',
         f'<path d="M {X0-50},{BED} H {X1+50}" stroke="{C["earth_lt"]}" stroke-width="6"/>']
    for r in range(3):
        y = WL + 22 + r * 30
        shift = (t * 70 + r * 37) % 120
        o.append(f'<path d="M {X0-50-120+shift:.1f},{y} H {X1+50}" stroke="{WATER_LT}" stroke-width="3" '
                 f'stroke-dasharray="40 80" opacity="0.8"/>')
    o.append('</g>')
    return "".join(o)


def width_tag(op):
    if op <= 0:
        return ""
    y = WL - 40
    return (f'<g opacity="{op:.3f}"><path d="M {X0},{y} H {X1}" stroke="{C["gold"]}" stroke-width="4"/>'
            f'<path d="M {X0},{y-16} V {y+16} M {X1},{y-16} V {y+16}" stroke="{C["gold"]}" stroke-width="4"/>'
            + text(540, y - 26, "river ≈ 100 m wide", 40, "gold", anchor="middle") + '</g>')


def piers(t):
    """8 piers rise from the bed one after another (STEP 2)."""
    o = []
    for k in range(1, NARCH):
        g = eo((t - 8.8 - (k - 1) * 0.35) / 0.6)
        if g <= 0:
            continue
        cx = X0 + k * SPAN
        top = BED - (BED - SPRING) * g
        o.append(rect(cx - PW / 2, top, PW, BED - top, STONE, sw=2, stroke=STONE_DK))
        # cutwater point upstream (schematic)
        o.append(f'<path d="M {cx-PW/2},{top+6} L {cx},{top-10*g:.1f} L {cx+PW/2},{top+6}" fill="{STONE_LT}" opacity="{g:.3f}"/>')
    # abutments at both banks
    ga = eo((t - 8.4) / 0.6)
    if ga > 0:
        top = BED - (BED - DECK) * ga
        o.append(rect(X0 - 50, top, 50, BED - top, STONE, sw=2, stroke=STONE_DK))
        o.append(rect(X1, top, 50, BED - top, STONE, sw=2, stroke=STONE_DK))
    return "".join(o)


def arches(t):
    """9 arches spring between the piers (STEP 3), drawn as filled spandrel with an arch cut-out."""
    o = []
    n_done = 0
    for k in range(NARCH):
        g = eo((t - 13.4 - k * 0.42) / 0.5)
        if g <= 0:
            continue
        n_done += 1
        xl = X0 + k * SPAN + (PW / 2 if k else 0)
        xr = X0 + (k + 1) * SPAN - (PW / 2 if k < NARCH - 1 else 0)
        r = (xr - xl) / 2
        cx = (xl + xr) / 2
        top = DECK + (SPRING - DECK) * (1 - g)
        # spandrel block minus semicircular-ish opening
        path = (f'M {xl:.1f},{SPRING} L {xl:.1f},{top:.1f} L {xr:.1f},{top:.1f} L {xr:.1f},{SPRING} '
                f'A {r:.1f},{SPRING-CROWN:.1f} 0 0 0 {xl:.1f},{SPRING} Z')
        o.append(f'<path d="{path}" fill="{STONE}" stroke="{STONE_DK}" stroke-width="2" opacity="{g:.3f}"/>')
        # voussoir ring
        o.append(f'<path d="M {xl:.1f},{SPRING} A {r:.1f},{SPRING-CROWN:.1f} 0 0 1 {xr:.1f},{SPRING}" '
                 f'fill="none" stroke="{STONE_LT}" stroke-width="5" opacity="{g:.3f}"/>')
    return "".join(o), n_done


def wall_on_top(t):
    """wall body + battlements walk across from left to right (STEP 4)."""
    g = eo((t - 18.4) / 1.6)
    if g <= 0:
        return ""
    xe = X0 - 50 + (X1 - X0 + 100) * g
    o = [rect(X0 - 50, WALL_TOP, xe - (X0 - 50), DECK - WALL_TOP, C["brick"], sw=3, stroke=C["brick_dk"])]
    for j in range(int((X1 - X0 + 100) / 60)):
        mx = X0 - 50 + j * 60 + 10
        if mx + 34 > xe:
            break
        o.append(rect(mx, WALL_TOP - MERLON, 34, MERLON, C["brick"], sw=2, stroke=C["brick_dk"]))
    # brick courses
    for y in range(WALL_TOP + 25, DECK, 25):
        o.append(f'<path d="M {X0-50},{y} H {xe:.1f}" stroke="{C["brick_dk"]}" stroke-width="1.5"/>')
    return "".join(o)


def counter(t, n):
    a = window(t, 13.6, 19.6, 0.3, 0.5)
    if a <= 0 or n <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + text(540, 700, f"arch {n} of 9", 64, "gold", anchor="middle")
            + text(540, 752, "the river keeps flowing through", 32, "ink_dim", anchor="middle", weight="normal") + '</g>')


def date_card(t):
    a = window(t, 20.6, 23.0, 0.5, 0.5)
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 330, 920, 270, "card", sw=3, rx=18, stroke="gold")
            + text(540, 400, "Jiumenkou, Liaoning · Ming dynasty", 38, "ink", anchor="middle")
            + text(540, 468, "built around 1381", 48, "gold", anchor="middle")
            + text(540, 530, "often described as the only Great Wall", 28, "ink_dim", anchor="middle", weight="normal")
            + text(540, 566, "section built across a river", 28, "ink_dim", anchor="middle", weight="normal")
            + '</g>')


def end_card(t):
    a = eo((t - 23.0) / 0.5) * (1 - eo((t - (END - 0.6)) / 0.6))
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 330, 920, 250, "card", sw=3, rx=18, stroke="accent")
            + text(540, 400, "Walls stop at rivers.", 46, "ink", anchor="middle")
            + text(540, 455, "This one has nine arches.", 40, "gold", anchor="middle")
            + text(540, 515, "Sources: China Daily (2021); TravelChinaGuide", 24, "ink_dim", anchor="middle", weight="normal")
            + text(540, 548, "schematic · not to scale", 24, "ink_dim", anchor="middle", weight="normal")
            + '</g>')


def frame_svg(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>']
    gl = [f'M{x},0 V{H}' for x in range(0, W, 90)] + [f'M0,{y} H{W}' for y in range(0, H, 90)]
    o.append(f'<path d="{" ".join(gl)}" stroke="{C["grid"]}" stroke-width="2"/>')
    a = window(t, 0.0, 3.6, 0.2, 0.3)
    if a > 0:
        o.append(f'<g opacity="{a:.3f}">' + rect(60, 150, 960, 250, "card", sw=3, rx=18, stroke="accent")
                 + text(540, 240, "This Great Wall", 60, "ink", anchor="middle")
                 + text(540, 330, "stands ON a river", 66, "gold", anchor="middle") + '</g>')
    o.append(chip(t, 3.6, 8.4, 1, "A river cuts the wall line", "九江河"))
    o.append(chip(t, 8.4, 13.2, 2, "Stone piers in the riverbed", "桥墩"))
    o.append(chip(t, 13.2, 18.2, 3, "Nine arches let water through", "九门"))
    o.append(chip(t, 18.2, END, 4, "The wall walks across on top", "九门口长城"))
    scene_op = window(t, 3.6, 20.6, 0.4, 0.6)
    keep = window(t, 20.4, END, 0.5, 0.8) * 0.35
    body_op = max(scene_op, keep)
    if body_op > 0:
        arc, n = arches(t)
        o.append(f'<g opacity="{body_op:.3f}">' + river(t, 1.0) + piers(t) + arc + wall_on_top(t) + '</g>')
        o.append(width_tag(window(t, 4.6, 8.6, 0.5, 0.4)))
        o.append(counter(t, n))
    o.append(date_card(t))
    o.append(end_card(t))
    o.append('</svg>')
    return "".join(o)


def render_one(a):
    i, t, p = a
    cairosvg.svg2png(bytestring=frame_svg(t).encode("utf-8"), write_to=p, output_width=W, output_height=H)
    return i


def main():
    out = sys.argv[1]; fdir = os.path.join(out, "frames"); os.makedirs(fdir, exist_ok=True)
    prev = "--preview" in sys.argv
    if prev:
        ts = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
        jobs = [(k, t, os.path.join(out, f"preview_{t:05.2f}.png")) for k, t in enumerate(ts)]
    else:
        jobs = [(i, i / FPS, os.path.join(fdir, f"f_{i:05d}.png")) for i in range(int(DUR * FPS))]
    t0 = time.time()
    with Pool(os.cpu_count()) as pool:
        for _ in pool.imap_unordered(render_one, jobs, chunksize=6): pass
    print(f"rendered {len(jobs)} frames in {time.time()-t0:.1f}s")
    if prev: return
    mp4 = os.path.join(out, "jiumenkou_1080x1920.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-movflags", "+faststart", mp4], check=True)
    print(f"encoded {mp4}; total {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
