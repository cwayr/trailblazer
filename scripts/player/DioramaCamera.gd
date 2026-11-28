class_name DioramaCamera
extends Node3D

@export var target_path: NodePath
@export var follow_stiffness: float = 8.5
@export var orbit_sensitivity: float = 0.0065
@export var zoom_step: float = 1.4
@export var min_distance: float = 10.0
@export var max_distance: float = 22.0
@export var explore_pitch_deg: float = -40.0
@export var explore_distance: float = 14.0
@export var build_pitch_deg: float = -55.0
@export var build_distance: float = 20.0

var camera: Camera3D
var camera_attributes: CameraAttributesPractical
var target: Node3D

var yaw_rad: float = 0.45
var pitch_deg: float = -40.0
var distance: float = 14.0
var _saved_explore_distance: float = 14.0
var _is_build_mode: bool = false
var _is_orbiting: bool = false
var _mode_tween: Tween

func _ready() -> void:
	pitch_deg = explore_pitch_deg
	distance = explore_distance
	_saved_explore_distance = explore_distance
	if not target_path.is_empty():
		target = get_node_or_null(target_path)

	camera = Camera3D.new()
	camera.name = "Camera3D"
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.fov = 28.0
	camera.near = 0.2
	camera.far = 160.0

	camera_attributes = CameraAttributesPractical.new()
	camera_attributes.dof_blur_far_enabled = true
	camera_attributes.dof_blur_near_enabled = true
	camera_attributes.dof_blur_amount = 0.10
	camera_attributes.dof_blur_far_transition = 6.0
	camera_attributes.dof_blur_near_transition = 3.5
	camera.attributes = camera_attributes
	add_child(camera)
	camera.make_current()

	if target != null:
		global_position = target.global_position
	_apply_camera_transform()

func set_target(node: Node3D) -> void:
	target = node
	if target != null:
		global_position = target.global_position

func set_build_mode(enabled: bool) -> void:
	if _is_build_mode == enabled:
		return
	_is_build_mode = enabled
	if _mode_tween != null and _mode_tween.is_valid():
		_mode_tween.kill()
	_mode_tween = create_tween().set_parallel(true)
	if enabled:
		_saved_explore_distance = distance
		_mode_tween.tween_property(self, "pitch_deg", build_pitch_deg, 0.3).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		_mode_tween.tween_property(self, "distance", build_distance, 0.3).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	else:
		_mode_tween.tween_property(self, "pitch_deg", explore_pitch_deg, 0.3).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		_mode_tween.tween_property(self, "distance", _saved_explore_distance, 0.3).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("camera_orbit"):
		_is_orbiting = true
	elif event.is_action_released("camera_orbit"):
		_is_orbiting = false
	elif event is InputEventMouseMotion and _is_orbiting:
		yaw_rad -= event.relative.x * orbit_sensitivity
	elif event.is_action_pressed("camera_zoom_in"):
		distance = clampf(distance - zoom_step, min_distance, max_distance)
		if not _is_build_mode:
			_saved_explore_distance = distance
	elif event.is_action_pressed("camera_zoom_out"):
		distance = clampf(distance + zoom_step, min_distance, max_distance)
		if not _is_build_mode:
			_saved_explore_distance = distance

func _process(delta: float) -> void:
	if target != null:
		var goal := target.global_position + Vector3(0.0, 0.75, 0.0)
		global_position = global_position.lerp(goal, 1.0 - exp(-follow_stiffness * delta))
	_apply_camera_transform()

func _apply_camera_transform() -> void:
	var pitch_rad := deg_to_rad(pitch_deg)
	var horiz := cos(pitch_rad) * distance
	var vert := -sin(pitch_rad) * distance
	var offset := Vector3(sin(yaw_rad) * horiz, vert, cos(yaw_rad) * horiz)
	camera.position = offset
	camera.look_at(global_position, Vector3.UP)

	# Keep ranger razor-sharp at every zoom level (design-spec.md Section 3)
	camera_attributes.dof_blur_far_distance = distance + 12.0
	camera_attributes.dof_blur_near_distance = maxf(2.0, distance - 8.0)

func get_flat_forward() -> Vector3:
	return Vector3(-sin(yaw_rad), 0.0, -cos(yaw_rad)).normalized()

func get_flat_right() -> Vector3:
	return Vector3(cos(yaw_rad), 0.0, -sin(yaw_rad)).normalized()
