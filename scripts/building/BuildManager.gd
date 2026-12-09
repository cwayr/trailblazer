class_name BuildManager
extends Node3D

signal build_mode_changed(active: bool)
signal tool_changed(tool_data: BuildableData, index: int)
signal pack_charges_changed(current: int, maximum: int)
signal structure_placed(entry: Dictionary)
signal trail_spline_committed(points: Array[Vector3])

const MAX_PACK_CHARGES := 3

var pack_charges: int = MAX_PACK_CHARGES
var is_build_mode: bool = false
var build_blocked: bool = false
var tools: Array[BuildableData] = []
var current_tool_index: int = 0
var _rmb_down_pos: Vector2 = Vector2.ZERO
var _rmb_tracking: bool = false

var camera_rig: DioramaCamera
var island_terrain: IslandTerrain
var ranger: RangerController

var _ghost_root: Node3D
var _ghost_mesh_inst: MeshInstance3D
var _ghost_material: ShaderMaterial
var _ghost_rot_y: float = 0.0
var _ghost_valid: bool = false
var _ghost_world_pos: Vector3 = Vector3.ZERO

var _is_dragging_trail: bool = false
var _active_trail_points: Array[Vector3] = []
var _active_path_node: Path3D

func _ready() -> void:
	_init_tools()
	_init_ghost()

func _init_tools() -> void:
	var t0 := BuildableData.new()
	t0.id = "footpath_spline"
	t0.display_name = "Footpath Spline"
	t0.pack_cost = 0
	t0.placement_mode = BuildableData.PlacementMode.SPLINE
	t0.description = "Drag to carve dirt footpath & clear grass (Free)"

	var t1 := BuildableData.new()
	t1.id = "stepping_stones"
	t1.display_name = "Stepping Stones"
	t1.pack_cost = 1
	t1.placement_mode = BuildableData.PlacementMode.WATER_SHALLOW
	t1.description = "Place in shallow creek for dry crossing (1 Charge)"

	var t2 := BuildableData.new()
	t2.id = "iron_lantern"
	t2.display_name = "Iron Trail Lantern"
	t2.pack_cost = 1
	t2.placement_mode = BuildableData.PlacementMode.GROUND_SLOPE
	t2.max_slope_deg = 20.0
	t2.description = "Warm amber trail beacon, slope <= 20° (1 Charge)"

	var t3 := BuildableData.new()
	t3.id = "timber_leanto"
	t3.display_name = "Timber Lean-To Shelter"
	t3.pack_cost = 2
	t3.placement_mode = BuildableData.PlacementMode.FLAT_CLEARING
	t3.max_slope_deg = 15.0
	t3.clearing_radius = 1.5
	t3.description = "Flat 3m×3m warm shelter & pack refill (2 Charges)"

	tools = [t0, t1, t2, t3]

func _init_ghost() -> void:
	_ghost_material = DioramaMeshBuilder.mat_ghost().duplicate()
	_ghost_root = Node3D.new()
	_ghost_root.name = "BuildGhost"
	_ghost_root.visible = false
	_ghost_mesh_inst = MeshInstance3D.new()
	_ghost_mesh_inst.material_override = _ghost_material
	_ghost_mesh_inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ghost_root.add_child(_ghost_mesh_inst)
	add_child(_ghost_root)
	_refresh_ghost_mesh()

func get_current_tool() -> BuildableData:
	return tools[current_tool_index]

func refill_pack_charges(play_chime: bool = true) -> void:
	if pack_charges < MAX_PACK_CHARGES:
		pack_charges = MAX_PACK_CHARGES
		pack_charges_changed.emit(pack_charges, MAX_PACK_CHARGES)
		if play_chime:
			AudioSynth.play_one_shot(self, AudioSynth.get_warm_chime(), "SFX_Foley", -4.0)

func toggle_build_mode() -> void:
	set_build_mode(not is_build_mode)

func set_build_mode(enabled: bool) -> void:
	if is_build_mode == enabled:
		return
	is_build_mode = enabled
	_is_dragging_trail = false
	_active_trail_points.clear()
	_ghost_root.visible = enabled
	if camera_rig != null:
		camera_rig.set_build_mode(enabled)
	if ranger != null:
		ranger.input_locked = enabled
	build_mode_changed.emit(enabled)
	if enabled:
		_refresh_ghost_mesh()
		tool_changed.emit(get_current_tool(), current_tool_index)

func _cycle_tool(delta_idx: int) -> void:
	current_tool_index = (current_tool_index + delta_idx + tools.size()) % tools.size()
	_is_dragging_trail = false
	_active_trail_points.clear()
	_refresh_ghost_mesh()
	tool_changed.emit(get_current_tool(), current_tool_index)

func _refresh_ghost_mesh() -> void:
	var tool := get_current_tool()
	match tool.id:
		"footpath_spline":
			var st := DioramaMeshBuilder.begin_st()
			DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 0.08, 0.0), 0.78, 0.72, 0.14, 12, 0.03, DioramaMeshBuilder.PARCHMENT)
			_ghost_mesh_inst.mesh = DioramaMeshBuilder.commit_st(st)
		"stepping_stones":
			_ghost_mesh_inst.mesh = DioramaMeshBuilder.build_stepping_stones_mesh()
		"iron_lantern":
			_ghost_mesh_inst.mesh = DioramaMeshBuilder.build_iron_lantern_mesh()
		"timber_leanto":
			_ghost_mesh_inst.mesh = DioramaMeshBuilder.build_leanto_mesh()

func _unhandled_input(event: InputEvent) -> void:
	if build_blocked:
		return
	if event.is_action_pressed("toggle_build_mode"):
		toggle_build_mode()
		get_viewport().set_input_as_handled()
		return

	if not is_build_mode:
		return

	if event.is_action_pressed("tool_cycle_next"):
		_cycle_tool(1)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("tool_cycle_prev"):
		_cycle_tool(-1)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("build_rotate_left"):
		_ghost_rot_y += PI * 0.25
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("build_rotate_right"):
		_ghost_rot_y -= PI * 0.25
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("build_cancel"):
		if event is InputEventKey:
			set_build_mode(false)
			get_viewport().set_input_as_handled()
		elif event is InputEventMouseButton:
			_rmb_down_pos = (event as InputEventMouseButton).position
			_rmb_tracking = true
	elif event.is_action_released("build_cancel") and event is InputEventMouseButton and _rmb_tracking:
		_rmb_tracking = false
		if (event as InputEventMouseButton).position.distance_to(_rmb_down_pos) < 6.0:
			set_build_mode(false)
			get_viewport().set_input_as_handled()
	elif event.is_action_pressed("build_confirm"):
		_on_confirm_pressed()
		get_viewport().set_input_as_handled()
	elif event.is_action_released("build_confirm"):
		if _is_dragging_trail:
			_finish_trail_drag()
			get_viewport().set_input_as_handled()

func _process(_delta: float) -> void:
	if not is_build_mode or camera_rig == null or island_terrain == null:
		return
	_update_ghost_placement()
	if _is_dragging_trail and _ghost_valid:
		_append_trail_point(_ghost_world_pos)

func _raycast_cursor(mask: int) -> Dictionary:
	var vp := get_viewport()
	var mpos := vp.get_mouse_position()
	var origin := camera_rig.camera.project_ray_origin(mpos)
	var dir := camera_rig.camera.project_ray_normal(mpos)
	var query := PhysicsRayQueryParameters3D.create(origin, origin + dir * 95.0, mask)
	return get_world_3d().direct_space_state.intersect_ray(query)

func _update_ghost_placement() -> void:
	var tool := get_current_tool()
	var mask := (1 << 0) | (1 << 1) | (1 << 2)
	var hit := _raycast_cursor(mask)
	if hit.is_empty():
		_ghost_valid = false
		_ghost_root.visible = false
		return

	_ghost_root.visible = true
	var pos: Vector3 = hit["position"]
	var nrm: Vector3 = hit["normal"]
	var collider: Object = hit["collider"]
	var col_layer: int = collider.collision_layer if collider is CollisionObject3D else 0
	var slope_deg := rad_to_deg(acos(clampf(nrm.dot(Vector3.UP), -1.0, 1.0)))

	_ghost_world_pos = pos
	_ghost_root.global_position = pos
	_ghost_root.rotation.y = _ghost_rot_y

	var has_charges := pack_charges >= tool.pack_cost
	var valid := false

	match tool.placement_mode:
		BuildableData.PlacementMode.SPLINE:
			valid = (col_layer & (1 << 0)) != 0 and slope_deg <= 32.0
		BuildableData.PlacementMode.WATER_SHALLOW:
			valid = has_charges and (col_layer & (1 << 1)) != 0
			_ghost_root.global_position.y = IslandTerrain.WATER_LEVEL - 0.14
			_ghost_world_pos = _ghost_root.global_position
		BuildableData.PlacementMode.GROUND_SLOPE:
			valid = has_charges and (col_layer & (1 << 0)) != 0 and slope_deg <= tool.max_slope_deg
		BuildableData.PlacementMode.FLAT_CLEARING:
			valid = has_charges and (col_layer & (1 << 0)) != 0 and slope_deg <= tool.max_slope_deg and _is_flat_clearing(pos, tool.clearing_radius, tool.max_slope_deg)

	_ghost_valid = valid
	_ghost_material.set_shader_parameter("is_valid", valid)

func _is_flat_clearing(center: Vector3, radius: float, max_slope: float) -> bool:
	var space := get_world_3d().direct_space_state
	var offsets := [
		Vector3(-radius, 0.0, -radius),
		Vector3(radius, 0.0, -radius),
		Vector3(-radius, 0.0, radius),
		Vector3(radius, 0.0, radius),
	]
	for off in offsets:
		var p: Vector3 = center + off
		var q := PhysicsRayQueryParameters3D.create(p + Vector3(0.0, 4.0, 0.0), p + Vector3(0.0, -4.0, 0.0), (1 << 0) | (1 << 1) | (1 << 2))
		var h := space.intersect_ray(q)
		if h.is_empty():
			return false
		var col: Object = h["collider"]
		if not (col is CollisionObject3D) or ((col.collision_layer & (1 << 0)) == 0):
			return false
		if absf(h["position"].y - center.y) > 0.42:
			return false
		var s := rad_to_deg(acos(clampf(h["normal"].dot(Vector3.UP), -1.0, 1.0)))
		if s > max_slope:
			return false
	# Ensure no impassable boulder/tree/cottage overlaps the 3m x 3m footprint
	var sq := PhysicsShapeQueryParameters3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(radius * 1.9, 1.8, radius * 1.9)
	sq.shape = box
	sq.transform = Transform3D(Basis(Vector3.UP, _ghost_rot_y), center + Vector3(0.0, 1.1, 0.0))
	sq.collision_mask = 1 << 2 # Layer 3: impassable
	var hits := space.intersect_shape(sq, 1)
	return hits.is_empty()

func _on_confirm_pressed() -> void:
	if not _ghost_valid:
		return
	var tool := get_current_tool()
	if tool.placement_mode == BuildableData.PlacementMode.SPLINE:
		_is_dragging_trail = true
		_active_trail_points.clear()
		_active_path_node = Path3D.new()
		_active_path_node.curve = Curve3D.new()
		island_terrain.add_child(_active_path_node)
		_append_trail_point(_ghost_world_pos)
		return

	if pack_charges < tool.pack_cost:
		return
	pack_charges -= tool.pack_cost
	pack_charges_changed.emit(pack_charges, MAX_PACK_CHARGES)

	var entry := {
		"type": tool.id,
		"pos": [_ghost_world_pos.x, _ghost_world_pos.y, _ghost_world_pos.z],
		"rot_y": _ghost_rot_y,
		"is_lit": true,
	}
	spawn_structure(entry, true)
	structure_placed.emit(entry)

func _append_trail_point(world_pos: Vector3) -> void:
	if not _active_trail_points.is_empty() and _active_trail_points[-1].distance_to(world_pos) < 0.45:
		return
	_active_trail_points.append(world_pos)
	if _active_path_node != null:
		_active_path_node.curve.add_point(world_pos)
	island_terrain.stamp_trail_point(world_pos, 0.85, true)

func _finish_trail_drag() -> void:
	_is_dragging_trail = false
	if _active_trail_points.size() >= 2:
		island_terrain.stamp_trail_spline(_active_trail_points, true)
		AudioSynth.play_one_shot(self, AudioSynth.get_footstep("gravel"), "SFX_Foley", -4.0)
		trail_spline_committed.emit(_active_trail_points.duplicate())
	if _active_path_node != null:
		_active_path_node.queue_free()
		_active_path_node = null
	_active_trail_points.clear()

func spawn_structure(entry: Dictionary, with_juice: bool = true) -> Node3D:
	var stype: String = str(entry.get("type", ""))
	var pos_arr: Array = entry.get("pos", [0.0, 0.0, 0.0])
	var pos := Vector3(float(pos_arr[0]), float(pos_arr[1]), float(pos_arr[2]))
	var rot_y: float = float(entry.get("rot_y", 0.0))
	var node: Node3D = null

	match stype:
		"stepping_stones":
			node = _create_stepping_stones(pos, rot_y)
			if with_juice:
				AudioSynth.play_one_shot(self, AudioSynth.get_wood_clunk(), "SFX_Foley", -3.0, 0.82)
		"iron_lantern":
			node = _create_iron_lantern(pos, rot_y)
			if with_juice:
				AudioSynth.play_one_shot(self, AudioSynth.get_iron_tink(), "SFX_Foley", -3.0)
		"timber_leanto":
			node = _create_leanto_shelter(pos, rot_y)
			if with_juice:
				AudioSynth.play_one_shot(self, AudioSynth.get_wood_clunk(), "SFX_Foley", -2.0, 0.72)

	if node != null:
		island_terrain.placed_structures_root.add_child(node)
		if with_juice:
			DioramaMeshBuilder.play_pop_in(node)
			DioramaMeshBuilder.spawn_dust_puff(island_terrain, pos, DioramaMeshBuilder.LIMESTONE)
	return node

func _create_stepping_stones(pos: Vector3, rot_y: float) -> Node3D:
	var root := Node3D.new()
	root.name = "SteppingStones"
	root.position = pos
	root.rotation.y = rot_y

	var mi := MeshInstance3D.new()
	mi.mesh = DioramaMeshBuilder.build_stepping_stones_mesh()
	root.add_child(mi)

	# Dry walkable Layer 1 collider atop the stones so player crosses dry!
	var sb := StaticBody3D.new()
	sb.collision_layer = 1 << 0 # Layer 1: terrain_walkable
	sb.collision_mask = 0
	var cshape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.65, 0.34, 0.92)
	cshape.shape = box
	cshape.position = Vector3(0.04, 0.14, 0.0)
	sb.add_child(cshape)
	root.add_child(sb)
	return root

func _create_iron_lantern(pos: Vector3, rot_y: float) -> Node3D:
	var root := Node3D.new()
	root.name = "IronTrailLantern"
	root.add_to_group("dog_guidance_lights")
	root.position = pos
	root.rotation.y = rot_y

	var post_mi := MeshInstance3D.new()
	post_mi.mesh = DioramaMeshBuilder.build_iron_lantern_mesh()
	root.add_child(post_mi)

	var flame_mi := MeshInstance3D.new()
	flame_mi.mesh = DioramaMeshBuilder.build_lantern_flame_mesh()
	root.add_child(flame_mi)

	var light := FlickerLight.new()
	light.base_energy = 2.4
	light.position = Vector3(0.36, 1.48, 0.0)
	root.add_child(light)

	# Subtle smoke wisp
	var smoke := GPUParticles3D.new()
	smoke.amount = 6
	smoke.lifetime = 2.2
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0.1, 1.0, 0.0)
	pm.spread = 12.0
	pm.initial_velocity_min = 0.35
	pm.initial_velocity_max = 0.65
	pm.gravity = Vector3.ZERO
	pm.scale_min = 0.08
	pm.scale_max = 0.16
	smoke.process_material = pm
	var sst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_boulder(sst, Vector3.ZERO, Vector3(0.10, 0.09, 0.10), DioramaMeshBuilder.LIMESTONE, 808)
	smoke.draw_pass_1 = DioramaMeshBuilder.commit_st(sst, DioramaMeshBuilder.mat_world())
	smoke.position = Vector3(0.36, 1.68, 0.0)
	root.add_child(smoke)

	# Simple primitive collider for the post (Layer 3 impassable)
	var sb := StaticBody3D.new()
	sb.collision_layer = 1 << 2
	sb.collision_mask = 0
	var cshape := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 0.18
	cyl.height = 1.8
	cshape.shape = cyl
	cshape.position = Vector3(0.0, 0.9, 0.0)
	sb.add_child(cshape)
	root.add_child(sb)
	return root

func _create_leanto_shelter(pos: Vector3, rot_y: float) -> Node3D:
	var hearth := ShelterHearth.new()
	hearth.name = "TimberLeanToShelter"
	hearth.shelter_name = "Timber Lean-To"
	hearth.shelter_radius = 3.2
	hearth.is_leanto = true
	hearth.position = pos
	hearth.rotation.y = rot_y

	var mi := MeshInstance3D.new()
	mi.mesh = DioramaMeshBuilder.build_leanto_mesh()
	hearth.add_child(mi)

	# Back wall collider (Layer 3 impassable) so player steps in from the open front
	var sb := StaticBody3D.new()
	sb.collision_layer = 1 << 2
	sb.collision_mask = 0
	var cshape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.7, 1.6, 0.35)
	cshape.shape = box
	cshape.position = Vector3(0.0, 0.8, 0.88)
	sb.add_child(cshape)
	hearth.add_child(sb)

	# Stamp cozy dirt patch under lean-to
	island_terrain.stamp_trail_point(pos, 1.8, true)
	return hearth
