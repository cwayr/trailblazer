"""Render the standard cc0 views of any rigged ranger blend (same lights, cameras, frame) for side-by-sides.
blender -b art_src/blend/char_ranger.blend -P tools/blender/cc0_compare.py -- <outdir>"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc0_render as R
out = sys.argv[sys.argv.index("--") + 1:][0]
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
R.setup()
for name, yaw, pitch, dist, tgt, ref, lbl in R.STD:
    R.set_clip(rig, "idle", 12)
    R.shot(f"{out}/{name}.png", yaw, pitch, dist, tgt, ref)
R.set_clip(rig, "walk", 4)
R.shot(f"{out}/walk_4.png", 250, -8, 5.2, (0, 0, 0.76), True)
