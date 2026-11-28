import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "cross_stone_stepping"
reset_scene(); seed(31)
parts = []
# three chunky creek stones laid on a gentle curve, each a different footprint and rotation
layout = [((-0.86, -0.06), 0.36, 0.31, 18, 1.2), ((0.0, 0.07), 0.37, 0.32, -11, 2.9), ((0.84, -0.03), 0.34, 0.30, 33, 4.4)]
for idx, ((x, y), rx, ry, rot, ph) in enumerate(layout):
    top = 0.15 + rr(-0.012, 0.012)
    # slab profile: near-vertical chipped sides, flat worn top with a slight crown
    prof = [(0.88, -0.05), (0.97, -0.02), (1.0, 0.04), (0.99, 0.10), (0.95, top - 0.01), (0.80, top),
            (0.45, top + 0.006, (0.015, -0.01), top + 0.008)]
    bm = lathe(slate_outline(rx, ry, ph, 13), prof, n=13, wobble=0.035, wseed=ph)
    # a chipped strata step on one edge (slate splits in layers)
    ang = rr(0, 2 * math.pi); cdir = Vector((math.cos(ang), math.sin(ang), 0))
    for v in bm.verts:
        if v.co.z > 0.09 and Vector((v.co.x, v.co.y, 0)).normalized().dot(cdir) > 0.55:
            v.co.z -= 0.035
    transform(bm, Matrix.Rotation(math.radians(rr(-2.5, 2.5)), 4, "X") @ Matrix.Rotation(math.radians(rr(-2.5, 2.5)), 4, "Y"))
    transform(bm, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z"))
    ob = new_obj(f"stone_{idx}", bm, "slate"); stack(ob, bevel=0.04, displace=0.022, noise_scale=0.7)
    parts.append(ob)
mesh = bake_parts(parts, ASSET, ao_dist=0.25, ao_strength=0.45)
# origin: bottom-centre of footprint
mn, mx = dims(mesh); off = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0))
mesh.data.transform(Matrix.Translation(-off)); clamp_skirt(mesh)
save_blend(ASSET); export_glb(ASSET, [mesh]); report(ASSET, mesh)
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh]); save_blend(ASSET)
