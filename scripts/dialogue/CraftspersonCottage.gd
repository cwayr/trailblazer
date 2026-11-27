class_name CraftspersonCottage
extends Node3D

signal reconnected(craftsperson_id: String)

@export var craftsperson_id: String = "charcoal_burner"
@export var display_name: String = "Bram, the Charcoal Burner"
@export var dialogue_lines: PackedStringArray = PackedStringArray([
	"Well now—a trailblazer brave enough to ford the cold creek!",
	"My kiln's been shuttered since the squalls washed out the old footpath.",
	"Take my dry kindling and long-burning lantern oil—I'll open the shutters and get the chimney drawing again."
])
@export var reconnected_line: String = "Nothing beats a warm hearth and dry boots when the coastal mist rolls in."

var is_reconnected: bool = false
var _shutter_left: Node3D
var _shutter_right: Node3D
var _window_glow_mesh: MeshInstance3D
var _window_light: FlickerLight
var _chimney_smoke: GPUParticles3D
var _npc_node: Node3D

func _ready() -> void:
	_build_cottage()
	_build_charcoal_burner_npc()

func _build_cottage() -> void:
	var st := DioramaMeshBuilder.begin_st()
	# Stone foundation plinth
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.22, 0.0), Vector3(4.2, 0.44, 3.4), 0.04, DioramaMeshBuilder.SLATE)
	# Timber walls (weathered ash-wood)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 1.45, 0.0), Vector3(3.8, 2.2, 3.0), 0.04, DioramaMeshBuilder.ASH_WOOD)
	# Corner dark timber framing posts
	for sx in [-1.85, 1.85]:
		for sz in [-1.45, 1.45]:
			DioramaMeshBuilder.add_beveled_box(st, Vector3(sx, 1.45, sz), Vector3(0.22, 2.25, 0.22), 0.035, DioramaMeshBuilder.DARK_TIMBER)
	# Doorway (2.2m scale frame on +Z front face)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(-0.75, 1.25, 1.52), Vector3(0.95, 1.85, 0.14), 0.035, DioramaMeshBuilder.DARK_TIMBER)
	# Pitched terracotta clay roof (two sloped thick beveled slabs)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 3.02, 0.92), Vector3(4.45, 0.22, 2.25), 0.04, DioramaMeshBuilder.TERRACOTTA, 0.85, Vector3(0.56, 0.0, 0.0))
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 3.02, -0.92), Vector3(4.45, 0.22, 2.25), 0.04, DioramaMeshBuilder.TERRACOTTA, 0.85, Vector3(-0.56, 0.0, 0.0))
	# Ridge beam
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 3.60, 0.0), Vector3(4.55, 0.22, 0.24), 0.04, DioramaMeshBuilder.DARK_TIMBER)
	# Slate stone chimney
	DioramaMeshBuilder.add_beveled_box(st, Vector3(1.15, 3.35, -0.65), Vector3(0.68, 2.2, 0.68), 0.04, DioramaMeshBuilder.SLATE)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(1.15, 4.46, -0.65), Vector3(0.80, 0.16, 0.80), 0.035, DioramaMeshBuilder.TERRACOTTA)
	# Window frame on front right (+X, +Z)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.85, 1.65, 1.52), Vector3(1.05, 0.95, 0.12), 0.03, DioramaMeshBuilder.DARK_TIMBER)

	var cottage_mi := MeshInstance3D.new()
	cottage_mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	add_child(cottage_mi)

	# Solid cottage collider (Layer 3 impassable)
	var body := StaticBody3D.new()
	body.collision_layer = 1 << 2
	body.collision_mask = 0
	var cshape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(4.2, 3.2, 3.4)
	cshape.shape = box
	cshape.position = Vector3(0.0, 1.6, 0.0)
	body.add_child(cshape)
	add_child(body)

	# Window pane (starts dark, turns warm #FFB35C when reconnected)
	var wst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_box(wst, Vector3(0.85, 1.65, 1.56), Vector3(0.86, 0.76, 0.06), 0.015, DioramaMeshBuilder.FLAME, 1.0)
	_window_glow_mesh = MeshInstance3D.new()
	_window_glow_mesh.mesh = DioramaMeshBuilder.commit_st(wst, DioramaMeshBuilder.mat_flame())
	_window_glow_mesh.visible = false
	add_child(_window_glow_mesh)

	# Hinged wooden shutters (start closed over window)
	_shutter_left = Node3D.new()
	_shutter_left.position = Vector3(0.36, 1.65, 1.60)
	var sl_st := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_box(sl_st, Vector3(0.24, 0.0, 0.0), Vector3(0.46, 0.84, 0.08), 0.02, DioramaMeshBuilder.DARK_TIMBER)
	var sl_mi := MeshInstance3D.new()
	sl_mi.mesh = DioramaMeshBuilder.commit_st(sl_st, DioramaMeshBuilder.mat_world())
	_shutter_left.add_child(sl_mi)
	add_child(_shutter_left)

	_shutter_right = Node3D.new()
	_shutter_right.position = Vector3(1.34, 1.65, 1.60)
	var sr_st := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_box(sr_st, Vector3(-0.24, 0.0, 0.0), Vector3(0.46, 0.84, 0.08), 0.02, DioramaMeshBuilder.DARK_TIMBER)
	var sr_mi := MeshInstance3D.new()
	sr_mi.mesh = DioramaMeshBuilder.commit_st(sr_st, DioramaMeshBuilder.mat_world())
	_shutter_right.add_child(sr_mi)
	add_child(_shutter_right)

	# Warm cottage window light (off until reconnected)
	_window_light = FlickerLight.new()
	_window_light.base_energy = 2.6
	_window_light.position = Vector3(0.85, 1.75, 2.25)
	_window_light.visible = false
	add_child(_window_light)

	# Chimney smoke particles (off until reconnected)
	_chimney_smoke = GPUParticles3D.new()
	_chimney_smoke.amount = 18
	_chimney_smoke.lifetime = 3.8
	_chimney_smoke.emitting = false
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0.25, 1.0, 0.1)
	pm.spread = 16.0
	pm.initial_velocity_min = 0.7
	pm.initial_velocity_max = 1.25
	pm.gravity = Vector3(0.15, 0.15, 0.0)
	pm.scale_min = 0.22
	pm.scale_max = 0.48
	_chimney_smoke.process_material = pm
	var sm_st := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_boulder(sm_st, Vector3(0.0, -0.1, 0.0), Vector3(0.22, 0.20, 0.22), DioramaMeshBuilder.LIMESTONE, 612)
	_chimney_smoke.draw_pass_1 = DioramaMeshBuilder.commit_st(sm_st, DioramaMeshBuilder.mat_world())
	_chimney_smoke.position = Vector3(1.15, 4.6, -0.65)
	add_child(_chimney_smoke)

func _build_charcoal_burner_npc() -> void:
	# Chunky 1.5m Charcoal Burner standing outside cottage: wide hat + coal hod
	_npc_node = Node3D.new()
	_npc_node.position = Vector3(-0.75, 0.0, 2.75)
	add_child(_npc_node)

	var st := DioramaMeshBuilder.begin_st()
	# Sturdy boots
	DioramaMeshBuilder.add_beveled_box(st, Vector3(-0.15, 0.16, 0.0), Vector3(0.20, 0.32, 0.26), 0.03, DioramaMeshBuilder.DARK_TIMBER)
	DioramaMeshBuilder.add_beveled_box(st, Vector3(0.15, 0.16, 0.0), Vector3(0.20, 0.32, 0.26), 0.03, DioramaMeshBuilder.DARK_TIMBER)
	# Stocky coat/apron torso
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 0.68, 0.0), 0.34, 0.28, 0.76, 8, 0.04, DioramaMeshBuilder.DUSK_SLATE)
	# Chunky head
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 1.18, 0.0), 0.19, 0.18, 0.30, 8, 0.04, DioramaMeshBuilder.OILED_LINEN)
	# Iconic wide Charcoal Burner hat
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 1.34, 0.0), 0.44, 0.42, 0.08, 10, 0.025, DioramaMeshBuilder.DARK_TIMBER)
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 1.46, 0.0), 0.22, 0.18, 0.18, 8, 0.03, DioramaMeshBuilder.DARK_TIMBER)
	# Coal hod beside boots (wrought iron look)
	DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.55, 0.24, 0.15), 0.18, 0.22, 0.46, 7, 0.03, DioramaMeshBuilder.WROUGHT_IRON)
	var npc_mi := MeshInstance3D.new()
	npc_mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	_npc_node.add_child(npc_mi)

	# Layer 5 interactable on NPC (no floating 3D quest icons!)
	var area := Area3D.new()
	area.collision_layer = 1 << 4 # Layer 5: interactables
	area.collision_mask = 0
	area.set_meta("interact_type", "craftsperson")
	area.set_meta("interact_prompt", "Talk to " + display_name)
	area.set_meta("interact_target", self)
	var sph := SphereShape3D.new()
	sph.radius = 2.4
	var cshape := CollisionShape3D.new()
	cshape.shape = sph
	cshape.position = Vector3(0.0, 0.8, 0.0)
	area.add_child(cshape)
	_npc_node.add_child(area)

func get_dialogue_lines() -> PackedStringArray:
	if is_reconnected:
		return PackedStringArray([reconnected_line])
	return dialogue_lines

func mark_reconnected(instant: bool = false) -> void:
	if is_reconnected:
		return
	is_reconnected = true
	_window_glow_mesh.visible = true
	_window_light.visible = true
	_chimney_smoke.emitting = true
	if instant:
		_shutter_left.rotation.y = -2.2
		_shutter_right.rotation.y = 2.2
		return
	AudioSynth.play_one_shot(self, AudioSynth.get_warm_chime(), "SFX_Foley", -2.0)
	var tw := create_tween().set_parallel(true)
	tw.tween_property(_shutter_left, "rotation:y", -2.2, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_shutter_right, "rotation:y", 2.2, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	reconnected.emit(craftsperson_id)
