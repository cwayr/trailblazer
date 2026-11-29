"""Archived procedural/code-built char_dog (superseded by the official CC0 Quaternius husky).

Run explicitly: blender -b --factory-startup -P tools/blender/build_char_dog_codebuilt.py
Writes art_src/blend/char_dog_codebuilt.blend and assets/models/char_dog_codebuilt.glb — does not overwrite the official dog.
"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "char_dog_codebuilt"
reset_scene(); seed(88)
# Dog faces +Y in Blender (= -Z forward in Godot). Left = -X.
parts = []; BONE_FN = {}
def part(name, bm, pal, bone, bevel=0.03, solidify=None):
    ob = new_obj(name, bm, pal); stack(ob, bevel=bevel, solidify=solidify); parts.append(ob)
    ob["bone"] = bone if isinstance(bone, str) else "__fn__"
    if not isinstance(bone, str): BONE_FN[name + "_baked"] = bone
    return ob

# ---- stocky barrel body (terracotta), deep chest, slightly tucked waist
body_path = [(0, -0.25, 0.375), (0, -0.16, 0.38), (0, -0.04, 0.375), (0, 0.08, 0.385), (0, 0.18, 0.395), (0, 0.235, 0.40)]
def body_r(s, th):
    prof = [0.105, 0.13, 0.124, 0.136, 0.146, 0.118][min(int(s * 5 + 0.5), 5)]
    belly = 1.0 + 0.12 * max(0, -math.sin(th)) * (0.4 + s)  # deeper under the chest
    return prof * belly
part("body", tube(body_path, 0.12, n=14, radius_fn=body_r, flatten=(0.88, 1.0), jitter=0.04), "terracotta", "body")
# cream chest bib and belly
part("chest", blob((0, 0.215, 0.33), (0.085, 0.07, 0.1), subdiv=2, lump=0.08, seed_off=2), "cream", "body")
part("belly", blob((0, 0.02, 0.29), (0.07, 0.17, 0.045), subdiv=2, lump=0.05), "cream", "body")
# neck blends body -> head
part("neck", tube([(0, 0.17, 0.42), (0, 0.24, 0.47), (0, 0.29, 0.5)], 0.08, n=12, radius_fn=lambda s, th: 0.085 - 0.012 * s, flatten=(0.9, 1.0)),
     "terracotta", lambda co: {"head": smoothstep(0.2, 0.29, co.y), "body": 1 - smoothstep(0.2, 0.29, co.y)})

# ---- head: broad skull, clear tapering cream snout, dark nose, eyes, floppy ears
part("skull", blob((0, 0.315, 0.52), (0.088, 0.092, 0.082), subdiv=2, lump=0.05, seed_off=4), "terracotta", "head")
part("snout", tube([(0, 0.35, 0.5), (0, 0.42, 0.488), (0, 0.465, 0.48)], 0.045, n=12,
     radius_fn=lambda s, th: (0.047 - 0.012 * s) * (1.0 - 0.15 * max(0, math.sin(th))), flatten=(1.0, 0.85)), "cream", "head")
part("nose", blob((0, 0.47, 0.492), (0.022, 0.016, 0.016), subdiv=1, lump=0.0), "iron", "head")
for side in (-1, 1):
    part(f"eye_{side}", blob((0.04 * side, 0.385, 0.537), (0.012, 0.008, 0.012), subdiv=1, lump=0.0), "iron", "head")
    # floppy ear: flattened teardrop hanging from the top of the skull, swinging on its own bone
    ear = blob((0.0, 0.0, -0.055), (0.016, 0.042, 0.065), subdiv=2, lump=0.04, seed_off=side)
    push(ear, lambda co: Vector((co.x, co.y * (0.8 + 0.4 * max(0, -co.z) / 0.12), co.z)))
    transform(ear, Matrix.Translation((0.083 * side, 0.305, 0.565)) @ Matrix.Rotation(math.radians(14 * side), 4, "Y"))
    part(f"ear_{side}", ear, "terracotta", "ear_r" if side > 0 else "ear_l")

# ---- legs: chunky, cream socks + paws; back legs with a hock bend
for side in (-1, 1):
    sname = "r" if side > 0 else "l"
    fx = 0.068 * side
    part(f"leg_f{sname}", tube([(fx, 0.155, 0.36), (fx, 0.16, 0.2), (fx * 1.03, 0.17, 0.09)], 0.042, n=10,
         radius_fn=lambda s, th: 0.052 - 0.012 * s), "terracotta", f"leg_f{sname}")
    part(f"sock_f{sname}", tube([(fx * 1.03, 0.17, 0.11), (fx * 1.03, 0.172, 0.035)], 0.041, n=10), "cream", f"leg_f{sname}")
    part(f"paw_f{sname}", blob((fx * 1.03, 0.185, 0.022), (0.043, 0.05, 0.026), subdiv=2, lump=0.05, flat_bottom=0.9), "cream", f"leg_f{sname}")
    bx = 0.072 * side
    part(f"thigh_b{sname}", blob((bx, -0.2, 0.32), (0.058, 0.082, 0.095), subdiv=2, lump=0.05), "terracotta", f"leg_b{sname}")
    part(f"leg_b{sname}", tube([(bx, -0.19, 0.33), (bx, -0.235, 0.18), (bx, -0.215, 0.09)], 0.04, n=10,
         radius_fn=lambda s, th: 0.05 - 0.012 * s), "terracotta", f"leg_b{sname}")
    part(f"sock_b{sname}", tube([(bx, -0.215, 0.11), (bx, -0.21, 0.035)], 0.040, n=10), "cream", f"leg_b{sname}")
    part(f"paw_b{sname}", blob((bx, -0.198, 0.022), (0.042, 0.05, 0.026), subdiv=2, lump=0.05, flat_bottom=0.9), "cream", f"leg_b{sname}")

# ---- tail: thick at the root, curving up and back, cream tip
tail = [(0, -0.255, 0.41), (0, -0.31, 0.44), (0, -0.355, 0.48), (0, -0.38, 0.525), (0, -0.385, 0.55)]
part("tail", tube(tail, 0.03, n=10, radius_fn=lambda s, th: 0.034 - 0.016 * s), "terracotta",
     lambda co: {"tail": smoothstep(-0.25, -0.29, co.y), "body": 1 - smoothstep(-0.25, -0.29, co.y)})
part("tail_tip", blob((0, -0.386, 0.555), (0.02, 0.02, 0.03), subdiv=2, lump=0.03), "cream", "tail")

def bones_of(ob):
    return ob["bone"] if ob["bone"] != "__fn__" else BONE_FN[ob.name + "_baked"]
mesh = bake_parts(parts, ASSET, bones_of=bones_of, ao_dist=0.07, ao_strength=0.4)
mn, mx = dims(mesh); S = 0.60 / mx.z
mesh.data.transform(Matrix.Scale(S, 4))
BONES = [
    ("root", (0, 0, 0), (0, 0.12, 0), None),
    ("body", (0, -0.2, 0.37), (0, 0.18, 0.39), "root"),
    ("head", (0, 0.25, 0.46), (0, 0.36, 0.56), "body"),
    ("ear_l", (-0.08, 0.305, 0.57), (-0.09, 0.305, 0.46), "head"),
    ("ear_r", (0.08, 0.305, 0.57), (0.09, 0.305, 0.46), "head"),
    ("tail", (0, -0.255, 0.41), (0, -0.37, 0.53), "body"),
    ("leg_fl", (-0.068, 0.155, 0.35), (-0.07, 0.175, 0.03), "body"),
    ("leg_fr", (0.068, 0.155, 0.35), (0.07, 0.175, 0.03), "body"),
    ("leg_bl", (-0.072, -0.2, 0.34), (-0.072, -0.205, 0.03), "body"),
    ("leg_br", (0.072, -0.2, 0.34), (0.072, -0.205, 0.03), "body"),
]
rig = make_armature(ASSET, BONES, scale=S)
bind(mesh, rig)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PITCH = 32
def idle_sit(f):  # 48 frames: settled sit, slow breathing, unhurried look-around, lazy tail sweep on the ground
    t = 2 * math.pi * f / 48
    return {
        "root": ([], (0, 0, -0.262 * S)),
        "body": ([(X, PITCH + 0.8 * math.sin(t))], None),
        "head": ([(X, -PITCH + 6 + 1.5 * math.sin(t + 0.5)), (Z, 9 * math.sin(t * 0.5) ** 3)], None),
        "ear_l": ([(X, 3 * math.sin(t + 1)), (Y, -3)], None),
        "ear_r": ([(X, 3 * math.sin(t + 1.3)), (Y, 3)], None),
        "tail": ([(X, -55), (Z, 12 * math.sin(t))], None),
        "leg_fl": ([(X, -PITCH + 8)], None), "leg_fr": ([(X, -PITCH + 8)], None),
        "leg_bl": ([(X, 48)], None), "leg_br": ([(X, 48)], None),
    }
def trot(f):  # 24 frames = two trot cycles (diagonal pairs), steady and grounded
    t = 2 * math.pi * f / 12
    a = math.sin(t)
    return {
        "root": ([], (0, 0, (-0.006 + 0.008 * math.cos(2 * t)) * S)),
        "body": ([(X, 1.2 * math.cos(2 * t + 0.5))], None),
        "head": ([(X, -1.6 * math.cos(2 * t + 0.9))], None),
        "ear_l": ([(X, 6 * math.cos(2 * t + 1.6))], None),
        "ear_r": ([(X, 6 * math.cos(2 * t + 1.9))], None),
        "tail": ([(X, -6), (Z, 9 * math.sin(t + 0.8))], None),
        "leg_fl": ([(X, 24 * a)], None), "leg_br": ([(X, 22 * a)], None),
        "leg_fr": ([(X, -24 * a)], None), "leg_bl": ([(X, -22 * a)], None),
    }
a_trot = bake_action(rig, "trot", 24, trot)
a_sit = bake_action(rig, "idle_sit", 48, idle_sit)
rig.animation_data.action = a_sit; bpy.context.scene.frame_set(0)
save_blend(ASSET); export_glb(ASSET, [rig, mesh])
report(ASSET, mesh, extra=f"bones={len(rig.data.bones)} clips=idle_sit,trot scale={S:.4f}")
def hook(i):
    rig.animation_data.action = a_trot if i in (0, 2) else a_sit
    bpy.context.scene.frame_set(3 if i in (0, 2) else 0)
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh], view_hook=hook, closeup_focus=(Vector((0, 0, 0.3)), 2.0), yaw_offset=180 + 45,
                 notes="  A/C = trot frame 3, B/D = idle_sit")
    rig.animation_data.action = a_sit; bpy.context.scene.frame_set(0); save_blend(ASSET)
