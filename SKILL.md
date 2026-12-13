---
name: cinematic-blockout
description: Build a grey-clay Blender blockout (previz) of a cinematic shot - set, camera path, one moving figure and timed events - and render it to MP4, so it can be used as a video reference for AI video models such as HappyWan, Seedance, Kling or Veo. Also writes the matching video prompt. Use when the user wants to plan or control camera movement for an AI video, asks for a "blockout", "previz", "grey box" or "3D layout in Blender", or wants a one-take shot that the video model should follow exactly.
---

# Cinematic blockout for AI video

You build a simple grey 3D scene in Blender with code, move a camera through it like a film crew would, and
render it. The user uploads the MP4 to their video model as a reference video; the model keeps the layout,
camera path and timing and "dresses" the grey shapes as a finished, photoreal scene.

The user describes the shot in plain words. You do the 3D work. Keep your messages to the user short and visual:
show them the contact sheet before the full render.

## What you deliver
1. `blockout.mp4` - 1280x720, 24 fps, grey clay (Blender Workbench), usually 8-15 s.
2. `sheet.png` - 12 preview frames in one image (show it to the user).
3. The event timeline in seconds (printed by the scene script).
4. A ready prompt for the video model, written from that timeline (see "Prompt" below).

## Setup (once)
- Find Blender 4.2 or newer:
  - macOS: `/Applications/Blender.app/Contents/MacOS/Blender`
  - Windows: `"C:\Program Files\Blender Foundation\Blender <version>\blender.exe"`
  - Linux: `blender`
- If it is missing, ask the user before installing it. It is free from blender.org (macOS: drag to Applications;
  Windows: `winget install BlenderFoundation.Blender`; Linux: the distro package or the blender.org tarball).
- Nothing else is needed: the library uses only what ships inside Blender (bpy, mathutils, numpy, built-in FFmpeg).

## Workflow
1. **Pin the shot in one sentence**: who, where, what happens, how it ends. Example: "A pilot sprints down a
   spaceship corridor to the hangar, but the last ship takes off without her."
2. **Plan beats on a timeline** (write them down before coding): a set piece every 2-3 s (door, window, turn,
   reveal), the payoff near the end, then a 2-3 s hold so the payoff can play.
3. **Write the scene script** in the user's project folder by copying `examples/spaceship_corridor.py` and
   changing the set and the beats. **Set `LIB` at the top to the absolute path of this skill's `lib` folder**
   (or export `BLOCKOUT_LIB`), otherwise the copy can't import the helpers. Helpers in `lib/blockout.py`:
   - set: `box`, `cyl`, `sphere(smooth=True)`, `grey`, `group`, `mannequin` (has a face block = where it looks);
   - motion: `Path` (2D route with rounded corners), `ease_move` (move then hold), `first_frame`,
     `animate_camera_on_path(z=, tilt=, back=, hits=)`, `lead_figure`, `animate_figure_on_path(z=)`,
     `jump_arc` (jumps/drops), `ramp` (per-frame curves: crane up, tilt down), `slide` (doors, hatches);
   - output: `setup_workbench`, `render_stills`, `render_mp4`, `save_blend`, `print_plan`, `report`.
   Put every camera move into one `animate_camera_on_path` call (z/tilt/back lists); re-keying the camera
   afterwards wipes the shake.
4. **Dry run** with `--mode plan` (positions every 0.5 s, no render) if framing is unclear.
5. **Preview** with `--mode still` (12 frames + `sheet.png`) or `--mode still --frames 96,100,104` for one
   moment (a jump, a door). Open the PNGs and look at them yourself. Check: nothing blocks the camera, nothing
   clips, the figure stays in frame and never pops in or out, every beat is visible. Iterate until it reads.
6. **Render** with `--mode anim` (about 15-60 s on a laptop). It also saves `blockout.blend`: offer the user to
   open it in Blender (Space plays the animation, Numpad 0 shows the camera view) to see or tweak the shot. To check the final motion without ffmpeg, render
   a few more stills with `--frames`.
7. **Write the prompt** (below) from the printed TIMELINE. Every time in it must be computed by the script
   (`first_frame(...) / FPS`, the frames you gave `slide`, ...), never typed from a guess.

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender      # or the path for your OS
"$BLENDER" -b --factory-startup -P my_scene.py -- --mode still --out out/
"$BLENDER" -b --factory-startup -P my_scene.py -- --mode anim  --out out/
```

## Rules that make the video model follow the blockout
These come from real tests with HappyWan; keep them unless the user asks otherwise.
- **One continuous take.** One camera, no cuts. Cuts belong in the prompt, not in the blockout.
- **One moving figure.** Several figures that split up, leave or appear confused the model: it added an extra
  person and reversed directions. One figure, visible the whole time (or leaving the frame naturally), works.
- **No pop-ins.** Never hide or show objects in view. Things enter from off-screen or are there from the start.
- **Keep it tight.** A 16 s walk down an empty corridor felt monotonous; 12 s with a beat every 2-3 s worked.
- **Real scale.** Metres, eye height ~1.6 m, running 3-4 m/s, corridor ~3 m wide, door ~2.4 m high.
- **Lens.** 22-28 mm for chases and interiors, 35-50 mm for calm or product shots.
- **Smooth turns.** `Path` rounds corners (radius 2 m or more); the camera looks ~2 m ahead.
- **Shake only on impacts.** `hits=(...)` in seconds; a constant shake reads as noise.
- **Readable shapes.** 3-5 greys: dark for floors and machines, mid for walls, light for frames and figures,
  near-white "glow" for lamps, windows and screens. A near-black world reads as space or night.
- **Make drops and gaps readable.** From a follow camera a gap between same-height roofs is invisible. Lower
  the far side, use dark vertical walls, and tilt the camera down over the gap (`tilt=ramp(...)`).
- **Skies.** For day or sunset set `setup_workbench(world=(0.22,)*3)`-ish (linear, unlit); a sun or lamp must
  be a smooth `sphere` with grey 1.0 or it renders darker than the sky. Camera `clip_end` is 2000 m.
- **Leave detail to the model.** No small text, logos or hands in the blockout; the model draws those.

## Prompt (HappyWan; similar for Seedance and Kling)
Use **References** mode with the MP4 as the reference video (not Edit: Edit keeps the grey look). Structure:

```
A photoreal <genre> film shot in one continuous take, no cuts. Follow the camera path, speed, shake and timing
of @VIDEO exactly, and keep its layout and its one moving figure: <list the set pieces in order>. @VIDEO is only
a grey blockout: turn every grey surface into <the finished place>, and the one grey figure into <the person>.
<2-3 sentences of materials, light and atmosphere>
<one line per beat, with times from the TIMELINE, e.g. "6-8s: ...">
The same <lighting> and the same <person> throughout.
Audio: <loudest to quietest, each sound tied to something on screen>. No music, no subtitles, no on-screen text.
Style: <light, lens, grain>.
```
Tell the user: replace `@VIDEO` with their uploaded video (type `@`), set the duration to the blockout length,
16:9, and try a cheap 480p draft before the final 1080p render.

## Files
- `lib/blockout.py` - the helper library (documented in its docstrings).
- `examples/spaceship_corridor.py` - full example: set, one runner, doors, a hatch, a ship taking off, timeline.
- `examples/spaceship_corridor_prompt.md` - the filled-in prompt for that example.
