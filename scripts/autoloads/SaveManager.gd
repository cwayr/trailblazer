extends Node

const SAVE_PATH := "user://save_slot_1.json"

var data: Dictionary = {}

func _ready() -> void:
	load_game()

func _default_data() -> Dictionary:
	return {
		"current_island": "isle_01_prototype",
		"unlocked_tools": ["billhook", "tinderbox", "flat_stones"],
		"reconnected_craftspeople": [],
		"completed_dominoes": [],
		"islands": {
			"isle_01_prototype": {
				"placed_structures": [],
				"trail_splines": [],
				"cleared_brambles": [],
			}
		}
	}

func _ensure_island(island_id: String) -> Dictionary:
	if not data.has("islands") or typeof(data["islands"]) != TYPE_DICTIONARY:
		data["islands"] = {}
	var islands: Dictionary = data["islands"]
	if not islands.has(island_id):
		islands[island_id] = {
			"placed_structures": [],
			"trail_splines": [],
			"cleared_brambles": [],
		}
	return islands[island_id]

func load_game() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		data = _default_data()
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		data = _default_data()
		return
	var text := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) == TYPE_DICTIONARY:
		data = parsed
	else:
		data = _default_data()

func save_game() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f == null:
		push_warning("SaveManager: Could not write to " + SAVE_PATH)
		return
	f.store_string(JSON.stringify(data, "\t"))
	f.close()

func reset_save() -> void:
	data = _default_data()
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_PATH))

func get_island_data(island_id: String) -> Dictionary:
	return _ensure_island(island_id)

func record_structure(island_id: String, entry: Dictionary) -> void:
	var isl := _ensure_island(island_id)
	var list: Array = isl.get("placed_structures", [])
	list.append(entry)
	isl["placed_structures"] = list
	save_game()

func record_trail_spline(island_id: String, points: Array[Vector3]) -> void:
	var isl := _ensure_island(island_id)
	var splines: Array = isl.get("trail_splines", [])
	var serialized: Array = []
	for pt in points:
		serialized.append([pt.x, pt.y, pt.z])
	splines.append(serialized)
	isl["trail_splines"] = splines
	save_game()

func record_bramble_cleared(island_id: String, bramble_id: String) -> void:
	var isl := _ensure_island(island_id)
	var list: Array = isl.get("cleared_brambles", [])
	if not list.has(bramble_id):
		list.append(bramble_id)
		isl["cleared_brambles"] = list
		save_game()

func record_craftsperson_reconnected(craftsperson_id: String, unlock_tool: String = "") -> void:
	var list: Array = data.get("reconnected_craftspeople", [])
	if not list.has(craftsperson_id):
		list.append(craftsperson_id)
		data["reconnected_craftspeople"] = list
	if not unlock_tool.is_empty():
		var tools: Array = data.get("unlocked_tools", [])
		if not tools.has(unlock_tool):
			tools.append(unlock_tool)
			data["unlocked_tools"] = tools
	save_game()

func is_craftsperson_reconnected(craftsperson_id: String) -> bool:
	var list: Array = data.get("reconnected_craftspeople", [])
	return list.has(craftsperson_id)
