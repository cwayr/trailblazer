class_name Isle01Controller
extends Node3D

const ISLAND_ID := "isle_01_prototype"

var island_terrain: IslandTerrain
var weather_manager: WeatherManager
var ranger: RangerController
var dog: DogCompanion
var camera_rig: DioramaCamera
var build_manager: BuildManager
var hud: HudPackCharges
var dialogue_box: DialogueBox

var _active_dialogue_cottage: CraftspersonCottage

func _ready() -> void:
	_assemble_island()
	_connect_signals()
	_restore_from_save()

func _assemble_island() -> void:
	island_terrain = IslandTerrain.new()
	island_terrain.name = "IslandTerrain"
	add_child(island_terrain)

	weather_manager = WeatherManager.new()
	weather_manager.name = "WeatherManager"
	weather_manager.island_terrain = island_terrain
	add_child(weather_manager)

	ranger = RangerController.new()
	ranger.name = "Ranger"
	ranger.island_terrain = island_terrain
	ranger.position = Vector3(-7.5, island_terrain.get_height_at(-7.5, 6.2) + 0.1, 6.2)
	ranger.last_lit_hearth = island_terrain.starting_hearth
	add_child(ranger)

	dog = DogCompanion.new()
	dog.name = "DogCompanion"
	dog.ranger = ranger
	dog.island_terrain = island_terrain
	dog.weather_manager = weather_manager
	dog.position = Vector3(-8.4, island_terrain.get_height_at(-8.4, 7.2) + 0.1, 7.2)
	add_child(dog)

	camera_rig = DioramaCamera.new()
	camera_rig.name = "DioramaCamera"
	add_child(camera_rig)
	camera_rig.set_target(ranger)
	ranger.camera_rig = camera_rig
	weather_manager.follow_target = ranger

	build_manager = BuildManager.new()
	build_manager.name = "BuildManager"
	build_manager.camera_rig = camera_rig
	build_manager.island_terrain = island_terrain
	build_manager.ranger = ranger
	add_child(build_manager)

	var hud_scene: PackedScene = load("res://ui/hud_pack_charges.tscn")
	hud = hud_scene.instantiate() as HudPackCharges
	add_child(hud)

	var dlg_scene: PackedScene = load("res://ui/dialogue_box.tscn")
	dialogue_box = dlg_scene.instantiate() as DialogueBox
	add_child(dialogue_box)

func _connect_signals() -> void:
	ranger.warmth_changed.connect(func(w: float, _chilled: bool):
		hud.set_warmth(w)
	)
	ranger.shelter_state_changed.connect(func(in_shelter: bool, _hearth: ShelterHearth):
		weather_manager.set_shelter_muffle(in_shelter)
		if in_shelter:
			build_manager.refill_pack_charges(true)
	)
	ranger.interact_prompt_changed.connect(func(prompt: String):
		if not build_manager.is_build_mode and not dialogue_box.is_open:
			hud.set_interact_prompt(prompt)
	)
	ranger.interact_triggered.connect(_on_ranger_interact)
	ranger.whistled.connect(func(origin: Vector3):
		dog.on_whistle(origin)
	)
	ranger.warm_retreat_triggered.connect(_on_warm_retreat)

	weather_manager.mood_changed.connect(func(preset: WeatherPreset):
		hud.show_toast(preset.display_name)
	)

	build_manager.build_mode_changed.connect(func(active: bool):
		hud.set_build_mode(active, build_manager.get_current_tool())
		if active:
			hud.set_interact_prompt("")
	)
	build_manager.tool_changed.connect(func(tool: BuildableData, _idx: int):
		hud.update_build_tool(tool)
	)
	build_manager.pack_charges_changed.connect(func(cur: int, max_c: int):
		hud.set_pack_charges(cur, max_c)
	)
	build_manager.structure_placed.connect(func(entry: Dictionary):
		SaveManager.record_structure(ISLAND_ID, entry)
	)
	build_manager.trail_spline_committed.connect(func(pts: Array[Vector3]):
		SaveManager.record_trail_spline(ISLAND_ID, pts)
	)

	island_terrain.bramble_patch.cleared.connect(func(bid: String):
		SaveManager.record_bramble_cleared(ISLAND_ID, bid)
	)
	island_terrain.cottage.reconnected.connect(func(cid: String):
		SaveManager.record_craftsperson_reconnected(cid, "lantern_oil_kindling")
		hud.show_toast("Reconnected: " + island_terrain.cottage.display_name)
	)

	dialogue_box.dialogue_finished.connect(_on_dialogue_finished)

func _restore_from_save() -> void:
	var isl_data := SaveManager.get_island_data(ISLAND_ID)
	for entry in isl_data.get("placed_structures", []):
		if typeof(entry) == TYPE_DICTIONARY:
			build_manager.spawn_structure(entry, false)
	for spline_raw in isl_data.get("trail_splines", []):
		if typeof(spline_raw) == TYPE_ARRAY:
			var pts: Array[Vector3] = []
			for p in spline_raw:
				if typeof(p) == TYPE_ARRAY and p.size() >= 3:
					pts.append(Vector3(float(p[0]), float(p[1]), float(p[2])))
			island_terrain.stamp_trail_spline(pts, true)
	for bid in isl_data.get("cleared_brambles", []):
		if str(bid) == island_terrain.bramble_patch.bramble_id:
			island_terrain.bramble_patch.clear_brambles(true)
	if SaveManager.is_craftsperson_reconnected(island_terrain.cottage.craftsperson_id):
		island_terrain.cottage.mark_reconnected(true)

func _process(_delta: float) -> void:
	ranger.weather_drain_rate = weather_manager.current_warmth_drain
	dog.set_raining(weather_manager.is_raining)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_reset_save"):
		SaveManager.reset_save()
		hud.show_toast("Save Reset — Reloading Island")
		get_tree().reload_current_scene()

func _on_ranger_interact(interact_type: String, target: Node) -> void:
	match interact_type:
		"bramble":
			if target is BramblePatch:
				(target as BramblePatch).clear_brambles(false)
		"hearth":
			build_manager.refill_pack_charges(true)
			ranger.warmth = RangerController.MAX_WARMTH
			hud.set_warmth(ranger.warmth)
			hud.show_toast("Warmed by the hearth — Pack refilled")
		"craftsperson":
			if target is CraftspersonCottage:
				_active_dialogue_cottage = target as CraftspersonCottage
				ranger.input_locked = true
				build_manager.build_blocked = true
				hud.set_interact_prompt("")
				dialogue_box.open_dialogue(_active_dialogue_cottage.display_name, _active_dialogue_cottage.get_dialogue_lines())

func _on_dialogue_finished() -> void:
	ranger.input_locked = false
	build_manager.build_blocked = false
	if _active_dialogue_cottage != null:
		_active_dialogue_cottage.mark_reconnected(false)
		_active_dialogue_cottage = null

func _on_warm_retreat(respawn_pos: Vector3) -> void:
	build_manager.set_build_mode(false)
	hud.play_warm_retreat_fade(func():
		ranger.complete_warm_retreat(respawn_pos)
		dog.global_position = respawn_pos + Vector3(-1.0, 0.0, 0.8)
		dog.reset_behavior()
		build_manager.refill_pack_charges(true)
		hud.show_toast("Warm Retreat — Back by the hearth")
	)
