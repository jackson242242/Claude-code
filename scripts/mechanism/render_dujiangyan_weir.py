#!/usr/bin/env python3
"""arch-M-15: 'You'd think a flood wall should be tall - this one is kept low' (30 s, code-drawn, 1080x1920).
Child Short of M-Long #4 (Dujiangyan), MISCONCEPTION hook. Side section through the Flying Sand Weir:
hook card -> STEP 1 the instinct: a tall wall -> STEP 2 low crest, normal water stays in the inner river ->
STEP 3 flood: excess water spills to the outer river and carries sand and stones -> STEP 4 the yearly habit:
dig the bed deep, keep the weir low -> date card (around 256 BC, weir now concrete) -> sources card.
Everything has faded by 27 s for the slug-named real Dujiangyan close (else map-format card).
Ledger rows (plans/mechanism/dujiangyan/longform-script.md, 2 sources each): D1, D4, D10, D17, D18, D24.
NOT used: D11 distance (single source), weir height/length, sediment percentages. Not to scale.
HARD: nothing but the background grid below y=1260 (caption band burned by assemble-video.mjs).
Usage: python3 -I render_dujiangyan_weir.py <out_dir> [--preview t1,t2,...]
"""
import os, shutil, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_rammed_earth import C, W, H, FPS, text, rect, window, eo, lerp  # noqa: E402
from render_dujiangyan_split import FCN, WATER_DEEP, WATER_SH, WATER_LT, LEVEE, LEVEE_DK, RED  # noqa: E402
import cairosvg  # noqa: E402

DUR, END = 30.0, 27.0
BED, BASE = 1080, 1200           # river bed / bottom of drawing
WX0, WX1, CREST = 520, 640, 850  # weir crest span and height
SAND, BEDC = "#d9bf85", "#4a3a2a"


def chip(t, t0, t1, n, title, cn):
    op = window(t, t0, t1)
    if op <= 0:
        return ""
    return (f'<g opacity="{op:.3f}">' + rect(60, 150, 960, 116, "card", sw=3, rx=18, stroke="accent") + rect(60, 150, 16, 116, "accent", sw=0, rx=8)
            + text(104, 198, f"STEP {n}/4", 30, "accent") + text(104, 246, title, 38, "ink")
            + text(990, 200, cn, 34, "gold", anchor="end", font=FCN, weight="normal") + '</g>')


def level(t):
    """water surface (y) in the inner river: normal 930, flood 800 (above the crest)."""
    up1 = eo((t - 4.6) / 1.6) * (1 - eo((t - 8.2) / .8))          # step 1 flood behind the tall wall
    up3 = eo((t - 13.0) / 1.4) * (1 - eo((t - 18.2) / 1.0))       # step 3 flood over the low weir
    return 930 - 330 * up1 - 118 * up3, up3


def scene(t):
    lvl, spill = level(t)
    dig = eo((t - 19.2) / 1.8)
    silt = lerp(70, 8, dig)
    o = [rect(40, BED, 1000, BASE - BED, BEDC, sw=3),
         rect(40, lvl, WX0 + 10 - 40, BED - lvl, WATER_DEEP, sw=0),
         rect(WX1 + 20, lerp(1000, 940, spill), 380, BED - lerp(1000, 940, spill), WATER_SH, sw=0),
         rect(40, BED - silt, WX0 - 60, silt, SAND, sw=0)]
    for k in range(4):   # surface ripples
        x = 60 + (t * 60 + k * 120) % 400
        o.append(f'<path d="M {x:.0f},{lvl + 22:.0f} h 46" stroke="{WATER_LT}" stroke-width="4" opacity="0.8"/>')
    if spill > .05:
        o.append(f'<path d="M {WX0 - 40},{lvl + 14:.0f} C {WX0 + 60},{lvl + 6:.0f} {WX1 + 50},{CREST - 10} {WX1 + 90},980" fill="none" '
                 f'stroke="{WATER_LT}" stroke-width="{34 * spill:.1f}" opacity="0.9"/>')
        for k in range(18):
            p = (t * .5 + k * .173) % 1
            if p < .5:
                x, y = lerp(200, WX0 + 60, p * 2), lerp(1040 - (k % 5) * 20, lvl + 16, (p * 2) ** 1.5)
            else:
                q = p * 2 - 1
                x, y = lerp(WX0 + 60, WX1 + 130 + (k % 4) * 30, q), lerp(lvl + 16, 1060, q ** 1.6)
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{7 + k % 4 * 2}" fill="{SAND}" stroke="{LEVEE_DK}" stroke-width="2" opacity="{spill:.2f}"/>')
    o.append(f'<path d="M {WX0 - 30},{BED} L {WX0},{CREST} L {WX1},{CREST} L {WX1 + 60},{BED} Z" fill="{LEVEE}" stroke="{LEVEE_DK}" stroke-width="5"/>')
    tall = window(t, 3.8, 9.0, .6, .8)   # the instinct: a tall wall (ghost), then crossed out
    if tall > 0:
        o.append(f'<g opacity="{tall:.3f}">' + rect(WX0, 520, WX1 - WX0, CREST - 520, "#8a7f6a", sw=5, stroke="ink_dim")
                 + text(680, 570, "tall wall:", 42, "ink") + text(680, 620, "holds everything in", 34, "ink", weight="normal")
                 + text(680, 664, "— sand too", 34, "gold") + '</g>')
        x = window(t, 6.8, 9.0, .4, .8)
        o.append(f'<path d="M {WX0 - 30},560 L {WX1 + 30},800 M {WX1 + 30},560 L {WX0 - 30},800" stroke="{RED}" stroke-width="16" opacity="{x:.3f}"/>')
    lab = window(t, 9.0, 22.6, .4, .5)
    o.append(f'<g opacity="{lab:.3f}">' + text(60, 1150, "inner river", 34, "ink") + text(1020, 1150, "outer river", 34, "ink", anchor="end") + '</g>')
    a = window(t, 9.4, 13.0, .4, .4)
    if a > 0:
        o.append(f'<g opacity="{a:.3f}">' + f'<path d="M 580,840 V 720" stroke="{C["gold"]}" stroke-width="4"/>'
                 + text(580, 640, "Flying Sand Weir", 44, "gold", anchor="middle") + text(580, 694, "飞沙堰", 36, "ink", anchor="middle", font=FCN, weight="normal")
                 + text(270, 880, "normal: stays in", 34, "ink", anchor="middle") + '</g>')
    b = window(t, 14.4, 18.2, .4, .4)
    if b > 0:
        o.append(f'<g opacity="{b:.3f}">' + text(540, 600, "Flood: the extra spills out", 46, "gold", anchor="middle")
                 + text(540, 656, "and takes sand and stones with it", 36, "ink", anchor="middle", weight="normal") + '</g>')
    c = window(t, 18.8, 22.6, .4, .5)
    if c > 0:
        o.append(f'<g opacity="{c:.3f}">' + rect(80, 440, 920, 260, "card", sw=3, rx=18, stroke="gold")
                 + text(540, 530, "深淘滩，低作堰", 68, "ink", anchor="middle", font=FCN, weight="normal")
                 + text(540, 600, "Dig the bed deep,", 42, "gold", anchor="middle") + text(540, 656, "keep the weir low.", 42, "gold", anchor="middle"))
        for k in range(3):
            y = 1010 - 60 * ((t * .8 + k * .33) % 1)
            o.append(f'<path d="M {130 + k * 130},{y:.0f} v -50 m -16,18 l 16,-18 l 16,18" fill="none" stroke="{SAND}" stroke-width="8"/>')
        o.append('</g>')
    return "".join(o)


def frame_svg(t):
    grid = " ".join([f'M{x},0 V{H}' for x in range(0, W, 90)] + [f'M0,{y} H{W}' for y in range(0, H, 90)])
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{C["bg"]}"/>'
         f'<path d="{grid}" stroke="{C["grid"]}" stroke-width="2"/>']
    a = 1.0 if t < 3.3 else window(t, 0, 3.7, .01, .4)
    if a > 0:
        o.append(f'<g opacity="{a:.3f}">' + rect(60, 150, 960, 290, "card", sw=3, rx=18, stroke="accent")
                 + text(540, 236, "Flood walls should be tall?", 56, "ink", anchor="middle") + text(540, 322, "This one is kept LOW", 66, "gold", anchor="middle")
                 + text(540, 396, "on purpose — for 2,000 years", 44, "ink", anchor="middle") + '</g>')
    o += [chip(t, 3.7, 9.0, 1, "The instinct: build it tall", "高墙?"), chip(t, 9.0, 13.0, 2, "Low crest: normal water stays", "平时"),
          chip(t, 13.0, 18.4, 3, "Flood: water and sand spill out", "洪水"), chip(t, 18.4, 22.8, 4, "Every dry season: dig, don't raise", "岁修")]
    body = max(window(t, 0, 22.8, .01, .6), window(t, 22.2, END, .5, .8) * .25)
    if body > 0:
        o.append(f'<g opacity="{body:.3f}">' + scene(t) + '</g>')
    d = window(t, 22.8, END, .5, .6)
    if d > 0:
        o.append(f'<g opacity="{d:.3f}">' + rect(80, 330, 920, 330, "card", sw=3, rx=18, stroke="gold")
                 + text(540, 410, "Dujiangyan, Sichuan", 50, "ink", anchor="middle") + text(540, 474, "begun around 256 BC · still working", 38, "gold", anchor="middle")
                 + text(540, 530, "The weir is concrete now. Same idea.", 34, "ink", anchor="middle", weight="normal")
                 + text(540, 590, "Sources: Wikipedia; Sustainability 12:2431 (MDPI); ADB", 24, "ink_dim", anchor="middle", weight="normal")
                 + text(540, 628, "schematic · not to scale", 24, "ink_dim", anchor="middle", weight="normal") + '</g>')
    return "".join(o) + '</svg>'


def render_one(a):
    cairosvg.svg2png(bytestring=frame_svg(a[0]).encode("utf-8"), write_to=a[1], output_width=W, output_height=H)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out, t0 = sys.argv[1], time.time()
    fdir = os.path.join(out, "frames")
    os.makedirs(fdir, exist_ok=True)
    with Pool(os.cpu_count()) as pool:
        if "--preview" in sys.argv:
            ts = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
            pool.map(render_one, [(t, os.path.join(out, f"preview_{t:05.2f}.png")) for t in ts])
            return
        pool.map(render_one, [(i / FPS, os.path.join(fdir, f"f_{i:05d}.png")) for i in range(int(DUR * FPS))], chunksize=8)
    mp4 = os.path.join(out, "dujiangyan_weir_1080x1920.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f_%05d.png"), "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], check=True)
    shutil.rmtree(fdir)
    print(f"{mp4}: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
