#!/usr/bin/env python3
"""QuickTZS explainer v2 — "chain reaction" (onetake concept C), built natively in EffectCraft.

One machine on one continuous track: every beat's output physically causes the next. The module's file tiles
leave the folder and ride the track; keygen's public.key drops to a lower track and comes back at the executor;
the tiles pass three lib gates and become the .qtz strip; the identity key stamps the signature; the strip slides
under the patched executor, whose read beam verifies it; one changed byte stops it. Nothing fades between scenes:
finished stations stay behind as the camera follows what moves. Camera = an operator (lags the subject, shakes on
landings, whips between stations). All commands, outputs and claims are from ~/Dokumen/tunpak (README, spec/).

Every keyframe is computed here and written once (no read-then-write in JSX), so key order never bites.

Run:  python3 scripts/build-qtz-chain.py
      effectcraft-cli script film/qtz/chain.jsx --empty --save-as $PWD/film/qtz/qtz-chain.ecproj
      effectcraft-cli render --project $PWD/film/qtz/qtz-chain.ecproj --comp "QuickTZS chain" --out $PWD/out/qtz-chain.mp4 --format h264 --audio on
"""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "film/qtz"
W, H, FPS, DUR = 1920, 1080, 30, 45.4
F = 1 / FPS
hx = lambda h: [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
# investigation look (src/qtz/look.ts): slate ground, ink, ORANGE = the byte / the evidence in focus, OK/RED = state only
NAVY, PANEL, EDGE = hx("#0d131b"), hx("#141c26"), hx("#2c3a4b")
CYAN, WHITE, MUTED, RED, DIM = hx("#ff7a1a"), hx("#e6edf3"), hx("#8b98a5"), hx("#f85149"), hx("#4a5666")   # CYAN now = the orange accent
OK = hx("#3fb950")
CYAN_BG = hx("#2a1a0d")
SANS, SANS_B, MONO = "Noto Sans", "Noto Sans Medium", "Noto Sans Mono"   # this Noto Sans has no SemiBold

# ── curves ──
def clamp(u): return min(max(u, 0.0), 1.0)
def expo_out(u): u = clamp(u); return 1 if u == 1 else 1 - 2 ** (-10 * u)
def expo_io(u):
    u = clamp(u)
    if u in (0, 1): return u
    return 2 ** (20 * u - 10) / 2 if u < .5 else (2 - 2 ** (-20 * u + 10)) / 2
def sine_io(u): u = clamp(u); return -(math.cos(math.pi * u) - 1) / 2
def cubic_out(u): u = clamp(u); return 1 - (1 - u) ** 3
def cubic_in(u): u = clamp(u); return u ** 3
def frames(t0, t1): n = max(1, round((t1 - t0) * FPS)); return [t0 + (t1 - t0) * k / n for k in range(n + 1)]
def lerp(a, b, u): return [x + (y - x) * u for x, y in zip(a, b)] if isinstance(a, list) else a + (b - a) * u

# ── the layer model: everything keyed in python, emitted once ──
LAYERS, KEYS, DOCS = [], {}, {}
def new(kind, name, parent="cam", **kw):
    i = f"L{len(LAYERS)}"; LAYERS.append(dict(id=i, kind=kind, name=name, parent=parent, **kw)); KEYS[i] = {}; return i
def key(i, prop, t, v): KEYS[i].setdefault(prop, {})[round(t, 4)] = v
def move(i, t0, t1, a, b, ease=sine_io, prop="pos"):
    for t in frames(t0, t1): key(i, prop, t, lerp(a, b, ease((t - t0) / (t1 - t0))))
def show(i, t): key(i, "op", 0, 0); key(i, "op", t - F, 0); key(i, "op", t, 100)
def hide(i, t): key(i, "op", t - F, 100); key(i, "op", t, 0)
def fade(i, t, to, dur=0.25, frm=100): key(i, "op", t, frm); key(i, "op", t + dur, to)
def pop(i, t, s0=170, dur=0.45):        # arrival decelerating from oversize, no bounce
    show(i, t); move(i, t, t + dur, [s0, s0], [100, 100], expo_out, "scale")
def rise(i, t, pos, dy=36, dur=0.45):
    show(i, t); move(i, t, t + dur, [pos[0], pos[1] + dy], pos, expo_out)
def punch(i, t, k=1.12, dur=0.35):
    key(i, "scale", t - F, [100, 100]); key(i, "scale", t + 0.06, [100 * k, 100 * k])
    move(i, t + 0.06, t + dur, [100 * k, 100 * k], [100, 100], cubic_out, "scale")
def recolor(i, prop, t, c, dur=0.15, frm=None):
    if frm is not None: key(i, prop, t - F, frm)
    key(i, prop, t + dur, c)

def box(name, x, y, w, h, fill=PANEL, stroke=EDGE, sw=2, r=14, parent="cam"):
    return new("box", name, parent, x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, sw=sw, r=r)
def text(name, s, x, y, size=36, font=SANS, color=WHITE, just=1, parent="cam"):
    i = new("text", name, parent, x=x, y=y, s=s, size=size, font=font, color=color, just=just)
    DOCS[i] = {0: dict(text=s, color=color)}; return i
def doc(i, t, text=None, color=None):
    cur = DOCS[i][max(k for k in DOCS[i] if k <= t)].copy() if any(k <= t for k in DOCS[i]) else dict(DOCS[i][0])
    if text is not None: cur["text"] = text
    if color is not None: cur["color"] = color
    DOCS[i][round(t, 4)] = cur
def path(name, pts, color=CYAN, sw=3, parent="cam"):
    return new("path", name, parent, pts=pts, color=color, sw=sw)

typing_spans, SFX = [], []
def type_in(i, prompt, s, t0, cps=26):
    """a command typed into the terminal (the product's own input): irregular human rhythm, a caret while typing"""
    t = t0
    for k in range(len(s) + 1):
        doc(i, t, text=prompt + s[:k] + ("█" if k < len(s) else ""))
        ch = s[k] if k < len(s) else ""
        t += (1 / cps) * (1.8 if ch == " " else 1.55 if k % 7 == 3 else 0.62 if k % 5 == 1 else 1.0)
    typing_spans.append((t0, t)); return t

def terminal(name, x, y, w, h, title="terminal"):
    b = box(name, x, y, w, h)
    tt = text(name + " title", title, -w / 2 + 26, -h / 2 + 34, 22, MONO, DIM, 0, parent=b)
    return b, tt
def tline(win, w, h, row, s="", color=WHITE, size=26):
    return text("line", s, -w / 2 + 26, -h / 2 + 76 + row * size * 1.35, size, MONO, color, 0, parent=win)

# ════════ the world ════════
RAIL_Y, LOW_Y, STRIP_Y = 130, 480, 200
S1, S2, S3, S4 = 0, 1700, 3600, 5700

# rails: the machine's tracks (faint, always there; they read in the final overview)
for nm, pts in [("rail main", [[-700, RAIL_Y], [2900, RAIL_Y]]), ("rail low", [[1700, LOW_Y], [6100, LOW_Y]]),
                ("rail strip", [[2900, STRIP_Y + 70], [6500, STRIP_Y + 70]])]:
    r = path(nm, pts, CYAN, 2); key(r, "op", 0, 16)

BIN = box("binary", S4 - 120, -80, 900, 120); key(BIN, "op", 0, 0)
SLOT = box("slot", S4 + 180, -80, 240, 90, NAVY, MUTED, 2, 8); key(SLOT, "op", 0, 0)

# ── S1 · module ──
T1, _ = terminal("T1", S1, -330, 1300, 170); rise(T1, 0.15, [S1, -330])
c1 = tline(T1, 1300, 170, 0, "$ "); show(c1, 0.35)
e = type_in(c1, "$ ", "quicktzs dev run hello/main.tun", 0.55)
o1 = tline(T1, 1300, 170, 1, "hello   sq 1 = 1   sq 2 = 4   sq 3 = 9", MUTED); show(o1, e + 0.25)
FOLD = box("folder hello/", S1 - 420, 90, 560, 310); rise(FOLD, 0.05, [S1 - 420, 90])
ft = text("folder title", "hello/", -250, -110, 30, MONO, MUTED, 0, parent=FOLD); show(ft, 0.05)
A = box("tile main.tun", S1 - 420, 40, 260, 90, CYAN_BG if False else PANEL, WHITE, 2, 10); pop(A, 0.4)
At = text("A label", "main.tun", 0, 10, 28, MONO, WHITE, parent=A); show(At, 0.4)
B = box("tile main.tzst", S1 - 420, 160, 340, 90, PANEL, WHITE, 2, 10); pop(B, 0.55)
Bt = text("B label", "scripts/main.tzst", 0, 10, 28, MONO, WHITE, parent=B); show(Bt, 0.55)
CODE = box("code main.tzst", S1 + 380, 90, 720, 330); rise(CODE, 0.7, [S1 + 380, 90])
code = ["fn square(@n) -> (@r) {", "    let @r = @n * @n;  return @r;", "}", "start {", '    print "hello";',
        "    for @i in 1..4 {", '        print f"sq @i = @s";  }', "}"]
for k, ln in enumerate(code):
    tl = text("code", ln, -330, -110 + k * 32, 24, MONO, WHITE if k not in (0,) else CYAN, 0, parent=CODE); show(tl, 0.95 + k * 0.06)
cap1 = text("cap1", "A module is a folder: a main.tun and scripts.", S1, 330, 46, SANS_B); rise(cap1, e + 0.6, [S1, 330])

# ── whip to S2 · the tiles ride along on the rail ──
move(A, 5.9, 6.9, [S1 - 420, 40], [S2 - 640, RAIL_Y], expo_io); move(B, 5.95, 7.0, [S1 - 420, 160], [S2 - 640, RAIL_Y + 100], expo_io)
SFX.append(("whoosh.wav", 6.3, -8))
T2, _ = terminal("T2", S2, -330, 1100, 150); rise(T2, 6.5, [S2, -330])
c2 = tline(T2, 1100, 150, 0, "$ "); show(c2, 6.6)
e = type_in(c2, "$ ", "quicktzs keygen -o keys", 6.8)
kx = [S2 - 430, S2, S2 + 430]
KEYS_ = [("identity.tzid", CYAN, "your private identity"), ("public.key", WHITE, "goes into the executor"), ("master.key", MUTED, "key mode 1")]
ktiles = []
for k, (nm, col, sub) in enumerate(KEYS_):
    t0 = e + 0.2 + k * 0.08
    kb = box("key " + nm, kx[k], -60, 390, 120, PANEL, col if k == 0 else EDGE, 3 if k == 0 else 2, 12)
    show(kb, t0); move(kb, t0, t0 + 0.5, [S2, -250], [kx[k], -60], expo_out); move(kb, t0, t0 + 0.5, [60, 60], [100, 100], expo_out, "scale")
    t1 = text("k", nm, 0, -4, 30, MONO, col, parent=kb); show(t1, t0)
    t2 = text("k", sub, 0, 34, 22, SANS, MUTED, parent=kb); show(t2, t0)
    ktiles.append(kb)
SFX += [(f"clack_{k + 1}.wav", e + 0.6 + k * 0.08, -6) for k in range(3)]
KEYLAND = e + 0.7
cap2 = text("cap2", "Private keys are random and never reach the build server.", S2, 330, 44, SANS_B); rise(cap2, e + 0.8, [S2, 330])
IDK, PUB = ktiles[0], ktiles[1]
# public.key drops to the low track and leaves: we will need it at the executor
move(PUB, 10.2, 10.55, [kx[1], -60], [kx[1], LOW_Y], cubic_in); move(PUB, 10.6, 12.2, [kx[1], LOW_Y], [S4 - 1000, LOW_Y], sine_io)
SFX.append(("clack_2.wav", 10.55, -4))

# ── to S3 · build: the tiles and the identity key ride to the press ──
move(A, 10.8, 12.0, [S2 - 640, RAIL_Y], [S3 - 900, 0], sine_io)
move(B, 10.9, 12.1, [S2 - 640, RAIL_Y + 100], [S3 - 1250, 0], sine_io)
move(IDK, 11.0, 12.2, [kx[0], -60], [S3 - 760, -160], sine_io)
T3, _ = terminal("T3", S3, -400, 1700, 140); rise(T3, 11.6, [S3, -400])
c3 = tline(T3, 1700, 140, 0, "$ "); show(c3, 11.7)
e3 = type_in(c3, "$ ", "quicktzs build hello -o hello.qtz --identity keys/identity.tzid", 11.9, 36)
GX = [S3 - 420, S3, S3 + 420]
gates = []
for k, (nm, sub) in enumerate([("compress", "lib"), ("encrypt", "lib"), ("hash", "lib")]):
    g = box("gate " + nm, GX[k], 0, 200, 150, NAVY, CYAN, 2, 16); pop(g, 12.4 + k * 0.12, 140)
    gt = text("g", nm, 0, -20, 28, MONO, CYAN, parent=g); show(gt, 12.4 + k * 0.12)
    gs = text("g", sub, 0, 30, 22, SANS, MUTED, parent=g); show(gs, 12.4 + k * 0.12)
    gates.append(g)
rule = text("rule", "Heavy work is always in a lib, never an opcode.", S3, -205, 40, SANS_B); rise(rule, 14.6, [S3, -205])
# the strip (hello.qtz) assembles below the gates: header | main.tun | main.tzst | DICT | signature
STRIP = new("holder", "strip hello.qtz", x=S3, y=STRIP_Y)
SEG = [("QTZS", "header", 140), ("main.tun", "entry", 260), ("scripts/main.tzst", "entry", 340), ("DICT", "NEED · RUN", 300), ("signature", "Ed25519", 220)]
sx, segs = -630, []
for k, (nm, sub, w) in enumerate(SEG):
    cx = sx + w / 2
    sb = box("seg " + nm, cx, 0, w - 10, 110, PANEL, CYAN if k == 4 else EDGE, 3 if k == 4 else 2, 8, parent=STRIP)
    st1 = text("s", nm, 0, -6, 26, MONO, CYAN if k == 4 else WHITE, parent=sb)
    st2 = text("s", sub, 0, 30, 20, SANS, MUTED, parent=sb)
    segs.append(dict(b=sb, cx=cx, w=w, t=[st1, st2])); sx += w
for s_ in segs: key(s_["b"], "op", 0, 0)
pop(segs[0]["b"], 13.9, 150); [show(x, 13.9) for x in segs[0]["t"]]
# tile -> gates -> its segment (the tile becomes the segment on the frame it lands)
def run_gates(tile, label, t0, seg, hashv):
    x0 = S3 - 900
    pts = [(t0, x0), (t0 + 0.45, GX[0]), (t0 + 0.85, GX[1]), (t0 + 1.25, GX[2])]
    for (ta, xa), (tb, xb) in zip(pts, pts[1:]): move(tile, ta, tb, [xa, 0], [xb, 0], sine_io)
    for k, (tg, _) in enumerate(pts[1:]):
        punch(gates[k], tg - 0.05, 1.08, 0.3); SFX.append((f"clack_{k + 1}.wav", tg - 0.05, -10))
    tsq = pts[1][0]; move(tile, tsq, tsq + 0.2, [100, 100], [78, 100], cubic_out, "scale")              # compressed
    doc(label, pts[2][0], text=hashv[0], color=MUTED)                                                       # encrypted: bytes
    doc(label, pts[3][0], text=hashv[1], color=CYAN)                                                        # hashed: its hash
    tl = pts[3][0] + 0.15; target = [S3 + seg["cx"], STRIP_Y]
    move(tile, tl, tl + 0.45, [GX[2], 0], target, expo_io); move(tile, tl, tl + 0.45, [78, 100], [100, 100], cubic_out, "scale")
    land = tl + 0.45; hide(tile, land); hide(label, land); show(seg["b"], land); [show(x, land) for x in seg["t"]]
    punch(seg["b"], land, 1.06, 0.25); return land
la = run_gates(A, At, 14.1, segs[1], ("9f3a c1 07 e2 ...", "750a5ddb..."))
lb = run_gates(B, Bt, 14.6, segs[2], ("4c 88 0b d1 ...", "64f3c512..."))
pop(segs[3]["b"], lb + 0.3, 140); [show(x, lb + 0.3) for x in segs[3]["t"]]
# the identity key strikes the end: the signature stamps on
STAMP = lb + 1.2
move(IDK, STAMP - 0.5, STAMP, [S3 - 760, -160], [S3 + segs[4]["cx"], STRIP_Y - 150], expo_io)
show(segs[4]["b"], STAMP); [show(x, STAMP) for x in segs[4]["t"]]; move(segs[4]["b"], STAMP, STAMP + 0.35, [180, 180], [100, 100], expo_out, "scale")
move(IDK, STAMP + 0.05, STAMP + 0.9, [S3 + segs[4]["cx"], STRIP_Y - 150], [S3 - 760, -160], cubic_out)   # the key goes home: it never leaves you
SFX += [("stamp.wav", STAMP - 0.01, -2), ("seal.wav", STAMP + 0.04 - 0.36, -4)]
sweep = path("sweep", [[S3 + 400, STRIP_Y + 72], [S3 - 640, STRIP_Y + 72]], CYAN, 5)
key(sweep, "op", 0, 0); show(sweep, STAMP + 0.25); key(sweep, "trim", STAMP + 0.25 - F, 0)
for t in frames(STAMP + 0.25, STAMP + 0.95): key(sweep, "trim", t, 100 * cubic_out((t - STAMP - 0.25) / 0.7))
cover = text("cover", "the signature covers every byte before it", S3 - 120, STRIP_Y + 130, 30, SANS, CYAN); rise(cover, STAMP + 0.5, [S3 - 120, STRIP_Y + 130])

# ── whip to S4 · make-executor; public.key comes back ──
W4 = STAMP + 1.9
SFX.append(("whoosh.wav", W4 + 0.25, -8))
T4w, T4h = 1500, 300
T4, _ = terminal("T4", S4, -330, T4w, T4h); rise(T4, W4 + 0.3, [S4, -330])
c4 = tline(T4, T4w, T4h, 0, "$ ", WHITE, 24); show(c4, W4 + 0.4)
e4 = type_in(c4, "$ ", "quicktzs make-executor --template ./exectzs -i keys/identity.tzid -o out/myplayer", W4 + 0.6, 46)
rise(BIN, W4 + 0.4, [S4 - 120, -80])
bname = text("binname", "exectzs", -380, 10, 36, MONO, WHITE, 0, parent=BIN); show(bname, W4 + 0.4)
show(SLOT, W4 + 0.6)
slott = text("slot t", "reserved slot", 0, 8, 22, SANS, MUTED, parent=SLOT); show(slott, W4 + 0.6)
PUB_IN = e4 + 0.2
move(PUB, PUB_IN, PUB_IN + 1.0, [S4 - 1000, LOW_Y], [S4 + 180, LOW_Y], sine_io)
move(PUB, PUB_IN + 1.05, PUB_IN + 1.45, [S4 + 180, LOW_Y], [S4 + 180, -80], expo_io)
move(PUB, PUB_IN + 1.05, PUB_IN + 1.45, [100, 100], [60, 60], cubic_out, "scale")   # shrinks to the slot
LOCK = PUB_IN + 1.45
recolor(SLOT, "stroke", LOCK, CYAN, frm=MUTED); hide(slott, LOCK)
doc(bname, LOCK + 0.2, text="myplayer", color=CYAN); punch(BIN, LOCK + 0.2, 1.04, 0.3)
SFX += [("clack_1.wav", LOCK, -2), ("stamp.wav", LOCK + 0.02, -8)]
cap4 = text("cap", "No recompile: your public key is stamped into a prebuilt executor.", S4, 380, 40, SANS_B); rise(cap4, LOCK + 0.5, [S4, 380])
# the sealed strip travels to the executor
SLIDE = LOCK + 1.6
move(STRIP, SLIDE, SLIDE + 1.3, [S3, STRIP_Y], [S4 - 60, STRIP_Y], expo_io)
SFX.append(("swish.wav", SLIDE + 0.35, -10))
fade(cap4, SLIDE + 1.4, 0)

# ── run: the read beam ──
R0 = SLIDE + 1.6
c5 = tline(T4, T4w, T4h, 1, "$ ", WHITE, 24); show(c5, R0 - 0.1)
e5 = type_in(c5, "$ ", "./out/myplayer hello.qtz", R0, 26)
seg_x = lambda k: S4 - 60 + segs[k]["cx"]
BEAM = box("read beam", seg_x(4), 60, 6, 170, CYAN, CYAN, 0, 2); key(BEAM, "op", 0, 0)
step = text("step", "", S4, 380, 40, SANS_B, WHITE)
V1 = e5 + 0.2
show(BEAM, V1); move(BEAM, V1, V1 + 0.35, [S4 - 120, -20], [seg_x(4), 60], expo_out)
doc(step, V1, text="1 · Verify the Ed25519 signature first, before anything is parsed", color=WHITE); show(step, V1)
recolor(segs[4]["b"], "stroke", V1 + 0.35, OK, frm=CYAN); punch(segs[4]["b"], V1 + 0.35, 1.06)
V2 = V1 + 1.9
doc(step, V2, text="2 · Check each entry's hash")
for k, kk in enumerate([1, 2]):
    tk = V2 + 0.2 + k * 0.45
    move(BEAM, tk - 0.35, tk, [seg_x(kk + 2) if k else seg_x(4), 60], [seg_x(kk), 60], expo_io)
    recolor(segs[kk]["b"], "stroke", tk, OK, frm=EDGE); SFX.append((f"clack_{k + 2}.wav", tk, -8))
V3 = V2 + 1.6
doc(step, V3, text="3 · Show what it will do, and wait for Allow")
man = ["This module requests the following permissions:", "  Runs program: scripts/main.tzst"]
for k, s in enumerate(man):
    m = tline(T4, T4w, T4h, 2 + k, s, MUTED if k == 0 else WHITE, 24); show(m, V3 + 0.15 + k * 0.1)
al = tline(T4, T4w, T4h, 4, "Allow? [y/N] ", CYAN, 24); show(al, V3 + 0.4)
ya = type_in(al, "Allow? [y/N] ", "y", V3 + 1.5, 5)
SFX.append(("allow.wav", ya - 0.05, -8))
V4 = ya + 0.25
doc(step, V4, text="4 · Run, only inside the signed permission table")
out = tline(T4, T4w, T4h, 5, "hello   sq 1 = 1   sq 2 = 4   sq 3 = 9", WHITE, 24); show(out, V4 + 0.2)
recolor(segs[3]["b"], "stroke", V4, OK, frm=EDGE)
# rest: a held breath before the tamper
TAMP = V4 + 2.6
# ── tamper ──
doc(step, TAMP, text="Now change one byte.", color=WHITE)
fade(BEAM, TAMP, 0, 0.2)
for k in (1, 2, 3, 4): recolor(segs[k]["b"], "stroke", TAMP, EDGE if k != 4 else CYAN, frm=OK)
for ln in (out, al): fade(ln, TAMP, 25, 0.3)
BYTE = box("byte", seg_x(2), STRIP_Y, 130, 70, NAVY, WHITE, 2, 8)
byt = text("byte t", "0x4f", 0, 10, 32, MONO, WHITE, parent=BYTE)
pop(BYTE, TAMP + 0.4, 60); show(byt, TAMP + 0.4); move(BYTE, TAMP + 0.4, TAMP + 0.8, [seg_x(2), STRIP_Y], [seg_x(2), STRIP_Y - 150], expo_out)
FLIP = TAMP + 1.3
doc(byt, FLIP, text="0x4e", color=CYAN); recolor(BYTE, "stroke", FLIP, CYAN, frm=WHITE); recolor(segs[2]["b"], "stroke", FLIP, RED, frm=EDGE)
punch(BYTE, FLIP, 1.15); SFX.append(("flip.wav", FLIP - 0.05, -6))
HIT = FLIP + 0.9
show(BEAM, HIT - 0.3); move(BEAM, HIT - 0.3, HIT, [S4 - 120, -20], [seg_x(4), 60], expo_io)
recolor(segs[4]["b"], "stroke", HIT, RED, frm=CYAN); recolor(BEAM, "fill", HIT, RED, frm=CYAN); punch(segs[4]["b"], HIT, 1.08)
doc(step, HIT + 0.1, text="error: signature verification failed", color=RED)
err2 = text("err2", "(pak is corrupted or not signed by a trusted key)  —  nothing else runs", S4, 440, 28, MONO, MUTED); rise(err2, HIT + 0.4, [S4, 440])
SFX.append(("error.wav", HIT - 0.19, -4))

# ── end: pull back over the whole machine, then the promise ──
PULL = HIT + 3.1
END_TXT = PULL + 2.2
DUR = END_TXT + 3.6
dark = new("solid", "dark", parent=None, color=NAVY); key(dark, "op", 0, 0); key(dark, "op", END_TXT - 0.4, 0); key(dark, "op", END_TXT + 0.4, 72)
end = []
for k, (s, sz, f_, c_, y_) in enumerate([("It doesn't promise a module is safe.", 58, SANS_B, MUTED, -150),
                                         ("It shows you what it will do, before it runs.", 58, SANS_B, WHITE, -60),
                                         ("QuickTZS", 104, MONO, WHITE, 90), ("github.com/TUNBudi06/tun-compiler", 32, MONO, MUTED, 165)]):
    tt = text("end", s, W / 2, H / 2 + y_, sz, f_, c_, parent=None); rise(tt, END_TXT + [0.1, 0.9, 2.0, 2.5][k], [W / 2, H / 2 + y_], 30)
SFX.append(("seal.wav", END_TXT + 2.0 - 0.3, -8))

# ════════ evidence brackets ════════
BT = [(0.4, S1 - 420, 90, 620, 370), (KEYLAND, kx[0], -60, 430, 160), (12.5, S3, 0, 1360, 210),
      (lb + 0.35, S3, STRIP_Y, 1300, 150), (STAMP, S3 + segs[4]["cx"], STRIP_Y, 250, 150),
      (W4 + 0.7, S4 + 180, -80, 290, 130), (R0, S4 - 60, STRIP_Y, 1300, 150),
      (TAMP + 0.8, seg_x(2), STRIP_Y - 150, 180, 120), (HIT, seg_x(4), STRIP_Y, 250, 150)]
corners = []
for cxs, cys, nm in [(-1, -1, "tl"), (1, -1, "tr"), (1, 1, "br"), (-1, 1, "bl")]:
    L_ = 26
    c = path("bracket " + nm, [[cxs * 0, cys * L_], [0, 0], [-cxs * L_ * 0 + cxs * 0, 0]], CYAN, 4)
    LAYERS[-1]["pts"] = [[0, -cys * L_], [0, 0], [-cxs * L_, 0]]
    corners.append((c, cxs, cys))
for n_, (c, sx_, sy_) in enumerate(corners):
    key(c, "op", 0, 0); key(c, "op", BT[0][0] - F, 0); key(c, "op", BT[0][0], 100)
    prev = None
    for k, (t, x, y, w, h) in enumerate(BT):
        tgt = [x + sx_ * w / 2, y + sy_ * h / 2]
        if prev is None: key(c, "pos", t, tgt)
        else:
            d0 = t - 0.42 + n_ * 0.035          # each corner leaves a little later: they trail
            key(c, "pos", d0 - F, prev); move(c, d0, d0 + 0.42, prev, tgt, expo_io)
        prev = tgt
    recolor(c, "stroke", HIT, RED, frm=CYAN); fade(c, PULL, 0, 0.4)
SFX += [("clack_3.wav", t - 0.02, -14) for (t, *_r) in BT[1:]]

# ════════ the operator camera ════════
# (t, world x, world y, zoom %, ease into this key)
CK = [(0, S1, 0, 100, None), (5.7, S1, 0, 102.5, sine_io),
      (6.6, S2, 0, 100, expo_io), (10.6, S2, 0, 102, sine_io),
      (12.2, S3, -40, 95, sine_io), (13.9, S3, -40, 96, sine_io),
      (14.5, S3 - 200, 20, 104, sine_io), (lb + 0.4, S3 + 80, 80, 102, sine_io),
      (STAMP, S3 + 300, 120, 106, sine_io), (STAMP + 1.2, S3, 40, 98, cubic_out),
      (W4 + 0.6, S4, -60, 100, expo_io), (PUB_IN, S4, -60, 100, sine_io),
      (LOCK, S4 + 80, 40, 104, sine_io), (SLIDE, S4, -20, 100, cubic_out),
      (R0, S4, -40, 93, sine_io), (TAMP, S4, -40, 95, sine_io),
      (FLIP, S4 - 120, 0, 104, sine_io), (HIT + 0.6, S4, -20, 95, sine_io),
      (PULL, S4, -20, 96, sine_io), (PULL + 2.0, (S1 - 700 + S4 + 900) / 2, 40, 24, sine_io), (DUR, (S1 - 700 + S4 + 900) / 2, 40, 23, sine_io)]
SHAKES = [(KEYLAND, 3), (STAMP, 9), (LOCK, 5), (FLIP, 4), (HIT, 7)]
def cam(t):
    for (ta, xa, ya, za, _), (tb, xb, yb, zb, eb) in zip(CK, CK[1:]):
        if t <= tb:
            u = eb((t - ta) / (tb - ta)) if tb > ta else 1
            x, y, z = xa + (xb - xa) * u, ya + (yb - ya) * u, za + (zb - za) * u; break
    else: x, y, z = CK[-1][1], CK[-1][2], CK[-1][3]
    hand = 1.0 if z > 50 else 0.0                     # a slow two-sine float, the operator's hand
    x += hand * (math.sin(t * 0.9) * 5 + math.sin(t * 2.3 + 1) * 2); y += hand * (math.sin(t * 1.1 + 2) * 4 + math.sin(t * 2.7) * 1.5)
    for ts, a in SHAKES:
        if 0 <= t - ts < 0.35:
            d = a * math.exp(-(t - ts) / 0.09); x += d * math.sin(2 * math.pi * 19 * (t - ts)); y += d * 0.7 * math.cos(2 * math.pi * 15 * (t - ts))
    return x, y, z
cam_pos, cam_sc = [], []
for t in frames(0, DUR):
    x, y, z = cam(t); cam_pos.append([round(t, 4), [W / 2 - x * z / 100, H / 2 - y * z / 100]]); cam_sc.append([round(t, 4), [z, z]])

raw = (ROOT / "film/capture/hello.qtz").read_bytes()
HEX = "\n".join(f"{o:08x}  " + " ".join(f"{b:02x}" for b in raw[o:o + 16]).ljust(48) + "  " + "".join(chr(b) if 32 <= b < 127 else "." for b in raw[o:o + 16]) for o in range(0, len(raw), 16))
far_pos = []
for t, p_ in cam_pos:
    x, y, z = cam(t); far_pos.append([t, [W / 2 - x * 0.22, H / 2 - y * 0.22]])
SFX = [("../../../public/audio/bgm/investigation-bed.wav", 0, -13), ("room.wav", 0, -12)] + [("typing.wav", a, -14, b - a) for a, b in typing_spans] + SFX

# ════════ emit ════════
def J(o): return json.dumps(o)
def kl(d): return [[t, d[t]] for t in sorted(d)]
lines = [f"""// generated by scripts/build-qtz-chain.py — edit that, not this
var F = {F};
function K(p, l) {{ for (var i = 0; i < l.length; i++) p.setValueAtTime(l[i][0], l[i][1]); }}
var comp = app.project.items.addComp("QuickTZS chain", {W}, {H}, 1, {DUR:.3f}, {FPS}); comp.motionBlur = true;
var bg = comp.layers.addSolid({NAVY}, "Ground", {W}, {H}, 1);
var gr = bg.property("ADBE Effect Parade").addProperty("Gradient Ramp"); gr.property("Start of Ramp").setValue([{W / 2}, {H / 2 - 200}]);
gr.property("Start Color").setValue({J(hx("#141c26"))}); gr.property("End of Ramp").setValue([{W / 2}, {H + 300}]); gr.property("End Color").setValue({J(hx("#090d13"))}); gr.property("Ramp Shape").setValue(2);
var cam = comp.layers.addShape(); cam.name = "Cam"; K(cam.transform.position, {J(cam_pos)}); K(cam.transform.scale, {J(cam_sc)});
var far = comp.layers.addShape(); far.name = "Far"; K(far.transform.position, {J(far_pos)});
for (var hw = 0; hw < 3; hw++) {{ var hx = comp.layers.addText({J(HEX)}); hx.name = "hex wall " + hw; hx.parent = far;
  var td = hx.property("ADBE Text Properties").property("ADBE Text Document"); var d = td.value; d.font = "Noto Sans Mono"; d.fontSize = 30; d.fillColor = {J(DIM)}; d.applyStroke = false; td.setValue(d);
  hx.transform.position.setValue([-1300 + hw * 1500, -420]); hx.transform.opacity.setValue(42);
  var hb = hx.property("ADBE Effect Parade").addProperty("Gaussian Blur"); hb.property("Blurriness").setValue(5); }}
var kl_ = comp.layers.addShape(); kl_.name = "Key light"; var kg = grp(kl_); kg.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([1500, 1100]);
kg.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue([1, 0.93, 0.85]); kl_.transform.position.setValue([380, 160]);
var klb = kl_.property("ADBE Effect Parade").addProperty("Gaussian Blur"); klb.property("Blurriness").setValue(320);
K(kl_.transform.opacity, {J([[round(t, 3), 7 + 3 * math.sin(t * 2 * math.pi / 6)] for t in [k * 0.5 for k in range(int(DUR * 2) + 1)]])});
var grid = comp.layers.addSolid({CYAN}, "Grid", 9000, 2400, 1); grid.parent = cam; grid.transform.position.setValue([3000, 0]); grid.transform.opacity.setValue(0);
var gd = grid.property("ADBE Effect Parade").addProperty("Grid"); gd.property("Width").setValue(80); gd.property("Height").setValue(80); gd.property("Border").setValue(1.2);
function grp(l) {{ return l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"); }}
function g1(l) {{ return l.property("ADBE Root Vectors Group").property(1).property("ADBE Vectors Group"); }}
var Lmap = {{ cam: cam }};
function par(l, p) {{ if (p) l.parent = Lmap[p]; }}
"""]
for L in LAYERS:
    i, nm, p = L["id"], J(L["name"]), J(L["parent"]) if L["parent"] else "null"
    if L["kind"] == "box":
        lines.append(f'var {i} = comp.layers.addShape(); {i}.name = {nm}; par({i}, {p}); var g = grp({i}); var rc = g.addProperty("ADBE Vector Shape - Rect"); rc.property("ADBE Vector Rect Size").setValue([{L["w"]}, {L["h"]}]); rc.property("ADBE Vector Rect Roundness").setValue({L["r"]}); g.addProperty("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color").setValue({J(L["fill"])}); var st = g.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue({J(L["stroke"])}); st.property("ADBE Vector Stroke Width").setValue({L["sw"]}); {i}.transform.position.setValue([{L["x"]}, {L["y"]}]);')
    elif L["kind"] == "holder":
        lines.append(f'var {i} = comp.layers.addShape(); {i}.name = {nm}; par({i}, {p}); {i}.transform.position.setValue([{L["x"]}, {L["y"]}]);')
    elif L["kind"] == "path":
        lines.append(f'var {i} = comp.layers.addShape(); {i}.name = {nm}; par({i}, {p}); var g = grp({i}); var sh = new Shape(); sh.vertices = {J(L["pts"])}; sh.closed = false; g.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape").setValue(sh); var st = g.addProperty("ADBE Vector Graphic - Stroke"); st.property("ADBE Vector Stroke Color").setValue({J(L["color"])}); st.property("ADBE Vector Stroke Width").setValue({L["sw"]}); st.property("ADBE Vector Stroke Line Cap").setValue(2); var tr = g.addProperty("ADBE Vector Filter - Trim"); tr.property("ADBE Vector Trim End").setValue(100);')
    elif L["kind"] == "solid":
        lines.append(f'var {i} = comp.layers.addSolid({J(L["color"])}, {nm}, {W}, {H}, 1);')
    elif L["kind"] == "text":
        lines.append(f'var {i} = comp.layers.addText({J(L["s"] or " ")}); {i}.name = {nm}; par({i}, {p}); {i}.transform.position.setValue([{L["x"]}, {L["y"]}]);')
        docs = [[t, d["text"] or " ", d["color"]] for t, d in sorted(DOCS[i].items())]
        lines.append(f'(function(){{ var td = {i}.property("ADBE Text Properties").property("ADBE Text Document"); var D = {J(docs)}; for (var k = 0; k < D.length; k++) {{ var d = td.value; d.text = D[k][1]; d.font = {J(L["font"])}; d.fontSize = {L["size"]}; d.fillColor = D[k][2]; d.applyStroke = false; d.justification = [ParagraphJustification.LEFT_JUSTIFY, ParagraphJustification.CENTER_JUSTIFY][{L["just"]}]; if (D.length == 1) td.setValue(d); else td.setValueAtTime(D[k][0], d); }} }})();')
    lines.append(f'Lmap["{i}"] = {i};')
    ks = KEYS[i]
    if "pos" in ks: lines.append(f'K({i}.transform.position, {J(kl(ks["pos"]))});')
    if "scale" in ks: lines.append(f'K({i}.transform.scale, {J(kl(ks["scale"]))});')
    if "op" in ks: lines.append(f'K({i}.transform.opacity, {J(kl(ks["op"]))});')
    if "fill" in ks: lines.append(f'K(g1({i}).property("ADBE Vector Graphic - Fill").property("ADBE Vector Fill Color"), {J(kl(ks["fill"]))});')
    if "stroke" in ks: lines.append(f'K(g1({i}).property("ADBE Vector Graphic - Stroke").property("ADBE Vector Stroke Color"), {J(kl(ks["stroke"]))});')
    if "trim" in ks: lines.append(f'K(g1({i}).property("ADBE Vector Filter - Trim").property("ADBE Vector Trim End"), {J(kl(ks["trim"]))});')
lines.append(f"""
var fin = comp.layers.addSolid([1, 1, 1], "Finish", {W}, {H}, 1); fin.adjustmentLayer = true;
var gl = fin.property("ADBE Effect Parade").addProperty("Glow"); gl.property("Glow Threshold").setValue(68); gl.property("Glow Radius").setValue(26); gl.property("Glow Intensity").setValue(0.4);
var vg = fin.property("ADBE Effect Parade").addProperty("Vignette"); vg.property("Amount").setValue(55);
var ag = fin.property("ADBE Effect Parade").addProperty("Add Grain"); ag.property("Viewing Mode").setValue(3); ag.property("Tweaking").property("Intensity").setValue(0.2);
function sfx(file, start, db, len) {{ var l = comp.layers.add(app.project.importFile(new ImportOptions(new File({J(str(OUT / 'sfx'))} + "/" + file))));
  l.startTime = start; if (len) l.outPoint = start + len; l.property("ADBE Audio Group").property("ADBE Audio Levels").setValue([db, db]); }}
""")
lines += [f'sfx({J(x[0])}, {max(0, x[1]):.3f}, {x[2]}{", " + str(round(x[3], 3)) if len(x) > 3 else ""});' for x in SFX]
lines.append('writeLn("built " + comp.numLayers + " layers, " + comp.duration + " s");')
(OUT / "chain.jsx").write_text("\n".join(lines))
print(f"wrote {OUT/'chain.jsx'}: {len(LAYERS)} layers, {DUR:.1f} s; stamp {STAMP:.2f}, lock {LOCK:.2f}, run {R0:.2f}, tamper {TAMP:.2f}, pull {PULL:.2f}")
