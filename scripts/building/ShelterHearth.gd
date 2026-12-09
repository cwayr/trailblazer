class_name ShelterHearth
extends Node3D

@export var shelter_radius: float = 3.1
@export var shelter_name: String = "Warm Hearth"
@export var is_leanto: bool = false

var light_node: FlickerLight
var area_node: Area3D
var interact_area: Area3D
var hearth_audio: AudioStreamPlayer3D

func _ready() -> void:
	add_to_group("hearths")
	add_to_group("dog_guidance_lights")
	_build_visuals_and_zones()

func _build_visuals_and_zones() -> void:
	# Layer 6 shelter_zones Area3D (bit 6 = 32)
	area_node = Area3D.new()
	area_node.name = "ShelterZone"
	area_node.collision_layer = 1 << 5 # Layer 6: shelter_zones
	area_node.collision_mask = 1 << 3  # Layer 4: actors
	area_node.set_meta("shelter_hearth", self)
	var shape := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = shelter_radius
	cyl.height = 3.2
	shape.shape = cyl
	shape.position = Vector3(0.0, 1.4, 0.0)
	area_node.add_child(shape)
	add_child(area_node)

	# Layer 5 interactable for resting / refilling pack charges
	interact_area = Area3D.new()
	interact_area.name = "HearthInteractable"
	interact_area.collision_layer = 1 << 4 # Layer 5: interactables
	interact_area.collision_mask = 0
	interact_area.set_meta("interact_type", "hearth")
	interact_area.set_meta("interact_prompt", "Rest & Refill Pack")
	interact_area.set_meta("interact_target", self)
	var ishape := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 2.2
	ishape.shape = sph
	ishape.position = Vector3(0.0, 0.8, 0.0)
	interact_area.add_child(ishape)
	add_child(interact_area)

	var flame_pos := Vector3(0.0, 0.34, -0.45) if is_leanto else Vector3(0.0, 0.32, 0.0)
	if not is_leanto:
		# Build standalone starting hearth ring + warm wooden shelter canopy post
		var st := DioramaMeshBuilder.begin_st()
		for i in range(8):
			var ang := TAU * float(i) / 8.0
			var p := Vector3(cos(ang) * 0.62, 0.0, sin(ang) * 0.62)
			DioramaMeshBuilder.add_boulder(st, p, Vector3(0.20, 0.14, 0.19), DioramaMeshBuilder.SLATE, 300 + i)
		# Terracotta hearth bricks & crossed logs
		DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 0.12, 0.0), 0.07, 0.07, 0.72, 6, 0.02, DioramaMeshBuilder.DARK_TIMBER, 0.8, Vector3(0.2, 0.3, 1.35))
		DioramaMeshBuilder.add_beveled_cylinder(st, Vector3(0.0, 0.15, 0.0), 0.07, 0.07, 0.72, 6, 0.02, DioramaMeshBuilder.DARK_TIMBER, 0.8, Vector3(-0.2, -0.6, 1.35))
		# Small wooden canopy overhang next to starting hearth so shelter roof reads clearly
		DioramaMeshBuilder.add_beveled_box(st, Vector3(-1.35, 1.1, -0.9), Vector3(0.18, 2.2, 0.18), 0.035, DioramaMeshBuilder.ASH_WOOD)
		DioramaMeshBuilder.add_beveled_box(st, Vector3(1.35, 1.1, -0.9), Vector3(0.18, 2.2, 0.18), 0.035, DioramaMeshBuilder.ASH_WOOD)
		DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 2.15, -0.9), Vector3(2.95, 0.16, 0.18), 0.035, DioramaMeshBuilder.ASH_WOOD)
		DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 1.98, -0.35), Vector3(3.05, 0.12, 1.45), 0.035, DioramaMeshBuilder.OILED_LINEN, 0.9, Vector3(-0.24, 0.0, 0.0))
		DioramaMeshBuilder.add_beveled_box(st, Vector3(0.0, 0.34, -1.05), Vector3(1.9, 0.12, 0.45), 0.03, DioramaMeshBuilder.ASH_WOOD)
		var mi := MeshInstance3D.new()
		mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
		add_child(mi)

		# Simple primitive collider for the bench/posts (Layer 3 impassable)
		var sb := StaticBody3D.new()
		sb.collision_layer = 1 << 2
		sb.collision_mask = 0
		var bcol := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(2.4, 1.2, 0.65)
		bcol.shape = box
		bcol.position = Vector3(0.0, 0.6, -1.0)
		sb.add_child(bcol)
		add_child(sb)

	# Glowing beveled hearth ember/flame
	var fst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_cylinder(fst, Vector3(0.0, 0.14, 0.0), 0.24, 0.06, 0.34, 6, 0.03, DioramaMeshBuilder.FLAME, 1.0)
	var fmi := MeshInstance3D.new()
	fmi.mesh = DioramaMeshBuilder.commit_st(fst, DioramaMeshBuilder.mat_flame())
	fmi.position = flame_pos - Vector3(0.0, 0.18, 0.0)
	add_child(fmi)

	# Flickering #FFB35C OmniLight3D
	light_node = FlickerLight.new()
	light_node.base_energy = 2.9
	light_node.position = flame_pos + Vector3(0.0, 0.55, 0.0)
	add_child(light_node)

	# Gentle rising hearth smoke wisps
	var smoke := GPUParticles3D.new()
	smoke.amount = 10
	smoke.lifetime = 2.6
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0.15, 1.0, 0.05)
	pm.spread = 14.0
	pm.initial_velocity_min = 0.55
	pm.initial_velocity_max = 0.95
	pm.gravity = Vector3(0.0, 0.12, 0.0)
	pm.scale_min = 0.14
	pm.scale_max = 0.32
	smoke.process_material = pm
	var sst := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_boulder(sst, Vector3(0.0, -0.08, 0.0), Vector3(0.16, 0.14, 0.16), DioramaMeshBuilder.LIMESTONE, 501)
	smoke.draw_pass_1 = DioramaMeshBuilder.commit_st(sst, DioramaMeshBuilder.mat_world())
	smoke.position = flame_pos + Vector3(0.0, 0.25, 0.0)
	add_child(smoke)

	# Crisp hearth crackle on SFX_Foley bus (stays crisp when Ambient_Weather is muffled!)
	hearth_audio = AudioStreamPlayer3D.new()
	hearth_audio.stream = AudioSynth.get_hearth_loop()
	hearth_audio.bus = "SFX_Foley"
	hearth_audio.unit_size = 3.5
	hearth_audio.max_distance = 12.0
	hearth_audio.volume_db = -6.0
	hearth_audio.autoplay = true
	hearth_audio.position = flame_pos
	add_child(hearth_audio)

func get_respawn_position() -> Vector3:
	return global_position + global_transform.basis * Vector3(0.0, 0.1, 1.65)
