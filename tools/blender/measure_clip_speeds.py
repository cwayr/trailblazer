"""Measure planted foot/toe ground speed and evaluated mesh height for character GLBs.

For an in-place locomotor clip, the planted foot sliding backward *is* the clip's
ground speed (m/s). A marker is planted when its world height is within CONTACT_EPS
of that marker's per-clip minimum. Speed is the mean |dY/dt| along each contact
window (Y is the character's forward axis after a glTF import into Blender, Z-up).

Contact epsilon defaults to 2 mm, which reproduces Trailblazer Dev's reported
dog-toe numbers (trot FFB.L = 1.107, sniff FF.L = 0.353) and the idle_sit mesh
dip of -0.038 m. A wider 12 mm window is also printed for the ranger, where it
matches the reported walk speed of 0.747 m/s (ball_l = 0.750).

Usage (from the repo root):
  blender -b --factory-startup -P tools/blender/measure_clip_speeds.py -- \\
      assets/models/char_ranger.glb assets/models/char_dog.glb
  SPEED_JSON=art_src/clip_speeds/speeds_after.json blender -b --factory-startup \\
      -P tools/blender/measure_clip_speeds.py -- assets/models/char_ranger.glb assets/models/char_dog.glb
"""
import sys, os, json, bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FPS = 24
CONTACT_EPS = float(os.environ.get("CONTACT_EPS", "0.002"))
WIDE_EPS = float(os.environ.get("WIDE_EPS", "0.012"))

MARKERS = {
    "char_ranger": ["ball_l", "ball_r", "foot_l", "foot_r"],
    "char_dog": ["FF.L", "FF.R", "FFB.L", "FFB.R"],
}
# Primary markers used in the summary table (the ones Dev quoted).
PRIMARY = {
    "char_ranger": ["ball_l", "ball_r"],
    "char_dog": ["FF.L", "FF.R", "FFB.L", "FFB.R"],
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    return sc


def clip_name(act_name):
    # glTF import suffixes the rig name: walk_char_ranger_rig -> walk
    for suf in ("_char_ranger_rig", "_char_dog_rig"):
        if act_name.endswith(suf):
            return act_name[: -len(suf)]
    return act_name


def world_head(rig, name):
    pb = rig.pose.bones[name]
    return (rig.matrix_world @ pb.matrix).to_translation().copy()


def eval_mesh_z(meshes):
    deps = bpy.context.evaluated_depsgraph_get()
    zmin, zmax = 1e9, -1e9
    for m in meshes:
        ev = m.evaluated_get(deps)
        me = ev.to_mesh()
        mw = ev.matrix_world
        for v in me.vertices:
            z = (mw @ v.co).z
            if z < zmin:
                zmin = z
            if z > zmax:
                zmax = z
        ev.to_mesh_clear()
    return zmin, zmax


def contact_windows(zs, eps):
    zmin = min(zs)
    planted = [z <= zmin + eps for z in zs]
    n = len(planted)
    wins, i = [], 0
    while i < n:
        if not planted[i]:
            i += 1
            continue
        j = i
        while j < n and planted[j]:
            j += 1
        wins.append((i, j - 1))
        i = j
    if len(wins) >= 2 and planted[0] and planted[-1]:
        a0, a1 = wins[0]
        b0, b1 = wins[-1]
        wins = wins[1:-1] + [((b0, b1), (a0, a1))]
    return wins, zmin


def window_frames(win, n):
    if isinstance(win[0], tuple):
        (b0, b1), (a0, a1) = win
        return list(range(b0, b1 + 1)) + list(range(a0, a1 + 1))
    a, b = win
    return list(range(a, b + 1))


def mean_speed(ys, frames, n, fps):
    if len(frames) < 2:
        return None, 0.0, 0.0
    speeds, travel = [], 0.0
    for i in range(len(frames) - 1):
        a, b = frames[i], frames[i + 1]
        dt = ((b - a) % n) / fps
        if dt <= 0:
            dt = 1.0 / fps
        dy = ys[b] - ys[a]
        speeds.append(abs(dy) / dt)
        travel += abs(dy)
    dur = (len(frames) - 1) / fps
    return (sum(speeds) / len(speeds) if speeds else 0.0), travel, dur


def speeds_for(ys, zs, eps, fps):
    n = len(ys)
    use_ys, use_zs, n_use = ys, zs, n
    if n >= 2 and abs(ys[-1] - ys[0]) < 1e-5 and abs(zs[-1] - zs[0]) < 1e-5:
        use_ys, use_zs, n_use = ys[:-1], zs[:-1], n - 1
    wins, zlo = contact_windows(use_zs, eps)
    details = []
    for w in wins:
        fr = window_frames(w, n_use)
        sp, travel, dur = mean_speed(use_ys, fr, n_use, fps)
        if sp is None:
            continue
        details.append({"n": len(fr), "speed": sp, "travel": travel, "dur": dur})
    if not details:
        return None, details, zlo, n_use
    durs = [d["dur"] for d in details]
    wmean = sum(d["speed"] * d["dur"] for d in details) / (sum(durs) or 1)
    return wmean, details, zlo, n_use


def measure(path):
    sc = reset()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    rigs = [o for o in new if o.type == "ARMATURE"]
    meshes = [o for o in new if o.type == "MESH"
              and "Icosphere" not in o.name and "ico" not in o.name.lower()]
    if not rigs:
        print("NO RIG", path)
        return None
    rig = rigs[0]
    acts = list(bpy.data.actions)
    stem = os.path.splitext(os.path.basename(path))[0]
    bones = [b.name for b in rig.data.bones]
    marks = [m for m in MARKERS.get(stem, []) if m in bones]
    print(f"\n==== {path} ====")
    print(f"rig={rig.name} bones={len(bones)} meshes={[m.name for m in meshes]}")
    print(f"markers={marks}  contact_eps={CONTACT_EPS}m  wide_eps={WIDE_EPS}m")
    sc.frame_set(0)
    bpy.context.view_layer.update()
    z0 = eval_mesh_z(meshes)
    print(f"rest mesh Z [{z0[0]:.4f}, {z0[1]:.4f}]")

    rows = []
    for act in acts:
        name = clip_name(act.name)
        rig.animation_data_create()
        rig.animation_data.action = act
        start = int(round(act.frame_range[0]))
        end = int(round(act.frame_range[1]))
        frames = list(range(start, end + 1))
        period = max(1, end - start)
        series = {m: [] for m in marks}
        mesh_zs = []
        for f in frames:
            sc.frame_set(f)
            bpy.context.view_layer.update()
            for m in marks:
                p = world_head(rig, m)
                series[m].append((p.y, p.z))
            mesh_zs.append(eval_mesh_z(meshes))
        mzmin = min(z for z, _ in mesh_zs)
        mzmax = max(z for _, z in mesh_zs)
        print(f"\n  clip {name}: {period}f / {period / FPS:.3f}s   mesh Z [{mzmin:+.4f}, {mzmax:.4f}]")
        clip_row = {
            "clip": name, "frames": period, "seconds": period / FPS,
            "mesh_zmin": mzmin, "mesh_zmax": mzmax, "markers": {},
        }
        for m in marks:
            ys = [t[0] for t in series[m]]
            zs = [t[1] for t in series[m]]
            tight, d_t, zlo, _ = speeds_for(ys, zs, CONTACT_EPS, FPS)
            wide, d_w, _, _ = speeds_for(ys, zs, WIDE_EPS, FPS)
            yexc = max(ys) - min(ys)
            print(
                f"    {m:12s}  z=[{min(zs):.4f},{max(zs):.4f}]  Y-exc={yexc:.4f}  "
                f"v@{CONTACT_EPS*1000:.0f}mm={tight if tight is not None else float('nan'):.4f}  "
                f"v@{WIDE_EPS*1000:.0f}mm={wide if wide is not None else float('nan'):.4f}  "
                f"windows={len(d_t)}"
            )
            clip_row["markers"][m] = {
                "contact_speed": tight,
                "contact_speed_wide": wide,
                "zmin": min(zs), "zmax": max(zs), "y_exc": yexc,
                "windows": d_t, "windows_wide": d_w,
            }
        rows.append(clip_row)
    return {"file": path, "asset": stem, "markers": marks, "eps": CONTACT_EPS, "clips": rows}


def table(results):
    print("\n======== SUMMARY (contact eps = {:.1f} mm) ========".format(CONTACT_EPS * 1000))
    print(f"{'asset':<12} {'clip':<16} {'frames':>6} {'sec':>6} {'mesh_zmin':>10}  speeds (m/s)")
    for res in results:
        if not res:
            continue
        asset = res["asset"]
        prim = PRIMARY.get(asset, res["markers"])
        for c in res["clips"]:
            bits = []
            for m in prim:
                if m not in c["markers"]:
                    continue
                v = c["markers"][m]["contact_speed"]
                bits.append(f"{m}={v:.3f}" if v is not None else f"{m}=n/a")
            print(
                f"{asset:<12} {c['clip']:<16} {c['frames']:>6} {c['seconds']:>6.3f} "
                f"{c['mesh_zmin']:>+10.4f}  " + "  ".join(bits)
            )


def main():
    paths = ARGS or [
        "assets/models/char_ranger.glb",
        "assets/models/char_dog.glb",
    ]
    out = []
    for p in paths:
        if not os.path.isfile(p):
            print("MISSING", p)
            continue
        out.append(measure(p))
    table(out)
    dest = os.environ.get("SPEED_JSON", "art_src/clip_speeds/speeds.json")
    os.makedirs(os.path.dirname(os.path.abspath(dest)) or ".", exist_ok=True)
    with open(dest, "w") as f:
        json.dump(out, f, indent=2)
    print("\nWrote", dest)


if __name__ == "__main__":
    main()
