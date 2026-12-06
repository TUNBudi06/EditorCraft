#!/usr/bin/env python3
"""MenikahSalafi trailer from the real website, built in EffectCraft. Writes film/ms/web-trailer.jsx.

Every picture is captured from https://menikahsalafi.com with Playwright (film/ms/capture/capture.mjs and
parts.mjs): the logo badge, the hero headline and buttons, the hadith card, the value cards, the five step cards,
the CTA card. Colours are sampled from the captures; the only set type (the URL) uses the site's own font,
Argentum Sans, downloaded from the site. Member profiles (real people) are never captured or shown.

The film is a camera travelling sideways across the site's sections laid out as one strip, whip-panning
from section to section; inside each section the real elements arrive the way the site reveals them.

Run:  python3 scripts/build-ms-web-trailer.py
      effectcraft-cli script film/ms/web-trailer.jsx --empty --save-as $PWD/film/ms/ms-web-trailer.ecproj
      effectcraft-cli render --project $PWD/film/ms/ms-web-trailer.ecproj --comp "MenikahSalafi web" --out $PWD/out/ms-web-trailer.mp4 --format h264 --audio on
"""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAP = ROOT / "film/ms/capture/shots"
SFXD = ROOT / "film/ms/sfx"
W, H, FPS, DUR = 1920, 1080, 30, 23.3   # ends ~1.1 s after the last press (end hold <= 1.4 s)
F = 1 / FPS
CREAM = [247 / 255, 245 / 255, 239 / 255]      # sampled from the captures
DEEP = [22 / 255, 78 / 255, 59 / 255]          # the steps section
GREEN = [31 / 255, 111 / 255, 84 / 255]        # the site's primary (CTA buttons)

# beats: name, world x of the section, start, end (camera holds between start and end, whips between beats)
BEATS = [("logo", 0, 0.0, 2.6), ("hero", 1920, 3.2, 7.0), ("quote", 3840, 7.6, 11.0),
         ("why", 5760, 11.6, 14.6), ("steps", 7680, 15.2, 20.2), ("cta", 9600, 20.8, DUR)]
B = {n: dict(x=x, t=t0, end=t1) for n, x, t0, t1 in BEATS}

def eo(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3
def eio(u): u = min(max(u, 0), 1); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def frames(t0, t1): n = max(1, round((t1 - t0) * FPS)); return [t0 + (t1 - t0) * k / n for k in range(n + 1)]
def J(keys): return json.dumps([[round(t, 4), [round(x, 2) for x in v] if isinstance(v, list) else round(v, 3)] for t, v in keys])

# ── camera: hold on a beat (slow push-in), whip-pan to the next (pull back a little mid-whip) ──
def cam_at(t):
    for i, (n, x, t0, t1) in enumerate(BEATS):
        nxt = BEATS[i + 1] if i + 1 < len(BEATS) else None
        if t <= t1 or nxt is None:
            u = (t - t0) / max(t1 - t0, 1e-6)
            return x, 100 + 3 * min(max(u, 0), 1)
        if t < nxt[2]:
            u = (t - t1) / (nxt[2] - t1)
            return x + (nxt[1] - x) * eio(u), 103 - 6 * math.sin(math.pi * u)
    return BEATS[-1][1], 103
cam_pos, cam_scale = [], []
for t in frames(0, DUR):
    x, s = cam_at(t)
    cam_pos.append((t, [W / 2 - x * s / 100, H / 2])); cam_scale.append((t, [s, s]))   # zoom about the screen centre, not the strip origin

# ── elements: (name, file, beat, dx, dy, scale %, entry time, entry kind, extra) ──
# capture files are 2x; scale % is of the 2x pixels
E = [   # sized for a 1920 frame, readable on a phone; capture pixels are 2x
    ("Logo", "logo.png", "logo", 0, -10, 32.8, 0.15, "slam", {}),
    ("Hero headline", "parts/hero-h1.png", "hero", 0, -170, 107.6, 0.1, "rise", {}),
    ("Hero CTA", "parts/hero-cta.png", "hero", 0, 60, 140, 0.75, "rise", {"press": 2.0}),
    ("Hero features", "parts/hero-features.png", "hero", 0, 255, 91, 1.0, "rise", {}),
    ("Hadith card", "parts/quote.png", "quote", 0, 0, 107.6, 0.1, "swing", {}),
    ("Why header", "why.png", "why", 0, -300, 85, 0.05, "rise", {"mask": [600, 100, 2280, 440]}),
    ("Why privasi", "parts/why-privasi.png", "why", -590, 90, 70, 0.25, "rise", {}),
    ("Why syari", "parts/why-syari.png", "why", 0, 90, 70, 0.4, "rise", {}),
    ("Why tersaring", "parts/why-tersaring.png", "why", 590, 90, 70, 0.55, "rise", {}),
    ("Steps header", "steps.png", "steps", 0, -300, 85, 0.05, "rise", {"mask": [700, 140, 2180, 440]}),
] + [(f"Step {i + 1}", f"parts/step-{i + 1}.png", "steps", (i - 2) * 350, 90, 70.5, 0.35 + 0.55 * i, "slide", {}) for i in range(5)] + [
    ("CTA card", "parts/cta-card.png", "cta", 0, -60, 83.7, 0.1, "land", {}),
    ("CTA daftar", "parts/cta-daftar.png", "cta", -181, 32, 83.7, 0.1, "land", {"press": 1.5}),
]
SHADOW = {"Logo", "Hero features", "Hadith card", "Why privasi", "Why syari", "Why tersaring", "CTA card"}   # real cards only

def entry(kind, t0, x, y, s):
    """position, scale, opacity, y-rotation keys for an element arriving at t0 (land decelerates, no bounce)."""
    pos, sc, op, rot = [], [], [(0, 0), (t0 - F, 0), (t0 + 0.12, 100)], None
    if kind == "rise":
        pos = [(t, [x, y + 60 * (1 - eo((t - t0) / 0.55))]) for t in frames(t0, t0 + 0.55)]
    elif kind == "slide":
        pos = [(t, [x + 90 * (1 - eo((t - t0) / 0.6)), y]) for t in frames(t0, t0 + 0.6)]
    elif kind == "swing":
        pos = [(t, [x, y + 70 * (1 - eo((t - t0) / 0.8))]) for t in frames(t0, t0 + 0.8)]
        sc = [(t, [v, v]) for t in frames(t0, t0 + 0.8) for v in [s * (1.08 - 0.08 * eo((t - t0) / 0.8))]]
    elif kind == "slam":   # the logo: arrives from oversize
        sc = [(t, [v, v]) for t in frames(t0, t0 + 0.7) for v in [s * (2.6 - 1.6 * eo((t - t0) / 0.7))]] + [(2.6, [s * 1.05, s * 1.05])]
        op = [(0, 0), (t0 - F, 0), (t0 + 0.08, 100)]
    elif kind == "land":
        sc = [(t, [v, v]) for t in frames(t0, t0 + 0.6) for v in [s * (0.92 + 0.08 * eo((t - t0) / 0.6))]]
        pos = [(t, [x, y + 40 * (1 - eo((t - t0) / 0.6))]) for t in frames(t0, t0 + 0.6)]
    if not pos: pos = [(0, [x, y])]
    if not sc: sc = [(0, [s, s])]
    return pos, sc, op, rot

layers, presses = [], []
for name, f, beat, dx, dy, s, te, kind, extra in E:
    b = B[beat]; t0 = b["t"] + te; x = b["x"] + dx
    pos, sc, op, rot = entry(kind, t0, x, dy, s)
    if "press" in extra:           # a real press: down 2 frames, the target answers, back in 4
        tp = b["t"] + extra["press"]; base = sc[-1][1][0]
        sc = sc + [(tp, [base, base]), (tp + 2 * F, [base * 0.93, base * 0.93]), (tp + 6 * F, [base, base])]
        presses.append(tp)
    layers.append(dict(name=name, file=str(CAP / f), pos=pos, sc=sc, op=op, rot=rot, mask=extra.get("mask"), shadow=name in SHADOW))

# the URL, set in the site's own font, under the CTA card
url_t0 = B["cta"]["t"] + 1.0
url = dict(text="menikahsalafi.com", x=B["cta"]["x"], y=320, t0=url_t0)

# sound: room tone; a swish at each whip's fastest point; thump when the logo lands and when the CTA lands; clicks on presses
whips = [(BEATS[i][3] + BEATS[i + 1][2]) / 2 for i in range(len(BEATS) - 1)]
SFX = [("room.wav", 0, -6)] + [(f"step_{i % 5 + 1}.wav", w - 0.3, -10) for i, w in enumerate(whips)]
SFX += [("thump.wav", 0.15 + 0.7 * 0.35 - 0.36, -2), ("shine.wav", 0.9 - 0.19, -12), ("thump.wav", B["cta"]["t"] + 0.3 - 0.36, -6)]
SFX += [("click.wav", tp - 0.01, 2) for tp in presses]

JSX = f"""// generated by scripts/build-ms-web-trailer.py — edit that, not this
function keys(p, l) {{ for (var i = 0; i < l.length; i++) p.setValueAtTime(l[i][0], l[i][1]); }}
function fx(layer, name) {{ return layer.property("ADBE Effect Parade").addProperty(name); }}
function imp(path) {{ return app.project.importFile(new ImportOptions(new File(path))); }}
function rect(x0, y0, x1, y1) {{ var s = new Shape(); s.vertices = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]; s.closed = true; return s; }}

var comp = app.project.items.addComp("MenikahSalafi web", {W}, {H}, 1, {DUR}, {FPS});
comp.motionBlur = true;
var bg = comp.layers.addSolid({CREAM}, "Site cream", {W}, {H}, 1);

var cam = comp.layers.addShape(); cam.name = "Cam";
keys(cam.transform.position, {J(cam_pos)}); keys(cam.transform.scale, {J(cam_scale)});

// the steps section's deep green, a band in the world the camera travels into
var band = comp.layers.addShape(); band.name = "Steps section"; band.parent = cam;
var bv = band.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
bv.addProperty("ADBE Vector Shape - Rect").property("ADBE Vector Rect Size").setValue([{W}, {H * 2}]);   // exactly one frame wide: its edges only show mid-whip
bv.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue({DEEP});
band.transform.position.setValue([{B['steps']['x']}, 0]);

var L = {json.dumps(layers)};
for (var i = 0; i < L.length; i++) {{
  var e = L[i]; var l = comp.layers.add(imp(e.file)); l.name = e.name; l.parent = cam; l.motionBlur = true;
  if (e.mask) {{ var m = l.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"); m.property("ADBE Mask Shape").setValue(rect(e.mask[0], e.mask[1], e.mask[2], e.mask[3]));
    l.transform.anchorPoint.setValue([(e.mask[0] + e.mask[2]) / 2, (e.mask[1] + e.mask[3]) / 2]); }}
  if (e.name == "Logo") {{ var m2 = l.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"); var s = new Shape(); var k = 0.5523 * 640;
    s.vertices = [[640, 0], [1280, 640], [640, 1280], [0, 640]]; s.inTangents = [[-k, 0], [0, -k], [k, 0], [0, k]]; s.outTangents = [[k, 0], [0, k], [-k, 0], [0, -k]]; s.closed = true;
    m2.property("ADBE Mask Shape").setValue(s); }}
  keys(l.transform.position, e.pos); keys(l.transform.scale, e.sc); keys(l.transform.opacity, e.op);
  if (e.rot) {{ l.threeDLayer = true; keys(l.transform.yRotation, e.rot); }}
  if (e.shadow) {{ var ds = fx(l, "Drop Shadow"); ds.property("Opacity").setValue(16);
    ds.property("Distance").setValue(18); ds.property("Softness").setValue(60); ds.property("Direction").setValue(180); }}
}}

var t = comp.layers.addText("{url['text']}"); t.name = "URL"; t.parent = cam;
var td = t.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.value;
d.font = "Argentum Sans SemiBold"; d.fontSize = 52; d.fillColor = {GREEN}; d.applyStroke = false; d.justification = ParagraphJustification.CENTER_JUSTIFY; td.setValue(d);
keys(t.transform.position, {J([(url['t0'] + tt, [url['x'], url['y'] + 30 * (1 - eo(tt / 0.5))]) for tt in [k * F for k in range(16)]])});
keys(t.transform.opacity, {J([(0, 0), (url['t0'] - F, 0), (url['t0'] + 0.15, 100)])});

var fin = comp.layers.addSolid([1, 1, 1], "Finish", {W}, {H}, 1); fin.adjustmentLayer = true;
var vg = fx(fin, "Vignette"); vg.property("Amount").setValue(22);
var ag = fx(fin, "Add Grain"); ag.property("Viewing Mode").setValue(3); ag.property("Tweaking").property("Intensity").setValue(0.08);

function sfx(file, start, db) {{ var l = comp.layers.add(imp({json.dumps(str(SFXD))} + "/" + file)); l.startTime = start;
  l.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([db, db]); }}
{chr(10).join(f'sfx("{f}", {s:.3f}, {g});' for f, s, g in SFX)}
writeLn("built " + comp.numLayers + " layers, " + comp.duration + " s");
"""
(ROOT / "film/ms/web-trailer.jsx").write_text(JSX)
print(f"wrote film/ms/web-trailer.jsx  ({len(layers)} captured elements, presses at {[round(p, 2) for p in presses]})")
