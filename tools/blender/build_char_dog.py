"""Official char_dog: Quaternius CC0 Husky (Ultimate Animated Animal Pack) restyled into the game's calm,
sturdy herding/hound companion for Untitled Trailblazing Game.

Input (CC0, not committed; set CC0_SRC to the folder holding polypizza/Husky.glb):
  Husky.glb  https://poly.pizza/m/wcWiuEqwzq  (Quaternius upload of the Ultimate Animated Animal Pack husky,
             https://quaternius.com/packs/ultimateanimatedanimals.html, CC0 1.0)

blender -b --factory-startup -P tools/blender/build_char_dog.py [-- --no-render]

The previous procedural/code-built dog is archived as
tools/blender/build_char_dog_codebuilt.py and art_src/blend/char_dog_codebuilt.blend.
Env: DOG_COAT (ash|timber), DOG_TAG (render tag under art_src/cc0_mockup/dog/), DOG_SMOOTH (subsurf|flat), DOG_SCALE,
     DOG_EAR_LEN/W/THK/TH0/TH1/POW, DOG_TAIL_DROP, DOG_LEG_W, DOG_SIT_DROP, DOG_SIT_PITCH, DOG_SCARF_T, DOG_SCARF_FLAT
Dev flags: -- --probe (static look sheet), -- --poses (quick clip sheet)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
from diorama_lib import _merge_material_slots, _set_uv
from mathutils import Quaternion

ASSET = "char_dog"
SRC = os.environ.get("CC0_SRC", "/workspace/cc0_bases")
HUSKY = f"{SRC}/polypizza/Husky.glb"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
COAT = os.environ.get("DOG_COAT", "ash")
SMOOTH = os.environ.get("DOG_SMOOTH", "subsurf")
TAG = os.environ.get("DOG_TAG", "iter")
WITHERS_SCALE = float(os.environ.get("DOG_SCALE", "0.24"))     # source units -> metres
TAIL_DROP = float(os.environ.get("DOG_TAIL_DROP", "112"))
LEG_W = float(os.environ.get("DOG_LEG_W", "1.58"))
sc = reset_scene(); sc.render.fps = 24; seed(52)
bpy.context.preferences.filepaths.save_version = 0

# ------------------------------------------------------------------ import
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=HUSKY, bone_heuristic="TEMPERANCE")
objs = [o for o in bpy.data.objects if o not in before]
rig = next(o for o in objs if o.type == "ARMATURE"); rig.name = ASSET + "_rig"; rig.data.name = ASSET + "_rig"
body = next(o for o in objs if o.type == "MESH" and o.name.startswith("Cube"))
for o in objs:
    if o.type == "MESH" and o is not body: bpy.data.objects.remove(o, do_unlink=True)
for o in objs:
    if o.name in bpy.data.objects and o.type not in ("MESH", "ARMATURE"): bpy.data.objects.remove(o, do_unlink=True)
ad = rig.animation_data
for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
ad.action = None
SRC_CLIPS = {}
for a in list(bpy.data.actions):
    if a.name.startswith("AnimalArmature|"): bpy.data.actions.remove(a); continue
    nm = a.name.replace("_AnimalArmature", ""); a.name = "src_" + nm; SRC_CLIPS[nm] = a
print("[DOG] source clips", {k: tuple(v.frame_range) for k, v in SRC_CLIPS.items()})
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"; pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
sc.frame_set(0)

# ------------------------------------------------------------------ normalise: face +Y (Godot -Z), paws on z=0, metres, transforms applied
mw = body.matrix_world.copy(); body.parent = None; body.matrix_world = mw
for m in list(body.modifiers): body.modifiers.remove(m)
M = Matrix.Scale(WITHERS_SCALE, 4) @ Matrix.Rotation(math.pi, 4, "Z")
for o in (rig, body): o.matrix_world = M @ o.matrix_world
K = rig.matrix_world.to_scale()[0]          # total object scale baked into bone space
bpy.ops.object.select_all(action="DESELECT")
for o in (rig, body): o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for a in bpy.data.actions:
    for fc in a.fcurves:
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                kp.co[1] *= K; kp.handle_left[1] *= K; kp.handle_right[1] *= K
# weld the flat-shading splits so the surface can be smoothed / bevelled
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bm.to_mesh(body.data); bm.free()
lo = Vector([min((body.matrix_world @ v.co)[i] for v in body.data.vertices) for i in range(3)])
hi = Vector([max((body.matrix_world @ v.co)[i] for v in body.data.vertices) for i in range(3)])
print("[DOG] scaled bounds", lo, hi, "K", K)

def bpos(n, tail=False):
    b = rig.data.bones[n]; return rig.matrix_world @ (b.tail_local if tail else b.head_local)
def arm_q(pb, axis, deg):
    """rotation about an armature-space axis, expressed in the bone's local (rest) frame"""
    return Quaternion((pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)).normalized(), math.radians(deg))
X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# ------------------------------------------------------------------ sturdier build: a little more width through chest, barrel and legs
gi = {g.index: g.name for g in body.vertex_groups}
def wsum(v, pred):
    return sum(g.weight for g in v.groups if pred(gi[g.group]))
for v in body.data.vertices:
    wt = wsum(v, lambda n: n in ("Back", "Torso", "Torso2", "Torso3", "Neck1"))
    if wt > 0: v.co.x *= 1 + 0.12 * min(1, wt)
    wl = wsum(v, lambda n: "Leg" in n or "Shoulder" in n or n.startswith(("FF", "IK")))
    if wl > 0.3:
        # thicken radially about the bone's own segment (head -> next joint), so hocks and paws are not stretched along Y
        g = max(v.groups, key=lambda g: g.weight); n = gi[g.group]
        bn_ = rig.data.bones[n]; A_ = bpos(n)
        kids = [c for c in bn_.children if ("Leg" in c.name and "IK" not in c.name) or c.name.startswith("FF")]
        B_ = (rig.matrix_world @ kids[0].head_local) if kids else bpos(n, True)
        ax_ = B_ - A_
        if ax_.length < 1e-4: ax_ = Vector((0, 0, -1))
        L2_ = ax_.length_squared; tt = max(0.0, min(1.0, (v.co - A_).dot(ax_) / L2_)); c_ = A_ + ax_ * tt
        d_ = v.co - c_; d_par = ax_.normalized() * d_.dot(ax_.normalized()); d_perp = d_ - d_par
        k = LEG_W * (1.06 if ("Upper" in n or n.startswith("BackLeg")) else 1.0)
        k *= (1.06 if n.startswith(("FF", "IK")) else 1.0) * (1.05 if ("Lower" in n and n.startswith("Back")) else 1.0)
        if "Shoulder" in n: k = 1 + (LEG_W - 1) * 0.35        # shoulders blend into the chest; they must not bulge
        k = 1 + (k - 1) * smoothstep(0.3, 0.8, wl)           # fade the thickening out where leg skin meets the body
        v.co = c_ + d_par + d_perp * k

# ------------------------------------------------------------------ tail: sickle -> low J (baked into rest); ears are reshaped below
bind(body, rig)
for i, deg in enumerate([TAIL_DROP, -10, -12, -12, -10, -8]):
    pb = rig.pose.bones[f"Tail{i + 1}"]; pb.rotation_quaternion = arm_q(pb, X_, deg)
bpy.context.view_layer.update()
bpy.context.view_layer.objects.active = body
bpy.ops.object.modifier_apply(modifier="Armature")
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT")
bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode="OBJECT")
for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0)

# ------------------------------------------------------------------ ears: pricked husky triangles -> soft hound flaps.
# The ear is re-lofted along one smooth arc (leaves the skull outward, then hangs down against the cheek): no fold crease, no wing.
EAR_LEN = float(os.environ.get("DOG_EAR_LEN", "1.85"))      # flap length vs the pricked ear
EAR_W = float(os.environ.get("DOG_EAR_W", "1.1"))
EAR_THK = float(os.environ.get("DOG_EAR_THK", "1.0"))
EAR_TH0 = float(os.environ.get("DOG_EAR_TH0", "20"))        # tangent angle at the root (0 = up, 90 = straight out)
EAR_TH1 = float(os.environ.get("DOG_EAR_TH1", "206"))       # tangent angle at the tip (180 = straight down)
EAR_POW = float(os.environ.get("DOG_EAR_POW", "0.65"))
def flap_path(L, n=40):
    pts = [Vector((0.0, 0.0))]; ths = []
    for i in range(n):
        t = (i + 0.5) / n; th = math.radians(EAR_TH0 + (EAR_TH1 - EAR_TH0) * (t ** EAR_POW))
        ths.append(th); pts.append(pts[-1] + Vector((math.sin(th), math.cos(th))) * (L / n))
    return pts, ths
EAR_BONES = {}
for side in ("L", "R"):
    names = [f"Ear{i}.{side}" for i in range(1, 5)]
    sx = 1 if bpos(names[0]).x > 0 else -1
    base = bpos(names[0])
    ev = [v.co for v in body.data.vertices if wsum(v, lambda n: n in names) > 0.6 and v.co.x * sx > 0]
    ztop = max(c.z for c in ev); tipv = max(ev, key=lambda c: c.z); tip = Vector(tipv)
    L0 = ztop - base.z; slant = (tip.x - base.x) * sx / L0
    ub = [min(1.0, max(0.0, (bpos(n).z - base.z) / L0)) for n in names] + [1.0]
    print('[EAR] width y', round(max(c.y for c in ev) - min(c.y for c in ev), 3))
    pts, ths = flap_path(L0 * EAR_LEN)
    def at(t):
        t = min(max(t, 0.0), 1.0) * (len(ths) - 1e-6); i = int(t); f = t - i
        p = pts[i].lerp(pts[i + 1], f); th = ths[min(i, len(ths) - 1)]
        return p, th
    for v in body.data.vertices:
        se = min(1.0, wsum(v, lambda n: n in names))
        if se < 0.02 or v.co.x * sx < 0: continue
        rel = v.co - base
        if rel.z < -0.02: continue
        t = max(0.0, rel.z / L0); co = rel.x * sx - t * L0 * slant
        (px, pz), th = at(t)
        N = (math.cos(th), -math.sin(th))                # unit normal in the (out, up) plane
        wscale = EAR_W * (1.0 + 0.25 * math.sin(math.pi * min(1.0, t)))
        out_ = px + N[0] * co * EAR_THK; up_ = pz + N[1] * co * EAR_THK
        new = base + Vector((sx * out_, rel.y * wscale, up_))
        a = smoothstep(0.02, 0.9, se)
        v.co = v.co.lerp(new, a)
    print('[EAR]', side, 'base', tuple(round(x,3) for x in base), 'tip', tuple(round(x,3) for x in tip), 'L0', round(L0,3), 'slant', round(slant,2), 'ub', [round(x,2) for x in ub], 'path_end', tuple(round(x,3) for x in pts[-1]), 'n_moved', sum(1 for v in body.data.vertices if wsum(v, lambda n: n in names) >= 0.02))
    EAR_BONES[side] = (names, [at(u)[0] for u in ub], base, sx)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for side, (names, ps, base, sx) in EAR_BONES.items():
    for i, n in enumerate(names):
        eb = rig.data.edit_bones[n]
        eb.head = base + Vector((sx * ps[i].x, 0, ps[i].y)); eb.tail = base + Vector((sx * ps[i + 1].x, 0, ps[i + 1].y))
    for i in range(1, 4): rig.data.edit_bones[names[i]].parent = rig.data.edit_bones[names[i - 1]]
bpy.ops.object.mode_set(mode="OBJECT")
for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0)

# ------------------------------------------------------------------ palette: per-face swatch from the source material slots
SLOT_PAL = {"Material": COAT, "Material.001": "linen", "Material.006": "iron", "Material.003": "iron", "Material.002": "iron"}
src_names = [m.name for m in body.data.materials]
face_pal = [SLOT_PAL.get(src_names[p.material_index], "linen") for p in body.data.polygons]
mw_, mi_ = material("matte_world"), material("matte_iron")
body.data.materials.clear(); body.data.materials.append(mw_); body.data.materials.append(mi_)
for p, pal in zip(body.data.polygons, face_pal): p.material_index = 1 if pal == "iron" else 0
body["face_pal"] = face_pal
def palette_uvs(me, pals):
    uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
    for p, pal in zip(me.polygons, pals):
        cu, cv = cell_center_uv(pal)
        for k, li in enumerate(p.loop_indices):
            uvl.data[li].uv = (cu + 0.01 * math.cos(k), cv + 0.01 * math.sin(k))
while len(body.data.uv_layers) > 1: body.data.uv_layers.remove(body.data.uv_layers[-1])
palette_uvs(body.data, face_pal)

# ------------------------------------------------------------------ surface: soften the low-poly facets (subdivide once, smooth + weighted normals)
bpy.context.view_layer.objects.active = body
if SMOOTH == "subsurf":
    m = body.modifiers.new("Subsurf", "SUBSURF"); m.levels = 1; m.render_levels = 1; m.quality = 3
    m.uv_smooth = "NONE"; m.boundary_smooth = "PRESERVE_CORNERS"
    bpy.ops.object.modifier_apply(modifier="Subsurf")
for p in body.data.polygons: p.use_smooth = True
w = body.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); w.keep_sharp = True; w.weight = 50
bpy.ops.object.modifier_apply(modifier="WeightedNormal")

# ------------------------------------------------------------------ terracotta neckerchief (top-down readability), skinned to the neck by nearest-surface weights
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
n0, n1 = bpos("Torso3"), bpos("Neck2")
NK_T = float(os.environ.get("DOG_SCARF_T", "0.85"))
nc = n0.lerp(n1, NK_T); ax = (n1 - n0).normalized()
u, v_ = frame_from(ax)
ring = []
for k in range(24):
    th = 2 * math.pi * k / 24; d = (u * math.cos(th) + v_ * math.sin(th)).normalized()
    hit = None
    for r in [0.14, 0.11, 0.09]:
        loc, nrm, idx, dist = bvh.ray_cast(nc + d * r, -d, r)
        if loc is not None: hit = loc; break
    ring.append(hit if hit is not None else nc + d * 0.06)
ring = [p + (p - nc).normalized() * 0.003 for p in ring]
SCARF_FLAT = tuple(float(x) for x in os.environ.get("DOG_SCARF_FLAT", "0.45,1.9").split(","))
band = tube(ring + [ring[0]], 0.013, n=6, cap=False, flatten=SCARF_FLAT)
scarf = [new_obj("scarf_band", band, "terracotta")]
# folded triangle under the throat (front = lowest/forward point of the ring)
front = min(ring, key=lambda p: p.z - 0.6 * p.y)
tb = bmesh.new()
fw = 0.055; dn = Vector((0, 0.35, -1)).normalized()
side = Vector((1, 0, 0))
pts = [front - side * fw + Vector((0, 0.006, 0.004)), front + side * fw + Vector((0, 0.006, 0.004)), front + dn * 0.085 + Vector((0, 0.012, 0))]
vs = [tb.verts.new(p) for p in pts]; tb.faces.new(vs)
bmesh.ops.subdivide_edges(tb, edges=tb.edges[:], cuts=2, use_grid_fill=True)
for vv in tb.verts:   # drape: bow outward from the chest
    t = max(0.0, (front.z - vv.co.z) / 0.10); vv.co += Vector((0, 0.025, 0)) * math.sin(math.pi * min(1, t) * 0.9) + Vector((0, 0.01, 0))
flap = new_obj("scarf_flap", tb, "terracotta"); stack(flap, bevel=0.004, solidify=0.008)
stack(scarf[0], bevel=0.004)
scarf.append(flap)
dg = bpy.context.evaluated_depsgraph_get()
parts = []
for ob in scarf:
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(ob.matrix_world)
    me.materials.clear(); me.materials.append(mw_)
    for p in me.polygons: p.use_smooth = True
    nb = bpy.data.objects.new(ob.name + "_b", me); col("EXPORT").objects.link(nb)
    palette_uvs(me, ["terracotta"] * len(me.polygons)); parts.append(nb)
for ob in scarf: bpy.data.objects.remove(ob, do_unlink=True)
# weights: copy from the nearest body surface
for nb in parts:
    for g in body.vertex_groups: nb.vertex_groups.new(name=g.name)
    dt = nb.modifiers.new("dt", "DATA_TRANSFER"); dt.object = body; dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = nb
    bpy.ops.object.modifier_apply(modifier="dt")

# ------------------------------------------------------------------ join, AO, bind
for o in list(body.users_collection): o.objects.unlink(body)
col("EXPORT").objects.link(body)
bpy.ops.object.select_all(action="DESELECT")
for o in parts + [body]: o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
mesh = body; mesh.name = ASSET; mesh.data.name = ASSET
_merge_material_slots(mesh)
for o in list(rig.users_collection): o.objects.unlink(rig)
col("EXPORT").objects.link(rig)
bake_ao(mesh, dist=0.10, strength=0.5, ground=True, rays=24)
bind(mesh, rig)
print("[DOG] tris", tri_count(mesh), "dims", dims(mesh))

# ------------------------------------------------------------------ origin at bottom-centre (rest pose)
mn, mx = dims(mesh)
off = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
for o in (rig, mesh): o.location += off
bpy.ops.object.select_all(action="DESELECT")
for o in (rig, mesh): o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
print("[DOG] rest dims", dims(mesh))


# ------------------------------------------------------------------ clips (24 fps): source Quaternius actions + hand-keyed offsets, baked to plain bone keys
PB = rig.pose.bones
KEEP = [b.name for b in rig.data.bones if not b.name.startswith("PoleTarget")]
def eval_src(act, t):
    out = {}
    if act is None: return out
    for fc in act.fcurves:
        if '"' not in fc.data_path: continue
        bn = fc.data_path.split('"')[1]; prop = fc.data_path.rsplit(".", 1)[1]
        out.setdefault(bn, {})[(prop, fc.array_index)] = fc.evaluate(t)
    return out
def set_from(vals):
    for pb in PB:
        d = vals.get(pb.name, {})
        pb.location = [d.get(("location", k), 0.0) for k in range(3)]
        q = Quaternion([d.get(("rotation_quaternion", k), 1.0 if k == 0 else 0.0) for k in range(4)]); q.normalize()
        pb.rotation_quaternion = q
        pb.scale = [d.get(("scale", k), 1.0) for k in range(3)]
LEGS = {"FL": ("FrontLowerLeg.L", "IKFrontLeg.L", 3), "FR": ("FrontLowerLeg.R", "IKFrontLeg.R", 3),
        "BL": ("BackLowerLeg.L", "IKBackLeg.L", 4), "BR": ("BackLowerLeg.R", "IKBackLeg.R", 4)}
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for k, (low, paw, n) in LEGS.items():
    eb = rig.data.edit_bones.new("iktip_" + k); h = rig.data.edit_bones[paw].head.copy()
    eb.head = h; eb.tail = h + Vector((0, 0, 0.03)); eb.parent = rig.data.edit_bones[low]; eb.use_deform = False
bpy.ops.object.mode_set(mode="OBJECT")
IKC = []
for k, (low, paw, n) in LEGS.items():
    c = PB["iktip_" + k].constraints.new("IK"); c.target = rig; c.subtarget = paw
    c.use_tail = False; c.chain_count = n; c.use_stretch = False; c.iterations = 500; c.mute = True; IKC.append(c)

def compose(name, frames, src=None, tmap=None, offs=None, ik=None, loop=True):
    """offs(f) -> {bone: [(axis, deg), ...]} rotations about armature axes (applied on top of the source pose);
    ik(f) -> {bone: Matrix} armature-space matrices for root-level bones (Body / paws); legs then solved by IK."""
    act = bpy.data.actions.new(name); act.use_fake_user = True; act.id_root = "OBJECT"
    rig.animation_data_create(); rig.animation_data.action = None
    for c in IKC: c.mute = ik is None
    for f in range(frames + 1):
        t = tmap(f) if tmap else f
        set_from(src(f) if callable(src) else eval_src(src, t))
        if offs:
            for bn, rots in offs(f).items():
                if bn == "__bob__":     # vertical body offset (m), applied to Body in its own frame
                    PB["Body"].location = PB["Body"].location + PB["Body"].bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, rots)); continue
                q = Quaternion()
                for axis, deg in rots: q = q @ arm_q(PB[bn], axis, deg)
                PB[bn].rotation_quaternion = PB[bn].rotation_quaternion @ q
        if ik:
            for bn, Mx in ik(f).items():
                bpy.context.view_layer.update(); PB[bn].matrix = Mx
        bpy.context.view_layer.update()
        if ik:   # read the solved (visual) pose back into plain local transforms
            vis = {pb.name: pb.matrix.copy() for pb in PB}
            for c in IKC: c.mute = True
            for bn in [b.name for b in rig.data.bones]:   # parents first (bones are stored in hierarchy order)
                bpy.context.view_layer.update(); PB[bn].matrix = vis[bn]
            bpy.context.view_layer.update()
            for c in IKC: c.mute = False
        for bn in KEEP:
            pb = PB[bn]
            act_k = [("location", pb.location), ("rotation_quaternion", pb.rotation_quaternion), ("scale", pb.scale)]
            for prop, val in act_k:
                dp = f'pose.bones["{bn}"].{prop}'
                for i_, x in enumerate(val):
                    fc = act.fcurves.find(dp, index=i_) or act.fcurves.new(dp, index=i_, action_group=bn)
                    fc.keyframe_points.insert(f, x, options={"FAST"})
    for fc in act.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
        fc.update()
    for c in IKC: c.mute = True
    act["loop"] = loop
    print("[DOG] clip", name, frames, "frames", round(frames / 24, 3), "s")
    return act

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
SIN = lambda f, n, ph=0.0: math.sin(2 * math.pi * f / n + ph)
REST = {pb.name: (rig.matrix_world.inverted() @ rig.matrix_world) @ pb.bone.matrix_local for pb in PB}
hip = bpos("Back"); HIP_DROP = float(os.environ.get("DOG_SIT_DROP", "0.27")); SIT_PITCH = float(os.environ.get("DOG_SIT_PITCH", "34"))
# idle_sit mesh was dipping to y = -0.038 (tail tip through the ground). Lift Body this much
# so the evaluated mesh stays at y >= 0; paws stay on their planted IK targets.
SIT_LIFT = float(os.environ.get("DOG_SIT_LIFT", "0.040"))
def pivot(Mx, p, axis, deg, move=Vector()):
    return Matrix.Translation(p + move) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-p) @ Mx

mid = Vector((0, 0.5 * (bpos("Back").y + bpos("Torso3").y), 0.42))     # roll/yaw pivot, mid-body
# idle_sit: rump down, chest up, front legs straight, hind paws tucked forward; slow breath, look-around, tail sweep on the ground
def sit_ik(f):
    body_m = pivot(REST["Body"], hip, X_, SIT_PITCH, Vector((0, 0.02, -HIP_DROP + SIT_LIFT)))
    out = {"Body": body_m}
    for s_ in ("L", "R"):
        pf = REST[f"IKFrontLeg.{s_}"]; out[f"IKFrontLeg.{s_}"] = Matrix.Translation((0, 0.035, 0)) @ pf
        pb_ = REST[f"IKBackLeg.{s_}"]
        out[f"IKBackLeg.{s_}"] = Matrix.Translation((0.012 * (1 if pb_.translation.x > 0 else -1), 0.20, 0)) @ pb_
    return out
def sit_offs(f):
    n = 72; br = SIN(f, n / 2)
    look = 7 * SIN(f, n, 0.3)
    return {"Torso2": [(X_, 1.2 * br)], "Torso3": [(X_, -14), (X_, 0.8 * br)], "Neck1": [(X_, -6)], "Neck2": [(X_, -6)],
            "Neck3": [(Z_, 0.5 * look)], "Head": [(X_, -10 + 1.5 * SIN(f, n, 1.2)), (Z_, look)],
            "Back": [(X_, -10)],
            "Tail1": [(X_, -30), (Z_, 6 * SIN(f, n, 2.0))], "Tail2": [(X_, 12), (Z_, 3 * SIN(f, n, 1.6))], "Tail3": [(X_, 10)],
            "Ear1.L": [(Y_, 2 * SIN(f, n, 0.9))], "Ear1.R": [(Y_, -2 * SIN(f, n, 1.1))]}
CLIPS = []
CLIPS.append(compose("idle_sit", 72, None, None, sit_offs, sit_ik))
# trot: a real two-beat diagonal gait in place. Built from the source Walk's leg cycle, re-phased so the diagonal pairs move together:
# FL + BR share one phase, FR + BL the other (half a cycle apart); the hind legs are shifted 9 of the Walk's 25 frames to line the pairs up
# (source Walk: FL lifts at f16, FR at f4, BR at f0, BL at f13). A hand-keyed body bob (twice per cycle), roll, head hold and tail sway sit on top.
WALK = SRC_CLIPS["Walk"]; WN = WALK.frame_range[1]
TROT_N = int(os.environ.get("DOG_TROT_FRAMES", "18")); TROT_BOB = float(os.environ.get("DOG_TROT_BOB", "0.012"))
HIND = lambda n: n.startswith(("BackShoulder", "BackLeg", "BackUpperLeg", "BackLowerLeg", "IKBackLeg", "FFB"))
def trot_src(f):
    t = f * WN / TROT_N; d = eval_src(WALK, t); h = eval_src(WALK, (t + 9) % WN)
    for bn in list(h):
        if HIND(bn): d[bn] = h[bn]
    return d
def trot_offs(f):
    ph = f / TROT_N; w = 2 * math.pi * ph
    return {"__bob__": TROT_BOB * math.cos(4 * math.pi * ph - 0.5),
            "Body": [(Y_, 1.4 * math.sin(w)), (X_, 0.9 * math.sin(4 * math.pi * ph + 0.6))],
            "Head": [(X_, -1.5 * math.cos(4 * math.pi * ph + 0.6)), (Z_, 2.0 * math.sin(w + 0.4))], "Neck3": [(Z_, 1.5 * math.sin(w))],
            "Torso3": [(Y_, -1.0 * math.sin(w))], "Tail1": [(Z_, 9 * math.sin(w + 1.2)), (X_, 4 * math.cos(4 * math.pi * ph))], "Tail2": [(Z_, 7 * math.sin(w + 1.7))],
            "Tail3": [(Z_, 6 * math.sin(w + 2.2))],
            "Ear1.L": [(Y_, 3.0 * math.cos(4 * math.pi * ph + 0.9))], "Ear1.R": [(Y_, -3.0 * math.cos(4 * math.pi * ph + 0.9))]}
# Paw Y-travel scales, measured against a 2 mm contact window (same method as
# tools/blender/measure_clip_speeds.py). Front stride was short of the hind
# (~0.65 vs ~1.06 m/s on trot; ~0.36 vs ~0.55 on sniff). Bring all four toes
# within 15% of the target (trot ~1.05 m/s, sniff ~0.50 m/s).
TROT_PAW_SCALE = {
    "IKFrontLeg.L": float(os.environ.get("DOG_TROT_FL", "1.60")),
    "IKFrontLeg.R": float(os.environ.get("DOG_TROT_FR", "1.62")),
    "IKBackLeg.L":  float(os.environ.get("DOG_TROT_BL", "0.95")),
    "IKBackLeg.R":  float(os.environ.get("DOG_TROT_BR", "1.03")),
}
SNIFF_PAW_SCALE = {
    "IKFrontLeg.L": float(os.environ.get("DOG_SNIFF_FL", "1.42")),
    "IKFrontLeg.R": float(os.environ.get("DOG_SNIFF_FR", "1.37")),
    "IKBackLeg.L":  float(os.environ.get("DOG_SNIFF_BL", "0.93")),
    "IKBackLeg.R":  float(os.environ.get("DOG_SNIFF_BR", "0.89")),
}

def paw_y_ik(scales):
    """After the source pose is applied, scale each paw's armature-space Y (toes
    are children of the IK paw bones, so they travel with them) and let the
    existing leg IK reach the new plant."""
    def ik(f):
        bpy.context.view_layer.update()
        out = {}
        for bn, s in scales.items():
            M = PB[bn].matrix.copy()
            t = M.translation.copy()
            t.y *= s
            M.translation = t
            out[bn] = M
        return out
    return ik

CLIPS.append(compose("trot", TROT_N, trot_src, None, trot_offs, paw_y_ik(TROT_PAW_SCALE)))
# sniff_track: slower walk with the nose down on the trail, sweeping side to side, quick sniffs
def sniff_offs(f):
    n = 32; sweep = 9 * SIN(f, n); sn = 2.2 * math.sin(2 * math.pi * f / 4) * max(0.0, SIN(f, n / 2, 0.5))
    return {"Torso3": [(X_, -10)], "Neck1": [(X_, -22)], "Neck2": [(X_, -22), (Z_, sweep * 0.4)], "Neck3": [(X_, -14), (Z_, sweep * 0.6)],
            "Head": [(X_, -8 + sn), (Z_, sweep * 0.5)], "Tail1": [(X_, 18), (Z_, 6 * SIN(f, n / 2))],
            "Ear1.L": [(X_, -6)], "Ear1.R": [(X_, -6)]}
CLIPS.append(compose("sniff_track", 32, WALK, lambda f: f * WN / 32, sniff_offs, paw_y_ik(SNIFF_PAW_SCALE)))
# shake_dry: stronger rolling wave from nose to tail (roll about the spine + yaw so it reads from the side AND from above), big ear flop and
# tail whip, a quick vertical shiver, front paws lift in turn. Paws are IK-planted, so the shoulders no longer drag the feet sideways.
IDLE = SRC_CLIPS["Idle"]
SH_N = 36; SH_CYC = float(os.environ.get("DOG_SHAKE_CYC", "3.5"))
def sh_env(f): return math.sin(math.pi * f / SH_N) ** 0.7
def sh_w(f, ph): return math.sin(2 * math.pi * SH_CYC * f / SH_N - ph) * sh_env(f)
def shake_ik(f):
    e = sh_env(f); w0 = lambda ph: sh_w(f, ph)
    bm = pivot(REST["Body"], mid, Y_, 8.0 * w0(1.2))
    bm = pivot(bm, mid, Z_, 7.0 * w0(0.6), Vector((0.028 * w0(0.2), 0, 0.010 * abs(math.sin(2 * math.pi * SH_CYC * f / SH_N)) * e)))
    out = {"Body": bm}
    for pn in ("IKFrontLeg.L", "IKFrontLeg.R", "IKBackLeg.L", "IKBackLeg.R"):
        pr = REST[pn]; z = 0.0
        if "Front" in pn:   # lift in turn, a touch higher at the peak of the roll
            sg = 1 if pn.endswith("L") else -1
            z = 0.05 * e * max(0.0, math.sin(2 * math.pi * SH_CYC * 0.5 * f / SH_N + (0 if sg > 0 else math.pi))) ** 2
        out[pn] = Matrix.Translation((0, 0, z)) @ pr
    return out
def shake_offs(f):
    w = lambda ph: sh_w(f, ph)
    o = {"Head": [(Y_, 26 * w(0.0)), (Z_, 42 * w(-0.6))], "Neck3": [(Y_, 10 * w(0.3)), (Z_, 20 * w(-0.3))], "Neck2": [(Y_, 7 * w(0.5)), (Z_, 12 * w(0.0))],
         "Neck1": [(Y_, 5 * w(0.7)), (Z_, 8 * w(0.3))],
         "Torso3": [(Y_, 6 * w(0.9)), (Z_, -13 * w(0.9))], "Torso2": [(Y_, 4 * w(1.1)), (Z_, -11 * w(1.1))], "Torso": [(Y_, 3 * w(1.3)), (Z_, -9 * w(1.3))],
         "Back": [(Y_, 3 * w(1.5)), (Z_, -8 * w(1.5))],
         "Tail1": [(Z_, 50 * w(2.0))], "Tail2": [(Z_, 34 * w(2.4))], "Tail3": [(Z_, 26 * w(2.8))], "Tail4": [(Z_, 18 * w(3.2))]}
    for s_ in ("L", "R"):
        o[f"Ear1.{s_}"] = [(Y_, 60 * w(0.6))]; o[f"Ear2.{s_}"] = [(Y_, 32 * w(1.0))]; o[f"Ear3.{s_}"] = [(Y_, 16 * w(1.4))]
    return o
CLIPS.append(compose("shake_dry", SH_N, None, None, shake_offs, shake_ik, loop=False))
# bark_alert: ears lifted, head up, tail raised; two short barks (head snap + chest recoil)
def bark_offs(f):
    n = 36
    def bark(c): x = (f - c) / 4.0; return math.exp(-x * x) * (1 if f >= c - 3 else 0)
    b = bark(10) + bark(22); rec = bark(9) + bark(21)
    o = {"Head": [(X_, -6 - 8 * b)], "Neck3": [(X_, 2 + 3 * b)], "Neck2": [(X_, 3)], "Neck1": [(X_, 2)],
         "Torso3": [(X_, 3 - 4 * rec)], "Torso2": [(X_, -2 * rec)],
         "Tail1": [(X_, -32), (Z_, 3 * SIN(f, n / 3))], "Tail2": [(X_, 6)], "Tail3": [(X_, 6)]}
    for s_ in ("L", "R"):
        sx = 1 if bpos(f"Ear1.{s_}").x > 0 else -1
        o[f"Ear1.{s_}"] = [(Y_, -sx * (46 + 6 * b)), (X_, 8)]
        o[f"Ear2.{s_}"] = [(Y_, -sx * 8 * b)]
    return o
CLIPS.append(compose("bark_alert", 36, IDLE, lambda f: f, bark_offs))

# drop the source clips, pole targets and IK helpers; add a ground-level root bone over Body + paws
for a in list(SRC_CLIPS.values()): bpy.data.actions.remove(a)
for pb in PB:
    for c in list(pb.constraints): pb.constraints.remove(c)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
EB = rig.data.edit_bones
for b in list(EB):
    if b.name.startswith(("PoleTarget", "iktip_")): EB.remove(b)
root = EB.new("root"); root.head = (0, 0, 0); root.tail = (0, 0.12, 0); root.use_deform = False
for b in EB:
    if b.parent is None and b.name != "root": b.parent = root
bpy.ops.object.mode_set(mode="OBJECT")
for a in CLIPS:
    for fc in list(a.fcurves):
        bn = fc.data_path.split('"')[1]
        if bn not in rig.data.bones: a.fcurves.remove(fc)
rig.animation_data.action = bpy.data.actions["idle_sit"]
sc.frame_start, sc.frame_end = 0, 72; sc.frame_set(0)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
mesh.name = ASSET; mesh.data.name = ASSET
report(ASSET, mesh, extra=f"bones={len(rig.data.bones)} clips={','.join(a.name for a in CLIPS)}")

def rest_pose():
    rig.animation_data.action = None
    for pb in PB: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    sc.frame_set(0)
rig.animation_data.action = bpy.data.actions["idle_sit"]
save_blend(ASSET)
export_glb(ASSET, [rig, mesh])

if "--no-render" not in ARGS and "--probe" not in ARGS and "--poses" not in ARGS:
    import dog_render as D
    R = D.R
    def hook_(i):
        if i == 2: R.set_clip(rig, "trot", 6)
        else: rest_pose()
    render_sheet(ASSET, [mesh], view_hook=hook_, closeup_focus=(Vector((0, 0.05, 0.38)), 2.6),
                 notes="  C = trot frame 6  |  CC0 base: Quaternius Husky", yaw_offset=180)
    base = os.path.join(REPO, "art_src", "cc0_mockup", "dog")
    R.setup(res=(640, 640), samples=40)
    # standard views (rest pose) for the old-vs-new comparison and the iteration sheet
    rest_pose(); tiles = []
    for nm, yaw, pitch, dist, tgt, lbl in [("three_q", 215, -10, 3.0, (0.25, 0, 0.5), "front 3/4 (1.5 m ref)"), ("side", 270, -5, 2.6, (0, 0, 0.36), "right side"),
                                           ("front", 180, -6, 2.1, (0, 0, 0.36), "front"), ("top", 200, -62, 2.8, (0, 0, 0.2), "top-down"),
                                           ("face", 215, -8, 1.0, (0, 0.38, 0.55), "3/4 face"), ("game", 210, -30, 16.0, (0.25, 0, 0.5), "game cam -30 / 16 m")]:
        tiles.append((D.shot(f"{base}/{TAG}/{nm}.png", yaw, pitch, dist, tgt, ref=nm in ("three_q", "game"), ref_pos=(0.8, -0.35)), lbl))
    R.sheet(tiles, f"{base}/sheet_{TAG}.png", f"{ASSET} - {TAG} (rest pose)", cols=3)
    # clip pose sheet
    tiles = []
    for clip, frs in [("idle_sit", (0, 36)), ("trot", (0, 5, 10, 15)), ("sniff_track", (0, 8, 16)), ("shake_dry", (7, 12, 18, 24)), ("bark_alert", (0, 10, 22))]:
        for fr in frs:
            R.set_clip(rig, clip, fr)
            tiles.append((D.shot(f"{base}/clips_{TAG}/{clip}_{fr}.png", 250, -9, 2.6, (0, 0.03, 0.34), res=(420, 420)), f"{clip}  f{fr}"))
    R.sheet(tiles, f"{base}/clip_poses_{TAG}.png", f"{ASSET} clips (24 fps): idle_sit 3.0s, trot {TROT_N/24:.2f}s, sniff_track 1.33s, shake_dry 1.5s, bark_alert 1.5s", cols=5)
    # shake_dry from the side and from the top-down game camera
    tiles = []
    for fr in (6, 10, 14, 18, 22, 26):
        R.set_clip(rig, "shake_dry", fr)
        tiles.append((D.shot(f"{base}/shake_{TAG}/side_{fr}.png", 270, -6, 2.4, (0, 0.03, 0.34), res=(420, 420)), f"shake side f{fr}"))
    for fr in (6, 10, 14, 18, 22, 26):
        R.set_clip(rig, "shake_dry", fr)
        tiles.append((D.shot(f"{base}/shake_{TAG}/top_{fr}.png", 180, -58, 2.6, (0, 0.03, 0.3), res=(420, 420)), f"shake top-down f{fr}"))
    R.sheet(tiles, f"{base}/shake_views_{TAG}.png", f"{ASSET} shake_dry: side (top rows) and top-down (bottom rows), 1.5 s", cols=6)
    # hero 3/4: dog sitting beside the official ranger, 1.5 m reference on the far side
    D.add_ranger(pos=(0.62, -0.05), yaw_deg=-12)
    sc.frame_set(12)
    R.set_clip(rig, "idle_sit", 10)
    D.ranger_visible(True)
    sc.cycles.samples = 96
    D.shot(f"{base}/hero_char_dog_cc0_{TAG}.png", 218, -8, 6.0, (0.35, -0.05, 0.78), ref=True, ref_pos=(1.45, 0.45), res=(1400, 1050))
    for o in [bpy.data.objects["rng_root"]] + list(bpy.data.objects["rng_root"].children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)
    R.set_clip(rig, "idle_sit", 0)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    save_blend(ASSET)

if "--probe" in ARGS:
    import dog_render as D
    R = D.R; R.setup(res=(560, 560), samples=24)
    out = os.path.join(REPO, "art_src", "cc0_mockup", "dog", "probe_" + TAG)
    D.add_ranger(pos=(0.85, -0.15))
    tiles = []
    for nm, yaw, pitch, dist, tgt in [("three_q", 215, -10, 3.4, (0.3, 0, 0.55)), ("side", 270, -5, 2.6, (0, 0, 0.36)),
                                      ("front", 180, -6, 2.0, (0, 0, 0.36)), ("face", 215, -8, 1.0, (0, 0.38, 0.55)),
                                      ("game", 210, -30, 16.0, (0.3, 0, 0.5))]:
        D.ranger_visible(nm in ("three_q", "game"))
        tiles.append((D.shot(f"{out}/{nm}.png", yaw, pitch, dist, tgt), nm))
    R.sheet(tiles, out + ".png", f"{ASSET} probe {TAG}", cols=5)
    save_blend(ASSET + "_probe")

if "--poses" in ARGS:
    import dog_render as D
    R = D.R; R.setup(res=(420, 420), samples=16)
    out = os.path.join(REPO, "art_src", "cc0_mockup", "dog", "poses_" + TAG)
    tiles = []
    for clip, frs in [("idle_sit", (0, 36)), ("trot", (0, 6, 12, 18)), ("sniff_track", (0, 8, 16)), ("shake_dry", (9, 18)), ("bark_alert", (0, 10))]:
        for fr in frs:
            R.set_clip(rig, clip, fr)
            tiles.append((D.shot(f"{out}/{clip}_{fr}.png", 255, -10, 2.7, (0, 0.05, 0.34)), f"{clip} f{fr}"))
    R.sheet(tiles, out + ".png", f"{ASSET} poses {TAG}", cols=5)
    save_blend(ASSET + "_probe")
