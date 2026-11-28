import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "char_ranger"
reset_scene(); seed(77)
# Character faces +Y in Blender (= -Z forward in Godot, matching RangerController). Right hand = +X.
parts = []
def part(name, bm, pal, bone, bevel=0.03, displace=None, solidify=None, mat=None):
    ob = new_obj(name, bm, pal, mat=mat); ob["bone"] = bone if isinstance(bone, str) else "__fn__"
    stack(ob, bevel=bevel, displace=displace, solidify=solidify); parts.append(ob)
    if not isinstance(bone, str): BONE_FN[name + "_baked"] = bone
    return ob
BONE_FN = {}
HIP = 0.74

# ---- boots: chunky, toe forward, slightly turned out
for side, bone in ((-1, "leg_l"), (1, "leg_r")):
    x = 0.095 * side
    bm = blob((x, 0.035, 0.065), (0.068, 0.125, 0.075), subdiv=2, lump=0.06, seed_off=side, flat_bottom=0.75)
    transform(bm, Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(-6 * side), 4, "Z") @ Matrix.Translation((-x, 0, 0)))
    part(f"boot_{bone}", bm, "timber", bone)
    part(f"bootcuff_{bone}", tube([(x, 0.0, 0.1), (x, 0.0, 0.25)], 0.066, n=10, radius_fn=lambda s, th: 0.07 - 0.008 * s), "timber", bone)
    # trousers (mostly under the cloak, read between hem and boot)
    part(f"trouser_{bone}", tube([(x, 0.0, 0.22), (x * 1.05, 0.0, 0.5), (x * 1.0, 0.0, HIP + 0.03)], 0.075, n=10,
         radius_fn=lambda s, th: 0.07 + 0.02 * s), "slate", bone)

# ---- torso / tunic + belt
bm = lathe(lambda t: (0.165, 0.13), [(1.0, 0.68), (1.05, 0.85), (1.12, 1.0), (1.0, 1.12), (0.55, 1.19, (0, 0), 1.2)], n=16)
part("torso", bm, "sage", lambda co: {"spine": smoothstep(0.78, 0.9, co.z), "pelvis": 1 - smoothstep(0.78, 0.9, co.z)})
belt = [Vector((math.cos(t) * 0.18, math.sin(t) * 0.145, HIP + 0.01 + 0.012 * math.sin(t))) for t in [i * 2 * math.pi / 20 for i in range(21)]]
part("belt", tube(belt, 0.022, n=6, cap=False, flatten=(0.6, 1.4)), "timber", "pelvis")

# ---- long draped cloak: open at the front (gap widens toward the hem), soft folds, slight wind lag at the back
def cloak_rings():
    levels = [  # z, rx, ry, gap half-angle (deg), fold depth
        (1.165, 0.16, 0.13, 14, 0.0), (1.09, 0.245, 0.175, 18, 0.004), (0.98, 0.235, 0.18, 22, 0.008),
        (0.84, 0.235, 0.19, 27, 0.012), (0.68, 0.255, 0.21, 33, 0.016), (0.52, 0.28, 0.23, 38, 0.02), (0.37, 0.30, 0.25, 42, 0.024)]
    rings = []; N = 26
    for z, rx, ry, gap, fold in levels:
        g = math.radians(gap); a0 = math.pi / 2 + g; a1 = math.pi / 2 + 2 * math.pi - g
        pts = []
        for i in range(N):
            t = a0 + (a1 - a0) * i / (N - 1)
            f = 1 + fold * 6 * math.sin(9 * t + 0.6) + fold * 3 * math.sin(5 * t + 1.7)
            back = max(0, -math.sin(t))  # cloak trails a touch behind the walker
            zz = z + (0.03 if z < 0.4 else 0) * math.sin(7 * t) - 0.025 * back * (1.2 - z)
            pts.append(Vector((math.cos(t) * rx * f, math.sin(t) * ry * f - 0.025 * back * (1.2 - z), zz)))
        rings.append(pts)
    return rings
bm = loft(cloak_rings(), closed=False)
def cloak_w(co):
    if co.z >= 0.98: return {"spine": 1.0}
    if co.z >= HIP: k = smoothstep(HIP, 0.98, co.z); return {"spine": k, "pelvis": 1 - k}
    legshare = 0.45 * smoothstep(HIP, 0.38, co.z)
    side = "leg_r" if co.x > 0 else "leg_l"
    sidek = min(1.0, abs(co.x) / 0.12)
    return {"pelvis": 1 - legshare * sidek, side: legshare * sidek}
part("cloak", bm, "linen", cloak_w, solidify=0.022)

# ---- dark timber mantle (shoulder capelet) with a scalloped hem
mrings = []
for z, rx, ry in ((1.19, 0.12, 0.11), (1.16, 0.2, 0.16), (1.1, 0.27, 0.2), (1.0, 0.285, 0.215), (0.93, 0.29, 0.22)):
    mrings.append([Vector((math.cos(t) * rx * (1 + 0.03 * math.sin(7 * t)), math.sin(t) * ry, z + (0.025 * math.sin(7 * t + 1) if z < 0.95 else 0)))
                   for t in [i * 2 * math.pi / 28 for i in range(28)]])
part("mantle", loft(mrings, cap_start=False, cap_end=True), "timber", "spine", solidify=0.02)

# ---- head: face carved in pale limestone, framed by a draped hood that falls back to a soft point
part("face", blob((0, 0.045, 1.31), (0.088, 0.085, 0.108), subdiv=2, lump=0.03), "limestone", "head")
part("nose", blob((0, 0.128, 1.305), (0.018, 0.022, 0.026), subdiv=1, lump=0.0), "limestone", "head")
for side in (-1, 1):
    part(f"eye_{side}", blob((0.035 * side, 0.12, 1.335), (0.011, 0.007, 0.013), subdiv=1, lump=0.0), "iron", "head", bevel=0.03)
hood = blob((0, -0.03, 1.335), (0.122, 0.13, 0.15), subdiv=3, lump=0.03, seed_off=3)
def hood_shape(co):
    rel = co - Vector((0, -0.03, 1.335))
    if rel.y < -0.02 and rel.z > -0.05:  # soft point falling back
        k = (-rel.y - 0.02) / 0.13
        co.y -= 0.06 * k * k; co.z += 0.02 * k - 0.04 * k * k * (rel.z < 0.05)
    if rel.z < -0.09: co.z = 1.335 - 0.09 + (rel.z + 0.09) * 0.5; co.x *= 1.0 + 0.6 * min(1, (-rel.z - 0.09) / 0.05)  # drape onto the mantle
    return co
push(hood, hood_shape)
# open the face: delete faces looking forward through the face area
hood.normal_update()
kill = [f for f in hood.faces if f.calc_center_median().y > 0.0 and (f.calc_center_median().x / 0.092) ** 2
        + ((f.calc_center_median().z - 1.31) / 0.125) ** 2 < 1.0]
bmesh.ops.delete(hood, geom=kill, context="FACES")
part("hood", hood, "timber", "head", solidify=0.018)
rim = [Vector((math.cos(t) * 0.097, 0.07 - 0.03 * math.cos(t) ** 2, 1.315 + math.sin(t) * 0.128)) for t in [i * 2 * math.pi / 22 for i in range(23)]]
part("hood_rim", tube(rim, 0.018, n=6, cap=False), "linen", "head")

# ---- arms in wide linen sleeves, mitten hands
for side, bone in ((-1, "arm_l"), (1, "arm_r")):
    sx = 0.265 * side
    part(f"sleeve_{bone}", tube([(0.23 * side, -0.01, 1.11), (sx, 0.0, 0.95), (sx + 0.012 * side, 0.03, 0.82)], 0.06, n=10,
         radius_fn=lambda s, th: 0.058 + 0.014 * s ** 2), "linen", bone, solidify=None)
    part(f"cuff_{bone}", tube([(sx + 0.013 * side, 0.032, 0.835), (sx + 0.014 * side, 0.035, 0.805)], 0.072, n=10), "timber", bone)
    part(f"hand_{bone}", blob((sx + 0.012 * side, 0.04, 0.765), (0.04, 0.045, 0.052), subdiv=2, lump=0.05), "limestone", bone)

# ---- chunky canvas pack with dark straps and a terracotta bedroll lashed on top
def rrect(w, d, p=4.0):
    return lambda t: (w / (abs(math.cos(t)) ** p + abs(math.sin(t)) ** p) ** (1 / p),
                      d / (abs(math.cos(t)) ** p + abs(math.sin(t)) ** p) ** (1 / p))
bm = lathe(rrect(0.17, 0.1), [(0.9, 0.8), (1.0, 0.84), (1.04, 1.0), (1.0, 1.16), (0.85, 1.205), (0.4, 1.215, (0, 0), 1.22)], n=20, center=(0, -0.255, 0))
part("pack", bm, "ash", "pack", displace=None)
bm = lathe(rrect(0.165, 0.035), [(1.0, 1.06), (1.04, 1.14), (0.95, 1.215, (0, 0.01))], n=16, center=(0, -0.15, 0), top_fan=False)
part("pack_flap", bm, "timber", "pack", solidify=0.015)
bm = lathe(rrect(0.12, 0.03), [(1.0, 0.86), (1.0, 0.98), (0.8, 1.0, (0, 0), 1.005)], n=14, center=(0, -0.36, 0))
part("pack_pocket", bm, "ash", "pack")
bed = [(-0.22, -0.25, 1.29), (0.0, -0.255, 1.295), (0.22, -0.25, 1.288)]
part("bedroll", tube(bed, 0.075, n=14, jitter=0.03), "terracotta", "pack")
for x in (-0.13, 0.13):
    strap = [Vector((x + 0.0 * math.cos(t), -0.25 + 0.083 * math.cos(t), 1.292 + 0.083 * math.sin(t))) for t in [i * 2 * math.pi / 14 for i in range(15)]]
    part(f"bedstrap_{x}", tube(strap, 0.011, n=5, cap=False, flatten=(2.0, 0.7)), "timber", "pack")
for side in (-1, 1):  # shoulder straps run over the mantle and down the chest to the belt
    pts = [(0.1 * side, -0.17, 1.2), (0.12 * side, -0.02, 1.215), (0.12 * side, 0.12, 1.12), (0.12 * side, 0.17, 0.98), (0.12 * side, 0.165, 0.86), (0.115 * side, 0.155, HIP + 0.02)]
    part(f"strap_{side}", tube(pts, 0.016, n=5, flatten=(1.6, 0.6)), "timber", "spine")

# ---- small wrought-iron lantern clipped at the right hip (swings on lantern_socket)
LX, LY, LT = 0.135, 0.235, 0.69
part("hip_hook", tube([(0.115, 0.165, HIP + 0.015), (0.13, 0.22, HIP + 0.01), (LX, LY, LT + 0.015)], 0.007, n=5), "iron", "lantern_socket")
part("hip_lantern_roof", lathe(lambda t: (0.042, 0.042), [(1.0, LT - 0.035), (0.5, LT - 0.005), (0.15, LT, (0, 0), LT + 0.006)], n=4, center=(LX, LY, 0)), "iron", "lantern_socket")
part("hip_lantern_base", lathe(lambda t: (0.038, 0.038), [(1.0, LT - 0.135), (1.0, LT - 0.12)], n=4, center=(LX, LY, 0), top_fan=False), "iron", "lantern_socket")
for k in range(4):
    a = math.radians(45 + 90 * k)
    part(f"hip_bar_{k}", tube([(LX + math.cos(a) * 0.034, LY + math.sin(a) * 0.034, LT - 0.125), (LX + math.cos(a) * 0.034, LY + math.sin(a) * 0.034, LT - 0.032)], 0.005, n=4), "iron", "lantern_socket")
part("hip_glass", lathe(lambda t: (0.026, 0.026), [(1.0, LT - 0.118), (1.0, LT - 0.045), (0.4, LT - 0.04, (0, 0), LT - 0.038)], n=8, center=(LX, LY, 0)), "flame", "lantern_socket")

# ---- bake: rigid-ish skin weights per part (cloak/torso blend), normalise to exactly 1.5 m
def bones_of(ob):
    return ob["bone"] if ob["bone"] != "__fn__" else BONE_FN[ob.name + "_baked"]
mesh = bake_parts(parts, ASSET, bones_of=bones_of, ao_dist=0.12, ao_strength=0.45)
mn, mx = dims(mesh); S = 1.5 / (mx.z - mn.z)
mesh.data.transform(Matrix.Scale(S, 4) @ Matrix.Translation((0, 0, -mn.z)))  # boot soles exactly on z=0
BONES = [
    ("root", (0, 0, 0), (0, 0.2, 0), None),
    ("pelvis", (0, 0, HIP), (0, 0, 0.88), "root"),
    ("spine", (0, 0, 0.88), (0, 0, 1.17), "pelvis"),
    ("head", (0, 0.0, 1.19), (0, 0.0, 1.47), "spine"),
    ("arm_l", (-0.235, 0, 1.11), (-0.275, 0.03, 0.78), "spine"),
    ("arm_r", (0.235, 0, 1.11), (0.275, 0.03, 0.78), "spine"),
    ("leg_l", (-0.095, 0, HIP), (-0.095, 0.0, 0.07), "pelvis"),
    ("leg_r", (0.095, 0, HIP), (0.095, 0.0, 0.07), "pelvis"),
    ("pack", (0, -0.2, 0.9), (0, -0.2, 1.2), "spine"),
    ("lantern_socket", (LX, LY, LT + 0.02), (LX, LY, LT - 0.12), "pelvis"),
]
rig = make_armature(ASSET, BONES, scale=S)
bind(mesh, rig)

X = (1, 0, 0); Z = (0, 0, 1)
def idle(f):  # 48 frames: slow breath, a gentle look around, lantern barely swaying
    t = 2 * math.pi * f / 48
    return {
        "pelvis": ([], (0, 0, -0.004 * (1 - math.cos(t)) * S)),
        "spine": ([(X, -1.5 - 1.2 * math.sin(t))], None),
        "head": ([(Z, 5 * math.sin(t * 0.5) ** 3), (X, 1.0 * math.sin(t))], None),
        "arm_l": ([(X, 1.5 * math.sin(t + 0.4)), ((0, 1, 0), -2)], None),
        "arm_r": ([(X, 1.5 * math.sin(t + 0.7)), ((0, 1, 0), 2)], None),
        "pack": ([(X, -0.8 * math.sin(t))], None),
        "lantern_socket": ([(X, 2.0 * math.sin(t + 1.0))], None),
    }
def walk(f):  # 24 frames = one full stride cycle (two steps), calm ~0.9 m/s, no side-to-side roll
    t = 2 * math.pi * f / 24
    sw = math.sin(t)
    return {
        "pelvis": ([(Z, 3.0 * sw)], (0, 0, (-0.036 * sw * sw + 0.004) * S)),
        "spine": ([(X, -4.0 + 0.8 * math.cos(2 * t)), (Z, -2.2 * sw)], None),
        "head": ([(X, 1.5 - 0.8 * math.cos(2 * t)), (Z, -0.8 * sw)], None),
        "leg_l": ([(X, 21 * sw)], None),
        "leg_r": ([(X, -21 * sw)], None),
        "arm_l": ([(X, -13 * sw + 3), ((0, 1, 0), -2)], None),
        "arm_r": ([(X, 13 * sw + 3), ((0, 1, 0), 2)], None),
        "pack": ([(X, 1.6 * math.cos(2 * t + 0.6))], None),
        "lantern_socket": ([(X, -7 * math.sin(t - 0.9)), (Z, 2 * math.cos(t))], None),
    }
a_walk = bake_action(rig, "walk", 24, walk)
a_idle = bake_action(rig, "idle", 48, idle)
rig.animation_data.action = a_idle
bpy.context.scene.frame_set(0)
save_blend(ASSET); export_glb(ASSET, [rig, mesh])
report(ASSET, mesh, extra=f"bones={len(rig.data.bones)} clips=idle,walk scale={S:.4f}")
def hook(i):
    rig.animation_data.action = a_walk if i == 2 else a_idle
    bpy.context.scene.frame_set(6 if i == 2 else 0)
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh], view_hook=hook, closeup_focus=(Vector((0, 0, 0.78)), 4.6), notes="  C = walk frame 6", yaw_offset=180)
    rig.animation_data.action = a_idle; bpy.context.scene.frame_set(0); save_blend(ASSET)
