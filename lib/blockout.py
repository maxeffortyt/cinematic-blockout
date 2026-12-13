"""blockout.py: small helpers for grey-clay cinematic blockouts in Blender (4.2+), made to be used
as a camera/motion reference for AI video models (HappyWan, Seedance, Kling, Veo ...).

Everything is plain bpy + mathutils + numpy (all bundled with Blender). Import it from a scene script with the
ABSOLUTE path of this folder (a copied script cannot find it relatively):

    import sys; sys.path.insert(0, "/absolute/path/to/cinematic-blockout/lib")
    from blockout import *

Coordinates: metres, Z up, the ground is z = 0. Camera eye height ~1.6 m reads as "a person filming".
"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler

FPS = 24


# ------------------------------------------------------------------ command line
def parse_args():
    """`blender -b -P scene.py -- --mode still --frames 0,48 --out DIR` -> dict."""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out, k = {}, None
    for t in a:
        if t.startswith("--"):
            k = t[2:]
            out[k] = "1"
        elif k is not None:
            out[k] = t
            k = None
    return out


# ------------------------------------------------------------------ scene, materials, primitives
def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def grey(name, g):
    """Flat grey material; Workbench shows material.diffuse_color. Use 3-5 greys to separate masses."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (g, g, g, 1)
    return m


def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def box(name, lo, hi, mat, M=None):
    """Box between corners lo and hi (local coords), optionally transformed by matrix M."""
    lo, hi = Vector(lo), Vector(hi)
    c, s = (lo + hi) / 2, (hi - lo) / 2
    me = bpy.data.meshes.new(name)
    vs = [(c.x + a * s.x, c.y + b * s.y, c.z + d * s.z) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    if M is not None:
        me.transform(M)
    me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me))


def cyl(name, p0, p1, r, mat, verts=16):
    """Cylinder from point p0 to p1 (pipes, columns, engines, portholes)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(p0 + p1) / 2)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    return o


def sphere(name, c, r, mat, segments=16, rings=8, smooth=False):
    """Use segments=48, rings=24, smooth=True for big round things (sun, moon, planets, domes)."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=segments, ring_count=rings)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if smooth:
        for poly in o.data.polygons:
            poly.use_smooth = True
    return o


def empty(name, loc=(0, 0, 0)):
    o = _link(bpy.data.objects.new(name, None))
    o.location = loc
    return o


def group(name, objects, pivot):
    """Parent objects to a new empty at `pivot`, keeping them in place; animate the empty to move them all."""
    e = empty(name, pivot)
    bpy.context.view_layer.update()
    inv = e.matrix_world.inverted()
    for o in objects:
        o.parent = e
        o.matrix_parent_inverse = inv
    return e


def mannequin(name, mat, height=1.78):
    """A capsule person: legs, torso, head. Grey figures tell the video model WHERE and WHEN a person is.
    Keep it to ONE moving figure per shot if you can: several figures that appear/disappear confuse models.
    The small block on the face (+Y = forward) shows where the figure looks. Crouch/landing: animate
    fig.scale.z (e.g. 0.75 for a few frames)."""
    k = height / 1.78
    parts = [cyl(name + "_legs", (0, 0, 0), (0, 0, 0.88 * k), 0.15 * k, mat, 12),
             cyl(name + "_body", (0, 0, 0.85 * k), (0, 0, 1.45 * k), 0.2 * k, mat, 12),
             sphere(name + "_head", (0, 0, 1.62 * k), 0.13 * k, mat),
             box(name + "_face", (-0.06 * k, 0.09 * k, 1.6 * k), (0.06 * k, 0.15 * k, 1.66 * k), mat)]
    return group(name, parts, (0, 0, 0))


# ------------------------------------------------------------------ paths: polyline with rounded corners
class Path:
    """2D ground path through waypoints, corners rounded with `radius`. at(s) -> (point Vector2, direction Vector2).
    Use one Path for the camera and offset figures along the same path, so everything stays in the corridor/street."""

    def __init__(self, points, radius=2.0):
        P = [Vector(p) for p in points]
        self.segs = []  # (kind, length, data)
        cur = P[0]
        for i in range(1, len(P) - 1):
            A, B, C = P[i - 1], P[i], P[i + 1]
            d1, d2 = (B - A).normalized(), (C - B).normalized()
            th = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
            if th < 1e-4:
                continue
            t = radius * math.tan(th / 2)
            T1, T2 = B - d1 * t, B + d2 * t
            self._line(cur, T1)
            sgn = 1 if d1.x * d2.y - d1.y * d2.x > 0 else -1  # +1 = left turn
            n = Vector((-d1.y, d1.x)) * sgn
            self.segs.append(("arc", radius * th, (T1 + n * radius, T1, d1, sgn, radius)))
            cur = T2
        self._line(cur, P[-1])
        self.length = sum(s[1] for s in self.segs)

    def _line(self, a, b):
        L = (b - a).length
        if L > 1e-6:
            self.segs.append(("line", L, (a, (b - a) / L)))

    @staticmethod
    def _rot(v, a):
        c, s = math.cos(a), math.sin(a)
        return Vector((v.x * c - v.y * s, v.x * s + v.y * c))

    def at(self, s):
        for kind, L, d in self.segs:
            if s <= L:
                break
            s -= L
        else:  # past the end: continue straight
            kind, L, d = self.segs[-1]
            if kind == "line":
                return d[0] + d[1] * (L + s), d[1]
        if kind == "line":
            return d[0] + d[1] * s, d[1]
        C, T1, d1, sgn, r = d
        a = sgn * s / r
        return C + self._rot(T1 - C, a), self._rot(d1, a)

    def point_dist(self, xy, step=0.05):
        """Path distance of the path point nearest to xy (to time events by place: 'when the camera reaches the door')."""
        xy = Vector(xy)
        best, bs, s = 1e9, 0.0, 0.0
        while s <= self.length:
            d = (self.at(s)[0] - xy).length
            if d < best:
                best, bs = d, s
            s += step
        return bs


# ------------------------------------------------------------------ timing
def ease_move(n_frames, move_frames, length, ramp=0.12):
    """Distance along a path per frame: soft start and stop (ramp = fraction of the move), constant speed between,
    arriving at `length` on frame move_frames-1 and holding still after it (a hold lets the action finish)."""
    v = 1.0 / (1 - ramp)
    out = []
    for f in range(n_frames):
        t = min(1.0, f / max(1, move_frames - 1))
        if t < ramp:
            u = v * t * t / (2 * ramp)
        elif t > 1 - ramp:
            u = 1 - v * (1 - t) ** 2 / (2 * ramp)
        else:
            u = v * (t - ramp / 2)
        out.append(u * length)
    return out


def first_frame(values, threshold):
    """First frame index where values[f] >= threshold (e.g. when the camera passes a door)."""
    return next((f for f, v in enumerate(values) if v >= threshold), len(values) - 1)


def jump_arc(S, s_take, s_land, height, z0=0.0, z1=0.0):
    """Per-frame base height for something moving along the path at distances S: z0 before s_take, a parabola
    rising `height` above the straight line from z0 to z1 between s_take and s_land, z1 after. Feed it to animate_figure_on_path(z=)
    and, for the camera, a softened copy to animate_camera_on_path(z=)."""
    out = []
    for s in S:
        if s <= s_take:
            out.append(z0)
        elif s >= s_land:
            out.append(z1)
        else:
            u = (s - s_take) / (s_land - s_take)
            out.append(z0 + (z1 - z0) * u + 4 * height * u * (1 - u))
    return out


def ramp(n_frames, keys):
    """Per-frame curve from (frame, value) keys with smoothstep between them, e.g. a crane up at the end:
    ramp(N, [(0, 0), (180, 0), (240, 1.2)]). Use for camera z= or tilt= offsets."""
    keys = sorted(keys)
    out = []
    for f in range(n_frames):
        if f <= keys[0][0]:
            out.append(keys[0][1])
            continue
        if f >= keys[-1][0]:
            out.append(keys[-1][1])
            continue
        for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
            if f0 <= f <= f1:
                u = (f - f0) / max(1, f1 - f0)
                out.append(v0 + (v1 - v0) * u * u * (3 - 2 * u))
                break
    return out


def shake_env(t, hits, width=0.35):
    """0..1 camera-shake strength at time t (s) around each hit time (impacts, explosions, landings)."""
    return max([math.exp(-((t - h) / width) ** 2) for h in hits] + [0.0])


# ------------------------------------------------------------------ camera
def make_camera(lens=22):
    """22 mm on full frame = wide, immersive 'running with the camera' look. 35-50 mm for calmer shots."""
    cd = bpy.data.cameras.new("cam")
    cd.lens, cd.sensor_width, cd.clip_start, cd.clip_end = lens, 36, 0.05, 2000
    cam = _link(bpy.data.objects.new("cam", cd))
    bpy.context.scene.camera = cam
    return cam


def animate_camera_on_path(cam, path, S, eye=1.65, look=2.2, hits=(), tilt_deg=88, final_dir=None,
                           z=None, tilt=None, back=None):
    """Key the camera every frame along `path` at distances S[f], looking `look` metres ahead (smooth turns),
    with handheld-style shake around `hits` (seconds). tilt_deg 90 = level, <90 looks slightly down.
    Optional per-frame lists: z = extra height (terrain, jumps, a crane up), tilt = extra degrees (negative looks
    down, e.g. over a drop), back = metres to pull back behind the path point. Do all camera motion here:
    re-keying the camera afterwards would wipe the shake."""
    for f, s in enumerate(S):
        p, _ = path.at(s)
        if s + look > path.length and final_dir is not None:
            q = p + Vector(final_dir).normalized() * look
        else:
            q, _ = path.at(s + look)
        d = (q - p).normalized()
        yaw = math.atan2(-d.x, d.y)
        e = shake_env(f / FPS, hits)
        sx = e * 0.035 * (math.sin(f * 2.1) + 0.6 * math.sin(f * 3.7 + 1.0))
        sz = e * 0.030 * (math.sin(f * 2.9 + 0.5) + 0.5 * math.sin(f * 4.3))
        rr = e * math.radians(0.9) * math.sin(f * 2.5 + 2.0)
        bk = back[f] if back else 0.0
        cam.location = (p.x + sx * d.y - d.x * bk, p.y - sx * d.x - d.y * bk, eye + sz + (z[f] if z else 0.0))
        tl = math.radians(tilt_deg + (tilt[f] if tilt else 0.0))
        cam.rotation_euler = Euler((tl + rr * 0.5, rr, yaw), "XYZ")
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)


# ------------------------------------------------------------------ moving things
def lead_figure(S_cam, gap, break_at, stop_at, ease_dist=2.2):
    """Path distances for a figure that runs `gap` metres ahead of the camera, breaks away at its own speed once
    it passes path distance `break_at`, and slows to a stop at path distance `stop_at`.
    Tip: if the camera stops at path distance C and you want her to stop D metres ahead of it, use
    stop_at = C + D and break_at a few metres before C + gap. Returns (S_fig, speed per frame)."""
    S, V = [], []
    f_break = None
    v0 = 3.0
    for f, sc in enumerate(S_cam):
        if f_break is None and (sc + gap < break_at or f == 0):
            s = sc + gap
            v = (sc - S_cam[f - 1]) * FPS if f else 0.0
        else:
            if f_break is None:
                f_break = f
                v0 = max(0.5, (S_cam[f] - S_cam[f - 1]) * FPS, V[-1] if V else 0.0)
            left = stop_at - S[-1]
            v = v0 * max(0.0, min(1.0, left / ease_dist)) ** 0.7
            s = S[-1] + v / FPS
        S.append(s)
        V.append(v)
    return S, V


def animate_figure_on_path(fig, path, S, V=None, side=0.0, z=None):
    """Key a figure (empty from mannequin()) along the path, `side` metres to the right (+) or left (-),
    with a small running bob that fades when it stops. z = per-frame base height (terrain, jump_arc)."""
    for f, s in enumerate(S):
        p, _ = path.at(s)
        q, _ = path.at(s + 0.3)
        d = (q - p).normalized()
        sp = V[f] if V else 3.0
        bob = 0.05 * abs(math.sin(f / FPS * 9.0)) * min(1.0, sp / 3.0)
        fig.location = (p.x + side * d.y, p.y - side * d.x, bob + (z[f] if z else 0.0))
        fig.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
        fig.keyframe_insert("location", frame=f)
        fig.keyframe_insert("rotation_euler", frame=f)


def slide(obj, axis, dist, f0, f1, n_frames):
    """Doors, hatches, lifts: move obj along axis ('x','y','z') by dist between frames f0 and f1 (smoothstep)."""
    base = obj.location.copy()
    for f, k in ((0, 0.0), (f0, 0.0), (f1, 1.0), (n_frames - 1, 1.0)):
        v = base.copy()
        setattr(v, axis, getattr(base, axis) + dist * k * k * (3 - 2 * k))
        obj.location = v
        obj.keyframe_insert("location", frame=f)


# ------------------------------------------------------------------ render
def setup_workbench(n_frames, res=(1280, 720), world=(0.004, 0.004, 0.006), light_dir=(0.35, -0.25, 0.9)):
    """Grey clay look: studio light, soft shadows, cavity (edges read clearly). Fast: ~0.15 s/frame at 720p.
    world = background colour, LINEAR and unlit: 0.004 = space/night, ~0.2-0.25 = a day or sunset sky (appears
    ~0.5-0.55 grey). Lit surfaces show at only ~0.7-0.8 of their grey, so a sun/lamp must be brighter than the sky:
    keep the sky <= 0.25 and make the sun a smooth sphere() with grey 1.0."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_shadows, sh.shadow_intensity = True, 0.55
    sh.show_cavity, sh.cavity_type = True, "BOTH"
    sh.cavity_ridge_factor = sh.cavity_valley_factor = 1.0
    sh.curvature_ridge_factor, sh.curvature_valley_factor = 0.6, 0.8
    sc.display.light_direction = light_dir
    sc.display.render_aa = "8"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, n_frames - 1
    w = bpy.data.worlds.new("w")
    w.color = world
    sc.world = w
    return sc


def render_stills(frames, out_dir, sheet=True):
    """Render chosen frames to PNG (+ one contact sheet) so you can LOOK at the blockout before the full render."""
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    sc.render.image_settings.file_format = "PNG"
    paths = []
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out_dir, f"s{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        paths.append(sc.render.filepath)
    if sheet:
        contact_sheet(paths, os.path.join(out_dir, "sheet.png"), labels=frames)
    return paths


def contact_sheet(paths, out, cols=4, scale=1 / 3, labels=None):
    """Tile PNGs into one image (numpy, no PIL needed; downscaled by an integer step ~1/scale). Tiles go
    left-to-right, top-to-bottom; the frame numbers are printed to the console."""
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        step = max(1, int(round(1 / scale)))
        imgs.append(a[::step, ::step])
        bpy.data.images.remove(im)
    th, tw = imgs[0].shape[:2]
    rows = (len(imgs) + cols - 1) // cols
    sheet = np.zeros((rows * th, cols * tw, 4), dtype=np.float32)
    sheet[..., 3] = 1
    for i, a in enumerate(imgs):
        r, c = divmod(i, cols)
        y0 = (rows - 1 - r) * th  # Blender images start at the bottom row
        sheet[y0:y0 + a.shape[0], c * tw:c * tw + a.shape[1]] = a
    out_img = bpy.data.images.new("sheet", cols * tw, rows * th)
    out_img.pixels = sheet.ravel()
    out_img.filepath_raw = out
    out_img.file_format = "PNG"
    out_img.save()
    if labels:
        print("SHEET", out, "tiles left-to-right, top-to-bottom = frames", list(labels), flush=True)


def render_mp4(path):
    """Full animation straight to H.264 MP4 (no ffmpeg install needed: Blender has it built in)."""
    sc = bpy.context.scene
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "VIDEO"
    s.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.ffmpeg.audio_codec = "NONE"
    sc.render.filepath = path
    bpy.ops.render.render(animation=True)
    print("MP4", path, flush=True)


def print_plan(objs, n_frames, step_s=0.5):
    """Dry run: print positions of the camera/figures every step_s seconds (use with --mode plan; no render)."""
    sc = bpy.context.scene
    for f in range(0, n_frames, max(1, int(step_s * FPS))):
        sc.frame_set(f)
        row = "  ".join(f"{o.name}=({o.matrix_world.translation.x:.1f},{o.matrix_world.translation.y:.1f},"
                        f"{o.matrix_world.translation.z:.1f})" for o in objs)
        print(f"t={f / FPS:5.2f}s  {row}", flush=True)


def save_blend(path):
    """Save the scene as a .blend so the user can open it in Blender, press Space and watch the camera move
    (Numpad 0 = camera view). Handy to show or tweak the shot by hand."""
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
    print("BLEND", path, flush=True)


def report(events):
    """Print the event timeline (seconds) to paste into the video-model prompt. Compute every value from the
    animation (first_frame(...)/FPS, the frames you passed to slide(), ...) - never type a guessed time."""
    print("TIMELINE (s): " + "; ".join(f"{k} {v}" for k, v in events.items()), flush=True)
