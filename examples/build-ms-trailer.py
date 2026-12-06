#!/usr/bin/env python3
"""MenikahSalafi trailer, built natively in EffectCraft (AE-style JSX). Writes film/ms/trailer.jsx.

The idea is the brand's own logo: two interlocking rings. They start far apart; each of the five real ta'aruf
steps from the site brings them closer; at "Menuju Khitbah" they lock into the logo and the gold ring gains its
diamond (khitbah = the proposal). All copy is the site's own (biro-jodoh-app/lang/id.json). Colours and the ring
geometry come from public/favicon.svg. No music: the audience may avoid instruments; ambience + soft effects only.

Run:  python3 scripts/build-ms-trailer.py
      effectcraft-cli script film/ms/trailer.jsx --empty --save-as $PWD/film/ms/ms-trailer.ecproj
      effectcraft-cli render --project $PWD/film/ms/ms-trailer.ecproj --comp MenikahSalafi --out $PWD/out/ms-trailer.mp4 --format h264 --audio on
"""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "film/ms"
W, H, FPS, DUR = 1920, 1080, 30, 22.8
F = 1 / FPS
GREEN, DARK = [0.122, 0.435, 0.329], [0.043, 0.157, 0.122]      # #1f6f54, deep green
GOLD, WHITE = [0.953, 0.824, 0.478], [1, 1, 1]                  # #f3d27a
R, SW, RY = 100, 42, -150          # ring radius, stroke, ring centre line (Cam px); favicon: r 12 / stroke 5 units
LOCKED = 117                       # centre distance when interlocked (favicon: 14 units)

HOOK0, STEP0, STEP_LEN = 0.6, 3.6, 2.4
STEPS = [  # lang/id.json welcome.steps.*
    ("01", "Lengkapi Profil", "Isi biodata seperlunya, dijamin nggak ribet."),
    ("02", "Ajukan Ta'aruf", "Tarik minat ke profil yang paling cocok."),
    ("03", "Didampingi Admin", "Admin bantu jaga komunikasi tetap sopan dan terarah."),
    ("04", "Nadzor", "Tatap muka dengan pendamping wali/mahram kalau disepakati."),
    ("05", "Menuju Khitbah", "Langkah final yang lebih jelas dan terukur."),
]
LOCK = STEP0 + STEP_LEN * len(STEPS)          # 15.6
VAL0, VAL_OUT, END0 = LOCK + 1.3, LOCK + 3.4, LOCK + 3.7
DIST = [1300, 1060, 840, 620, 420, 240]       # ring centre distance after each step

def eo(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3
def ei(u): u = min(max(u, 0), 1); return u ** 3
def frames(t0, t1): n = max(1, round((t1 - t0) * FPS)); return [t0 + (t1 - t0) * k / n for k in range(n + 1)]
def J(keys): return json.dumps([[round(t, 4), [round(x, 2) for x in v] if isinstance(v, list) else round(v, 3)] for t, v in keys])

def dist(t):
    if t >= LOCK: return LOCKED
    if t >= LOCK - 0.28: return 240 + (LOCKED - 240) * ei((t - (LOCK - 0.28)) / 0.28)   # they click together
    d = DIST[0]
    for k in range(len(STEPS)):
        s = STEP0 + STEP_LEN * k
        if t >= s: d = DIST[k] + (DIST[k + 1] - DIST[k]) * eo((t - s) / 0.9)
    return d

# rings: arrive from oversize, float gently, close in per step; after the lock the mark rises for the end card
ring_in = lambda t, t0: eo((t - t0) / 0.6)
def mark_y(t): return RY + (40 * eo((t - END0) / 0.8) if t > END0 else 0)
white_pos, gold_pos, line_size, line_pos = [], [], [], []
for t in frames(0, DUR):
    d, bob = dist(t), (math.sin(t * 1.3) * 6 if t < LOCK else math.sin(t * 1.1) * 3)
    white_pos.append((t, [-d / 2, mark_y(t) + bob])); gold_pos.append((t, [d / 2, mark_y(t) - bob]))
    grow = eo((t - STEP0) / 0.6) if t < LOCK - 0.3 else max(0, 1 - (t - (LOCK - 0.3)) / 0.1)
    line_size.append((t, [max(0, d - 2 * R - 2 * SW) * grow, 3])); line_pos.append((t, [0, mark_y(t)]))
ring_scale = lambda t0: [(t, [v, v]) for t in frames(t0, t0 + 0.6) for v in [170 - 70 * ring_in(t, t0)]]
ring_op = lambda t0: [(t0 - F, 0), (t0, 0), (t0 + 0.12, 100)]
mark_scale = [(END0, [100, 100])] + [(t, [v, v]) for t in frames(END0, END0 + 0.8) for v in [100 - 14 * eo((t - END0) / 0.8)]]

# the lock: diamond arrives from oversize, the front arc appears, a glint runs round the gold ring, warm light
diamond_scale = [(LOCK - F, [0, 0])] + [(t, [v, v]) for t in frames(LOCK, LOCK + 0.45) for v in [260 - 160 * eo((t - LOCK) / 0.45)]]
front_op = [(LOCK - F, 0), (LOCK, 100)]
def glint(t0):
    off = [(t, -30 + 380 * eo((t - t0) / 0.9)) for t in frames(t0, t0 + 0.9)]
    op = [(t0 - F, 0), (t0, 0), (t0 + 0.15, 90), (t0 + 0.7, 90), (t0 + 0.9, 0)]
    return off, op
g1, g2 = glint(LOCK + 0.35), glint(DUR - 1.6)
glint_off, glint_op = g1[0] + g2[0], g1[1] + g2[1]
warm = [(0, 8), (LOCK - F, 8), (LOCK + 0.05, 30)] + [(t, 30 - 14 * eo((t - LOCK - 0.05) / 1.2)) for t in frames(LOCK + 0.05, LOCK + 1.25)] + [(DUR, 16)]
cam_scale = [(0, [100, 100]), (LOCK - 0.3, [104, 104])] + [(t, [v, v]) for t in frames(LOCK, LOCK + 0.7) for v in [104 + 3 * eo((t - LOCK) / 0.7)]] + [(DUR, [108, 108])]

# text: (layer name, text, font, size, colour, y, reveal t0, t1, basedOn 1=chars 3=words, rise, exit time or None, opacity)
T = []
T += [("Hook 1", "Cari jodoh yang", "Montserrat Medium", 56, WHITE, 150, HOOK0, HOOK0 + 0.55, 3, 30, STEP0 - 0.3, 85),
      ("Hook 2", "sejalan & seiman", "Playfair Display Italic", 124, GOLD, 285, HOOK0 + 0.55, HOOK0 + 1.3, 3, 40, STEP0 - 0.3, 100)]
for k, (num, title, desc) in enumerate(STEPS):
    s = STEP0 + STEP_LEN * k
    out = (LOCK - 0.35) if k == len(STEPS) - 1 else s + STEP_LEN - 0.28
    T += [(f"Step {num}", num, "Montserrat SemiBold", 30, GOLD, 92, s + 0.05, s + 0.25, 1, 20, out, 100),
          (f"Step {num} title", title, "Playfair Display SemiBold", 92, WHITE, 205, s + 0.15, s + 0.7, 3, 36, out, 100),
          (f"Step {num} desc", desc, "Montserrat", 34, WHITE, 275, s + 0.5, s + 1.15, 3, 18, out, 72)]
T += [("Values", "Privasi Terjaga  •  Didampingi Admin  •  Alurnya Syar'i", "Montserrat Medium", 40, WHITE, 250, VAL0, VAL0 + 0.9, 3, 24, VAL_OUT, 85),
      ("Wordmark", "MenikahSalafi", "Playfair Display Bold", 108, WHITE, 165, END0 + 0.3, END0 + 1.0, 1, 30, None, 100),
      ("URL", "menikahsalafi.com", "Montserrat Medium", 38, GOLD, 240, END0 + 1.05, END0 + 1.5, 1, 14, None, 100)]

# sound: evening ambience under everything; a soft swish per step; the rings meeting; the shine
SFX = [("bed.wav", 0, -10)] + [(f"step_{k + 1}.wav", STEP0 + STEP_LEN * k + 0.15 - 0.3, -12) for k in range(len(STEPS))]
SFX += [("clink.wav", LOCK - 1.78, -10), ("thump.wav", LOCK + 0.04 - 0.36, 0), ("shine.wav", LOCK + 0.55 - 0.19, -9)]

JSX = f"""// generated by scripts/build-ms-trailer.py — edit that, not this
var D = {json.dumps(str(D))};
function keys(p, l) {{ for (var i = 0; i < l.length; i++) p.setValueAtTime(l[i][0], l[i][1]); }}
function fx(layer, name) {{ return layer.property("ADBE Effect Parade").addProperty(name); }}
function holder(name) {{ var l = comp.layers.addShape(); l.name = name; return l; }}
function group(layer) {{ return layer.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"); }}
function stroke(v, w, col, cap) {{ var s = v.addProperty("ADBE Vector Graphic - Stroke"); s.property("ADBE Vector Stroke Color").setValue(col);
  s.property("ADBE Vector Stroke Width").setValue(w); s.property("ADBE Vector Stroke Line Cap").setValue(cap || 1); return s; }}
function fill(v, col) {{ v.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue(col); }}
function circle(v, d) {{ v.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([d, d]); }}
function trim(v, s, e) {{ var t = v.addProperty("ADBE Vector Filter - Trim"); t.property("ADBE Vector Trim Start").setValue(s); t.property("ADBE Vector Trim End").setValue(e); return t; }}
function child(l, parent) {{ l.parent = parent; l.transform.position.setValue([0, 0]); return l; }}

var comp = app.project.items.addComp("MenikahSalafi", {W}, {H}, 1, {DUR}, {FPS});
comp.motionBlur = true;

// ground: deep green, lit from where the rings will meet
var bg = comp.layers.addSolid({DARK}, "Ground", {W}, {H}, 1);
var gr = fx(bg, "Gradient Ramp"); gr.property("Start of Ramp").setValue([{W / 2}, {H / 2 + RY}]); gr.property("Start Color").setValue({GREEN});
gr.property("End of Ramp").setValue([{W / 2}, {H / 2 + RY + 1000}]); gr.property("End Color").setValue({DARK}); gr.property("Ramp Shape").setValue(2);

var cam = holder("Cam"); cam.transform.position.setValue([{W / 2}, {H / 2}]); keys(cam.transform.scale, {J(cam_scale)});

// warm light where the rings meet
var warm = child(holder("Warm light"), cam); var wv = group(warm); circle(wv, 900); fill(wv, {GOLD});
warm.transform.position.setValue([0, {RY}]); keys(warm.transform.opacity, {J(warm)});
var wb = fx(warm, "Gaussian Blur"); wb.property("Blurriness").setValue(220);

// the path between them
var line = child(holder("Path"), cam); var lv = group(line); var lr = lv.addProperty("ADBE Vector Shape - Rect");
keys(lr.property("ADBE Vector Rect Size"), {J(line_size)}); fill(lv, {GOLD}); line.transform.opacity.setValue(55);
keys(line.transform.position, {J(line_pos)});

// the gold ring (under the white one, as in the logo) and its diamond
var gold = child(holder("Ring gold"), cam); var gv = group(gold); circle(gv, {2 * R}); stroke(gv, {SW}, {GOLD});
keys(gold.transform.position, {J(gold_pos)}); keys(gold.transform.scale, {J(ring_scale(0.25))}); keys(gold.transform.opacity, {J(ring_op(0.25))});
var dia = child(holder("Diamond"), gold); var dv = group(dia); var dp = dv.addProperty("ADBE Vector Shape - Group"); var ds = new Shape();
ds.vertices = [[0, -34], [27, 0], [0, 34], [-27, 0]]; ds.closed = true; dp.property("ADBE Vector Shape").setValue(ds); fill(dv, {GOLD});
dia.transform.position.setValue([0, -146]); keys(dia.transform.scale, {J(diamond_scale)});
var dg = fx(dia, "Glow"); dg.property("Glow Radius").setValue(30); dg.property("Glow Intensity").setValue(0.7);

// the white ring
var white = child(holder("Ring white"), cam); var whv = group(white); circle(whv, {2 * R}); stroke(whv, {SW}, {WHITE});
keys(white.transform.position, {J(white_pos)}); keys(white.transform.scale, {J(ring_scale(0.1))}); keys(white.transform.opacity, {J(ring_op(0.1))});

// the interlock: the gold arc that passes in front of the white ring (favicon path, 200°-235° on the gold ring)
var front = child(holder("Ring gold front"), gold); var fv = group(front); circle(fv, {2 * R}); stroke(fv, {SW}, {GOLD}, 1);
trim(fv, {200 / 3.6:.2f}, {235 / 3.6:.2f}); keys(front.transform.opacity, {J(front_op)});
// a glint that runs round the gold ring
var gl = child(holder("Glint"), gold); var glv = group(gl); circle(glv, {2 * R}); stroke(glv, {SW * 0.35:.1f}, [1, 0.98, 0.9], 2);
var gt = trim(glv, 0, 7); keys(gt.property("ADBE Vector Trim Offset"), {J(glint_off)}); keys(gl.transform.opacity, {J(glint_op)});
var glg = fx(gl, "Glow"); glg.property("Glow Radius").setValue(30); glg.property("Glow Intensity").setValue(1.5);

// mark scale for the end card (both rings hang from Cam; scale them about the mark centre)
keys(gold.transform.scale, {J(mark_scale)}); keys(white.transform.scale, {J(mark_scale)});

// words: each rises in word by word (or letter by letter), then leaves upward
var TX = {json.dumps(T)};
for (var i = 0; i < TX.length; i++) {{
  var x = TX[i]; var t = comp.layers.addText(x[1]); t.name = x[0]; child(t, cam);
  var td = t.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.value;
  d.font = x[2]; d.fontSize = x[3]; d.fillColor = x[4]; d.applyStroke = false; d.justification = ParagraphJustification.CENTER_JUSTIFY; td.setValue(d);
  t.transform.position.setValue([0, x[5]]);
  var an = t.property("ADBE Text Properties").property("ADBE Text Animators").addProperty("ADBE Text Animator");
  var pr = an.property("ADBE Text Animator Properties"); pr.addProperty("ADBE Text Opacity").setValue(0); pr.addProperty("ADBE Text Position 3D").setValue([0, x[9], 0]);
  var sel = an.property("ADBE Text Selectors").addProperty("ADBE Text Selector"); var adv = sel.property("Advanced");
  adv.property("Based On").setValue(x[8]); adv.property("Shape").setValue(2); adv.property("Ease High").setValue(100);
  var st = sel.property("ADBE Text Percent Start"); st.setValueAtTime(x[6], 0); st.setValueAtTime(x[7], 100);
  var op = t.transform.opacity;
  op.setValueAtTime(0, 0); op.setValueAtTime(x[6] - {F}, 0); op.setValueAtTime(x[6], x[11]);   // hidden until its reveal (the animator alone leaves a ghost)
  if (x[10] !== null) {{ op.setValueAtTime(x[10] - {F}, x[11]); op.setValueAtTime(x[10] + 0.25, 0);
    t.transform.position.setValueAtTime(x[10] - {F}, [0, x[5]]); t.transform.position.setValueAtTime(x[10] + 0.25, [0, x[5] - 36]); }}
}}

// finish
var fin = comp.layers.addSolid([1, 1, 1], "Finish", {W}, {H}, 1); fin.adjustmentLayer = true;
var vg = fx(fin, "Vignette"); vg.property("Amount").setValue(40);
var ag = fx(fin, "Add Grain"); ag.property("Viewing Mode").setValue(3); ag.property("Tweaking").property("Intensity").setValue(0.15);

function sfx(file, start, db) {{ var it = app.project.importFile(new ImportOptions(new File(D + "/sfx/" + file)));
  var l = comp.layers.add(it); l.startTime = start; l.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([db, db]); }}
{chr(10).join(f'sfx("{f}", {s:.3f}, {g});' for f, s, g in SFX)}
writeLn("built " + comp.numLayers + " layers, " + comp.duration + " s");
"""
(D / "trailer.jsx").write_text(JSX)
print(f"wrote {D/'trailer.jsx'}  (lock at {LOCK:.1f} s, {len(T)} text layers)")
