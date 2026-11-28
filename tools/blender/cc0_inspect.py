"""Close inspection renders of the saved char_ranger_cc0.blend.
blender -b art_src/blend/char_ranger_cc0.blend -P tools/blender/cc0_inspect.py -- <outdir> [clip frame]"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc0_render as R
a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]; clip = a[1] if len(a) > 1 else "idle"; fr = int(a[2]) if len(a) > 2 else 12
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
R.setup(res=(700, 900), samples=32)
R.set_clip(rig, clip, fr)
V = [("c_front", 180, -6, 2.6, (0, 0, 0.8)), ("c_34", 215, -8, 2.6, (0, 0, 0.8)), ("c_side", 270, -6, 2.6, (0, 0, 0.8)),
     ("c_back34", 330, -10, 2.6, (0, 0, 0.85)), ("c_back", 0, -10, 2.6, (0, 0, 0.85)), ("c_lside", 90, -6, 2.6, (0, 0, 0.8))]
tiles = [(R.shot(f"{out}/{n}.png", y, p, d, t, ref=False), n) for n, y, p, d, t in V]
R.sheet(tiles, f"{out}_close.png", f"close inspection {clip} {fr}", cols=6)
