import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diorama_lib import *
ASSET = "char_ranger"
reset_scene(); seed(77)
# Character faces +Y in Blender (= -Z forward in Godot, matching RangerController). Right hand = +X.
# Built like a carved figurine: every part is a pushed/lofted shape with deliberate asymmetry.
parts = []; BONE_FN = {}
def part(name, bm, pal, bone, bevel=0.03, displace=None, solidify=None):
    ob = new_obj(name, bm, pal); ob["bone"] = bone if isinstance(bone, str) else "__fn__"
    stack(ob, bevel=bevel, displace=displace, solidify=solidify); parts.append(ob)
    if not isinstance(bone, str): BONE_FN[name + "_baked"] = bone
    return ob
HIP = 0.74
def blend(a, b, z0, z1):  # weight a above z1 fading to b below z0
    return lambda co: {a: smoothstep(z0, z1, co.z), b: 1 - smoothstep(z0, z1, co.z)}

# =============================================================== boots: sole + heel, toe spring, upper, folded cuff
def foot_outline(t, toe=0.15, heel=0.075, w=0.062):
    c, s = math.cos(t), math.sin(t)
    ry = toe if s > 0 else heel
    k = 1.0 - 0.18 * max(0.0, s) ** 3 * abs(c)  # slightly squared toe box
    return (w * (1.0 + 0.12 * s) * k, ry)
for side, bone, turn, fwd in ((-1, "leg_l", 11, 0.022), (1, "leg_r", 4, -0.006)):
    x = 0.095 * side
    M = Matrix.Translation((x, fwd, 0)) @ Matrix.Rotation(math.radians(-turn * side), 4, "Z")
    # sole slab with a separate heel block (dark iron-black leather)
    sole = lathe(lambda t: foot_outline(t, 0.155, 0.08, 0.066), [(1.0, 0.0), (1.02, 0.012), (1.0, 0.026)], n=24, center=(0, 0.035, 0), top_fan=False)
    for v in sole.verts:  # toe spring: front of sole lifts
        if v.co.y > 0.1: v.co.z += (v.co.y - 0.1) * 0.35
    transform(sole, M); part(f"sole_{bone}", sole, "iron", bone)
    heel = lathe(lambda t: (0.05, 0.04), [(1.0, 0.0), (1.0, 0.03), (0.92, 0.036)], n=12, center=(0, -0.02, 0), top_fan=False)
    transform(heel, M); part(f"heel_{bone}", heel, "iron", bone)
    # upper: chunky rounded toe box rising into the ankle
    up = lathe(lambda t: foot_outline(t, 0.145, 0.072, 0.06),
               [(1.0, 0.024), (1.0, 0.05), (0.93, 0.085), (0.72, 0.11), (0.6, 0.125, (0, -0.035))], n=24, center=(0, 0.035, 0), top_fan=False)
    for v in up.verts:
        if v.co.y > 0.1: v.co.z += (v.co.y - 0.1) * 0.35
        if v.co.y > 0.12 and v.co.z > 0.06: v.co.z -= 0.012  # toe box slopes down
    gauss_push(up, (0, 0.08, 0.1), (0, 0, 1), 0.012, 0.04)  # instep bump
    transform(up, M); part(f"upper_{bone}", up, "timber", bone)
    # shaft + rolled cuff (ash leather turned over)
    sx = x; sy = fwd - 0.0
    part(f"shaft_{bone}", tube([(sx, sy, 0.09), (sx, sy, 0.17), (sx, sy, 0.235)], 0.064, n=12,
         radius_fn=lambda s, th: 0.064 + 0.004 * math.sin(3 * th) + 0.006 * s), "timber", bone)
    cuff = [Vector((sx + math.cos(t) * 0.074, sy + math.sin(t) * 0.07, 0.235 + 0.012 * math.sin(t + side))) for t in [i * 2 * math.pi / 16 for i in range(17)]]
    part(f"cuff_{bone}", tube(cuff, 0.019, n=6, cap=False, flatten=(0.7, 1.3)), "ash", bone)
    # trousers: tucked into boots, slight bagging above the cuff
    part(f"trouser_{bone}", tube([(x, fwd * 0.5, 0.22), (x * 1.04, fwd * 0.3, 0.3), (x * 1.05, 0.0, 0.52), (x, 0.0, HIP + 0.03)], 0.072, n=12,
         radius_fn=lambda s, th: 0.066 + 0.024 * s + (0.008 if s < 0.25 else 0) + 0.004 * math.sin(4 * th)),
         "slate", (lambda co, bone=bone: {bone: 1 - 0.5 * smoothstep(HIP - 0.08, HIP + 0.02, co.z), "pelvis": 0.5 * smoothstep(HIP - 0.08, HIP + 0.02, co.z)}))

# =============================================================== torso / tunic + belt, buckle, pouch
bm = lathe(lambda t: (0.165, 0.13), [(1.0, 0.66), (1.05, 0.85), (1.12, 1.0), (1.0, 1.12), (0.55, 1.19, (0, 0), 1.2)], n=18)
part("torso", bm, "sage", blend("spine", "pelvis", 0.8, 0.92))
belt = [Vector((math.cos(t) * 0.182, math.sin(t) * 0.148, HIP + 0.008 + 0.014 * math.sin(t + 0.4))) for t in [i * 2 * math.pi / 24 for i in range(25)]]
part("belt", tube(belt, 0.022, n=6, cap=False, flatten=(0.55, 1.5)), "timber", "pelvis")
bk = lathe(lambda t: (0.026, 0.02), [(1.0, -0.022), (1.0, 0.022)], n=8, center=(0, 0, 0), top_fan=False)
transform(bk, Matrix.Translation((-0.012, 0.152, HIP + 0.012)) @ Matrix.Rotation(math.radians(90), 4, "X"))
part("buckle", bk, "iron", "pelvis", solidify=0.008)  # sits under the cloak opening
def rrect(w, d, p=3.5):
    return lambda t: (w / (abs(math.cos(t)) ** p + abs(math.sin(t)) ** p) ** (1 / p),
                      d / (abs(math.cos(t)) ** p + abs(math.sin(t)) ** p) ** (1 / p))
# (belt pouch removed after the hero render: it poked through the closed cloak)

# =============================================================== cloak: pleated drape, uneven hem, narrow chest opening
def cloak_bm():
    COLS, ROWS = 46, 16
    prof = [  # v, rx, ry, gap(deg)
        (0.0, 0.16, 0.13, 6), (0.08, 0.235, 0.172, 7), (0.2, 0.232, 0.178, 9), (0.38, 0.232, 0.19, 13),
        (0.55, 0.25, 0.208, 17), (0.75, 0.272, 0.228, 21), (1.0, 0.292, 0.248, 25)]
    def P(v):
        for (v0, *a), (v1, *b) in zip(prof[:-1], prof[1:]):
            if v <= v1:
                k = (v - v0) / (v1 - v0); return [x + (y - x) * k for x, y in zip(a, b)]
        return prof[-1][1:]
    def hem_z(t):
        back = max(0.0, -math.sin(t)); front = max(0.0, math.sin(t))
        return (0.355 - 0.03 * back + 0.05 * front ** 3 + 0.018 * math.sin(3 * t + 1.1) + 0.01 * math.sin(7 * t + 0.4)
                + (0.012 if math.cos(t) > 0 else -0.006))  # one side hangs a touch lower
    rings = []
    for j in range(ROWS + 1):
        v = j / ROWS
        rx, ry, gap = P(v)
        g = math.radians(gap); a0 = math.pi / 2 + g; a1 = math.pi / 2 + 2 * math.pi - g
        ring_ = []
        for i in range(COLS):
            t = a0 + (a1 - a0) * i / (COLS - 1)
            z = 1.165 + (hem_z(t) - 1.165) * v
            amp = 0.04 * smoothstep(0.08, 0.9, v) * (1.0 + 0.4 * max(0.0, -math.sin(t)))
            ph = 0.5 * (1 - v)  # pleats fan out from the shoulders
            pleat = (0.7 * (1 - abs(math.sin(4.5 * t + ph))) ** 1.6 + 0.3 * math.sin(2.3 * t + 1.7) - 0.25)
            r = 1.0 + amp * pleat / 0.25 * 1.0
            back = max(0.0, -math.sin(t))
            px = math.cos(t) * rx * r; py = math.sin(t) * ry * r - 0.03 * back * v ** 1.5
            # front edges turn slightly outward like heavy cloth
            edge = min(i, COLS - 1 - i)
            if edge < 2: px *= 1.0 + 0.04 * (2 - edge) * v; py += 0.006 * (2 - edge) * v
            ring_.append(Vector((px, py, z)))
        rings.append(ring_)
    return loft(rings, closed=False)
def cloak_w(co):
    if co.z >= 0.98: return {"spine": 1.0}
    if co.z >= HIP: k = smoothstep(HIP, 0.98, co.z); return {"spine": k, "pelvis": 1 - k}
    legshare = 0.45 * smoothstep(HIP, 0.38, co.z)
    side = "leg_r" if co.x > 0 else "leg_l"
    sidek = min(1.0, abs(co.x) / 0.12)
    return {"pelvis": 1 - legshare * sidek, side: legshare * sidek}
part("cloak", cloak_bm(), "linen", cloak_w, solidify=0.02)

# =============================================================== mantle: follows the shoulder slope, uneven scalloped hem, fold ridges
mrings = []; N = 36
for v, rx, ry, zc in ((0.0, 0.12, 0.112, 1.205), (0.2, 0.19, 0.155, 1.18), (0.45, 0.265, 0.2, 1.125), (0.75, 0.285, 0.218, 1.045), (1.0, 0.292, 0.224, 0.975)):
    ring_ = []
    for i in range(N):
        t = 2 * math.pi * i / N
        fold = (1 - abs(math.sin(3.5 * t + 0.8))) * 0.035 * v
        z = zc
        if v == 1.0:
            z += 0.03 * math.sin(5 * t + 0.6) + 0.02 * math.sin(2 * t) - 0.025 * max(0, -math.sin(t)) + 0.06 * max(0, math.sin(t)) ** 6
        elif v == 0.75:
            z += 0.035 * max(0, math.sin(t)) ** 6
        elif v > 0.4:
            z -= 0.012 * max(0, -math.sin(t))
        ring_.append(Vector((math.cos(t) * rx * (1 + fold), math.sin(t) * ry * (1 + fold * 0.8), z)))
    mrings.append(ring_)
part("mantle", loft(mrings, cap_start=False, cap_end=False), "timber", "spine", solidify=0.022)

part("clasp", blob((0.0, 0.122, 1.188), (0.022, 0.012, 0.022), subdiv=2, lump=0.05), "iron", "spine")
# =============================================================== face: carved oval with brow, sockets, wedge nose, cheeks
FC = Vector((0, 0.022, 1.308))
face = blob(FC, (0.079, 0.078, 0.101), subdiv=3, lump=0.015, seed_off=5)
for v in face.verts:  # flatten the front plane slightly like a carved block
    if v.co.y > FC.y + 0.05: v.co.y = FC.y + 0.05 + (v.co.y - FC.y - 0.05) * 0.6
gauss_push(face, (0, 0.105, 1.35), (0, 1, 0), 0.01, 0.03, (0.6, 1, 1.6))      # brow ridge
for sx in (-1, 1):
    gauss_push(face, (0.032 * sx, 0.1, 1.328), (0, -1, 0), 0.008, 0.017)       # eye sockets
    gauss_push(face, (0.045 * sx, 0.088, 1.285), (0, 1, 0), 0.008, 0.03)         # cheeks
gauss_push(face, (0, 0.095, 1.255), (0, 1, 0), 0.006, 0.025)                      # chin
part("face", face, "cream", "head")
nose = blob((0, 0.098, 1.305), (0.013, 0.016, 0.026), subdiv=2, lump=0.0)
for v in nose.verts:  # carved wedge: narrow bridge, tip pushed forward and down
    k = (1.305 + 0.026 - v.co.z) / 0.052
    v.co.y += 0.012 * k * max(0.0, v.co.y - 0.09) / 0.024; v.co.x *= 0.6 + 0.5 * k
part("nose", nose, "cream", "head")
for sx in (-1, 1):  # small carved eye slits, set into the sockets
    e = blob((0.032 * sx, 0.094, 1.329), (0.012, 0.006, 0.006), subdiv=1, lump=0.0)
    transform(e, Matrix.Translation((0.032 * sx, 0.094, 1.329)) @ Matrix.Rotation(math.radians(8 * sx), 4, "Y") @ Matrix.Translation((-0.032 * sx, -0.094, -1.329)))
    part(f"eye_{sx}", e, "iron", "head")

# =============================================================== hood: peaked, falling back, draping onto the mantle
HC = Vector((0, -0.032, 1.338))
hood = blob(HC, (0.122, 0.132, 0.148), subdiv=3, lump=0.025, seed_off=3)
def hood_shape(co):
    rel = co - HC
    if rel.y < 0 and rel.z > -0.04:  # soft peak pulled back and slightly down
        k = min(1.0, -rel.y / 0.13) * smoothstep(-0.04, 0.1, rel.z)
        co.y -= 0.095 * k ** 2; co.z += 0.02 * k - 0.065 * k ** 3
    if rel.z < -0.07:  # skirt of the hood spreads over the shoulders
        d = (-rel.z - 0.07) / 0.08
        co.x *= 1.0 + 0.55 * min(1, d); co.y = HC.y + rel.y * (1.0 + 0.25 * min(1, d)); co.z = HC.z - 0.07 - (-rel.z - 0.07) * 0.55
    co.x += 0.006 * math.sin(co.z * 40) * max(0, -rel.y) * 6  # gentle crease folds on the back
    return co
push(hood, hood_shape)
transform(hood, Matrix.Translation(HC) @ Matrix.Rotation(math.radians(-3), 4, "Y") @ Matrix.Translation(-HC))  # hood sits a little askew
hood.normal_update()
def in_opening(c):  # tall teardrop opening, a touch pointed at the top
    if c.y < 0.0: return False
    zt = (c.z - 1.305) / 0.13
    wx = 0.093 * (1.0 - 0.35 * max(0.0, zt) ** 2)
    return (c.x / wx) ** 2 + zt ** 2 < 1.0
bmesh.ops.delete(hood, geom=[f for f in hood.faces if in_opening(f.calc_center_median())], context="FACES")
# snap the stair-stepped cut edge onto the clean teardrop curve, then relax it (no saw-tooth lip)
bverts = [v for v in hood.verts if any(len(e.link_faces) == 1 for e in v.link_edges)]
for _ in range(3):
    for v in bverts:
        zt = (v.co.z - 1.305) / 0.13; wx = 0.093 * (1.0 - 0.35 * max(0.0, zt) ** 2)
        ph = math.atan2(zt, v.co.x / wx)
        zt2 = math.sin(ph); wx2 = 0.093 * (1.0 - 0.35 * max(0.0, zt2) ** 2)
        v.co.x = wx2 * math.cos(ph); v.co.z = 1.305 + 0.13 * zt2
for _ in range(6):
    for v in bverts:
        nb = [e.other_vert(v) for e in v.link_edges if len(e.link_faces) == 1]
        if len(nb) == 2: v.co.y = 0.5 * v.co.y + 0.25 * (nb[0].co.y + nb[1].co.y)
rim_loop = boundary_loops(hood)[0]
for _ in range(4):  # relax the lip path itself
    rim_loop = [rim_loop[i - 1] * 0.25 + rim_loop[i] * 0.5 + rim_loop[(i + 1) % len(rim_loop)] * 0.25 for i in range(len(rim_loop))]
part("hood", hood, "timber", lambda co: {"head": smoothstep(1.17, 1.24, co.z), "spine": 1 - smoothstep(1.17, 1.24, co.z)}, solidify=0.018)
rim_loop.append(rim_loop[0])
part("hood_lip", tube(rim_loop, 0.016, n=6, cap=False, radius_fn=lambda s, th: 0.013 + 0.008 * (0.5 + 0.5 * math.cos(2 * math.pi * s * 2))), "ash", "head")

# =============================================================== arms: sleeves with a slight elbow bend, cuffs, mitten hands with thumbs
for side, bone, fwd in ((-1, "arm_l", 0.025), (1, "arm_r", -0.005)):
    sx = 0.262 * side
    sl = [(0.225 * side, -0.01, 1.11), (sx, -0.015 + fwd * 0.3, 0.96), (sx + 0.006 * side, 0.03 + fwd, 0.825)]
    arm_w = (lambda co, bone=bone: {bone: smoothstep(1.13, 1.04, co.z) * 0.6 + 0.4, "spine": 0.6 * (1 - smoothstep(1.13, 1.04, co.z))})
    part(f"sleeve_{bone}", tube(sl, 0.06, n=12, radius_fn=lambda s, th: 0.056 + 0.016 * s ** 2 + 0.004 * math.sin(3 * th + side)), "linen", arm_w)
    wx, wy = sx + 0.008 * side, 0.034 + fwd
    part(f"cuff_{bone}", tube([(wx, wy, 0.838), (wx, wy + 0.002, 0.808)], 0.073, n=12, radius_fn=lambda s, th: 0.071 + 0.004 * math.sin(5 * th)), "timber", bone)
    hand = blob((wx, wy + 0.008, 0.765), (0.036, 0.044, 0.05), subdiv=2, lump=0.04, seed_off=side)
    for v in hand.verts:  # fingers curl toward the palm (palm faces the thigh)
        if v.co.z < 0.75: v.co.x -= 0.01 * side * (0.75 - v.co.z) / 0.03
    part(f"hand_{bone}", hand, "cream", bone)
    part(f"thumb_{bone}", blob((wx - 0.018 * side, wy + 0.035, 0.778), (0.014, 0.016, 0.024), subdiv=2, lump=0.0), "cream", bone)

# =============================================================== pack: canvas sack with flap, buckled straps, pocket; lashed bedroll
PY = -0.258
pk = lathe(rrect(0.172, 0.1), [(1.06, 0.79), (1.1, 0.83), (1.06, 0.97), (1.0, 1.1), (0.93, 1.17), (0.6, 1.2, (0, 0), 1.21)], n=24, center=(0, PY, 0))
gauss_push(pk, (0.08, PY - 0.1, 0.9), (0, -1, 0), 0.012, 0.07)   # lumpy contents
gauss_push(pk, (-0.09, PY - 0.1, 1.04), (0, -1, 0), 0.008, 0.06)
part("pack", pk, "ash", "pack")
flap = lathe(rrect(0.18, 0.108), [(1.0, 1.08), (1.04, 1.15), (0.98, 1.205), (0.6, 1.222, (0, 0), 1.226)], n=24, center=(0, PY, 0))
for v in flap.verts:  # flap hangs lower on the back face with a rounded lip
    if v.co.y < PY - 0.05 and v.co.z < 1.1: v.co.z -= 0.07 * (1 - abs(v.co.x) / 0.2) ** 0.5
part("pack_flap", flap, "timber", "pack")
pkt = lathe(rrect(0.11, 0.032), [(0.95, 0.84), (1.04, 0.87), (1.0, 0.96), (0.85, 0.985, (0, 0), 0.99)], n=16, center=(0, PY - 0.098, 0))
part("pack_pocket", pkt, "ash", "pack")
for x in (-0.085, 0.085):  # flap straps run over the top and down the back to iron buckles
    pth = [(x, PY + 0.09, 1.215), (x, PY + 0.02, 1.235), (x, PY - 0.07, 1.225), (x, PY - 0.112, 1.17), (x, PY - 0.118, 1.07), (x, PY - 0.112, 0.95)]
    part(f"flapstrap_{x}", tube(spline(pth, 5), 0.012, n=5, flatten=(1.8, 0.55)), "timber", "pack")
    bk = lathe(lambda t: (0.02, 0.016), [(1.0, -0.004), (1.0, 0.004)], n=8, top_fan=False)
    transform(bk, Matrix.Translation((x, PY - 0.12, 1.02)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    part(f"flapbuckle_{x}", bk, "iron", "pack", solidify=0.006)
# bedroll: slightly sagging roll resting on the flap, spiral ends, lashed down by two straps around roll + pack
RZ, RR = 1.302, 0.074
bed = [(-0.235, PY + 0.004, RZ + 0.006), (-0.08, PY, RZ - 0.004), (0.08, PY + 0.002, RZ - 0.005), (0.235, PY - 0.004, RZ + 0.004)]
part("bedroll", tube(bed, RR, n=16, jitter=0.03, radius_fn=lambda s, th: RR * (1 - 0.06 * (abs(s - 0.5) * 2) ** 4)), "terracotta", "pack")
for ex in (-1, 1):  # rolled-blanket spiral visible on each end
    sp = [Vector((ex * 0.241, PY + math.cos(a) * r, RZ + 0.005 * ex + math.sin(a) * r)) for a, r in
          [(k * 0.45, 0.012 + 0.055 * k / 34) for k in range(35)]]
    part(f"bed_spiral_{ex}", tube(sp, 0.0045, n=4), "timber", "pack", bevel=0.03)
for x in (-0.15, 0.13):
    loop_ = []
    for k in range(13):  # over the top of the roll
        a = math.pi * k / 12
        loop_.append(Vector((x, PY + math.cos(a) * (RR + 0.002), RZ - 0.004 + math.sin(a) * (RR + 0.002))))
    loop_ += [Vector((x, PY - 0.104, RZ - 0.06)), Vector((x, PY - 0.106, 1.15)), Vector((x, PY + 0.1, 1.15)), Vector((x, PY + 0.104, RZ - 0.06)), loop_[0]]
    part(f"bedlash_{x}", tube(spline(loop_, 3, closed=True), 0.011, n=5, cap=False, flatten=(1.9, 0.6)), "timber", "pack")
# shoulder straps: from the pack top, over the mantle, down the chest, back under the arm to the pack base
for side in (-1, 1):
    pts = [(0.1 * side, PY + 0.11, 1.17), (0.12 * side, -0.07, 1.228), (0.135 * side, 0.07, 1.212), (0.138 * side, 0.2, 1.13),
           (0.142 * side, 0.238, 1.03), (0.165 * side, 0.228, 0.955), (0.245 * side, 0.09, 0.925), (0.2 * side, PY + 0.1, 0.84)]
    part(f"strap_{side}", tube(spline(pts, 6), 0.017, n=5, flatten=(1.7, 0.55)), "ash", "spine")  # lighter leather reads against the dark mantle
    part(f"strapbuckle_{side}", tube([(0.142 * side, 0.241, 1.05), (0.143 * side, 0.243, 1.02)], 0.02, n=6, flatten=(1.4, 0.5)), "iron", "spine")

# =============================================================== hip lantern on an iron S-hook from the belt (right hip)
LX, LY, LT = 0.09, 0.292, 0.672   # LT = roof top
hook = [(0.045, 0.158, HIP + 0.03), (0.05, 0.19, HIP + 0.05), (0.06, 0.225, HIP + 0.04), (0.07, 0.25, HIP + 0.01),
        (0.08, 0.272, HIP - 0.02), (LX, LY - 0.004, LT + 0.04), (LX, LY + 0.006, LT + 0.024)]
part("hip_hook", tube(spline(hook, 5), 0.0065, n=5), "iron", "lantern_socket")
bail = [(LX - 0.03, LY, LT - 0.006)] + [(LX - 0.03 * math.cos(math.pi * k / 8), LY, LT - 0.006 + 0.045 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(LX + 0.03, LY, LT - 0.006)]
part("hip_bail", tube(bail, 0.004, n=4), "iron", "lantern_socket")
sq45 = Matrix.Translation((LX, LY, 0)) @ Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Translation((-LX, -LY, 0))
r = lathe(lambda t: (0.05, 0.05), [(1.0, LT - 0.04), (0.95, LT - 0.032), (0.45, LT - 0.008), (0.15, LT, (0, 0), LT + 0.005)], n=4, center=(LX, LY, 0)); transform(r, sq45)
part("hip_lantern_roof", r, "iron", "lantern_socket")
b = lathe(lambda t: (0.045, 0.045), [(0.9, LT - 0.158), (1.0, LT - 0.152), (1.0, LT - 0.138)], n=4, center=(LX, LY, 0), top_fan=False); transform(b, sq45)
part("hip_lantern_base", b, "iron", "lantern_socket")
for k in range(4):
    a = math.radians(45 + 90 * k)
    part(f"hip_bar_{k}", tube([(LX + math.cos(a) * 0.04, LY + math.sin(a) * 0.04, LT - 0.145), (LX + math.cos(a) * 0.038, LY + math.sin(a) * 0.038, LT - 0.036)], 0.0055, n=4), "iron", "lantern_socket")
part("hip_glass", lathe(lambda t: (0.031, 0.031), [(1.0, LT - 0.14), (1.0, LT - 0.05), (0.4, LT - 0.042, (0, 0), LT - 0.04)], n=8, center=(LX, LY, 0)), "flame", "lantern_socket")

# =============================================================== bake + rig
def bones_of(ob):
    return ob["bone"] if ob["bone"] != "__fn__" else BONE_FN[ob.name + "_baked"]
mesh = bake_parts(parts, ASSET, bones_of=bones_of, ao_dist=0.14, ao_strength=0.62, ao_rays=32)
mn, mx = dims(mesh); S = 1.5 / (mx.z - mn.z)
mesh.data.transform(Matrix.Scale(S, 4) @ Matrix.Translation((0, 0, -mn.z)))  # boot soles exactly on z=0
BONES = [
    ("root", (0, 0, 0), (0, 0.2, 0), None),
    ("pelvis", (0, 0, HIP), (0, 0, 0.88), "root"),
    ("spine", (0, 0, 0.88), (0, 0, 1.17), "pelvis"),
    ("head", (0, 0.0, 1.19), (0, 0.0, 1.47), "spine"),
    ("arm_l", (-0.235, 0, 1.11), (-0.27, 0.05, 0.78), "spine"),
    ("arm_r", (0.235, 0, 1.11), (0.27, 0.02, 0.78), "spine"),
    ("leg_l", (-0.095, 0, HIP), (-0.095, 0.0, 0.07), "pelvis"),
    ("leg_r", (0.095, 0, HIP), (0.095, 0.0, 0.07), "pelvis"),
    ("pack", (0, -0.2, 0.9), (0, -0.2, 1.2), "spine"),
    ("lantern_socket", (0.065, 0.24, HIP + 0.02), (LX, LY, LT - 0.15), "pelvis"),
]
rig = make_armature(ASSET, BONES, scale=S)
bind(mesh, rig)

X = (1, 0, 0); Y = (0, 1, 0); Z = (0, 0, 1)
def idle(f):  # 48 frames: weight settled on the right leg, slow breath, unhurried look around
    t = 2 * math.pi * f / 48
    return {
        "pelvis": ([(Y, -2.2), (Z, 3.0)], (0.012 * S, 0, -0.004 * (1 - math.cos(t)) * S)),
        "spine": ([(X, -2.0 - 1.2 * math.sin(t)), (Y, 2.6), (Z, -2.0)], None),
        "head": ([(Y, -2.5), (Z, 6 * math.sin(t * 0.5) ** 3), (X, 1.2 * math.sin(t))], None),
        "arm_l": ([(X, 2.0 + 1.5 * math.sin(t + 0.4)), (Y, -2.5)], None),
        "arm_r": ([(X, -1.0 + 1.5 * math.sin(t + 0.7)), (Y, 1.0)], None),
        "leg_l": ([(X, 4.0), (Y, -2.0)], None),       # relaxed free leg, knee eased forward
        "leg_r": ([(Y, 2.2)], None),                  # standing leg stays plumb under the shifted hip
        "pack": ([(X, -0.8 * math.sin(t))], None),
        "lantern_socket": ([(Y, 2.2), (X, 2.0 * math.sin(t + 1.0))], None),  # hangs plumb despite hip tilt
    }
def walk(f):  # 24 frames = one full stride cycle (two steps), calm ~0.95 m/s, no side-to-side roll
    t = 2 * math.pi * f / 24
    sw = math.sin(t)
    return {
        "pelvis": ([(Z, 3.0 * sw)], (0, 0, (-0.036 * sw * sw + 0.004) * S)),
        "spine": ([(X, -4.0 + 0.8 * math.cos(2 * t)), (Z, -2.2 * sw)], None),
        "head": ([(X, 1.5 - 0.8 * math.cos(2 * t)), (Z, -0.8 * sw)], None),
        "leg_l": ([(X, 21 * sw)], None),
        "leg_r": ([(X, -21 * sw)], None),
        "arm_l": ([(X, -13 * sw + 2), (Y, -2)], None),
        "arm_r": ([(X, 13 * sw + 2), (Y, 2)], None),
        "pack": ([(X, 1.6 * math.cos(2 * t + 0.6))], None),
        "lantern_socket": ([(X, -7 * math.sin(t - 0.9)), (Z, 2 * math.cos(t))], None),
    }
a_walk = bake_action(rig, "walk", 24, walk)
a_idle = bake_action(rig, "idle", 48, idle)
rig.animation_data.action = a_idle
bpy.context.scene.frame_set(0)
save_blend(ASSET); export_glb(ASSET, [rig, mesh])
report(ASSET, mesh, extra=f"bones={len(rig.data.bones)} clips=idle,walk scale={S:.4f}")
def hook_(i):
    rig.animation_data.action = a_walk if i == 2 else a_idle
    bpy.context.scene.frame_set(6 if i == 2 else 0)
if "--no-render" not in sys.argv:
    render_sheet(ASSET, [mesh], view_hook=hook_, closeup_focus=(Vector((0, 0, 0.78)), 4.6), notes="  C = walk frame 6", yaw_offset=180)
    rig.animation_data.action = a_idle; bpy.context.scene.frame_set(0); save_blend(ASSET)
