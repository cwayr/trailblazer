"""Render helpers for the CC0 dog mockup: views beside the 1.5 m reference and the official ranger."""
import bpy, math, os
from mathutils import Vector, Matrix
import diorama_lib as L
import cc0_render as R

def add_ranger(pos=(0.9, 0.0), yaw_deg=0.0, clip="idle", frame=12):
    """Import the official char_ranger.glb beside the dog (preview only)."""
    if "rng_root" in bpy.data.objects:
        return bpy.data.objects["rng_root"]
    before = set(bpy.data.objects); acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(L.MODELS_DIR, "char_ranger.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new("rng_root", None); L.col("PREVIEW_ONLY").objects.link(root)
    ico = [o for o in new if o.type == "MESH" and o.name.startswith("Icosphere")]
    new = [o for o in new if o not in ico]
    for o in ico: bpy.data.objects.remove(o, do_unlink=True)
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        L.col("PREVIEW_ONLY").objects.link(o)
        if o.parent is None: o.parent = root
    arm = next(o for o in new if o.type == "ARMATURE")
    if arm.animation_data:
        for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
    act = next((a for a in bpy.data.actions if a not in acts and a.name.split("_")[0] == clip), None) \
        or next(a for a in bpy.data.actions if a not in acts and clip in a.name)
    arm.animation_data_create(); arm.animation_data.action = act
    root["arm"] = arm.name; root["frame"] = frame
    root.location = (pos[0], pos[1], 0); root.rotation_euler = (0, 0, math.radians(yaw_deg))
    return root

def ranger_visible(v, pos=None, yaw_deg=None):
    root = bpy.data.objects.get("rng_root")
    if not root: return
    if pos is not None: root.location = (pos[0], pos[1], 0)
    if yaw_deg is not None: root.rotation_euler = (0, 0, math.radians(yaw_deg))
    for o in root.children_recursive: o.hide_render = not v

def shot(fp, yaw, pitch, dist, tgt, ref=False, ref_pos=None, res=None, lens_deg=28):
    sc = bpy.context.scene
    if res: sc.render.resolution_x, sc.render.resolution_y = res
    R.refs(ref, ref_pos or (0.9, -0.6))
    cam = bpy.data.objects["cc0_cam"]; cam.data.angle = math.radians(lens_deg)
    y = math.radians(yaw); e = math.radians(-pitch)
    d = Vector((math.cos(e) * math.sin(y), -math.cos(e) * math.cos(y), math.sin(e)))
    cam.location = Vector(tgt) + d * dist
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    return fp
