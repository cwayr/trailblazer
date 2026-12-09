@tool
class_name CharacterClipDriver
extends Node3D

## Plays the imported clips on a visual. The controllers adopt ActorCollision
## onto their own CharacterBody3D, which carries the actors collision layer.

const BLEND_TIME := 0.14
const MOVE_THRESHOLD := 0.16

@export var idle_clip: StringName = &"idle"
@export var move_clip: StringName = &"walk"
@export var authored_move_speeds: Dictionary[StringName, float] = {}
@export var extra_clips: Array[StringName] = []
@export var playback_scale_limits: Dictionary[StringName, Vector2] = {}
@export var catch_up_playback_scale: float = 0.0
@export var idle_visual_lift: float = 0.0

var _player: AnimationPlayer
var _model: Node3D
var _model_base_y := 0.0
var _state_clip: StringName
var _state_speed_scale := 1.0
var _oneshot_clip: StringName
var _warned: Dictionary[StringName, bool] = {}


static func attach_to_body(body: CharacterBody3D, scene_path: String) -> CharacterClipDriver:
	if not ResourceLoader.exists(scene_path):
		push_warning("CharacterClipDriver: missing character scene %s." % scene_path)
		return null
	var packed := load(scene_path) as PackedScene
	if packed == null:
		push_warning("CharacterClipDriver: could not load %s." % scene_path)
		return null
	var instance := packed.instantiate()
	var visual := instance as CharacterClipDriver
	if visual == null:
		push_warning("CharacterClipDriver: %s has no CharacterClipDriver." % scene_path)
		if instance != null:
			instance.free()
		return null
	visual.name = "GlbVisual"
	body.add_child(visual)
	var shape := visual.get_node_or_null("ActorCollision") as CollisionShape3D
	if shape != null:
		# The controller builds a fallback capsule before this runs. Drop every
		# direct collision shape so the wrapper's capsule is the only one.
		var leftovers: Array[Node] = []
		for child in body.get_children():
			if child is CollisionShape3D:
				leftovers.append(child)
		for child in leftovers:
			body.remove_child(child)
			child.free()
		shape.name = "ActorCollision"
		if shape.get_parent() != null:
			shape.get_parent().remove_child(shape)
		body.add_child(shape)
	return visual


func _ready() -> void:
	MatteSurfaceLibrary.apply(self)
	set_process(false)
	if Engine.is_editor_hint():
		return
	_player = find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _player == null:
		push_warning("CharacterClipDriver: no AnimationPlayer in %s." % scene_file_path)
		return
	_player.animation_finished.connect(_on_animation_finished)
	for clip in [idle_clip, move_clip] + authored_move_speeds.keys() + extra_clips:
		_resolve(clip)
	set_locomotion(0.0)
	_player.advance(0.0)
	if idle_visual_lift > 0.0:
		_model = get_node_or_null("Visual") as Node3D
		if _model != null:
			_model_base_y = _model.position.y
			_process(BLEND_TIME)
			set_process(true)


func _process(delta: float) -> void:
	var lift := idle_visual_lift if _player.current_animation == idle_clip else 0.0
	_model.position.y = move_toward(_model.position.y, _model_base_y + lift,
		idle_visual_lift * delta / BLEND_TIME)


func set_locomotion(speed: float, moving_clip: StringName = &"", stopped_clip: StringName = &"",
		catching_up: bool = false) -> void:
	if _player == null:
		return
	if moving_clip == &"":
		moving_clip = move_clip
	if stopped_clip == &"":
		stopped_clip = idle_clip
	var moving := speed > MOVE_THRESHOLD
	_state_clip = _resolve(moving_clip if moving else stopped_clip)
	_state_speed_scale = 1.0
	if moving and authored_move_speeds.has(_state_clip):
		var limits := _playback_limits(_state_clip)
		var max_scale := maxf(limits.y, catch_up_playback_scale) if catching_up else limits.y
		_state_speed_scale = clampf(speed / authored_move_speeds[_state_clip], limits.x, max_scale)
	if not is_playing_oneshot():
		_play_state()


func get_locomotion_speed_range(clip: StringName) -> Vector2:
	return _playback_limits(clip) * authored_move_speeds.get(clip, 0.0)


func _playback_limits(clip: StringName) -> Vector2:
	return playback_scale_limits.get(clip, Vector2(0.80, 1.25))


func hold_locomotion() -> void:
	_state_speed_scale = 0.0
	if _player != null and not is_playing_oneshot():
		_player.speed_scale = 0.0


func play_oneshot(clip: StringName) -> bool:
	if _player == null or clip == &"":
		return false
	var resolved := _resolve(clip)
	if resolved != clip:
		if not is_playing_oneshot():
			_play(resolved)
			_player.speed_scale = 1.0
		return false
	if _player.get_animation(clip).loop_mode != Animation.LOOP_NONE:
		_warn_once(&"looping_oneshot/" + clip,
			"CharacterClipDriver: clip '%s' in %s loops and cannot play as a one-shot." % [clip, scene_file_path])
		return false
	if is_playing_oneshot():
		return false
	_oneshot_clip = clip
	_player.speed_scale = 1.0
	_play(clip)
	return true


func is_playing_oneshot(clip: StringName = &"") -> bool:
	return _oneshot_clip != &"" and (clip == &"" or clip == _oneshot_clip)


func get_oneshot_length() -> float:
	return _player.get_animation(_oneshot_clip).length if is_playing_oneshot() else 0.0


func get_oneshot_position() -> float:
	return _player.current_animation_position if is_playing_oneshot() else 0.0


func cancel_oneshot() -> void:
	if is_playing_oneshot():
		_oneshot_clip = &""
		_play_state()


func _on_animation_finished(clip: StringName) -> void:
	if clip == _oneshot_clip:
		cancel_oneshot()


func _resolve(clip: StringName) -> StringName:
	if _player.has_animation(clip):
		return clip
	_warn_once(clip, "CharacterClipDriver: missing clip '%s' in %s (idle: '%s')." % [clip, scene_file_path, idle_clip])
	return idle_clip if _player.has_animation(idle_clip) else &""


func _warn_once(key: StringName, message: String) -> void:
	if not _warned.has(key):
		_warned[key] = true
		push_warning(message)


func _play_state() -> void:
	_play(_state_clip)
	_player.speed_scale = _state_speed_scale


func _play(clip: StringName) -> void:
	if clip != &"" and (clip != _player.current_animation or not _player.is_playing()):
		_player.play(clip, BLEND_TIME)
