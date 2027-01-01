#!/usr/bin/env python3
"""Code-drawn 16:9 diagrams for M-Long #2 "Forbidden City Drainage" (no footage, no AI imagery).

Spec: automation/youtube/plans/mechanism/forbidden-city-drainage/scenes.json; every on-screen number
comes from longform-script.md section 2 (fact ledger F1/F4/F7/F8/F9/F10/F11/F12/F13/F15/F16).
  S1-slope             12 s  side elevation, south left / north right, vertical scale exaggerated (tagged)
  S2-terrace-spouts    14 s  section of a hall on its three-tier marble terrace, spouts fire
  S3-ditches-culverts  16 s  courtyard-grid plan: open ditches -> mostly underground culverts (+ section inset)
  S4-golden-river-moat 14 s  plan, north up: bow-shaped Inner Golden Water River, 5 bridges, moat, recap
Pattern = render_diagrams_yingxian.py (SVG -> cairosvg -> PNG frames -> ffmpeg, multiprocessing Pool);
palette C{} and droplet/spout/flow helpers = render_fc_drain.py. Subtitles are burned later, so nothing
essential is drawn below y=920. Output: <out_dir>/<scene>.mp4 (1920x1080, 30 fps, H.264 yuv420p,
no audio) + <scene>_still.png (last frame).
Usage: python3 -I scripts/mechanism/render_diagrams_fcdrain.py <out_dir>
         [all|S1-slope|S2-terrace-spouts|S3-ditches-culverts|S4-golden-river-moat] [--preview t1,t2,...]
"""
import math, os, shutil, subprocess, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_fc_drain import C, FPS, text, rect, path, droplet, window, eo, cl, arrow, spout, flow_drops  # noqa: E402
import cairosvg  # noqa: E402

W, H = 1920, 1080
SAFE_Y = 920                       # keep essential content above this (burned subtitles below)
BRAND = "China Travel Expert · diagram drawn by us"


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


def pill(x, y, s, fs=26, col="accent", op=1.0, anchor="start"):
    """small outlined tag; (x, y) = top-left (or top-right if anchor='end')."""
    w = len(s) * fs * 0.62 + 36
    x0 = x - w if anchor == "end" else x
    return (rect(x0, y, w, fs + 22, "card", sw=3, rx=(fs + 22) / 2, op=op, stroke=col)
            + text(x0 + w / 2, y + fs + 4, s, fs, col, anchor="middle", op=op))


def poly_d(pts):
    return "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def partial(pts, p):
    """first fraction p (by length) of polyline pts."""
    if p >= 1:
        return list(pts)
    if p <= 0:
        return pts[:1]
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    want = sum(seg) * p
    out = [pts[0]]
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if want <= L:
            f = want / max(L, 1e-6)
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            return out
        out.append(b)
        want -= L
    return out


def quad(p0, p1, p2, n=40):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]) for s in (i / n for i in range(n + 1))]


def rain(t, op, x0, x1, y0, y1, n=44, seed=0):
    """falling streaks in x0..x1 from y0 down to y1 (a number or a function of x)."""
    if op <= 0:
        return ""
    o = []
    for k in range(n):
        x = x0 + ((k * 211 + seed * 53) % 997) / 997 * (x1 - x0)
        yb = y1(x) if callable(y1) else y1
        y = y0 + (t * 620 + k * 137 + seed * 31) % (yb - y0)
        L = min(36, yb - y)
        if L > 4:
            o.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - 8:.0f}" y2="{y + L:.0f}" stroke="{C["water_light"]}" '
                     f'stroke-width="4" stroke-linecap="round" opacity="{0.55 * op:.2f}"/>')
    return "".join(o)


def hall(x, base_y, w, h, op=1.0, roof_h=40):
    """small hall silhouette standing on base_y (left edge x)."""
    return (rect(x, base_y - h, w, h, "stone_dark", sw=4, op=op)
            + path(f"M {x - 22},{base_y - h} L {x + w + 22},{base_y - h} L {x + w - 10},{base_y - h - roof_h} "
                   f"L {x + 10},{base_y - h - roof_h} Z", "roof", sw=4, stroke="roof_dark", op=op))


# ---------------------------------------------------------------- S1 slope (12 s)
S1_XS, S1_XN = 200, 1720            # south (left) / north (right) ends of the palace ground
S1_Y0 = 720                         # ground y before the tilt
S1_EXAG = 80                        # vertical exaggeration factor (tagged on screen)
S1_FALL_M = 46.05 - 44.28           # F7
S1_DROP = S1_FALL_M * S1_EXAG * (S1_XN - S1_XS) / 960.0   # px; ~224


def s1_tilt(t): return eo((t - 0.8) / 2.0)


def s1_gy(x, t):
    f = (min(max(x, S1_XS), S1_XN) - S1_XS) / (S1_XN - S1_XS)    # 0 south .. 1 north
    k = s1_tilt(t)
    return S1_Y0 + S1_DROP / 2 * k - S1_DROP * k * f


def s1_frame(t):
    o = [head(), title_block("Higher north,", "lower south", "side elevation · south on the left, north on the right")]
    ys, yn = s1_gy(S1_XS, t), s1_gy(S1_XN, t)
    a0 = eo(t / 0.6)
    # rain behind the ground
    o.append(rain(t, cl((t - 3.2) / 0.6), S1_XS + 20, S1_XN - 20, 300, lambda x: s1_gy(x, t) - 14, n=46))
    o.append(path(f"M 60,{ys:.1f} L {S1_XS},{ys:.1f} L {S1_XN},{yn:.1f} L {W - 60},{yn:.1f} L {W - 60},905 L 60,905 Z",
                  "soil", sw=4, stroke="soil_line", op=a0))
    o.append(path(f"M {S1_XS},{ys:.1f} L {S1_XN},{yn:.1f}", "none", sw=10, stroke="stone_light", op=a0))
    for hx in (560, 900, 1240):
        o.append(hall(hx, s1_gy(hx + 70, t) + 4, 140, 80, op=a0))
    # span dimension (along the bottom of the soil block, above the subtitle band)
    o.append(f'<g opacity="{a0:.3f}">' + arrow(960, 880, S1_XS, 880, 1.0, col="ink_dim", sw=4, hl=18)
             + arrow(960, 880, S1_XN, 880, 1.0, col="ink_dim", sw=4, hl=18)
             + rect(800, 852, 320, 46, "soil", sw=0) + text(960, 888, "~960 m", 32, "ink", anchor="middle") + '</g>')
    # elevation cards
    a = eo((t - 2.6) / 0.6)
    if a > 0:
        o.append(f'<g opacity="{a:.3f}">'
                 + f'<line x1="{S1_XS + 20}" y1="{ys - 8:.1f}" x2="{S1_XS + 20}" y2="{ys - 120:.1f}" stroke="{C["accent"]}" stroke-width="3"/>'
                 + rect(80, ys - 220, 430, 100, "card", sw=3, rx=14, stroke="accent")
                 + text(102, ys - 180, "Meridian Gate (south)", 28, "ink_dim")
                 + text(102, ys - 136, "44.28 m", 42, "gold")
                 + f'<line x1="{S1_XN - 20}" y1="{yn - 8:.1f}" x2="{S1_XN - 20}" y2="{yn - 120:.1f}" stroke="{C["accent"]}" stroke-width="3"/>'
                 + rect(S1_XN + 120 - 430, yn - 220, 430, 100, "card", sw=3, rx=14, stroke="accent")
                 + text(S1_XN + 120 - 408, yn - 180, "North gate", 28, "ink_dim")
                 + text(S1_XN + 120 - 408, yn - 136, "46.05 m", 42, "gold") + '</g>')
    b = eo((t - 2.8) / 0.5)
    if b > 0:
        o.append(pill(W - 60, 96, f"EXAGGERATED · vertical ×{S1_EXAG} · not to scale", 26, "accent", op=b, anchor="end"))
    # droplets rolling south (right -> left) on the surface
    if t > 4.5:
        da = cl((t - 4.5) / 0.6)
        for k in range(14):
            ph = ((t - 4.5) * 0.22 + k / 14) % 1.0
            x = S1_XN - 30 - (S1_XN - S1_XS - 30) * ph
            o.append(droplet(x, s1_gy(x, t) - 16, 11, op=da * (0.5 + 0.5 * ph), col="water_light"))
    c = eo((t - 5.2) / 0.8)
    if c > 0:
        x2 = 1340 - 540 * c
        o.append(f'<g opacity="{c:.3f}">' + arrow(1340, s1_gy(1340, t) - 190, x2, s1_gy(x2, t) - 190, 1.0, col="water", sw=8, hl=26)
                 + text(1090, s1_gy(1090, t) - 222, "rain runs south", 32, "water_light", anchor="middle") + '</g>')
    d = eo((t - 7.0) / 0.7)
    if d > 0:
        o.append(f'<g opacity="{d:.3f}">' + rect(560, 228, 800, 124, "card", sw=3, rx=18, stroke="accent")
                 + text(960, 290, "< 2 m over ~960 m", 58, "gold", anchor="middle")
                 + text(960, 334, "a gentle, built-in tilt", 28, "ink_dim", anchor="middle", weight="normal") + '</g>')
    o.append(brand())
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- S2 terrace + spouts (14 s)
S2_PAVE = 840
S2_TIERS = [1160, 980, 800]          # widths, bottom -> top
S2_TH = 64                           # tier height (3 x 64 px ~ "about 8 m")
S2_CX = 960
S2_FIRE = [6.6, 5.8, 5.0]            # spout fire time per tier (top tier first)


def s2_tier_rise(i, t): return eo((t - (0.4 + 0.7 * i)) / 0.6)


def s2_spout(x, y, side, op, lit):
    """render_fc_drain spout scaled up; side=-1 points left. returns svg, mouth (x, y)."""
    sx = 1.7 * side
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({sx:.2f},1.7)">{spout(0, 0, 0.0, op)}</g>'
    if lit > 0:
        g += f'<circle cx="{x + side * 34:.1f}" cy="{y + 4:.1f}" r="{26 + 10 * lit:.1f}" fill="none" stroke="{C["accent"]}" stroke-width="3" opacity="{op * (1 - lit):.2f}"/>'
    return g, (x + side * 66, y + 10)


def s2_stream(t, t0, mx, my, side, land_y, reach):
    if t < t0:
        return ""
    g = cl((t - t0) / 0.5)
    fall = land_y - my
    pts = [(mx + side * reach * s, my + fall * s * s) for s in (i / 16 for i in range(17))]
    vis = partial(pts, g)
    o = [f'<path d="{poly_d(vis)}" fill="none" stroke="{C["water_light"]}" stroke-width="7" stroke-linecap="round" opacity="0.55"/>']
    for k in range(6):
        s = ((t - t0) * 1.6 + k / 6) % 1.0
        if s <= g:
            o.append(droplet(mx + side * reach * s, my + fall * s * s, 8, op=0.9, col="water_light"))
    sp = cl((t - t0 - 0.4) / 0.3)
    if sp > 0:
        lx = mx + side * reach
        o.append(f'<ellipse cx="{lx:.1f}" cy="{land_y - 3:.1f}" rx="{22 + 6 * math.sin(t * 9):.1f}" ry="6" fill="{C["water"]}" opacity="{0.7 * sp:.2f}"/>')
    return "".join(o)


def s2_frame(t):
    o = [head(), title_block("Dragon-head spouts", "on a marble terrace", "section through a hall · schematic, not to scale")]
    top_y = S2_PAVE - S2_TH * len(S2_TIERS)
    # rain over the hall and terrace (drawn first: structure sits in front)
    o.append(rain(t, cl((t - 3.4) / 0.6) * (1 - 0.4 * cl((t - 11) / 1.5)), 400, 1520, 310, top_y, n=40, seed=2))
    # paving
    o.append(rect(60, S2_PAVE, W - 120, 60, "soil", sw=0) + path(f"M 60,{S2_PAVE} L {W - 60},{S2_PAVE}", "none", sw=6, stroke="stone_dark"))
    # water spreading on the paving
    wp = eo((t - 7.2) / 2.5)
    if wp > 0:
        x0 = S2_CX - S2_TIERS[0] / 2
        x1 = S2_CX + S2_TIERS[0] / 2
        o.append(rect(x0 - 300 * wp, S2_PAVE - 7, 300 * wp, 7, "water", sw=0, op=0.85))
        o.append(rect(x1, S2_PAVE - 7, 300 * wp, 7, "water", sw=0, op=0.85))
        o.append(flow_drops(t, 7.4, [(x0 - 40, S2_PAVE - 14), (80, S2_PAVE - 14)], col="water_light", n=4, speed=0.5, r=8, op=wp))
        o.append(flow_drops(t, 7.4, [(x1 + 40, S2_PAVE - 14), (W - 80, S2_PAVE - 14)], col="water_light", n=4, speed=0.5, r=8, op=wp))
    wt = eo((t - 8.6) / 0.6)
    if wt > 0:
        o.append(text(80, 892, "← to the courtyard ditches", 28, "water_light", op=wt))
        o.append(text(W - 80, 892, "to the courtyard ditches →", 28, "water_light", anchor="end", op=wt))
    # tiers
    for i, w in enumerate(S2_TIERS):
        r = s2_tier_rise(i, t)
        if r <= 0:
            continue
        y = S2_PAVE - S2_TH * (i + 1)
        o.append(f'<g opacity="{r:.3f}" transform="translate(0,{-30 * (1 - r):.1f})">'
                 + rect(S2_CX - w / 2, y, w, S2_TH, "stone", sw=4, stroke="stone_dark")
                 + rect(S2_CX - w / 2, y, w, 9, "stone_light", sw=0)
                 + "".join(f'<line x1="{S2_CX - w / 2 + k * 40}" y1="{y + 12}" x2="{S2_CX - w / 2 + k * 40}" y2="{y + S2_TH - 6}" stroke="{C["stone_dark"]}" stroke-width="2" opacity="0.5"/>'
                           for k in range(1, int(w / 40)))
                 + '</g>')
    # hall on top
    ha = eo((t - 2.3) / 0.6)
    if ha > 0:
        o.append(f'<g opacity="{ha:.3f}">' + rect(S2_CX - 280, top_y - 150, 560, 150, "stone_dark", sw=4)
                 + "".join(rect(S2_CX - 250 + k * 100, top_y - 140, 22, 140, "roof_dark", sw=0) for k in range(6))
                 + path(f"M {S2_CX - 370},{top_y - 150} L {S2_CX + 370},{top_y - 150} L {S2_CX + 290},{top_y - 236} "
                        f"L {S2_CX - 290},{top_y - 236} Z", "roof", sw=5, stroke="roof_dark")
                 + path(f"M {S2_CX - 260},{top_y - 236} L {S2_CX + 260},{top_y - 236} L {S2_CX + 200},{top_y - 270} "
                        f"L {S2_CX - 200},{top_y - 270} Z", "roof", sw=5, stroke="roof_dark") + '</g>')
    # height dimension
    da = eo((t - 2.6) / 0.6)
    if da > 0:
        dx = S2_CX + S2_TIERS[0] / 2 + 130
        o.append(f'<g opacity="{da:.3f}">' + arrow(dx, (S2_PAVE + top_y) / 2, dx, top_y, 1.0, col="ink", sw=4, hl=16)
                 + arrow(dx, (S2_PAVE + top_y) / 2, dx, S2_PAVE, 1.0, col="ink", sw=4, hl=16)
                 + text(dx + 24, (S2_PAVE + top_y) / 2 + 4, "~8 m", 46, "gold")
                 + text(dx + 24, (S2_PAVE + top_y) / 2 + 42, "three tiers", 28, "ink_dim", weight="normal") + '</g>')
    # spouts + streams, both edges of every tier
    for i, w in enumerate(S2_TIERS):
        if s2_tier_rise(i, t) < 1:
            continue
        y = S2_PAVE - S2_TH * (i + 1) + S2_TH * 0.42
        land = S2_PAVE if i == 0 else S2_PAVE - S2_TH * i
        reach = 70 if i else 110
        fire = S2_FIRE[i]
        for side in (-1, 1):
            ex = S2_CX + side * w / 2
            lit = cl((t - fire) / 0.6) if t >= fire else 0
            svg, (mx, my) = s2_spout(ex, y, side, eo((t - 4.0) / 0.5), lit)
            o.append(s2_stream(t, fire, mx, my, side, land, reach))
            o.append(svg)
    sa = eo((t - 4.0) / 0.5)
    if sa > 0:
        lx = S2_CX + S2_TIERS[2] / 2 + 70
        o.append(f'<g opacity="{sa:.3f}"><line x1="{lx - 10}" y1="{top_y + 30}" x2="{lx + 70}" y2="{top_y - 60}" stroke="{C["accent"]}" stroke-width="3"/>'
                 + text(lx + 78, top_y - 66, "dragon-head spout", 30, "ink") + '</g>')
    # count tag (museum figure, not a drawn count)
    ca = eo((t - 6.4) / 0.6)
    if ca > 0:
        o.append(f'<g opacity="{ca:.3f}">' + rect(1300, 110, 560, 160, "card", sw=3, rx=16, stroke="accent")
                 + text(1326, 154, "dragon-head spouts", 28, "ink_dim")
                 + text(1326, 206, "museum: over 1,000", 42, "gold")
                 + text(1326, 246, "only a few drawn here", 24, "ink_dim", weight="normal") + '</g>')
    ea = eo((t - 10.0) / 0.6)
    if ea > 0:
        o.append(text(80, 300, "they empty the platforms fast", 32, "water_light", op=ea))
    o.append(brand())
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- S3 ditches + culverts (16 s)
G_X0, G_Y0, G_CW, G_CH, G_L = 120, 262, 230, 170, 34
G_COLS, G_ROWS = 4, 3
G_X1 = G_X0 + G_COLS * G_CW + (G_COLS - 1) * G_L
G_Y1 = G_Y0 + G_ROWS * G_CH + (G_ROWS - 1) * G_L
VX = [G_X0 - G_L / 2] + [G_X0 + (c + 1) * G_CW + c * G_L + G_L / 2 for c in range(G_COLS - 1)] + [G_X1 + G_L / 2]
HY = [G_Y0 + (r + 1) * G_CH + r * G_L + G_L / 2 for r in range(G_ROWS - 1)]
COL_Y = G_Y1 + G_L / 2               # collector lane along the south edge
OUT_X = VX[-1]


def s3_segments():
    """(pts, open_forever) - ditch pieces; a few stay open, most go underground."""
    segs = []
    ys = [G_Y0 - 10] + HY + [COL_Y]
    for i, x in enumerate(VX):
        for j in range(len(ys) - 1):
            segs.append(([(x, ys[j]), (x, ys[j + 1])], (i, j) in {(1, 0), (3, 1)}))
    for j, y in enumerate(HY):
        for i in range(len(VX) - 1):
            segs.append(([(VX[i + 1], y), (VX[i], y)] if i < 2 else [(VX[i], y), (VX[i + 1], y)], (i, j) in {(2, 0)}))
    for i in range(len(VX) - 1):
        segs.append(([(VX[i], COL_Y), (VX[i + 1], COL_Y)], False))
    return segs


SEGS = s3_segments()


def s3_frame(t):
    o = [head(), title_block("Ditches above,", "culverts below", "plan view · courtyard grid · north up")]
    ga = eo(t / 0.8)
    # courtyards with a hall in each
    for r in range(G_ROWS):
        for c in range(G_COLS):
            x = G_X0 + c * (G_CW + G_L)
            y = G_Y0 + r * (G_CH + G_L)
            a = ga * eo((t - 0.15 * (r * G_COLS + c) / 2) / 0.5)
            o.append(rect(x, y, G_CW, G_CH, "card", sw=3, stroke="stone_dark", op=a))
            o.append(rect(x + 45, y + 45, G_CW - 90, G_CH - 90, "roof", sw=3, stroke="roof_dark", op=a))
    # ditches: draw open (2.0-5.0), then most turn into underground culverts (6.0-9.0)
    n = len(SEGS)
    for k, (pts, stays_open) in enumerate(SEGS):
        p = eo((t - 2.0 - 2.4 * k / n) / 0.6)
        if p <= 0:
            continue
        vis = partial(pts, p)
        hide = 0.0 if stays_open else eo((t - 6.0 - 2.4 * ((k * 7) % n) / n) / 0.6)
        if hide < 1:
            o.append(f'<path d="{poly_d(vis)}" fill="none" stroke="{C["water"]}" stroke-width="12" stroke-linecap="round" opacity="{1 - hide:.3f}"/>')
        if hide > 0:
            o.append(f'<path d="{poly_d(vis)}" fill="none" stroke="{C["culvert"]}" stroke-width="18" stroke-linecap="round" opacity="{hide:.3f}"/>'
                     f'<path d="{poly_d(vis)}" fill="none" stroke="{C["water"]}" stroke-width="6" stroke-dasharray="14 12" '
                     f'stroke-dashoffset="{-t * 40:.1f}" opacity="{hide:.3f}"/>')
    # flowing water (vertical lanes run south, collector runs east to the outlet)
    if t > 9.0:
        fa = cl((t - 9.0) / 0.6)
        for x in VX[1:-1]:
            o.append(flow_drops(t, 9.0, [(x, G_Y0), (x, COL_Y)], col="water_light", n=4, speed=0.35, r=7, op=fa))
        o.append(flow_drops(t, 9.0, [(VX[0], COL_Y), (OUT_X, COL_Y)], col="water_light", n=6, speed=0.3, r=7, op=fa))
    oa = eo((t - 9.4) / 0.6)
    if oa > 0:
        o.append(arrow(OUT_X, COL_Y, OUT_X + 90, COL_Y, oa, col="water", sw=10, hl=24))
        o.append(text(OUT_X + 110, COL_Y + 10, "to the Inner Golden Water River", 28, "water_light", op=oa))
    # section inset (right column)
    ia = eo((t - 5.2) / 0.6)
    if ia > 0:
        x0, y0, sy = 1270, 236, 380
        o.append(f'<g opacity="{ia:.3f}">' + rect(x0, y0, 580, 330, "card", sw=3, rx=16, stroke="stone_dark")
                 + text(x0 + 24, y0 + 40, "SECTION", 24, "ink_dim")
                 + path(f"M {x0 + 20},{sy} L {x0 + 110},{sy} L {x0 + 110},{sy + 46} L {x0 + 190},{sy + 46} L {x0 + 190},{sy} "
                        f"L {x0 + 560},{sy} L {x0 + 560},{y0 + 310} L {x0 + 20},{y0 + 310} Z", "soil", sw=4, stroke="soil_line")
                 + rect(x0 + 114, sy + 24, 72, 20, "water", sw=0)
                 + rect(x0 + 330, sy + 52, 170, 78, "culvert", sw=4, stroke="stone_dark")
                 + rect(x0 + 318, sy + 34, 194, 18, "stone", sw=3, stroke="stone_dark")
                 + rect(x0 + 336, sy + 100, 158, 26, "water", sw=0)
                 + path(f"M {x0 + 20},{sy} L {x0 + 110},{sy} M {x0 + 190},{sy} L {x0 + 560},{sy}", "none", sw=6, stroke="stone_light")
                 + text(x0 + 150, sy - 20, "open ditch", 26, "water_light", anchor="middle")
                 + text(x0 + 415, sy - 20, "covered culvert", 26, "ink", anchor="middle")
                 + '</g>')
    # legend
    la = eo((t - 3.0) / 0.6)
    if la > 0:
        lx, ly = 1280, 610
        o.append(f'<g opacity="{la:.3f}"><line x1="{lx}" y1="{ly}" x2="{lx + 70}" y2="{ly}" stroke="{C["water"]}" stroke-width="12" stroke-linecap="round"/>'
                 + text(lx + 96, ly + 10, "open ditch", 28, "ink") + '</g>')
    lb = eo((t - 6.2) / 0.6)
    if lb > 0:
        lx, ly = 1560, 610
        o.append(f'<g opacity="{lb:.3f}"><line x1="{lx}" y1="{ly}" x2="{lx + 70}" y2="{ly}" stroke="{C["culvert"]}" stroke-width="18" stroke-linecap="round"/>'
                 f'<line x1="{lx}" y1="{ly}" x2="{lx + 70}" y2="{ly}" stroke="{C["water"]}" stroke-width="6" stroke-dasharray="14 12"/>'
                 + text(lx + 96, ly + 10, "underground", 28, "ink") + '</g>')
    ta = eo((t - 10.2) / 0.7)
    if ta > 0:
        o.append(f'<g opacity="{ta:.3f}">' + rect(1270, 656, 580, 132, "card", sw=3, rx=16, stroke="accent")
                 + text(1560, 712, "about 15 km of ditches", 40, "gold", anchor="middle")
                 + text(1560, 760, "~13 km hidden underground", 32, "ink", anchor="middle") + '</g>')
    o.append(pill(W - 60, 96, "diagram not to scale", 26, "accent", op=eo((t - 1.0) / 0.5), anchor="end"))
    o.append(brand())
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- S4 Golden Water River + moat (14 s)
WX0, WY0, WX1, WY1 = 780, 236, 1760, 846     # palace wall (schematic crop, north up)
MT = 34                                      # moat band thickness
BOW = quad((880, 470), (1270, 770), (1660, 470))
RIVER = [(WX0 - MT / 2, 300), (880, 300)] + BOW + [(1660, 700), (WX1 - 20, 790), (WX1 + MT / 2, 790)]
MOAT_RUN = [(WX1 + MT / 2, 790), (WX1 + MT / 2, WY1 + MT / 2), (WX1 + MT / 2 + 110, WY1 + MT / 2)]
BRIDGES = [(0, 3.0), (-52, 3.3), (52, 3.6), (-104, 4.8), (104, 5.1)]


def bow_y(x):
    for (x1, y1), (x2, y2) in zip(BOW, BOW[1:]):
        if x1 <= x <= x2:
            return y1 + (y2 - y1) * (x - x1) / max(x2 - x1, 1e-6)
    return BOW[-1][1]


def s4_frame(t):
    o = [head(), title_block("Inner Golden", "Water River", "plan · north up · schematic, not to scale")]
    pa = eo(t / 0.8)
    dim = 1 - 0.55 * eo((t - 9.6) / 0.6)
    # moat band + palace wall
    o.append(f'<g opacity="{pa * dim:.3f}">'
             + rect(WX0 - MT, WY0 - MT, WX1 - WX0 + 2 * MT, WY1 - WY0 + 2 * MT, "water_deep", sw=0, rx=4)
             + rect(WX0, WY0, WX1 - WX0, WY1 - WY0, "card", sw=8, stroke="stone_light")
             + '</g>')
    ga = eo((t - 0.6) / 0.6) * dim
    if ga > 0:
        o.append(f'<g opacity="{ga:.3f}">'
                 + rect(1140, 352, 260, 60, "roof", sw=4, stroke="roof_dark")
                 + text(1270, 336, "Gate of Supreme Harmony", 26, "ink", anchor="middle")
                 + rect(1170, WY1 - 46, 200, 46, "roof", sw=4, stroke="roof_dark")
                 + text(1270, WY1 - 60, "Meridian Gate", 26, "ink", anchor="middle")
                 + arrow(WX1 - 60, 330, WX1 - 60, 270, 1.0, col="ink", sw=5, hl=16)
                 + text(WX1 - 60, 360, "N", 28, "ink", anchor="middle") + '</g>')
    # river draws in
    rp = eo((t - 0.8) / 1.8)
    if rp > 0:
        vis = partial(RIVER, rp)
        o.append(f'<g opacity="{dim:.3f}"><path d="{poly_d(vis)}" fill="none" stroke="{C["water_deep"]}" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/>'
                 f'<path d="{poly_d(vis)}" fill="none" stroke="{C["water"]}" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/></g>')
    # bow label
    bl = eo((t - 2.2) / 0.5) * dim
    if bl > 0:
        o.append(text(1270, 520, "bow-shaped river", 28, "water_light", anchor="middle", op=bl))
    # bridges (3 first built 1417, 5 by 1465)
    for dx, tb in BRIDGES:
        b = eo((t - tb) / 0.35)
        if b <= 0:
            continue
        bx = 1270 + dx
        by = bow_y(bx)
        o.append(f'<g opacity="{b * dim:.3f}">' + rect(bx - 12, by - 40 * b, 24, 80 * b, "stone_light", sw=3, rx=4, stroke="stone_dark") + '</g>')
    # water flowing along the river and out through the moat
    if t > 2.6:
        fa = cl((t - 2.6) / 0.6) * dim
        o.append(flow_drops(t, 2.6, RIVER, col="water_light", n=14, speed=0.12, r=8, op=fa))
    ma = eo((t - 7.0) / 0.6)
    if ma > 0:
        o.append(f'<g opacity="{1 - eo((t - 9.6) / 0.6):.3f}">' + flow_drops(t, 7.0, MOAT_RUN, col="water_light", n=5, speed=0.45, r=8, op=ma)
                 + arrow(WX1 + MT, WY1 + MT / 2, W - 30, WY1 + MT / 2, ma, col="water", sw=10, hl=24)
                 + text(WX1 + MT + 40, WY1 - 6, "out", 28, "water_light", op=ma) + '</g>')
    # inflow arrows: courtyard culverts feeding the river
    ia = eo((t - 5.6) / 0.6) * dim
    if ia > 0:
        for (x1, y1, x2, y2) in ((1010, 430, 1010, 520), (1530, 430, 1530, 520), (1120, 720, 1120, 650), (1420, 720, 1420, 650)):
            o.append(f'<g opacity="{ia:.3f}">' + arrow(x1, y1, x2, y2, 1.0, col="water_light", sw=5, hl=16) + '</g>')
        o.append(text(1436, 712, "culverts feed in", 24, "ink_dim", weight="normal", op=ia))
    # left column cards
    ba = eo((t - 3.0) / 0.5)
    if ba > 0:
        o.append(f'<g opacity="{ba:.3f}">' + rect(80, 280, 610, 130, "card", sw=3, rx=16, stroke="accent")
                 + text(106, 334, "5 marble bridges", 40, "ink")
                 + text(106, 382, "3 in 1417 · 5 by 1465" if t >= 4.8 else "first built 1417: 3", 30, "gold") + '</g>')
    mca = eo((t - 6.6) / 0.6)
    if mca > 0:
        o.append(f'<g opacity="{mca:.3f}">' + rect(80, 440, 610, 130, "card", sw=3, rx=16, stroke="water")
                 + text(106, 494, "then into the moat", 30, "ink_dim")
                 + text(106, 546, "52 m wide, 6 m deep", 40, "water_light") + '</g>')
        if t < 9.6:
            pulse = 0.5 + 0.5 * math.sin((t - 6.6) * 6)
            o.append(f'<rect x="{WX0 - MT}" y="{WY0 - MT}" width="{WX1 - WX0 + 2 * MT}" height="{WY1 - WY0 + 2 * MT}" fill="none" '
                     f'stroke="{C["water_light"]}" stroke-width="5" opacity="{mca * pulse:.2f}"/>')
    # recap ribbon
    ra = eo((t - 9.8) / 0.6)
    if ra > 0:
        o.append(rect(70, 640, 1780, 230, "card", sw=3, rx=20, op=ra, stroke="accent"))
        o.append(text(960, 700, "how the palace drains", 30, "ink_dim", anchor="middle", op=ra))
        words = ["slope", "spouts", "culverts", "river", "moat"]
        cw, gap = 270, 82
        x = 960 - (5 * cw + 4 * gap) / 2
        for k, w in enumerate(words):
            ca = eo((t - 10.2 - 0.45 * k) / 0.4)
            if ca > 0:
                o.append(rect(x, 728, cw, 100, "bg", sw=4, rx=50, op=ca, stroke="gold"))
                o.append(text(x + cw / 2, 793, w, 44, "gold", anchor="middle", op=ca))
                if k < 4:
                    o.append(text(x + cw + gap / 2, 795, ">", 50, "ink", anchor="middle", op=ca))
            x += cw + gap
    o.append(brand())
    o.append("</svg>")
    return "".join(o)


# ---------------------------------------------------------------- driver
SCENES = {"S1-slope": (s1_frame, 12.0), "S2-terrace-spouts": (s2_frame, 14.0),
          "S3-ditches-culverts": (s3_frame, 16.0), "S4-golden-river-moat": (s4_frame, 14.0)}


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
