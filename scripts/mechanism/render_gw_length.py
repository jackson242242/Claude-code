#!/usr/bin/env python3
"""arch-M-11: 'The Great Wall isn't all brick: 8,850 of 21,196 km' (28 s, code-drawn).
LENGTH-BREAKDOWN bar angle (M-03 render_rammed_earth.py did the layer-by-layer section):
hook card -> one bar for every surveyed era (21,196 km) builds -> the Ming block (~8,850 km,
about 42%, computed 8,850/21,196 = 41.8%) lights up -> the remainder is labelled
'earlier walls, trenches, natural barriers' (no invented sub-numbers) -> two mini sections
(Ming brick/stone shell over an earth core vs rammed earth) -> survey tags + sources line.
The last ~3 s fade to the plain background for the routine's real slug-named photo close.
Numbers only from plans/mechanism/great-wall-rammed-earth-jiumenkou/longform-script.md ledger:
G1 21,196 km (all eras, walls + trenches + natural barriers), G2 15 provinces/regions,
G3 43,721 sites, G4 Ming ~8,850 km, G5/G16 Ming brick & stone shell over earth/rubble core.
HARD: nothing but the background grid below y=1260 (caption band burned by assemble-video.mjs).
Usage: python3 -I render_gw_length.py <out_dir> [--preview t1,t2,...]
"""
import os, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_rammed_earth import C, W, H, FPS, text, rect, window, eo, cl  # noqa: E402
import cairosvg  # noqa: E402

DUR = 28.0
END = 25.0                    # everything faded out by here -> plain bg for the photo close
TOTAL_KM, MING_KM = 21196, 8850
BX0, BX1 = 80, 1000           # bar extent (to scale: Ming share of 920 px)
BY, BH = 600, 120
MX = BX0 + (BX1 - BX0) * MING_KM / TOTAL_KM
FCN = "WenQuanYi Zen Hei"      # CJK font present on the render box (Noto CJK is not)
PCT = round(100 * MING_KM / TOTAL_KM)   # 42 -> shown as 'about 42%'


def chip(t, t0, t1, num, title, cn):
    op = window(t, t0, t1)
    if op <= 0:
        return ""
    return (f'<g opacity="{op:.3f}">' + rect(60, 150, 960, 116, "card", sw=3, rx=18, stroke="accent")
            + rect(60, 150, 16, 116, "accent", sw=0, rx=8) + text(104, 198, f"STEP {num}/4", 30, "accent")
            + text(104, 246, title, 40, "ink") + text(990, 200, cn, 34, "gold", anchor="end", font=FCN, weight="normal")
            + '</g>')


def bar(t):
    g = eo((t - 3.8) / 2.6)
    if g <= 0:
        return ""
    xe = BX0 + (BX1 - BX0) * g
    o = [rect(BX0, BY, xe - BX0, BH, "earth", sw=4, rx=10)]
    for k in range(1, 12):                     # faint tamped-layer stripes (texture only)
        x = BX0 + k * 80
        if x < xe - 6:
            o.append(f'<line x1="{x}" y1="{BY+8}" x2="{x}" y2="{BY+BH-8}" stroke="{C["earth_dk"]}" stroke-width="3"/>')
    km = int(round(TOTAL_KM * g))
    o.append(text(540, BY - 40, f"{km:,} km", 64, "ink", anchor="middle"))
    lab = eo((t - 6.0) / 0.6)
    if lab > 0:
        o.append(text(540, BY + BH + 60, "every era: walls + trenches + natural barriers", 30, "ink_dim",
                      anchor="middle", weight="normal", op=lab * (1 - eo((t - 12.0) / 0.5))))
    m = eo((t - 8.0) / 1.0)
    if m > 0:                                  # Ming block lights up
        o.append(rect(BX0, BY, MX - BX0, BH, "brick", sw=5, rx=10, stroke="gold", op=m))
        for r in range(1, 3):
            y = BY + r * BH / 3
            o.append(f'<line x1="{BX0+6}" y1="{y:.0f}" x2="{MX-6:.0f}" y2="{y:.0f}" stroke="{C["brick_dk"]}" '
                     f'stroke-width="3" opacity="{m:.3f}"/>')
        o.append(f'<g opacity="{m:.3f}">' + rect(BX0, BY - 230, 520, 120, "card", sw=3, rx=14, stroke="gold")
                 + text(BX0 + 24, BY - 178, "Ming wall ≈ 8,850 km", 40, "gold")
                 + text(BX0 + 24, BY - 132, f"about {PCT}% of the total", 30, "ink_dim", weight="normal")
                 + f'<path d="M {(BX0+MX)/2:.0f},{BY-110} V {BY-8}" stroke="{C["gold"]}" stroke-width="4"/></g>')
    r = eo((t - 12.0) / 1.0)
    if r > 0:                                  # remainder bracket + label
        y = BY + BH + 24
        o.append(f'<g opacity="{r:.3f}"><path d="M {MX+8:.0f},{y} V {y+22} H {BX1} V {y}" fill="none" '
                 f'stroke="{C["accent"]}" stroke-width="5"/>'
                 + text((MX + BX1) / 2, y + 74, "earlier walls,", 38, "ink", anchor="middle")
                 + text((MX + BX1) / 2, y + 120, "trenches, natural barriers", 38, "ink", anchor="middle")
                 + text((MX + BX1) / 2, y + 162, f"the other ~{100-PCT}%", 30, "ink_dim", anchor="middle", weight="normal")
                 + '</g>')
    return "".join(o)


def mini_section(x, y, brick, op):
    """small wall cross-section, 200 x 170, base at y."""
    o = [f'<g opacity="{op:.3f}">']
    if brick:
        o.append(rect(x, y - 170, 200, 170, "brick", sw=4, stroke="brick_edge"))
        for r in range(1, 9):
            yy = y - 170 + r * 19
            o.append(f'<line x1="{x}" y1="{yy}" x2="{x+200}" y2="{yy}" stroke="{C["brick_dk"]}" stroke-width="2"/>')
        o.append(rect(x + 30, y - 145, 140, 145, "earth_dk", sw=3))     # earth/rubble core
    else:
        o.append(rect(x, y - 170, 200, 170, "earth", sw=4, stroke="earth_lt"))
        for r in range(1, 7):
            yy = y - 170 + r * 24.3
            o.append(f'<line x1="{x}" y1="{yy:.0f}" x2="{x+200}" y2="{yy:.0f}" stroke="{C["earth_dk"]}" stroke-width="4"/>')
    o.append('</g>')
    return "".join(o)


def icons(t):
    a = window(t, 16.0, 21.2, 0.8, 0.5)
    if a <= 0:
        return ""
    o = [mini_section(160, 1165, True, a), mini_section(720, 1165, False, a),
         f'<g opacity="{a:.3f}">',
         text(260, 975, "Ming", 36, "gold", anchor="middle"),
         text(260, 1215, "brick & stone shell, earth core", 26, "ink_dim", anchor="middle", weight="normal"),
         text(820, 975, "Earlier", 36, "ink", anchor="middle"),
         text(820, 1215, "rammed earth", 26, "ink_dim", anchor="middle", weight="normal"),
         text(540, 1095, "vs", 40, "ink_dim", anchor="middle"),
         '</g>']
    return "".join(o)


def end_card(t):
    a = eo((t - 21.3) / 0.8) * (1 - eo((t - (END - 0.8)) / 0.8))
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 960, 920, 280, "card", sw=3, rx=18, stroke="accent")
            + text(540, 1020, "One survey, many walls", 44, "ink", anchor="middle")
            + text(540, 1075, "15 provinces/regions · 43,721 sites", 34, "gold", anchor="middle")
            + text(540, 1135, "Source: 2012 national survey,", 26, "ink_dim", anchor="middle", weight="normal")
            + text(540, 1172, "State Administration of Cultural Heritage", 26, "ink_dim", anchor="middle", weight="normal")
            + text(540, 1209, "(via Bloomberg 2012; Wikipedia)", 26, "ink_dim", anchor="middle", weight="normal")
            + '</g>')


def frame_svg(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>']
    gl = [f'M{x},0 V{H}' for x in range(0, W, 90)] + [f'M0,{y} H{W}' for y in range(0, H, 90)]
    o.append(f'<path d="{" ".join(gl)}" stroke="{C["grid"]}" stroke-width="2"/>')
    a = window(t, 0.0, 3.6, 0.2, 0.3)
    if a > 0:
        o.append(f'<g opacity="{a:.3f}">' + rect(60, 150, 960, 250, "card", sw=3, rx=18, stroke="accent")
                 + text(540, 240, "The Great Wall", 60, "ink", anchor="middle")
                 + text(540, 330, "isn't all brick", 66, "gold", anchor="middle") + '</g>')
    o.append(chip(t, 3.6, 7.8, 1, "Every era, one bar", "全部朝代"))
    o.append(chip(t, 7.8, 11.8, 2, "The brick-era Ming wall", "明长城"))
    o.append(chip(t, 11.8, 15.8, 3, "Everything else", "其余部分"))
    o.append(chip(t, 15.8, END, 4, "Two ways to build it", "砖 vs 夯土"))
    fade = 1 - eo((t - (END - 0.8)) / 0.8)
    if fade > 0:
        o.append(f'<g opacity="{fade:.3f}">' + bar(t) + icons(t) + '</g>')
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
    mp4 = os.path.join(out, "gw_length_1080x1920.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-movflags", "+faststart", mp4], check=True)
    print(f"encoded {mp4}; total {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
