class_name IslandTerrain
extends Node3D

const ISLAND_SIZE := 40.0
const HALF_SIZE := 20.0
const GRID_RES := 88
const SPLAT_RES := 512
const WATER_LEVEL := 0.0

var splat_image: Image
var splat_texture: ImageTexture
var terrain_material: ShaderMaterial

var grass_multimesh: MultiMeshInstance3D
var _grass_base_transforms: Array[Transform3D] = []
var _grass_positions: Array[Vector3] = []

var starting_hearth: ShelterHearth
var bramble_patch: BramblePatch
var cottage: CraftspersonCottage
var placed_structures_root: Node3D
var pebbles_root: Node3D

func _ready() -> void:
	_init_splatmap()
	_build_terrain_mesh_and_colliders()
	_build_water_plane()
	_build_grass_multimesh()
	_populate_island_props()

func _init_splatmap() -> void:
	splat_image = Image.create(SPLAT_RES, SPLAT_RES, false, Image.FORMAT_RGBA8)
	splat_image.fill(Color(0.0, 0.0, 0.0, 1.0))
	splat_texture = ImageTexture.create_from_image(splat_image)

	terrain_material = ShaderMaterial.new()
	terrain_material.shader = load("res://shaders/terrain_diorama.gdshader")
	terrain_material.set_shader_parameter("splatmap_tex", splat_texture)
	terrain_material.set_shader_parameter("island_size", ISLAND_SIZE)

func get_creek_center_x(z: float) -> float:
	return sin(z * 0.14) * 2.1

func get_height_at(x: float, z: float) -> float:
	var dist := Vector2(x, z).length()
	# Island coastal drop-off around radius 17..20m
	var island_mask := 1.0 - smoothstep(15.8, 19.6, dist)
	var base_h := lerpf(-2.1, 0.92, island_mask)

	# Gentle terraced meadow undulation (< 18 deg)
	var gentle := sin(x * 0.18 + 0.4) * 0.16 + cos(z * 0.21 - 0.5) * 0.14
	base_h += gentle * island_mask

	# Slight terraced elevation on east meadow
	var east_terrace := smoothstep(2.0, 6.5, x) * 0.34 * island_mask
	base_h += east_terrace

	# Steeper slate ridge (> 45 deg) along the north/northwest edge
	var ridge_z := smoothstep(-6.8, -11.8, z)
	var ridge_x := 1.0 - smoothstep(7.5, 14.5, x)
	var ridge_h := ridge_z * ridge_x * 4.2 * island_mask
	# Terraced step on the ridge
	ridge_h += smoothstep(-10.5, -12.6, z) * ridge_x * 1.4 * island_mask
	base_h += ridge_h

	# Shallow fordable creek (~0.35m deep below WATER_LEVEL 0.0)
	var cx := get_creek_center_x(z)
	var creek_dist := absf(x - cx)
	var creek_mask := (1.0 - smoothstep(1.35, 3.05, creek_dist)) * smoothstep(-13.5, -8.0, z) * (1.0 - smoothstep(12.5, 16.5, z))
	var creek_bed_y := -0.35
	base_h = lerpf(base_h, creek_bed_y, creek_mask)

	# Flatten key build/spawn zones gently for clean placement
	var hearth_d := Vector2(x + 9.5, z - 5.5).length()
	base_h = lerpf(base_h, 0.90, (1.0 - smoothstep(2.2, 4.4, hearth_d)))

	var cottage_d := Vector2(x - 10.5, z + 1.5).length()
	base_h = lerpf(base_h, 1.25, (1.0 - smoothstep(3.0, 5.5, cottage_d)))

	return base_h

func get_normal_at(x: float, z: float) -> Vector3:
	var eps := 0.22
	var hL := get_height_at(x - eps, z)
	var hR := get_height_at(x + eps, z)
	var hD := get_height_at(x, z - eps)
	var hU := get_height_at(x, z + eps)
	return Vector3(hL - hR, 2.0 * eps, hD - hU).normalized()

func is_in_shallow_creek(pos: Vector3) -> bool:
	var cx := get_creek_center_x(pos.z)
	return absf(pos.x - cx) < 2.25 and pos.z > -11.0 and pos.z < 14.5 and get_height_at(pos.x, pos.z) < 0.02

func is_on_trail(pos: Vector3) -> bool:
	if splat_image == null:
		return false
	var px := clampi(int(((pos.x + HALF_SIZE) / ISLAND_SIZE) * float(SPLAT_RES)), 0, SPLAT_RES - 1)
	var py := clampi(int(((pos.z + HALF_SIZE) / ISLAND_SIZE) * float(SPLAT_RES)), 0, SPLAT_RES - 1)
	return splat_image.get_pixel(px, py).r > 0.35

func _build_terrain_mesh_and_colliders() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)

	var step := ISLAND_SIZE / float(GRID_RES)
	var verts: Array[Vector3] = []
	verts.resize((GRID_RES + 1) * (GRID_RES + 1))

	for iz in range(GRID_RES + 1):
		var z := -HALF_SIZE + float(iz) * step
		for ix in range(GRID_RES + 1):
			var x := -HALF_SIZE + float(ix) * step
			verts[iz * (GRID_RES + 1) + ix] = Vector3(x, get_height_at(x, z), z)

	var walkable_faces := PackedVector3Array()
	var water_faces := PackedVector3Array()
	var impassable_faces := PackedVector3Array()

	for iz in range(GRID_RES):
		for ix in range(GRID_RES):
			var i00 := iz * (GRID_RES + 1) + ix
			var i10 := i00 + 1
			var i01 := i00 + (GRID_RES + 1)
			var i11 := i01 + 1

			var v00 := verts[i00]
			var v10 := verts[i10]
			var v01 := verts[i01]
			var v11 := verts[i11]

			var tris := [[v00, v10, v11], [v00, v11, v01]]
			for tri in tris:
				var a: Vector3 = tri[0]
				var b: Vector3 = tri[1]
				var c: Vector3 = tri[2]
				for v in [a, b, c]:
					var uv := Vector2((v.x + HALF_SIZE) / ISLAND_SIZE, (v.z + HALF_SIZE) / ISLAND_SIZE)
					var ao := clampf(0.84 + v.y * 0.08, 0.78, 1.0)
					st.set_uv(uv)
					st.set_color(Color(ao, ao, ao, 1.0))
					st.add_vertex(v)

				var center := (a + b + c) / 3.0
				var nrm := (b - a).cross(c - a).normalized()
				var slope_deg := rad_to_deg(acos(clampf(absf(nrm.y), 0.0, 1.0)))
				var radial := Vector2(center.x, center.z).length()

				if radial > 16.6 or center.y < -0.58 or slope_deg > 42.0:
					impassable_faces.append(a); impassable_faces.append(b); impassable_faces.append(c)
				elif center.y <= 0.02:
					water_faces.append(a); water_faces.append(b); water_faces.append(c)
				else:
					walkable_faces.append(a); walkable_faces.append(b); walkable_faces.append(c)

	st.generate_normals()
	var terrain_mi := MeshInstance3D.new()
	terrain_mi.name = "TerrainMesh"
	terrain_mi.mesh = st.commit()
	terrain_mi.material_override = terrain_material
	add_child(terrain_mi)

	# Layer 1: terrain_walkable
	_add_trimesh_body("TerrainWalkableBody", walkable_faces, 1 << 0)
	# Layer 2: water_shallow
	_add_trimesh_body("WaterShallowBody", water_faces, 1 << 1)
	# Layer 3: impassable
	_add_trimesh_body("TerrainImpassableBody", impassable_faces, 1 << 2)

func _add_trimesh_body(body_name: String, faces: PackedVector3Array, layer_bits: int) -> void:
	if faces.is_empty():
		return
	var sb := StaticBody3D.new()
	sb.name = body_name
	sb.collision_layer = layer_bits
	sb.collision_mask = 0
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	var cshape := CollisionShape3D.new()
	cshape.shape = shape
	sb.add_child(cshape)
	add_child(sb)

func _build_water_plane() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(90.0, 90.0)
	plane.subdivide_width = 64
	plane.subdivide_depth = 64
	var mi := MeshInstance3D.new()
	mi.name = "WaterPlane"
	mi.mesh = plane
	mi.material_override = load("res://assets/materials/water_diorama.tres")
	mi.position = Vector3(0.0, WATER_LEVEL, 0.0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func _build_grass_multimesh() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 202611
	_grass_base_transforms.clear()
	_grass_positions.clear()

	for _i in range(720):
		var x := rng.randf_range(-15.5, 15.5)
		var z := rng.randf_range(-13.5, 14.5)
		if Vector2(x, z).length() > 15.2:
			continue
		var y := get_height_at(x, z)
		if y < 0.25:
			continue
		var nrm := get_normal_at(x, z)
		if nrm.y < 0.88:
			continue
		# Skip right inside cottage footprint
		if Vector2(x - 10.5, z + 1.5).length() < 3.0:
			continue
		var sc := rng.randf_range(0.82, 1.32)
		var basis := Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc, sc))
		var xf := Transform3D(basis, Vector3(x, y - 0.02, z))
		_grass_base_transforms.append(xf)
		_grass_positions.append(Vector3(x, y, z))

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = DioramaMeshBuilder.build_grass_tuft_mesh()
	mm.instance_count = _grass_base_transforms.size()
	for i in range(_grass_base_transforms.size()):
		mm.set_instance_transform(i, _grass_base_transforms[i])

	grass_multimesh = MultiMeshInstance3D.new()
	grass_multimesh.name = "GrassTufts"
	grass_multimesh.multimesh = mm
	grass_multimesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(grass_multimesh)

func _populate_island_props() -> void:
	placed_structures_root = Node3D.new()
	placed_structures_root.name = "PlacedStructures"
	add_child(placed_structures_root)

	pebbles_root = Node3D.new()
	pebbles_root.name = "TrailPebbles"
	add_child(pebbles_root)

	# 7 clumpy beveled pine placeholders
	var pine_spots := [
		Vector3(-13.2, 0.0, 2.5),
		Vector3(-11.8, 0.0, -4.8),
		Vector3(-6.2, 0.0, -5.6),
		Vector3(-12.4, 0.0, 9.2),
		Vector3(6.8, 0.0, -6.2),
		Vector3(13.8, 0.0, 4.6),
		Vector3(12.2, 0.0, -6.8),
	]
	for i in range(pine_spots.size()):
		var p: Vector3 = pine_spots[i]
		p.y = get_height_at(p.x, p.z)
		var tree := Node3D.new()
		tree.name = "Pine_%02d" % (i + 1)
		tree.position = p
		tree.rotation.y = float(i) * 1.15
		var meshes := DioramaMeshBuilder.build_pine_tree_meshes(0.88 + (i % 3) * 0.14, 40 + i * 13)
		var trunk_mi := MeshInstance3D.new()
		trunk_mi.mesh = meshes["trunk"]
		var fol_mi := MeshInstance3D.new()
		fol_mi.mesh = meshes["foliage"]
		tree.add_child(trunk_mi)
		tree.add_child(fol_mi)
		# Simple primitive trunk collider on Layer 3 impassable
		var sb := StaticBody3D.new()
		sb.collision_layer = 1 << 2
		sb.collision_mask = 0
		var cshape := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = 0.42
		cyl.height = 2.4
		cshape.shape = cyl
		cshape.position = Vector3(0.0, 1.2, 0.0)
		sb.add_child(cshape)
		tree.add_child(sb)
		add_child(tree)

	# 6 chunky beveled slate boulders
	var boulder_spots := [
		Vector3(-10.5, 0.0, -7.8),
		Vector3(-4.2, 0.0, -8.5),
		Vector3(2.8, 0.0, -8.2),
		Vector3(-5.8, 0.0, 10.6),
		Vector3(7.6, 0.0, 8.2),
		Vector3(14.0, 0.0, -2.5),
	]
	for i in range(boulder_spots.size()):
		var p: Vector3 = boulder_spots[i]
		p.y = get_height_at(p.x, p.z) - 0.15
		var st := DioramaMeshBuilder.begin_st()
		var r := Vector3(0.85 + (i % 2) * 0.35, 0.58 + (i % 3) * 0.16, 0.78 + ((i + 1) % 2) * 0.30)
		DioramaMeshBuilder.add_boulder(st, Vector3.ZERO, r, DioramaMeshBuilder.SLATE, 900 + i * 17)
		var mi := MeshInstance3D.new()
		mi.name = "Boulder_%02d" % (i + 1)
		mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
		mi.position = p
		add_child(mi)
		var sb := StaticBody3D.new()
		sb.collision_layer = 1 << 2
		sb.collision_mask = 0
		var cshape := CollisionShape3D.new()
		var sph := SphereShape3D.new()
		sph.radius = maxf(r.x, r.z) * 0.85
		cshape.shape = sph
		cshape.position = Vector3(0.0, r.y * 0.7, 0.0)
		sb.add_child(cshape)
		mi.add_child(sb)

	# Starting lit hearth at spawn (west meadow)
	starting_hearth = ShelterHearth.new()
	starting_hearth.name = "StartingHearth"
	starting_hearth.shelter_name = "Harbor Camp Hearth"
	starting_hearth.position = Vector3(-9.5, get_height_at(-9.5, 5.5), 5.5)
	starting_hearth.rotation.y = 0.35
	add_child(starting_hearth)

	# Clearable bramble patch on east bank approach to workshop cottage
	bramble_patch = BramblePatch.new()
	bramble_patch.name = "CreekBramblePatch"
	bramble_patch.bramble_id = "isle01_creek_brambles"
	bramble_patch.position = Vector3(4.5, get_height_at(4.5, 1.4), 1.4)
	add_child(bramble_patch)

	# Shuttered timber workshop cottage & Charcoal Burner NPC across the creek
	cottage = CraftspersonCottage.new()
	cottage.name = "CharcoalBurnerCottage"
	cottage.position = Vector3(10.5, get_height_at(10.5, -1.5), -1.5)
	cottage.rotation.y = -1.15
	add_child(cottage)

	# Stamp cozy natural dirt clearings around Starting Hearth & Cottage porch
	stamp_trail_point(starting_hearth.position, 2.3, false)
	stamp_trail_point(cottage.position + cottage.transform.basis * Vector3(-0.75, 0.0, 2.75), 2.1, false)
	commit_splatmap()

func stamp_trail_point(world_pos: Vector3, radius: float = 0.95, commit_now: bool = true) -> void:
	var u := (world_pos.x + HALF_SIZE) / ISLAND_SIZE
	var v := (world_pos.z + HALF_SIZE) / ISLAND_SIZE
	var cx := int(u * float(SPLAT_RES))
	var cy := int(v * float(SPLAT_RES))
	var px_rad := int(ceilf((radius / ISLAND_SIZE) * float(SPLAT_RES)))
	var r2 := float(px_rad * px_rad)

	var x0 := maxi(0, cx - px_rad)
	var x1 := mini(SPLAT_RES - 1, cx + px_rad)
	var y0 := maxi(0, cy - px_rad)
	var y1 := mini(SPLAT_RES - 1, cy + px_rad)

	for py in range(y0, y1 + 1):
		for px in range(x0, x1 + 1):
			var dx := float(px - cx)
			var dy := float(py - cy)
			var d2 := dx * dx + dy * dy
			if d2 > r2:
				continue
			var falloff := 1.0 - smoothstep(0.35, 1.0, sqrt(d2) / maxf(1.0, float(px_rad)))
			var cur := splat_image.get_pixel(px, py)
			var nr := maxf(cur.r, falloff)
			var ng := maxf(cur.g, clampf(falloff * 1.25, 0.0, 1.0))
			splat_image.set_pixel(px, py, Color(nr, ng, 0.0, 1.0))

	if commit_now:
		commit_splatmap()

func stamp_trail_spline(points: Array[Vector3], scatter_pebbles: bool = true) -> void:
	if points.size() < 2:
		return
	var curve := Curve3D.new()
	for pt in points:
		curve.add_point(pt)
	var baked := curve.get_baked_points()
	var accum := 0.0
	for i in range(baked.size()):
		stamp_trail_point(baked[i], 0.85, false)
		if scatter_pebbles and i > 0:
			accum += baked[i].distance_to(baked[i - 1])
			if accum >= 1.65:
				accum = 0.0
				_spawn_trail_pebble(baked[i])
	commit_splatmap()

func _spawn_trail_pebble(pos: Vector3) -> void:
	var offset := Vector3(randf_range(-0.45, 0.45), 0.0, randf_range(-0.45, 0.45))
	var p := pos + offset
	p.y = get_height_at(p.x, p.z) - 0.03
	var st := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_boulder(st, Vector3.ZERO, Vector3(0.14, 0.07, 0.11), DioramaMeshBuilder.LIMESTONE, int(absf(p.x * 100.0 + p.z * 37.0)))
	var mi := MeshInstance3D.new()
	mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	mi.position = p
	mi.rotation.y = randf() * TAU
	pebbles_root.add_child(mi)

func commit_splatmap() -> void:
	splat_texture.update(splat_image)
	_refresh_grass_suppression()

func _refresh_grass_suppression() -> void:
	if grass_multimesh == null or grass_multimesh.multimesh == null:
		return
	var mm := grass_multimesh.multimesh
	var zero_xf := Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO)
	for i in range(_grass_positions.size()):
		var p := _grass_positions[i]
		var px := clampi(int(((p.x + HALF_SIZE) / ISLAND_SIZE) * float(SPLAT_RES)), 0, SPLAT_RES - 1)
		var py := clampi(int(((p.z + HALF_SIZE) / ISLAND_SIZE) * float(SPLAT_RES)), 0, SPLAT_RES - 1)
		var g := splat_image.get_pixel(px, py).g
		if g > 0.32:
			mm.set_instance_transform(i, zero_xf)
		else:
			mm.set_instance_transform(i, _grass_base_transforms[i])

func set_wetness(val: float) -> void:
	if terrain_material != null:
		terrain_material.set_shader_parameter("wetness", clampf(val, 0.0, 1.0))
