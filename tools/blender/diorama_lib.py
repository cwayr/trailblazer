"""Shared Blender helpers for the Untitled Trailblazing Game diorama asset pipeline.

Run asset scripts headless, e.g.:
    blender -b --factory-startup -P tools/blender/build_env_pine_tall.py

Every asset script:
  1. builds hand-shaped parts (bmesh lofts / pushed blobs, never raw primitives)
     with the locked modifier stack (Bevel -> Clouds Displace -> WeightedNormal),
  2. bakes them into an EXPORT collection (modifiers applied, palette-cell UVs,
     vertex-colour AO in the `Color` attribute),
  3. saves the .blend to art_src/blend/, exports the .glb to assets/models/,
  4. renders the 4-view verification sheet to art_src/previews/.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PALETTE_PATH = os.path.join(REPO, "assets", "materials", "master_palette.png")
MODELS_DIR = os.path.join(REPO, "assets", "models")
BLEND_DIR = os.path.join(REPO, "art_src", "blend")
PREVIEW_DIR = os.path.join(REPO, "art_src", "previews")

# master_palette.png is a 4x4 grid of 16px cells (image coords: x right, y down).
CELLS = {
    "ash": (0, 0), "timber": (1, 0), "slate": (2, 0), "limestone": (3, 0),
    "sage": (0, 1), "pine": (1, 1), "terracotta": (2, 1), "linen": (3, 1),
    "iron": (0, 2), "flame": (1, 2), "dusk": (2, 2), "cream": (3, 2),
}
HEX = {
    "ash": "#8C735B", "timber": "#5C4A3B", "slate": "#5A6573", "limestone": "#D9D2C0",
    "sage": "#6E825E", "pine": "#465945", "terracotta": "#B86F58", "linen": "#C8B99B",
    "iron": "#2E3238", "flame": "#FFB35C", "dusk": "#3F4D63", "cream": "#EFE6D5",
}
# Material slot per palette swatch (names match res://assets/materials/*.tres for easy override).

def hex_rgb(h, linear=True):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    if linear:
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return c

def cell_center_uv(name):
    cx, cy = CELLS[name]
    return ((cx * 16 + 8) / 64.0, 1.0 - (cy * 16 + 8) / 64.0)

RNG = random.Random(7)
def seed(s):
    RNG.seed(s)
def rr(a, b):
    return RNG.uniform(a, b)

# --------------------------------------------------------------------------- scene
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 1.0
    sc.render.fps = 24
    for name in ("SOURCE", "EXPORT", "PREVIEW_ONLY"):
        col = bpy.data.collections.new(name); sc.collection.children.link(col)
    return sc

def col(name):
    return bpy.data.collections[name]

# --------------------------------------------------------------------------- materials
_mats = {}
def palette_image():
    img = bpy.data.images.get("master_palette.png")
    if img is None:
        img = bpy.data.images.load(PALETTE_PATH)
    return img

def material(kind):
    """kind: matte_world | matte_foliage | matte_iron | matte_flame"""
    if kind in _mats and _mats[kind].name in bpy.data.materials:
        return _mats[kind]
    m = bpy.data.materials.new(kind); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = palette_image(); tex.interpolation = "Closest"
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Color"
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs[6]); nt.links.new(vc.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    rough, metal, spec = 0.92, 0.0, 0.08
    if kind == "matte_foliage": rough, spec = 0.94, 0.06
    if kind == "matte_iron": rough, metal, spec = 0.72, 0.35, 0.12
    if kind == "matte_flame": rough, spec = 0.90, 0.06
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = spec
    if kind == "matte_flame":
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.2
    _mats[kind] = m
    return m

def mat_kind_for(pal):
    if pal == "iron": return "matte_iron"
    if pal == "flame": return "matte_flame"
    return "matte_world"

# --------------------------------------------------------------------------- mesh building
def new_obj(name, bm, pal, mat=None, collection="SOURCE"):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); col(collection).objects.link(ob)
    ob["pal"] = pal; ob["mat"] = mat or mat_kind_for(pal)
    return ob

def frame_from(axis):
    axis = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.95 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized(); v = axis.cross(u).normalized()
    return u, v

def loft(rings, cap_start=True, cap_end=True, closed=True):
    """rings: list of lists of Vector (equal length, CCW around the axis). Returns bmesh."""
    bm = bmesh.new(); vr = []
    for ring in rings:
        vr.append([bm.verts.new(p) for p in ring])
    n = len(rings[0])
    for a, b in zip(vr[:-1], vr[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if closed and cap_start and len(rings[0]) > 2: bm.faces.new(list(reversed(vr[0])))
    if closed and cap_end and len(rings[-1]) > 2: bm.faces.new(vr[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def ring(center, axis, radius_fn, n, phase=0.0, u=None, v=None):
    if u is None: u, v = frame_from(axis)
    pts = []
    for i in range(n):
        t = phase + 2 * math.pi * i / n
        r = radius_fn(t) if callable(radius_fn) else radius_fn
        if isinstance(r, (tuple, list)):
            pts.append(Vector(center) + u * math.cos(t) * r[0] + v * math.sin(t) * r[1])
        else:
            pts.append(Vector(center) + (u * math.cos(t) + v * math.sin(t)) * r)
    return pts

def tube(path, radius, n=8, radius_fn=None, cap=True, jitter=0.0, flatten=(1.0, 1.0), twist=0.0):
    """Sweep along a polyline with parallel-transport frames. radius_fn(s 0..1, theta)->r"""
    path = [Vector(p) for p in path]
    tangents = []
    for i in range(len(path)):
        a = path[max(i - 1, 0)]; b = path[min(i + 1, len(path) - 1)]
        tangents.append((b - a).normalized())
    u, v = frame_from(tangents[0])
    rings = []; L = len(path)
    for i, (p, t) in enumerate(zip(path, tangents)):
        if i > 0:
            # parallel transport
            prev = tangents[i - 1]
            axis = prev.cross(t)
            if axis.length > 1e-6:
                ang = prev.angle(t); rot = Matrix.Rotation(ang, 3, axis.normalized())
                u = (rot @ u).normalized(); v = (rot @ v).normalized()
        s = i / max(L - 1, 1)
        def rf(th, s=s):
            r = radius_fn(s, th) if radius_fn else radius
            if jitter: r *= 1.0 + jitter * noise.noise(Vector((math.cos(th) * 2, math.sin(th) * 2, s * 5 + i)))
            return (r * flatten[0], r * flatten[1])
        rings.append(ring(p, t, rf, n, phase=twist * s, u=u, v=v))
    return loft(rings, cap, cap)

def blob(center, radii, subdiv=2, lump=0.18, lump_scale=1.4, seed_off=0.0, flat_bottom=None, droop=0.0):
    """Hand-pushed lumpy volume (starts as an icosphere and is reshaped heavily)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    c = Vector(center)
    for vtx in bm.verts:
        d = vtx.co.normalized()
        n = noise.fractal(d * lump_scale + Vector((seed_off, seed_off * 0.7, seed_off * 1.3)), 0.6, 2.0, 3)
        r = 1.0 + lump * n
        p = Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2])) * r
        if flat_bottom is not None and p.z < -radii[2] * flat_bottom:
            p.z = -radii[2] * flat_bottom + (p.z + radii[2] * flat_bottom) * 0.25
        if droop:
            horiz = math.hypot(p.x / radii[0], p.y / radii[1])
            p.z -= droop * radii[2] * horiz ** 2
        vtx.co = c + p
    return bm

def push(bm, fn):
    for vtx in bm.verts:
        vtx.co = fn(vtx.co.copy())
    return bm

def transform(bm, mat):
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return bm

# --------------------------------------------------------------------------- modifier stack
_tex = {}
def clouds_tex(scale=0.8, key="clouds"):
    k = (key, scale)
    if k not in _tex:
        t = bpy.data.textures.new(f"{key}_{scale}", "CLOUDS")
        t.noise_scale = scale; t.noise_depth = 2; t.noise_basis = "ORIGINAL_PERLIN"
        _tex[k] = t
    return _tex[k]

def stack(ob, bevel=0.04, displace=None, noise_scale=0.8, segments=2, solidify=None):
    if solidify:
        s = ob.modifiers.new("Solidify", "SOLIDIFY"); s.thickness = solidify; s.offset = 0.0
        s.use_even_offset = True
    b = ob.modifiers.new("Bevel", "BEVEL")
    b.width = bevel; b.segments = segments; b.limit_method = "ANGLE"; b.angle_limit = math.radians(30)
    b.use_clamp_overlap = True
    if displace:
        d = ob.modifiers.new("OrganicWarble", "DISPLACE")
        d.texture = clouds_tex(noise_scale); d.strength = displace; d.mid_level = 0.5
        d.texture_coords = "GLOBAL"
    w = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); w.keep_sharp = True; w.weight = 50
    return ob

# --------------------------------------------------------------------------- bake / export
def _set_uv(me, pal, spread=0.05):
    uvl = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    cu, cv = cell_center_uv(pal)
    xs = [v.co for v in me.vertices]
    if not xs: return
    mn = Vector((min(p.x for p in xs), min(p.y for p in xs), min(p.z for p in xs)))
    mx = Vector((max(p.x for p in xs), max(p.y for p in xs), max(p.z for p in xs)))
    size = max((mx - mn).length, 1e-4)
    for poly in me.polygons:
        nrm = poly.normal; ax = max(range(3), key=lambda i: abs(nrm[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for li in poly.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            du = ((p[a] - mn[a]) / size - 0.5) * spread
            dv = ((p[b] - mn[b]) / size - 0.5) * spread
            uvl.data[li].uv = (cu + du, cv + dv)  # stays within +-0.025 UV (cell half-width 0.125)

def bake_parts(parts, name, bones_of=None, ao_dist=0.5, ao_strength=0.5, ground_occluder=True, ao_rays=20):
    """Apply modifiers, set palette UVs/materials, join into one mesh in EXPORT, bake vertex AO."""
    dg = bpy.context.evaluated_depsgraph_get()
    baked = []
    for ob in parts:
        ev = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(ob.matrix_world)
        _set_uv(me, ob["pal"])
        me.materials.clear(); me.materials.append(material(ob["mat"]))
        nb = bpy.data.objects.new(ob.name + "_baked", me); col("EXPORT").objects.link(nb)
        if bones_of is not None:
            spec = bones_of(ob)
            if isinstance(spec, str):
                g = nb.vertex_groups.new(name=spec); g.add(range(len(me.vertices)), 1.0, "REPLACE")
            else:  # callable(vertex co) -> {bone: weight}
                groups = {}
                for v in me.vertices:
                    for bn, w in spec(v.co).items():
                        if bn not in groups: groups[bn] = nb.vertex_groups.new(name=bn)
                        if w > 0: groups[bn].add([v.index], w, "REPLACE")
        baked.append(nb)
    bpy.ops.object.select_all(action="DESELECT")
    for b in baked: b.select_set(True)
    bpy.context.view_layer.objects.active = baked[0]
    bpy.ops.object.join()
    out = bpy.context.view_layer.objects.active
    out.name = name; out.data.name = name
    # merge identical material slots
    _merge_material_slots(out)
    bake_ao(out, ao_dist, ao_strength, ground_occluder, rays=ao_rays)
    return out

def _merge_material_slots(ob):
    me = ob.data; uniq = []; remap = {}
    for i, m in enumerate(me.materials):
        if m not in uniq: uniq.append(m)
        remap[i] = uniq.index(m)
    idx = [remap[p.material_index] for p in me.polygons]
    me.materials.clear()
    for m in uniq: me.materials.append(m)
    for p, i in zip(me.polygons, idx): p.material_index = i

def bake_ao(ob, dist=0.5, strength=0.5, ground=True, rays=20):
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    if ground:
        g = bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
        for vtx in g["verts"]: vtx.co.z = -0.002
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm); bm.free()
    rng = random.Random(3)
    dirs = []
    for i in range(rays):  # cosine-ish hemisphere (local z up)
        u1, u2 = (i + 0.5) / rays, rng.random()
        r = math.sqrt(u1); th = 2 * math.pi * (u2 + i * 0.618)
        dirs.append(Vector((r * math.cos(th), r * math.sin(th), math.sqrt(max(0, 1 - u1)))))
    me.calc_loop_triangles()
    vn = [Vector(v.normal) for v in me.vertices]
    occ = []
    for v, n in zip(me.vertices, vn):
        if n.length < 1e-6: occ.append(0.0); continue
        t = n.normalized(); u, w = frame_from(t)
        hit = 0
        org = v.co + t * 0.004
        for d in dirs:
            ray = (u * d.x + w * d.y + t * d.z).normalized()
            loc, *_ = tree.ray_cast(org, ray, dist)
            if loc is not None: hit += 1
        occ.append(hit / len(dirs))
    if "Color" in me.color_attributes: me.color_attributes.remove(me.color_attributes["Color"])
    ca = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    for i, o in enumerate(occ):
        a = max(0.42, 1.0 - strength * o)
        ca.data[i].color = (a, a, a, 1.0)
    me.color_attributes.active_color = ca
    me.attributes.default_color_name = "Color"; me.attributes.active_color_name = "Color"

def tri_count(ob):
    ob.data.calc_loop_triangles(); return len(ob.data.loop_triangles)

def dims(ob):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector((min(p.x for p in vs), min(p.y for p in vs), min(p.z for p in vs)))
    mx = Vector((max(p.x for p in vs), max(p.y for p in vs), max(p.z for p in vs)))
    return mn, mx

def save_blend(asset):
    os.makedirs(BLEND_DIR, exist_ok=True)
    palette_image().filepath = "//../../assets/materials/master_palette.png"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, asset + ".blend"), relative_remap=True)

def export_glb(asset, objs):
    os.makedirs(MODELS_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(MODELS_DIR, asset + ".glb")
    has_anim = any(o.type == "ARMATURE" for o in objs)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
        export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_image_format="AUTO",
        export_animations=has_anim, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_def_bones=False, export_skins=has_anim, export_extras=False, export_cameras=False,
        export_lights=False, export_anim_slide_to_zero=True, export_optimize_animation_size=False)
    return path

# --------------------------------------------------------------------------- preview sheet
def _simple_mat(name, rgb, rough=0.95):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.1
    return m

def reference_figure(x, y=0.0):
    """1.5m gray human-scale silhouette (preview only, never exported)."""
    pc = "PREVIEW_ONLY"; gray = _simple_mat("ref_gray", (0.11, 0.11, 0.115))
    body = tube([(0, 0, 0.0), (0, 0, 0.45), (0, 0, 0.9), (0, 0, 1.2)], 0.17, n=16,
                radius_fn=lambda s, th: 0.13 + 0.05 * math.sin(min(s, 0.95) * math.pi * 0.9))
    head = blob((0, 0, 1.36), (0.11, 0.11, 0.14), subdiv=2, lump=0.0)
    objs = []
    for nm, bm in (("ref_body", body), ("ref_head", head)):
        ob = new_obj(nm, bm, "slate", collection=pc); ob.data.materials.append(gray)
        ob.location = (x, y, 0); objs.append(ob)
    return objs

def _world(color_hex, strength):
    w = bpy.data.worlds.get("preview_world") or bpy.data.worlds.new("preview_world")
    w.use_nodes = True; bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*hex_rgb(color_hex), 1); bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w

def _look(cam, target, pitch_deg, yaw_deg, dist):
    e, y = math.radians(-pitch_deg), math.radians(yaw_deg)
    dirv = Vector((math.cos(e) * math.sin(y), -math.cos(e) * math.cos(y), math.sin(e)))  # target -> camera
    cam.location = Vector(target) + dirv * dist
    fwd = (Vector(target) - cam.location).normalized()
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()

def render_sheet(asset, targets, notes="", closeup_frame=None, closeup_focus=None, ref_side=1.0, view_hook=None, yaw_offset=0.0):
    sc = bpy.context.scene
    for o in col("SOURCE").objects: o.hide_render = True
    # bounds
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for t in targets:
        if t.type != "MESH": continue
        a, b = dims(t); mn = Vector(map(min, mn, a)); mx = Vector(map(max, mx, b))
    # reference figure stands beside the asset, offset along the exploration camera's right vector
    ya = math.radians(30 + yaw_offset); right = Vector((math.cos(ya), math.sin(ya), 0)) * (1 if ref_side > 0 else -1)
    cxy = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0))
    half = max(abs(right.x) * (mx.x - mn.x), abs(right.y) * (mx.y - mn.y)) / 2
    rp = cxy + right * (half + 0.6)
    ref = reference_figure(rp.x, rp.y)
    amn = Vector((min(mn.x, rp.x - 0.3), min(mn.y, rp.y - 0.3), mn.z))
    amx = Vector((max(mx.x, rp.x + 0.3), max(mx.y, rp.y + 0.3), max(mx.z, 1.5)))
    # ground
    gm = _simple_mat("ground", hex_rgb("#5B5547"), 0.98)
    gb = bmesh.new(); bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=80)
    g = new_obj("preview_ground", gb, "slate", collection="PREVIEW_ONLY"); g.data.materials.append(gm)
    # camera + lights
    cd = bpy.data.cameras.new("preview_cam"); cd.lens_unit = "FOV"; cd.angle = math.radians(28)
    cd.sensor_fit = "HORIZONTAL"; cd.clip_end = 500
    cam = bpy.data.objects.new("preview_cam", cd); col("PREVIEW_ONLY").objects.link(cam); sc.camera = cam
    sd = bpy.data.lights.new("sun_morning", "SUN"); sd.color = hex_rgb("#FFF1D6"); sd.energy = 3.2; sd.angle = math.radians(3)
    sun = bpy.data.objects.new("sun_morning", sd); col("PREVIEW_ONLY").objects.link(sun)
    sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))
    pd = bpy.data.lights.new("amber_point", "POINT"); pd.color = hex_rgb("#FFB35C", False); pd.shadow_soft_size = 0.08
    pt = bpy.data.objects.new("amber_point", pd); col("PREVIEW_ONLY").objects.link(pt)
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 40
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 720, 540; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
    sc.render.film_transparent = False
    vfov = 2 * math.atan(math.tan(math.radians(14)) * 540 / 720)

    def fit(lo, hi, margin=1.12):
        c = (lo + hi) * 0.5; r = (hi - lo).length * 0.5
        return c, r / math.sin(vfov / 2) * margin

    c_all, d_all = fit(amn, amx)
    c_ast, d_ast = fit(mn, mx, 0.95)
    if closeup_focus: c_ast, d_ast = closeup_focus
    views = [
        ("A  Exploration  -30deg  28FOV  morning sun #FFF1D6", -30, 30, c_all, max(16.0, d_all), "day"),
        ("B  Build view  -50deg  28FOV", -50, 30, c_all, max(20.0, d_all), "day"),
        ("C  Close-up 3/4", -20, -38, c_ast, d_ast, "day"),
        ("D  Rainy dusk  #3F4D63 ambient + #FFB35C point", -25, 30, c_all, d_all, "dusk"),
    ]
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    tiles = []
    for i, (label, pitch, yaw, tgt, dist, mood) in enumerate(views):
        if mood == "day":
            _world("#EFE4CE", 0.55); sun.hide_render = False; pt.hide_render = True
        else:
            _world("#3F4D63", 0.9); sun.hide_render = True; pt.hide_render = False
            span = max((mx - mn).length, 1.0)
            pd.energy = 60 * span
            low = [t.matrix_world @ v.co for t in targets if t.type == "MESH" for v in t.data.vertices if v.co.z < min(1.2, mx.z * 0.5)]
            bx = sum(p.x for p in low) / len(low); bmin_y = min(p.y for p in low); bmin_x = min(p.x for p in low)
            pt.location = Vector((bmin_x - 0.25 * span ** 0.5, bmin_y - 0.3 * span ** 0.5, min(1.35, mx.z * 0.55 + 0.4)))
        if closeup_frame is not None:
            sc.frame_set(closeup_frame if label.startswith("C") else 0)
        if view_hook: view_hook(i)
        _look(cam, tgt, pitch, yaw + yaw_offset, dist)
        fp = os.path.join(PREVIEW_DIR, f"_tile_{asset}_{i}.png")
        sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append((fp, label))
    _compose(asset, tiles, notes)
    for o in ref: o.hide_render = True

def _compose(asset, tiles, notes):
    """Blender's bundled Python has no PIL, so the 2x2 sheet is assembled by system python3."""
    import json, subprocess
    spec = os.path.join(PREVIEW_DIR, f"_tiles_{asset}.json")
    with open(spec, "w") as fh:
        json.dump({"asset": asset, "notes": notes, "tiles": tiles,
                   "out": os.path.join(PREVIEW_DIR, f"preview_{asset}.png")}, fh)
    subprocess.run(["python3", os.path.join(HERE, "compose_sheet.py"), spec], check=True)

def report(asset, ob_mesh, extra=""):
    mn, mx = dims(ob_mesh)
    s = (f"[REPORT] {asset}: tris={tri_count(ob_mesh)} W={mx.x - mn.x:.3f} D={mx.y - mn.y:.3f} "
         f"H={mx.z - mn.z:.3f} zmin={mn.z:.3f} zmax={mx.z:.3f} xcen={(mn.x + mx.x) / 2:.3f} ycen={(mn.y + mx.y) / 2:.3f} {extra}")
    print(s)
    with open(os.path.join("/tmp", f"report_{asset}.txt"), "w") as fh: fh.write(s + "\n")

def lathe(outline_fn, profile, n=20, center=(0, 0, 0), top_fan=True, bottom_cap=True, wobble=0.0, wseed=0.0):
    """Organic lathe: outline_fn(theta)->(rx, ry); profile = [(scale, z, (dx, dy)?), ...] bottom->top.
    The top converges to a domed fan so stones/caps read soft, not like a cylinder lid."""
    c = Vector(center); rings = []
    for k, pr in enumerate(profile):
        sc_, z = pr[0], pr[1]; off = pr[2] if len(pr) > 2 else (0, 0)
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            rx, ry = outline_fn(t)
            w = 1.0 + wobble * noise.noise(Vector((math.cos(t) * 1.7 + wseed, math.sin(t) * 1.7, z * 2.3)))
            pts.append(c + Vector((math.cos(t) * rx * sc_ * w + off[0], math.sin(t) * ry * sc_ * w + off[1], z)))
        rings.append(pts)
    bm = loft(rings, cap_start=bottom_cap, cap_end=not top_fan)
    if top_fan:
        top = rings[-1]; zc = sum(p.z for p in top) / n
        apex = bm.verts.new(Vector((sum(p.x for p in top) / n, sum(p.y for p in top) / n, profile[-1][3] if len(profile[-1]) > 3 else zc)))
        bm.verts.ensure_lookup_table()
        last = list(bm.verts)[-(n + 1):-1]
        for i in range(n):
            bm.faces.new((last[i], last[(i + 1) % n], apex))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def lobed(rx, ry, lobes=((2, 0.07), (3, 0.05), (5, 0.03)), phase_seed=0.0):
    ph = [phase_seed * (1.3 + i) for i in range(len(lobes))]
    def f(t):
        k = 1.0 + sum(a * math.sin(m * t + p) for (m, a), p in zip(lobes, ph))
        return (rx * k, ry * k)
    return f

def clamp_skirt(ob, zmin=-0.05):
    """Ground-embedding skirt never goes deeper than zmin (keeps bottom-centre origin honest)."""
    for v in ob.data.vertices:
        if v.co.z < zmin: v.co.z = zmin

def slate_outline(rx, ry, ph, n, jit=(0.9, 1.06), lobes=((2, 0.06), (3, 0.05))):
    """Hand-chipped outline: per-vertex radius jitter on broad lobes -> slate, not a pebble."""
    js = [rr(*jit) for _ in range(n)]
    base = lobed(rx, ry, lobes=lobes, phase_seed=ph)
    def f(t):
        i = int(round(t / (2 * math.pi) * n)) % n
        a, b = base(t); return (a * js[i], b * js[i])
    return f

def moss_from(bm_src, up=0.45, offset=0.022, nseed=0.0, nscale=1.6, bias=0.0):
    """Conforming moss shell: keep upward-facing faces of a rock (noisy threshold -> ragged edge),
    lift them along the normal so the moss drapes over the stone instead of floating as a plate."""
    bm = bm_src.copy()
    bm.normal_update()
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        n = noise.noise(c * nscale + Vector((nseed, nseed * 0.5, 0)))
        if f.normal.z < up + 0.35 * n - bias:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    return bm

# --------------------------------------------------------------------------- characters
from mathutils import Quaternion

def make_armature(name, bones, scale=1.0):
    """bones: [(name, head, tail, parent)] in Blender space (character faces +Y)."""
    arm = bpy.data.armatures.new(name + "_rig"); ob = bpy.data.objects.new(name + "_rig", arm)
    col("EXPORT").objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, h, t, p in bones:
        eb = arm.edit_bones.new(n); eb.head = Vector(h) * scale; eb.tail = Vector(t) * scale; eb.roll = 0.0
        if p: eb.parent = arm.edit_bones[p]; eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob

def bind(mesh_ob, arm_ob):
    # Armature modifier only (no object parenting) so the skinned mesh exports as a root node (glTF-validator clean).
    m = mesh_ob.modifiers.new("Armature", "ARMATURE"); m.object = arm_ob
    return m

def bake_action(arm_ob, name, frames, pose_fn):
    """pose_fn(frame) -> {bone: ([(axis_in_rest_space, degrees), ...], loc_in_rest_space or None)}.
    Axes are given in armature rest space and converted per bone, so +X pitch means the same thing on every bone.
    Keys 0..frames inclusive; the last frame equals the first so Godot loops seamlessly."""
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm_ob.animation_data_create(); arm_ob.animation_data.action = act
    for f in range(frames + 1):
        pose = pose_fn(f % frames)
        for pb in arm_ob.pose.bones:
            pb.rotation_mode = "QUATERNION"
            rots, loc = pose.get(pb.name, ([], None))
            M = pb.bone.matrix_local.to_3x3().inverted()
            q = Quaternion()
            for axis, deg in rots:
                q = q @ Quaternion((M @ Vector(axis)).normalized(), math.radians(deg))
            pb.rotation_quaternion = q
            pb.location = (M @ Vector(loc)) if loc else Vector((0, 0, 0))
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
    for fc in act.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"
    return act

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def boundary_loops(bm):
    """Ordered vertex loops along open boundary edges (e.g. a hood's face opening)."""
    edges = [e for e in bm.edges if len(e.link_faces) == 1]
    adj = {}
    for e in edges:
        a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen = set(); loops = []
    for start in adj:
        if start in seen: continue
        loop = [start]; seen.add(start); prev = None; cur = start
        while True:
            nxt = [v for v in adj[cur] if v is not prev and v not in seen]
            if not nxt: break
            prev, cur = cur, nxt[0]; loop.append(cur); seen.add(cur)
        loops.append([v.co.copy() for v in loop])
    return sorted(loops, key=len, reverse=True)

def gauss_push(bm, center, direction, amount, radius, falloff_axes=(1, 1, 1)):
    """Sculpt-style push: move verts near center along direction with a gaussian falloff."""
    c = Vector(center); d = Vector(direction)
    for v in bm.verts:
        r = v.co - c; r = Vector((r.x * falloff_axes[0], r.y * falloff_axes[1], r.z * falloff_axes[2]))
        w = math.exp(-(r.length / radius) ** 2)
        if w > 1e-3: v.co += d * amount * w
    return bm

def spline(points, per=6, closed=False):
    """Catmull-Rom resample so straps/cords bend like leather, not like kinked wire."""
    P = [Vector(p) for p in points]
    if closed and (P[0] - P[-1]).length < 1e-6: P = P[:-1]
    n = len(P); out = []
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = P[(i - 1) % n] if closed else P[max(i - 1, 0)]
        p1 = P[i % n]; p2 = P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed else P[min(i + 2, n - 1)]
        for k in range(per):
            t = k / per; t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[0] if closed else P[-1])
    return out
