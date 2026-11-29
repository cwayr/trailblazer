import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "env_boulder_cluster"
reset_scene(); seed(25)
parts = []
DIP = Matrix.Rotation(math.radians(7), 4, Vector((0.6, 1, 0)).normalized())  # strata dip, shared by every layer

# ---- main boulder: three thick slate strata with a strong shared dip; each layer has its own chipped
# outline and overhangs a different side, so it reads as one weathered outcrop, not a stacked cake
DIP = Matrix.Rotation(math.radians(11), 4, Vector((0.5, 1, 0)).normalized())
layers = [  # z0, z1, rx, ry, dx, dy, rot, crown_lift
    (-0.05, 1.05, 1.18, 0.92, 0.00, 0.00, 0, 0.03), (0.92, 1.80, 1.02, 0.86, 0.16, -0.10, 17, 0.05),
    (1.68, 2.40, 0.80, 0.70, -0.10, 0.08, -12, 0.16)]
for i, (z0, z1, rx, ry, dx, dy, rot, lift) in enumerate(layers):
    ph = rr(0, 6.28); h = z1 - z0
    prof = [(0.92, z0), (1.0, z0 + h * 0.22), (1.02, z0 + h * 0.55), (0.96, z0 + h * 0.85), (0.86, z1 - 0.02),
            (0.66, z1 + lift * 0.4), (0.34, z1 + lift * 0.8, (0.04, -0.03), z1 + lift)]
    outline = slate_outline(rx, ry, ph, 16, jit=(0.86, 1.1), lobes=((2, 0.08), (3, 0.07), (5, 0.03)))
    bm = lathe(outline, prof, n=16, wobble=0.06, wseed=ph)
    # a scored strata line partway up each layer (pinch the mid ring inward)
    for v in bm.verts:
        if abs(v.co.z - (z0 + h * 0.55)) < 0.02 and i < 2:
            v.co.x *= 0.95; v.co.y *= 0.95
    transform(bm, Matrix.Translation((dx, dy, 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z"))
    if i > 0: transform(bm, DIP)
    # moss drapes over the crown and the upward ledges of the lower layers
    mb = moss_from(bm, up=0.5 if i == 2 else 0.72, offset=0.024, nseed=i * 3.1, bias=0.12 if i == 2 else -0.05)
    if len(mb.faces):
        mob = new_obj(f"moss_{i}", mb, "sage", mat="matte_foliage"); stack(mob, bevel=0.03, solidify=0.035); parts.append(mob)
    else:
        mb.free()
    ob = new_obj(f"strata_{i}", bm, "slate"); stack(ob, bevel=0.045, displace=0.025, noise_scale=0.8)
    parts.append(ob)

# ---- two smaller boulders wedged against the base, sunk into the ground skirt
for k, (x, y, rx, ry, hgt, rot, tilt) in enumerate([(1.25, -0.45, 0.62, 0.5, 1.1, 30, (8, -12)), (-1.15, -0.55, 0.42, 0.34, 0.6, -20, (-10, 6))]):
    ph = rr(0, 6.28)
    prof = [(0.9, -0.05), (1.0, hgt * 0.25), (0.96, hgt * 0.6), (0.8, hgt * 0.86), (0.45, hgt * 0.98, (0, 0), hgt)]
    bm = lathe(slate_outline(rx, ry, ph, 14), prof, n=14, wobble=0.06, wseed=ph)
    transform(bm, Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y"))
    transform(bm, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z"))
    if k == 0:  # moss creeping over the wedge's shoulder
        mb = moss_from(bm, up=0.62, offset=0.022, nseed=9.0)
        if len(mb.faces):
            mob = new_obj("moss_wedge", mb, "sage", mat="matte_foliage"); stack(mob, bevel=0.03, solidify=0.03); parts.append(mob)
    ob = new_obj(f"wedge_{k}", bm, "slate"); stack(ob, bevel=0.045, displace=0.025, noise_scale=0.8); parts.append(ob)
# a few pebbles of limestone grit at the foot for grounding
for k in range(5):
    a = rr(0, 6.28); r = rr(1.05, 1.5)
    bm = blob((math.cos(a) * r, math.sin(a) * r * 0.85, 0.0), (rr(0.06, 0.11),) * 2 + (0.05,), subdiv=1, lump=0.25, seed_off=k, flat_bottom=0.4)
    ob = new_obj(f"pebble_{k}", bm, "slate"); stack(ob, bevel=0.03); parts.append(ob)

mesh = bake_parts(parts, ASSET, ao_dist=0.6, ao_strength=0.5)
mn, mx = dims(mesh)
mesh.data.transform(Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, 0)))
s = 2.5 / mx.z
mesh.data.transform(Matrix.Scale(s, 4)); clamp_skirt(mesh)
save_blend(ASSET); export_glb(ASSET, [mesh]); report(ASSET, mesh)
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh]); save_blend(ASSET)
