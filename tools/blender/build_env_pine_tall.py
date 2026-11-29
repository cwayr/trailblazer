import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "env_pine_tall"
reset_scene(); seed(12)
parts = []
LEAN = math.radians(5.0)

def axis_x(z):  # gentle lean toward +X with a slight S-curve (wind-trained coastal pine)
    return math.tan(LEAN) * z + 0.14 * math.sin(z / 11.0 * math.pi * 1.25)
def axis_y(z):
    return 0.06 * math.sin(z / 11.0 * math.pi * 0.8 + 0.6)
def axis(z):
    return Vector((axis_x(z), axis_y(z), z))

# ---- trunk: tapered, flared root buttresses sunk into the ground skirt, slight twist
zs = [-0.05, 0.05, 0.25, 0.55, 1.0, 1.8, 2.8, 3.8, 5.0, 6.3, 7.6, 8.9, 10.0, 11.0, 11.6]
path = [axis(z) for z in zs]
def trunk_r(s, th):
    z = zs[min(int(round(s * (len(zs) - 1))), len(zs) - 1)]
    r = 0.33 * (1.0 - z / 12.4) ** 0.9 + 0.035
    flare = max(0.0, 1.0 - z / 0.75) ** 2
    roots = 0.5 + 0.5 * math.cos(4 * th + 0.7) ** 2 + 0.2 * math.sin(3 * th)
    return r * (1.0 + flare * 0.9 * roots)
bm = tube(path, 0.3, n=11, radius_fn=trunk_r, jitter=0.07, twist=math.radians(40))
trunk = new_obj("trunk", bm, "timber"); stack(trunk, bevel=0.04, displace=0.03, noise_scale=0.6)
parts.append(trunk)

# ---- weathered dead branch stubs on the bare lower trunk (storytelling detail)
for z, ang, ln in ((1.7, 40, 0.42), (2.55, 175, 0.55), (3.25, 290, 0.38), (3.55, 95, 0.3)):
    a = math.radians(ang); base = axis(z)
    d = Vector((math.cos(a), math.sin(a), 0.45)).normalized()
    pts = [base, base + d * ln * 0.55, base + d * ln + Vector((0, 0, -0.05))]
    bm = tube(pts, 0.05, n=6, radius_fn=lambda s, th: 0.055 * (1 - 0.6 * s) + 0.01, jitter=0.1)
    ob = new_obj(f"stub_{z}", bm, "timber"); stack(ob, bevel=0.03, displace=0.015); parts.append(ob)

# ---- foliage tiers: drooping lobed skirts (deep pine underside) + sage caps + clumps
tiers = [  # zc, radius, thickness, n_lobes, windswept offset (fraction of R toward +X)
    (4.65, 2.65, 1.05, 5, 0.10), (6.05, 2.05, 0.90, 6, 0.18), (7.65, 1.90, 0.95, 4, 0.06),
    (9.10, 1.25, 0.80, 5, 0.22), (10.40, 0.92, 0.75, 4, 0.12)]
for ti, (zc, R, T, lobes_n, wind) in enumerate(tiers):
    c = axis(zc) + Vector((wind * R + rr(-0.08, 0.08) * R, rr(-0.12, 0.12) * R, 0))
    ph = rr(0, 6.28)
    lob = ((lobes_n, rr(0.18, 0.25)), (lobes_n * 2 + 1, 0.06), (2, rr(0.06, 0.12)))
    out = lobed(R, R * rr(0.82, 0.97), lobes=lob, phase_seed=ph)
    prof = [(0.25, zc - 0.15 * T), (0.70, zc - 0.38 * T), (0.97, zc - 0.47 * T), (1.0, zc - 0.28 * T),
            (0.84, zc + 0.02 * T), (0.52, zc + 0.30 * T), (0.2, zc + 0.46 * T, (0, 0), zc + 0.52 * T)]
    bm = lathe(out, prof, n=34, center=(c.x, c.y, 0), wobble=0.09, wseed=ph)
    for v in bm.verts:  # boughs droop more at the tips and on the leeward side
        dx = v.co.x - c.x; dy = v.co.y - c.y; rad = math.hypot(dx, dy) / R
        v.co.z -= 0.26 * T * rad ** 2 * (0.6 + 0.4 * math.cos(math.atan2(dy, dx) - ph))
    ob = new_obj(f"tier_{ti}_boughs", bm, "pine", mat="matte_foliage"); stack(ob, bevel=0.04); parts.append(ob)
    # sunlit sage tufts sit in clusters on the upper surface (not a full cap, so it never reads as snow)
    for k in range(3 if ti < 4 else 2):
        a = ph + k * 2.1 + rr(-0.5, 0.5); rad = R * rr(0.2, 0.55)
        p = Vector((c.x + math.cos(a) * rad, c.y + math.sin(a) * rad, zc + 0.12 * T))
        r0 = R * rr(0.32, 0.42)
        bm = blob(p, (r0, r0 * rr(0.75, 0.95), r0 * 0.42), subdiv=2, lump=0.28, seed_off=ti * 5 + k, flat_bottom=0.3, droop=0.5)
        ob = new_obj(f"tuft_{ti}_{k}", bm, "sage", mat="matte_foliage"); stack(ob, bevel=0.04); parts.append(ob)
    # deep-pine bough clumps pushing past the skirt edge break the silhouette
    for k in range(3 if ti < 3 else 2):
        a = ph + 0.9 + k * (2 * math.pi / 3) + rr(-0.5, 0.5)
        rad = R * rr(0.82, 1.02)
        p = Vector((c.x + math.cos(a) * rad, c.y + math.sin(a) * rad, zc - 0.18 * T + rr(-0.1, 0.1)))
        r0 = R * rr(0.26, 0.34)
        bm = blob(p, (r0, r0 * 0.85, r0 * 0.5), subdiv=2, lump=0.25, seed_off=ti * 3 + k + 40, flat_bottom=0.5, droop=0.45)
        ob = new_obj(f"clump_{ti}_{k}", bm, "pine", mat="matte_foliage"); stack(ob, bevel=0.04); parts.append(ob)

# ---- leader tuft at the crown
top = axis(11.45)
bm = lathe(lobed(0.48, 0.42, lobes=((3, 0.12), (5, 0.06)), phase_seed=1.1),
           [(0.5, 11.1), (1.0, 11.3), (0.8, 11.62), (0.4, 11.85, (0.05, 0.02), 12.0)], n=18, center=(top.x, top.y, 0), wobble=0.08)
ob = new_obj("crown", bm, "pine", mat="matte_foliage"); stack(ob, bevel=0.04); parts.append(ob)

mesh = bake_parts(parts, ASSET, ao_dist=1.4, ao_strength=0.5)
mn, mx = dims(mesh)
# origin stays at the trunk base (0,0,0) so the pine plants where its roots are; rescale exact 12m height above ground
s = 12.0 / mx.z
mesh.data.transform(Matrix.Scale(s, 4)); clamp_skirt(mesh)
save_blend(ASSET); export_glb(ASSET, [mesh]); report(ASSET, mesh)
lowest = min((v.co.z for v in mesh.data.vertices if v.co.z > 1.0 and math.hypot(v.co.x - axis_x(v.co.z), v.co.y) > 0.6), default=0)
print(f"[REPORT] lowest foliage z = {lowest:.2f}")
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh]); save_blend(ASSET)
