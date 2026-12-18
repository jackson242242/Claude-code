#!/usr/bin/env python3
"""Assemble M-Long #2 "Forbidden City Drainage" (16:9) from:
  - vo.mp3                     (OpenAI TTS marin, 22 paragraph chunks)
  - img/*.jpg                  (slug-named Pexels FC photos, Ken-Burns)
  - diagrams/S1..S4.mp4 + *_still.png (code-drawn, render_diagrams_fcdrain.py)
  - a music bed at low gain under the voice
Beats keyed to narration paragraph boundaries (per-chunk durations from tts.log).
All on-screen text ENGLISH ONLY. Pattern: runs/2026-11-13-L/build_longform.py.
"""
import json, os, re, subprocess, sys

ROOT = "/home/user/Claude-code"
RUN = f"{ROOT}/automation/youtube/runs/2026-12-18-L"
DIA = f"{RUN}/diagrams"
IMG = f"{RUN}/img"
BED = f"{ROOT}/automation/youtube/assets/music/underscore-docu-02.mp3"
TTSLOG = f"{RUN}/tts.log"
SEG, TXT = f"{RUN}/seg", f"{RUN}/txt"
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FD = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
ACCENT, RED, WHITE, BLUE = "0xF2B134", "0xE8513A", "white", "0x58B6E8"
FPS = 30

# fallback fonts if Inter not present
if not os.path.exists(FB):
    for c in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(c): FB = FD = c; break

os.makedirs(SEG, exist_ok=True); os.makedirs(TXT, exist_ok=True)
for f in os.listdir(SEG): os.remove(os.path.join(SEG, f))

def sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        print("FFMPEG FAIL:\n", cmd, "\n", r.stderr[-1800:]); sys.exit(1)

def dur(path):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=nw=1:nk=1",path], capture_output=True, text=True).stdout.strip())

# ---------- 1. paragraph timeline ----------
log = open(TTSLOG).read()
chunk = [float(x) for x in re.findall(r"ok \((\d+\.\d+)s, WER", log)]
paras = [p for p in re.split(r"\n\s*\n", open(f"{RUN}/voiceover.txt").read()) if p.strip()]
assert len(chunk) == len(paras), (len(chunk), len(paras))
VO = dur(f"{RUN}/vo.mp3")
gap = (VO - sum(chunk)) / (len(chunk) - 1)
starts, t = [], 0.0
for d in chunk:
    starts.append(t); t += d + gap
spans = [(starts[i], starts[i] + chunk[i] + (gap if i < len(chunk)-1 else 0.0)) for i in range(len(chunk))]
print(f"VO {VO:.2f}s, {len(paras)} paragraphs, gap {gap:.3f}s")

# ---------- 2. text helper ----------
_n = [0]
def tfile(s):
    _n[0] += 1
    p = f"{TXT}/t{_n[0]:03d}.txt"; open(p, "w").write(s); return p

def draw(s, size, y, color=WHITE, font=FD, x="80", frm=None, to=None, box=False):
    f = f"drawtext=fontfile={font}:textfile={tfile(s)}:fontcolor={color}:fontsize={size}:x={x}:y={y}"
    f += ":box=1:boxcolor=0x15110d@0.80:boxborderw=18" if box else ":shadowcolor=black@0.85:shadowx=4:shadowy=4"
    if frm is not None or to is not None:
        a, b = frm if frm is not None else 0, to if to is not None else 99999
        f += f":enable='between(t,{a},{b})'"
    return f

def big(s, y=120, size=92, color=ACCENT, **kw):  return draw(s, size, str(y), color, FD, "80", **kw)
def low(s, y=958, size=44, **kw):                return draw(s, size, str(y), WHITE, FB, "80", box=True, **kw)
def low2(s, y=864, size=48, color=ACCENT, **kw): return draw(s, size, str(y), color, FD, "80", box=True, **kw)

# ---------- 3. primitives ----------
def photo_seg(out, d, img, anchor=0.3, z="1+0.00032*on", grade="", extra=""):
    n = max(2, int(round(d * FPS)))
    vf = (f"scale=1920:-2,crop=1920:1080:0:(ih-1080)*{anchor}{grade},"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps={FPS},setsar=1")
    if extra: vf += "," + extra
    sh(f'ffmpeg -y -loglevel error -loop 1 -i "{img}" -t {d:.3f} -vf "{vf}" '
       f'-c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r {FPS} -an "{out}"')

def still_seg(out, d, png, z="1+0.0003*on", extra=""):
    n = max(2, int(round(d * FPS)))
    vf = (f"scale=1920:1080,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps={FPS},setsar=1")
    if extra: vf += "," + extra
    sh(f'ffmpeg -y -loglevel error -loop 1 -i "{png}" -t {d:.3f} -vf "{vf}" '
       f'-c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r {FPS} -an "{out}"')

def card_seg(out, d, img, extra=""):
    n = max(2, int(round(d * FPS)))
    vf = (f"scale=1920:-2,crop=1920:1080:0:(ih-1080)*0.35,boxblur=22:2,eq=brightness=-0.26:saturation=0.6,"
          f"zoompan=z='1+0.0002*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps={FPS},setsar=1")
    if extra: vf += "," + extra
    sh(f'ffmpeg -y -loglevel error -loop 1 -i "{img}" -t {d:.3f} -vf "{vf}" '
       f'-c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r {FPS} -an "{out}"')

def anim_seg(out_base, d, name, ss=0.0, extra=""):
    src, png = f"{DIA}/{name}.mp4", f"{DIA}/{name}_still.png"
    avail = max(0.0, dur(src) - ss); outs = []; play = min(d, avail)
    if play > 0.15:
        o = f"{out_base}a.mp4"; outs.append(o)
        sh(f'ffmpeg -y -loglevel error -ss {ss:.3f} -t {play:.3f} -i "{src}" -vf "scale=1920:1080,setsar=1'
           + (("," + extra) if extra else "") + f'" -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r {FPS} -an "{o}"')
    rest = d - play
    if rest > 0.15:
        o = f"{out_base}b.mp4"; outs.append(o)
        ex = re.sub(r"between\(t,([\d.]+),([\d.]+)\)",
                    lambda m: f"between(t,{max(0.0,float(m.group(1))-play):.2f},{max(0.0,float(m.group(2))-play):.2f})",
                    extra) if extra else ""
        still_seg(o, rest, png, z="1+0.00018*on", extra=ex)
    return outs

# ---------- 4. beat plan (one entry per narration paragraph) ----------
I_STORM = f"{IMG}/tourists-at-the-forbidden-city-in-beijing-31639351.jpg"
I_HALL  = f"{IMG}/hall-of-supreme-harmony-in-forbidden-city-18549556.jpg"
I_MAJ   = f"{IMG}/majestic-view-of-the-forbidden-city-in-beijing-41559627.jpg"
I_SKY   = f"{IMG}/forbidden-city-in-beijing-under-clear-skies-39468937.jpg"
I_ANC   = f"{IMG}/forbidden-city-ancient-architecture-in-beijing-28956203.jpg"
I_BLD   = f"{IMG}/building-in-forbidden-city-in-beijing-in-china-20683315.jpg"
I_TRAD  = f"{IMG}/traditional-architecture-of-the-forbidden-city-39468928.jpg"
I_TRAD2 = f"{IMG}/traditional-chinese-architecture-in-forbidden-city-40213045.jpg"
I_FC    = f"{IMG}/the-forbidden-city-beijing-3229784.jpg"
I_MAIN  = f"{IMG}/forbidden-city-main-hall-in-beijing-china-41559624.jpg"
I_HIST  = f"{IMG}/historical-scene-at-the-forbidden-city-in-china-35139429.jpg"
I_THRONE= f"{IMG}/imperial-throne-room-in-beijing-s-forbidden-city-41595243.jpg"

P = [
 dict(k="photo", img=I_STORM, anchor=0.45, ov=lambda d:[low("Beijing · July 2016", frm=0.4, to=7.5),
      big("NO PUMPS. JUST GEOMETRY.", y=110, size=72, frm=9.0, to=d)]),
 dict(k="photo", img=I_HALL, anchor=0.30, ov=lambda d:[big("WHERE DOES THE RAIN GO?", y=110, size=78)]),
 dict(k="photo", img=I_MAJ, anchor=0.35, ov=lambda d:[big("90+ HALLS · 720,000 m²", y=110, size=70),
      low("all drained by gravity — no machinery", frm=1.2)]),
 dict(k="photo", img=I_SKY, anchor=0.30, ov=lambda d:[big("1406 – 1420", y=110, size=110, color=WHITE),
      low("UNESCO 1987 · they tilted the ground, on purpose", frm=1.2)]),
 dict(k="anim", src="S1-slope", ov=lambda d:[low2("North 46.05 m  →  South 44.28 m", frm=0.5),
      low("< 2 m of fall over ~960 m  ≈  0.1%", frm=1.4)]),
 dict(k="photo", img=I_ANC, anchor=0.25, ov=lambda d:[low("Jingshan — by tradition, earth dug from the moat", frm=1.0)]),
 dict(k="photo", img=I_BLD, anchor=0.5, ov=lambda d:[big("MARBLE TERRACE  ≈ 8 m", y=110, size=66),
      low("rain that lands here can't soak into stone", frm=1.2)]),
 dict(k="anim", src="S2-terrace-spouts", ov=lambda d:[low2("Dragon-head spouts — chishou", frm=0.5),
      low("they throw rainwater clear of the marble", frm=1.4)]),
 dict(k="photo", img=I_HALL, anchor=0.5, ov=lambda d:[big("“OVER 1,000”", y=110, size=96),
      low("some guides say 1,412 — the counts disagree", frm=1.2)]),
 dict(k="photo", img=I_TRAD2, anchor=0.30, ov=lambda d:[low("decoration that is also a storm drain", frm=0.9)]),
 dict(k="photo", img=I_FC, anchor=0.4, ov=lambda d:[low("open ditches & iron gratings → hidden culverts", frm=0.9)]),
 dict(k="anim", src="S3-ditches-culverts", ov=lambda d:[low2("~15 km of ditches · ~13 km underground", frm=0.5),
      low("diagram not to scale", frm=1.4)]),
 dict(k="photo", img=I_MAIN, anchor=0.35, ov=lambda d:[big("TWO SYSTEMS", y=110, size=80),
      low("platforms drain by spouts · courtyards by ditches", frm=1.2)]),
 dict(k="anim", src="S4-golden-river-moat", ov=lambda d:[low2("Inner Golden Water River · 5 bridges", frm=0.5),
      low("1417: three bridges  →  1465: five", frm=1.4)]),
 dict(k="photo", img=I_MAJ, anchor=0.4, ov=lambda d:[big("MOAT  52 m × 6 m", y=110, size=76),
      low("nothing in the chain is ever lifted uphill", frm=1.2)]),
 dict(k="photo", img=I_HIST, anchor=0.3, ov=lambda d:[big("JULY 2016: STAYED DRY", y=110, size=64),
      low("— China Daily · AsiaNews", frm=1.2)]),
 dict(k="photo", img=I_STORM, anchor=0.45, ov=lambda d:[big("“NEVER FLOODS”? NO.", y=110, size=66, color=RED),
      low("the Palace Museum itself has said so", frm=1.2)]),
 dict(k="photo", img=I_SKY, anchor=0.30, ov=lambda d:[low2("dredged 1× → 3× a year", frm=0.5),
      low("July 31, 2023: standing water inside the museum", frm=1.4)]),
 dict(k="photo", img=I_BLD, anchor=0.45, ov=lambda d:[low("what clogs it now: our plastic bottles & bags", frm=0.9)]),
 dict(k="photo", img=I_ANC, anchor=0.25, ov=lambda d:[big("THE FIRST “SPONGE CITY”?", y=110, size=60),
      low("modern flood planners still study it", frm=1.2)]),
 dict(k="photo", img=I_THRONE, anchor=0.3, ov=lambda d:[big("SLOPE · SPOUTS · CULVERTS", y=110, size=58),
      low("one river · one moat · no pumps", frm=1.2)]),
 dict(k="photo", img=I_HALL, anchor=0.2, z="1.10-0.0004*on", ov=lambda d:[big("NEXT: THE GREAT WALL", y=110, size=66),
      low("subscribe — “How Ancient China Built It”", frm=1.2)]),
]
assert len(P) == len(paras), f"plan {len(P)} vs paragraphs {len(paras)}"

# ---------- 5. render beats ----------
order = []
for i, (sp, spec) in enumerate(zip(spans, P)):
    d = sp[1] - sp[0]
    ov = ",".join(spec["ov"](d)) if spec.get("ov") else ""
    base = f"{SEG}/{i+1:03d}"; k = spec["k"]
    if k == "photo":
        o = base + ".mp4"
        photo_seg(o, d, spec["img"], spec.get("anchor", 0.3), spec.get("z", "1+0.00032*on"), spec.get("grade", ""), ov)
        order.append(o)
    elif k == "card":
        o = base + ".mp4"; card_seg(o, d, spec["img"], ov); order.append(o)
    elif k == "anim":
        order += anim_seg(base, d, spec["src"], spec.get("ss", 0.0), ov)
    print(f"  beat {i+1:2d}/{len(P)} {k:5s} {d:6.2f}s", flush=True)

# ---------- 6. concat + audio ----------
lst = f"{SEG}/list.txt"
open(lst, "w").write("".join(f"file '{os.path.basename(o)}'\n" for o in order))
sh(f'cd "{SEG}" && ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy video.mp4')
vd = dur(f"{SEG}/video.mp4")
print(f"video track {vd:.2f}s vs vo {VO:.2f}s")

out = f"{RUN}/final.mp4"
sh(f'ffmpeg -y -loglevel error -i "{SEG}/video.mp4" -i "{RUN}/vo.mp3" -i "{BED}" '
   f'-filter_complex "[2:a]aloop=loop=-1:size=2e9,volume=0.10,afade=t=out:st={VO-5:.2f}:d=4.5[m];'
   f'[1:a]volume=1.0[v];[v][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,'
   f'loudnorm=I=-16:TP=-1.5:LRA=11[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest "{out}"')
print("WROTE", out, round(dur(out), 2), "s")
