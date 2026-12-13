"""Temple chase: an explorer runs down an ancient corridor, a giant boulder right behind her. The floor collapses,
she jumps the gap, slides under a closing stone door, and the boulder smashes into the door behind her.
One continuous take: the camera flies backward in front of her, looking back at her face and the boulder.

  blender -b --factory-startup -P temple_chase.py -- --mode still --out out/
  blender -b --factory-startup -P temple_chase.py -- --mode plan
  blender -b --factory-startup -P temple_chase.py -- --mode anim  --out out/
"""
import os, sys, math
LIB = os.environ.get("BLOCKOUT_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
sys.path.insert(0, LIB)
from blockout import *  # noqa: E402,F403

A = parse_args()
MODE, OUT = A.get("mode", "still"), A.get("out", "/tmp/blockout")
SECONDS = 12.0
N = int(SECONDS * FPS)
T = [f / FPS for f in range(N)]
G = 9.81

new_scene()
FLOOR, WALL, STONE, LIGHT, DARK, GLOW, ROCK, BAND = (grey("floor", .40), grey("wall", .58), grey("stone", .72),
                                                     grey("light", .92), grey("dark", .18), grey("glow", 1.0),
                                                     grey("rock", .55), grey("band", .38))
W, H = 3.0, 6.0             # corridor half width, height
Y0, YD = -45.0, 34.0        # corridor start, door plane
GA, GB = 16.4, 19.0         # collapsing floor section
YE = YD + 16.0              # corridor end (behind the camera, never seen)
V_RUN = 4.2                 # running speed (m/s)

# ---------------------------------------------------------------- set
box("floor_a", (-W, Y0, -12), (W, GA, 0), FLOOR)
box("floor_b", (-W, GB, -12), (W, YE, 0), FLOOR)
box("pit_bottom", (-W, GA, -12.2), (W, GB, -12), DARK)
for nm, lo, hi in (("pit_l", (-W, GA, -12), (-W + 0.02, GB, -0.45)), ("pit_r", (W - 0.02, GA, -12), (W, GB, -0.45)),
                   ("pit_near", (-W, GA, -12), (W, GA + 0.02, -0.25)), ("pit_far", (-W, GB - 0.02, -12), (W, GB, -0.25))):
    box(nm, lo, hi, DARK)  # dark pit lining so the hole reads
box("ceil", (-W, Y0, H), (W, YE, H + 0.3), WALL)
box("wall_l", (-W - 0.3, Y0, -12), (-W, YE, H), WALL)
box("wall_r", (W, Y0, -12), (W + 0.3, YE, H), WALL)
box("back_wall", (-W, Y0 - 0.3, 0), (W, Y0, H), DARK)
y = Y0 + 1.0
while y < YE:  # floor seams (stone slabs) - skip the collapsing part, it gets its own slabs
    if not (GA - 0.1 < y < GB + 0.1):
        box("seam", (-W, y, 0), (W, y + 0.06, 0.01), DARK)
    y += 2.0
for k in range(-2, 3):
    box("seam_long", (k * 1.2 - 0.03, Y0, 0), (k * 1.2 + 0.03, GA, 0.01), DARK)
    box("seam_long", (k * 1.2 - 0.03, GB, 0), (k * 1.2 + 0.03, YE, 0.01), DARK)
y = Y0 + 2.0
while y < YE - 1:  # pillars, beams and torches every 4 m
    if abs(y - YD) > 1.5:
        for sx in (-1, 1):
            x_in, x_out = sx * (W - 0.55), sx * W
            box("pillar", (min(x_in, x_out), y, 0), (max(x_in, x_out), y + 0.9, H), STONE)
            x_in2 = sx * (W - 0.75)
            box("cap", (min(x_in2, x_out), y - 0.15, 4.6), (max(x_in2, x_out), y + 1.05, 5.0), STONE)
            box("base", (min(x_in2, x_out), y - 0.15, 0), (max(x_in2, x_out), y + 1.05, 0.4), STONE)
            xt = sx * (W - 0.12)
            box("torch", (min(xt, x_out), y + 2.3, 2.3), (max(xt, x_out), y + 2.6, 2.8), GLOW)
            xb = sx * (W - 0.2)
            box("relief", (min(xb, x_out), y + 1.5, 3.4), (max(xb, x_out), y + 3.4, 4.2), STONE)
        box("beam", (-W, y, H - 0.6), (W, y + 0.9, H), STONE)
    y += 4.0

# collapsing slabs: 3 across x 2 along, staggered drop with a little tumble
slabs = []
xs, ys = (-W, -1.0, 1.0, W), (GA, (GA + GB) / 2, GB)
for j in range(2):
    for i in range(3):
        o = box(f"slab{j}{i}", (xs[i] + 0.03, ys[j] + 0.03, -0.45), (xs[i + 1] - 0.03, ys[j + 1] - 0.03, 0), FLOOR)
        c = ((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, -0.22)
        slabs.append((group(f"slabg{j}{i}", [o], c), c, i, j))

# door wall, frame, sliding stone slab, carved lintel
DW, DH = 1.8, 3.4
box("dw_l", (-W, YD - 0.3, 0), (-DW, YD + 0.3, H), WALL)
box("dw_r", (DW, YD - 0.3, 0), (W, YD + 0.3, H), WALL)
box("dw_t", (-DW, YD - 0.3, DH), (DW, YD + 0.3, H), WALL)
for side, (ya, yb) in (("in", (YD - 0.65, YD - 0.3)), ("out", (YD + 0.3, YD + 0.65))):
    box(f"jamb_l_{side}", (-DW - 0.6, ya, 0), (-DW, yb, DH + 0.6), STONE)
    box(f"jamb_r_{side}", (DW, ya, 0), (DW + 0.6, yb, DH + 0.6), STONE)
    if side == "in":
        box("lintel_in", (-DW - 0.6, ya, DH), (DW + 0.6, yb, DH + 0.6), STONE)
door = box("door", (-DW - 0.1, YD - 0.15, DH), (DW + 0.1, YD + 0.15, DH + 3.5), ROCK)
chunks = []  # camera-side lintel, in pieces that break off when the boulder hits
for k, (x0, x1) in enumerate(((-2.4, -1.3), (-1.3, -0.3), (-0.3, 0.6), (0.6, 1.5), (1.5, 2.4))):
    o = box(f"lintel_out{k}", (x0 + 0.02, YD + 0.3, DH), (x1 - 0.02, YD + 0.65, DH + 0.6), STONE)
    chunks.append((group(f"chunk{k}", [o], ((x0 + x1) / 2, YD + 0.47, DH + 0.3)), ((x0 + x1) / 2, YD + 0.47, DH + 0.3)))

# the boulder: faceted sphere + two carved bands so the roll reads
R = 2.2
bparts = [sphere("boulder_core", (0, 0, 0), R, ROCK, segments=14, rings=8),
          cyl("band1", (0, -0.16, 0), (0, 0.16, 0), R + 0.05, BAND, 20),
          cyl("band2", (0, 0, -0.16), (0, 0, 0.16), R + 0.04, BAND, 20)]
boulder = group("boulder", bparts, (0, 0, 0))
explorer = mannequin("explorer", LIGHT, height=1.70)

# ---------------------------------------------------------------- explorer: run, jump, run, slide
JUMP_TAKE, JUMP_LAND, JUMP_H = GA - 0.6, GB + 0.7, 0.75
S_SLIDE, SLIDE_DEC, V_SLIDE = YD - 1.2, 2.6, 5.2   # slide: starts 1.2 m before the door, decel (m/s2), dive speed
t_slide = S_SLIDE / V_RUN
fy, fz, frx, fv = [], [], [], []
for t in T:
    if t < t_slide:
        s, v = V_RUN * t, V_RUN
    else:
        u = min(t - t_slide, V_RUN / SLIDE_DEC)
        u = min(t - t_slide, V_SLIDE / SLIDE_DEC)
        s, v = S_SLIDE + V_SLIDE * u - SLIDE_DEC * u * u / 2, V_SLIDE - SLIDE_DEC * u
    fy.append(s)
    fv.append(v)
z_jump = jump_arc(fy, JUMP_TAKE, JUMP_LAND, JUMP_H)
F_SITUP = int(10.3 * FPS)
for f, t in enumerate(T):
    lean = 0.0
    if t >= t_slide:  # drop onto her back, feet first; sit up once stopped
        k = min(1.0, (t - t_slide) / 0.25)
        lean = math.radians(68) * k * k * (3 - 2 * k)
        if f >= F_SITUP:
            k2 = min(1.0, (f - F_SITUP) / 14)
            lean -= math.radians(22) * k2 * k2 * (3 - 2 * k2)
    frx.append(lean)
    bob = 0.05 * abs(math.sin(t * 9.5)) if t < t_slide else 0.0
    fz.append(z_jump[f] + bob + 0.15 * math.sin(lean))
for f in range(N):
    explorer.location = (0.15, fy[f], fz[f])
    explorer.rotation_euler = (frx[f], 0, 0)
    explorer.keyframe_insert("location", frame=f)
    explorer.keyframe_insert("rotation_euler", frame=f)
# head position along the body when lying back (origin = feet)
head_y = [fy[f] - 1.55 * math.sin(frx[f]) for f in range(N)]
f_take = first_frame(fy, JUMP_TAKE)
f_land = first_frame(fy, JUMP_LAND)
f_slide = first_frame(T, t_slide)
f_clear = first_frame(head_y, YD + 0.45)        # whole body (head last) past the door
f_stop = next(f for f in range(f_slide, N) if fv[f] <= 0.01)

# ---------------------------------------------------------------- floor collapse (just ahead of her)
f_crack = first_frame(fy, GA - 3.2)
F_SLAB = []
for g, c, i, j in slabs:
    f0 = f_crack + (0 if j == 0 else 3) + (2 if i == 1 else 0) + (1 if i == 2 else 0)
    F_SLAB.append(f0)
    for f in range(N):
        t = max(0.0, (f - f0) / FPS)
        g.location = (c[0], c[1], c[2] - 0.5 * G * t * t)
        tilt = min(1.2, t * 1.6) * (1 if (i + j) % 2 else -1)
        g.rotation_euler = (tilt * 0.6, tilt * 0.4 * (i - 1), 0)
        g.keyframe_insert("location", frame=f)
        g.keyframe_insert("rotation_euler", frame=f)

# ---------------------------------------------------------------- door: slow grind down, then slam
f_slam = f_clear + 1
F_GRIND = int(6.2 * FPS)
SLAM_FR = 5
door_bottom = []
for f in range(N):
    if f < F_GRIND:
        b = DH
    elif f < f_slam:
        b = DH + (1.05 - DH) * (f - F_GRIND) / (f_slam - F_GRIND)
    else:
        u = min(1.0, (f - f_slam) / SLAM_FR)
        b = 1.05 * (1 - u * u)
    door_bottom.append(b)
f_shut = f_slam + SLAM_FR

# ---------------------------------------------------------------- boulder: right behind her, bumps over the gap,
# loses a little speed, smashes into the shut door
B_GAP0 = -3.2                       # centre this far behind her at the start
T_HIT_TARGET = f_shut / FPS + 0.3


def boulder_run(v2):
    ys_, v, yb = [], V_RUN, B_GAP0
    for f, t in enumerate(T):
        if f:
            mid = (GA + GB) / 2
            v_tgt = V_RUN if yb < mid else v2
            v += (v_tgt - v) * 0.12
            yb += v / FPS
        ys_.append(yb)
    return ys_


lo, hi = 1.0, V_RUN
for _ in range(40):  # solve the after-gap speed so the hit lands at T_HIT_TARGET
    mid_v = (lo + hi) / 2
    f_h = first_frame([y + R for y in boulder_run(mid_v)], YD - 0.65)
    lo, hi = (mid_v, hi) if f_h / FPS > T_HIT_TARGET else (lo, mid_v)
by = boulder_run((lo + hi) / 2)
f_hit = first_frame([y + R for y in by], YD - 0.65)
by = [min(y, YD - 0.65 - R) for y in by]
for f in range(f_hit, N):  # bounce back a little and settle
    t = (f - f_hit) / FPS
    by[f] = YD - 0.65 - R - 0.35 * (1 - math.exp(-t * 6)) + 0.1 * (1 - math.exp(-t * 2))
ang = 0.0
for f in range(N):
    yc = by[f]
    zc = R
    if GA < yc < GB:  # resting on the two gap edges
        zc = max(math.sqrt(max(0, R * R - (yc - GA) ** 2)), math.sqrt(max(0, R * R - (GB - yc) ** 2)))
    if f:
        ang += (by[f] - by[f - 1]) / R
    boulder.location = (0, yc, zc)
    boulder.rotation_euler = (ang, 0, 0.3)
    boulder.keyframe_insert("location", frame=f)
    boulder.keyframe_insert("rotation_euler", frame=f)
f_bump = first_frame(by, GA)       # boulder drops into the gap edge

# door jolts toward the camera on impact; lintel chunks break off and fall
for f in range(N):
    jolt = 0.0
    if f >= f_hit:
        t = (f - f_hit) / FPS
        jolt = 0.12 * math.exp(-t * 7) * math.cos(t * 40) + 0.04 * (1 - math.exp(-t * 20))
    door.location = (0, jolt, door_bottom[f] - DH)
    door.keyframe_insert("location", frame=f)
for k, (g, c) in enumerate(chunks):
    falls = k in (1, 3, 4)
    f0 = f_hit + (2, 0, 3, 1, 5)[k]
    for f in range(N):
        t = max(0.0, (f - f0) / FPS) if falls else 0.0
        zt = max(c[2] - 0.5 * G * t * t, 0.3)
        g.location = (c[0] + (0.3 * t if falls else 0) * (1 if k > 2 else -1), c[1] + (0.9 * t if falls else 0), zt)
        g.rotation_euler = (1.6 * t if falls else 0, 0, 0.8 * t * (1 if k % 2 else -1) if falls else 0)
        g.keyframe_insert("location", frame=f)
        g.keyframe_insert("rotation_euler", frame=f)

# ---------------------------------------------------------------- camera: flies backward in front of her
LEAD = ramp(N, [(0, 3.4), (f_crack - 14, 3.4), (f_crack + 4, 5.4), (f_land + 6, 5.4), (f_land + 30, 3.6)])
CAM_STOP_Y, CAM_BRAKE = YD + 8.5, 4.0
cam_lin = [V_RUN * t + LEAD[f] for f, t in enumerate(T)]
f_brake = first_frame(cam_lin, CAM_STOP_Y - CAM_BRAKE)
v_b = (cam_lin[f_brake] - cam_lin[f_brake - 1]) * FPS
cy = []
for f, t in enumerate(T):
    if f < f_brake:
        cy.append(cam_lin[f])
    else:
        u = min((f - f_brake) / FPS, 2 * CAM_BRAKE / v_b)
        cy.append(cam_lin[f_brake] + v_b * u - v_b * v_b / (4 * CAM_BRAKE) * u * u)
f_cam_door = first_frame(cy, YD)
f_cam_stop = first_frame(cy, cy[-1] - 0.01)
CZ = ramp(N, [(0, 1.55), (f_crack - 12, 1.55), (f_crack + 2, 2.1), (f_land + 4, 2.1), (f_land + 26, 1.6),
              (f_cam_stop - 10, 1.6), (f_cam_stop + 20, 1.35)])
TILT = ramp(N, [(0, 4), (f_crack - 12, 4), (f_crack + 2, -11), (f_land + 2, -11), (f_land + 26, 4),
                (f_slide, 2), (f_slide + 18, -4)])
CX = ramp(N, [(0, -0.35), (N - 1, -0.15)])
HITS = [(F_SLAB[0] / FPS, 0.6), (f_land / FPS, 0.5), (f_bump / FPS, 0.9), (f_shut / FPS, 1.0), (f_hit / FPS, 2.6)]
cam = make_camera(22)
for f, t in enumerate(T):
    e = sum(w * math.exp(-((t - h) / (0.3 if w < 2 else 0.45)) ** 2) for h, w in HITS)
    sx = e * 0.03 * (math.sin(f * 2.1) + 0.6 * math.sin(f * 3.7 + 1.0))
    sz = e * 0.025 * (math.sin(f * 2.9 + 0.5) + 0.5 * math.sin(f * 4.3))
    rr = e * math.radians(0.8) * math.sin(f * 2.5 + 2.0)
    cam.location = (CX[f] + sx, cy[f], CZ[f] + sz)
    cam.rotation_euler = Euler((math.radians(90 + TILT[f]) + rr * 0.5, rr, math.pi), "XYZ")
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

# sanity: the camera must clear the closing door, she must clear it before it shuts
assert door_bottom[f_cam_door] > CZ[f_cam_door] + 0.4, ("camera hits door", door_bottom[f_cam_door])
assert f_clear < f_slam, "explorer not clear of the door"
assert f_hit > f_shut, "boulder arrives before the door shuts"

report({"floor starts collapsing": f"{F_SLAB[0] / FPS:.1f}", "jump": f"{f_take / FPS:.1f}-{f_land / FPS:.1f}",
        "boulder bumps over gap": f"{f_bump / FPS:.1f}", "door starts grinding down": f"{F_GRIND / FPS:.1f}",
        "camera passes door": f"{f_cam_door / FPS:.1f}", "slide starts": f"{f_slide / FPS:.1f}",
        "explorer clear of door": f"{f_clear / FPS:.1f}", "door slams shut": f"{f_shut / FPS:.1f}",
        "boulder smashes door": f"{f_hit / FPS:.1f}", "camera stops": f"{f_cam_stop / FPS:.1f}",
        "explorer stops": f"{f_stop / FPS:.1f}", "sits up": f"{F_SITUP / FPS:.1f}", "end": f"{N / FPS:.1f}"})
print(f"after-gap boulder speed {(lo + hi) / 2:.2f} m/s, door bottom when camera passes {door_bottom[f_cam_door]:.2f} m")

setup_workbench(N, light_dir=(0.3, 0.4, 0.85))
if MODE == "plan":
    print_plan([cam, explorer, boulder, door], N)
elif MODE == "still":
    frames = [int(x) for x in A["frames"].split(",")] if "frames" in A else [int((N - 1) * i / 11) for i in range(12)]
    render_stills(frames, OUT)
else:
    os.makedirs(OUT, exist_ok=True)
    save_blend(os.path.join(OUT, "blockout.blend"))
    render_mp4(os.path.join(OUT, "blockout.mp4"))
