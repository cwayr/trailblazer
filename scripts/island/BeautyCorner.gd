class_name BeautyCorner
extends Node3D

## Calibration camp for the Beauty Corner pack.
## Open this scene and run it (F6 in the editor). WASD walks the ranger.
## F5 cycles weather, B toggles the spec tabletop camera, F9 resets the save.

const GROUND_SIZE := 420.0

var ranger: RangerController
var dog: DogCompanion
var camera_rig: DioramaCamera
var weather_manager: WeatherManager
var hud: HudPackCharges
var hearth: ShelterHearth

var _tabletop: bool = false


func _ready() -> void:
	_build_ground()
	_build_horizon()
	_wire_camp()


func _build_ground() -> void:
	var body := StaticBody3D.new()
	body.name = "Ground"
	body.collision_layer = 1 << 0
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(GROUND_SIZE, 1.2, GROUND_SIZE)
	shape.shape = box
	shape.position = Vector3(0.0, -0.6, 0.0)
	body.add_child(shape)

	var st := DioramaMeshBuilder.begin_st()
	DioramaMeshBuilder.add_beveled_box(
		st,
		Vector3(0.0, -0.35, 0.0),
		Vector3(GROUND_SIZE, 0.7, GROUND_SIZE),
		0.04,
		DioramaMeshBuilder.MOSSY_SAGE,
		0.9
	)
	var mi := MeshInstance3D.new()
	mi.name = "Meadow"
	mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	body.add_child(mi)
	add_child(body)


func _build_horizon() -> void:
	var root := Node3D.new()
	root.name = "HorizonStacks"
	var st := DioramaMeshBuilder.begin_st()
	var stacks := [
		[Vector3(-150.0, 0.0, -170.0), Vector3(16.0, 11.0, 14.0), 11],
		[Vector3(40.0, 0.0, -210.0), Vector3(22.0, 16.0, 18.0), 23],
		[Vector3(190.0, 0.0, -120.0), Vector3(14.0, 9.0, 15.0), 37],
		[Vector3(-210.0, 0.0, 30.0), Vector3(18.0, 13.0, 16.0), 41],
	]
	for stack in stacks:
		DioramaMeshBuilder.add_boulder(st, stack[0], stack[1], DioramaMeshBuilder.DUSK_SLATE, stack[2])
	var mi := MeshInstance3D.new()
	mi.mesh = DioramaMeshBuilder.commit_st(st, DioramaMeshBuilder.mat_world())
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mi)
	add_child(root)


func _wire_camp() -> void:
	ranger = get_node("Ranger") as RangerController
	dog = get_node("Dog") as DogCompanion
	hearth = get_node("CampLeanto/Hearth") as ShelterHearth

	weather_manager = WeatherManager.new()
	weather_manager.name = "WeatherManager"
	weather_manager.auto_cycle_enabled = false
	weather_manager.follow_target = ranger
	add_child(weather_manager)

	camera_rig = DioramaCamera.new()
	camera_rig.name = "DioramaCamera"
	camera_rig.explore_pitch_deg = -30.0
	camera_rig.explore_distance = 16.0
	camera_rig.build_pitch_deg = -50.0
	camera_rig.build_distance = 20.0
	camera_rig.min_distance = 10.0
	camera_rig.max_distance = 24.0
	camera_rig.yaw_rad = 0.28
	add_child(camera_rig)
	camera_rig.camera.far = 480.0
	camera_rig.set_target(ranger)
	ranger.camera_rig = camera_rig

	dog.ranger = ranger
	dog.weather_manager = weather_manager
	ranger.last_lit_hearth = hearth

	var hud_scene: PackedScene = load("res://ui/hud_pack_charges.tscn")
	hud = hud_scene.instantiate() as HudPackCharges
	add_child(hud)
	hud.set_pack_charges(3, 3)
	hud.set_warmth(ranger.warmth)
	hud.show_toast("Beauty Corner — WASD, F5 weather, B view")

	ranger.warmth_changed.connect(func(w: float, _chilled: bool) -> void:
		hud.set_warmth(w)
	)
	ranger.shelter_state_changed.connect(func(in_shelter: bool, _hearth: ShelterHearth) -> void:
		weather_manager.set_shelter_muffle(in_shelter)
		if in_shelter:
			hud.show_toast("Under the lean-to")
	)
	ranger.interact_prompt_changed.connect(func(prompt: String) -> void:
		if not _tabletop:
			hud.set_interact_prompt(prompt)
	)
	ranger.interact_triggered.connect(_on_interact)
	ranger.whistled.connect(func(origin: Vector3) -> void:
		dog.on_whistle(origin)
	)
	ranger.warm_retreat_triggered.connect(_on_warm_retreat)
	weather_manager.mood_changed.connect(func(preset: WeatherPreset) -> void:
		hud.show_toast(preset.display_name)
	)


func _process(_delta: float) -> void:
	if ranger != null and weather_manager != null:
		ranger.weather_drain_rate = weather_manager.current_warmth_drain
	if dog != null and weather_manager != null:
		dog.set_raining(weather_manager.is_raining)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_build_mode"):
		_set_tabletop_view(not _tabletop)
		get_viewport().set_input_as_handled()
	elif _tabletop and event is InputEventKey and event.is_action_pressed("build_cancel"):
		_set_tabletop_view(false)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("debug_reset_save"):
		SaveManager.reset_save()
		if hud != null:
			hud.show_toast("Save reset — reloading Beauty Corner")
		get_tree().reload_current_scene()


func _set_tabletop_view(enabled: bool) -> void:
	if _tabletop == enabled:
		return
	_tabletop = enabled
	if camera_rig != null:
		camera_rig.set_build_mode(enabled)
	if ranger != null:
		ranger.input_locked = enabled
	if hud != null:
		hud.set_interact_prompt("")
		hud.show_toast("Tabletop build view" if enabled else "Exploration view")


func _on_interact(interact_type: String, _target: Node) -> void:
	match interact_type:
		"hearth":
			ranger.warmth = RangerController.MAX_WARMTH
			ranger.is_chilled = false
			hud.set_warmth(ranger.warmth)
			hud.show_toast("Warmed by the hearth")
		"lantern":
			hud.show_toast("The iron lantern is lit")
		_:
			pass


func _on_warm_retreat(respawn_pos: Vector3) -> void:
	_set_tabletop_view(false)
	hud.play_warm_retreat_fade(func() -> void:
		ranger.complete_warm_retreat(respawn_pos)
		dog.global_position = respawn_pos + Vector3(1.1, 0.0, 0.6)
		dog.reset_behavior()
		hud.show_toast("Warm Retreat — back by the hearth")
	)
