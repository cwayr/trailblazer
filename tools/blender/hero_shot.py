"""3/4 hero close-up of a character in its idle rest pose (no reference figure).
blender -b art_src/blend/char_ranger.blend -P tools/blender/hero_shot.py -- char_ranger art_src/turntable/hero_char_ranger_after.png"""
import bpy, sys, math, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
asset, outp = argv[0], argv[1]
sc = bpy.context.scene
rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
rig.animation_data.action = bpy.data.actions["idle"]; sc.frame_set(0)
for o in bpy.data.objects:
    if o.name.startswith("ref_"): o.hide_render = True
sun = bpy.data.objects["sun_morning"]; sun.hide_render = False
sun.rotation_euler = (math.radians(52), 0, math.radians(-145))   # key from front-left, high
pt = bpy.data.objects["amber_point"]; pt.hide_render = False; pt.data.energy = 18
pt.location = (0.75, -0.55, 1.35)                                # warm amber rim from behind-right
bg = bpy.data.worlds["preview_world"].node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.85, 0.79, 0.68, 1); bg.inputs["Strength"].default_value = 0.5
cam = bpy.data.objects["preview_cam"]; cam.data.angle = math.radians(28)
tgt = Vector((0, 0.0, 0.84)); y = math.radians(180 + 38); e = math.radians(10); d = 3.55
cam.location = tgt + Vector((math.cos(e) * math.sin(y), -math.cos(e) * math.cos(y), math.sin(e))) * d
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = 1200, 1350; sc.cycles.samples = 96
sc.render.filepath = os.path.abspath(outp); bpy.ops.render.render(write_still=True)
