#!/usr/bin/env python3
"""Code-drawn 16:9 diagrams for M-Long #3 "Great Wall rammed earth + Jiumenkou" (no footage, no AI imagery).

Spec: automation/youtube/plans/mechanism/great-wall-rammed-earth-jiumenkou/scenes.json; every on-screen
number/label comes from longform-script.md section 2 (fact ledger G1-G6, G8, G9, G11, G14, G16-G23) and
respects its section-0 honesty notes (no "% earth", no "21,000 km of wall", no UNESCO/original/"only" about
Jiumenkou, no rammed-earth layer thickness, "branches" not "tamarisk").
  S1-length-blocks       12 s  horizontal bar: 21,196 km all eras -> Ming ~8,850 km block + the rest (no sub-numbers)
  S2-rammed-earth        18 s  side section: formwork -> fill -> tamp (x3, layer counter) -> raise boards -> next course
  S3-desert-reed-layers  16 s  section of gravel/sandy soil + reed + branch layers, plan inset: sand ditch + footprints
  S4-ming-shell          14 s  section (earth/rubble core, brick shell) + elevation (hollow watchtower rises)
  S5-jiumenkou           18 s  side elevation: river, granite slab bed, 8 piers / 9 arches, brick wall on top
Pattern = render_diagrams_fcdrain.py (SVG -> cairosvg -> PNG frames -> ffmpeg, multiprocessing Pool);
palette C{} + text/rect helpers = render_rammed_earth.py (extended with stone/water colours here).
Subtitles are burned later, so nothing essential is drawn below y=920 (bottom 160 px = caption band).
Output: <out_dir>/<scene>.mp4 (1920x1080, 30 fps, H.264 yuv420p, no audio) + <scene>_still.png (last frame).
Usage: python3 -I scripts/mechanism/render_diagrams_greatwall.py <out_dir>
         [all|S1-length-blocks|S2-rammed-earth|S3-desert-reed-layers|S4-ming-shell|S5-jiumenkou] [--preview t1,t2,...]
"""
import math, os, shutil, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_rammed_earth import C, FPS, text, rect, eo, cl  # noqa: E402
import cairosvg  # noqa: E402

W, H = 1920, 1080
SAFE_Y = 920                       # keep essential content above this (burned subtitles below)
BRAND = "China Travel Expert · diagram drawn by us"
C.update({
    "stone": "#b9b2a4", "stone_dk": "#7d7567", "stone_lt": "#dcd5c6", "granite": "#9aa0a6", "granite_dk": "#62686e",
    "water": "#3fa9d6", "water_deep": "#1f6f99", "water_light": "#8fdcff",
    "straw": "#d8c27a", "straw_dk": "#a8904a", "gravel": "#a98a5c", "gravel_dot": "#6e5634",
    "branch": "#6b4a2a", "branch_lt": "#8e6a40", "sand": "#e3cf9a", "sand_dk": "#c2ab72", "steel": "#cfd6de",
})


# ---------------------------------------------------------------- shared helpers
def head():
    g = " ".join([f"M{x},0 V{H}" for x in range(0, W, 96)] + [f"M0,{y} H{W}" for y in range(0, H, 96)])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/><path d="{g}" stroke="{C["grid"]}" stroke-width="2"/>')


def title_block(t1, t2, sub, op=1.0, x=80, y=100):
    return (text(x, y, t1, 54, "ink", op=op) + text(x, y + 62, t2, 54, "gold", op=op)
            + text(x, y + 108, sub, 28, "ink_dim", weight="normal", op=op))


def brand():
    return text(W - 60, 56, BRAND, 24, "ink_dim", anchor="end", weight="normal")


def path(d, fill, sw=4, stroke=None, op=1.0, extra=""):
    return (f'<path d="{d}" fill="{C.get(fill, fill) if fill != "none" else "none"}" '
            f'stroke="{C.get(stroke, stroke) if stroke else C["outline"]}" stroke-width="{sw}" '
            f'stroke-linejoin="round" stroke-linecap="round" opacity="{op:.3f}" {extra}/>')


def line(x1, y1, x2, y2, col, sw=3, op=1.0, extra=""):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{C.get(col, col)}" '
            f'stroke-width="{sw}" stroke-linecap="round" opacity="{op:.3f}" {extra}/>')


def arrow(x1, y1, x2, y2, p=1.0, col="accent", sw=6, hl=20, op=1.0):
    if p <= 0:
        return ""
    xe, ye = x1 + (x2 - x1) * p, y1 + (y2 - y1) * p
    a = math.atan2(y2 - y1, x2 - x1)
    h1 = (xe - hl * math.cos(a - 0.5), ye - hl * math.sin(a - 0.5))
    h2 = (xe - hl * math.cos(a + 0.5), ye - hl * math.sin(a + 0.5))
    return (line(x1, y1, xe, ye, col, sw, op)
            + f'<polygon points="{xe:.1f},{ye:.1f} {h1[0]:.1f},{h1[1]:.1f} {h2[0]:.1f},{h2[1]:.1f}" fill="{C[col]}" opacity="{op:.3f}"/>')


def pill(x, y, s, fs=26, col="accent", op=1.0, anchor="start"):
    """small outlined tag; (x, y) = top-left (or top-right if anchor='end')."""
    w = len(s) * fs * 0.62 + 36
    x0 = x - w if anchor == "end" else x
    return (rect(x0, y, w, fs + 22, "card", sw=3, rx=(fs + 22) / 2, op=op, stroke=col)
            + text(x0 + w / 2, y + fs + 4, s, fs, col, anchor="middle", op=op))


def card(x, y, w, h, lines, op=1.0, stroke="accent"):
    """lines = [(text, size, colour, weight)], laid out top-down inside the card."""
    if op <= 0:
        return ""
    o = [rect(x, y, w, h, "card", sw=3, rx=16, stroke=stroke)]
    yy = y + 14
    for s, fs, col, wt in lines:
        yy += fs * 1.12
        o.append(text(x + 24, yy, s, fs, col, weight=wt))
        yy += fs * 0.18
    return f'<g opacity="{op:.3f}">' + "".join(o) + "</g>"


def fade(t, t0, d=0.6):
    return eo((t - t0) / d)


def finish(o):
    o.append(brand())
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- S1 length blocks (12 s) G1-G4
B_X0, B_X1, B_Y, B_H = 120, 1800, 420, 120
B_MING = B_X0 + (B_X1 - B_X0) * 8850 / 21196        # proportional split point (G4 / G1)


def s1_frame(t):
    o = [head(), title_block("21,196 km surveyed —", "but not one wall", "2012 national survey · structures from every era")]
    # outline bar draws in
    p = eo((t - 0.4) / 1.6)
    if p > 0:
        o.append(rect(B_X0, B_Y, (B_X1 - B_X0) * p, B_H, "card", sw=4, rx=10, stroke="ink_dim"))
    a = fade(t, 1.4)
    if a > 0:
        o.append(text(B_X0, B_Y - 26, "21,196 km in total", 44, "gold", op=a))
        o.append(text(B_X1, B_Y - 26, "walls + trenches + natural barriers", 30, "ink_dim", anchor="end", weight="normal", op=a))
    # Ming block (bricks pattern)
    m = eo((t - 3.0) / 1.0)
    if m > 0:
        w = (B_MING - B_X0) * m
        o.append(rect(B_X0, B_Y, w, B_H, "brick", sw=4, rx=10, stroke="brick_edge"))
        rows = "".join(line(B_X0 + 6, B_Y + k * B_H, B_X0 + w - 6, B_Y + k * B_H, "brick_dk", 2) for k in (0.18, 0.82))
        o.append(rows)
        o.append(text(B_X0 + 30, B_Y + 76, "Ming wall ≈ 8,850 km", 42, "outline", op=fade(t, 3.6)))
    mb = fade(t, 4.2)
    if mb > 0:
        o.append(line(B_X0, B_Y + B_H + 24, B_MING, B_Y + B_H + 24, "brick_edge", 4, mb)
                 + line(B_X0, B_Y + B_H + 12, B_X0, B_Y + B_H + 36, "brick_edge", 4, mb)
                 + line(B_MING, B_Y + B_H + 12, B_MING, B_Y + B_H + 36, "brick_edge", 4, mb)
                 + text((B_X0 + B_MING) / 2, B_Y + B_H + 70, "the brick-and-stone wall", 30, "ink", anchor="middle", op=mb))
    # the rest (earth tones, no sub-numbers)
    r = eo((t - 5.2) / 1.0)
    if r > 0:
        w = (B_X1 - B_MING) * r
        o.append(rect(B_MING, B_Y, w, B_H, "earth", sw=4, rx=10, stroke="earth_lt"))
        o.append(text((B_MING + B_X1) / 2, B_Y + 74, "earlier walls, trenches, natural barriers", 32, "outline",
                      anchor="middle", op=fade(t, 5.8)))
    rb = fade(t, 6.2)
    if rb > 0:
        o.append(line(B_MING, B_Y + B_H + 24, B_X1, B_Y + B_H + 24, "earth_lt", 4, rb)
                 + line(B_X1, B_Y + B_H + 12, B_X1, B_Y + B_H + 36, "earth_lt", 4, rb)
                 + text((B_MING + B_X1) / 2, B_Y + B_H + 70, "everything else: earlier eras, other kinds of barrier", 30,
                        "ink", anchor="middle", op=rb))
    # fact cards
    cy, ch = 680, 170
    o.append(card(120, cy, 500, ch, [("15", 64, "gold", "bold"), ("provinces / regions", 32, "ink", "bold")], fade(t, 7.4)))
    o.append(card(710, cy, 500, ch, [("43,721", 64, "gold", "bold"), ("heritage sites recorded", 32, "ink", "bold")], fade(t, 8.0)))
    o.append(card(1300, cy, 500, ch, [("Not one wall", 56, "gold", "bold"), ("built over many eras", 32, "ink", "bold")],
                  fade(t, 8.8)))
    o.append(pill(W - 60, 96, "not to scale", 26, "accent", op=fade(t, 1.0, 0.5), anchor="end"))
    return finish(o)


# ---------------------------------------------------------------- S2 rammed earth (18 s) G5, G6
R_X0, R_X1, R_G = 600, 1080, 860          # inner faces of the formwork, ground y
R_LH = 60                                # drawn layer height (schematic: NO real thickness implied)
R_BW = 34                                # board thickness
R_PER = 3                                # layers per board course
R_L0 = [1.6, 3.5, 5.4, 9.4, 11.0, 12.6]  # start time of each layer (fill 0.6 s, then tamp)
R_LIFT = (7.4, 8.8)                      # boards slide up one course
R_OFF = (14.4, 15.4)                     # boards removed
R_FILL, R_TAMP = 0.6, 1.1


def r_layer_state(k, t):
    """(visible, loose_fraction 0..1, fill_progress) for layer k (0-based)."""
    t0 = R_L0[k]
    if t < t0:
        return 0.0, 1.0, 0.0
    fp = eo((t - t0) / R_FILL)
    tp = cl((t - t0 - R_FILL) / R_TAMP)
    return 1.0, 1.0 - tp, fp


def r_layers(t):
    o = []
    y = R_G
    for k in range(len(R_L0)):
        vis, loose, fp = r_layer_state(k, t)
        if vis <= 0:
            break
        h = R_LH * (1 + 0.45 * loose) * fp
        col = "earth" if k % 2 == 0 else "earth_lt"
        if loose > 0.02:
            # lumpy top while loose
            n = 11
            pts = [(R_X0 + (R_X1 - R_X0) * i / n, y - h - 8 * loose * math.sin(i * 2.1 + k)) for i in range(n + 1)]
            d = f"M {R_X0},{y} " + " ".join(f"L {x:.1f},{yy:.1f}" for x, yy in pts) + f" L {R_X1},{y} Z"
            o.append(path(d, col, sw=2, stroke="earth_dk"))
            for i in range(18):
                gx = R_X0 + 12 + ((i * 97 + k * 31) % 100) / 100 * (R_X1 - R_X0 - 24)
                gy = y - 6 - ((i * 53 + k * 17) % 100) / 100 * max(h - 14, 1)
                o.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="4" fill="{C["earth_dk"]}" opacity="{0.6 * loose:.2f}"/>')
        else:
            o.append(rect(R_X0, y - h, R_X1 - R_X0, h, col, sw=0))
            o.append(line(R_X0, y - h, R_X1, y - h, "earth_dk", 3))
        y -= h
    return "".join(o), y


def r_board_base(t):
    """bottom y of the formwork boards (rises one course during R_LIFT)."""
    return R_G - R_PER * R_LH * eo((t - R_LIFT[0]) / (R_LIFT[1] - R_LIFT[0]))


def r_boards(t):
    a = fade(t, 0.3, 0.8) * (1 - fade(t, R_OFF[0], R_OFF[1] - R_OFF[0]))
    if a <= 0:
        return ""
    lift_off = 60 * fade(t, R_OFF[0], R_OFF[1] - R_OFF[0])
    yb = r_board_base(t) - lift_off
    bh = R_PER * R_LH + 30
    yt = yb - bh
    o = []
    for x in (R_X0 - R_BW, R_X1):
        o.append(rect(x, yt, R_BW, bh, "board", sw=3, stroke="board_edge"))
        for k in range(1, 4):
            o.append(line(x + 3, yt + k * bh / 4, x + R_BW - 3, yt + k * bh / 4, "board_edge", 2, 0.6))
    # posts and tie rods
    for x in (R_X0 - R_BW - 18, R_X1 + R_BW + 4):
        o.append(rect(x, yt - 30, 14, bh + 40, "board_edge", sw=2, stroke="board"))
    return f'<g opacity="{a:.3f}">' + "".join(o) + "</g>"


def r_pour(t, top_y):
    """soil falling from a basket into the form while a layer fills."""
    o = []
    for k, t0 in enumerate(R_L0):
        if t0 - 0.3 <= t < t0 + R_FILL + 0.2:
            a = cl((t - t0 + 0.3) / 0.2) * cl((t0 + R_FILL + 0.2 - t) / 0.2)
            bx, by = (R_X0 + R_X1) / 2, 330
            o.append(path(f"M {bx - 70},{by - 40} L {bx + 70},{by - 40} L {bx + 46},{by} L {bx - 46},{by} Z",
                          "board", sw=3, stroke="board_edge", op=a))
            for i in range(26):
                ph = ((t - t0) * 2.2 + i / 26) % 1.0
                x = bx - 40 + ((i * 37) % 80)
                y = by + 10 + ph * (top_y - by - 20)
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{C["earth_lt"]}" opacity="{a * 0.9:.2f}"/>')
    return "".join(o)


def r_tamper(t, top_y):
    """a wooden tamper pounding the current layer: 3 hits across the width."""
    for k, t0 in enumerate(R_L0):
        ts = t0 + R_FILL
        if ts - 0.2 <= t < ts + R_TAMP + 0.2:
            a = cl((t - ts + 0.2) / 0.2) * cl((ts + R_TAMP + 0.2 - t) / 0.2)
            u = cl((t - ts) / R_TAMP) * 3               # 0..3 hits
            hit = min(int(u), 2)
            f = u - int(u) if u < 3 else 1.0
            lift = 110 * abs(math.cos(math.pi * f)) if u < 3 else 110
            x = R_X0 + 80 + hit * (R_X1 - R_X0 - 160) / 2
            hy = top_y - 34 - lift
            o = [rect(x - 50, hy, 100, 34, "board", sw=3, rx=6, stroke="board_edge"),
                 rect(x - 7, hy - 130, 14, 130, "board_edge", sw=2, stroke="board")]
            if u < 3 and f > 0.4 and f < 0.62:
                o.append(f'<ellipse cx="{x:.1f}" cy="{top_y - 4:.1f}" rx="70" ry="10" fill="none" stroke="{C["accent"]}" stroke-width="3"/>')
            return f'<g opacity="{a:.3f}">' + "".join(o) + "</g>"
    return ""


R_STEPS = ["1  formwork", "2  fill", "3  tamp", "4  raise boards", "repeat"]


def r_step(t):
    if t < R_L0[0]:
        return 0
    if R_LIFT[0] <= t < R_LIFT[1]:
        return 3
    if t >= R_LIFT[1] and t < R_L0[3]:
        return 4
    if t >= R_OFF[0]:
        return -1
    for k in range(len(R_L0) - 1, -1, -1):
        if t >= R_L0[k]:
            return 1 if t < R_L0[k] + R_FILL else 2
    return 0


def s2_frame(t):
    o = [head(), title_block("Rammed earth:", "pound it, layer by layer", "section through the formwork · schematic, not to scale")]
    # ground
    o.append(rect(R_X0 - 140, R_G, R_X1 - R_X0 + 280, 40, "earth_dk", sw=0))
    o.append(line(R_X0 - 140, R_G, R_X1 + 140, R_G, "earth_lt", 4))
    lay, top_y = r_layers(t)
    o.append(lay)
    o.append(r_boards(t))
    o.append(r_pour(t, top_y))
    o.append(r_tamper(t, top_y))
    # labels next to the section
    la = fade(t, 1.0) * (1 - fade(t, R_OFF[0], 0.5))
    if la > 0:
        by = r_board_base(t) - 60
        o.append(line(R_X0 - R_BW - 22, by, R_X0 - R_BW - 80, by, "ink_dim", 3, la))
        o.append(text(R_X0 - R_BW - 90, by + 10, "wooden boards", 30, "ink", anchor="end", op=la))
    sa = fade(t, 4.0)
    if sa > 0 and len(R_L0):
        o.append(line(R_X1 - 30, R_G - R_LH / 2, R_X1 + 60, R_G - R_LH / 2, "ink_dim", 3, sa))
        o.append(text(R_X1 + 70, R_G - R_LH / 2 + 10, "thin tamped layers", 30, "ink", op=sa))
    # step list (right column)
    sa = fade(t, 0.6)
    cur = r_step(t)
    if sa > 0:
        x0, y0 = 1360, 300
        o.append(f'<g opacity="{sa:.3f}">' + rect(x0, y0, 480, 380, "card", sw=3, rx=16, stroke="ink_dim")
                 + text(x0 + 28, y0 + 48, "THE RECIPE", 26, "ink_dim"))
        for i, s in enumerate(R_STEPS):
            on = i == cur
            yy = y0 + 70 + i * 60
            if on:
                o.append(rect(x0 + 14, yy, 452, 52, "accent", sw=0, rx=10, op=0.22))
            o.append(text(x0 + 32, yy + 37, s, 34, "gold" if on else "ink", weight="bold" if on else "normal"))
        o.append("</g>")
    # layer counter (count only, no thickness)
    n = sum(1 for k in range(len(R_L0)) if t >= R_L0[k] + R_FILL + R_TAMP)
    if t >= R_L0[0]:
        o.append(rect(1360, 700, 480, 90, "card", sw=3, rx=16, stroke="accent"))
        o.append(text(1388, 760, f"layers tamped: {n}", 40, "gold"))
    # ending tag
    ea = fade(t, 15.4)
    if ea > 0:
        o.append(card(80, 300, 470, 150, [("plains: earth", 40, "gold", "bold"), ("mountains: stone", 40, "ink", "bold")], ea))
    return finish(o)


# ---------------------------------------------------------------- S3 desert reed layers (16 s) G8, G9, G11
D_X0, D_X1, D_G = 140, 840, 860
D_SOIL, D_REED, D_BR = 80, 30, 26       # drawn heights (schematic)
D_SETS = 3
D_T0, D_DT = 0.6, 0.62                  # build timing per band


def d_bands():
    bands, y = [], D_G
    for s in range(D_SETS):
        for kind, h in (("soil", D_SOIL), ("reed", D_REED), ("branch", D_BR)):
            bands.append((kind, y - h, h))
            y -= h
    bands.append(("soil", y - D_SOIL, D_SOIL))
    return bands


D_BANDS = d_bands()


def d_band_svg(kind, y, h, a, glow=0.0):
    o = []
    if kind == "soil":
        o.append(rect(D_X0, y, D_X1 - D_X0, h, "gravel", sw=0))
        for i in range(60):
            gx = D_X0 + 8 + ((i * 73 + int(y)) % 997) / 997 * (D_X1 - D_X0 - 16)
            gy = y + 6 + ((i * 41 + int(y)) % 97) / 97 * (h - 12)
            o.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{3 + (i % 3)}" fill="{C["gravel_dot"]}"/>')
    elif kind == "reed":
        o.append(rect(D_X0, y, D_X1 - D_X0, h, "straw", sw=0))
        for k in range(1, 4):
            o.append(line(D_X0, y + k * h / 4, D_X1, y + k * h / 4, "straw_dk", 2))
        for i in range(0, D_X1 - D_X0, 70):
            o.append(line(D_X0 + i + 30, y + 2, D_X0 + i + 30, y + h - 2, "straw_dk", 4))   # bundle ties
    else:
        o.append(rect(D_X0, y, D_X1 - D_X0, h, "branch", sw=0))
        for i in range(14):
            x = D_X0 + 10 + i * 50
            o.append(path(f"M {x},{y + h * 0.7:.1f} q 20,{-h * 0.5:.1f} 46,{-h * 0.2:.1f}", "none", sw=4, stroke="branch_lt"))
    if glow > 0:
        o.append(rect(D_X0, y, D_X1 - D_X0, h, "none", sw=4, stroke="accent", op=glow))
    return f'<g opacity="{a:.3f}" transform="translate(0,{-24 * (1 - a):.1f})">' + "".join(o) + "</g>"


def footprints(t, t0, x0, y0, x1, y1, n, op):
    o = []
    for i in range(n):
        a = fade(t, t0 + i * 0.35, 0.3) * op
        if a <= 0:
            continue
        f = i / (n - 1)
        x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        side = 10 if i % 2 else -10
        o.append(f'<ellipse cx="{x:.1f}" cy="{y + side:.1f}" rx="18" ry="10" fill="{C["gravel_dot"]}" '
                 f'stroke="{C["sand_dk"]}" stroke-width="2" opacity="{a:.3f}" transform="rotate(-12 {x:.1f} {y + side:.1f})"/>')
    return "".join(o)


def s3_frame(t):
    o = [head(), title_block("Desert wall:", "gravel, reeds and branches", "Han dynasty · Dunhuang area · section, schematic, not to scale")]
    o.append(rect(D_X0 - 40, D_G, D_X1 - D_X0 + 80, 40, "earth_dk", sw=0))
    glow = 0.0
    if t > 8.2:
        glow = 0.5 + 0.5 * math.sin((t - 8.2) * 5) if t < 10.6 else 0.6
    for i, (kind, y, h) in enumerate(D_BANDS):
        a = fade(t, D_T0 + i * D_DT, 0.45)
        if a > 0:
            o.append(d_band_svg(kind, y, h, a, glow if kind != "soil" else 0.0))
    # leader labels (to the right of the section, pointing at the first set)
    lx = 900
    for i, (s, kind_idx, t0) in enumerate((("gravel + sandy soil", 0, 1.2), ("reed bundles", 1, 1.8), ("branches", 2, 2.4))):
        a = fade(t, t0)
        if a <= 0:
            continue
        _, y, h = D_BANDS[kind_idx]
        ly = 790 - i * 64
        o.append(line(D_X1 - 20, y + h / 2, lx - 10, ly - 10, "ink_dim", 3, a))
        o.append(text(lx, ly, s, 30, "ink", op=a))
    ra = fade(t, 8.2)
    if ra > 0:
        o.append(card(lx - 10, 440, 370, 120, [("reeds + branches", 34, "gold", "bold"), ("reinforce the earth", 30, "ink", "normal")], ra))
    o.append(pill(D_X0, 312, "layer after layer, repeated", 28, "accent", op=fade(t, 5.6)))
    # plan inset (right): wall, sand-filled ditch, footprints
    ia = fade(t, 9.4)
    if ia > 0:
        x0, y0, w, h = 1290, 250, 560, 640
        sy0, sy1 = y0 + 70, y0 + h - 150
        o.append(f'<g opacity="{ia:.3f}">' + rect(x0, y0, w, h, "card", sw=3, rx=16, stroke="ink_dim")
                 + text(x0 + 24, y0 + 42, "PLAN (from above)", 26, "ink_dim")
                 + rect(x0 + 50, sy0, 110, sy1 - sy0, "gravel", sw=3, stroke="gravel_dot")
                 + text(x0 + 105, sy0 + 38, "wall", 28, "outline", anchor="middle")
                 + rect(x0 + 250, sy0, 150, sy1 - sy0, "sand", sw=3, stroke="sand_dk")
                 + text(x0 + 325, sy0 + 38, "fine sand", 26, "outline", anchor="middle")
                 + text(x0 + 325, sy0 + 70, "ditch", 26, "outline", anchor="middle")
                 + '</g>')
        o.append(footprints(t, 10.4, x0 + w - 40, sy0 + 330, x0 + 180, sy0 + 170, 9, ia))
        fa = fade(t, 13.4)
        if fa > 0:
            o.append(card(x0 + 22, sy1 + 22, 516, 108, [("footprints in the sand", 32, "gold", "bold"),
                                                       ("show who crossed", 32, "gold", "bold")], fa, stroke="sand_dk"))
        o.append(pill(x0 + w - 20, y0 + 16, "reportedly", 24, "accent", op=fade(t, 10.0), anchor="end"))
    return finish(o)


# ---------------------------------------------------------------- S4 Ming shell (14 s) G5, G14, G16, G17
M_G = 860
M_CORE = [(190, M_G), (560, M_G), (520, 470), (230, 470)]      # trapezoid core (section)
M_SHELL = 30


def m_section(t):
    o = []
    ca = fade(t, 0.4, 0.8)
    if ca > 0:
        d = "M " + " L ".join(f"{x},{y}" for x, y in M_CORE) + " Z"
        o.append(path(d, "earth", sw=3, stroke="earth_dk", op=ca))
        for i in range(26):
            sx = 250 + ((i * 89) % 260)
            sy = 500 + ((i * 53) % 330)
            o.append(f'<ellipse cx="{sx}" cy="{sy}" rx="{12 + i % 3 * 5}" ry="{8 + i % 2 * 4}" fill="{C["stone_dk"]}" opacity="{ca * 0.8:.2f}"/>')
    sp = eo((t - 2.4) / 2.2)
    if sp > 0:
        # brick shell rises up both faces, then caps the top
        top = M_G - (M_G - 440) * sp
        for side in (-1, 1):
            xb = 190 if side < 0 else 560
            xt = 230 if side < 0 else 520
            fr = lambda y: xb + (xt - xb) * (M_G - y) / (M_G - 470)  # noqa: E731
            yy = M_G
            k = 0
            while yy - 26 >= max(top, 470):
                x_in = fr(yy - 13)
                x_out = x_in + side * M_SHELL
                xa, xb2 = min(x_in, x_out), max(x_in, x_out)
                o.append(rect(xa + (8 if k % 2 else 0) * 0, yy - 26, xb2 - xa, 26, "brick", sw=2, stroke="brick_dk"))
                yy -= 26
                k += 1
        if sp >= 1:
            o.append(rect(200, 440, 350, 30, "brick", sw=2, stroke="brick_dk"))
            for x in range(200, 550, 70):
                o.append(rect(x, 404, 40, 36, "brick", sw=2, stroke="brick_dk"))
    la = fade(t, 1.4)
    if la > 0:
        o.append(line(375, 680, 375, 880, "ink_dim", 0, 0))
        o.append(text(375, 650, "earth + rubble", 28, "outline", anchor="middle", op=la))
        o.append(text(375, 684, "core", 28, "outline", anchor="middle", op=la))
    lb = fade(t, 4.6)
    if lb > 0:
        o.append(line(560, 760, 640, 760, "ink_dim", 3, lb) + text(650, 770, "brick /", 28, "ink", op=lb)
                 + text(650, 804, "stone shell", 28, "ink", op=lb))
        o.append(text(375, 380, "SECTION", 26, "ink_dim", anchor="middle", op=fade(t, 0.4)))
    return "".join(o)


def m_tower(t):
    o = []
    ea = fade(t, 5.2, 0.6)
    if ea <= 0:
        return ""
    # wall running along (elevation) with the tower in the middle
    gx0, gx1, wt = 840, 1300, 640
    tx0, tx1 = 980, 1160
    o.append(f'<g opacity="{ea:.3f}">')
    o.append(text((gx0 + gx1) / 2, 360, "ELEVATION", 26, "ink_dim", anchor="middle"))
    for (a, b) in ((gx0, tx0), (tx1, gx1)):
        o.append(rect(a, wt, b - a, M_G - wt, "brick", sw=3, stroke="brick_dk"))
        for y in range(wt + 26, M_G, 26):
            o.append(line(a + 3, y, b - 3, y, "brick_dk", 2, 0.7))
        for x in range(int(a) + 6, int(b) - 20, 44):
            o.append(rect(x, wt - 26, 26, 26, "brick", sw=2, stroke="brick_dk"))
    o.append("</g>")
    rp = eo((t - 5.8) / 1.8)
    if rp > 0:
        th = 360 * rp
        top = M_G - th
        o.append(f'<clipPath id="tw"><rect x="{tx0 - 20}" y="{top:.1f}" width="{tx1 - tx0 + 40}" height="{th + 2:.1f}"/></clipPath>')
        g = [rect(tx0 - 10, M_G - 110, tx1 - tx0 + 20, 110, "stone", sw=3, stroke="stone_dk"),       # stone base
             rect(tx0, M_G - 330, tx1 - tx0, 220, "brick", sw=3, stroke="brick_dk")]
        for y in range(M_G - 330 + 26, M_G - 110, 26):
            g.append(line(tx0 + 3, y, tx1 - 3, y, "brick_dk", 2, 0.7))
        for x in (tx0 + 40, tx0 + 90, tx0 + 140):       # arched openings
            g.append(path(f"M {x - 14},{M_G - 180} L {x - 14},{M_G - 230} A 14 14 0 0 1 {x + 14},{M_G - 230} L {x + 14},{M_G - 180} Z",
                          "outline", sw=2, stroke="brick_dk"))
        for x in range(tx0 + 4, tx1 - 10, 40):
            g.append(rect(x, M_G - 360, 24, 30, "brick", sw=2, stroke="brick_dk"))
        o.append('<g clip-path="url(#tw)">' + "".join(g) + "</g>")
    ha = fade(t, 7.8)
    if ha > 0:
        o.append(text((tx0 + tx1) / 2, 418, "hollow watchtower", 30, "gold", anchor="middle", op=ha))
        o.append(text((tx0 + tx1) / 2, 454, "soldiers shelter inside", 28, "ink", anchor="middle", weight="normal", op=ha))
        o.append(line((tx0 + tx1) / 2, 468, (tx0 + tx1) / 2, 492, "gold", 3, ha))
    return "".join(o)


def s4_frame(t):
    o = [head(), title_block("Ming upgrade:", "brick on the outside", "section + elevation · schematic, not to scale")]
    o.append(rect(120, M_G, 1220, 30, "earth_dk", sw=0))
    o.append(m_section(t))
    o.append(m_tower(t))
    cx, cw = 1400, 450
    o.append(card(cx, 250, cw, 140, [("Ming:", 30, "ink_dim", "bold"), ("brick & stone", 44, "gold", "bold")], fade(t, 9.0)))
    o.append(card(cx, 420, cw, 210, [("1567–1570:", 34, "ink_dim", "bold"), ("~1,200 towers", 44, "gold", "bold"),
                                      ("Qi Jiguang · Shanhaiguan", 28, "ink", "normal"), ("to Changping", 28, "ink", "normal")],
                  fade(t, 10.0)))
    o.append(card(cx, 660, cw, 200, [("Jiayu Pass (Gansu)", 34, "gold", "bold"), ("west end of the", 30, "ink", "normal"),
                                      ("Ming wall", 30, "ink", "normal")], fade(t, 11.2)))
    o.append(pill(120, 300, "many Ming sections", 26, "accent", op=fade(t, 4.8)))
    return finish(o)


# ---------------------------------------------------------------- S5 Jiumenkou (18 s) G18-G23
J_BANK_L, J_BANK_R = 230, 1690           # river banks (x)
J_BED, J_SLAB = 830, 26                  # riverbed y, slab thickness
J_DECK = 610                             # top of piers / arches masonry
J_WATER = 744                            # water surface
J_AW = 110                               # arch opening width (5 m)
J_AH = int(J_AW * 7 / 5)                 # arch opening height (7 m) -> 154
J_N = 9
J_PW = (J_BANK_R - J_BANK_L - J_N * J_AW) / (J_N - 1)    # pier width (8 piers)
J_AX = [J_BANK_L + i * (J_AW + J_PW) for i in range(J_N)]  # left x of each arch
J_WALL_T = 500                           # top of brick wall (crenels above)


def j_arch_d(x):
    yb = J_BED - J_SLAB
    yt = yb - J_AH
    r = J_AW / 2
    return f"M {x},{yb} L {x},{yt + r} A {r} {r} 0 0 1 {x + J_AW},{yt + r} L {x + J_AW},{yb} Z"


def s5_frame(t):
    o = [head(), title_block("Jiumenkou:", "the wall crosses a river", "side elevation · schematic, not to scale")]
    yb = J_BED - J_SLAB
    # banks + riverbed
    o.append(path(f"M 60,{J_DECK + 30} L {J_BANK_L},{J_DECK + 30} L {J_BANK_L},{J_BED} L {J_BANK_R},{J_BED} L {J_BANK_R},{J_DECK + 30} "
                  f"L {W - 60},{J_DECK + 30} L {W - 60},{J_BED + 50} L 60,{J_BED + 50} Z", "earth_dk", sw=3, stroke="earth"))
    # water (full width before the piers; then only seen through the arches since piers are drawn over it)
    wa = fade(t, 0.3)
    if wa > 0:
        o.append(rect(J_BANK_L, J_WATER, J_BANK_R - J_BANK_L, J_BED - J_WATER, "water_deep", sw=0, op=0.9 * wa))
        for k in range(6):
            ox = (t * 60 + k * 230) % (J_BANK_R - J_BANK_L - 120)
            o.append(line(J_BANK_L + ox, J_WATER + 18 + (k % 3) * 18, J_BANK_L + ox + 70, J_WATER + 18 + (k % 3) * 18,
                          "water_light", 4, 0.6 * wa))
        o.append(line(J_BANK_L, J_WATER, J_BANK_R, J_WATER, "water", 5, wa))
    # granite slab foundation, laid left -> right
    for i in range(16):
        a = fade(t, 2.4 + i * 0.09, 0.3)
        if a > 0:
            sw_ = (J_BANK_R - J_BANK_L) / 16
            o.append(rect(J_BANK_L + i * sw_, yb, sw_, J_SLAB, "granite", sw=2, stroke="granite_dk", op=a))
    # piers rise (8) -> 9 arch openings
    pr = eo((t - 5.0) / 2.4)
    if pr > 0:
        top = yb - (yb - J_DECK) * pr
        clip = f'<clipPath id="jr"><rect x="0" y="{top:.1f}" width="{W}" height="{yb - top + 1:.1f}"/></clipPath>'
        holes = " ".join(j_arch_d(x) for x in J_AX)
        d = f"M {J_BANK_L - 40},{yb} L {J_BANK_L - 40},{J_DECK} L {J_BANK_R + 40},{J_DECK} L {J_BANK_R + 40},{yb} Z " + holes
        masonry = path(d, "stone", sw=3, stroke="stone_dk", extra='fill-rule="evenodd"')
        joints = "".join(line(J_BANK_L - 36, y, J_BANK_R + 36, y, "stone_dk", 2, 0.5) for y in range(J_DECK + 28, yb, 28))
        # joints are clipped away inside the arch openings by redrawing water over them
        o.append(clip + '<g clip-path="url(#jr)">' + masonry + joints + "</g>")
        for x in J_AX:                         # re-show the openings over the joint lines
            if top < yb - 4:
                o.append(f'<g clip-path="url(#jr)"><path d="{j_arch_d(x)}" fill="{C["bg"]}"/>'
                         f'<rect x="{x}" y="{J_WATER}" width="{J_AW}" height="{yb - J_WATER}" fill="{C["water_deep"]}"/>'
                         f'<path d="{j_arch_d(x)}" fill="none" stroke="{C["stone_dk"]}" stroke-width="3"/></g>')
    # water flowing through each arch (toward the viewer): pulsing ripples
    fw = fade(t, 8.0)
    if fw > 0:
        for i, x in enumerate(J_AX):
            ph = (t * 1.3 + i * 0.37) % 1.0
            cx = x + J_AW / 2
            o.append(f'<ellipse cx="{cx:.1f}" cy="{J_WATER + 30:.1f}" rx="{14 + 34 * ph:.1f}" ry="{4 + 9 * ph:.1f}" fill="none" '
                     f'stroke="{C["water_light"]}" stroke-width="3" opacity="{fw * (1 - ph):.2f}"/>')
            o.append(line(x + 8, J_WATER, x + J_AW - 8, J_WATER, "water", 5, fw))
    # arch counter 1..9
    for i, x in enumerate(J_AX):
        a = fade(t, 7.2 + i * 0.12, 0.25)
        if a > 0:
            o.append(text(x + J_AW / 2, J_WATER - 40, str(i + 1), 34, "gold", anchor="middle", op=a))
    # brick wall on top, built left -> right
    wp = eo((t - 10.2) / 1.8)
    if wp > 0:
        xr = J_BANK_L - 40 + (J_BANK_R - J_BANK_L + 80) * wp
        o.append(rect(J_BANK_L - 40, J_WALL_T, xr - J_BANK_L + 40, J_DECK - J_WALL_T, "brick", sw=3, stroke="brick_dk"))
        o.append("".join(line(J_BANK_L - 37, y, xr - 3, y, "brick_dk", 2, 0.7) for y in range(J_WALL_T + 22, J_DECK, 22)))
        for x in range(J_BANK_L - 34, int(xr) - 24, 48):
            o.append(rect(x, J_WALL_T - 28, 28, 28, "brick", sw=2, stroke="brick_dk"))
        # wall continues beyond the banks (faded)
        if wp >= 1:
            for (a, b) in ((60, J_BANK_L - 40), (J_BANK_R + 40, W - 60)):
                o.append(rect(a, J_WALL_T + 20, b - a, J_DECK + 30 - J_WALL_T - 20, "brick", sw=2, stroke="brick_dk", op=0.45))
    # river label + span dimension (above the subtitle band)
    ra = fade(t, 1.0)
    if ra > 0:
        y = 876
        o.append(f'<g opacity="{ra:.3f}">' + arrow(960, y, J_BANK_L, y, 1.0, col="water_light", sw=4, hl=18)
                 + arrow(960, y, J_BANK_R, y, 1.0, col="water_light", sw=4, hl=18)
                 + rect(700, y - 26, 520, 50, "bg", sw=0)
                 + text(960, y + 11, "Jiujiang River · about 100 m", 32, "water_light", anchor="middle") + "</g>")
    # fact cards (row between title and wall)
    cy, ch = 272, 176
    o.append(card(80, cy, 560, ch, [("granite slab riverbed", 34, "gold", "bold"), ("about 7,000 m²", 34, "ink", "bold"),
                                     ("reportedly bonded with iron", 26, "ink_dim", "normal")], fade(t, 3.4), stroke="granite"))
    o.append(card(680, cy, 560, ch, [("9 arches · 8 piers", 34, "gold", "bold"), ("each 5 m wide × 7 m high", 30, "ink", "bold"),
                                      ("floodwater passes through", 26, "ink_dim", "normal")], fade(t, 7.8)))
    o.append(card(1280, cy, 560, ch, [("wall section 1,704 m", 34, "gold", "bold"), ("built around 1381", 30, "ink", "bold"),
                                       ("Ming-built, later restored", 26, "ink_dim", "normal")], fade(t, 12.6)))
    # map pin (top right): Liaoning, next to Shanhaiguan
    pa = fade(t, 14.0)
    if pa > 0:
        px, py = 1290, 118
        o.append(f'<g opacity="{pa:.3f}">' + rect(px, py - 40, 550, 110, "card", sw=3, rx=16, stroke="accent")
                 + path(f"M {px + 46},{py + 52} C {px + 22},{py + 18} {px + 22},{py - 22} {px + 46},{py - 22} "
                        f"C {px + 70},{py - 22} {px + 70},{py + 18} {px + 46},{py + 52} Z", "accent", sw=2, stroke="outline")
                 + f'<circle cx="{px + 46}" cy="{py - 2}" r="9" fill="{C["card"]}"/>'
                 + text(px + 90, py + 4, "Liaoning", 36, "gold")
                 + text(px + 90, py + 46, "next to Shanhaiguan", 28, "ink", weight="normal") + "</g>")
    return finish(o)


# ---------------------------------------------------------------- driver
SCENES = {"S1-length-blocks": (s1_frame, 12.0), "S2-rammed-earth": (s2_frame, 18.0),
          "S3-desert-reed-layers": (s3_frame, 16.0), "S4-ming-shell": (s4_frame, 14.0),
          "S5-jiumenkou": (s5_frame, 18.0)}


def render_one(args):
    name, t, p = args
    cairosvg.svg2png(bytestring=SCENES[name][0](t).encode("utf-8"), write_to=p, output_width=W, output_height=H)


def render(name, out_dir, pool):
    fn, dur = SCENES[name]
    fd = os.path.join(out_dir, name + "_frames")
    os.makedirs(fd, exist_ok=True)
    n = int(round(dur * FPS))
    jobs = [(name, i / FPS, os.path.join(fd, f"f_{i:05d}.png")) for i in range(n)]
    t0 = time.time()
    list(pool.imap_unordered(render_one, jobs, chunksize=8))
    mp4 = os.path.join(out_dir, name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fd, "f_%05d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an",
                    "-movflags", "+faststart", mp4], check=True)
    shutil.copy(os.path.join(fd, f"f_{n - 1:05d}.png"), os.path.join(out_dir, name + "_still.png"))
    shutil.rmtree(fd)
    print(f"{name}: {n} frames ({dur:.0f} s) in {time.time() - t0:.1f}s -> {mp4}", flush=True)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    out_dir = args[0]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = [float(x) for x in args[i + 1].split(",")]
        args = args[:i] + args[i + 2:]
    names = args[1:] or ["all"]
    if names == ["all"]:
        names = list(SCENES)
    bad = [n for n in names if n not in SCENES]
    if bad:
        sys.exit(f"unknown scene(s) {bad}; choose all or {list(SCENES)}")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    with Pool(os.cpu_count()) as pool:
        if preview:
            jobs = [(n, t, os.path.join(out_dir, f"{n}_preview_{t:05.2f}.png")) for n in names for t in preview]
            list(pool.imap_unordered(render_one, jobs))
            print(f"previews: {len(jobs)} frames in {time.time() - t0:.1f}s -> {out_dir}")
            return
        for n in names:
            render(n, out_dir, pool)
    print(f"total {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
