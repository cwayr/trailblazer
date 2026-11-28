import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "camp_leanto_timber"
reset_scene(); seed(58)
parts = []
FRONT_Y, BACK_Y = -0.62, 1.72
BEAM_Z = 2.375

def timber(name, pts, r, pal="ash", n=7, taper=0.18, jit=0.08, displace=0.02, bevel=0.035):
    rf = lambda s, th: r * (1.0 - taper * s) * (1.0 + 0.06 * math.sin(3 * th + len(name)))  # hand-hewn faceting
    bm = tube(pts, r, n=n, radius_fn=rf, jitter=jit)
    ob = new_obj(name, bm, pal); stack(ob, bevel=bevel, displace=displace, noise_scale=0.9); parts.append(ob); return ob

def rope_wrap(center, axis_a, axis_b, r, turns=3, rr_=0.012, name="rope"):
    """Lashing: a few diagonal turns of cord around a joint (the beam really is tied to the post)."""
    a = Vector(axis_a).normalized(); b = Vector(axis_b).normalized(); c3 = a.cross(b).normalized()
    pts = []
    steps = turns * 14
    for i in range(steps + 1):
        t = 2 * math.pi * turns * i / steps
        along = (i / steps - 0.5) * 0.16
        pts.append(Vector(center) + (b * math.cos(t) + c3 * math.sin(t)) * r + (a * 0.6 + b * 0.0) * along + c3.cross(a) * 0.0)
    bm = tube(pts, rr_, n=5, cap=True)
    ob = new_obj(name, bm, "timber"); stack(ob, bevel=0.03); parts.append(ob)

# ---- front posts: hand-hewn, slightly different thickness, each with its own lean
posts = []
for k, (x, lean_x, lean_y, r) in enumerate([(-1.42, -0.035, 0.03, 0.082), (1.45, 0.025, 0.045, 0.074)]):
    top = Vector((x + lean_x, FRONT_Y + lean_y, BEAM_Z - 0.02))
    pts = [Vector((x, FRONT_Y, -0.05)).lerp(top, t) + Vector((0.012 * math.sin(t * 3.1 + k), 0, 0)) for t in (0, 0.3, 0.6, 1.0)]
    timber(f"post_{k}", pts, r, taper=0.12)
    posts.append(top)
    # forked saddle: two short prongs cradle the crossbeam (the notch the beam rests in)
    for side in (-1, 1):
        ptop = top + Vector((0, side * 0.075, 0.13))
        timber(f"post_{k}_fork_{side}", [top + Vector((0, side * 0.02, -0.06)), ptop], 0.032, taper=0.35, jit=0.05, displace=0.01, bevel=0.03)

# ---- crossbeam ridge log with a gentle natural bow, resting in the forks
beam = [Vector((-1.755, FRONT_Y + 0.01, BEAM_Z + 0.04)), Vector((-0.6, FRONT_Y + 0.03, BEAM_Z + 0.07)),
        Vector((0.6, FRONT_Y + 0.02, BEAM_Z + 0.075)), Vector((1.755, FRONT_Y, BEAM_Z + 0.05))]
timber("crossbeam", beam, 0.085, taper=0.15)
for k, top in enumerate(posts):
    rope_wrap(top + Vector((0, 0.0, 0.1)), (1, 0, 0), (0, 0, 1), 0.105, turns=3, name=f"lash_{k}")

# ---- rafters: four poles from the ridge down to the ground behind, each slightly different
rafter_x = [-1.36, -0.47, 0.44, 1.33]
for k, x in enumerate(rafter_x):
    x2 = x + rr(-0.06, 0.06)
    p0 = Vector((x, FRONT_Y - 0.16, BEAM_Z + 0.2)); p1 = Vector((x2, BACK_Y, -0.05))
    mid = p0.lerp(p1, 0.5) + Vector((0, 0, 0.03))
    timber(f"rafter_{k}", [p0, mid, p1], 0.052, taper=0.0, jit=0.06)
# back sill log holding the tarp hem down
timber("sill", [Vector((-1.62, BACK_Y - 0.05, 0.07)), Vector((0.0, BACK_Y - 0.1, 0.09)), Vector((1.6, BACK_Y - 0.04, 0.07))], 0.075, pal="timber", taper=0.1)

# ---- oiled-linen tarp: rests on the rafters and sags between them under its own weight
def rafter_plane_z(y):
    t = (y - (FRONT_Y - 0.16)) / (BACK_Y - (FRONT_Y - 0.16))
    return (BEAM_Z + 0.2) * (1 - t) + (-0.05) * t
NU, NV = 41, 18
bm = bmesh.new(); grid = []
x0, x1 = -1.62, 1.62
for j in range(NV + 1):
    v = j / NV
    y = (FRONT_Y - 0.08) + (BACK_Y - 0.1 - (FRONT_Y - 0.08)) * v
    row = []
    for i in range(NU + 1):
        u = i / NU; x = x0 + (x1 - x0) * u
        z = rafter_plane_z(y) + 0.075
        d = min(abs(x - rx) for rx in rafter_x)
        gap = 0.45
        sag = 0.11 * min(1.0, d / gap) ** 1.6 * math.sin(math.pi * min(1.0, v * 1.05 + 0.04))
        if x < rafter_x[0] or x > rafter_x[-1]:  # free edges droop more past the outer rafters
            sag = 0.05 + 0.25 * (min(abs(x - rafter_x[0]), abs(x - rafter_x[-1])) / 0.3) ** 1.5 * (0.4 + 0.6 * v)
        z -= sag + 0.01 * noise.noise(Vector((x * 2, y * 2, 0)))
        row.append(bm.verts.new((x, y, max(z, 0.02))))
    grid.append(row)
# front valance: the tarp folds over the ridge and hangs a little in front
val = []
for k, dz in enumerate((0.05, 0.16)):
    row = []
    for i in range(NU + 1):
        x = x0 + (x1 - x0) * i / NU
        hang = dz + 0.04 * math.sin(i * 0.9) * k
        row.append(bm.verts.new((x, FRONT_Y - 0.14 - 0.03 * k, BEAM_Z + 0.2 - hang)))
    val.append(row)
rows = [val[1], val[0]] + grid
for a, b in zip(rows[:-1], rows[1:]):
    for i in range(NU):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
tarp = new_obj("tarp", bm, "linen"); stack(tarp, bevel=0.03, solidify=0.025); parts.append(tarp)
# lashed tarp corners: cords to pegs at the back
for k, x in enumerate((x0 + 0.02, x1 - 0.02)):
    peg = Vector((x + (0.06 if k == 0 else -0.06), BACK_Y + 0.42, -0.05))
    timber(f"peg_{k}", [peg, peg + Vector((0.02, -0.03, 0.28))], 0.03, pal="timber", taper=0.4, jit=0.05, displace=0.0, bevel=0.03)
    corner = Vector((x, BACK_Y - 0.1, 0.12))
    bmc = tube([corner, corner.lerp(peg + Vector((0, 0, 0.24)), 0.5) + Vector((0, 0, -0.03)), peg + Vector((0.02, -0.03, 0.24))], 0.011, n=5)
    ob = new_obj(f"cord_{k}", bmc, "timber"); stack(ob, bevel=0.03); parts.append(ob)

# ---- hearth: low ring of rounded slate stones in front, charred teepee of sticks inside
HC = Vector((0.05, -2.05, 0))
for k in range(10):
    a = 2 * math.pi * k / 10 + rr(-0.12, 0.12); r = 0.52 + rr(-0.03, 0.04)
    sx, sy = rr(0.13, 0.17), rr(0.10, 0.13); hgt = rr(0.13, 0.2)
    bm = lathe(slate_outline(sx, sy, rr(0, 6), 10, jit=(0.92, 1.05)), [(0.85, -0.05), (1.0, hgt * 0.35), (0.85, hgt * 0.8), (0.45, hgt, (0, 0), hgt + 0.01)], n=10, wobble=0.07)
    transform(bm, Matrix.Translation(HC + Vector((math.cos(a) * r, math.sin(a) * r, 0))) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"))
    ob = new_obj(f"hearth_{k}", bm, "slate"); stack(ob, bevel=0.035, displace=0.02); parts.append(ob)
bm = lathe(lobed(0.36, 0.33, phase_seed=2), [(1.0, -0.05), (0.95, 0.015), (0.5, 0.03, (0, 0), 0.035)], n=16, center=HC)
ob = new_obj("ash_bed", bm, "limestone"); stack(ob, bevel=0.03); parts.append(ob)
for k in range(5):
    a = 2 * math.pi * k / 5 + 0.3
    foot = HC + Vector((math.cos(a) * 0.28, math.sin(a) * 0.28, 0.02)); tip = HC + Vector((math.cos(a) * 0.03, math.sin(a) * 0.03, 0.42))
    timber(f"kindling_{k}", [foot, tip], 0.03, pal="timber", taper=0.45, jit=0.08, displace=0.0, bevel=0.03)

# ---- firewood: split logs stacked dry under the roof, bark ends dark, split faces pale ash
for row, (z, count) in enumerate(((0.08, 4), (0.22, 3), (0.36, 2))):
    for i in range(count):
        x = 0.55 + (i - (count - 1) / 2) * 0.17 + rr(-0.015, 0.015)
        y = 0.82 + rr(-0.03, 0.03)
        pal = "ash" if (i + row) % 2 else "timber"
        timber(f"log_{row}_{i}", [Vector((x, y - 0.33, z)), Vector((x + rr(-0.02, 0.02), y + 0.33, z + rr(-0.01, 0.01)))], 0.075,
               pal=pal, n=6, taper=0.05, jit=0.06, displace=0.012, bevel=0.03)

mesh = bake_parts(parts, ASSET, ao_dist=0.7, ao_strength=0.55)
clamp_skirt(mesh)
mn, mx = dims(mesh)
mesh.data.transform(Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, 0)))
save_blend(ASSET); export_glb(ASSET, [mesh]); report(ASSET, mesh)
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh]); save_blend(ASSET)
