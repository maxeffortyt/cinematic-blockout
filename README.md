# cinematic-blockout

A free Claude skill that builds grey 3D blockouts (previz) in Blender and renders them to MP4, so you can use them
as a camera reference for AI video models like HappyWan, Seedance or Kling. It also writes the matching video prompt.

You describe the shot in plain English ("an explorer runs from a giant boulder and slides under a closing stone
door"); Claude builds the scene in Blender with code, checks preview frames, renders the video and gives you the prompt.
You don't need to know Blender.

Made for the video **"HappyWan Is INSANE... It Just Destroyed AI Video"** on the Max Effort YouTube channel.

## Install
1. Install [Blender](https://www.blender.org/download/) 4.2 or newer (free), or ask Claude to install it.
2. Copy this folder to `~/.claude/skills/cinematic-blockout/` (Claude Code), or into your project's `.claude/skills/`.
3. Ask Claude: "Use the cinematic-blockout skill. Make me a 12-second blockout: ..."

## What's inside
- `SKILL.md`: instructions for Claude (workflow, rules, prompt template).
- `lib/blockout.py`: helpers (boxes, mannequins, camera paths, timing, doors, Workbench render, MP4 export).
- `examples/temple_chase/`: the temple scene from the video (script, `blockout.mp4`, `blockout.blend`, preview sheet).
- `examples/spaceship_corridor.py`: a second example (a pilot misses the last ship).
- `happywan-prompts/`: every HappyWan prompt from the video, with settings and prices.

Try the temple example yourself:
```bash
blender -b --factory-startup -P examples/temple_chase/temple_chase.py -- --mode anim --out out/
```

MIT License.
