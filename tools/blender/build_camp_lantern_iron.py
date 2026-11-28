import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "camp_lantern_iron"
reset_scene(); seed(41)
parts = []
TILT = Matrix.Rotation(math.radians(1.6), 4, Vector((0.3, 1, 0)).normalized())  # hand-set post, not plumb

def iron(name, bm, bevel=0.03):
    ob = new_obj(name, bm, "iron"); stack(ob, bevel=bevel); parts.append(ob); return ob

# ---- footing: four slate chocks wedged around the post base
for k, a in enumerate((0.3, 1.9, 3.4, 5.0)):
    r = rr(0.12, 0.16); ph = rr(0, 6)
    bm = lathe(slate_outline(r, r * 0.8, ph, 9), [(0.85, -0.05), (1.0, 0.02), (0.8, 0.07 + rr(0, 0.03)), (0.4, 0.09, (0, 0), 0.1)], n=9, wobble=0.08)
    transform(bm, Matrix.Translation((math.cos(a) * 0.14, math.sin(a) * 0.14, 0)) @ Matrix.Rotation(a, 4, "Z"))
    ob = new_obj(f"chock_{k}", bm, "slate"); stack(ob, bevel=0.035, displace=0.02); parts.append(ob)

# ---- forged post: square bar, a hand-twisted section, collars, tapering to the crook
def bar(z0, z1, r0, r1, twist=0.0, n=4, steps=6):
    pts = [(0, 0, z0 + (z1 - z0) * i / steps) for i in range(steps + 1)]
    return tube(pts, r0, n=n, radius_fn=lambda s, th: (r0 + (r1 - r0) * s), twist=twist, jitter=0.04)
for name, bm in (("post_lower", bar(-0.05, 0.92, 0.048, 0.042)),
                 ("post_twist", bar(0.90, 1.32, 0.042, 0.040, twist=math.radians(540), steps=18)),
                 ("post_upper", bar(1.30, 1.935, 0.040, 0.034))):
    transform(bm, TILT); iron(name, bm)
for z in (0.91, 1.31):
    pts = [(0, 0, z - 0.025), (0, 0, z + 0.025)]
    bm = tube(pts, 0.058, n=8); transform(bm, TILT); iron(f"collar_{z}", bm)

# ---- shepherd's crook arm: rises, arcs out along +X, ends in a curled hook
top = TILT @ Vector((0, 0, 1.915))
crook = [top + Vector((0, 0, -0.02)), top + Vector((0, 0, 0.04))]
R1 = 0.11  # bend from the vertical post into the arm (smooth forged bend, no kink)
for i in range(1, 9):
    a = math.pi / 2 * i / 8
    crook.append(top + Vector((R1 - R1 * math.cos(a), 0, 0.04 + R1 * math.sin(a))))
arm_z = 0.04 + R1
for i in range(1, 7):  # slightly arched horizontal run
    x = R1 + 0.30 * i / 6
    crook.append(top + Vector((x, 0, arm_z + 0.012 * math.sin(math.pi * i / 6) - 0.01 * i / 6)))
end = crook[-1] - top; R2 = 0.05; cx, cz = end.x, end.z - R2
for i in range(1, 15):  # scroll: curls down, back under, and tucks in
    a = math.pi / 2 - (1.5 * math.pi) * i / 14
    r = R2 * (1 - 0.35 * i / 14)
    crook.append(top + Vector((cx + r * math.cos(a), 0, cz + r * math.sin(a))))
bm = tube(crook, 0.03, n=8, radius_fn=lambda s, th: 0.034 - 0.016 * s ** 1.5, jitter=0.02); iron("crook", bm)
hook = top + Vector((cx + R2 * 0.05, 0, cz - R2 * 0.95))  # bottom of the curl where the bail rests

# ---- lantern: bail loop over the hook, roof, four bars, base, amber glass core
LX, LY = hook.x, hook.y
roof_top = hook.z - 0.17; base_z = roof_top - 0.40
bail = [(LX - 0.075, LY, roof_top - 0.05)]
for i in range(1, 12):
    a = math.pi * i / 12
    bail.append((LX - 0.075 * math.cos(a), LY, roof_top - 0.05 + 0.17 * math.sin(a) ** 0.8))
bail.append((LX + 0.075, LY, roof_top - 0.05))
iron("bail", tube(bail, 0.008, n=5))
iron("ring", tube([(LX + 0.03 * math.cos(t), LY, hook.z - 0.005 + 0.03 * math.sin(t)) for t in [i * 2 * math.pi / 10 for i in range(11)]], 0.007, n=5, cap=False))
sq = lambda w: (lambda t: (w, w))
# roof: low pyramid with an overhanging eave
bm = lathe(sq(0.115), [(1.0, roof_top - 0.08), (1.0, roof_top - 0.065), (0.55, roof_top - 0.02), (0.18, roof_top, (0, 0), roof_top + 0.01)],
           n=4, center=(LX, LY, 0)); transform(bm, Matrix.Translation((LX, LY, 0)) @ Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Translation((-LX, -LY, 0)))
iron("roof", bm)
iron("finial", tube([(LX, LY, roof_top - 0.005), (LX, LY, roof_top + 0.035)], 0.014, n=6))
# base tray
bm = lathe(sq(0.105), [(0.9, base_z), (1.0, base_z + 0.012), (1.0, base_z + 0.035), (0.85, base_z + 0.04)], n=4, center=(LX, LY, 0), top_fan=False)
transform(bm, Matrix.Translation((LX, LY, 0)) @ Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Translation((-LX, -LY, 0))); iron("base", bm)
# corner bars + a mid band
for k in range(4):
    a = math.radians(45 + 90 * k); px, py = LX + math.cos(a) * 0.098, LY + math.sin(a) * 0.098
    iron(f"bar_{k}", tube([(px, py, base_z + 0.03), (px * 0.985 + LX * 0.015, py * 0.985 + LY * 0.015, roof_top - 0.07)], 0.009, n=5))
band = [(LX + math.cos(math.radians(45 + 90 * k)) * 0.1, LY + math.sin(math.radians(45 + 90 * k)) * 0.1, base_z + 0.2) for k in range(5)]
iron("band", tube(band, 0.006, n=4, cap=False))
# glass core (emissive amber)
gz0, gz1 = base_z + 0.04, roof_top - 0.07
bm = lathe(lambda t: (0.078, 0.078), [(0.85, gz0), (1.0, gz0 + 0.03), (1.0, gz1 - 0.04), (0.8, gz1 - 0.005), (0.4, gz1, (0, 0), gz1 + 0.005)],
           n=8, center=(LX, LY, 0))
glass = new_obj("glass_core", bm, "flame"); stack(glass, bevel=0.03); parts.append(glass)

mesh = bake_parts(parts, ASSET, ao_dist=0.18, ao_strength=0.4)
clamp_skirt(mesh)
save_blend(ASSET); export_glb(ASSET, [mesh]); report(ASSET, mesh, extra=f"lantern_center=({LX:.3f},{LY:.3f},{(base_z + roof_top) / 2:.3f})")
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh], closeup_focus=(Vector((LX * 0.6, 0, 1.7)), 2.1)); save_blend(ASSET)
