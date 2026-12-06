---
name: effectcraft
description: Drive EffectCraft, the After Effects-class compositor installed here (flatpak ai.storyteller.effectcraft, CLI `effectcraft-cli`, MCP server `effectcraft`), to build and finish motion graphics headlessly - compositions, text/solid/shape layers, keyframes and expressions, 308 effects (Glow, Lens Flare, Camera Lens Blur, Directional/Radial Blur, Add Grain, Curves, Color Grading, Rainfall, Particle Emitter, Light Rays, Turbulent Displace, transitions...), AE-style JSX scripting, .aep/Lottie/Premiere imports, frame previews and H.264/HEVC/ProRes/WebM/PNG-sequence renders. Use whenever the user mentions EffectCraft, an .ecproj file, wants After Effects-style effects or compositing without After Effects, wants to post-process / finish / grade / add glow, grain, flares or particles to a rendered video (e.g. a Remotion or HyperFrames render), import an .aep, or render a comp from the command line.
---

# EffectCraft: an After Effects-class compositor you drive by command

EffectCraft 0.26 runs headless. Everything the app can do is an **engine command** (766 of them, ids like
`comp.new`, `layer.newText`, `effect.apply`, `file.import`), and the MCP tools and the CLI are two doors into the
same commands. Times are **seconds**. Edits are undoable.

**Full references (generated from the app; re-run `python3 scripts/craft-reference.py effectcraft` after an update):**
- `references/commands.md`: all 766 engine commands with label, menu path, shortcut and params.
- `references/mcp-tools.md`: every MCP tool with its schema, plus the server's own instructions.
- `references/effects.md`: all 308 effects by category with their param ids and defaults.

For editing (cutting, assembling, crossfades, captions, mixing, NVENC export) use the **filmcraft** skill: EffectCraft
builds the shots and effects, FilmCraft makes the final cut. EffectCraft's own render has no hardware encoder.

## Two ways in

| | MCP server `effectcraft` (in `.mcp.json`) | CLI `effectcraft-cli` |
|---|---|---|
| Best for | interactive building: inspect, set, keyframe, look | one-shot batches, renders, scripts in Bash |
| State | one headless session; `open_project` first, `save_project` at the end (`--autosave` keeps unsaved work) | each call starts fresh: pass `--project F.ecproj` and `--save` / `--save-as F` |
| Looking | `render_preview` returns the PNG inline | `render-frame --out F.png`, then Read it |

The MCP server is started as `effectcraft-cli mcp --gpu --autosave --automation-write-root <this project>`: it may write
only inside this project.

## Rules learned the hard way (verified in this project)

0. **Always pass `--gpu`.** Headless EffectCraft renders on the CPU unless started with `--gpu`, even though the
   project is set to GPU Acceleration (`render.backend` reports `why: "headless: renders on the CPU unless started
   with --gpu"`). Measured on the Car's Outside comp (1080×1920, ~10 effects): CPU 6.0 s/frame, GPU (RTX 2050,
   Vulkan) 0.32 s/frame, 18.6× faster, pixel-identical (`bench --gpu`: gpu≠cpu 0.000%). Without it a 60 s render
   takes ~3 h. Check with `effectcraft-cli --gpu exec render.backend --json` (`active: "gpu"`).
   On this machine the launcher `~/.local/bin/effectcraft-cli` adds `--gpu` itself (set `EFFECTCRAFT_CPU=1` for a
   CPU run; the original launcher is `effectcraft-cli.bak`). The desktop app needs nothing: with the project's
   default "GPU Acceleration" it renders on the RTX 2050 (checked live over `--control`).
1. **The flatpak sees only `~/Dokumen` (xdg-documents), `~/Gambar`, `~/Video`.** Its `/tmp` is private, so the
   scratchpad and `/tmp` paths fail with "No such file or directory". Keep projects, footage and outputs under the
   project, e.g. `film/effectcraft/`. Always pass **absolute paths**.
2. **In MCP, give comps by numeric id or name, never `"-"`** (`no composition "-"`). Get ids from `get_project`
   or `open_project`'s answer. The CLI accepts `-` for the active comp.
3. **Effect parameter paths are nested and are not the UI names.** Add Grain's amount is `tweaking/intensity`,
   Glow's is `intensity`. Before setting values, read the ids: `list_effects {filter: "Add Grain"}` (or CLI
   `effectcraft-cli exec effect.list --empty --params '{"filter":"Add Grain"}' --json`), or apply the effect first
   and use the `path`s `add_effect` returns (`effects/#2/tweaking/intensity`). A wrong path rolls the whole call
   back: nothing half-applied.
4. **`effects/#N` counts effects on that layer from 1, in stack order.** A second effect is `#2`.
5. Layers: an id, `"#n"` (1-based index from the top) or the layer name. Prefer `"#n"` or names; bare numbers can
   be read as ids.
6. Find a command's exact params before guessing: `describe_command {id}` / `command_list {filter}`, or CLI
   `effectcraft-cli commands --filter TEXT`. Popup values are zero-based in commands (one-based in JSX).

## Scripting gotchas (found building the TUNZEROSIX logo, the MenikahSalafi trailers and the QuickTZS explainer)

7. **Keys snap to whole frames.** A "just before" key at `t - 0.01` lands on the same frame as the key at `t`
   and replaces it. Put pre-keys a full frame earlier (`t - 1/fps`).
8. **Variable-font weights need spaced names:** `"Playfair Display SemiBold"`, `"Argentum Sans SemiBold"` work;
   `"PlayfairDisplay-SemiBold"` silently falls back to a sans. Static bundled fonts accept PostScript names
   (`"Inter-Bold"`, `"JetBrainsMono-Regular"`). Check by rendering a frame, not by reading `td.value.font`.
   A `.woff2` from a website is not picked up: convert to `.ttf` (fontTools) into `~/.local/share/fonts`, then
   `text.fonts {rescan: true}`.
9. **A text animator alone leaves a ghost** of the words before their reveal: also key the layer's opacity to 0
   until the reveal starts.
10. **Keyframe order matters for read-then-write helpers.** A helper that reads `valueAtTime` (an exit, a colour
    change) must run after every other key on that property, or it freezes an early value. Write exits last.
    Changing a text's colour after swapping its text re-saves the old text: set text and colour in one key.
11. **3D layers under a 2D parent are misplaced.** Keep a 2D camera rig 2D (fake tilt with scale) or parent 3D
    layers to a 3D null.
12. **A camera rig that scales** must scale about the screen centre: position = `W/2 - x * scale/100`.

## Typical flows

**Build from scratch (MCP)**

```
open_project {new: true}
execute_command comp.new {name: "Main", width: 1080, height: 1920, frameRate: 30, duration: 10}
execute_command layer.newText {...}            -> returns the layer id
set_property / add_keyframe {comp, layer, path: "transform/position", keys: [{time, value}, ...]}
add_effect {comp, layer, effect: "Glow", values: {"intensity": 1.5}}
render_preview {comp, times: [1, 4, 8], max_side: 640}   -> look before going on
save_project {path: "<project>/film/effectcraft/main.ecproj"}
```

Use `batch {steps}` (one undo step; later steps can use earlier results as `"$N"` / `"$N.key"`) when several
commands belong together. `run_script {code}` takes After Effects-style JavaScript (`app.project`,
`items.addComp`, `comp.layers.addText`, property expressions) when a loop is easier than single commands.

**Finish a Remotion / HyperFrames render (CLI, verified)**

```bash
P=$PWD/film/effectcraft; mkdir -p $P
effectcraft-cli run --empty \
  file.import '{"paths":["'$PWD'/out/video.mp4"],"newComp":true}' \
  effect.apply '{"effect":"Glow","layers":[1]}' \
  --save-as $P/finish.ecproj
effectcraft-cli render-frame --gpu --project $P/finish.ecproj --time 10 --max-side 640 --out $P/check.png   # then Read it
effectcraft-cli render --gpu --project $P/finish.ecproj --out $P/finished.mp4 --format h264 --audio auto
```

`file.import` with `newComp: true` makes a comp the footage's size and length, footage on layer 1, audio kept.
Speed seen here: a 1080×1920 frame with Glow in ~0.5 s; H.264 export ~34 frames/s at half resolution.
Add `--resolution half --start S --end S` for a quick draft of one part.

**Edit with properties from the CLI**

```bash
effectcraft-cli props <comp> <layer> --flat --project F.ecproj          # every property path
effectcraft-cli set   <comp> <layer> effects/#1/intensity 2 --time 3 --project F.ecproj --save
effectcraft-cli script --project F.ecproj --eval 'app.project.activeItem.numLayers'
```

## Effects worth knowing (ids from `effect.list`)

| Look | Effects |
|---|---|
| Light | `ec.stylize.glow` Glow, `ec.generate.lensflare` Lens Flare, `ec.generate.cclightrays` Light Rays, `ec.generate.cclightsweep` Light Sweep, `ec.generate.cclightburst` Radial Light Burst |
| Lens and motion | `ec.blur.cameralens` Camera Lens Blur, `ec.blur.directional` Directional Blur, `ec.blur.radial` Radial Blur, `ec.blur.ccvector` Vector Blur, `ec.distort.cclens` Lens Distortion |
| Film texture | `ec.noise.addgrain` Add Grain, `ec.noise.matchgrain` Match Grain, `ec.noise.fractal` Fractal Noise, `ec.noise.dustscratches` |
| Grade | `ec.color.lumetri` Color Grading, `ec.color.curves` Curves, `ec.color.shadowhighlight` Shadow/Highlight |
| Weather and particles | `ec.sim.ccrainfall` Rainfall, `ec.sim.ccparticleworld` Particle Emitter 3D, `ec.sim.particleplayground` |
| Warp | `ec.distort.turbulentdisplace` Turbulent Displace, `ec.distort.displacementmap`, `ec.distort.ripple` |

There are 308 in 21 categories (also Keying, Matte, Time, Transition, Perspective, 3D Channel, Audio). Effects can
be given by id or by After Effects name. WebAssembly plug-ins load with `effect.plugins.load`.

## Imports and exports

- Import: video, stills, image sequences (`sequence: true`), Photoshop/PDF/Illustrator (`importAs`), Lottie
  (`file.importLottie`), After Effects projects (`file.importAep {path, dryRun: true}` first to see what would
  be lost), Premiere / FCPXML / OTIO / EDL timelines (`file.importTimeline`), other `.ecproj` (`file.importProject`).
- Render formats: `h264 hevc av1 prores webm png jpeg tiff exr tga gif wav aiff`; `--channels rgba` with
  `prores`, `png` or `webm` for alpha. `--queue` renders the project's render queue.
- `render`/`render-frame --template T.ectemplate --values V.json` renders one template instance (data-driven
  versions).

## Before you call it done

Render frames at the moments that matter (`render_preview {times: [...]}` or `render-frame`) and look at them.
After a full render, check the file: `ffprobe` for duration and streams, and for motion films the motionmaxxing
`look.py` gates. Say what you checked; a render you did not look at is not finished.

## Live app (optional)

When the user has the app open with `--control <port>`, start the MCP server with `--bridge <port>`: the screenshot
and `ui_*` tools then show and operate the live window instead of a headless session.
