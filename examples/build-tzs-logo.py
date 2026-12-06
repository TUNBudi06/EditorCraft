#!/usr/bin/env python3
"""TUNZEROSIX logo sting, built natively in EffectCraft (AE-style JSX). Writes film/tzs/logo.jsx.

The idea, from the name: the 0 is drawn by a point of light that cannot stop circling, faster each turn
(obsession); it locks into one solid ring with a single firm hit (trust); its energy curls inward into a 6
inside the 0, so the mark reads 06; the wordmark decodes in behind a scan line (new technology).
Cyan = the light that makes the mark, and nothing else.

Run:  python3 scripts/build-tzs-logo.py
      effectcraft-cli script film/tzs/logo.jsx --empty --save-as $PWD/film/tzs/tzs-logo.ecproj
      (vertical 9:16: python3 scripts/build-tzs-logo.py --vertical, then the same with logo-vertical.jsx)
      effectcraft-cli render --project $PWD/film/tzs/tzs-logo.ecproj --comp TUNZEROSIX --out $PWD/out/tzs-logo.mp4 --format h264 --audio on
"""
import json, math, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "film/tzs"
VERTICAL = "--vertical" in sys.argv          # 9:16: the mark rises, the word sits under it
W, H, FPS, DUR = (1080, 1920, 30, 6.2) if VERTICAL else (1920, 1080, 30, 6.2)
OUT, COMP = ("logo-vertical.jsx", "TUNZEROSIX 9x16") if VERTICAL else ("logo.jsx", "TUNZEROSIX")
MARK_TO = [0, -190] if VERTICAL else [-405, 0]   # where the mark settles (Cam px)
WORD_Y = 150 if VERTICAL else 0                   # word centre line (Cam px)
CYAN = [0.133, 0.827, 0.933]          # #22d3ee
NAVY_IN, NAVY_OUT = [0.118, 0.161, 0.231], [0.008, 0.024, 0.090]   # #1e293b -> #020617
R = 150                               # ring radius (mark local px)

# beats of the sting (s)
APPEAR, ORBIT_END = 0.25, 2.2         # the point appears; the ring locks
CURL0, CURL1 = 2.45, 3.15             # the 6 curls in
SLIDE0, SLIDE1 = 3.2, 3.85            # the mark makes room for the word
SCAN0, SCAN1 = 3.45, 4.35             # scan line across the word
TURNS = 3.0

def eo(u): return 1 - (1 - u) ** 3            # land: decelerate
def ei(u): return u ** 3                      # leave: accelerate
def eio(u): return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def frames(t0, t1, step=1 / FPS):
    n = max(1, round((t1 - t0) / step)); return [t0 + (t1 - t0) * k / n for k in range(n + 1)]
def J(keys): return json.dumps([[round(t, 4), v if not isinstance(v, float) else round(v, 3)] for t, v in keys])

# ── orbit: accelerating turns, trail grows until it closes into the ring at ORBIT_END ──
def theta(t):  # degrees, clockwise from 12 o'clock
    u = min(max((t - APPEAR) / (ORBIT_END - APPEAR), 0), 1)
    return 360 * TURNS * u ** 2 + 90 * u     # ends a quarter past a whole turn -> lock at 3 o'clock
def trail(t):
    u = min(max((t - APPEAR) / (ORBIT_END - APPEAR), 0), 1)
    return 0.02 + 0.98 * u ** 2.6
trim_end, trim_off, head_pos = [], [], []
for t in frames(APPEAR, ORBIT_END):
    L, th = trail(t), theta(t)
    trim_end.append((t, L * 100)); trim_off.append((t, th - L * 360))
    head_pos.append((t, [R * math.sin(math.radians(th)), -R * math.cos(math.radians(th))]))
head_scale = [(APPEAR - 1 / FPS, [0, 0])] + [(t, [v, v]) for t in frames(APPEAR, APPEAR + 0.35) for v in [380 - 280 * eo((t - APPEAR) / 0.35)]]
head_scale += [(ORBIT_END - 0.04, [100, 100]), (ORBIT_END + 0.02, [0, 0])]
# after the word lands: the light keeps circling, slower and smaller (it never stops)
tail0 = SCAN1 + 0.2
head_pos += [(t, [R * math.sin(math.radians(-90 + (t - tail0) * 160)), -R * math.cos(math.radians(-90 + (t - tail0) * 160))]) for t in frames(tail0, DUR)]
head_scale += [(tail0 - 1 / FPS, [0, 0])] + [(t, [v, v]) for t in frames(tail0, tail0 + 0.3) for v in [55 * eo((t - tail0) / 0.3)]]

# ── lock: stroke punch, ring punch, two shockwaves, a flash, a damped shake ──
stroke_w = [(0, 14), (ORBIT_END, 14), (ORBIT_END + 0.05, 24)] + [(t, 24 - 10 * eo((t - ORBIT_END - 0.05) / 0.4)) for t in frames(ORBIT_END + 0.05, ORBIT_END + 0.45)]
ring_scale = [(0, [100, 100]), (ORBIT_END, [100, 100]), (ORBIT_END + 0.06, [107, 107])] + [(t, [v, v]) for t in frames(ORBIT_END + 0.06, ORBIT_END + 0.5) for v in [107 - 7 * eo((t - ORBIT_END - 0.06) / 0.44)]]
def wave(delay, to):
    t0 = ORBIT_END + delay
    sc = [(t0 - 1 / FPS, [100, 100])] + [(t, [v, v]) for t in frames(t0, t0 + 0.8) for v in [100 + (to - 100) * eo((t - t0) / 0.8)]]
    op = [(t0 - 1 / FPS, 0), (t0, 70)] + [(t, 70 * (1 - eo((t - t0) / 0.8))) for t in frames(t0, t0 + 0.8)]
    return sc, op
w1, w2 = wave(0, 270), wave(0.12, 200)
flash = [(0, 0), (ORBIT_END - 1 / FPS, 0), (ORBIT_END + 1 / FPS, 7), (ORBIT_END + 0.3, 0)]
cam_pos = [(0, [W / 2, H / 2])]
for t in frames(ORBIT_END, ORBIT_END + 0.5):
    a = 9 * math.exp(-(t - ORBIT_END) / 0.11)
    cam_pos.append((t, [W / 2 + a * math.sin(2 * math.pi * 17 * (t - ORBIT_END)), H / 2 + a * 0.6 * math.cos(2 * math.pi * 13 * (t - ORBIT_END))]))
cam_pos.append((DUR, [W / 2, H / 2]))
cam_scale = [(t, [v, v]) for t in frames(0, DUR, 0.2) for v in [100 + 3.5 * t / DUR]]   # slow push-in, the whole sting

# ── the 6: one open path, stem from the upper right into a loop, drawn on with trim ──
k = 0.5523 * 62
six = dict(v=[[55, -95], [-62, 38], [0, 100], [62, 38], [0, -24], [-62, 38]],
           i=[[0, 0], [0, -70], [-k, 0], [0, k], [k, 0], [0, -k]],
           o=[[-60, 0], [0, k], [k, 0], [0, -k], [-k, 0], [0, 0]])
six_end = [(CURL0 - 1 / FPS, 0)] + [(t, 100 * eo((t - CURL0) / (CURL1 - CURL0))) for t in frames(CURL0, CURL1)]

# ── the mark slides left and settles smaller; the word decodes behind a scan line ──
mark_pos = [(SLIDE0 - 1 / FPS, [0, 0])] + [(t, [MARK_TO[0] * eo((t - SLIDE0) / (SLIDE1 - SLIDE0)), MARK_TO[1] * eo((t - SLIDE0) / (SLIDE1 - SLIDE0))]) for t in frames(SLIDE0, SLIDE1)]
mark_scale = [(SLIDE0 - 1 / FPS, [100, 100])] + [(t, [v, v]) for t in frames(SLIDE0, SLIDE1) for v in [100 - 22 * eo((t - SLIDE0) / (SLIDE1 - SLIDE0))]]
WORD, SIZE, TRACK = "TUNZEROSIX", (96 if VERTICAL else 110), 0.06
ADV = dict(T=.60, U=.72, N=.74, Z=.63, E=.58, R=.66, O=.77, S=.63, I=.29, X=.66)   # Inter Bold advances (em)
x = (-sum(ADV[c] * SIZE for c in WORD) / 2 - 4.5 * TRACK * SIZE) if VERTICAL else -228  # vertical: centred
letters = []
for ch in WORD:
    w = ADV[ch] * SIZE
    letters.append((ch, x + w / 2)); x += w + TRACK * SIZE
word_l, word_r = letters[0][1] - 40, letters[-1][1] + 40
scan_x = [(SCAN0 - 1 / FPS, [word_l - 30, WORD_Y])] + [(t, [word_l - 30 + (word_r - word_l + 60) * eio((t - SCAN0) / (SCAN1 - SCAN0)), WORD_Y]) for t in frames(SCAN0, SCAN1)]
scan_op = [(0, 0), (SCAN0 - 1 / FPS, 0), (SCAN0 + 0.05, 100), (SCAN1 - 0.08, 100), (SCAN1 + 0.05, 0)]
def scan_time(cx):  # when the scan line passes x = cx
    lo, hi = SCAN0, SCAN1
    for _ in range(40):
        mid = (lo + hi) / 2; u = (mid - SCAN0) / (SCAN1 - SCAN0)
        if word_l - 30 + (word_r - word_l + 60) * eio(u) < cx: lo = mid
        else: hi = mid
    return lo
rng = random.Random(6)
GLYPHS = "0123456789ABCDEF#/<>*"
letter_js = []
for ch, cx in letters:
    t_res = round(scan_time(cx) * FPS) / FPS
    keys = [(0, (" ", "JetBrainsMono-Regular", CYAN))]
    for f in range(-8, 0, 2):            # 4 scrambled glyphs, 2 frames each, ahead of the scan
        keys.append((t_res + f / FPS, (rng.choice(GLYPHS), "JetBrainsMono-Regular", CYAN)))
    keys.append((t_res, (ch, "Inter-Bold", CYAN)))          # resolves in cyan...
    keys.append((t_res + 0.2, (ch, "Inter-Bold", [1, 1, 1])))   # ...and settles white
    letter_js.append(dict(ch=ch, x=cx, keys=[[round(t, 4), g, f, c] for t, (g, f, c) in keys], t=t_res))
ticks = [letter_js[i]["t"] for i in (0, 3, 6, 9)]

JSX = f"""// generated by scripts/build-tzs-logo.py — edit that, not this
var D = {json.dumps(str(D))};
function keys(p, l) {{ for (var i = 0; i < l.length; i++) p.setValueAtTime(l[i][0], l[i][1]); }}
function fx(layer, name) {{ return layer.property("ADBE Effect Parade").addProperty(name); }}
function holder(name) {{ var l = comp.layers.addShape(); l.name = name; return l; }}   // empty shape = a parent with its origin at its position
function group(layer) {{ return layer.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"); }}
function stroke(v, w, col) {{ var s = v.addProperty("ADBE Vector Graphic - Stroke"); s.property("ADBE Vector Stroke Color").setValue(col);
  s.property("ADBE Vector Stroke Width").setValue(w); s.property("ADBE Vector Stroke Line Cap").setValue(2); return s; }}
function circle(v, d) {{ v.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([d, d]); }}
function child(l, parent) {{ l.parent = parent; l.transform.position.setValue([0, 0]); return l; }}

var comp = app.project.items.addComp({json.dumps(COMP)}, {W}, {H}, 1, {DUR}, {FPS});
comp.motionBlur = true;

// ground: navy, lit from the centre, a faint grid
var bg = comp.layers.addSolid({NAVY_OUT}, "Ground", {W}, {H}, 1);
var gr = fx(bg, "Gradient Ramp"); gr.property("Start of Ramp").setValue([{W / 2}, {H / 2}]); gr.property("Start Color").setValue({NAVY_IN});
gr.property("End of Ramp").setValue([{W / 2}, {H / 2 + 900}]); gr.property("End Color").setValue({NAVY_OUT}); gr.property("Ramp Shape").setValue(2);
var gl = comp.layers.addSolid({CYAN}, "Grid", {W}, {H}, 1); gl.transform.opacity.setValue(5);
var gd = fx(gl, "Grid"); gd.property("Width").setValue(96); gd.property("Height").setValue(96); gd.property("Border").setValue(1.2);
keys(gl.transform.scale, [[0, [100, 100]], [{DUR}, [106, 106]]]);

// camera: everything hangs from Cam (push-in + the lock shake); the mark hangs from Mark
var cam = holder("Cam"); keys(cam.transform.position, {J(cam_pos)}); keys(cam.transform.scale, {J(cam_scale)});
var mark = child(holder("Mark"), cam); keys(mark.transform.position, {J(mark_pos)}); keys(mark.transform.scale, {J(mark_scale)});

// shockwaves (behind the ring)
function wave(name, sc, op) {{ var l = child(holder(name), mark); var v = group(l); circle(v, {2 * R}); stroke(v, 3, {CYAN});
  keys(l.transform.scale, sc); keys(l.transform.opacity, op); return l; }}
wave("Wave 2", {J(w2[0])}, {J(w2[1])}); wave("Wave 1", {J(w1[0])}, {J(w1[1])});

// the ring: the trail of the orbiting light
var ring = child(holder("Ring 0"), mark); var rv = group(ring); circle(rv, {2 * R});
var rs = stroke(rv, 14, {CYAN}); keys(rs.property("ADBE Vector Stroke Width"), {J(stroke_w)});
var tr = rv.addProperty("ADBE Vector Filter - Trim"); tr.property("ADBE Vector Trim Start").setValue(0);
keys(tr.property("ADBE Vector Trim End"), {J(trim_end)}); keys(tr.property("ADBE Vector Trim Offset"), {J(trim_off)});
keys(ring.transform.scale, {J(ring_scale)});
var rg = fx(ring, "Glow"); rg.property("Glow Threshold").setValue(40); rg.property("Glow Radius").setValue(40); rg.property("Glow Intensity").setValue(1.4);

// the 6
var six = child(holder("Six"), mark); var sv = group(six);
var sp = sv.addProperty("ADBE Vector Shape - Group"); var sh = new Shape();
sh.vertices = {json.dumps(six['v'])}; sh.inTangents = {json.dumps(six['i'])}; sh.outTangents = {json.dumps(six['o'])}; sh.closed = false;
sp.property("ADBE Vector Shape").setValue(sh); stroke(sv, 14, {CYAN});
var st = sv.addProperty("ADBE Vector Filter - Trim"); keys(st.property("ADBE Vector Trim End"), {J(six_end)});
var sg = fx(six, "Glow"); sg.property("Glow Threshold").setValue(40); sg.property("Glow Radius").setValue(34); sg.property("Glow Intensity").setValue(1.2);

// the light itself
var head = child(holder("Light"), mark); var hv = group(head); circle(hv, 30);
var hf = hv.addProperty("ADBE Vector Graphic - Fill"); hf.property("ADBE Vector Fill Color").setValue([0.85, 0.98, 1]);
keys(head.transform.position, {J(head_pos)}); keys(head.transform.scale, {J(head_scale)});
var hg = fx(head, "Glow"); hg.property("Glow Threshold").setValue(20); hg.property("Glow Radius").setValue(80); hg.property("Glow Intensity").setValue(3);
ring.motionBlur = true;   // the light stays sharp: it is the thing to follow

// the word: each letter scrambles in JetBrains Mono, resolves in Inter Bold as the scan passes
var L = {json.dumps(letter_js)};
for (var i = 0; i < L.length; i++) {{
  var t = comp.layers.addText(" "); t.name = "Letter " + L[i].ch; child(t, cam);
  t.transform.position.setValue([L[i].x, {WORD_Y + round(0.36 * SIZE)}]);
  var td = t.property("ADBE Text Properties").property("ADBE Text Document");
  for (var k = 0; k < L[i].keys.length; k++) {{
    var d = td.value; d.text = L[i].keys[k][1]; d.font = L[i].keys[k][2]; d.fillColor = L[i].keys[k][3]; d.fontSize = {SIZE};
    d.applyStroke = false; d.justification = ParagraphJustification.CENTER_JUSTIFY; td.setValueAtTime(L[i].keys[k][0], d);
  }}
}}
var scan = child(holder("Scan"), cam); var scv = group(scan);
var rect = scv.addProperty("ADBE Vector Shape - Rect"); rect.property("ADBE Vector Rect Size").setValue([4, 190]);
var scf = scv.addProperty("ADBE Vector Graphic - Fill"); scf.property("ADBE Vector Fill Color").setValue({CYAN});
keys(scan.transform.position, {J(scan_x)}); keys(scan.transform.opacity, {J(scan_op)});
var scg = fx(scan, "Glow"); scg.property("Glow Radius").setValue(50); scg.property("Glow Intensity").setValue(2);

// finish: the lock flash, grain, vignette
var fl = comp.layers.addSolid([0.85, 0.97, 1], "Flash", {W}, {H}, 1); keys(fl.transform.opacity, {J(flash)});
fl.blendingMode = BlendingMode.ADD;
var fin = comp.layers.addSolid([1, 1, 1], "Finish", {W}, {H}, 1); fin.adjustmentLayer = true;
var vg = fx(fin, "Vignette"); vg.property("Amount").setValue(45);
var ag = fx(fin, "Add Grain"); ag.property("Viewing Mode").setValue(3); ag.property("Tweaking").property("Intensity").setValue(0.18);

// sound (earshot): breath into the lock, the hit, the curl, four ticks as letters resolve
function sfx(file, start, vol) {{ var it = app.project.importFile(new ImportOptions(new File(D + "/sfx/" + file)));
  var l = comp.layers.add(it); l.startTime = start; l.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([vol, vol]); return l; }}
sfx("rise.wav", {ORBIT_END - 1.47:.3f}, -6); sfx("lock.wav", {ORBIT_END + 0.06 - 0.36:.3f}, 4); sfx("curl.wav", {(CURL0 + CURL1) / 2 - 0.31:.3f}, -4);
{chr(10).join(f'sfx("tick_{i + 1}.wav", {t:.3f}, -8);' for i, t in enumerate(ticks))}
writeLn("built " + comp.numLayers + " layers, " + comp.duration + " s");
"""
(D / OUT).write_text(JSX)
print(f"wrote {D/OUT}  (letters resolve {letter_js[0]['t']:.2f}-{letter_js[-1]['t']:.2f} s)")
