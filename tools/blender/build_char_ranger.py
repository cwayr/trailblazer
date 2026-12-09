"""Official char_ranger: Quaternius CC0 'Modular Character Outfits - Fantasy' Male Ranger on the
Universal Base Characters skeleton, restyled for Untitled Trailblazing Game.

Inputs (CC0, downloaded from quaternius.itch.io; not committed, set CC0_SRC to their folder):
  Male_Ranger.gltf  (Modular Character Outfits - Fantasy [Standard])
  Superhero_Male_FullBody.gltf  (Universal Base Characters [Standard]; only its head/eyes/brows are used)
  UAL1_Standard.glb  (Universal Animation Library [Standard]; Idle_Loop -> idle, Walk_Loop -> walk,
                     Walk_Loop (re-timed to ~1.05 m/s ground speed) -> walk, Walk_Loop (same stride, re-timed + hunch) -> walk_chilled,
                     Sitting_Idle_Loop -> rest_sit; whistle is hand-keyed from idle)

blender -b --factory-startup -P tools/blender/build_char_ranger.py [-- --no-render]

The previous procedural/code-built ranger is archived as
tools/blender/build_char_ranger_codebuilt.py and art_src/blend/char_ranger_codebuilt.blend.
"""
import sys, os, math, colorsys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
from diorama_lib import _merge_material_slots
import numpy as np
from mathutils import Quaternion

ASSET = "char_ranger"
SRC = os.environ.get("CC0_SRC", "/workspace/cc0_bases")
RANGER = f"{SRC}/quat_mcof/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/Male_Ranger.gltf"
UBC = f"{SRC}/quat_ubc/Universal Base Characters[Standard]/Base Characters/Godot - UE/Superhero_Male_FullBody.gltf"
UAL = f"{SRC}/quat_ual/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SKIN = os.environ.get("CC0_SKIN", "terracotta")
HEAD_SCALE = float(os.environ.get("CC0_HEAD", "1.25"))
HOODPAL = os.environ.get("CC0_HOOD", "linen")        # hood + shoulder cape swatch (linen | terracotta)
COATPAL = os.environ.get("CC0_COAT", "timber")
sc = reset_scene(); sc.render.fps = 24; seed(41)

def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

# ------------------------------------------------------------------ animations from UAL (same 65-bone skeleton)
# idle/walk are kept verbatim from Idle_Loop / Walk_Loop. The remaining clips are sourced and
# then tweaked later (after the extra socket bones exist): walk_chilled, work_swing, rest_sit, whistle.
ual = imp(UAL)
CLIPS = {
    "Idle_Loop_Armature": "idle",
    "Walk_Loop_Armature": "walk",
    "Sword_Attack_Armature": "work_swing",
    "Sitting_Idle_Loop_Armature": "rest_sit",
}
for src, dst in CLIPS.items():
    a = bpy.data.actions[src]; a.name = dst; a.use_fake_user = True
# walk_chilled starts as a placeholder copy of walk; it is rebuilt in finalize_clips from the re-timed walk.
ch = bpy.data.actions["walk"].copy(); ch.name = "walk_chilled"; ch.use_fake_user = True
KEEP = {"idle", "walk", "walk_chilled", "work_swing", "rest_sit"}
for a in list(bpy.data.actions):
    if a.name not in KEEP: bpy.data.actions.remove(a)
for o in ual: bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ ranger outfit
objs = imp(RANGER)
rig = next(o for o in objs if o.type == "ARMATURE"); rig.name = ASSET + "_rig"
for o in objs:
    if o.type == "MESH" and (o.name.startswith("Icosphere") or "Pauldron" in o.name):
        bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]

# ------------------------------------------------------------------ head, eyes, brows from the Universal Base Character
hb = imp(UBC)
hrig = next(o for o in hb if o.type == "ARMATURE")
off = (rig.matrix_world @ rig.data.bones["Head"].head_local) - (hrig.matrix_world @ hrig.data.bones["Head"].head_local)
for o in hb:
    if o.type != "MESH" or o.name.startswith("Icosphere"): continue
    if o.name.startswith("SuperHero"):
        gi = {g.index: g.name for g in o.vertex_groups}
        bm = bmesh.new(); bm.from_mesh(o.data); dl = bm.verts.layers.deform.active
        kill = [v for v in bm.verts if sum(w for g, w in v[dl].items() if gi[g] in ("Head", "neck_01")) < 0.5]
        bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(o.data); bm.free()
        o.name = "UBC_Head"
    mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = Matrix.Translation(off) @ mw
    for m in o.modifiers:
        if m.type == "ARMATURE": m.object = rig
    meshes.append(o)
for o in hb:
    if o.name in bpy.data.objects and (o.type != "MESH" or o.name.startswith("Icosphere")):
        bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ head scale (toward a sturdier figurine read)
def head_scale(o, k):
    if k == 1.0 or "Head" not in o.vertex_groups: return
    gH = o.vertex_groups["Head"].index; gN = o.vertex_groups["neck_01"].index if "neck_01" in o.vertex_groups else -1
    piv = o.matrix_world.inverted() @ (rig.matrix_world @ rig.data.bones["neck_01"].head_local.lerp(rig.data.bones["Head"].head_local, 0.6))
    for v in o.data.vertices:
        w = sum(g.weight for g in v.groups if g.group == gH) + 0.5 * sum(g.weight for g in v.groups if g.group == gN)
        w = min(1.0, w)
        if w > 0: v.co = piv + (v.co - piv) * (1 + (k - 1) * w)
def drop_small_islands(o, min_faces):
    """Delete tiny disconnected shells (rivets, buckles, toggles): visual noise at game distance and a big share of the tris."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); seen = set(); kill = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); isl = []
        while st:
            c = st.pop(); isl.append(c)
            for e in c.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        if len(isl) < min_faces: kill += isl
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(kill)
ISL_MIN = {"Arms_Bracer": 40, "Feet_Boots": 40, "_Body": 30, "Belt": 30}
for o in meshes:
    for k, n in ISL_MIN.items():
        if k in o.name: print("[CC0] dropped", drop_small_islands(o, n), "faces from", o.name)
for o in meshes: head_scale(o, HEAD_SCALE)

# ------------------------------------------------------------------ normalise: face +Y (Godot -Z), soles on z=0, 1.5 m, transforms applied
for o in meshes:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
def bounds(objs):
    lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi
lo, hi = bounds(meshes)
S = 1.5 / (hi.z - lo.z)
M = Matrix.Scale(S, 4) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0, 0, -lo.z))
for o in [rig] + meshes: o.matrix_world = M @ o.matrix_world
bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + meshes: o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for a in bpy.data.actions:  # bone-space translations scale with the rig
    for fc in a.fcurves:
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                kp.co[1] *= S; kp.handle_left[1] *= S; kp.handle_right[1] *= S
def bpos(n, tail=False):
    b = rig.data.bones[n]; return rig.matrix_world @ (b.tail_local if tail else b.head_local)
print("[CC0] scale", S, "bounds", bounds(meshes))

# ------------------------------------------------------------------ face: keep the Quaternius brows (Head-weighted, timber), pull the hood brim down over the forehead
brow = next(o for o in meshes if "Eyebrows" in o.name)
BROW_Z = sum(v.co.z for v in brow.data.vertices) / len(brow.data.vertices)
hood_o = next(o for o in meshes if "Head_Hood" in o.name)
hy = sum(v.co.y for v in hood_o.data.vertices) / len(hood_o.data.vertices)
BRIM_DROP, BRIM_FWD = float(os.environ.get("CC0_BRIM", "0.034")), 0.010
for v in hood_o.data.vertices:
    w = smoothstep(BROW_Z + 0.20, BROW_Z + 0.045, v.co.z) * smoothstep(hy + 0.02, hy + 0.09, v.co.y) * (1 - smoothstep(0.075, 0.13, abs(v.co.x)))
    if w > 0 and v.co.z > BROW_Z - 0.01:
        v.co.z -= BRIM_DROP * w; v.co.y += BRIM_FWD * w
hood_o.data.update()
print("[CC0] brow z", BROW_Z, "hood mean y", hy)

# ------------------------------------------------------------------ palette recolour: classify each face by the base texture, collapse UVs to palette cells
_px = {}
def tex_pixels(mat):
    img = None
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and "Normal" not in n.image.name and "ORM" not in n.image.name and "Rough" not in n.image.name:
                img = n.image; break
    if img is None: return None
    if img.name not in _px:
        a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a)
        _px[img.name] = a.reshape(img.size[1], img.size[0], 4)
    return _px[img.name]
def klass(rgb):
    h, s_, v = colorsys.rgb_to_hsv(*rgb[:3]); h *= 360
    if v > 0.55 and s_ < 0.22: return "metal"
    if v < 0.06: return "dark"
    if 55 < h < 190 and s_ > 0.10: return "green_light" if v > 0.30 else "green_dark"
    return "brown_light" if v > 0.42 else "brown_dark"
# part -> class -> palette swatch
BASE = {"metal": "iron", "dark": "timber", "green_light": "sage", "green_dark": "pine", "brown_light": "ash", "brown_dark": "timber"}
MAP = {
    "Head_Hood": {k: HOODPAL for k in BASE},
    "Body": {**BASE, "green_dark": "sage"},
    "Arms": {**BASE, "green_dark": "sage"},
    "Arms_Bracer": {**BASE, "green_light": "timber", "green_dark": "timber"},
    "Legs": {**BASE, "green_light": "ash", "green_dark": "ash"},
    "Feet_Boots": {**BASE, "green_light": "timber", "green_dark": "timber", "brown_light": "timber"},
    "Belt": {**BASE, "brown_light": "timber"},
    "UBC_Head": {k: SKIN for k in BASE},
    "Eyebrows": {k: "timber" for k in BASE},
    "Eyes": {**{k: "iron" for k in BASE}, "metal": "limestone"},
}
def map_for(o):
    for k, v in MAP.items():
        if k in o.name: return v
    return BASE
def recolour(o):
    me = o.data; uv = me.uv_layers[0].data if me.uv_layers else None
    mp = map_for(o); pals = []
    for poly in me.polygons:
        mat = me.materials[poly.material_index] if me.materials else None
        if mat and "Regular_Male" in mat.name: pals.append(SKIN); continue   # bare hands
        px = tex_pixels(mat)
        if px is None or uv is None: pals.append(mp["brown_dark"]); continue
        H, W = px.shape[:2]
        c = sum((uv[li].uv for li in poly.loop_indices), Vector((0, 0))) / poly.loop_total
        votes = {}
        for li in list(poly.loop_indices) + [None]:
            u_ = c if li is None else uv[li].uv.lerp(c, 0.35)
            x = int((u_.x % 1.0) * (W - 1)); y = int((u_.y % 1.0) * (H - 1))
            k = klass(px[y, x]); votes[k] = votes.get(k, 0) + (2 if li is None else 1)
        pals.append(mp[max(votes, key=votes.get)])
    return pals
FACE_PAL = {}
for o in meshes: FACE_PAL[o.name] = recolour(o)
def apply_palette(o, pals):
    me = o.data
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    while len(me.color_attributes): me.color_attributes.remove(me.color_attributes[0])
    if not me.uv_layers: me.uv_layers.new(name="UVMap")
    me.uv_layers[0].name = "UVMap"; uvd = me.uv_layers[0].data
    me.materials.clear(); me.materials.append(material("matte_world")); me.materials.append(material("matte_iron")); me.materials.append(material("matte_flame"))
    for poly, pal in zip(me.polygons, pals):
        cu, cv = cell_center_uv(pal)
        poly.material_index = 1 if pal == "iron" else (2 if pal == "flame" else 0)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvd[li].uv = (cu + 0.02 * math.sin(co.x * 37 + co.z * 11), cv + 0.02 * math.sin(co.y * 29 + co.z * 17))
        poly.use_smooth = True
for o in meshes: apply_palette(o, FACE_PAL[o.name])
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
for im in list(bpy.data.images):
    if im.users == 0: bpy.data.images.remove(im)

# ==================================================================== ACCESSORIES (added below)
ACC = []
# Accessories are modelled in the idle pose (arms down) against the posed body, weighted there,
# then pulled back to the rig's rest pose by inverting the linear-blend skinning, so they sit exactly
# as modelled in idle and deform with the same bones in walk.
from mathutils.bvhtree import BVHTree
rig.animation_data_create(); rig.animation_data.action = bpy.data.actions["idle"]; sc.frame_set(0)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
def posed_tree(names_ok):
    vs, fs = [], []
    for o in meshes:
        if not names_ok(o.name): continue
        e = o.evaluated_get(dg); m = e.to_mesh(); base = len(vs)
        vs += [e.matrix_world @ v.co for v in m.vertices]; fs += [[base + i for i in p.vertices] for p in m.polygons]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)
TORSO = posed_tree(lambda n: not any(k in n for k in ("Arms", "Eyes", "Eyebrows")))
WITHARMS = posed_tree(lambda n: not any(k in n for k in ("Eyes", "Eyebrows")))
PB = rig.pose.bones
def P(n, tail=False): return rig.matrix_world @ (PB[n].tail if tail else PB[n].head)
DEF = {pb.name: rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ rig.matrix_world.inverted() for pb in PB}
Z_PEL, Z_SP1, Z_SP3, Z_NECK = P("pelvis").z, P("spine_01").z, P("spine_03").z, P("neck_01").z
TH_L, TH_R = P("thigh_l"), P("thigh_r")
print("[CC0] posed landmarks pelvis", P("pelvis"), "spine3", P("spine_03"), "neck", P("neck_01"), "head", P("Head"),
      "thigh_l", TH_L, "knee_l", P("calf_l"), "hand_r", P("hand_r"), "upperarm_r", P("upperarm_r"))
belt = [o for o in meshes if "Belt" in o.name]
bz = []
for o in belt:
    e = o.evaluated_get(dg); m = e.to_mesh(); bz += [(e.matrix_world @ v.co) for v in m.vertices]; e.to_mesh_clear()
BELT_Z = sum(p.z for p in bz) / len(bz); BELT_ZMAX = max(p.z for p in bz)
hood = next(o for o in meshes if "Hood" in o.name); e = hood.evaluated_get(dg); m = e.to_mesh()
HOOD_ZMIN = min((e.matrix_world @ v.co).z for v in m.vertices); e.to_mesh_clear()
print("[CC0] belt z", BELT_Z, BELT_ZMAX, "hood zmin", HOOD_ZMIN)

def center_at(z):
    pts = [P("pelvis"), P("spine_01"), P("spine_02"), P("spine_03"), P("neck_01")]
    if z <= pts[0].z: return Vector((pts[0].x, pts[0].y, z))
    for a, b in zip(pts[:-1], pts[1:]):
        if z <= b.z:
            t = (z - a.z) / max(1e-6, b.z - a.z); c = a.lerp(b, t); return Vector((c.x, c.y, z))
    return Vector((pts[-1].x, pts[-1].y, z))
def hit_r(tree, theta, z, default=0.12):
    c = center_at(z); d = Vector((math.sin(theta), -math.cos(theta), 0))   # theta = 0 -> straight back (-Y)
    best = None
    # cast inward from outside so we get the outer surface
    org = c + d * 0.6
    loc, nrm, idx, dist = tree.ray_cast(org, -d, 0.6)
    if loc is None: return default
    return (loc - c).length

# ------------------------------------------------------------------ cloak: hangs from the shoulders behind the arms, hugs the back
CL_TOP = Z_NECK - 0.06             # tucked well under the mantle
CL_HEM = P("thigh_l").z - 0.17      # tunic length: mid-thigh, well clear of the knees
NA, NZ = 24, 32
def cl_span(t): return math.radians(74 + 14 * t)
ZS = [CL_TOP + (CL_HEM - CL_TOP) * (j / (NZ - 1)) for j in range(NZ)]
US = [-1 + 2 * i / (NA - 1) for i in range(NA)]
R = [[hit_r(TORSO, u * cl_span(j / (NZ - 1)), ZS[j]) for u in US] for j in range(NZ)]
# drape: below the shoulder blades cloth can only fall straight or outward, never tuck into the small of the back or between the legs
for j in range(1, NZ):
    if ZS[j] < Z_SP3:
        R[j] = [max(a, b) for a, b in zip(R[j], R[j - 1])]
for _ in range(3):   # soften along height and around
    R = [[(R[max(0, j - 1)][i] + 2 * R[j][i] + R[min(NZ - 1, j + 1)][i]) / 4 for i in range(NA)] for j in range(NZ)]
    R = [[(R[j][max(0, i - 1)] + 2 * R[j][i] + R[j][min(NA - 1, i + 1)]) / 4 for i in range(NA)] for j in range(NZ)]
rings = []
for j in range(NZ):
    t = j / (NZ - 1); z = ZS[j]; span = cl_span(t); c = center_at(min(z, Z_SP3))
    ring = []
    for i, u in enumerate(US):
        th = u * span
        off = 0.018 + 0.026 * t + 0.035 * t * t
        fold = (0.003 + 0.03 * t ** 1.2) * (0.5 + 0.5 * math.sin(6.0 * th + 0.8)) ** 2 + 0.008 * t * (0.5 + 0.5 * math.sin(11 * th + 2.1)) ** 2
        r = R[j][i] + off + fold + 0.012 * t * math.sin(3.0 * th + 1.1)
        hem = (0.03 * math.sin(2.2 * th + 0.6) + 0.01 * math.sin(6.0 * th + 1.3) - 0.018 * math.cos(th)) * smoothstep(0.82, 1.0, t)
        ring.append(Vector((c.x + math.sin(th) * r, c.y - math.cos(th) * r, z + hem)))
    rings.append(ring)
cloak = loft(rings, closed=False)
def cloak_w(co):
    z = co.z
    if z >= Z_SP3: return {"spine_03": 1.0}
    if z >= Z_SP1:
        k = smoothstep(Z_SP1, Z_SP3, z); return {"spine_03": k, "spine_02": 1 - k}
    if z >= Z_PEL:
        k = smoothstep(Z_PEL, Z_SP1, z); return {"spine_02": 0.5 * k, "spine_01": 0.5 * k + 0.5 * (1 - k), "pelvis": 0.5 * (1 - k)}
    k = 0.5 * smoothstep(Z_PEL, CL_HEM, z)
    s = smoothstep(TH_R.x, TH_L.x, co.x) if TH_L.x > TH_R.x else smoothstep(TH_L.x, TH_R.x, co.x)
    left = s if TH_L.x > TH_R.x else 1 - s
    return {"pelvis": 1 - k, "thigh_l": k * left, "thigh_r": k * (1 - left)}
APARTS = []
def apart(name, bm, pal, bone, bevel=0.012, solidify=None):
    ob = new_obj(name, bm, pal); ob["bone"] = "__fn__"; ob["wfn"] = name
    stack(ob, bevel=bevel, solidify=solidify); APARTS.append((ob, bone)); return ob
apart("cloak", cloak, COATPAL, cloak_w, solidify=0.012)

# ------------------------------------------------------------------ mantle: short timber capelet over the shoulders, V-open at the front
MT_TOP = HOOD_ZMIN + 0.03
MT_BOT = P("upperarm_r").z - 0.14
MA, MZ = 56, 12
def m_gap(t): return math.radians(14 + 24 * t)          # front V widens toward the hem
MZS = [MT_TOP + (MT_BOT - MT_TOP) * (j / (MZ - 1)) for j in range(MZ)]
MTH = [[-(math.pi - m_gap(j / (MZ - 1))) + 2 * (math.pi - m_gap(j / (MZ - 1))) * (i / (MA - 1)) for i in range(MA)] for j in range(MZ)]
RAW = [[max(hit_r(WITHARMS, MTH[j][i], zz) for zz in ([MZS[j] + dz for dz in (0, 0.03, 0.06) if MZS[j] + dz <= MT_TOP] or [MZS[j]])) for i in range(MA)] for j in range(MZ)]
for j in range(1, MZ):   # a capelet only falls outward
    RAW[j] = [max(a_, b_ * 0.97) for a_, b_ in zip(RAW[j], RAW[j - 1])]
def smooth2(G, n):
    for _ in range(n):
        G = [[(G[max(0, j - 1)][i] + 2 * G[j][i] + G[min(MZ - 1, j + 1)][i]) / 4 for i in range(MA)] for j in range(MZ)]
        G = [[(G[j][max(0, i - 1)] + 2 * G[j][i] + G[j][min(MA - 1, i + 1)]) / 4 for i in range(MA)] for j in range(MZ)]
    return G
SM = smooth2(RAW, 4); SM = [[max(a_, b_) for a_, b_ in zip(r1, r2)] for r1, r2 in zip(SM, RAW)]; SM = smooth2(SM, 3)
mrings = []
for j in range(MZ):
    t = j / (MZ - 1); z = MZS[j]; c = center_at(z); ring = []
    for i, th in enumerate(MTH[j]):
        off = 0.034 + 0.016 * t + 0.016 * t * t
        fold = (0.002 + 0.008 * t) * math.sin(9 * th + 0.4)
        r = SM[j][i] + off + max(0, fold)
        hem = (0.022 * math.sin(3 * th + 0.9) + 0.012 * math.sin(7 * th) - 0.015 * math.cos(th)) * t ** 2
        ring.append(Vector((c.x + math.sin(th) * r, c.y - math.cos(th) * r, z + hem)))
    mrings.append(ring)
mantle = loft(mrings, closed=False)
UA_L, UA_R = P("upperarm_l"), P("upperarm_r")
def mantle_w(co):
    ax = abs(co.x); sh = abs(UA_R.x)
    k = 0.35 * smoothstep(sh * 0.55, sh * 1.05, ax) * smoothstep(MT_TOP, MT_BOT, co.z)
    side_l = co.x * (UA_L.x) > 0
    d = {"spine_03": 1 - k}
    d["upperarm_l" if side_l else "upperarm_r"] = k
    return d
apart("mantle", mantle, HOODPAL, mantle_w, solidify=0.012)
# iron clasp where the mantle closes at the throat
cl_c = center_at(MT_TOP - 0.025); cl_r = hit_r(WITHARMS, math.pi, MT_TOP - 0.025) + 0.03
clasp = blob(Vector((cl_c.x, cl_c.y + cl_r, MT_TOP - 0.025)), (0.016, 0.008, 0.016), subdiv=2, lump=0.05)
apart("clasp", clasp, "iron", lambda co: {"spine_03": 1.0}, bevel=0.003)

# ------------------------------------------------------------------ pack: modest canvas sack on the back, timber flap, straps; terracotta bedroll lashed on top
def back_y(z, extra=0.0):   # outer cloak surface straight behind the spine at height z
    j = min(range(NZ), key=lambda k: abs(ZS[k] - z))
    return min(v.y for v in rings[j][NA // 2 - 2: NA // 2 + 2]) - 0.012 - extra
def cloak_pt(u, z, extra=0.0):   # point on the outer cloak surface; u in [-1, 1] across the cloak's span
    j = min(range(NZ), key=lambda k: abs(ZS[k] - z)); f = (u + 1) / 2 * (NA - 1); i0 = int(min(NA - 2, max(0, math.floor(f)))); a = f - i0
    p = rings[j][i0].lerp(rings[j][i0 + 1], a); c = center_at(min(z, Z_SP3)); d = Vector((p.x - c.x, p.y - c.y, 0)).normalized()
    return Vector((p.x, p.y, z)) + d * (0.012 + extra)
PK_BOT, PK_TOP = Z_PEL + 0.10, Z_SP3 + 0.02
PK_W, PK_D = 0.14, 0.062   # half-width, half-depth
PK_YB = min(back_y(z) for z in (PK_BOT, (PK_BOT + PK_TOP) / 2, PK_TOP)) + 0.006   # back face of pack rests on the cloak
PK_Y = PK_YB - PK_D
PK_X = center_at(PK_BOT).x
def rrect(w, d, p=3.2):
    return lambda t: (w * math.copysign(abs(math.cos(t)) ** (2 / p), math.cos(t)), d * math.copysign(abs(math.sin(t)) ** (2 / p), math.sin(t)))
H = PK_TOP - PK_BOT
pk = lathe(rrect(PK_W, PK_D), [(0.9, PK_BOT), (1.0, PK_BOT + 0.03), (1.02, PK_BOT + 0.35 * H), (0.98, PK_BOT + 0.8 * H), (0.9, PK_TOP - 0.01), (0.55, PK_TOP, (0, 0), PK_TOP + 0.004)], n=24, center=(PK_X, PK_Y, 0))
gauss_push(pk, (PK_X + 0.05, PK_Y - PK_D, PK_BOT + 0.3 * H), (0, -1, 0), 0.01, 0.06)
gauss_push(pk, (PK_X - 0.06, PK_Y - PK_D, PK_BOT + 0.65 * H), (0, -1, 0), 0.007, 0.05)
apart("pack", pk, "ash", lambda co: {"pack": 1.0}, bevel=0.01)
flap = lathe(rrect(PK_W * 1.05, PK_D * 1.08), [(1.0, PK_TOP - 0.07), (1.03, PK_TOP - 0.02), (0.96, PK_TOP + 0.012), (0.5, PK_TOP + 0.02, (0, 0), PK_TOP + 0.022)], n=24, center=(PK_X, PK_Y, 0))
for v in flap.verts:
    if v.co.y < PK_Y - PK_D * 0.4 and v.co.z < PK_TOP - 0.03: v.co.z -= 0.06 * max(0.0, 1 - abs(v.co.x - PK_X) / (PK_W * 1.1)) ** 0.6
apart("pack_flap", flap, "timber", lambda co: {"pack": 1.0}, bevel=0.008)
for sx in (-0.07, 0.07):
    pth = [(PK_X + sx, PK_Y + PK_D * 0.7, PK_TOP + 0.024), (PK_X + sx, PK_Y - PK_D * 0.6, PK_TOP + 0.024), (PK_X + sx, PK_Y - PK_D - 0.012, PK_TOP - 0.03),
           (PK_X + sx, PK_Y - PK_D - 0.014, PK_TOP - 0.10), (PK_X + sx, PK_Y - PK_D - 0.011, PK_TOP - 0.15)]
    apart(f"flapstrap_{sx}", tube(spline(pth, 5), 0.008, n=5, flatten=(1.8, 0.55)), "timber", lambda co: {"pack": 1.0}, bevel=0.004)
# bedroll on top of the flap
RR = 0.066; RZ = PK_TOP + 0.022 + RR - 0.006; RL = PK_W + 0.055
bed = [(PK_X - RL, PK_Y + 0.004, RZ + 0.004), (PK_X - RL / 3, PK_Y, RZ - 0.003), (PK_X + RL / 3, PK_Y + 0.002, RZ - 0.004), (PK_X + RL, PK_Y - 0.003, RZ + 0.003)]
apart("bedroll", tube(bed, RR, n=14, jitter=0.02, radius_fn=lambda s, th: RR * (1 - 0.06 * (abs(s - 0.5) * 2) ** 4)), "terracotta", lambda co: {"pack": 1.0}, bevel=0.01)
for ex in (-1, 1):
    sp = [Vector((PK_X + ex * (RL + 0.004), PK_Y + math.cos(a) * r, RZ + math.sin(a) * r)) for a, r in [(k * 0.5, 0.010 + 0.048 * k / 30) for k in range(31)]]
    apart(f"bed_spiral_{ex}", tube(sp, 0.004, n=4), "timber", lambda co: {"pack": 1.0}, bevel=0.002)
for sx in (-0.095, 0.085):   # two lash straps: over the roll, down the pack's back and front, snug
    lp = [Vector((PK_X + sx, PK_Y + math.cos(math.pi * k / 10) * (RR + 0.003), RZ + math.sin(math.pi * k / 10) * (RR + 0.003))) for k in range(11)]
    lp += [Vector((PK_X + sx, PK_Y - PK_D - 0.004, RZ - RR - 0.01)), Vector((PK_X + sx, PK_Y - PK_D - 0.006, PK_TOP - 0.07)),
           Vector((PK_X + sx, PK_Y - PK_D + 0.01, PK_TOP - 0.085)), Vector((PK_X + sx, PK_Y + PK_D - 0.01, PK_TOP - 0.085)),
           Vector((PK_X + sx, PK_Y + PK_D + 0.002, PK_TOP - 0.07)), Vector((PK_X + sx, PK_Y + PK_D + 0.002, RZ - RR - 0.01))]
    apart(f"bedlash_{sx}", tube(lp + [lp[0]], 0.0075, n=5, cap=False, flatten=(1.9, 0.6)), "timber", lambda co: {"pack": 1.0}, bevel=0.003)
# (shoulder straps removed: they read as a loose belly strap and tangled with the mantle; the pack sits under the cape)

LANT = []
def lpart(name, bm, pal, bone, bevel=0.003):
    ob = new_obj(name, bm, pal); stack(ob, bevel=bevel); LANT.append(ob); return ob
# ------------------------------------------------------------------ hip lantern: iron S-hook on the belt (right hip, a touch forward), small caged lantern
HK_TH = math.radians(132)          # angle from the back toward the right-front
hc = center_at(BELT_Z); hr = hit_r(TORSO, HK_TH, BELT_Z)
hook_base = Vector((hc.x + math.sin(HK_TH) * hr, hc.y - math.cos(HK_TH) * hr, BELT_Z))
outw = Vector((math.sin(HK_TH), -math.cos(HK_TH), 0))
LT = BELT_Z - 0.075                # lantern roof top
LC = hook_base + outw * 0.045; LC.z = 0
hook = [hook_base + Vector((0, 0, 0.02)), hook_base + outw * 0.012 + Vector((0, 0, 0.032)), hook_base + outw * 0.026 + Vector((0, 0, 0.018)),
        hook_base + outw * 0.03 + Vector((0, 0, -0.012)), Vector((LC.x, LC.y, LT + 0.034)), Vector((LC.x, LC.y, LT + 0.022))]
lpart("hip_hook", tube(spline(hook, 5), 0.0042, n=5), "iron", None, bevel=0.002)
bail = [Vector((LC.x - 0.022 * math.cos(math.pi * k / 8), LC.y, LT - 0.004 + 0.032 * math.sin(math.pi * k / 8))) for k in range(9)]
lpart("hip_bail", tube(bail, 0.0028, n=4), "iron", None, bevel=0.0015)
sq45 = Matrix.Translation((LC.x, LC.y, 0)) @ Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Translation((-LC.x, -LC.y, 0))
r_ = lathe(lambda t: (0.036, 0.036), [(1.0, LT - 0.028), (0.95, LT - 0.022), (0.45, LT - 0.006), (0.15, LT, (0, 0), LT + 0.004)], n=4, center=(LC.x, LC.y, 0)); transform(r_, sq45)
lpart("hip_lantern_roof", r_, "iron", None, bevel=0.003)
b_ = lathe(lambda t: (0.032, 0.032), [(0.9, LT - 0.112), (1.0, LT - 0.108), (1.0, LT - 0.098)], n=4, center=(LC.x, LC.y, 0), top_fan=False); transform(b_, sq45)
lpart("hip_lantern_base", b_, "iron", None, bevel=0.003)
for k in range(4):
    a = math.radians(45 + 90 * k)
    lpart(f"hip_bar_{k}", tube([(LC.x + math.cos(a) * 0.028, LC.y + math.sin(a) * 0.028, LT - 0.103), (LC.x + math.cos(a) * 0.027, LC.y + math.sin(a) * 0.027, LT - 0.026)], 0.0038, n=4), "iron", None, bevel=0.0015)
lpart("hip_glass", lathe(lambda t: (0.022, 0.022), [(1.0, LT - 0.1), (1.0, LT - 0.036), (0.4, LT - 0.03, (0, 0), LT - 0.028)], n=8, center=(LC.x, LC.y, 0)), "flame", None, bevel=0.003)

# ------------------------------------------------------------------ extra bones for Trailblazer Dev's sockets: pack (child of spine_03), lantern_socket (child of pelvis)
def rest_of(p, parent):
    return DEF[parent].inverted() @ p
bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = rig.data.edit_bones.new("pack"); eb.head = rest_of(Vector((PK_X, PK_Y, PK_BOT)), "spine_03"); eb.tail = rest_of(Vector((PK_X, PK_Y, PK_TOP)), "spine_03")
eb.parent = rig.data.edit_bones["spine_03"]
eb = rig.data.edit_bones.new("lantern_socket"); eb.head = rest_of(hook_base + Vector((0, 0, 0.012)), "pelvis"); eb.tail = rest_of(Vector((LC.x, LC.y, LT - 0.1)), "pelvis")
eb.parent = rig.data.edit_bones["pelvis"]
bpy.ops.object.mode_set(mode="OBJECT")
DEF["pack"] = DEF["spine_03"]; DEF["lantern_socket"] = DEF["pelvis"]

# ------------------------------------------------------------------ bake accessories (palette UVs, weights), then invert the idle-pose skinning back to rest
WFN = {ob.name: fn for ob, fn in APARTS}
acc = bake_parts([ob for ob, _ in APARTS], "accessories", bones_of=lambda ob: WFN[ob.name], ao_rays=8)
gidx = {g.index: g.name for g in acc.vertex_groups}
for v in acc.data.vertices:
    ws = [(gidx[g.group], g.weight) for g in v.groups if g.weight > 0]
    tot = sum(w for _, w in ws) or 1.0
    Mx = Matrix(((0,) * 4,) * 4)
    for n, w in ws:
        Mx = Mx + DEF[n] * (w / tot)
    v.co = Mx.inverted() @ v.co
ACC.append(acc)
lant = bake_parts(LANT, "lantern", bones_of=None, ao_rays=8)
for v in lant.data.vertices: v.co = DEF["pelvis"].inverted() @ v.co     # idle-pose placement -> rest space (rigid, no skin weights)
for o in list(col("SOURCE").objects): bpy.data.objects.remove(o, do_unlink=True)
sc.frame_set(0)


# ------------------------------------------------------------------ join everything into one skinned mesh
bpy.ops.object.select_all(action="DESELECT")
for o in meshes + ACC: o.select_set(True)
body = next(o for o in meshes if o.name.endswith("_Body"))
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active; mesh.name = ASSET; mesh.data.name = ASSET
for m in list(mesh.modifiers):
    if m.type == "ARMATURE": mesh.modifiers.remove(m)
for o in (mesh, rig):
    for c in list(o.users_collection): c.objects.unlink(o)
    col("EXPORT").objects.link(o)
_merge_material_slots(mesh)
bind(mesh, rig)
# ------------------------------------------------------------------ secondary motion on the socket bones (keys added to the UAL clips)
def add_swing(act, bone, fn):
    lo_, hi_ = act.frame_range; L_ = hi_ - lo_
    pb = rig.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    Minv = pb.bone.matrix_local.to_3x3().inverted()
    dp = f'pose.bones["{bone}"].rotation_quaternion'
    fcs = [act.fcurves.find(dp, index=k) or act.fcurves.new(dp, index=k, action_group=bone) for k in range(4)]
    n = max(8, int(round(L_)))
    for k in range(n + 1):
        f = lo_ + L_ * k / n; ph = 2 * math.pi * k / n
        q = Quaternion()
        for axis, deg in fn(ph):
            q = q @ Quaternion((Minv @ Vector(axis)).normalized(), math.radians(deg))
        for c in range(4): fcs[c].keyframe_points.insert(f, q[c], options={"FAST"})
    for fc in fcs: fc.update()
X_, Y_ = (1, 0, 0), (0, 1, 0)
add_swing(bpy.data.actions["walk"], "lantern_socket", lambda ph: [(X_, 9 * math.sin(ph - 0.6)), (Y_, 3 * math.sin(2 * ph))])
add_swing(bpy.data.actions["walk"], "pack", lambda ph: [(X_, 1.2 * math.cos(2 * ph + 0.5))])
add_swing(bpy.data.actions["idle"], "lantern_socket", lambda ph: [(X_, 1.5 * math.sin(ph)), (Y_, 0.8 * math.sin(ph + 1.0))])

# ------------------------------------------------------------------ clip-speed retarget (walk / walk_chilled)
# Game controller walk speed is 1.05 m/s; the stock UAL Walk_Loop plants at ~0.747 m/s.
# A longer stride was tried first, but the source walk already uses nearly the full
# thigh+calf length at toe-off (smax ≈ 1.0), so stretching the plant would hyperextend
# the knees or lift the planted foot. Re-timing alone keeps the gait calm and grounded
# at a slightly quicker cadence (32f -> 23f). walk_chilled keeps the same stride and
# is re-timed to ~0.79 m/s (31f).
WALK_SRC_SPEED = 0.747
WALK_TARGET = float(os.environ.get("RANGER_WALK_SPEED", "1.05"))
WALK_FRAMES = int(os.environ.get("RANGER_WALK_FRAMES", str(int(round(32 * WALK_SRC_SPEED / WALK_TARGET)))))  # 23
CHILLED_TARGET = float(os.environ.get("RANGER_CHILLED_SPEED", "0.79"))
WALK_CHILLED_FRAMES = int(os.environ.get("RANGER_CHILLED_FRAMES", str(int(round(WALK_FRAMES * WALK_TARGET / CHILLED_TARGET)))))  # 31

# ------------------------------------------------------------------ finalize extra clips (idle fcurves are not touched; walk legs are retargeted first)
def _timescale(act, scale):
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.co[0] *= scale; kp.handle_left[0] *= scale; kp.handle_right[0] *= scale
        fc.update()

def _world_add(pb, axis, deg):
    mw = rig.matrix_world @ pb.matrix
    head = mw.to_translation()
    R = Matrix.Rotation(math.radians(deg), 4, axis)
    pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ mw)

def _bone_names(act):
    names = set()
    for fc in act.fcurves:
        if 'pose.bones["' in fc.data_path:
            names.add(fc.data_path.split('"')[1])
    return names

def _key_bones(names, frame, also_loc=True):
    for n in names:
        pb = rig.pose.bones[n]
        pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        if also_loc:
            pb.keyframe_insert("location", frame=frame)

def _eval(act, frame):
    rig.animation_data_create(); rig.animation_data.action = act
    sc.frame_set(int(round(frame))); bpy.context.view_layer.update()

def _capture(act, frame, names):
    _eval(act, frame)
    out = {}
    for n in names:
        pb = rig.pose.bones[n]
        out[n] = (pb.rotation_quaternion.copy(), pb.location.copy())
    return out

def _apply_capture(cap):
    for n, (q, loc) in cap.items():
        pb = rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q; pb.location = loc

def _rebake(act, n_frames, names):
    """Sample `act` at integer frames 0..n_frames and rewrite it with LINEAR keys
    so a re-timed loop lands cleanly on the 24 fps grid."""
    snaps = [_capture(act, f, names) for f in range(n_frames + 1)]
    baked = bpy.data.actions.new(act.name + "__rebake")
    baked.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = baked
    for f, cap in enumerate(snaps):
        _apply_capture(cap)
        _key_bones(names, f)
    for fc in baked.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.update()
    old_name = act.name
    act.use_fake_user = False
    bpy.data.actions.remove(act)
    baked.name = old_name
    baked.use_fake_user = True
    return baked

# Re-time walk (same stride, shorter cycle) and rebuild walk_chilled from it.
_all_bones = [pb.name for pb in rig.pose.bones]
_walk = bpy.data.actions["walk"]
_timescale(_walk, WALK_FRAMES / 32.0)
_rebake(_walk, WALK_FRAMES, _all_bones)
print(f"[CC0] re-timed walk {32}f -> {WALK_FRAMES}f (target {WALK_TARGET} m/s)")

# walk_chilled: same stride as the re-timed walk, slower, hunched into cold/wind, in place.
# Snapshot the time-stretched walk first, then write a fresh action so new keys cannot feed back into later evals.
if "walk_chilled" in bpy.data.actions:
    bpy.data.actions.remove(bpy.data.actions["walk_chilled"])
_wc = bpy.data.actions["walk"].copy(); _wc.name = "walk_chilled"; _wc.use_fake_user = True
# drop inherited socket swing — add_swing writes a fresh loop after finalize
for fc in list(_wc.fcurves):
    if 'pose.bones["lantern_socket"]' in fc.data_path or 'pose.bones["pack"]' in fc.data_path:
        _wc.fcurves.remove(fc)
_timescale(_wc, WALK_CHILLED_FRAMES / float(WALK_FRAMES))
_wc_n = WALK_CHILLED_FRAMES
_HUNCH = (("spine_01", "X", -13), ("spine_02", "X", -10), ("spine_03", "X", -8),
          ("neck_01", "X", -6), ("Head", "X", -4))
_all_bones = [pb.name for pb in rig.pose.bones]
_wc_snaps = [_capture(_wc, f, _all_bones) for f in range(_wc_n + 1)]
_wc.name = "walk_chilled__src"
_wc2 = bpy.data.actions.new("walk_chilled"); _wc2.use_fake_user = True
rig.animation_data.action = _wc2
for f, cap in enumerate(_wc_snaps):
    _apply_capture(cap)
    bpy.context.view_layer.update()
    for b, ax, deg in _HUNCH:
        _world_add(rig.pose.bones[b], ax, deg)
    _key_bones(_all_bones, f)
bpy.data.actions.remove(_wc)

# work_swing: Sword_Attack stretched to 2.0s and the lunge damped toward idle so it reads as a
# calm, grounded tool/axe chop rather than a fencing attack. Arm swing is kept.
_ws = bpy.data.actions["work_swing"]
_timescale(_ws, 48.0 / max(1e-6, _ws.frame_range[1]))
_ws_n = 48
_DAMP = [n for n in _all_bones if n.startswith(("thigh", "calf", "foot", "ball", "pelvis"))]
_idle0 = _capture(bpy.data.actions["idle"], 0, _DAMP)
_ws_snaps = [_capture(_ws, f, _all_bones) for f in range(_ws_n + 1)]
_ws.name = "work_swing__src"
_ws2 = bpy.data.actions.new("work_swing"); _ws2.use_fake_user = True
rig.animation_data.action = _ws2
for f, cap in enumerate(_ws_snaps):
    _apply_capture(cap)
    bpy.context.view_layer.update()
    for n in _DAMP:
        pb = rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"
        q0, loc0 = _idle0[n]
        pb.rotation_quaternion = q0.slerp(pb.rotation_quaternion, 0.72)
        pb.location = loc0.lerp(pb.location, 0.72)
    _key_bones(_all_bones, f)
bpy.data.actions.remove(_ws)

# rest_sit: UAL Sitting_Idle_Loop, a log/stump-height sit (pelvis ~0.37 m), already a clean loop.
bpy.data.actions["rest_sit"].use_fake_user = True

# whistle: hand-keyed from idle (UAL has no whistle). Left hand (away from the right-hip lantern)
# rises to the mouth, a short hold, and returns. 48f / 2.0s one-shot, starts and ends on idle frame 0.
def _ik_arm(target, iters=30):
    for _ in range(iters):
        for bname in ("lowerarm_l", "upperarm_l"):
            pb = rig.pose.bones[bname]
            mw = rig.matrix_world @ pb.matrix
            head = mw.to_translation()
            ee = rig.matrix_world @ rig.pose.bones["hand_l"].tail
            to_ee, to_tg = ee - head, target - head
            if to_ee.length < 1e-6 or to_tg.length < 1e-6: continue
            rot = to_ee.normalized().rotation_difference(to_tg.normalized())
            if rot.angle > math.radians(20):
                rot = Quaternion(rot.axis, math.radians(20))
            R = rot.to_matrix().to_4x4()
            pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ mw)
        bpy.context.view_layer.update()

_GESTURE = ["clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
            "index_01_l", "index_02_l", "index_03_l",
            "middle_01_l", "middle_02_l", "middle_03_l",
            "ring_01_l", "ring_02_l", "ring_03_l",
            "pinky_01_l", "pinky_02_l", "pinky_03_l",
            "thumb_01_l", "thumb_02_l", "thumb_03_l",
            "neck_01", "Head"]
_all_bones = [pb.name for pb in rig.pose.bones]
_idle_hold0 = _capture(bpy.data.actions["idle"], 0, _all_bones)
_eval(bpy.data.actions["idle"], 0)
_world_add(rig.pose.bones["clavicle_l"], "X", -12)
_world_add(rig.pose.bones["Head"], "X", -8)          # chin slightly down
_world_add(rig.pose.bones["Head"], "Z", 8)           # tilt toward the left hand
_world_add(rig.pose.bones["neck_01"], "X", -4)
mouth = (rig.matrix_world @ rig.pose.bones["Head"].head) + Vector((0.0, 0.09, -0.03))
_ik_arm(mouth)
# capture the live posed bones (do NOT re-evaluate idle — that would wipe the IK)
_hold = {}
for n in _GESTURE:
    if n not in rig.pose.bones: continue
    pb = rig.pose.bones[n]
    _hold[n] = (pb.rotation_quaternion.copy(), pb.location.copy())

def _env(f, n=48):
    if f <= 16: return (f / 16) ** 2 * (3 - 2 * (f / 16))
    if f >= 32: return ((48 - f) / 16) ** 2 * (3 - 2 * ((48 - f) / 16))
    return 1.0

wh = bpy.data.actions.new("whistle"); wh.use_fake_user = True
rig.animation_data.action = wh
for f in range(0, 49):
    w = _env(f)
    _apply_capture(_idle_hold0)
    if w > 0:
        for n, (q1, loc1) in _hold.items():
            q0, loc0 = _idle_hold0[n]
            pb = rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = q0.slerp(q1, w)
            pb.location = loc0.lerp(loc1, w)
    bpy.context.view_layer.update()
    _key_bones(_all_bones, f)
# attach the fcurves we just inserted to the whistle action (keyframe_insert uses the active action)
wh.use_fake_user = True

# socket swing on the new looping clips (idle/walk swing is already applied above and is left alone)
add_swing(bpy.data.actions["walk_chilled"], "lantern_socket", lambda ph: [(X_, 6 * math.sin(ph - 0.6)), (Y_, 2 * math.sin(2 * ph))])
add_swing(bpy.data.actions["walk_chilled"], "pack", lambda ph: [(X_, 0.8 * math.cos(2 * ph + 0.5))])
add_swing(bpy.data.actions["rest_sit"], "lantern_socket", lambda ph: [(X_, 1.2 * math.sin(ph)), (Y_, 0.6 * math.sin(ph + 1.0))])
print("[CC0] clips", ", ".join(f"{a.name}({int(round(a.frame_range[0]))}-{int(round(a.frame_range[1]))})" for a in bpy.data.actions))


bake_ao(mesh, dist=0.12, strength=0.55, ground=True, rays=24)
# lantern: separate rigid mesh child of the lantern_socket bone (no skin weights; hosts the OmniLight3D in Godot)
lant.name = "lantern"; lant.data.name = "lantern"
lant.parent = rig; lant.parent_type = "BONE"; lant.parent_bone = "lantern_socket"
_b = rig.data.bones["lantern_socket"]
lant.matrix_parent_inverse = (rig.matrix_world @ _b.matrix_local @ Matrix.Translation((0, _b.length, 0))).inverted()
lant.matrix_basis = Matrix.Identity(4)
rig.animation_data_create(); rig.animation_data.action = bpy.data.actions["idle"]
sc.frame_start, sc.frame_end = 0, int(bpy.data.actions["idle"].frame_range[1])
sc.frame_set(0)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
report(ASSET, mesh, extra=f"bones={len(rig.data.bones)} clips={','.join(a.name for a in bpy.data.actions)} scale={S:.4f}")
save_blend(ASSET)
export_glb(ASSET, [rig, mesh, lant])

if "--no-render" not in ARGS:
    import cc0_render as R
    def hook_(i):
        rig.animation_data.action = bpy.data.actions["walk" if i == 2 else "idle"]
        sc.frame_set(6 if i == 2 else 0)
    render_sheet(ASSET, [mesh], view_hook=hook_, closeup_focus=(Vector((0, 0, 0.78)), 4.6),
                 notes="  C = walk frame 6  |  CC0 base: Quaternius", yaw_offset=180)
    tag = os.environ.get("CC0_TAG", "iter")
    out = os.path.join(REPO, "art_src", "cc0_mockup", tag)
    R.setup()
    tiles = []
    for name, yaw, pitch, dist, tgt, ref, lbl in R.STD:
        R.set_clip(rig, "idle", 12)
        tiles.append((R.shot(f"{out}/{name}.png", yaw, pitch, dist, tgt, ref), lbl))
    for fr in (4, 12):
        R.set_clip(rig, "walk", fr)
        tiles.append((R.shot(f"{out}/walk_{fr}.png", 250, -8, 5.2, (0, 0, 0.76), True), f"walk frame {fr}"))
    R.set_clip(rig, "idle", 0)
    R.sheet(tiles, os.path.join(REPO, "art_src", "cc0_mockup", f"sheet_{tag}.png"), f"{ASSET} - {tag}", cols=4)
    save_blend(ASSET)
