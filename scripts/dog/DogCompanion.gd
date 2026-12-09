class_name DogCompanion
extends CharacterBody3D

const FOLLOW_DISTANCE := 1.8
const FOLLOW_RESUME_DISTANCE := 2.1
const FOLLOW_SPEED := 1.22
const CATCH_UP_SPEED := 1.53
const CATCH_UP_START_DISTANCE := 3.0
const SCOUT_TROT_SPEED := 1.05
const FOLLOW_DISTANCE_GAIN := 0.8
const SIT_DELAY := 0.8
const GUIDE_RADIUS := 25.0
const SNIFF_SPEED := 0.50
const SCOUT_STOP_DISTANCE := 0.55
const ALERT_DURATION := 1.5
const GRAVITY := 18.0

var ranger: RangerController
var island_terrain: IslandTerrain
var weather_manager: WeatherManager

var is_wet: bool = false
var _in_shelter: bool = false
var _following := false
var _scout_target: Vector3
var _scout_time_left := 0.0
var _alert_time_left := 0.0
var _alert_target: Vector3
var _alert_tracks_ranger := false
var _standing_time := SIT_DELAY
var _dry_bank_time_left := 0.0
var _shake_pending := false
var _shake_timer: float = 0.0
var _trot_phase: float = 0.0

var _visual_root: Node3D
var _clips: CharacterClipDriver
var _min_trot_speed := 0.0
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

	_clips = CharacterClipDriver.attach_to_body(self, "res://scenes/characters/char_dog.tscn")
	if _clips != null:
		_visual_root = _clips
		_min_trot_speed = _clips.get_locomotion_speed_range(&"trot").x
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

func reset_behavior() -> void:
	velocity = Vector3.ZERO
	_following = false
	_scout_time_left = 0.0
	_alert_time_left = 0.0
	_alert_tracks_ranger = false
	_shake_pending = false
	_shake_timer = 0.0
	_dry_bank_time_left = 0.0
	_standing_time = SIT_DELAY
	is_wet = false
	if _clips != null:
		_clips.cancel_oneshot()
		_clips.set_locomotion(0.0)


func on_whistle(ranger_pos: Vector3) -> void:
	_scout_time_left = 0.0
	_alert_time_left = 0.0
	_following = false
	var mood := weather_manager.get_current_preset().id if weather_manager != null else ""
	if mood == "coastal_squall" or mood == "lantern_dusk":
		var light := _nearest_guide_light(ranger_pos)
		if light != null:
			_scout_toward(light.global_position)
		else:
			_bark(ranger_pos, true)
		return
	if island_terrain != null:
		var z := clampf(ranger_pos.z, -6.5, 9.5)
		var x := island_terrain.get_creek_center_x(z)
		if absf(ranger_pos.x - x) < 7.5 and absf(ranger_pos.z - z) < 2.0:
			_scout_toward(Vector3(x, island_terrain.get_height_at(x, z), z))
			return
	_bark(ranger_pos, true)


func _nearest_guide_light(origin: Vector3) -> Node3D:
	var nearest: Node3D
	var radius_squared := GUIDE_RADIUS * GUIDE_RADIUS
	var nearest_distance := radius_squared
	for guide: Node3D in get_tree().get_nodes_in_group("dog_guidance_lights"):
		var distance := guide.global_position.distance_squared_to(origin)
		if distance <= nearest_distance and guide.global_position.distance_squared_to(global_position) <= radius_squared:
			nearest = guide
			nearest_distance = distance
	return nearest


func _scout_toward(target: Vector3) -> void:
	_scout_target = target
	# Allow enough time to approach at a trot, nose down near the destination.
	_scout_time_left = global_position.distance_to(target) / SCOUT_TROT_SPEED + 5.0


func _bark(target: Vector3, track_ranger: bool = false) -> void:
	_alert_target = target
	_alert_tracks_ranger = track_ranger
	_alert_time_left = ALERT_DURATION
	AudioSynth.play_one_shot(self, AudioSynth.get_dog_bark(), "SFX_Foley", -4.0)


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= GRAVITY * delta

	var scouting := _scout_time_left > 0.0
	var goal_pos := global_position
	if scouting:
		goal_pos = _scout_target
		_scout_time_left -= delta
	elif ranger != null:
		goal_pos = ranger.global_position
	var to_goal := goal_pos - global_position
	to_goal.y = 0.0
	var distance := to_goal.length()
	if scouting and distance <= SCOUT_STOP_DISTANCE:
		_scout_time_left = 0.0
		_bark(_scout_target)

	var paused := _alert_time_left > 0.0 or _shake_pending or _shake_timer > 0.0
	if _clips != null:
		paused = paused or _clips.is_playing_oneshot()

	var desired_velocity := Vector3.ZERO
	if not paused:
		var direction := to_goal.normalized()
		if scouting:
			desired_velocity = direction * (SNIFF_SPEED if distance < 1.65 else SCOUT_TROT_SPEED)
		elif ranger != null:
			desired_velocity = direction * _get_follow_speed(direction, distance)
	velocity.x = lerpf(velocity.x, desired_velocity.x, 1.0 - exp(-12.0 * delta))
	velocity.z = lerpf(velocity.z, desired_velocity.z, 1.0 - exp(-12.0 * delta))
	move_and_slide()

	var real_velocity := get_real_velocity()
	var horizontal_speed := Vector2(real_velocity.x, real_velocity.z).length()
	var moving := horizontal_speed > CharacterClipDriver.MOVE_THRESHOLD
	var alerting := _alert_time_left > 0.0
	if alerting or moving:
		var facing := real_velocity
		if alerting:
			var focus := ranger.global_position if _alert_tracks_ranger and is_instance_valid(ranger) else _alert_target
			facing = focus - global_position
		if Vector2(facing.x, facing.z).length_squared() > 0.0001:
			var yaw := atan2(-facing.x, -facing.z)
			_visual_root.rotation.y = lerp_angle(_visual_root.rotation.y, yaw, 1.0 - exp(-12.0 * delta))

	_update_water_state(delta)
	_alert_time_left = maxf(0.0, _alert_time_left - delta)
	if _shake_pending and not alerting and not moving:
		_shake_pending = false
		is_wet = false
		if _clips != null:
			_clips.play_oneshot(&"shake_dry")
		else:
			_shake_timer = 0.55
		DioramaMeshBuilder.spawn_dust_puff(get_parent(), global_position + Vector3(0.0, 0.35, 0.0), DioramaMeshBuilder.LIMESTONE)

	_standing_time = 0.0 if moving else minf(_standing_time + delta, SIT_DELAY)
	if _clips != null:
		if moving:
			var clip := &"sniff_track" if horizontal_speed < _min_trot_speed else &"trot"
			var catching_up := clip == &"trot" and not scouting and distance > CATCH_UP_START_DISTANCE
			_clips.set_locomotion(horizontal_speed, clip, &"", catching_up)
		elif alerting:
			_clips.set_locomotion(0.0, &"", &"bark_alert")
		elif _standing_time >= SIT_DELAY:
			_clips.set_locomotion(0.0)
		else:
			_clips.hold_locomotion()
	else:
		_animate_fallback(delta, moving)


func _get_follow_speed(direction: Vector3, distance: float) -> float:
	var ranger_velocity := ranger.get_real_velocity()
	ranger_velocity.y = 0.0
	var resume_distance := FOLLOW_DISTANCE + 0.20 if _following else FOLLOW_RESUME_DISTANCE
	_following = ranger_velocity.length() > CharacterClipDriver.MOVE_THRESHOLD or distance > resume_distance
	if not _following:
		return 0.0

	# Match the component of the ranger's pace away from the dog, then close
	# the remaining gap gradually. This keeps the dog moving inside the leash.
	var pace := maxf(0.0, ranger_velocity.dot(direction))
	var speed_limit := lerpf(FOLLOW_SPEED, CATCH_UP_SPEED, smoothstep(CATCH_UP_START_DISTANCE, 5.0, distance))
	return clampf(pace + FOLLOW_DISTANCE_GAIN * (distance - FOLLOW_DISTANCE), 0.0, speed_limit)


func _update_water_state(delta: float) -> void:
	var wading := (island_terrain != null and global_position.y < 0.03
		and island_terrain.is_in_shallow_creek(global_position))
	if wading:
		is_wet = true
		_dry_bank_time_left = 0.35
	elif _dry_bank_time_left > 0.0 and is_on_floor():
		_dry_bank_time_left = maxf(0.0, _dry_bank_time_left - delta)
		if _dry_bank_time_left == 0.0 and is_wet:
			_shake_pending = true


func _animate_fallback(delta: float, moving: bool) -> void:
	_tail_node.rotation.z = sin(Time.get_ticks_msec() * 0.016) * 0.45
	if moving:
		_trot_phase += delta * 13.0
		_visual_root.position.y = absf(sin(_trot_phase)) * 0.11
	else:
		_visual_root.position.y = lerpf(_visual_root.position.y, 0.0, 10.0 * delta)
	_shake_timer = maxf(0.0, _shake_timer - delta)
	_visual_root.rotation.z = sin(_shake_timer * 48.0) * 0.28


func _on_shelter_entered(_area: Area3D) -> void:
	_in_shelter = true
	_shake_pending = is_wet


func _on_shelter_exited(_area: Area3D) -> void:
	_in_shelter = false
