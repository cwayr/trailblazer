class_name DioramaMeshBuilder
extends RefCounted

const ASH_WOOD := 0
const DARK_TIMBER := 1
const SLATE := 2
const LIMESTONE := 3
const MOSSY_SAGE := 4
const DEEP_PINE := 5
const TERRACOTTA := 6
const OILED_LINEN := 7
const WROUGHT_IRON := 8
const FLAME := 9
const DUSK_SLATE := 10
const PARCHMENT := 11

static var _mat_world: ShaderMaterial
static var _mat_iron: ShaderMaterial
static var _mat_foliage: ShaderMaterial
static var _mat_flame: ShaderMaterial
static var _mat_ghost: ShaderMaterial

static func mat_world() -> ShaderMaterial:
	if _mat_world == null:
		_mat_world = load("res://assets/materials/matte_world.tres")
	return _mat_world

static func mat_iron() -> ShaderMaterial:
	if _mat_iron == null:
		_mat_iron = load("res://assets/materials/matte_iron.tres")
	return _mat_iron

static func mat_foliage() -> ShaderMaterial:
	if _mat_foliage == null:
		_mat_foliage = load("res://assets/materials/matte_foliage.tres")
	return _mat_foliage

static func mat_flame() -> ShaderMaterial:
	if _mat_flame == null:
		_mat_flame = load("res://assets/materials/matte_flame.tres")
	return _mat_flame

static func mat_ghost() -> ShaderMaterial:
	if _mat_ghost == null:
		_mat_ghost = load("res://assets/materials/build_ghost.tres")
	return _mat_ghost

static func uv_for(palette_idx: int) -> Vector2:
	var col: int = palette_idx % 4
	@warning_ignore("integer_division")
	var row: int = palette_idx / 4
	return Vector2((float(col) + 0.5) / 4.0, (float(row) + 0.5) / 4.0)

static func begin_st() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	return st

static func commit_st(st: SurfaceTool, material: Material = null) -> ArrayMesh:
	st.generate_normals()
	var mesh := st.commit()
	if material != null and mesh.get_surface_count() > 0:
		mesh.surface_set_material(0, material)
	return mesh

static func _emit_quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, uv: Vector2, ca: Color, cb: Color, cc: Color, cd: Color) -> void:
	st.set_uv(uv); st.set_color(ca); st.add_vertex(a)
	st.set_uv(uv); st.set_color(cc); st.add_vertex(c)
	st.set_uv(uv); st.set_color(cb); st.add_vertex(b)
	st.set_uv(uv); st.set_color(ca); st.add_vertex(a)
	st.set_uv(uv); st.set_color(cd); st.add_vertex(d)
	st.set_uv(uv); st.set_color(cc); st.add_vertex(c)

static func _emit_tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, uv: Vector2, ca: Color, cb: Color, cc: Color) -> void:
	st.set_uv(uv); st.set_color(ca); st.add_vertex(a)
	st.set_uv(uv); st.set_color(cc); st.add_vertex(c)
	st.set_uv(uv); st.set_color(cb); st.add_vertex(b)

## Builds a truly beveled box (no razor-sharp 90 deg edges) using a chamfered 4-layer loft.
static func add_beveled_box(
	st: SurfaceTool,
	center: Vector3,
	size: Vector3,
	bevel: float,
	palette_idx: int,
	ao_bottom: float = 0.78,
	rot_euler: Vector3 = Vector3.ZERO
) -> void:
	var hx := size.x * 0.5
	var hy := size.y * 0.5
	var hz := size.z * 0.5
	var b: float = clampf(bevel, 0.008, minf(minf(hx, hy), hz) * 0.45)
	var basis := Basis.from_euler(rot_euler)
	var uv := uv_for(palette_idx)

	# 4 vertical levels: bottom cap, lower bevel, upper bevel, top cap
	var ys := [-hy, -hy + b, hy - b, hy]
	var insets := [b, 0.0, 0.0, b]
	var aos := [ao_bottom, lerpf(ao_bottom, 0.96, 0.35), 1.0, 1.0]

	# For each level, build an 8-point chamfered octagon perimeter (CCW from +Y)
	var rings: Array[Array] = []
	for li in range(4):
		var y: float = ys[li]
		var ins: float = insets[li]
		var ex: float = maxf(0.002, hx - ins)
		var ez: float = maxf(0.002, hz - ins)
		var cx: float = maxf(0.001, ex - b * (1.0 if ins == 0.0 else 0.5))
		var cz: float = maxf(0.001, ez - b * (1.0 if ins == 0.0 else 0.5))
		var pts := [
			Vector3(cx, y, ez),
			Vector3(ex, y, cz),
			Vector3(ex, y, -cz),
			Vector3(cx, y, -ez),
			Vector3(-cx, y, -ez),
			Vector3(-ex, y, -cz),
			Vector3(-ex, y, cz),
			Vector3(-cx, y, ez),
		]
		var xform_pts: Array[Vector3] = []
		for p in pts:
			xform_pts.append(center + basis * p)
		rings.append(xform_pts)

	# Side bands between consecutive rings
	for li in range(3):
		var r0: Array = rings[li]
		var r1: Array = rings[li + 1]
		var c0 := Color(aos[li], aos[li], aos[li], 1.0)
		var c1 := Color(aos[li + 1], aos[li + 1], aos[li + 1], 1.0)
		for i in range(8):
			var j := (i + 1) % 8
			_emit_quad(st, r0[i], r0[j], r1[j], r1[i], uv, c0, c0, c1, c1)

	# Top cap
	var top_center := center + basis * Vector3(0.0, hy, 0.0)
	var top_col := Color.WHITE
	var top_ring: Array = rings[3]
	for i in range(8):
		var j := (i + 1) % 8
		_emit_tri(st, top_center, top_ring[i], top_ring[j], uv, top_col, top_col, top_col)

	# Bottom cap
	var bot_center := center + basis * Vector3(0.0, -hy, 0.0)
	var bot_col := Color(ao_bottom, ao_bottom, ao_bottom, 1.0)
	var bot_ring: Array = rings[0]
	for i in range(8):
		var j := (i + 1) % 8
		_emit_tri(st, bot_center, bot_ring[j], bot_ring[i], uv, bot_col, bot_col, bot_col)

## Builds a beveled cylinder with chamfered top & bottom caps.
static func add_beveled_cylinder(
	st: SurfaceTool,
	center: Vector3,
	radius_bottom: float,
	radius_top: float,
	height: float,
	sides: int,
	bevel: float,
	palette_idx: int,
	ao_bottom: float = 0.78,
	rot_euler: Vector3 = Vector3.ZERO
) -> void:
	var hy := height * 0.5
	var b := clampf(bevel, 0.008, minf(hy * 0.4, minf(radius_bottom, radius_top) * 0.45))
	var basis := Basis.from_euler(rot_euler)
	var uv := uv_for(palette_idx)

	var ys := [-hy, -hy + b, hy - b, hy]
	var rs := [maxf(0.005, radius_bottom - b), radius_bottom, radius_top, maxf(0.005, radius_top - b)]
	var aos := [ao_bottom, lerpf(ao_bottom, 0.96, 0.35), 1.0, 1.0]

	var rings: Array[Array] = []
	for li in range(4):
		var pts: Array[Vector3] = []
		for i in range(sides):
			var ang := TAU * float(i) / float(sides)
			var p := Vector3(cos(ang) * rs[li], ys[li], sin(ang) * rs[li])
			pts.append(center + basis * p)
		rings.append(pts)

	for li in range(3):
		var r0: Array = rings[li]
		var r1: Array = rings[li + 1]
		var c0 := Color(aos[li], aos[li], aos[li], 1.0)
		var c1 := Color(aos[li + 1], aos[li + 1], aos[li + 1], 1.0)
		for i in range(sides):
			var j := (i + 1) % sides
			# Winding for outward normals (sin/cos in XZ goes CW from +Y, so reverse order)
			_emit_quad(st, r0[j], r0[i], r1[i], r1[j], uv, c0, c0, c1, c1)

	var top_center := center + basis * Vector3(0.0, hy, 0.0)
	var top_col := Color.WHITE
	for i in range(sides):
		var j := (i + 1) % sides
		_emit_tri(st, top_center, rings[3][j], rings[3][i], uv, top_col, top_col, top_col)

	var bot_center := center + basis * Vector3(0.0, -hy, 0.0)
	var bot_col := Color(ao_bottom, ao_bottom, ao_bottom, 1.0)
	for i in range(sides):
		var j := (i + 1) % sides
		_emit_tri(st, bot_center, rings[0][i], rings[0][j], uv, bot_col, bot_col, bot_col)

## Builds a chunky, hand-carved beveled slate boulder (bottom at y = 0).
static func add_boulder(
	st: SurfaceTool,
	center: Vector3,
	radii: Vector3,
	palette_idx: int,
	seed_val: int = 1
) -> void:
	var uv := uv_for(palette_idx)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var sides := 7
	var h := radii.y * 2.0

	var level_y := [0.0, h * 0.22, h * 0.72, h * 0.94, h]
	var level_r := [0.78, 1.0, 0.92, 0.68, 0.35]
	var level_ao := [0.70, 0.84, 0.96, 1.0, 1.0]

	var angle_jitter: Array[float] = []
	var rad_jitter: Array[float] = []
	for i in range(sides):
		angle_jitter.append(rng.randf_range(-0.12, 0.12))
		rad_jitter.append(rng.randf_range(0.84, 1.14))

	var rings: Array[Array] = []
	for li in range(level_y.size()):
		var pts: Array[Vector3] = []
		for i in range(sides):
			var ang := TAU * float(i) / float(sides) + angle_jitter[i]
			var r_scale: float = level_r[li] * rad_jitter[i] * rng.randf_range(0.95, 1.05)
			var p := Vector3(
				cos(ang) * radii.x * r_scale,
				level_y[li],
				sin(ang) * radii.z * r_scale
			)
			pts.append(center + p)
		rings.append(pts)

	for li in range(level_y.size() - 1):
		var r0: Array = rings[li]
		var r1: Array = rings[li + 1]
		var c0 := Color(level_ao[li], level_ao[li], level_ao[li], 1.0)
		var c1 := Color(level_ao[li + 1], level_ao[li + 1], level_ao[li + 1], 1.0)
		for i in range(sides):
			var j := (i + 1) % sides
			_emit_quad(st, r0[j], r0[i], r1[i], r1[j], uv, c0, c0, c1, c1)

	var top_center := center + Vector3(0.0, h * 1.01, 0.0)
	var top_col := Color.WHITE
	var last_ring: Array = rings[rings.size() - 1]
	for i in range(sides):
		var j := (i + 1) % sides
		_emit_tri(st, top_center, last_ring[j], last_ring[i], uv, top_col, top_col, top_col)

## Builds a clumpy, rounded stylized pine tier (no alpha cards).
static func add_pine_tier(
	st: SurfaceTool,
	base_y: float,
	radius: float,
	height: float,
	sides: int,
	palette_idx: int,
	seed_val: int = 1
) -> void:
	var uv := uv_for(palette_idx)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var ys := [base_y, base_y + height * 0.25, base_y + height * 0.65, base_y + height * 0.92, base_y + height]
	var rs := [radius * 0.72, radius * 1.0, radius * 0.68, radius * 0.28, 0.04]
	var aos := [0.68, 0.85, 0.96, 1.0, 1.0]

	var lobe: Array[float] = []
	for i in range(sides):
		lobe.append(rng.randf_range(0.88, 1.12))

	var rings: Array[Array] = []
	for li in range(ys.size()):
		var pts: Array[Vector3] = []
		for i in range(sides):
			var ang := TAU * float(i) / float(sides)
			var r: float = rs[li] * lobe[i]
			pts.append(Vector3(cos(ang) * r, ys[li], sin(ang) * r))
		rings.append(pts)

	for li in range(ys.size() - 1):
		var r0: Array = rings[li]
		var r1: Array = rings[li + 1]
		var c0 := Color(aos[li], aos[li], aos[li], 1.0)
		var c1 := Color(aos[li + 1], aos[li + 1], aos[li + 1], 1.0)
		for i in range(sides):
			var j := (i + 1) % sides
			_emit_quad(st, r0[j], r0[i], r1[i], r1[j], uv, c0, c0, c1, c1)

	var top_center := Vector3(0.0, base_y + height + 0.02, 0.0)
	for i in range(sides):
		var j := (i + 1) % sides
		_emit_tri(st, top_center, rings[rings.size() - 1][j], rings[rings.size() - 1][i], uv, Color.WHITE, Color.WHITE, Color.WHITE)

## Builds a 3-blade stylized grass tuft mesh for MultiMeshInstance3D (bottom-center origin).
static func build_grass_tuft_mesh() -> ArrayMesh:
	var st := begin_st()
	var uv := uv_for(MOSSY_SAGE)
	var base_c := Color(0.76, 0.78, 0.74, 1.0)
	var tip_c := Color(1.04, 1.04, 1.0, 1.0)
	var angles: Array[float] = [0.0, 2.05, 4.15]
	var heights: Array[float] = [0.34, 0.28, 0.31]
	var tilts: Array[float] = [0.09, 0.11, 0.08]
	for idx in range(3):
		var ang: float = angles[idx]
		var dir := Vector3(cos(ang), 0.0, sin(ang))
		var side := Vector3(-dir.z, 0.0, dir.x) * 0.055
		var offset := dir * 0.04
		var tip: Vector3 = offset + dir * tilts[idx] + Vector3(0.0, heights[idx], 0.0)
		var p0 := offset - side
		var p1 := offset + side
		# Front and back faces so tufts stay visible from all orbit angles
		_emit_tri(st, p0, p1, tip, uv, base_c, base_c, tip_c)
		_emit_tri(st, p1, p0, tip, uv, base_c, base_c, tip_c)
	return commit_st(st, mat_foliage())

## Builds a complete clumpy beveled pine tree (trunk + 3 foliage tiers).
static func build_pine_tree_meshes(scale_mult: float = 1.0, seed_val: int = 1) -> Dictionary:
	var trunk_st := begin_st()
	add_beveled_cylinder(
		trunk_st,
		Vector3(0.0, 0.55 * scale_mult, 0.0),
		0.22 * scale_mult,
		0.15 * scale_mult,
		1.1 * scale_mult,
		7,
		0.03,
		DARK_TIMBER
	)
	var foliage_st := begin_st()
	add_pine_tier(foliage_st, 0.85 * scale_mult, 1.25 * scale_mult, 1.35 * scale_mult, 8, DEEP_PINE, seed_val)
	add_pine_tier(foliage_st, 1.75 * scale_mult, 0.98 * scale_mult, 1.20 * scale_mult, 8, MOSSY_SAGE, seed_val + 17)
	add_pine_tier(foliage_st, 2.55 * scale_mult, 0.65 * scale_mult, 1.05 * scale_mult, 7, DEEP_PINE, seed_val + 31)
	return {
		"trunk": commit_st(trunk_st, mat_world()),
		"foliage": commit_st(foliage_st, mat_foliage()),
	}

## Builds stepping stones (3 chunky flat beveled slate slabs) for placement & ghost preview.
static func build_stepping_stones_mesh() -> ArrayMesh:
	var st := begin_st()
	add_boulder(st, Vector3(-0.48, -0.05, 0.14), Vector3(0.38, 0.18, 0.32), SLATE, 11)
	add_boulder(st, Vector3(0.08, -0.05, -0.16), Vector3(0.42, 0.19, 0.34), SLATE, 23)
	add_boulder(st, Vector3(0.56, -0.05, 0.12), Vector3(0.34, 0.17, 0.28), LIMESTONE, 37)
	return commit_st(st, mat_world())

## Builds dark wrought-iron crook trail lantern (post + lantern housing).
static func build_iron_lantern_mesh() -> ArrayMesh:
	var st := begin_st()
	# Slate base stone
	add_beveled_cylinder(st, Vector3(0.0, 0.09, 0.0), 0.22, 0.18, 0.18, 6, 0.03, SLATE)
	# Wrought iron post
	add_beveled_cylinder(st, Vector3(0.0, 0.95, 0.0), 0.06, 0.05, 1.65, 6, 0.015, WROUGHT_IRON)
	# Top crook arm
	add_beveled_box(st, Vector3(0.18, 1.74, 0.0), Vector3(0.44, 0.07, 0.07), 0.02, WROUGHT_IRON)
	# Hanging cap & bottom iron cage
	add_beveled_cylinder(st, Vector3(0.36, 1.62, 0.0), 0.16, 0.07, 0.11, 6, 0.02, WROUGHT_IRON)
	add_beveled_cylinder(st, Vector3(0.36, 1.32, 0.0), 0.12, 0.13, 0.07, 6, 0.015, WROUGHT_IRON)
	return commit_st(st, mat_iron())

static func build_lantern_flame_mesh() -> ArrayMesh:
	var st := begin_st()
	add_beveled_cylinder(st, Vector3(0.36, 1.47, 0.0), 0.09, 0.08, 0.22, 6, 0.02, FLAME, 1.0)
	return commit_st(st, mat_flame())

## Builds Timber Lean-To Shelter (2.2m tall open-front ash-wood frame + oiled linen tarp + stone firepit).
static func build_leanto_mesh() -> ArrayMesh:
	var st := begin_st()
	# 4 sturdy ash-wood corner posts (front 2.2m, back 1.45m)
	add_beveled_box(st, Vector3(-1.25, 1.10, -0.75), Vector3(0.18, 2.20, 0.18), 0.035, ASH_WOOD)
	add_beveled_box(st, Vector3(1.25, 1.10, -0.75), Vector3(0.18, 2.20, 0.18), 0.035, ASH_WOOD)
	add_beveled_box(st, Vector3(-1.25, 0.72, 0.85), Vector3(0.18, 1.44, 0.18), 0.035, DARK_TIMBER)
	add_beveled_box(st, Vector3(1.25, 0.72, 0.85), Vector3(0.18, 1.44, 0.18), 0.035, DARK_TIMBER)
	# Ridge & side beams
	add_beveled_box(st, Vector3(0.0, 2.15, -0.75), Vector3(2.85, 0.16, 0.16), 0.035, ASH_WOOD)
	add_beveled_box(st, Vector3(0.0, 1.40, 0.85), Vector3(2.85, 0.16, 0.16), 0.035, DARK_TIMBER)
	# Sloped oiled-linen tarp roof
	add_beveled_box(st, Vector3(0.0, 1.85, 0.05), Vector3(2.95, 0.12, 2.15), 0.035, OILED_LINEN, 0.88, Vector3(0.42, 0.0, 0.0))
	# Low back windbreak planks
	add_beveled_box(st, Vector3(0.0, 0.55, 0.88), Vector3(2.55, 0.95, 0.12), 0.03, ASH_WOOD)
	# Dry wooden bench inside
	add_beveled_box(st, Vector3(0.0, 0.34, 0.35), Vector3(1.75, 0.12, 0.42), 0.03, ASH_WOOD)
	# Stone firepit ring in front-center
	for i in range(7):
		var ang := TAU * float(i) / 7.0
		var p := Vector3(cos(ang) * 0.46, 0.0, -0.45 + sin(ang) * 0.46)
		add_boulder(st, p, Vector3(0.16, 0.12, 0.16), SLATE, 100 + i)
	# Crossed hearth logs
	add_beveled_cylinder(st, Vector3(0.0, 0.12, -0.45), 0.06, 0.06, 0.62, 6, 0.02, DARK_TIMBER, 0.8, Vector3(0.2, 0.4, 1.35))
	add_beveled_cylinder(st, Vector3(0.0, 0.14, -0.45), 0.06, 0.06, 0.62, 6, 0.02, DARK_TIMBER, 0.8, Vector3(-0.2, -0.7, 1.35))
	return commit_st(st, mat_world())

## Elastic 0.25s squash-and-stretch pop-in (0.2 -> 1.12 -> 1.0) from design-spec.md
static func play_pop_in(node: Node3D) -> void:
	node.scale = Vector3(0.2, 0.2, 0.2)
	var tw := node.create_tween()
	tw.tween_property(node, "scale", Vector3(1.12, 1.12, 1.12), 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(node, "scale", Vector3.ONE, 0.10).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)

## Spawns a quick burst of matte dust particles on placement or clearing.
static func spawn_dust_puff(parent: Node3D, world_pos: Vector3, palette_idx: int = LIMESTONE) -> void:
	var p := GPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 0.92
	p.amount = 14
	p.lifetime = 0.55
	p.emitting = true

	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0.0, 1.0, 0.0)
	pm.spread = 65.0
	pm.initial_velocity_min = 1.2
	pm.initial_velocity_max = 2.8
	pm.gravity = Vector3(0.0, -3.5, 0.0)
	pm.scale_min = 0.14
	pm.scale_max = 0.28
	p.process_material = pm

	var st := begin_st()
	add_boulder(st, Vector3(0.0, -0.1, 0.0), Vector3(0.18, 0.16, 0.18), palette_idx, 77)
	p.draw_pass_1 = commit_st(st, mat_world())

	parent.add_child(p)
	p.global_position = world_pos + Vector3(0.0, 0.15, 0.0)
	p.get_tree().create_timer(1.2).timeout.connect(p.queue_free)
