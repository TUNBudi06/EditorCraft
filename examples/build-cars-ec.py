#!/usr/bin/env python3
"""Write film/effectcraft/build.jsx: the EffectCraft finishing pass for the Car's Outside lyric video.

Inputs: the Remotion passes film/effectcraft/plate.mp4 (scene + sound) and lyrics.mov (words on alpha), and the
timing data the Remotion side uses (src/cars/words.json, beats.json, the act times T in src/cars/lyrics.ts), so
every EffectCraft keyframe lands on the same sung word or beat as the picture under it.

Run:  python3 scripts/build-cars-ec.py && effectcraft-cli script film/effectcraft/build.jsx --empty --gpu \
        --save-as $PWD/film/effectcraft/cars-outside.ecproj
"""
import json, math, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "film/effectcraft"
LINES = json.loads((ROOT / "src/cars/words.json").read_text())
BEATS = json.loads((ROOT / "src/cars/beats.json").read_text())["beats"]
T = {k: float(v) for k, v in re.findall(r"^\s+(\w+): ([\d.]+),", (ROOT / "src/cars/lyrics.ts").read_text(), re.M)}
W, H, FPS, DUR = 1080, 1920, 30, 60.0

clean = lambda s: re.sub(r"[^a-z']", "", s.lower())
def word(i, pat):  # start of the first word in line i matching pat
    return next((w["s"] for w in LINES[i]["words"] if re.fullmatch(pat, clean(w["w"]))), LINES[i]["start"])
def first(pat):
    return next(w["s"] for l in LINES for w in l["words"] if re.fullmatch(pat, clean(w["w"])))
def last(pat):
    return [w["s"] for l in LINES for w in l["words"] if re.fullmatch(pat, clean(w["w"]))][-1]

# ── keyframe helpers: eased curves are written as dense keys (every 2 frames) so no easing API is needed ──
def ease_out(u): return 1 - (1 - u) ** 3
def ease_in(u): return u ** 3
def ease_io(u): return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2

def ramp(keys, t0, t1, v0, v1, ease=ease_io, step=2 / FPS):
    n = max(1, round((t1 - t0) / step))
    for k in range(n + 1):
        u = k / n
        keys.append((round(t0 + (t1 - t0) * u, 4), v0 + (v1 - v0) * ease(u)))

def tidy(keys):  # sort, keep the last value written at a time
    d = {}
    for t, v in keys:
        d[round(t, 3)] = v
    return sorted(d.items())

def js(keys):
    return json.dumps([[t, (round(v, 3) if isinstance(v, (int, float)) else v)] for t, v in tidy(keys)])

# ── the moments (all from the lyric timing) ──
lights_on = T["lightsOn"]; wipe = T["wipe"]; rush = T["rush"]; city = T["city"]; away = T["away"]
HERO = [first("tonight"), first("afar"), first("lights?"), last("outside")]     # the words that arrive oversize
eyes = word(11, "eyes"); trade = LINES[12]["start"]; outside = last("outside")
rush_beats = [b for b in BEATS if rush <= b < city]

# plate: rack focus at the open, the city focus pull, a soft blur on the whip into the road
lens = [(0, 34)]; ramp(lens, 0, 2.4, 34, 0, ease_out)
ramp(lens, wipe - 0.3, wipe, 0, 14, ease_in); ramp(lens, wipe, wipe + 0.4, 14, 0, ease_out)
ramp(lens, city - 0.1, city + 0.1, 0, 30, ease_in); ramp(lens, city + 0.1, city + 1.5, 30, 0, ease_out)
ramp(lens, eyes - 0.3, eyes + 0.2, 0, 10); ramp(lens, trade - 0.1, trade + 0.6, 10, 0)   # the city goes soft around her eyes
lens.append((DUR, 0))

# zoom blur that kicks on every beat of the instrumental rush
zoom = [(0, 0), (rush - 0.05, 0)]
ramp(zoom, rush, rush + 1.2, 0, 14, ease_in)
for b in rush_beats:
    if b > rush + 1.2:
        zoom += [(b - 0.02, 14), (b + 0.03, 42)]; ramp(zoom, b + 0.03, b + 0.4, 42, 14, ease_out)
ramp(zoom, city - 0.4, city + 0.4, 14, 0, ease_io); zoom.append((DUR, 0))

# exposure: headlights catching, the doors slamming the frame dark, the passing car's white-out
expo = [(0, 0)]
for k, dt in enumerate([0, 0.06, 0.12, 0.18, 0.26]):
    expo.append((lights_on + dt, 0.55 if k % 2 == 0 else 0))
ramp(expo, lights_on + 0.3, lights_on + 1.0, 0.3, 0, ease_out)
ramp(expo, outside - 0.1, outside + 0.05, 0, 0.7, ease_in); ramp(expo, outside + 0.05, outside + 0.6, 0.7, 0.1, ease_out)
ramp(expo, away - 0.4, away, 0.1, 2.2, ease_in); ramp(expo, away, away + 0.7, 2.2, 0, ease_out)
expo.append((DUR, 0))

# bloom: low on the street, stronger in the rush and the city
bloom = [(0, 0.5), (rush, 0.5)]; ramp(bloom, rush, rush + 1.2, 0.5, 1.1)
ramp(bloom, city, city + 1, 1.1, 0.9); ramp(bloom, away, away + 1, 0.9, 0.6); bloom.append((DUR, 0.6))

# glass refraction while we are behind the windshield (act 1), off when we cut outside
glass = [(0, 7), (lights_on - 0.05, 7), (lights_on, 0), (DUR, 0)]

# letterbox: the rush goes 'scope', opens again for the city
bar = [(0, 0), (rush, 0)]; ramp(bar, rush, rush + 1.2, 0, 1); ramp(bar, city - 0.3, city + 0.6, 1, 0); bar.append((DUR, 0))
bar_top = [(t, [W / 2, -H * 0.06 + v * H * 0.1]) for t, v in bar]
bar_bot = [(t, [W / 2, H + H * 0.06 - v * H * 0.1]) for t, v in bar]

# light rays from the headlights when the car arrives; streaks from the city lights
rays = [(0, 0), (city, 0)]; ramp(rays, city + 0.3, city + 2, 0, 0.35); ramp(rays, eyes - 0.3, eyes + 0.3, 0.35, 0.9)
ramp(rays, trade, trade + 1.0, 0.9, 0.25); ramp(rays, away - 0.6, away, 0.25, 1.4, ease_in); ramp(rays, away, away + 0.5, 1.4, 0)
rays.append((DUR, 0))
ray_center = [(0, [W / 2, H * 0.5]), (city, [W / 2, H * 0.5]), (outside - 0.3, [W / 2, H * 0.5]), (away, [W / 2, H * 0.92])]

# lens flares: the headlight coming on (it travels as the camera pulls back), the arriving car, the pass-by
flare_a = [(0, 0), (lights_on - 0.02, 0)]
ramp(flare_a, lights_on, lights_on + 0.1, 0, 105, ease_out); ramp(flare_a, lights_on + 0.1, lights_on + 2.4, 105, 60)
ramp(flare_a, lights_on + 2.4, LINES[2]["start"], 60, 0, ease_in); flare_a.append((DUR, 0))
flare_a_c = [(lights_on, [666, 991]), (lights_on + 2.4, [1030, 1125]), (LINES[2]["start"], [1030, 1125])]
flare_b = [(0, 0), (outside - 0.5, 0)]; ramp(flare_b, outside - 0.5, outside + 0.25, 0, 85)
ramp(flare_b, away - 0.5, away, 85, 140, ease_in); ramp(flare_b, away, away + 0.5, 140, 0); flare_b.append((DUR, 0))
flare_b_c = [(outside - 0.5, [W / 2 + 230, H * 1.1]), (outside + 0.25, [W / 2 + 230, H * 0.86]), (away, [W * 0.95, H * 0.6])]

# a light sweep across each hero word as it lands
sweep_i = [(0, 0)]; sweep_x = [(0, [-400, H * 0.4])]
for s in HERO:
    sweep_i += [(s - 0.01, 0), (s + 0.05, 90)]; ramp(sweep_i, s + 0.05, s + 0.8, 90, 0, ease_in)
    sweep_x += [(s - 0.01, [-200, H * 0.4]), (s + 0.8, [W + 200, H * 0.4])]

# handheld: calm on the street, nervous in the rush, still while he waits at the end
shake = [(0, 2), (rush, 2)]; ramp(shake, rush, rush + 1.2, 2, 11); ramp(shake, city - 0.3, city + 0.6, 11, 3)
ramp(shake, away, away + 1.5, 6, 1.5); shake.append((DUR, 1.2))

JSX = f"""// generated by scripts/build-cars-ec.py — edit that, not this
var D = {json.dumps(str(D))};
function keys(prop, list) {{ if (!prop || typeof prop.setValueAtTime !== "function") throw new Error("no keyable property: " + (prop ? prop.name : prop) + " at " + new Error().stack); for (var i = 0; i < list.length; i++) prop.setValueAtTime(list[i][0], list[i][1]); }}
function fx(layer, name) {{ return layer.property("ADBE Effect Parade").addProperty(name); }}

var comp = app.project.items.addComp("Car's Outside", {W}, {H}, 1, {DUR}, {FPS});
var plateItem = app.project.importFile(new ImportOptions(new File(D + "/plate.mp4")));
var lyricItem = app.project.importFile(new ImportOptions(new File(D + "/lyrics.mov")));

// ── plate: the scene ──
var plate = comp.layers.add(plateItem); plate.name = "Plate";
plate.transform.scale.setValue([104, 104]);                                    // room for the camera shake
var shakeCtl = fx(plate, "Slider Control"); shakeCtl.name = "Shake";
keys(shakeCtl.property(1), {js(shake)});
plate.transform.position.expression = 'var a = effect("Shake")(1); [value[0] + wiggle(1.3, a)[0] - value[0] + Math.sin(time * 7.1) * a * 0.25, wiggle(1.1, a * 0.8)[1]]';
var refr = fx(plate, "Turbulent Displace");                                    // water on the windshield bends the street
keys(refr.property("Amount"), {js(glass)}); refr.property("Size").setValue(70);
refr.property("Evolution").expression = "time * 90";
var lb = fx(plate, "Camera Lens Blur"); keys(lb.property("Blur Radius"), {js(lens)});
var zb = fx(plate, "Fast Radial Blur");
zb.property("Center").setValue([{W / 2}, {H * 0.47}]); zb.property("Zoom").setValue(1);
keys(zb.property("Amount"), {js(zoom)});
var bl = fx(plate, "Glow");
bl.property("Glow Threshold").setValue(62); bl.property("Glow Radius").setValue(90);
keys(bl.property("Glow Intensity"), {js(bloom)});
var lr = fx(plate, "Light Rays");
keys(lr.property("Intensity"), {js(rays)}); keys(lr.property("Center"), {js(ray_center)});
lr.property("Radius").setValue(40);

// ── lyrics: the words, with their own glow, a soft shadow and a light sweep on the hero words ──
var lyr = comp.layers.add(lyricItem); lyr.name = "Lyrics";
var ds = fx(lyr, "Drop Shadow"); ds.property("Opacity").setValue(70); ds.property("Distance").setValue(10); ds.property("Softness").setValue(40);
var lg = fx(lyr, "Glow"); lg.property("Glow Threshold").setValue(82); lg.property("Glow Radius").setValue(22); lg.property("Glow Intensity").setValue(0.35);
var sw = fx(lyr, "Light Sweep"); keys(sw.property("Sweep Intensity"), {js(sweep_i)}); keys(sw.property("Center"), {js(sweep_x)});
sw.property("Width").setValue(60);
lyr.transform.position.expression = 'var a = effect("Shake")(1); value + (wiggle(1.3, a * 0.35) - value)';
lyr.property("ADBE Effect Parade").addProperty("Slider Control").name = "Shake";
keys(lyr.property("ADBE Effect Parade").property("Shake").property(1), {js(shake)});

// ── flares (screen-blended solids) ──
function flare(name, bright, center, type) {{
  var s = comp.layers.addSolid([0, 0, 0], name, {W}, {H}, 1); s.blendingMode = BlendingMode.SCREEN;
  var f = fx(s, "Lens Flare"); keys(f.property("Flare Brightness"), bright); keys(f.property("Flare Center"), center);
  f.property("Lens Type").setValue(type); return s;
}}
flare("Flare headlight", {js(flare_a)}, {js(flare_a_c)}, 3);
flare("Flare arrival", {js(flare_b)}, {js(flare_b_c)}, 1);

// ── finishing: rain on the lens, exposure, grade, grain, vignette ──
function adj(name) {{ var a = comp.layers.addSolid([1, 1, 1], name, {W}, {H}, 1); a.adjustmentLayer = true; return a; }}
var rain = adj("Rain FG"); var rf = fx(rain, "Rainfall");
rf.property("Drops").setValue(700); rf.property("Size").setValue(2.5); rf.property("Speed").setValue(5200); rf.property("Wind").setValue(-150);
var ex = adj("Exposure"); keys(fx(ex, "Exposure").property("Master").property("Exposure"), {js(expo)});
var grade = adj("Grade");
var tn = fx(grade, "Tint"); tn.property("Map Black To").setValue([0.03, 0.12, 0.16]); tn.property("Map White To").setValue([1, 0.86, 0.66]);
tn.property("Amount to Tint").setValue(28);
var vb = fx(grade, "Vibrance"); vb.property("Vibrance").setValue(18);
var cv = fx(grade, "Vignette"); cv.property("Amount").setValue(55);
var gr = adj("Grain"); var ag = fx(gr, "Add Grain"); ag.property("Viewing Mode").setValue(3); ag.property("Tweaking").property("Intensity").setValue(0.3); ag.property("Tweaking").property("Size").setValue(0.8);
// letterbox
function bar(name, list) {{ var b = comp.layers.addSolid([0, 0, 0], name, {W}, {round(H * 0.12)}, 1); keys(b.transform.position, list); return b; }}
bar("Bar top", {js(bar_top)}); bar("Bar bottom", {js(bar_bot)});
comp.openInViewer();
writeLn("built: " + comp.numLayers + " layers, " + comp.duration + " s");
"""
(D / "build.jsx").write_text(JSX)
print(f"wrote {D/'build.jsx'}: hero words at {[round(h, 2) for h in HERO]}, {len(rush_beats)} rush beats")
