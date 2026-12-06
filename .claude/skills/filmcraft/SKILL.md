---
name: filmcraft
description: Drive FilmCraft, the Premiere Pro-class video editor installed here (flatpak ai.storyteller.filmcraft, CLI `filmcraft-cli`, MCP server `filmcraft`), to edit video headlessly - projects and bins, importing footage/audio/stills, sequences of any size and frame rate, placing and trimming clips on V/A tracks, razor/ripple/roll/slip edits, speed and reverse, video and audio transitions, 304 effects and transitions with keyframes, Lumetri colour and LUTs, captions and transcripts, the audio mixer and Essential Sound, multicam, graphics/titles templates, markers, and exports to H.264/HEVC/ProRes/DNxHR/PNG/GIF/WAV with GPU rendering and NVENC hardware encoding. Use whenever the user mentions FilmCraft or a .fcproj, wants to cut/assemble/trim/sequence clips, join videos, add an intro/outro, crossfade, retime, caption, grade, mix or export footage, or wants Premiere-style editing without Premiere; also for the final cut of videos made in Remotion or EffectCraft.
---

# FilmCraft: a Premiere Pro-class editor you drive by command

FilmCraft 0.21 runs headless or as a live app. Every edit is an **engine command** (748 of them: `file.*`,
`timeline.*`, `clip.*`, `sequence.*`, `trim.*`, `effects.*`, `captions.*`, `mixer.*`, `export.*` ...). The CLI and the
MCP server are two doors into the same commands. Companion of EffectCraft (compositor): cut and finish in FilmCraft,
build motion graphics in EffectCraft or Remotion, drop their renders in here.

**Full references (generated from the app; re-run `python3 scripts/craft-reference.py filmcraft` after an update):**
- `references/commands.md`: every command with label, menu path, shortcut and params.
- `references/mcp-tools.md`: every MCP tool with its schema.
- `references/effects.md`: all 304 effects and transitions with their param ids and defaults
  (131 video, 112 video transitions, 58 audio, 3 audio transitions).

## Two ways in

| | MCP server `filmcraft` (in `.mcp.json`) | CLI `filmcraft-cli` |
|---|---|---|
| Best for | interactive editing: inspect, run commands, look | scripted cuts, exports in Bash |
| State | one headless session (or the live app with `--bridge`) | each call starts fresh: `--project p.fcproj` loads it; save with `file.save` |
| Batch | `command_batch {steps}` | `run script.jsonl` (one `{"id","params"}` per line, one process, state kept) |
| Look | `render_preview {seconds}` returns a PNG | `render --seconds S --out f.png` |

MCP tools: `command_list`, `command_run`, `command_batch`, `doc_inspect`, `project_inspect`, `sequence_inspect`,
`media_import`, `render_frame`, `render_preview`, and in bridge mode the live-app tools `ui_elements`, `ui_click`,
`ui_drag`, `ui_key`, `ui_type`, `ui_inspect`, `ui_screenshot`, `ui_control`.

## Rules learned on this machine (verified)

1. **Export with NVENC**: hardware encoding is OFF by default. Add `--settings '{"hardwareEncoding":"auto"}'`
   (or `"hardwareEncoding":"auto"` inside `file.exportMedia` settings). Measured on a 1080×1920 cut, 10 s:
   software encode 41 fps, **NVENC 88 fps** (the report then says `"encoder":"NVENC"`). GPU rendering is already
   `auto` by default (`--gpu-rendering off` drops to 30 fps).
2. **Time is ticks**: 254 016 000 000 per second. Most commands also take `seconds`, `frame` or `timecode`; prefer
   `seconds` in scripts. `sequence_inspect` reports start/duration in ticks and frames.
3. **IDs come back from results.** `file.import` returns `{"items":[1,2]}`; `file.newSequence` returns
   `{"sequence":9}`; `timeline.place` returns `{"clips":[11,12,14,15],"placed":[[11,12],[14,15]]}`, each pair
   being one item's video clip and its linked audio clip. Use those ids for transitions/effects. A `run` script
   cannot reference earlier results, so split work into steps (`run` → read ids → next `run`), or use MCP.
4. **The flatpak sees the whole home folder** (`filesystems=home`), unlike EffectCraft. Absolute paths are still
   safest.
5. **A CLI call is stateless:** always `--project p.fcproj`, and end scripts with `{"id":"file.save"}`.
6. `run` waits for `file.exportMedia` before the next line unless the params say `"wait": false`.

## Verified flow: assemble, crossfade, export

```bash
P=$PWD/film/filmcraft/cut.fcproj
# 1 · project + media
filmcraft-cli run - <<EOF
{"id":"file.newProject","params":{"name":"Cut"}}
{"id":"file.import","params":{"paths":["$PWD/out/cars-outside-1min.mp4","$PWD/out/tzs-logo-vertical.mp4"]}}
{"id":"file.saveAs","params":{"path":"$P"}}
EOF
# 2 · a vertical sequence, both clips back to back on V1 (their audio goes to A1)
filmcraft-cli --project $P run - <<EOF
{"id":"file.newSequence","params":{"name":"Cut","width":1080,"height":1920,"fps":30}}
{"id":"timeline.place","params":{"items":[1,2],"track":"V1","seconds":0}}
{"id":"file.save","params":{}}
EOF
# 3 · crossfade into the second clip (ids from step 2's result), picture and sound
filmcraft-cli --project $P run - <<EOF
{"id":"sequence.applyVideoTransition","params":{"clip":14,"effect":"cross_dissolve","frames":15,"edge":"in","align":"center"}}
{"id":"sequence.applyAudioTransition","params":{"clip":15,"effect":"constant_power","frames":15,"edge":"in","align":"center"}}
{"id":"file.save","params":{}}
EOF
# 4 · look, then export on the GPU with NVENC
filmcraft-cli --project $P render --seconds 59.8 --out check.png
filmcraft-cli --project $P export out/cut.mp4 --format h264 --settings '{"hardwareEncoding":"auto"}'
```

Result here: 66.2 s, 1080×1920, H.264 + AAC. `export` prints a JSON report (`encoder`, `render_fps`, `seconds`,
`warnings`, `offlineMedia`) and exits 1 when media is offline unless `--allow-offline`.

## Common commands (full list in references/commands.md)

| Job | Command |
|---|---|
| New project / open / save | `file.newProject {name}` · `file.open {path}` · `file.save` · `file.saveAs {path}` |
| Import | `file.import {paths, bin?, imageSequence?}`; generated media: `file.newColorMatte`, `file.newBlackVideo`, `file.newAdjustmentLayer` |
| Sequence | `file.newSequence {name, width, height, fps, ...}` · `file.newSequenceFromClip {items}` · `sequence.addTracks` |
| Put clips down | `timeline.place {item\|items, track, seconds, insert}` · `source.open` + `source.insert` / `source.overwrite` (three-point editing) |
| Cut and trim | `timeline.razor {time\|seconds, track?}` · the `trim.*` and `edit.*` namespaces (ripple, roll, slip, slide, lift, extract) |
| Speed | `clip.speedDuration {clips, speed %, reverse, ripple, maintainPitch, interpolation: frameSampling\|frameBlending\|opticalFlow}` |
| Transitions | `sequence.applyVideoTransition {clip, effect, frames, edge, align}` · `sequence.applyAudioTransition` · `sequence.setTransition` |
| Effects | `effects.list {kind, detail}` · `effects.apply {clips, effect}` · `effects.setParam {clip, effect, param, value}` · `effects.addKeyframe` / `effects.setKeyframe` |
| Colour | `lumetri.*` · `lut.import` / `lut.list` |
| Captions / transcript | `captions.*` · `transcript.*` · `captions.import {path}` |
| Audio | `mixer.*` · `essentialSound.*` · `audio.*` |
| Titles | `graphics.template.list {query}` and the `graphics.*` namespace |
| Export | CLI `export <out> [--format] [--range entire\|inOut\|workArea \| --start S --end S] [--scale] [--settings json]` · `export --list-presets` · `file.exportMedia` |

## Before you call it done

Render frames at the cuts and transitions (`render --seconds`, or `render_preview`) and look at them. After the
export, read its report (`encoder` should be `NVENC` when asked, `warnings` empty) and check the file with
`ffprobe` (duration, size, audio stream). Say what you checked.
