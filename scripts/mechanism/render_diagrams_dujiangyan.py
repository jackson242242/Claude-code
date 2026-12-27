#!/usr/bin/env python3
"""Code-drawn 16:9 diagrams for M-Long #4 "Dujiangyan" (2027-01-08). No footage, no AI imagery.

Spec: automation/youtube/plans/mechanism/dujiangyan/scenes.json; every on-screen number/label comes from
longform-script.md section 2 (ledger D1-D8, D10, D12-D24; D22 re-sourced 2026-12-27). NOT drawn: D9 'four-six split' name,
D11 weir distance (no second source found), Bottle-Neck length/height, sediment percentages.
  S1-problem       12 s  plan: Min River onto the Chengdu Plain; flood / drought
  S2-fish-mouth    18 s  plan: levee splits the river; dry ~60 % inner, flood ~40 % inner ('roughly')
  S3-flying-sand   16 s  plan + side section: low weir spills excess water and sand to the outer river
  S4-bottle-neck   16 s  plan: ~20 m throat through Mount Yulei; excess backs up and spills over the weir
  S5-materials     16 s  bamboo baskets, wooden tripods, yearly dredge, maxim, stone gauge figure
  S6-still-working 12 s  recap plan: ~670,000 ha, UNESCO 2000, 2008 crack
Plan views are schematic, NOT to scale (tagged). Nothing essential below y=920 (burned subtitles).
Output: <out_dir>/<scene>.mp4 (1920x1080, 30 fps, no audio) + <scene>_still.png.
Usage: python3 -I scripts/mechanism/render_diagrams_dujiangyan.py <out_dir> [all|<scene> ...] [--preview t1,t2,...]
"""
import math, os, shutil, subprocess, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_diagrams_greatwall import (C, FPS, W, H, head, title_block, path, line, arrow, pill, card, fade,  # noqa: E402
                                       finish, text, rect, eo)
from render_dujiangyan_split import FCN  # noqa: E402
import cairosvg  # noqa: E402

DEEP, SHAL, LIGHT = "#24607f", "#4f93b5", "#9fd0e6"
PLAIN, PLAIN_LT, ROCK, ROCK_LT, LEVEE = "#2f3a1c", "#6f8a3a", "#4a3a2a", "#7a6248", "#a8a08c"
SX, SY = 640, 500        # split point (Fish Mouth tip)


def mix(a, b, f): return a + (b - a) * f


def cn(x, y, s, fs, col="ink_dim", anchor="start", op=1.0):
    return text(x, y, s, fs, col, anchor=anchor, font=FCN, weight="normal", op=op)


def flow(d, w, col, t, speed=90, op=1.0):
    """channel: bank stroke + water stroke + drifting dashes; the flow runs along the path direction."""
    off = -(t * speed) % 120
    return (f'<g opacity="{op:.3f}" fill="none"><path d="{d}" stroke="{C["earth_dk"]}" stroke-width="{w + 14:.1f}"/>'
            f'<path d="{d}" stroke="{col}" stroke-width="{w:.1f}"/>'
            f'<path d="{d}" stroke="{LIGHT}" stroke-width="4" stroke-dasharray="36 84" stroke-dashoffset="{off:.1f}" opacity="0.8"/></g>')


def tag_scale():
    return text(W - 60, 92, "schematic · not to scale", 22, "ink_dim", anchor="end", weight="normal")


def peaks(op=1.0):
    return "".join(path(f"M {a},{b} L {a + 90},{b - 130} L {a + 180},{b} Z", ROCK, 3, ROCK_LT, op)
                   for a, b in ((60, 440), (170, 400), (60, 560)))


MAIN = f"M 60,620 C 260,640 420,{SY + 10} {SX},{SY}"
OUTER = f"M {SX - 10},{SY + 12} C 860,600 1000,800 1180,860 S 1600,880 1920,880"
INNER = f"M {SX - 10},{SY - 8} C 860,440 1040,470 1330,470"


def base(t, ff=0.0, split=1.0, inner_end=True):
    """shared plan view: main river -> levee -> inner (upper) + outer (lower) channels."""
    o = [peaks(), flow(MAIN, mix(92, 124, ff), SHAL, t, mix(80, 150, ff))]
    if split > 0:
        o.append(flow(OUTER, mix(50, 122, ff), SHAL, t, mix(60, 160, ff), split))
        o.append(flow(INNER, mix(66, 76, ff), DEEP, t, mix(80, 110, ff), split))
    return "".join(o)


def levee(g=1.0):
    if g <= 0:
        return ""
    e = 1.0 * g
    x2 = SX + 40 + 500 * e
    return path(f"M {SX + 24},{SY + 4} C {SX + 90},{SY - 18} {mix(SX, x2, .5):.0f},{SY - 2} {x2:.0f},{SY + 18} "
                f"L {x2:.0f},{SY + 60 + 60 * e:.0f} C {mix(SX, x2, .55):.0f},{SY + 60 + 30 * e:.0f} {SX + 110},{SY + 46} {SX + 24},{SY + 4} Z",
                LEVEE, 4, "stone_dk")


# ------------------------------------------------------------------ S1 the problem (D1 D3 D5)
def s1_frame(t):
    f = eo((t - 4.0) / .8) * (1 - eo((t - 6.8) / .8))
    dry = eo((t - 7.4) / .8)
    o = [head(), path("M 900,300 L 1860,300 L 1860,900 L 760,900 Z", PLAIN, 3, PLAIN_LT, fade(t, .8)), peaks(),
         title_block("One river, two problems", "too much water — then too little", "The Min River leaves the mountains at the edge of the plain")]
    d = "M 60,620 C 400,640 620,520 900,560 S 1500,700 1860,660"
    o.append(flow(d, mix(mix(90, 210, f), 26, dry), SHAL, t, mix(90, 170, f)))
    a = fade(t, 1.2)
    o += [text(230, 760, "Min River", 36, "gold", op=a), cn(230, 802, "岷江", 30, op=a),
          text(1800, 370, "Chengdu Plain", 40, "ink", anchor="end", op=a), cn(1800, 414, "成都平原", 30, anchor="end", op=a)]
    if f > 0:
        o.append(text(1330, 480, "WET MONTHS: FLOOD", 44, "gold", anchor="middle", op=f))
    if dry > 0:
        o.append(text(1330, 480, "DRY MONTHS: SHORTAGE", 44, "accent", anchor="middle", op=dry))
    o.append(card(1060, 770, 740, 116, [("Li Bing · Qin governor of Shu", 36, "ink", "bold"), ("around 256 BC", 34, "gold", "bold")], fade(t, 9.0)))
    o.append(tag_scale())
    return finish(o)


# ------------------------------------------------------------------ S2 Fish Mouth (D2 D6 D7 D8)
def s2_frame(t):
    ff = eo((t - 12.6) / 1.0)
    split = eo((t - 2.4) / 1.4)
    o = [head(), title_block("Piece 1: the Fish Mouth", "split the river, don't block it", "A levee with a pointed head stands mid-stream"),
         base(t, ff, split), levee(eo((t - 1.6) / 1.4))]
    a = fade(t, 3.4)
    o += [line(SX + 40, SY - 6, SX + 40, 372, "gold", 3, a), text(SX + 54, 380, "Fish Mouth", 38, "gold", op=a),
          cn(SX + 310, 380, "鱼嘴", 34, op=a)]
    b = fade(t, 5.4)
    o += [text(1370, 450, "INNER river", 38, "gold", op=b), text(1370, 494, "narrow · deep → irrigation", 30, "ink", weight="normal", op=b),
          text(560, 800, "OUTER river", 38, "gold", op=b), text(560, 844, "wide · shallow → floods", 30, "ink", weight="normal", op=b)]
    c = fade(t, 8.2)
    if c > 0:
        s = mix(.60, .40, ff)
        x0, w, y = 1240, 580, 690
        flood = ff >= .5
        o.append(f'<g opacity="{c:.3f}">' + rect(x0 - 30, y - 90, w + 60, 180, "card", 3, 16, stroke="gold")
                 + text(x0, y - 38, "FLOOD — roughly" if flood else "DRY SEASON — roughly", 32, "gold")
                 + rect(x0, y, w * s, 60, DEEP, 2) + rect(x0 + w * s, y, w * (1 - s), 60, SHAL, 2)
                 + text(x0 + 14, y + 42, f"inner {round(s * 100)}%", 30, "ink")
                 + text(x0 + w - 14, y + 42, f"outer {round((1 - s) * 100)}%", 30, "outline", anchor="end") + '</g>')
    o.append(tag_scale())
    return finish(o)


# ------------------------------------------------------------------ S3 Flying Sand Weir (D10 D24)
def s3_frame(t):
    ff = eo((t - 5.0) / 1.2)
    o = [head(), title_block("Piece 2: the Flying Sand Weir", "a wall kept low on purpose", "It sits between the inner and the outer river"), base(t, ff), levee()]
    # low weir closes the gap between levee end and the far bank
    a = fade(t, 1.6)
    o += [rect(1186, 516, 150, 26, LEVEE, 4, op=a, stroke="stone_dk"), text(1370, 556, "Feishayan", 36, "gold", op=a), cn(1370, 598, "飞沙堰", 32, op=a),
          text(1370, 470, "inner river", 30, "ink", weight="normal", op=a), text(560, 800, "outer river", 30, "ink", weight="normal", op=a)]
    if ff > 0:
        for k in range(4):
            x = 1200 + k * 36
            o.append(arrow(x, 500, x - 10, 760, ff, "water_light", 7, 20))
        for k in range(16):
            p = ((t * .45 + k * .137) % 1)
            o.append(f'<circle cx="{1200 + (k * 37) % 120 - 14 * p:.1f}" cy="{500 + 290 * p:.1f}" r="{5 + k % 4}" fill="{C["sand"]}" opacity="{ff * .95:.2f}"/>')
        o.append(text(1370, 652, "water + sand + stones", 30, "sand", op=ff))
    s = fade(t, 8.0)
    if s > 0:   # side section inset
        x, y = 90, 640
        lvl = mix(800, 744, eo((t - 9.4) / 1.4))
        o.append(f'<g opacity="{s:.3f}">' + rect(x - 20, y + 60, 430, 186, "card", 3, 16, stroke="gold") + text(x, y + 98, "SIDE VIEW", 24, "ink_dim")
                 + rect(x, lvl, 190, 868 - lvl, DEEP, 0) + rect(x + 236, 826, 150, 42, SHAL, 0)
                 + path(f"M {x + 176},868 L {x + 190},752 L {x + 224},752 L {x + 250},868 Z", LEVEE, 3, "stone_dk")
                 + (path(f"M {x + 180},{lvl + 6:.0f} C {x + 230},{lvl + 4:.0f} {x + 250},790 {x + 262},836", "none", 14, "water_light") if lvl < 758 else "")
                 + text(x + 230, y + 98, "low crest", 24, "gold") + '</g>')
    o.append(card(1370, 674, 500, 140, [("Too high? It spills over.", 32, "gold", "bold"), ("Low water? It stays in.", 32, "ink", "bold"),
                                       ("Today the weir is concrete.", 26, "ink_dim", "normal")], fade(t, 11.6)))
    o.append(tag_scale())
    return finish(o)


# ------------------------------------------------------------------ S4 Bottle Neck (D12 D13 D14)
def s4_frame(t):
    ff = eo((t - 8.6) / 1.0)
    o = [head(), title_block("Piece 3: the Bottle Neck", "a gap cut through a mountain", "Baopingkou — the narrow mouth of the irrigation channel"),
         path("M 1420,250 L 1900,250 L 1900,760 L 1420,760 Z", PLAIN, 3, PLAIN_LT)]
    # canals on the plain
    cg = fade(t, 4.6)
    for k, y in enumerate((300, 390, 480, 570, 660)):
        o.append(flow(f"M 1440,470 C 1560,470 1600,{y} 1900,{y}", 14, DEEP, t + k, 70, cg))
    o += [base(t, ff), levee(), rect(1186, 516, 150, 26, LEVEE, 4, stroke="stone_dk")]
    # rock mass with the cut
    o.append(path("M 1300,262 L 1450,250 L 1470,446 L 1330,446 Z", ROCK, 4, ROCK_LT))
    o.append(path("M 1336,496 L 1470,496 L 1450,700 L 1350,690 Z", ROCK, 4, ROCK_LT))
    if eo((t - 2.0) / 1.0) < 1:
        o.append(rect(1332, 440, 138, 62, ROCK, 0, op=1 - eo((t - 2.0) / 1.0)))
    o.append(flow("M 1320,470 L 1460,470", 40, DEEP, t, 90, fade(t, 2.6)))
    a = fade(t, 1.0)
    o += [text(1290, 330, "Mount Yulei", 34, "ink", anchor="end", op=a), cn(1290, 372, "玉垒山", 30, anchor="end", op=a)]
    b = fade(t, 3.4)
    o += [line(1400, 440, 1400, 500, "gold", 5, b), line(1386, 446, 1414, 446, "gold", 5, b), line(1386, 494, 1414, 494, "gold", 5, b),
          text(1492, 802, "about 20 m wide", 40, "gold", op=b), line(1400, 500, 1488, 780, "gold", 3, b)]
    if ff > 0:
        for k in range(3):
            o.append(arrow(1290 - k * 34, 486, 1262 - k * 34, 740, ff, "water_light", 7, 20))
        o.append(text(620, 396, "flood: excess backs up and spills", 28, "ink", op=ff))
    o.append(card(90, 700, 640, 150, [("Cut with fire + cold water,", 32, "ink", "bold"), ("according to tradition", 32, "gold", "bold"),
                                     ("reportedly about eight years of work", 26, "ink_dim", "normal")], fade(t, 11.4)))
    o.append(tag_scale())
    return finish(o)


# ------------------------------------------------------------------ S5 materials + yearly dig (D15-D19)
def s5_frame(t):
    o = [head(), title_block("Bamboo, stones — and a yearly dig", "cheap parts, replaced often", "Materials and upkeep, side view")]
    # bamboo basket (zhulong)
    g = eo((t - .8) / 1.2)
    x, y = 100, 380
    o.append(rect(x, y, 560 * g, 120, "#6b5a2a", 4, 60, stroke="straw"))
    n = int(eo((t - 1.8) / 2.0) * 13)
    for k in range(n):
        o.append(f'<ellipse cx="{x + 50 + k * 38}" cy="{y + 60 + (k % 3 - 1) * 24}" rx="24" ry="19" fill="{C["stone"]}" stroke="{C["stone_dk"]}" stroke-width="3"/>')
    if g >= 1:
        for k in range(17):
            o.append(line(x + 30 + k * 30, y + 6, x + 56 + k * 30, y + 114, "straw", 3, .75) + line(x + 56 + k * 30, y + 6, x + 30 + k * 30, y + 114, "straw", 3, .75))
    a = fade(t, 2.2)
    o += [text(x, 552, "Bamboo baskets of stones", 34, "gold", op=a), cn(x + 535, 552, "竹笼", 32, op=a)]
    # tripods (macha)
    b = fade(t, 4.4)
    for k in range(3):
        cx = 180 + k * 200
        o += [line(cx, 640, cx - 76, 800, "branch_lt", 14, b), line(cx, 640, cx + 76, 800, "branch_lt", 14, b), line(cx, 640, cx + 8, 806, "branch_lt", 12, b),
              line(cx - 50, 750, cx + 50, 750, "branch_lt", 9, b)]
    o += [text(x, 868, "Wooden tripods hold the line", 34, "gold", op=b), cn(x + 580, 868, "杩槎", 32, op=b)]
    # riverbed dredge
    c = fade(t, 6.8)
    if c > 0:
        dig = eo((t - 7.6) / 2.0)
        bx, bw, floor = 820, 1000, 610
        silt = mix(80, 14, dig)
        o.append(f'<g opacity="{c:.3f}">' + rect(bx, floor, bw, 50, ROCK, 3, stroke=ROCK_LT) + rect(bx, floor - silt, bw, silt, "sand_dk", 0)
                 + text(bx, 400, "Every dry season: dig out the silt", 36, "gold")
                 + text(bx + bw / 2, floor + 36, "riverbed", 26, "ink_dim", anchor="middle", weight="normal") + '</g>')
        if dig > .1:
            for k in range(4):
                o.append(arrow(bx + 150 + k * 230, 540, bx + 150 + k * 230, 450, min(1, dig * 1.3), "sand", 7, 20, c))
    m = fade(t, 10.0)
    if m > 0:
        o.append(f'<g opacity="{m:.3f}">' + rect(820, 700, 640, 190, "card", 3, 16, stroke="gold") + cn(1140, 764, "深淘滩，低作堰", 50, "ink", anchor="middle")
                 + text(1140, 818, "Dig the bed deep,", 32, "gold", anchor="middle") + text(1140, 860, "keep the weir low.", 32, "gold", anchor="middle") + '</g>')
    s = fade(t, 12.0)
    if s > 0:   # stone gauge figure
        o.append(f'<g opacity="{s:.3f}">' + rect(1500, 700, 340, 190, "card", 3, 16, stroke="accent")
                 + f'<circle cx="1560" cy="742" r="20" fill="{C["stone"]}"/>' + path("M 1530,772 L 1590,772 L 1600,872 L 1520,872 Z", "stone", 3, "stone_dk")
                 + line(1516, 780, 1606, 780, "water_light", 4) + line(1516, 852, 1606, 852, "water_light", 4)
                 + text(1622, 752, "stone gauge", 26, "gold") + text(1622, 790, "statue of", 26, "ink", weight="normal")
                 + text(1622, 826, "Li Bing", 26, "ink", weight="normal") + text(1622, 866, "found 1974", 24, "ink_dim", weight="normal") + '</g>')
    return finish(o)


# ------------------------------------------------------------------ S6 still working (D4 D20 D21 D23)
def s6_frame(t):
    g = eo((t - .8) / 1.6)
    o = [head(), title_block("Still working", "2,000+ years later", "The same three pieces"),
         path("M 1420,250 L 1900,250 L 1900,760 L 1420,760 Z", PLAIN, 3, PLAIN_LT)]
    for k, y in enumerate((300, 390, 480, 570, 660)):
        o.append(flow(f"M 1440,470 C 1560,470 1600,{y} 1900,{y}", 16, DEEP, t + k, 70, g))
    o += [base(t), levee(), rect(1186, 516, 150, 26, LEVEE, 4, stroke="stone_dk"), path("M 1330,300 L 1450,290 L 1470,446 L 1330,446 Z", ROCK, 4, ROCK_LT),
          path("M 1336,496 L 1470,496 L 1450,620 L 1350,612 Z", ROCK, 4, ROCK_LT), flow("M 1320,470 L 1460,470", 40, DEEP, t)]
    for k, (lx, ly, s) in enumerate(((SX + 10, 410, "1 split"), (1330, 596, "2 spill"), (1310, 410, "3 pinch"))):
        o.append(pill(lx, ly - 34, s, 30, "gold", fade(t, 2.0 + k * .7), anchor="end" if k else "start"))
    q = fade(t, 5.0)
    o.append(path(f"M {SX + 44},{SY - 4} l 16,18 l -8,12 l 18,16", "none", 6, "#e0533d", q))
    o.append(text(300, 740, "2008 earthquake: cracked,", 30, "ink", op=q) + text(300, 780, "kept working, repaired", 30, "gold", op=q))
    o.append(line(SX + 50, SY + 30, 600, 706, "#e0533d", 3, q))
    o.append(card(1000, 780, 340, 106, [("≈ 670,000 ha", 36, "gold", "bold"), ("irrigated today", 26, "ink", "normal")], fade(t, 7.0)))
    o.append(card(1370, 780, 500, 106, [("UNESCO 2000 · ICID 2018", 30, "gold", "bold"), ("World Heritage · irrigation heritage", 24, "ink", "normal")], fade(t, 8.2)))
    o.append(tag_scale())
    return finish(o)


SCENES = {"S1-problem": (s1_frame, 12), "S2-fish-mouth": (s2_frame, 18), "S3-flying-sand": (s3_frame, 16),
          "S4-bottle-neck": (s4_frame, 16), "S5-materials": (s5_frame, 16), "S6-still-working": (s6_frame, 12)}


def render_one(a):
    name, t, p = a
    cairosvg.svg2png(bytestring=SCENES[name][0](t).encode("utf-8"), write_to=p, output_width=W, output_height=H)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    out, prev = args[0], None
    if "--preview" in args:
        i = args.index("--preview")
        prev = [float(x) for x in args[i + 1].split(",")]
        args = args[:i] + args[i + 2:]
    names = args[1:]
    if names in ([], ["all"]):
        names = list(SCENES)
    bad = [n for n in names if n not in SCENES]
    if bad:
        sys.exit(f"unknown scene(s) {bad}; choose all or {list(SCENES)}")
    os.makedirs(out, exist_ok=True)
    with Pool(os.cpu_count()) as pool:
        if prev:
            pool.map(render_one, [(n, t, os.path.join(out, f"{n}_preview_{t:05.2f}.png")) for n in names for t in prev])
            return
        for n in names:
            fd = os.path.join(out, n + "_frames")
            os.makedirs(fd, exist_ok=True)
            cnt = SCENES[n][1] * FPS
            pool.map(render_one, [(n, i / FPS, os.path.join(fd, f"f_{i:05d}.png")) for i in range(cnt)], chunksize=8)
            mp4 = os.path.join(out, n + ".mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fd, "f_%05d.png"), "-c:v", "libx264",
                            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", mp4], check=True)
            shutil.copy(os.path.join(fd, f"f_{cnt - 1:05d}.png"), os.path.join(out, n + "_still.png"))
            shutil.rmtree(fd)
            print(n, cnt, "frames ->", mp4, flush=True)


if __name__ == "__main__":
    main()
