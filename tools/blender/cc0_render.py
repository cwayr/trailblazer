"""Render helpers for the CC0 ranger mockup (views beside the 1.5 m reference, before/after tiles)."""
import bpy, math, os, json, subprocess
from mathutils import Vector
import diorama_lib as L

def setup(res=(640, 640), samples=40):
    sc = bpy.context.scene
    if "cc0_cam" not in bpy.data.objects:
        cd = bpy.data.cameras.new("cc0_cam"); cd.lens_unit = "FOV"; cd.angle = math.radians(28); cd.clip_end = 400
        cam = bpy.data.objects.new("cc0_cam", cd); L.col("PREVIEW_ONLY").objects.link(cam)
        sd = bpy.data.lights.new("cc0_sun", "SUN"); sd.color = L.hex_rgb("#FFF1D6"); sd.energy = 3.2; sd.angle = math.radians(3)
        sun = bpy.data.objects.new("cc0_sun", sd); L.col("PREVIEW_ONLY").objects.link(sun)
        sun.rotation_euler = (math.radians(50), 0, math.radians(145))   # front-left key on a +Y-facing figure
        fd = bpy.data.lights.new("cc0_fill", "AREA"); fd.energy = 60; fd.size = 3; fd.color = L.hex_rgb("#FFE9CF")
        fill = bpy.data.objects.new("cc0_fill", fd); L.col("PREVIEW_ONLY").objects.link(fill)
        fill.location = (-2.0, 3.0, 2.0); fill.rotation_euler = (Vector((0, 0, 1.0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
        gm = L._simple_mat("cc0_ground", L.hex_rgb("#5B5547"), 0.98)
        import bmesh
        gb = bmesh.new(); bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=80)
        g = L.new_obj("cc0_ground", gb, "slate", collection="PREVIEW_ONLY"); g.data.materials.append(gm)
        if "ref_body" not in bpy.data.objects: L.reference_figure(0.0, 0.0)
    sc.camera = bpy.data.objects["cc0_cam"]
    for n in ("sun_morning", "amber_point", "preview_ground"):   # lights left behind by render_sheet / older previews
        if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
    for n in ("cc0_sun", "cc0_fill", "cc0_ground"): bpy.data.objects[n].hide_render = False
    L._world("#EFE4CE", 0.55)
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100

def refs(visible, pos=(0.75, 0.0)):
    for n in ("ref_body", "ref_head"):
        o = bpy.data.objects.get(n)
        if o: o.hide_render = not visible; o.location = (pos[0], pos[1], 0)

def shot(fp, yaw, pitch, dist, tgt, ref=True, ref_side=0.8, res=None):
    """yaw 180 = looking at the front of a +Y-facing character."""
    sc = bpy.context.scene
    if res: sc.render.resolution_x, sc.render.resolution_y = res
    y = math.radians(yaw); right = Vector((math.cos(y), math.sin(y), 0))
    refs(ref, (right * ref_side).xy)
    cam = bpy.data.objects["cc0_cam"]
    e = math.radians(-pitch)
    d = Vector((math.cos(e) * math.sin(y), -math.cos(e) * math.cos(y), math.sin(e)))
    cam.location = Vector(tgt) + d * dist
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    return fp

def set_clip(rig, name, frame):
    rig.animation_data_create(); rig.animation_data.action = bpy.data.actions[name]
    bpy.context.scene.frame_set(frame)

STD = [  # name, yaw, pitch, dist, target, ref, label
    ("front", 180, -8, 5.2, (0, 0, 0.76), True, "front"),
    ("three_q", 215, -10, 5.2, (0, 0, 0.76), True, "front 3/4"),
    ("side", 270, -8, 5.2, (0, 0, 0.76), True, "right side"),
    ("back", 20, -14, 5.2, (0, 0, 0.76), True, "back (pack + bedroll)"),
    ("face", 210, -6, 1.15, (0, 0.02, 1.30), False, "3/4 face close-up"),
    ("game", 210, -30, 16.0, (0, 0, 0.75), True, "game cam -30 / 16 m"),
]

def sheet(tiles, out, title, cols=3):
    here = os.path.dirname(os.path.abspath(__file__))
    spec = out.replace(".png", "_sheet.json")
    json.dump({"tiles": tiles, "out": out, "title": title, "cols": cols}, open(spec, "w"))
    subprocess.run(["python3", os.path.join(here, "grid_sheet.py"), spec], check=True)
    os.remove(spec)
