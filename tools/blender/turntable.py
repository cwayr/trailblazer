"""Artist turntable for a rigged character: 8 orbit views + 3/4 face close-up + back view + -30deg/16m game cam,
each beside the 1.5 m reference figure. Tiles are kept so before/after sheets can be compared angle-for-angle.
blender -b art_src/blend/char_ranger.blend -P tools/blender/turntable.py -- char_ranger before"""
import bpy, sys, math, os, json, subprocess
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:]
asset, tag = argv[0], argv[1]
out = os.path.join(REPO, "art_src", "turntable", tag); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
rig.animation_data.action = bpy.data.actions["idle"]; sc.frame_set(0)
cam = bpy.data.objects["preview_cam"]; cam.data.angle = math.radians(28)
refs = [o for o in bpy.data.objects if o.name.startswith("ref_")]
sun = bpy.data.objects["sun_morning"]; sun.hide_render = False; bpy.data.objects["amber_point"].hide_render = True
bg = bpy.data.worlds["preview_world"].node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.85, 0.79, 0.68, 1); bg.inputs["Strength"].default_value = 0.55
sc.render.resolution_x, sc.render.resolution_y = 640, 640; sc.cycles.samples = 32
H = 1.5
def place_ref(yaw_deg, side=0.75):
    y = math.radians(yaw_deg); right = Vector((math.cos(y), math.sin(y), 0))
    base = right * side
    for o in refs: o.hide_render = False; o.location = (base.x, base.y, 0)
def shot(name, yaw, pitch, dist, tgt, ref=True, ref_side=0.75, res=(640, 640)):
    sc.render.resolution_x, sc.render.resolution_y = res
    if ref: place_ref(yaw, ref_side)
    else:
        for o in refs: o.hide_render = True
    e, y = math.radians(-pitch), math.radians(yaw)
    d = Vector((math.cos(e) * math.sin(y), -math.cos(e) * math.cos(y), math.sin(e)))
    cam.location = Vector(tgt) + d * dist
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
    fp = os.path.join(out, f"{name}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    return fp
tiles = []
# character faces +Y: camera yaw 180 = front view
for k in range(8):
    yaw = 180 + 45 * k
    lbl = ["front", "front-left 3/4", "left side", "back-left 3/4", "back", "back-right 3/4", "right side", "front-right 3/4"][k]
    tiles.append((shot(f"orbit_{k}", yaw, -12, 5.6, (0.37, 0, 0.78) if False else (0, 0, 0.78), ref_side=0.8), f"orbit {45*k} deg - {lbl}"))
tiles.append((shot("face_34", 180 + 35, -8, 1.25, (0, 0.02, 1.32), ref=False), "3/4 face close-up"))
tiles.append((shot("back_pack", 0 + 20, -22, 2.4, (0, -0.15, 1.05), ref=False), "back: pack + bedroll"))
tiles.append((shot("game_cam", 180 + 30, -30, 16.0, (0, 0, 0.75), ref_side=0.9), "game cam -30 deg / 16 m"))
spec = os.path.join(out, "_sheet.json")
json.dump({"tiles": tiles, "out": os.path.join(REPO, "art_src", "turntable", f"turntable_{asset}_{tag}.png"), "title": f"{asset} turntable - {tag}"}, open(spec, "w"))
subprocess.run(["python3", os.path.join(HERE, "grid_sheet.py"), spec], check=True)
