@tool
class_name CharacterClipDriver
extends Node3D

## Plays the authored idle/move clips on an imported character.
## RangerController and DogCompanion instance this scene and adopt
## ActorCollision onto their own CharacterBody3D. The body is what
## carries layer 4; this node stays a visual.

@export var idle_clip: String = "idle"
@export var move_clip: String = "walk"
@export var authored_move_speed: float = 0.95
@export var max_playback_scale: float = 1.35
@export var move_threshold: float = 0.25

## Read by the controllers so they yaw this node and leave bob/roll to the clip.
var drives_authored_clips: bool = true

var _player: AnimationPlayer
var _active_clip: String = ""
var _warned: Dictionary = {}


static func attach_to_body(body: CharacterBody3D, scene_path: String) -> Node3D:
	if not ResourceLoader.exists(scene_path):
		push_warning("CharacterClipDriver: missing character scene %s." % scene_path)
		return null
	var packed := load(scene_path) as PackedScene
	if packed == null:
		push_warning("CharacterClipDriver: could not load %s." % scene_path)
		return null
	var visual := packed.instantiate() as Node3D
	if visual == null:
		push_warning("CharacterClipDriver: %s did not instance a Node3D." % scene_path)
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
	if Engine.is_editor_hint():
		return
	_player = find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _player == null:
		push_warning("CharacterClipDriver: no AnimationPlayer under %s; staying on the bind pose." % name)
		return
	_force_linear_loops()
	_play(_resolve(idle_clip))


func _physics_process(_delta: float) -> void:
	if _player == null or Engine.is_editor_hint():
		return
	var body := _find_body()
	var speed := 0.0
	if body != null:
		speed = Vector2(body.velocity.x, body.velocity.z).length()
	var moving := speed > move_threshold
	var clip := _resolve(move_clip if moving else idle_clip)
	_play(clip)
	if moving and authored_move_speed > 0.01:
		_player.speed_scale = clampf(speed / authored_move_speed, 0.75, max_playback_scale)
	else:
		_player.speed_scale = 1.0


func _find_body() -> CharacterBody3D:
	var node: Node = self
	while node != null:
		if node is CharacterBody3D:
			return node as CharacterBody3D
		node = node.get_parent()
	return null


func _force_linear_loops() -> void:
	for anim_name in _player.get_animation_list():
		if anim_name == "RESET":
			continue
		var anim := _player.get_animation(anim_name)
		if anim != null:
			anim.loop_mode = Animation.LOOP_LINEAR


func _resolve(clip: String) -> String:
	if clip.is_empty():
		return ""
	if _player.has_animation(clip):
		return clip
	if not _warned.has(clip):
		_warned[clip] = true
		push_warning("CharacterClipDriver: clip '%s' is missing on %s; falling back to '%s'." % [clip, name, idle_clip])
	if clip != idle_clip and _player.has_animation(idle_clip):
		return idle_clip
	if not _player.has_animation(idle_clip) and not _warned.has("__no_idle"):
		_warned["__no_idle"] = true
		push_warning("CharacterClipDriver: idle clip '%s' is also missing on %s." % [idle_clip, name])
	return ""


func _play(clip: String) -> void:
	if clip.is_empty() or clip == _active_clip:
		return
	_player.play(clip)
	_active_clip = clip
