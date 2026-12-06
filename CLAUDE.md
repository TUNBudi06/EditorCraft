# craftEditor

A workspace for making videos with **EffectCraft** (After Effects-class compositor) and **FilmCraft** (Premiere
Pro-class editor), both ArtCraft flatpaks driven by their CLIs and MCP servers. Remotion lives in `../my-video`;
this folder is for the Craft apps.

## The split

- **EffectCraft** builds shots: logos, explainers, motion graphics, effects passes (`.ecproj`). Skill: `effectcraft`.
- **FilmCraft** makes the cut: assemble clips, trims, transitions, captions, colour, mix, final export (`.fcproj`).
  Skill: `filmcraft`.
- Typical film: build shots in EffectCraft (scripted, see `examples/`) → render → assemble and finish in FilmCraft →
  export with NVENC.

## Machine facts (verified; details in the two skills)

- `effectcraft-cli` (`~/.local/bin`) adds `--gpu` itself: headless EffectCraft renders on the CPU otherwise
  (~19x slower). Its H.264 encoder is software only. `EFFECTCRAFT_CPU=1` forces CPU.
- FilmCraft renders on the GPU by default; **hardware encoding is off by default**: export with
  `--settings '{"hardwareEncoding":"auto"}'` (NVENC, ~2x faster).
- EffectCraft's flatpak sees only `~/Dokumen`, `~/Gambar`, `~/Video` (never `/tmp`): keep projects here, absolute
  paths. FilmCraft's sees all of home.
- Fonts: variable-font weights need spaced names (`"Noto Sans Medium"`, `"Playfair Display SemiBold"`); website
  `.woff2` must be converted to `.ttf` into `~/.local/share/fonts`. Installed: Inter, JetBrains Mono, Noto Sans/Mono,
  Playfair Display, Montserrat, Argentum Sans.
- Sound effects: `earshot make "..."` (CPU, no downloads); skills `earshot`, `real-sound`, `real-sfx`.
- MCP servers for both apps are in `.mcp.json` (EffectCraft may write only inside this folder).

## Layout

| path | what |
|---|---|
| `projects/<name>/` | one folder per film: its `.ecproj` / `.fcproj`, `sfx/`, captures, look frames |
| `out/` | finished renders (git-ignored) |
| `examples/` | worked EffectCraft builds from `../my-video` (generators that write AE-style JSX): `build-tzs-logo.py` (logo sting), `build-ms-trailer.py` and `build-ms-web-trailer.py` (trailers; the second from real website captures via `capture.mjs` / `parts.mjs`), `build-qtz-explainer.py` and `build-qtz-chain.py` (explainers; the chain one is the best pattern: every keyframe computed in python and written once, operator camera, carry between beats), `build-cars-ec.py` (finishing pass over Remotion renders). Their paths point at `../my-video`; copy one into a project and change the paths. |
| `scripts/craft-reference.py` | regenerates the skills' full command / MCP / effect references from the apps after an update |

## Skills here

- Apps: `effectcraft`, `filmcraft` (each with `references/commands.md`, `mcp-tools.md`, `effects.md`).
- Direction and craft: `motionmaxxing` (idea, beats, gates: `look.py` on any render), `onetake` (one idea that
  carries every beat, an operator camera, rhythm), `video-shotcraft` (shot recipes, sound design), `animation-principles`,
  `motion-art-direction`, `shot-composition`, `beat-sync-editing`, `color-motion`, `style-sampling`, `reverse-any-video`.
- Formats: `explainer-video`, `short-form-video`, `logo-animation`, `lower-thirds`, `caption-animation`,
  `diagram-animation`, `isometric-animation`, `motion-background`, `countdown-video`, `whiteboard-animation`.
- AE knowledge (EffectCraft speaks AE-style JSX and expressions): `after-effects`.
- Sound: `earshot`, `real-sound`, `real-sfx`. Media: `ffmpeg-skill`, `media-use`.

Some of these skills were written for HTML or Remotion pipelines (onetake, video-shotcraft, motionmaxxing's
runtime): use their judgment, rules and references; build in the Craft apps.

## Before calling a film done

Look at frames at the moments that matter, run `python3 .claude/skills/motionmaxxing/scripts/look.py <film.mp4>
--out <dir> --expect <s> --expect-audio`, check loudness (`ffmpeg -af ebur128`), and say what was and was not
checked.
