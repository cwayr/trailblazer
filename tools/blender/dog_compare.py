"""Render a dog .glb (rest pose) with the dog mockup's lights and cameras, for old-vs-new comparisons.
blender -b --factory-startup -P tools/blender/dog_compare.py -- assets/models/char_dog.glb art_src/cc0_mockup/dog/old"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diorama_lib as L
import dog_render as D
glb, out = sys.argv[sys.argv.index("--") + 1:][:2]
L.reset_scene()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.name.startswith("Icosphere"): bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:
    if o.type == "ARMATURE" and o.animation_data:
        for t in list(o.animation_data.nla_tracks): o.animation_data.nla_tracks.remove(t)
        o.animation_data.action = None
        for pb in o.pose.bones: pb.matrix_basis.identity()
D.R.setup(res=(640, 640), samples=40)
for nm, yaw, pitch, dist, tgt in [("three_q", 215, -10, 3.0, (0.25, 0, 0.5)), ("side", 270, -5, 2.6, (0, 0, 0.36)), ("front", 180, -6, 2.1, (0, 0, 0.36)),
                                  ("top", 200, -62, 2.8, (0, 0, 0.2)), ("face", 215, -8, 1.0, (0, 0.38, 0.55)), ("game", 210, -30, 16.0, (0.25, 0, 0.5))]:
    D.shot(f"{os.path.abspath(out)}/{nm}.png", yaw, pitch, dist, tgt, ref=nm in ("three_q", "game"), ref_pos=(0.8, -0.35))
