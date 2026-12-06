#!/usr/bin/env python3
"""QuickTZS explainer, built natively in EffectCraft (AE-style JSX). Writes film/qtz/explainer.jsx.

One real module (the README's `hello`) travels the real pipeline: folder -> keys -> signed .qtz -> patched
executor -> verified run, plus the tamper case. Every command, output line and claim is from
~/Dokumen/tunpak (README.md, spec/00-overview.md, spec/01-binary-format.md). Brand: TUNZEROSIX
(navy, cyan, Inter, JetBrains Mono). Cyan = verified/trusted; red only for the tampered pak.

Run:  python3 scripts/build-qtz-explainer.py
      effectcraft-cli script film/qtz/explainer.jsx --empty --save-as $PWD/film/qtz/qtz-explainer.ecproj
      effectcraft-cli render --project $PWD/film/qtz/qtz-explainer.ecproj --comp QuickTZS --out $PWD/out/qtz-explainer.mp4 --format h264 --audio on
"""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "film/qtz"
W, H, FPS = 1920, 1080, 30
F = 1 / FPS
NAVY, PANEL, EDGE = [0.008, 0.024, 0.090], [0.043, 0.071, 0.125], [0.118, 0.161, 0.231]
CYAN, WHITE, MUTED, RED = [0.133, 0.827, 0.933], [0.95, 0.97, 1.0], [0.58, 0.64, 0.72], [0.973, 0.443, 0.443]
SANS, SANS_B, MONO = "Inter-Medium", "Inter-Bold", "JetBrainsMono-Regular"

# stations: (start, end) on screen; laid out along x in the world, the camera whips between them
ST = [(0, 7.4), (8.0, 17.0), (17.6, 28.0), (28.6, 36.0), (36.6, 50.0), (50.6, 57.4), (58.0, 70.0), (70.6, 75.6)]
DUR = 75.6
GAP = 2400
SX = [i * GAP for i in range(len(ST))]

def eio(u): u = min(max(u, 0), 1); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def frames(t0, t1): n = max(1, round((t1 - t0) * FPS)); return [t0 + (t1 - t0) * k / n for k in range(n + 1)]

def cam_at(t):
    for i, (t0, t1) in enumerate(ST):
        if t <= t1 or i == len(ST) - 1:
            u = min(max((t - t0) / (t1 - t0), 0), 1); return SX[i], 100 + 2.5 * u
        if t < ST[i + 1][0]:
            u = (t - t1) / (ST[i + 1][0] - t1); return SX[i] + (SX[i + 1] - SX[i]) * eio(u), 102.5 - 5 * math.sin(math.pi * u)
cam_pos, cam_scale = [], []
for t in frames(0, DUR):
    x, s = cam_at(t); cam_pos.append([round(t, 4), [W / 2 - x * s / 100, H / 2]]); cam_scale.append([round(t, 4), [s, s]])

js = []          # body lines, in layer-stacking order (later = on top)
outs = []        # exits go last: leave() reads the value at its time, so every other key must exist first
n = [0]
def v():
    n[0] += 1; return f"L{n[0]}"
def J(o): return json.dumps(o)

# ── primitives (all positions are station-local, centre origin; S = station index) ──
def text(S, s, x, y, size=44, font=SANS, color=WHITE, just="L", t0=None, rise=24, out=None, name=None):
    a = v(); j = {"L": 0, "C": 1, "R": 2}[just]
    js.append(f'var {a} = txt({J(name or s[:28])}, {J(s)}, {J(font)}, {size}, {J(color)}, {SX[S] + x}, {y}, {j});')
    if t0 is not None: js.append(f'appear({a}, {t0}, {rise});')
    if out is not None: outs.append(f'leave({a}, {out});')
    return a
def typed(S, s, x, y, t0, cps=24, size=34, color=WHITE, prompt="$ ", out=None):
    """a terminal command typed into the product's own input: prompt shows, then characters at an irregular human rhythm"""
    a = text(S, prompt, x, y, size, MONO, color, "L", None, out=out, name="cmd " + s[:20])
    js.append(f'typeIn({a}, {J(prompt)}, {J(s)}, {t0}, {cps});')
    js.append(f'show({a}, {t0 - 0.25});')
    return a, t0 + len(s) / cps
def lines(S, rows, x, y, t0, step=0.09, size=30, color=MUTED, lh=1.45, out=None, font=MONO):
    """terminal output: whole lines snap in, the way a terminal prints"""
    out_layers = []
    for i, r in enumerate(rows):
        c = color
        if isinstance(r, tuple): r, c = r
        a = text(S, r, x, y + i * size * lh, size, font, c, "L", None, out=out, name="out " + r[:20])
        js.append(f'show({a}, {t0 + i * step});'); out_layers.append(a)
    return out_layers
def box(S, x, y, w, h, fill=PANEL, stroke=EDGE, sw=2, r=18, t0=None, out=None, name="box", rise=30):
    a = v(); js.append(f'var {a} = rbox({J(name)}, {SX[S] + x}, {y}, {w}, {h}, {J(fill)}, {J(stroke)}, {sw}, {r});')
    if t0 is not None: js.append(f'appear({a}, {t0}, {rise});')
    if out is not None: outs.append(f'leave({a}, {out});')
    return a
def window(S, x, y, w, h, title, t0, out=None):
    """a terminal / editor window: panel + its real title"""
    b = box(S, x, y, w, h, t0=t0, out=out, name="win " + title)
    t = text(S, title, x - w / 2 + 28, y - h / 2 + 40, 24, MONO, MUTED, "L", t0, out=out, name="title " + title)
    return b, t
def line(S, pts, t0, dur=0.5, color=CYAN, sw=4, out=None, name="line"):
    a = v(); pts = [[SX[S] + p[0], p[1]] for p in pts]
    js.append(f'var {a} = path({J(name)}, {J(pts)}, {J(color)}, {sw}, {t0}, {dur});')
    if out is not None: outs.append(f'leave({a}, {out});')
    return a
def recolor(a, t, color): js.append(f'recolor({a}, {t}, {J(color)});')
def boxcolor(a, t, fill=None, stroke=None): js.append(f'boxcolor({a}, {t}, {J(fill)}, {J(stroke)});')
def pulse(a, t, k=1.08): js.append(f'pulse({a}, {t}, {k});')

typing_at = []   # (start, chars) for the typing sound
def T(S, s, x, y, t0, **kw):
    a, end = typed(S, s, x, y, t0, **kw); typing_at.append((t0, end)); return a, end

# ══ 0 · the payoff first: a pak shows what it will do before it runs ══
S = 0; o0 = ST[0][1] - 0.25
window(S, 0, 40, 1300, 640, "~/dist", 0.2, out=o0)
_, e = T(S, "./out/myplayer hello.qtz", -610, -200, 0.6)
lines(S, ["This module requests the following permissions:",
          "  App ID: ...   Author ID: ...   Pak version: 1",
          ("Runs program: scripts/main.tzst", WHITE),
          '  Description (maker\'s claim): ""'], -610, -140, e + 0.2, out=o0)
allow = text(S, "Allow? [y/N] ", -610, 40, 30, MONO, CYAN, out=o0); js.append(f'show({allow}, {e + 0.75});')
js.append(f'typeIn({allow}, "Allow? [y/N] ", "y", {e + 1.6}, 6);')
lines(S, ["hello", "sq 1 = 1", "sq 2 = 4", "sq 3 = 9"], -610, 100, e + 2.0, out=o0, color=WHITE)
text(S, "It shows what a module will do, before it runs.", 0, -380, 54, SANS_B, WHITE, "C", e + 2.6, out=o0)

# ══ 1 · a module is a folder ══
S = 1; s0 = ST[1][0]; o1 = ST[1][1] - 0.25
text(S, "A module is a folder with a main.tun and scripts.", 0, -420, 50, SANS_B, WHITE, "C", s0 + 0.1, out=o1)
window(S, -620, -60, 520, 420, "hello/", s0 + 0.2, out=o1)
lines(S, ["hello/", "  main.tun", "  scripts/", "    main.tzst"], -840, -150, s0 + 0.5, step=0.15, size=34, color=WHITE, out=o1)
window(S, 300, -60, 1000, 420, "scripts/main.tzst", s0 + 0.4, out=o1)
code = ["fn square(@n) -> (@r) {", "    let @r = @n * @n;", "    return @r;", "}", "", "start {", '    print "hello";',
        "    for @i in 1..4 {", "        let @s = square(@i);", '        print f"sq @i = @s";', "    }", "}"]
lines(S, code, -170, -200, s0 + 0.8, step=0.07, size=26, color=WHITE, lh=1.3, out=o1)
mt = text(S, 'main.tun:  MAIN { run "scripts/main"; }', -840, 120, 24, MONO, CYAN, "L", s0 + 1.9, out=o1)
window(S, 0, 330, 1700, 230, "terminal", s0 + 2.6, out=o1)
_, e = T(S, "quicktzs dev run hello/main.tun", -820, 300, s0 + 3.0)
lines(S, ["hello", "sq 1 = 1   sq 2 = 4   sq 3 = 9"], -820, 350, e + 0.2, step=0.12, color=WHITE, out=o1)
text(S, "Run it straight from the folder: no packing, no signing.", 0, 500, 32, SANS, MUTED, "C", e + 0.7, out=o1)

# ══ 2 · three layers, one golden rule ══
S = 2; s0 = ST[2][0]; o2 = ST[2][1] - 0.25
text(S, "Three layers", -800, -430, 58, SANS_B, WHITE, "L", s0 + 0.1, out=o2)
layers = [("1  Container  .qtz", "a signed archive of entries: main.tun, scripts, libs, assets"),
          ("2  Launcher  main.tun", "bytecode that runs once: verify, load, start"),
          ("3  Script  .tzst", "a small language for logic: unpackers, data processing, glue")]
for i, (a_, b_) in enumerate(layers):
    y = -230 + i * 190; t0 = s0 + 0.5 + i * 0.55
    bx = box(S, -330, y, 1040, 160, t0=t0, out=o2, name="layer " + str(i + 1))
    text(S, a_, -820, y - 18, 40, SANS_B, WHITE, "L", t0 + 0.1, out=o2)
    text(S, b_, -820, y + 40, 28, SANS, MUTED, "L", t0 + 0.2, out=o2)
libs = ["std/zstd", "std/sha256", "lib/codec.so"]
for i, l_ in enumerate(libs):
    y = -150 + i * 150; t0 = s0 + 3.4 + i * 0.25
    box(S, 640, y + 80, 360, 110, fill=[0.04, 0.16, 0.2], stroke=CYAN, t0=t0, out=o2, name="lib " + l_)
    text(S, l_, 640, y + 92, 32, MONO, CYAN, "C", t0 + 0.05, out=o2)
line(S, [[190, 150], [300, 150], [300, 80], [455, 80]], s0 + 3.2, 0.5, out=o2, name="call")
text(S, "CALL_LIB", 330, 210, 26, MONO, CYAN, "L", s0 + 3.5, out=o2)
rule = text(S, "Heavy work is always in a lib, never an opcode.", 0, 400, 50, SANS_B, WHITE, "C", s0 + 5.0, out=o2)
text(S, "Compression, encryption, hashing, regex, math: new power is a new lib, so the language stays small.", 0, 470, 30, SANS, MUTED, "C", s0 + 5.8, out=o2)

# ══ 3 · keys ══
S = 3; s0 = ST[3][0]; o3 = ST[3][1] - 0.25
window(S, 0, -230, 1400, 200, "terminal", s0 + 0.1, out=o3)
_, e = T(S, "quicktzs keygen -o keys", -640, -230, s0 + 0.4)
keys_ = [("identity.tzid", "your private identity", CYAN), ("public.key", "goes into the executor", WHITE), ("master.key", "for key mode 1", MUTED)]
for i, (k_, d_, c_) in enumerate(keys_):
    x = -520 + i * 520; t0 = e + 0.3 + i * 0.2
    b = box(S, x, 120, 440, 190, t0=t0, out=o3, name="key " + k_, stroke=CYAN if i == 0 else EDGE, sw=3 if i == 0 else 2)
    text(S, k_, x, 110, 38, MONO, c_, "C", t0 + 0.05, out=o3)
    text(S, d_, x, 160, 28, SANS, MUTED, "C", t0 + 0.1, out=o3)
text(S, "Private keys are random and never reach the build server.", 0, 380, 46, SANS_B, WHITE, "C", e + 1.6, out=o3)

# ══ 4 · build: what is inside a .qtz ══
S = 4; s0 = ST[4][0]; o4 = ST[4][1] - 0.25
window(S, 0, -400, 1700, 150, "terminal", s0 + 0.1, out=o4)
_, e = T(S, "quicktzs build hello -o hello.qtz --identity keys/identity.tzid", -820, -400, s0 + 0.3, cps=30)
text(S, "hello.qtz", -820, -240, 40, MONO, WHITE, "L", e + 0.2, out=o4)
segs = [("QTZS", "header", 180, EDGE), ("main.tun", "entry", 300, EDGE), ("scripts/main.tzst", "entry", 420, EDGE),
        ("DICT", "entries + permissions", 380, EDGE), ("signature", "Ed25519, 64 B", 300, CYAN)]
x = -790; seg_layers = []
for i, (a_, b_, w_, c_) in enumerate(segs):
    cx = x + w_ / 2; t0 = e + 0.5 + i * 0.35 if i < 4 else e + 4.6
    bl = box(S, cx, -120, w_ - 12, 120, fill=PANEL, stroke=c_, sw=3, r=10, t0=t0, out=o4, name="seg " + a_)
    text(S, a_, cx, -128, 28, MONO, WHITE if i < 4 else CYAN, "C", t0 + 0.05, out=o4)
    text(S, b_, cx, -88, 26, SANS, MUTED, "C", t0 + 0.1, out=o4)
    seg_layers.append((bl, cx, w_)); x += w_
# per-entry chain
chain_t = e + 2.1
for i, c_ in enumerate(["compress", "encrypt", "hash (ciphertext)"]):
    xx = -600 + i * 380; t0 = chain_t + i * 0.45
    bx = box(S, xx, 90, 340, 90, fill=PANEL, stroke=EDGE, t0=t0, out=o4, name="chain " + c_)
    text(S, c_, xx, 100, 28, MONO, WHITE, "C", t0 + 0.05, out=o4)
    if i: line(S, [[xx - 210, 90], [xx - 172, 90]], t0 - 0.1, 0.2, color=MUTED, sw=3, out=o4)
text(S, "every entry, in this order", -600 - 170, 180, 26, SANS, MUTED, "L", chain_t + 1.4, out=o4)
# the signature covers every byte before it
sig_t = e + 4.6
line(S, [[-785, -30], [-785, -10], [585, -10], [585, -30]], sig_t + 0.2, 0.7, out=o4, name="covers")
text(S, "the signature covers every byte before it", -100, 30, 30, SANS, CYAN, "C", sig_t + 0.6, out=o4)
pulse(seg_layers[-1][0], sig_t + 0.05, 1.12)
lines(S, ["$ quicktzs inspect hello.qtz",
          "pak version 1  dict_offset 139  signed (sign_len 64)",
          "  0   Tun   ... 750a5ddb05215be8 main.tun",
          "  1   Tzst  ... 64f3c512ec9faa3b scripts/main.tzst"], -820, 300, sig_t + 1.6, step=0.12, size=28, color=MUTED, out=o4)

# ══ 5 · the executor: patch a prebuilt binary ══
S = 5; s0 = ST[5][0]; o5 = ST[5][1] - 0.25
window(S, 0, -380, 1700, 150, "terminal", s0 + 0.1, out=o5)
_, e = T(S, "quicktzs make-executor --template ./exectzs -i keys/identity.tzid -o out/myplayer", -820, -380, s0 + 0.3, cps=40, size=30)
binbox = box(S, -150, 0, 1100, 150, t0=e + 0.2, out=o5, name="binary")
binname = text(S, "exectzs", -650, 15, 40, MONO, WHITE, "L", e + 0.25, out=o5)
slot = box(S, 260, 0, 240, 100, fill=NAVY, stroke=MUTED, sw=2, r=8, t0=e + 0.45, out=o5, name="slot")
slott = text(S, "reserved slot", 260, 10, 26, SANS, MUTED, "C", e + 0.5, out=o5)
chip = box(S, 260, -260, 230, 80, fill=[0.04, 0.16, 0.2], stroke=CYAN, sw=3, r=8, t0=e + 1.1, out=o5, name="pubkey chip")
chipt = text(S, "public.key", 260, -250, 26, MONO, CYAN, "C", e + 1.1, out=o5)
js.append(f'drop({chip}, {e + 1.6}, 260); drop({chipt}, {e + 1.6}, 260);')
boxcolor(slot, e + 2.05, None, CYAN); recolor(slott, e + 2.05, [0, 0, 0, 0])
js.append(f'setText({binname}, {e + 2.3}, "myplayer", {J(CYAN)});')
text(S, "No recompile: your keys are stamped into a prebuilt executor.", 0, 260, 46, SANS_B, WHITE, "C", e + 2.6, out=o5)
text(S, "An unpatched exectzs trusts nothing. A tampered slot refuses to run.", 0, 330, 30, SANS, MUTED, "C", e + 3.3, out=o5)

# ══ 6 · the run: verify first; one changed byte ══
S = 6; s0 = ST[6][0]; o6 = ST[6][1] - 0.25
text(S, "What the executor does, in order", -800, -430, 50, SANS_B, WHITE, "L", s0 + 0.1, out=o6)
steps = [("Verify the Ed25519 signature", "before the dict is parsed or anything is decrypted"),
         ("Check each entry's hash", "it covers the stored bytes, so tampering is caught before any key is used"),
         ("Show the permission manifest", "NEED paths and RUN programs with real arguments; wait for Allow"),
         ("Run, inside the table", "file and exec access outside the signed table is refused")]
step_boxes = []
for i, (a_, b_) in enumerate(steps):
    y = -270 + i * 150; t0 = s0 + 0.6 + i * 0.5
    bx = box(S, -330, y, 1100, 130, t0=t0, out=o6, name="step " + str(i + 1))
    num = text(S, str(i + 1), -840, y + 14, 40, MONO, MUTED, "L", t0 + 0.05, out=o6)
    ta = text(S, a_, -780, y - 6, 36, SANS_B, WHITE, "L", t0 + 0.1, out=o6)
    text(S, b_, -780, y + 38, 26, SANS, MUTED, "L", t0 + 0.15, out=o6)
    step_boxes.append((bx, num))
# passing run lights the steps cyan one by one
ok_t = s0 + 3.2
for i, (bx, num) in enumerate(step_boxes):
    boxcolor(bx, ok_t + i * 0.45, None, CYAN); recolor(num, ok_t + i * 0.45, CYAN)
# the tamper case: one byte flips, step 1 turns red, the real error
tam_t = s0 + 6.4
pak = box(S, 640, -80, 420, 120, t0=s0 + 0.8, out=o6, name="pak")
text(S, "hello.qtz", 640, -70, 32, MONO, WHITE, "C", s0 + 0.85, out=o6)
byte = box(S, 640, 20, 120, 60, fill=PANEL, stroke=MUTED, sw=2, r=6, t0=tam_t - 0.6, out=o6, name="byte")
bt = text(S, "0x4f", 640, 30, 28, MONO, WHITE, "C", tam_t - 0.6, out=o6)
js.append(f'setText({bt}, {tam_t}, "0x4e", {J(RED)});'); boxcolor(byte, tam_t, None, RED)
text(S, "1 byte changed", 640, 100, 26, SANS, RED, "C", tam_t + 0.1, out=o6)
for i, (bx, num) in enumerate(step_boxes):
    boxcolor(bx, tam_t + 0.6, None, RED if i == 0 else EDGE); recolor(num, tam_t + 0.6, RED if i == 0 else MUTED)
pulse(step_boxes[0][0], tam_t + 0.6, 1.05)
lines(S, [("error: signature verification failed", RED), "(pak is corrupted or not signed by a trusted key)"], -880, 380, tam_t + 1.0, step=0.15, size=30, out=o6)

# ══ 7 · the promise ══
S = 7; s0 = ST[7][0]
text(S, "It doesn't promise a module is safe.", 0, -210, 58, SANS_B, MUTED, "C", s0 + 0.1)
text(S, "It shows you what it will do, before it runs.", 0, -120, 58, SANS_B, WHITE, "C", s0 + 0.9)
text(S, "QuickTZS", 0, 50, 96, SANS_B, CYAN, "C", s0 + 2.0, rise=40)
text(S, "github.com/TUNBudi06/tun-compiler", 0, 130, 32, MONO, MUTED, "C", s0 + 2.6)

# ══ sound (earshot): typing under each command, a swish per whip, a thump when the signature seals,
#    a soft shutter when the run is allowed, a firm knock on the tamper error ══
whips = [(ST[i][1] + ST[i + 1][0]) / 2 for i in range(len(ST) - 1)]
SFX = [("room.wav", 0, -8)] + [("swish.wav", w - 0.3, -10) for w in whips]
for t0, t1 in typing_at: SFX.append(("typing.wav", t0, -14, t1 - t0))
SFX += [("allow.wav", 0.6 + len("./out/myplayer hello.qtz") / 24 + 1.6 - 0.1, -8), ("seal.wav", sig_t + 0.05 - 0.36, -4),
        ("error.wav", tam_t + 0.6 - 0.19, -6)]

PRE = f"""// generated by scripts/build-qtz-explainer.py — edit that, not this
var FPS = {FPS}, F = 1 / FPS;
function K(p, l) {{ for (var i = 0; i < l.length; i++) p.setValueAtTime(l[i][0], l[i][1]); }}
function ease(u) {{ u = Math.max(0, Math.min(1, u)); return 1 - Math.pow(1 - u, 3); }}
function easeIn(u) {{ u = Math.max(0, Math.min(1, u)); return u * u * u; }}
var comp = app.project.items.addComp("QuickTZS", {W}, {H}, 1, {DUR}, {FPS}); comp.motionBlur = true;
var bg = comp.layers.addSolid({NAVY}, "Ground", {W}, {H}, 1);
var gr = bg.property("ADBE Effect Parade").addProperty("Gradient Ramp"); gr.property("Start of Ramp").setValue([{W / 2}, {H / 2 - 200}]);
gr.property("Start Color").setValue([0.075, 0.11, 0.2]); gr.property("End of Ramp").setValue([{W / 2}, {H + 300}]); gr.property("End Color").setValue({NAVY}); gr.property("Ramp Shape").setValue(2);
var grid = comp.layers.addSolid({CYAN}, "Grid", {W}, {H}, 1); grid.transform.opacity.setValue(3.5);
var gd = grid.property("ADBE Effect Parade").addProperty("Grid"); gd.property("Width").setValue(80); gd.property("Height").setValue(80); gd.property("Border").setValue(1.2);
var cam = comp.layers.addShape(); cam.name = "Cam"; K(cam.transform.position, {J(cam_pos)}); K(cam.transform.scale, {J(cam_scale)});
function kid(l) {{ l.parent = cam; return l; }}
function txt(name, s, font, size, color, x, y, just) {{
  var t = comp.layers.addText(s); t.name = name; kid(t);
  var td = t.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.value;
  d.font = font; d.fontSize = size; d.fillColor = color.slice(0, 3); d.applyStroke = false;
  d.justification = [ParagraphJustification.LEFT_JUSTIFY, ParagraphJustification.CENTER_JUSTIFY, ParagraphJustification.RIGHT_JUSTIFY][just]; td.setValue(d);
  t.transform.position.setValue([x, y]); t.transform.opacity.setValue(0); return t; }}
function show(l, t0) {{ var o = l.transform.opacity; o.setValueAtTime(0, 0); o.setValueAtTime(t0 - F, 0); o.setValueAtTime(t0, 100); }}
function appear(l, t0, rise) {{ var o = l.transform.opacity; o.setValueAtTime(0, 0); o.setValueAtTime(t0 - F, 0); o.setValueAtTime(t0 + 0.12, 100);
  var p = l.transform.position, b = p.value; for (var k = 0; k <= 15; k++) {{ var t = t0 + k * F; p.setValueAtTime(t, [b[0], b[1] + rise * (1 - ease(k / 15))]); }} }}
function leave(l, t1) {{ var o = l.transform.opacity; var v = o.valueAtTime(t1 - F, false); o.setValueAtTime(t1, v > 0 ? v : 100); o.setValueAtTime(t1 + 0.22, 0);
  var p = l.transform.position, b = p.valueAtTime(t1, false); p.setValueAtTime(t1, [b[0], b[1]]); p.setValueAtTime(t1 + 0.22, [b[0], b[1] - 30]); }}
function typeIn(l, prompt, s, t0, cps) {{ var td = l.property("ADBE Text Properties").property("ADBE Text Document"); var t = t0;
  for (var i = 0; i <= s.length; i++) {{ var d = td.value; d.text = prompt + s.substr(0, i) + (i < s.length ? "█" : ""); td.setValueAtTime(t, d);
    var ch = s.charAt(i); t += (1 / cps) * (ch == " " ? 1.8 : (i % 7 == 3 ? 1.6 : (i % 5 == 1 ? 0.6 : 1))); }} }}
function setText(l, t, s, c) {{ var td = l.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.valueAtTime(t - F, false); td.setValueAtTime(t - F, d);
  var d2 = td.valueAtTime(t - F, false); d2.text = s; d2.fillColor = c.slice(0, 3); td.setValueAtTime(t, d2); }}
function swapText(l, t, s) {{ var td = l.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.valueAtTime(t - F, false); td.setValueAtTime(t - F, d); var d2 = td.valueAtTime(t - F, false); d2.text = s; td.setValueAtTime(t, d2); }}
function recolor(l, t, c) {{ var td = l.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.valueAtTime(t - F, false); td.setValueAtTime(t - F, d);
  var d2 = td.valueAtTime(t - F, false); d2.fillColor = c.slice(0, 3); td.setValueAtTime(t, d2); if (c.length > 3) {{ var o = l.transform.opacity; o.setValueAtTime(t - F, o.valueAtTime(t - F, false)); o.setValueAtTime(t, 0); }} }}
function grp(l) {{ return l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"); }}
function rbox(name, x, y, w, h, fill, stroke, sw, r) {{ var l = comp.layers.addShape(); l.name = name; kid(l); var g = grp(l);
  var rc = g.addProperty("ADBE Vector Shape - Rect"); rc.property("ADBE Vector Rect Size").setValue([w, h]); rc.property("ADBE Vector Rect Roundness").setValue(r);
  var fl = g.addProperty("ADBE Vector Graphic - Fill"); fl.property("ADBE Vector Fill Color").setValue(fill);
  var st = g.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue(stroke); st.property("ADBE Vector Stroke Width").setValue(sw);
  l.transform.position.setValue([x, y]); l.transform.opacity.setValue(0); return l; }}
function boxcolor(l, t, fill, stroke) {{ var g = l.property("ADBE Root Vectors Group").property(1).property("ADBE Vectors Group");
  var fp = g.property("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color"), sp = g.property("ADBE Vector Graphic - Stroke").property("ADBE Vector Stroke Color");
  if (fill) {{ fp.setValueAtTime(t - F, fp.valueAtTime(t - F, false)); fp.setValueAtTime(t + 0.15, fill); }}
  if (stroke) {{ sp.setValueAtTime(t - F, sp.valueAtTime(t - F, false)); sp.setValueAtTime(t + 0.15, stroke); }} }}
function pulse(l, t, k) {{ var s = l.transform.scale; s.setValueAtTime(t, [100, 100]); s.setValueAtTime(t + 0.08, [100 * k, 100 * k]); for (var i = 1; i <= 9; i++) {{ var v = 100 * k - (100 * k - 100) * ease(i / 9); s.setValueAtTime(t + 0.08 + i * F, [v, v]); }} }}
function drop(l, t, dy) {{ var p = l.transform.position, b = p.valueAtTime(t, false); for (var i = 0; i <= 12; i++) p.setValueAtTime(t + i * F, [b[0], b[1] + dy * easeIn(i / 12)]); }}
function path(name, pts, color, sw, t0, dur) {{ var l = comp.layers.addShape(); l.name = name; kid(l); var g = grp(l);
  var sh = new Shape(); sh.vertices = pts; sh.closed = false; g.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape").setValue(sh);
  var st = g.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue(color); st.property("ADBE Vector Stroke Width").setValue(sw); st.property("ADBE Vector Stroke Line Cap").setValue(2);
  var tr = g.addProperty("ADBE Vector Filter - Trim"); var e = tr.property("ADBE Vector Trim End"); e.setValueAtTime(t0 - F, 0);
  for (var i = 0; i <= Math.round(dur * FPS); i++) e.setValueAtTime(t0 + i * F, 100 * ease(i / Math.round(dur * FPS))); return l; }}
"""
POST = f"""
var fin = comp.layers.addSolid([1, 1, 1], "Finish", {W}, {H}, 1); fin.adjustmentLayer = true;
var gl = fin.property("ADBE Effect Parade").addProperty("Glow"); gl.property("Glow Threshold").setValue(70); gl.property("Glow Radius").setValue(24); gl.property("Glow Intensity").setValue(0.5);
var vg = fin.property("ADBE Effect Parade").addProperty("Vignette"); vg.property("Amount").setValue(40);
var ag = fin.property("ADBE Effect Parade").addProperty("Add Grain"); ag.property("Viewing Mode").setValue(3); ag.property("Tweaking").property("Intensity").setValue(0.12);
function sfx(file, start, db, len) {{ var l = comp.layers.add(app.project.importFile(new ImportOptions(new File({J(str(OUT / 'sfx'))} + "/" + file))));
  l.startTime = start; if (len) l.outPoint = start + len; l.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([db, db]); }}
{chr(10).join(f'sfx({J(x[0])}, {x[1]:.3f}, {x[2]}{", " + str(round(x[3], 3)) if len(x) > 3 else ""});' for x in SFX)}
writeLn("built " + comp.numLayers + " layers, " + comp.duration + " s");
"""
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "explainer.jsx").write_text(PRE + "\n".join(js + outs) + POST)
print(f"wrote {OUT/'explainer.jsx'}: {n[0]} elements, {len(typing_at)} typed commands, {DUR} s")
