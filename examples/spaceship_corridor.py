"""Example: "she runs for the last ship and misses it" - a 12 s one-take chase through a spaceship.

A pilot sprints through a sliding door, down a ribbed corridor, round a corner past a porthole, down a second
corridor and through a hatch into a hangar - just as the last fighter lifts off, turns and flies out into space.
The camera runs behind her, stops at the hatch and holds while the ship leaves.

  blender -b --factory-startup -P spaceship_corridor.py -- --mode still --out DIR      (preview stills + sheet.png)
  blender -b --factory-startup -P spaceship_corridor.py -- --mode still --frames 120,150,180 --out DIR (chosen frames)
  blender -b --factory-startup -P spaceship_corridor.py -- --mode plan                  (positions only, no render)
  blender -b --factory-startup -P spaceship_corridor.py -- --mode anim --out DIR       (DIR/blockout.mp4)
"""
import os, sys, math
# When you copy this file elsewhere, set LIB to the ABSOLUTE path of the skill's lib folder.
LIB = os.environ.get("BLOCKOUT_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
sys.path.insert(0, LIB)
from blockout import *  # noqa: E402,F403

A = parse_args()
MODE, OUT = A.get("mode", "still"), A.get("out", "/tmp/blockout")
C1, C2 = float(A.get("c1", "12")), float(A.get("c2", "10"))  # lengths of the two corridors (m)
SECONDS, MOVE = float(A.get("seconds", "12")), float(A.get("move", "9"))  # total / camera moving
N, F_MOVE = int(SECONDS * FPS), int(MOVE * FPS)

new_scene()
WALL, FLOOR, RIB, PIPE, LIGHT, DARK, GLOW = (grey("wall", .62), grey("floor", .42), grey("rib", .72),
                                             grey("pipe", .52), grey("light", .95), grey("dark", .30), grey("glow", 1.0))
W2, H = 1.5, 3.0          # corridor half width and height
Y2 = C1 + 1.5             # centre line of corridor 2
ENDX = 1.5 + C2           # x of the end wall with the hatch
dy = Y2 - 21.5            # the hangar was laid out around y = 21.5


def corridor(tag, M, L, rib_every=2.5, pipes_side=-1):
    """Hex-profile ribbed corridor. Local: X across, Y along (0..L), Z up; M places it in the world."""
    box(f"{tag}_floor", (-W2, 0, -0.1), (W2, L, 0), FLOOR, M)
    box(f"{tag}_ceil", (-W2, 0, H), (W2, L, H + 0.1), WALL, M)
    box(f"{tag}_wl", (-W2 - 0.1, 0, 0), (-W2, L, H), WALL, M)
    box(f"{tag}_wr", (W2, 0, 0), (W2 + 0.1, L, H), WALL, M)
    c = 0.55
    for sx in (-1, 1):
        for low in (True, False):
            o = box(f"{tag}_ch", (-0.04, 0, -c * 0.72), (0.04, L, c * 0.72), WALL)
            o.matrix_world = M @ Matrix.Translation((sx * (W2 - c / 2), 0, c / 2 if low else H - c / 2)) \
                @ Matrix.Rotation(math.pi / 4 * (sx if low else -sx), 4, "Y")
    y = 0.0
    while y < L - 0.01:
        box(f"{tag}_plate", (-0.8, y + 0.03, 0), (0.8, min(y + 0.97, L), 0.025), DARK, M)
        y += 1.0
    n = int(L // rib_every)
    for i in range(n + 1):
        y0, d = i * rib_every, 0.28
        if y0 > L - 0.2:
            break
        box(f"{tag}_ribL", (-W2, y0, 0), (-W2 + 0.32, y0 + d, H), RIB, M)
        box(f"{tag}_ribR", (W2 - 0.32, y0, 0), (W2, y0 + d, H), RIB, M)
        box(f"{tag}_ribT", (-W2, y0, H - 0.32), (W2, y0 + d, H), RIB, M)
        box(f"{tag}_ribB", (-W2, y0, 0), (W2, y0 + d, 0.08), RIB, M)
        off = c / 2 + 0.15
        for sx in (-1, 1):
            for low in (True, False):
                o = box(f"{tag}_gus", (-0.16, 0, -0.46), (0.16, d, 0.46), RIB)
                o.matrix_world = M @ Matrix.Translation((sx * (W2 - off), y0, off if low else H - off)) \
                    @ Matrix.Rotation(math.pi / 4 * (sx if low else -sx), 4, "Y")
        if i < n and y0 + rib_every <= L:
            a, b = y0 + d + 0.12, y0 + rib_every - 0.12
            for sx in (-1, 1):
                xin = sx * (W2 - 0.05)
                box(f"{tag}_pan", (min(xin, sx * W2), a, 0.95), (max(xin, sx * W2), b, 2.05), RIB, M)
            box(f"{tag}_lamp", (-0.18, a, H - 0.06), (0.18, b, H), GLOW, M)
    xs = pipes_side * (W2 - 0.17)
    for k, (z, r) in enumerate(((0.38, 0.07), (0.56, 0.05), (2.5, 0.06))):
        cyl(f"{tag}_pipe{k}", M @ Vector((xs, 0, z)), M @ Vector((xs, L, z)), r, PIPE)


# ---------------------------------------------------------------- set
corridor("c1", Matrix.Identity(4), C1, pipes_side=-1)
# corner with a porthole on the far wall
box("cn_floor", (-W2, C1, -0.1), (W2, C1 + 3, 0), FLOOR)
box("cn_ceil", (-W2, C1, H), (W2, C1 + 3, H + 0.1), WALL)
box("cn_wl", (-W2 - 0.1, C1, 0), (-W2, C1 + 3, H), WALL)
box("cn_wf", (-W2, C1 + 3, 0), (W2, C1 + 3.1, H), WALL)
cyl("cn_port_ring", (0, C1 + 3, 1.6), (0, C1 + 2.82, 1.6), 0.85, RIB, 32)
cyl("cn_port_glass", (0, C1 + 3.02, 1.6), (0, C1 + 2.8, 1.6), 0.68, GLOW, 32)
box("cn_console", (-1.45, C1 + 0.6, 0), (-0.95, C1 + 2.4, 1.05), RIB)
corridor("c2", Matrix.Translation((1.5, Y2, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), C2, pipes_side=1)

# end wall, hatch (splits top/bottom), hangar opening onto space
box("end_top", (ENDX, Y2 - 1.5, 2.7), (ENDX + 0.2, Y2 + 1.5, H), WALL)
box("end_l", (ENDX, Y2 - 1.5, 0), (ENDX + 0.2, Y2 - 1.1, 2.7), WALL)
box("end_r", (ENDX, Y2 + 1.1, 0), (ENDX + 0.2, Y2 + 1.5, 2.7), WALL)
box("end_frame_l", (ENDX - 0.25, Y2 - 1.2, 0), (ENDX, Y2 - 0.95, 2.75), RIB)
box("end_frame_r", (ENDX - 0.25, Y2 + 0.95, 0), (ENDX, Y2 + 1.2, 2.75), RIB)
box("end_frame_t", (ENDX - 0.25, Y2 - 1.2, 2.6), (ENDX, Y2 + 1.2, 2.85), RIB)
hatch_top = box("hatch_top", (ENDX + 0.02, Y2 - 1.1, 1.35), (ENDX + 0.16, Y2 + 1.1, 2.7), RIB)
hatch_bot = box("hatch_bot", (ENDX + 0.02, Y2 - 1.1, 0.0), (ENDX + 0.16, Y2 + 1.1, 1.35), RIB)
box("hangar_floor", (ENDX, 15 + dy, -0.1), (ENDX + 20, 28 + dy, 0), FLOOR)
box("hangar_ceil", (ENDX, 15 + dy, 10), (ENDX + 20, 28 + dy, 10.2), WALL)
box("hangar_wall_r", (ENDX + 0.2, 14.8 + dy, 0), (ENDX + 19.6, 15 + dy, 10.2), WALL)
box("hangar_wall_l", (ENDX + 0.2, 28 + dy, 0), (ENDX + 19.6, 28.2 + dy, 10.2), WALL)
box("hangar_front", (ENDX + 0.2, 15 + dy, 0), (ENDX + 0.4, Y2 - 1.5, 10.2), WALL)
box("hangar_front2", (ENDX + 0.2, Y2 + 1.5, 0), (ENDX + 0.4, 28 + dy, 10.2), WALL)
box("hangar_front3", (ENDX + 0.2, Y2 - 1.5, 3.0), (ENDX + 0.4, Y2 + 1.5, 10.2), WALL)
for k in range(4):
    box(f"hangar_col{k}", (ENDX + 4 + k * 4, 16 + dy, 0), (ENDX + 4.4 + k * 4, 16.4 + dy, 10), RIB)
box("hangar_stripe", (ENDX + 2, 15 + dy, 0), (ENDX + 18, 15.3 + dy, 0.03), GLOW)
box("mouth_top", (ENDX + 19.6, 15 + dy, 8.0), (ENDX + 20.2, 28 + dy, 10.2), RIB)
box("mouth_l", (ENDX + 19.6, 27 + dy, 0), (ENDX + 20.2, 28 + dy, 10.2), RIB)
box("mouth_r", (ENDX + 19.6, 15 + dy, 0), (ENDX + 20.2, 16 + dy, 10.2), RIB)
box("mouth_sill", (ENDX + 19.6, 15 + dy, 0), (ENDX + 20.2, 28 + dy, 0.4), RIB)
# the fighter, parked side-on (nose toward +Y)
SX = ENDX + 11
parts = [box("ship_body", (SX - 1.2, 17 + dy, 1.2), (SX + 1.2, 25 + dy, 3.0), DARK),
         box("ship_cockpit", (SX - 0.8, 24.6 + dy, 2.2), (SX + 0.8, 26.4 + dy, 3.0), DARK),
         box("ship_nose", (SX - 0.9, 25 + dy, 1.3), (SX + 0.9, 26.8 + dy, 2.2), DARK),
         box("ship_wing", (SX - 4.5, 18.5 + dy, 1.7), (SX + 4.5, 21.5 + dy, 2.0), DARK),
         box("ship_fin", (SX - 0.15, 17 + dy, 3.0), (SX + 0.15, 18.8 + dy, 4.6), DARK)]
parts += [cyl(f"ship_eng{k}", (SX, 16.2 + dy, z), (SX, 17.6 + dy, z), 0.4, RIB) for k, z in enumerate((1.7, 2.5))]
parts += [box("ship_gear", (SX + g - 0.1, 19.6 + dy, 0), (SX + g + 0.1, 19.9 + dy, 1.7), RIB) for g in (-3.5, 3.5)]
ship = group("fighter", parts, (SX, Y2, 0))

# start bay with a sliding door
BH = 4.0
box("bay_floor", (-3, -8, -0.1), (3, 0, 0), FLOOR)
box("bay_ceil", (-3, -8, BH), (3, 0, BH + 0.1), WALL)
box("bay_wl", (-3.1, -8, 0), (-3, 0, BH), WALL)
box("bay_wr", (3, -8, 0), (3.1, 0, BH), WALL)
box("bay_back", (-3, -8.1, 0), (3, -8, BH), WALL)
box("bay_door_wl", (-3, -0.2, 0), (-0.9, 0, BH), WALL)
box("bay_door_wr", (0.9, -0.2, 0), (3, 0, BH), WALL)
box("bay_door_wt", (-0.9, -0.2, 2.4), (0.9, 0, BH), WALL)
box("bay_frame_l", (-1.15, -0.45, 0), (-0.9, -0.2, 2.65), RIB)
box("bay_frame_r", (0.9, -0.45, 0), (1.15, -0.2, 2.65), RIB)
box("bay_frame_t", (-1.15, -0.45, 2.4), (1.15, -0.2, 2.65), RIB)
for x0 in (-2.4, 1.9):
    box("bay_wall_rib", (x0, -0.35, 0), (x0 + 0.5, -0.2, BH), RIB)
box("bay_ledge", (-3, -0.32, 3.0), (3, -0.2, 3.15), RIB)
box("bay_sign", (-0.5, -0.24, 2.85), (0.5, -0.2, 3.0), GLOW)
door_l = box("door_l", (-0.9, -0.15, 0), (0.0, -0.05, 2.4), RIB)
door_r = box("door_r", (0.0, -0.15, 0), (0.9, -0.05, 2.4), RIB)
for (x, y, s, h) in ((-2.3, -6.8, 0.9, 0.9), (-2.3, -5.7, 0.9, 1.6), (2.2, -3.2, 1.0, 1.0)):
    box("crate", (x - s / 2, y - s / 2, 0), (x + s / 2, y + s / 2, h), RIB)

# ---------------------------------------------------------------- motion
path = Path([(0, -5.5), (0, Y2), (ENDX - 0.8, Y2)], radius=2.0)
S_cam = ease_move(N, F_MOVE, path.length)
S_HATCH = path.length + 0.8
T_TURN = first_frame(S_cam, path.point_dist((0.6, Y2 - 0.6))) / FPS
HITS = (2.2, 3.6, T_TURN)
cam = make_camera(22)
animate_camera_on_path(cam, path, S_cam, hits=HITS, final_dir=(1, 0))

S_fig, V_fig = lead_figure(S_cam, gap=3.4, break_at=S_HATCH - 2.6, stop_at=S_HATCH + 5.5)
pilot = mannequin("pilot", LIGHT)
animate_figure_on_path(pilot, path, S_fig, V_fig, side=-0.4)

F_DOOR = (3, 18)
slide(door_l, "x", -0.95, *F_DOOR, N)
slide(door_r, "x", 0.95, *F_DOOR, N)
f_hatch = first_frame(S_fig, S_HATCH - 6.0)
slide(hatch_top, "z", 1.45, f_hatch, f_hatch + 20, N)
slide(hatch_bot, "z", -1.4, f_hatch, f_hatch + 20, N)

f_lift = first_frame(S_fig, S_HATCH - 1.0)
for f in range(N):  # lift, turn the nose to the hangar mouth, fly out into space
    t = max(0.0, (f - f_lift) / FPS)
    lift = 2.2 * (t / 0.8) ** 2 if t < 0.8 else 2.2 + 0.4 * (t - 0.8)
    k = min(1.0, max(0.0, (t - 0.5) / 0.9))
    ship.location = (SX + (0.0 if t < 1.2 else 2.2 * (t - 1.2) ** 2), Y2,
                     lift + 0.12 * min(1, t / 0.3) * math.sin(t * 5))
    ship.rotation_euler = (0, 0, -math.pi / 2 * k * k * (3 - 2 * k))
    ship.keyframe_insert("location", frame=f)
    ship.keyframe_insert("rotation_euler", frame=f)

f_in = first_frame(S_fig, S_HATCH)
f_stop = next((f for f in range(f_in, N) if V_fig[f] < 0.3), N - 1)
report({"door opens": f"{F_DOOR[0] / FPS:.1f}-{F_DOOR[1] / FPS:.1f}", "hull hits": ", ".join(f"{h:.1f}" for h in HITS[:2]),
        "turn (porthole)": f"{T_TURN:.1f}", "hatch opens": f"{f_hatch / FPS:.1f}-{(f_hatch + 20) / FPS:.1f}",
        "ship lifts": f"{f_lift / FPS:.1f}", "runner through hatch": f"{f_in / FPS:.1f}",
        "camera stops": f"{F_MOVE / FPS:.1f}", "runner stops": f"{f_stop / FPS:.1f}", "end": f"{N / FPS:.1f}"})

setup_workbench(N)
if MODE == "plan":
    print_plan([cam, pilot, ship], N)
elif MODE == "still":
    frames = [int(x) for x in A["frames"].split(",")] if "frames" in A else [int((N - 1) * i / 11) for i in range(12)]
    render_stills(frames, OUT)
else:
    os.makedirs(OUT, exist_ok=True)
    save_blend(os.path.join(OUT, "blockout.blend"))
    render_mp4(os.path.join(OUT, "blockout.mp4"))
