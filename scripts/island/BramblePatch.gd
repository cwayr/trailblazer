class_name BramblePatch
extends Node3D

signal cleared(bramble_id: String)

@export var bramble_id: String = "isle01_creek_brambles"

var is_cleared: bool = false
var _mesh_root: Node3D
var _blocker_body: StaticBody3D
var _interact_area: Area3D

func _ready() -> void:
	_build_brambles()

func _build_brambles() -> void:
	_mesh_root = Node3D.new()
	add_child(_mesh_root)

	var st := DioramaMeshBuilder.begin_st()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(bramble_id)
	# Tangled chunky beveled briar mounds & crooked dark branches
	var offsets := [
		Vector3(-0.75, 0.0, -0.35),
		Vector3(0.0, 0.0, 0.0),
		Vector3(0.75, 0.0, 0.25),
		Vector3(-0.32, 0.0, 0.62),
		Vector3(0.45, 0.0, -0.55),
	]
	for i in range(offsets.size()):
		var o: Vector3 = offsets[i]
		DioramaMeshBuilder.add_boulder(st, o, Vector3(0.62, 0.44, 0.56), DioramaMeshBuilder.DEEP_PINE, 700 + i)
		DioramaMeshBuilder.add_beveled_cylinder(
			st,
			o + Vector3(0.0, 0.52, 0.0),
			0.07,
			0.04,
			1.15,
			5,
			0.02,
			DioramaMeshBuilder.DARK_TIMBER,
			0.75,
			Vector3(rng.randf_range(-0.6, 0.6), rng.randf_range(0.0, TAU), rng.randf_range(-0.6, 0.6))
		)
	var mi := MeshInstance3D.new()
	mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_foliage())
	_mesh_root.add_child(mi)

	# Layer 3 impassable blocker
	_blocker_body = StaticBody3D.new()
	_blocker_body.collision_layer = 1 << 2 # Layer 3: impassable
	_blocker_body.collision_mask = 0
	var cshape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.4, 1.3, 1.8)
	cshape.shape = box
	cshape.position = Vector3(0.0, 0.65, 0.0)
	_blocker_body.add_child(cshape)
	add_child(_blocker_body)

	# Layer 5 interactable
	_interact_area = Area3D.new()
	_interact_area.collision_layer = 1 << 4 # Layer 5: interactables
	_interact_area.collision_mask = 0
	_interact_area.set_meta("interact_type", "bramble")
	_interact_area.set_meta("interact_prompt", "Clear Brambles")
	_interact_area.set_meta("interact_target", self)
	var ishape := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 2.2
	ishape.shape = sph
	ishape.position = Vector3(0.0, 0.6, 0.0)
	_interact_area.add_child(ishape)
	add_child(_interact_area)

func clear_brambles(instant: bool = false) -> void:
	if is_cleared:
		return
	is_cleared = true
	_blocker_body.collision_layer = 0
	_interact_area.collision_layer = 0
	if instant:
		visible = false
		return
	AudioSynth.play_one_shot(self, AudioSynth.get_wood_clunk(), "SFX_Foley", -3.0, 1.15)
	DioramaMeshBuilder.spawn_dust_puff(get_parent(), global_position, DioramaMeshBuilder.DEEP_PINE)
	var tw := create_tween()
	tw.tween_property(_mesh_root, "scale", Vector3(1.12, 0.85, 1.12), 0.08)
	tw.tween_property(_mesh_root, "scale", Vector3(0.01, 0.01, 0.01), 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(func(): visible = false)
	cleared.emit(bramble_id)
