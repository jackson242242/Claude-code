#!/usr/bin/env python3
"""arch-M-14: 'No dam across this river - for 2,000 years' (30 s, code-drawn, 1080x1920).
Child Short of M-Long #4 (Dujiangyan). MISCONCEPTION hook (myth: 'big waterworks = a dam').
hook card -> STEP 1 one river, NO dam across it -> STEP 2 the Fish Mouth levee splits it ->
STEP 3 inner river narrow & deep / outer river wide & shallow -> STEP 4 dry season roughly 60%
goes inner, in flood roughly 40% (the rest takes the outer river) -> date card (Li Bing, Qin
governor of Shu, around 256 BC; still waters the Chengdu Plain) -> sources card. Everything is
faded out by 27 s so the routine can cut to its slug-named real Dujiangyan close (no
slug-named footage -> map-format card, per the seed).
Facts only from plans/mechanism/dujiangyan/longform-script.md ledger (2 sources each):
D1 (3rd c. BC, 'around 256 BC', Li Bing), D2 (no dam across the river), D3 (Qin governor of
Shu), D4 (still in use), D5 (Min River -> Chengdu Plain), D6 (Fish Mouth splits inner/outer),
D7 (inner narrow+deep for irrigation; outer wide+shallow for floods), D8 ('roughly' 60/40 dry,
40/60 flood). NOT used: D9 'four-six split' name (medium), D11 distances, any discharge figure.
Plan view is schematic (directions, widths and the levee shape are not to scale).
HARD: nothing but the background grid below y=1260 (caption band burned by assemble-video.mjs).
Usage: python3 -I render_dujiangyan_split.py <out_dir> [--preview t1,t2,...]
"""
import os, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_rammed_earth import C, W, H, FPS, text, rect, window, eo, lerp  # noqa: E402
import cairosvg  # noqa: E402

DUR = 30.0
END = 27.0
def _cjk_font():
    """first CJK family fontconfig knows (Noto CJK if apt installed it, else WenQuanYi)."""
    try:
        fams = subprocess.run(["fc-list", ":lang=zh", "family"], capture_output=True, text=True).stdout
    except OSError:
        return "Noto Sans CJK SC"
    for want in ("Noto Sans CJK SC", "Noto Serif CJK SC", "WenQuanYi Zen Hei"):
        if want in fams:
            return want
    return "Noto Sans CJK SC"


FCN = _cjk_font()
WATER_DEEP, WATER_SH, WATER_LT = "#24607f", "#4f93b5", "#9fd0e6"
LEVEE, LEVEE_DK = "#a8a08c", "#6f6858"
MTN = "#3a2c1c"
RED = "#e0533d"

# plan-view geometry (flow runs top -> bottom); river ends y=1165, butt caps; checked: nothing below y=1260 (< 1260)
SPLIT_Y = 720
MAIN = "M 540,430 C 540,520 540,620 540,{sy}".format(sy=SPLIT_Y)
INNER = "M 505,{sy} C 470,860 330,960 240,1165".format(sy=SPLIT_Y - 10)
OUTER = "M 585,{sy} C 640,860 760,960 850,1165".format(sy=SPLIT_Y - 10)


def chip(t, t0, t1, num, title, cn):
    op = window(t, t0, t1)
    if op <= 0:
        return ""
    return (f'<g opacity="{op:.3f}">' + rect(60, 150, 960, 116, "card", sw=3, rx=18, stroke="accent")
            + rect(60, 150, 16, 116, "accent", sw=0, rx=8) + text(104, 198, f"STEP {num}/4", 30, "accent")
            + text(104, 246, title, 38, "ink") + text(990, 200, cn, 34, "gold", anchor="end", font=FCN, weight="normal")
            + '</g>')


def flood_f(t):
    """0 = dry season, 1 = flood (STEP 4 second half)."""
    return eo((t - 19.6) / 1.0)


def stream(path, width, colour, t, speed, op):
    """a channel drawn as a thick stroke plus drifting flow dashes along it."""
    off = -(t * speed) % 120
    return (f'<g opacity="{op:.3f}">'
            f'<path d="{path}" fill="none" stroke="{C["earth_dk"]}" stroke-width="{width+14:.1f}" stroke-linecap="butt"/>'
            f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="{width:.1f}" stroke-linecap="butt"/>'
            f'<path d="{path}" fill="none" stroke="{WATER_LT}" stroke-width="4" stroke-dasharray="36 84" '
            f'stroke-dashoffset="{off:.1f}" opacity="0.85"/>'
            f'<path d="{path}" fill="none" stroke="{WATER_LT}" stroke-width="3" stroke-dasharray="20 100" '
            f'stroke-dashoffset="{(off+55)%120:.1f}" opacity="0.6" transform="translate({width*0.22:.1f},0)"/>'
            '</g>')


def mountains(op):
    if op <= 0:
        return ""
    pts = [(170, 430, 300, 330, 430, 430), (380, 430, 470, 360, 560, 430), (620, 430, 760, 320, 900, 430)]
    o = [f'<g opacity="{op:.3f}">']
    for a, b, c, d, e, f in pts:
        o.append(f'<path d="M {a},{b} L {c},{d} L {e},{f} Z" fill="{MTN}" stroke="{C["earth_dk"]}" stroke-width="3"/>')
    o.append(text(900, 470, "Min River", 30, "ink_dim", anchor="end", weight="normal"))
    o.append(text(900, 506, "岷江", 28, "ink_dim", anchor="end", font=FCN, weight="normal"))
    o.append('</g>')
    return "".join(o)


def rivers(t, split_g, ff):
    o = []
    main_w = lerp(130, 190, ff)
    o.append(stream(MAIN, main_w, WATER_SH, t, lerp(90, 150, ff), 1.0))
    if split_g > 0:
        # dry: inner carries more (deep), outer a thinner sheet; flood: outer swells
        inner_w = lerp(80, 92, ff)
        outer_w = lerp(70, 170, ff)
        o.append(stream(INNER, inner_w, WATER_DEEP, t, lerp(90, 110, ff), split_g))
        o.append(stream(OUTER, outer_w, WATER_SH, t, lerp(60, 160, ff), split_g))
    return "".join(o)


def no_dam(t):
    """STEP 1: a ghost dam line across the river, crossed out."""
    a = window(t, 4.4, 8.6, 0.4, 0.4)
    if a <= 0:
        return ""
    y = 600
    return (f'<g opacity="{a:.3f}">'
            f'<path d="M 400,{y} H 680" stroke="{C["ink_dim"]}" stroke-width="18" stroke-dasharray="22 14" opacity="0.7"/>'
            f'<path d="M 500,{y-50} L 580,{y+50} M 580,{y-50} L 500,{y+50}" stroke="{RED}" stroke-width="12" stroke-linecap="butt"/>'
            + text(700, y - 6, "no dam", 44, RED) + text(700, y + 40, "across the river", 30, "ink_dim", weight="normal")
            + '</g>')


def fish_mouth(t):
    """STEP 2: the Fish Mouth levee grows downstream from the split point."""
    g = eo((t - 8.8) / 1.4)
    if g <= 0:
        return ""
    tip = SPLIT_Y - 30
    tail = tip + 300 * g
    path = (f'M 545,{tip} C 575,{tip+40} 592,{lerp(tip, tail, 0.5):.1f} 596,{tail:.1f} '
            f'L 494,{tail:.1f} C 498,{lerp(tip, tail, 0.5):.1f} 515,{tip+40} 545,{tip} Z')
    lab = window(t, 9.8, 13.4, 0.4, 0.4)
    return (f'<path d="{path}" fill="{LEVEE}" stroke="{LEVEE_DK}" stroke-width="4"/>'
            + (f'<g opacity="{lab:.3f}">'
               f'<path d="M 552,{tip+20} L 720,{tip-60}" stroke="{C["gold"]}" stroke-width="3"/>'
               + text(730, tip - 70, "Fish Mouth", 40, "gold") + text(730, tip - 28, "鱼嘴 levee", 30, "ink_dim", font=FCN, weight="normal")
               + '</g>' if lab > 0 else ""))


def branch_labels(t):
    a = window(t, 13.6, 17.6, 0.4, 0.4)
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">'
            + text(70, 840, "INNER river", 36, "gold") + text(70, 884, "narrow · deep", 32, "ink", weight="normal")
            + text(70, 924, "→ irrigation", 30, "ink_dim", weight="normal")
            + text(1010, 840, "OUTER river", 36, "gold", anchor="end") + text(1010, 884, "wide · shallow", 32, "ink", anchor="end", weight="normal")
            + text(1010, 924, "→ floods & sand", 30, "ink_dim", anchor="end", weight="normal")
            + '</g>')


def share_card(t, ff):
    a = window(t, 17.6, 22.0, 0.4, 0.5)
    if a <= 0:
        return ""
    inner = lerp(0.60, 0.40, ff)
    x0, bw, y = 110, 860, 1150
    xi = x0 + bw * inner
    season = "DRY SEASON" if ff < 0.5 else "FLOOD SEASON"
    return (f'<g opacity="{a:.3f}">' + rect(60, 1060, 960, 180, "card", sw=3, rx=18, stroke="gold")
            + text(540, 1108, f"{season} · roughly", 32, "gold", anchor="middle")
            + rect(x0, y, xi - x0, 56, WATER_DEEP, sw=2, rx=8) + rect(xi, y, x0 + bw - xi, 56, WATER_SH, sw=2, rx=8)
            + text(x0 + 18, y + 40, f"inner ≈{round(inner*100)}%", 30, "ink")
            + text(x0 + bw - 18, y + 40, f"outer ≈{round((1-inner)*100)}%", 30, "ink", anchor="end")
            + '</g>')


def date_card(t):
    a = window(t, 21.8, 24.4, 0.5, 0.5)
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 330, 920, 280, "card", sw=3, rx=18, stroke="gold")
            + text(540, 400, "Li Bing · Qin governor of Shu", 38, "ink", anchor="middle")
            + text(540, 470, "around 256 BC", 54, "gold", anchor="middle")
            + text(540, 532, "still watering the Chengdu Plain", 30, "ink_dim", anchor="middle", weight="normal")
            + text(540, 574, "都江堰 · Sichuan", 30, "ink_dim", anchor="middle", font=FCN, weight="normal")
            + '</g>')


def end_card(t):
    a = eo((t - 24.4) / 0.5) * (1 - eo((t - (END - 0.6)) / 0.6))
    if a <= 0:
        return ""
    return (f'<g opacity="{a:.3f}">' + rect(80, 330, 920, 250, "card", sw=3, rx=18, stroke="accent")
            + text(540, 400, "No dam. Just a split.", 50, "ink", anchor="middle")
            + text(540, 458, "The river does the sorting.", 38, "gold", anchor="middle")
            + text(540, 516, "Sources: Wikipedia; Sixth Tone; The World of Chinese", 22, "ink_dim", anchor="middle", weight="normal")
            + text(540, 548, "schematic · not to scale", 22, "ink_dim", anchor="middle", weight="normal")
            + '</g>')


def frame_svg(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>']
    gl = [f'M{x},0 V{H}' for x in range(0, W, 90)] + [f'M0,{y} H{W}' for y in range(0, H, 90)]
    o.append(f'<path d="{" ".join(gl)}" stroke="{C["grid"]}" stroke-width="2"/>')
    a = window(t, 0.0, 3.6, 0.2, 0.3)
    if a > 0:
        o.append(f'<g opacity="{a:.3f}">' + rect(60, 150, 960, 250, "card", sw=3, rx=18, stroke="accent")
                 + text(540, 240, "No dam across this river", 58, "ink", anchor="middle")
                 + text(540, 330, "— for 2,000 years", 66, "gold", anchor="middle") + '</g>')
    o.append(chip(t, 3.6, 8.4, 1, "One river — no dam across it", "岷江"))
    o.append(chip(t, 8.4, 13.4, 2, "A 'fish mouth' splits it in two", "鱼嘴"))
    o.append(chip(t, 13.4, 17.6, 3, "Inner: deep · Outer: shallow", "内江 · 外江"))
    o.append(chip(t, 17.6, 22.0, 4, "Dry vs flood: the split flips", "枯水 · 洪水"))
    scene_op = window(t, 3.6, 22.0, 0.4, 0.6)
    keep = window(t, 21.8, END, 0.5, 0.8) * 0.3
    body = max(scene_op, keep)
    if body > 0:
        ff = flood_f(t)
        split_g = eo((t - 9.0) / 1.2)
        o.append(f'<g opacity="{body:.3f}">' + mountains(1.0) + rivers(t, split_g, ff) + fish_mouth(t) + '</g>')
        o.append(no_dam(t))
        o.append(branch_labels(t))
        o.append(share_card(t, ff))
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
    mp4 = os.path.join(out, "dujiangyan_split_1080x1920.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-movflags", "+faststart", mp4], check=True)
    print(f"encoded {mp4}; total {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
