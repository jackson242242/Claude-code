#!/usr/bin/env python3
"""arch-M-12: 'Reeds in the wall: the desert Great Wall' (28 s, code-drawn, 1080x1920).
Child Short of M-Long #3 (Great Wall rammed earth + Jiumenkou). INSIDER hook.
hook card -> STEP 1 a gravel/earth layer is laid -> STEP 2 a layer of reeds / branches on top
-> STEP 3 repeat, layer on layer, the wall rises -> STEP 4 date card (Han, Dunhuang area,
commandery set up 111 BC -> 'over 2,000 years') -> sources card. Everything is faded out by
25 s so the routine can cut to its real slug-named photo close.
Facts only from plans/mechanism/great-wall-rammed-earth-jiumenkou/longform-script.md ledger:
G8 (Dunhuang-area Han wall = pounded earth layered with reeds), G9 (Yumen section: gravel,
loess, reeds/branches in layers - say 'branches', not 'tamarisk'), G12 (Dunhuang commandery
111 BC). G10 (Phragmites) and G11 (sand ditch for footprints) are single-sourced -> NOT used.
No layer thicknesses are shown (none double-sourced): the drawing is schematic, not to scale.
HARD: nothing but the background grid below y=1260 (caption band burned by assemble-video.mjs).
Usage: python3 -I render_gw_reeds.py <out_dir> [--preview t1,t2,...]
"""
import os, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_rammed_earth import C, W, H, FPS, text, rect, window, eo  # noqa: E402
import cairosvg  # noqa: E402

DUR = 28.0
END = 25.0
FCN = "WenQuanYi Zen Hei"           # CJK font on the render box (Noto CJK may be absent)
STRAW, STRAW_DK = "#d8c27a", "#a8904a"
GRAVEL, GRAVEL_DOT = "#a98a5c", "#6e5634"
WX0, WX1 = 150, 730                 # wall section x-extent
GROUND = 1180                       # ground line (well above the 1260 caption band)
GH, RH = 66, 20                     # schematic layer heights (NOT to scale)
PAIRS = 7
TOP = GROUND - PAIRS * (GH + RH)    # 578


def chip(t, t0, t1, num, title, cn):
    op = window(t, t0, t1)
    if op <= 0:
        return ""
    return (f'<g opacity="{op:.3f}">' + rect(60, 150, 960, 116, "card", sw=3, rx=18, stroke="accent")
            + rect(60, 150, 16, 116, "accent", sw=0, rx=8) + text(104, 198, f"STEP {num}/4", 30, "accent")
            + text(104, 246, title, 40, "ink") + text(990, 200, cn, 34, "gold", anchor="end", font=FCN, weight="normal")
            + '</g>')


def _rnd(i):
    """deterministic 0..1 pseudo-random (same dots every frame)."""
    x = (i * 2654435761) & 0xFFFFFFFF
    return ((x ^ (x >> 13)) * 1274126177 & 0xFFFFFFFF) / 0xFFFFFFFF


def gravel_layer(y, k, g):
    """earth + gravel layer whose top edge is y; g = 0..1 fill-in progress (drops in from above)."""
    if g <= 0:
        return ""
    off = (1 - g) * -120
    o = [f'<g transform="translate(0,{off:.1f})" opacity="{min(1, g*1.6):.3f}">',
         rect(WX0, y, WX1 - WX0, GH, GRAVEL, sw=3, stroke="earth_dk")]
    for j in range(46):
        rx = WX0 + 12 + _rnd(k * 101 + j) * (WX1 - WX0 - 24)
        ry = y + 10 + _rnd(k * 103 + j * 7) * (GH - 20)
        rr = 4 + _rnd(k * 107 + j * 3) * 6
        o.append(f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="{rr:.1f}" fill="{GRAVEL_DOT}"/>')
    o.append('</g>')
    return "".join(o)


def reed_layer(y, k, g):
    """reed/branch mat whose top edge is y; g = 0..1 (mat rolls out left -> right)."""
    if g <= 0:
        return ""
    xe = WX0 + (WX1 - WX0) * g
    o = [rect(WX0, y, xe - WX0, RH, STRAW, sw=2, stroke=STRAW_DK)]
    for j in range(3):
        yy = y + 5 + j * 5
        jit = _rnd(k * 31 + j) * 30
        o.append(f'<line x1="{WX0+4+jit:.0f}" y1="{yy}" x2="{xe-4:.0f}" y2="{yy}" stroke="{STRAW_DK}" stroke-width="2"/>')
    return "".join(o)


def wall(t):
    """layers appear: pair 0 during steps 1-2, pairs 1..6 during step 3."""
    o = [f'<path d="M 40,{GROUND} H 1040" stroke="{C["earth_lt"]}" stroke-width="6"/>']
    for k in range(PAIRS):
        y_g = GROUND - k * (GH + RH) - GH
        y_r = y_g - RH
        if k == 0:
            gg, rg = eo((t - 3.9) / 1.4), eo((t - 8.9) / 1.6)
        else:
            s = 13.6 + (k - 1) * 0.72
            gg, rg = eo((t - s) / 0.4), eo((t - s - 0.36) / 0.36)
        o.append(gravel_layer(y_g, k, gg))
        o.append(reed_layer(y_r, k, rg))
    return "".join(o)


def labels(t):
    a = window(t, 5.0, 18.4, 0.5, 0.4)
    o = []
    if a > 0:
        o.append(f'<g opacity="{a:.3f}"><path d="M {WX1+10},{GROUND-GH/2:.0f} H {WX1+60}" stroke="{C["accent"]}" stroke-width="4"/>'
                 + text(WX1 + 72, GROUND - GH / 2 - 18, "gravel +", 36, "ink")
                 + text(WX1 + 72, GROUND - GH / 2 + 16, "earth (loess)", 28, "ink_dim", weight="normal") + '</g>')
    b = window(t, 10.0, 18.4, 0.5, 0.4)
    yr = GROUND - GH - RH / 2
    if b > 0:
        o.append(f'<g opacity="{b:.3f}"><path d="M {WX1+10},{yr:.0f} H {WX1+60}" stroke="{STRAW}" stroke-width="4"/>'
                 + text(WX1 + 72, yr - 76, "reeds /", 36, STRAW)
                 + text(WX1 + 72, yr - 34, "branches", 36, STRAW) + '</g>')
    c = window(t, 14.0, 18.4, 0.4, 0.4)
    if c > 0:
        n = min(PAIRS, 1 + max(0, int((t - 13.6) / 0.72) + 1))
        o.append(f'<g opacity="{c:.3f}">' + text(WX1 + 72, TOP + 40, f"layer {n}", 44, "gold")
                 + text(WX1 + 72, TOP + 86, "and again…", 30, "ink_dim", weight="normal") + '</g>')
    s = window(t, 4.2, 18.4, 0.5, 0.4)
    if s > 0:
        o.append(text((WX0 + WX1) / 2, GROUND + 50, "schematic · not to scale", 26, "ink_dim",
                      anchor="middle", weight="normal", op=s))
    return "".join(o)


def date_card(t):
    a = window(t, 18.6, 22.4, 0.6, 0.5)
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 330, 920, 250, "card", sw=3, rx=18, stroke="gold")
            + text(540, 400, "Han dynasty wall, Dunhuang area", 40, "ink", anchor="middle")
            + text(540, 470, "Dunhuang commandery: 111 BC", 44, "gold", anchor="middle")
            + text(540, 535, "→ over 2,000 years in the desert", 32, "ink_dim", anchor="middle", weight="normal")
            + '</g>')


def end_card(t):
    a = eo((t - 22.4) / 0.6) * (1 - eo((t - (END - 0.7)) / 0.7))
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 330, 920, 270, "card", sw=3, rx=18, stroke="accent")
            + text(540, 400, "No bricks. No mortar.", 46, "ink", anchor="middle")
            + text(540, 455, "Earth, gravel, reeds.", 40, "gold", anchor="middle")
            + text(540, 510, "Sources: Silk Road Seattle (Univ. of Washington);", 24, "ink_dim", anchor="middle", weight="normal")
            + text(540, 545, "TravelChinaGuide; China Daily (Gansu, 2025)", 24, "ink_dim", anchor="middle", weight="normal")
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
                 + text(540, 330, "has reeds inside", 66, "gold", anchor="middle") + '</g>')
    o.append(chip(t, 3.6, 8.6, 1, "A layer of gravel + earth", "砂砾层"))
    o.append(chip(t, 8.6, 13.4, 2, "A layer of reeds on top", "芦苇层"))
    o.append(chip(t, 13.4, 18.4, 3, "Repeat, layer on layer", "层层叠压"))
    o.append(chip(t, 18.4, END, 4, "And it is still standing", "汉长城"))
    wall_op = window(t, 3.6, 19.0, 0.3, 0.6)
    if wall_op > 0:
        o.append(f'<g opacity="{wall_op:.3f}">' + wall(t) + labels(t) + '</g>')
    # after step 3 the finished wall stays faintly behind the cards until the fade-out
    keep = window(t, 18.6, END, 0.5, 0.8) * 0.35
    if keep > 0:
        o.append(f'<g opacity="{keep:.3f}">' + wall(t) + '</g>')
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
    mp4 = os.path.join(out, "gw_reeds_1080x1920.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-movflags", "+faststart", mp4], check=True)
    print(f"encoded {mp4}; total {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
