"""Side/back pose-check renders for rigged characters (supplements the 4-view sheet).
blender -b art_src/blend/char_ranger.blend -P tools/blender/posecheck.py -- char_ranger idle:0:90 walk:0:90 walk:6:90 walk:6:0"""
import bpy, sys, math, os, json, subprocess
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:]
asset, specs = argv[0], argv[1:]
sc = bpy.context.scene
rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
cam = bpy.data.objects["preview_cam"]
for o in bpy.data.objects:
    if o.name.startswith("ref_"): o.hide_render = True
bpy.data.objects["sun_morning"].hide_render = False; bpy.data.objects["amber_point"].hide_render = True
bg = bpy.data.worlds["preview_world"].node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.85, 0.8, 0.7, 1); bg.inputs["Strength"].default_value = 0.55
H = max(v.co.z for v in bpy.data.objects[asset].data.vertices)
sc.render.resolution_x, sc.render.resolution_y = 720, 540; sc.cycles.samples = 24
tiles = []
for i, sp in enumerate(specs):
    act, fr, yaw = sp.split(":")
    rig.animation_data.action = bpy.data.actions[act]; sc.frame_set(int(fr))
    y = math.radians(float(yaw)); d = H * 3.6; tgt = Vector((0, 0, H * 0.5))
    cam.location = tgt + Vector((math.sin(y) * d, -math.cos(y) * d, H * 0.25))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    fp = os.path.join(REPO, "art_src", "previews", f"_pc_{asset}_{i}.png")
    sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    tiles.append((fp, f"{act} frame {fr}  (camera yaw {yaw} deg)"))
spec = os.path.join(REPO, "art_src", "previews", f"_pc_{asset}.json")
json.dump({"asset": asset, "notes": " pose check", "tiles": tiles,
           "out": os.path.join(REPO, "art_src", "previews", f"posecheck_{asset}.png")}, open(spec, "w"))
subprocess.run(["python3", os.path.join(HERE, "compose_sheet.py"), spec], check=True)
