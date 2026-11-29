"""Candidate lineup for the CC0 ranger base: every candidate scaled to 1.5 m beside the 1.5 m reference.
blender -b --factory-startup -P tools/blender/cc0_lineup.py   (set CC0_SRC to the downloaded packs)"""
import bpy, sys, math, os, json, subprocess
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diorama_lib as L
B = os.environ.get("CC0_SRC", "/workspace/cc0_bases")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "art_src", "cc0_mockup"); os.makedirs(OUT, exist_ok=True)
UAL = f"{B}/quat_ual/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb"
FANT = f"{B}/quat_mcof/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/Male_Ranger.gltf"
UBC = f"{B}/quat_ubc/Universal Base Characters[Standard]/Base Characters/Godot - UE/Superhero_Male_FullBody.gltf"
KAY = f"{B}/kaykit_adv/addons/kaykit_character_pack_adventures/Characters/gltf/Rogue_Hooded.glb"
KMINI = f"{B}/kenney/mini-characters/Models/GLB format/character-male-d.glb"
KANIM = f"{B}/kenney/animated-characters-1/Model/characterMedium.fbx"
CANDS = [
 ("A  Quaternius Fantasy Ranger\n(Universal Base Char, Regular)", FANT, "ual"),
 ("B  Quaternius Universal Base\nSuperhero Male", UBC, "ual"),
 ("C  Quaternius UAL Mannequin", UAL, "Idle_Loop_Armature"),
 ("D  KayKit Adventurers\nRogue Hooded", KAY, "Idle_Rig"),
 ("E  Kenney Mini Characters\nmale-d", KMINI, "idle_character-male-d"),
 ("F  Kenney Animated Chars 1\ncharacterMedium (T-pose, criminalMaleA skin)", KANIM, None),
]
sc = L.reset_scene()
# grab UAL idle action once
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=UAL)
ual_objs = set(bpy.data.objects) - before
ual_idle = bpy.data.actions["Idle_Loop_Armature"]; ual_idle.use_fake_user = True
for o in ual_objs: bpy.data.objects.remove(o, do_unlink=True)
SKIP = ("Icosphere", "Knife", "Crossbow", "Throwable")
groups = []
for i, (label, path, act) in enumerate(CANDS):
    before = set(bpy.data.objects)
    if path.endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=path)
    else: bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if any(s in o.name for s in SKIP): o.hide_render = True; o.hide_viewport = True
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    if path.endswith(".fbx"):
        for o in new:
            if o.type == "MESH":
                m = bpy.data.materials.new("kenney_skin"); m.use_nodes = True; nt = m.node_tree
                bs = nt.nodes["Principled BSDF"]; tx = nt.nodes.new("ShaderNodeTexImage")
                tx.image = bpy.data.images.load(f"{B}/kenney/animated-characters-1/Skins/criminalMaleA.png")
                nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
                o.data.materials.clear(); o.data.materials.append(m)
    if arm and act:
        arm.animation_data_create()
        arm.animation_data.action = ual_idle if act == "ual" else bpy.data.actions[act]
    piv = bpy.data.objects.new(f"cand_{i}", None); sc.collection.objects.link(piv)
    for o in new:
        if o.parent is None: o.parent = piv
    groups.append((label, piv, [o for o in new if o.type == "MESH" and not o.hide_render], arm))
sc.frame_set(10)
for (_l,_p,_m,_a) in groups:
    print("MESHES", _l[:3], [(o.name, o.hide_render, o.type) for o in _m])
def bbox(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in meshes:
        e = o.evaluated_get(dg); m = e.to_mesh()
        for v in m.vertices:
            w = e.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        e.to_mesh_clear()
    return lo, hi
info = []
spacing = 1.45
for i, (label, piv, meshes, arm) in enumerate(groups):
    bpy.context.view_layer.update()
    lo, hi = bbox(meshes); h = hi.z - lo.z; s = 1.5 / h
    piv.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = bbox(meshes)
    x = (i + 1) * spacing
    piv.location.x += x - (lo.x + hi.x) / 2; piv.location.y -= (lo.y + hi.y) / 2; piv.location.z -= lo.z
    bpy.context.view_layer.update(); lo, hi = bbox(meshes)
    tris = 0
    for o in meshes:
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    info.append(dict(label=label.replace("\n", " "), raw_height=round(h, 3), scale=round(s, 4), W=round(hi.x - lo.x, 3), D=round(hi.y - lo.y, 3), tris=tris,
                     bones=len(arm.data.bones) if arm else 0, x=x))
    print("CAND", info[-1])
ref = L.reference_figure(0.0, 0.0)
gm = L._simple_mat("ground", L.hex_rgb("#5B5547"), 0.98)
import bmesh
gb = bmesh.new(); bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=80)
g = L.new_obj("ground", gb, "slate", collection="PREVIEW_ONLY"); g.data.materials.append(gm)
cd = bpy.data.cameras.new("cam"); cd.lens_unit = "FOV"; cd.angle = math.radians(28)
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
sd = bpy.data.lights.new("sun", "SUN"); sd.color = L.hex_rgb("#FFF1D6"); sd.energy = 3.2; sd.angle = math.radians(3)
sun = bpy.data.objects.new("sun", sd); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(-25))
L._world("#EFE4CE", 0.55)
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
cx = (len(CANDS)) * spacing / 2 + 0.2
def shoot(name, yaw, pitch, dist, res):
    sc.render.resolution_x, sc.render.resolution_y = res
    L._look(cam, (cx, 0, 0.78), pitch, yaw, dist)
    fp = f"{OUT}/{name}.png"; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); return fp
f1 = shoot("lineup_front", 0, -6, 23, (2400, 760))
f2 = shoot("lineup_34", -25, -12, 23, (2400, 760))
json.dump(info, open(f"{OUT}/lineup_info.json", "w"), indent=1)
