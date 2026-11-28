class_name DogCompanion
extends CharacterBody3D

const FOLLOW_DISTANCE := 2.2
const TROT_SPEED := 5.4
const GRAVITY := 18.0

var ranger: RangerController
var island_terrain: IslandTerrain

var is_wet: bool = false
var _in_shelter: bool = false
var _creek_target: Vector3 = Vector3.ZERO
var _creek_mode_timer: float = 0.0
var _did_creek_bark: bool = false
var _shake_timer: float = 0.0
var _trot_phase: float = 0.0

var _visual_root: Node3D
var _tail_node: Node3D
var _shelter_detector: Area3D

func _ready() -> void:
	collision_layer = 1 << 3 # Layer 4: actors
	collision_mask = (1 << 0) | (1 << 1) | (1 << 2)
	floor_max_angle = deg_to_rad(42.0)

	var cshape := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.24
	cap.height = 0.62
	cshape.shape = cap
	cshape.position = Vector3(0.0, 0.31, 0.0)
	add_child(cshape)

	_shelter_detector = Area3D.new()
	_shelter_detector.collision_layer = 0
	_shelter_detector.collision_mask = 1 << 5 # Layer 6: shelter_zones
	var sshape := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 0.45
	sshape.shape = sph
	sshape.position = Vector3(0.0, 0.35, 0.0)
	_shelter_detector.add_child(sshape)
	_shelter_detector.area_entered.connect(_on_shelter_entered)
	_shelter_detector.area_exited.connect(_on_shelter_exited)
	add_child(_shelter_detector)

	var glb := CharacterClipDriver.attach_to_body(self, "res://scenes/characters/char_dog.tscn")
	if glb != null:
		_visual_root = glb
	else:
		_build_dog_mesh()

func _build_dog_mesh() -> void:
	# Chunky 0.65m high-contrast rust (#B86F58) & cream (#D9D2C0) dog
	_visual_root = Node3D.new()
	add_child(_visual_root)

	var st := DioramaMeshBuilder.begin_st()
	# 4 stocky cream paws/legs
	for sx in [-0.13, 0.13]:
		for sz in [-0.20, 0.20]:
			DioramaMeshBuilder.add_beveled_box(st, Vector3(sx, 0.14, sz), Vector3(0.11, 0.28, 0.11), 0.025, DioramaMeshBuilder.LIMESTONE)
	# Stocky rust torso
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.36, 0.0), Vector3(0.36, 0.28, 0.62), 0.04, DioramaMeshBuilder.TERRACOTTA)
	# Cream chest fluff
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.34, -0.28), Vector3(0.28, 0.22, 0.14), 0.03, DioramaMeshBuilder.LIMESTONE)
	# Expressive head + snout
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.54, -0.32), Vector3(0.26, 0.24, 0.28), 0.04, DioramaMeshBuilder.TERRACOTTA)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.49, -0.46), Vector3(0.16, 0.13, 0.16), 0.03, DioramaMeshBuilder.LIMESTONE)
	# Dark nose
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.52, -0.54), Vector3(0.08, 0.06, 0.06), 0.015, DioramaMeshBuilder.WROUGHT_IRON)
	# Floppy ears
	DioramaMeshBuilder.add_beveled_box(st, Vector3(-0.15, 0.52, -0.28), Vector3(0.08, 0.20, 0.12), 0.02, DioramaMeshBuilder.DARK_TIMBER, 0.85, Vector3(0.0, 0.0, 0.22))
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.15, 0.52, -0.28), Vector3(0.08, 0.20, 0.12), 0.02, DioramaMeshBuilder.DARK_TIMBER, 0.85, Vector3(0.0, 0.0, -0.22))

	var body_mi := MeshInstance3D.new()
	body_mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	_visual_root.add_child(body_mi)

	# Wagging cream-tipped tail
	_tail_node = Node3D.new()
	_tail_node.position = Vector3(0.0, 0.45, 0.30)
	var tst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_box(tst, Vector3(0.0, 0.10, 0.09), Vector3(0.09, 0.24, 0.09), 0.02, DioramaMeshBuilder.LIMESTONE, 0.9, Vector3(0.55, 0.0, 0.0))
	var tmi := MeshInstance3D.new()
	tmi.mesh = DioramaMeshBuilder.commit_st(tst, DioramaMeshBuilder.mat_world())
	_tail_node.add_child(tmi)
	_visual_root.add_child(_tail_node)

func set_raining(raining: bool) -> void:
	if raining and not _in_shelter:
		is_wet = true

func on_whistle(ranger_pos: Vector3) -> void:
	# Contextual whistle: if near the shallow creek, run ahead to creek & splash/bark!
	if island_terrain != null:
		var cx := island_terrain.get_creek_center_x(ranger_pos.z)
		if absf(ranger_pos.x - cx) < 7.5:
			_creek_target = Vector3(cx, island_terrain.get_height_at(cx, ranger_pos.z), clampf(ranger_pos.z, -6.5, 9.5))
			_creek_mode_timer = 4.2
			_did_creek_bark = false
			return
	# Otherwise cheerful bark & bound to ranger
	AudioSynth.play_one_shot(self, AudioSynth.get_dog_bark(), "SFX_Foley", -4.0)
	_creek_mode_timer = 0.0

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= GRAVITY * delta

	var goal_pos := global_position
	var stop_dist := FOLLOW_DISTANCE
	if _creek_mode_timer > 0.0:
		_creek_mode_timer -= delta
		goal_pos = _creek_target
		stop_dist = 0.65
		if global_position.distance_to(_creek_target) < 1.1 and not _did_creek_bark:
			_did_creek_bark = true
			is_wet = true
			AudioSynth.play_one_shot(self, AudioSynth.get_dog_bark(), "SFX_Foley", -3.0)
			AudioSynth.play_one_shot(self, AudioSynth.get_footstep("water"), "SFX_Foley", -3.0, 0.95)
			DioramaMeshBuilder.spawn_dust_puff(get_parent(), global_position, DioramaMeshBuilder.LIMESTONE)
	elif ranger != null:
		goal_pos = ranger.global_position

	var to_goal := goal_pos - global_position
	to_goal.y = 0.0
	var dist := to_goal.length()
	if dist > stop_dist and _shake_timer <= 0.0:
		var dir := to_goal.normalized()
		var spd := TROT_SPEED if dist > 4.5 else TROT_SPEED * 0.78
		velocity.x = lerpf(velocity.x, dir.x * spd, 10.0 * delta)
		velocity.z = lerpf(velocity.z, dir.z * spd, 10.0 * delta)
		var target_yaw := atan2(-dir.x, -dir.z)
		_visual_root.rotation.y = lerp_angle(_visual_root.rotation.y, target_yaw, 12.0 * delta)
		if not _visual_uses_clips():
			_trot_phase += delta * 13.0
			_visual_root.position.y = absf(sin(_trot_phase)) * 0.11
	else:
		velocity.x = lerpf(velocity.x, 0.0, 10.0 * delta)
		velocity.z = lerpf(velocity.z, 0.0, 10.0 * delta)
		if not _visual_uses_clips():
			_visual_root.position.y = lerpf(_visual_root.position.y, 0.0, 10.0 * delta)

	move_and_slide()

	if _tail_node != null:
		_tail_node.rotation.z = sin(Time.get_ticks_msec() * 0.016) * 0.45

	# Quick shake-dry bounce when entering shelter out of the rain.
	# Authored clips keep their own spine, so only the scale punch is applied.
	if _shake_timer > 0.0:
		_shake_timer = maxf(0.0, _shake_timer - delta)
		if not _visual_uses_clips():
			_visual_root.rotation.z = sin(_shake_timer * 48.0) * 0.28
		_visual_root.scale = Vector3(1.06, 0.94, 1.06)
	else:
		if not _visual_uses_clips():
			_visual_root.rotation.z = lerpf(_visual_root.rotation.z, 0.0, 12.0 * delta)
		_visual_root.scale = _visual_root.scale.lerp(Vector3.ONE, 12.0 * delta)

func _visual_uses_clips() -> bool:
	return _visual_root != null and bool(_visual_root.get("drives_authored_clips"))


func _on_shelter_entered(_area: Area3D) -> void:
	_in_shelter = true
	if is_wet:
		is_wet = false
		_shake_timer = 0.55
		DioramaMeshBuilder.spawn_dust_puff(get_parent(), global_position + Vector3(0.0, 0.35, 0.0), DioramaMeshBuilder.LIMESTONE)

func _on_shelter_exited(_area: Area3D) -> void:
	_in_shelter = false
