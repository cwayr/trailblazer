class_name RangerController
extends CharacterBody3D

signal warmth_changed(warmth: float, is_chilled: bool)
signal shelter_state_changed(in_shelter: bool, hearth: ShelterHearth)
signal interact_prompt_changed(prompt: String)
signal interact_triggered(interact_type: String, target: Node)
signal whistled(origin: Vector3)
signal warm_retreat_triggered(respawn_pos: Vector3)

const BASE_SPEED := 4.4
const CHILLED_SPEED_MULT := 0.75
const WATER_SPEED_MULT := 0.72
const GRAVITY := 18.0
const MAX_WARMTH := 100.0
const CHILLED_THRESHOLD := 40.0
const SHELTER_RECOVERY_RATE := 18.0

var warmth: float = MAX_WARMTH
var is_chilled: bool = false
var in_shelter: bool = false
var input_locked: bool = false
var is_retreating: bool = false

var _shelter_hearths: Array[ShelterHearth] = []
var last_lit_hearth: ShelterHearth
var _nearby_interactables: Array[Area3D] = []
var _current_interactable: Area3D

var camera_rig: DioramaCamera
var island_terrain: IslandTerrain
var weather_drain_rate: float = 0.0

var _visual_root: Node3D
var _hip_lantern: FlickerLight
var _shelter_detector: Area3D
var _interact_detector: Area3D
var _walk_phase: float = 0.0
var _step_timer: float = 0.0
var _swing_timer: float = 0.0

func _ready() -> void:
	collision_layer = 1 << 3 # Layer 4: actors
	collision_mask = (1 << 0) | (1 << 1) | (1 << 2) # Layers 1, 2, 3
	floor_max_angle = deg_to_rad(42.0)

	_build_collider_and_detectors()
	var glb := CharacterClipDriver.attach_to_body(self, "res://scenes/characters/char_ranger.tscn")
	if glb != null:
		_visual_root = glb
		var hip := glb.get_node_or_null("HipLight") as FlickerLight
		if hip != null:
			_hip_lantern = hip
	else:
		_build_ranger_mesh()

func _build_collider_and_detectors() -> void:
	var cshape := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.34
	cap.height = 1.45
	cshape.shape = cap
	cshape.position = Vector3(0.0, 0.725, 0.0)
	add_child(cshape)

	# Detector for Layer 6 shelter_zones
	_shelter_detector = Area3D.new()
	_shelter_detector.collision_layer = 0
	_shelter_detector.collision_mask = 1 << 5 # Layer 6: shelter_zones
	var sshape := CollisionShape3D.new()
	var ssph := SphereShape3D.new()
	ssph.radius = 0.55
	sshape.shape = ssph
	sshape.position = Vector3(0.0, 0.75, 0.0)
	_shelter_detector.add_child(sshape)
	_shelter_detector.area_entered.connect(_on_shelter_entered)
	_shelter_detector.area_exited.connect(_on_shelter_exited)
	add_child(_shelter_detector)

	# Detector for Layer 5 interactables
	_interact_detector = Area3D.new()
	_interact_detector.collision_layer = 0
	_interact_detector.collision_mask = 1 << 4 # Layer 5: interactables
	var ishape := CollisionShape3D.new()
	var isph := SphereShape3D.new()
	isph.radius = 1.35
	ishape.shape = isph
	ishape.position = Vector3(0.0, 0.75, 0.0)
	_interact_detector.add_child(ishape)
	_interact_detector.area_entered.connect(_on_interactable_entered)
	_interact_detector.area_exited.connect(_on_interactable_exited)
	add_child(_interact_detector)

func _build_ranger_mesh() -> void:
	# Chunky 1.5m tall ranger (~4 heads tall): boots, oversized cloak/hood, pack, hip iron lantern
	_visual_root = Node3D.new()
	add_child(_visual_root)

	var st := DioramaMeshBuilder.begin_st()
	# Sturdy boots
	DioramaMeshBuilder.add_beveled_box(st, Vector3(-0.15, 0.16, 0.0), Vector3(0.19, 0.32, 0.25), 0.03, DioramaMeshBuilder.DARK_TIMBER)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.15, 0.16, 0.0), Vector3(0.19, 0.32, 0.25), 0.03, DioramaMeshBuilder.DARK_TIMBER)
	# Oversized cozy cloak torso (oiled linen & terracotta trim)
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 0.68, 0.0), 0.36, 0.26, 0.76, 8, 0.04, DioramaMeshBuilder.OILED_LINEN)
	# Shoulder mantle
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 0.96, 0.0), 0.34, 0.22, 0.22, 8, 0.035, DioramaMeshBuilder.TERRACOTTA)
	# Head + hood
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 1.24, 0.02), 0.19, 0.18, 0.30, 8, 0.04, DioramaMeshBuilder.PARCHMENT)
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 1.32, -0.05), 0.24, 0.20, 0.32, 8, 0.04, DioramaMeshBuilder.TERRACOTTA)
	# Chunky expedition backpack on back (-Z is forward, +Z is back)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.80, 0.30), Vector3(0.42, 0.48, 0.26), 0.04, DioramaMeshBuilder.ASH_WOOD)
	# Rolled linen bedroll atop pack
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 1.08, 0.30), 0.11, 0.11, 0.46, 7, 0.025, DioramaMeshBuilder.OILED_LINEN, 0.85, Vector3(0.0, 0.0, PI * 0.5))

	var body_mi := MeshInstance3D.new()
	body_mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	_visual_root.add_child(body_mi)

	# Hip wrought-iron lantern
	var lst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_cylinder(lst, Vector3(0.32, 0.62, -0.10), 0.07, 0.07, 0.18, 6, 0.02, DioramaMeshBuilder.WROUGHT_IRON)
	var lmi := MeshInstance3D.new()
	lmi.mesh = DioramaMeshBuilder.commit_st(lst, DioramaMeshBuilder.mat_iron())
	_visual_root.add_child(lmi)

	var flst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_cylinder(flst, Vector3(0.32, 0.62, -0.10), 0.045, 0.045, 0.11, 6, 0.015, DioramaMeshBuilder.FLAME, 1.0)
	var flmi := MeshInstance3D.new()
	flmi.mesh = DioramaMeshBuilder.commit_st(flst, DioramaMeshBuilder.mat_flame())
	_visual_root.add_child(flmi)

	_hip_lantern = FlickerLight.new()
	_hip_lantern.base_energy = 1.15
	_hip_lantern.omni_range = 5.0
	_hip_lantern.position = Vector3(0.32, 0.65, -0.12)
	_visual_root.add_child(_hip_lantern)

func _unhandled_input(event: InputEvent) -> void:
	if input_locked or is_retreating:
		return
	if event.is_action_pressed("interact") and _current_interactable != null:
		var itype: String = str(_current_interactable.get_meta("interact_type", ""))
		var target_node: Node = _current_interactable.get_meta("interact_target", null)
		if itype == "bramble":
			_swing_timer = 0.25
		interact_triggered.emit(itype, target_node)
	elif event.is_action_pressed("whistle_dog"):
		AudioSynth.play_one_shot(self, AudioSynth.get_whistle(), "SFX_Foley", -3.0)
		whistled.emit(global_position)

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= GRAVITY * delta

	var move_dir := Vector3.ZERO
	if not input_locked and not is_retreating:
		var ix := Input.get_axis("move_left", "move_right")
		var iz := Input.get_axis("move_forward", "move_back")
		if camera_rig != null:
			move_dir = (camera_rig.get_flat_right() * ix - camera_rig.get_flat_forward() * iz)
		else:
			move_dir = Vector3(ix, 0.0, iz)
		if move_dir.length() > 0.05:
			move_dir = move_dir.normalized()

	# Only count as wading in shallow water when actually down in the creek (not on dry stepping stones!)
	var in_water := global_position.y < 0.03 and island_terrain != null and island_terrain.is_in_shallow_creek(global_position)
	var speed := BASE_SPEED
	if is_chilled:
		speed *= CHILLED_SPEED_MULT
	if in_water:
		speed *= WATER_SPEED_MULT

	var target_vel := move_dir * speed
	velocity.x = lerpf(velocity.x, target_vel.x, 1.0 - exp(-12.0 * delta))
	velocity.z = lerpf(velocity.z, target_vel.z, 1.0 - exp(-12.0 * delta))
	move_and_slide()

	# Facing stays on the visual root. Authored clips own bob and lean;
	# the procedural stand-in still uses the old sway when no glTF is attached.
	var horiz_vel := Vector2(velocity.x, velocity.z)
	var authored := _visual_uses_clips()
	if horiz_vel.length() > 0.25:
		var target_yaw := atan2(-velocity.x, -velocity.z)
		_visual_root.rotation.y = lerp_angle(_visual_root.rotation.y, target_yaw, 1.0 - exp(-11.0 * delta))
		if not authored:
			_walk_phase += delta * (8.5 if not is_chilled else 6.8)
			_visual_root.position.y = absf(sin(_walk_phase)) * 0.09
			_visual_root.rotation.z = sin(_walk_phase) * (0.06 if not is_chilled else 0.10)
		_step_timer -= delta
		if _step_timer <= 0.0:
			_step_timer = 0.36 if not is_chilled else 0.46
			var kind := "water" if in_water else ("gravel" if (island_terrain != null and island_terrain.is_on_trail(global_position)) else "grass")
			AudioSynth.play_one_shot(self, AudioSynth.get_footstep(kind), "SFX_Foley", -9.0, randf_range(0.92, 1.08))
	elif not authored:
		_visual_root.position.y = lerpf(_visual_root.position.y, 0.0, 10.0 * delta)
		var shiver := sin(Time.get_ticks_msec() * 0.045) * 0.03 if is_chilled else 0.0
		_visual_root.rotation.z = lerpf(_visual_root.rotation.z, shiver, 10.0 * delta)

	if not authored:
		if _swing_timer > 0.0:
			_swing_timer = maxf(0.0, _swing_timer - delta)
			_visual_root.rotation.x = sin((_swing_timer / 0.25) * PI) * 0.28
		else:
			_visual_root.rotation.x = lerpf(_visual_root.rotation.x, 0.0, 12.0 * delta)
	elif _swing_timer > 0.0:
		_swing_timer = maxf(0.0, _swing_timer - delta)

	_update_warmth(delta)
	_refresh_nearest_interactable()

func _update_warmth(delta: float) -> void:
	if is_retreating:
		return
	var prev_warmth := warmth
	if in_shelter:
		warmth = minf(MAX_WARMTH, warmth + SHELTER_RECOVERY_RATE * delta)
	else:
		warmth = maxf(0.0, warmth + weather_drain_rate * delta)

	is_chilled = warmth < CHILLED_THRESHOLD
	if _hip_lantern != null:
		_hip_lantern.set_dim_multiplier(0.45 if is_chilled else 1.0)

	if absf(warmth - prev_warmth) > 0.01:
		warmth_changed.emit(warmth, is_chilled)

	if warmth <= 0.0 and not is_retreating:
		is_retreating = true
		var respawn := Vector3(-7.5, 1.2, 6.2)
		if last_lit_hearth != null and is_instance_valid(last_lit_hearth):
			respawn = last_lit_hearth.get_respawn_position()
		warm_retreat_triggered.emit(respawn)

func _visual_uses_clips() -> bool:
	return _visual_root != null and bool(_visual_root.get("drives_authored_clips"))


func complete_warm_retreat(respawn_pos: Vector3) -> void:
	global_position = respawn_pos
	velocity = Vector3.ZERO
	warmth = MAX_WARMTH
	is_chilled = false
	is_retreating = false
	warmth_changed.emit(warmth, is_chilled)

func _on_shelter_entered(area: Area3D) -> void:
	var hearth: ShelterHearth = area.get_meta("shelter_hearth", null)
	if hearth != null and not _shelter_hearths.has(hearth):
		_shelter_hearths.append(hearth)
		last_lit_hearth = hearth
	var was_in := in_shelter
	in_shelter = not _shelter_hearths.is_empty()
	if in_shelter and not was_in:
		shelter_state_changed.emit(true, last_lit_hearth)

func _on_shelter_exited(area: Area3D) -> void:
	var hearth: ShelterHearth = area.get_meta("shelter_hearth", null)
	if hearth != null:
		_shelter_hearths.erase(hearth)
	var was_in := in_shelter
	in_shelter = not _shelter_hearths.is_empty()
	if was_in and not in_shelter:
		shelter_state_changed.emit(false, null)

func _on_interactable_entered(area: Area3D) -> void:
	if not _nearby_interactables.has(area):
		_nearby_interactables.append(area)
	_refresh_nearest_interactable()

func _on_interactable_exited(area: Area3D) -> void:
	_nearby_interactables.erase(area)
	_refresh_nearest_interactable()

func _refresh_nearest_interactable() -> void:
	var best: Area3D = null
	var best_d := INF
	for a in _nearby_interactables:
		if not is_instance_valid(a) or a.collision_layer == 0:
			continue
		var d := global_position.distance_squared_to(a.global_position)
		if d < best_d:
			best_d = d
			best = a
	if best != _current_interactable:
		_current_interactable = best
		if best != null:
			interact_prompt_changed.emit(str(best.get_meta("interact_prompt", "Interact")))
		else:
			interact_prompt_changed.emit("")
