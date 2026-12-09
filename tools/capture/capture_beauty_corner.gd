extends SceneTree

const SHOT_DIR := "res://.devlogs/shots/"


func _initialize() -> void:
	_capture.call_deferred()


func _capture() -> void:
	# Physics, poses, and tweens can settle without drawing every lavapipe frame.
	RenderingServer.render_loop_enabled = false
	seed(42)
	if change_scene_to_file("res://scenes/islands/beauty_corner.tscn") != OK:
		push_error("Could not load Beauty Corner.")
		quit(1)
		return
	await scene_changed
	var corner := current_scene
	var hud := corner.get_node_or_null("HudPackCharges") as CanvasLayer
	var ranger := corner.get_node_or_null("Ranger") as Node3D
	var dog := corner.get_node_or_null("Dog") as Node3D
	var ranger_visual := corner.get_node_or_null("Ranger/GlbVisual") as Node3D
	var dog_visual := corner.get_node_or_null("Dog/GlbVisual") as Node3D
	var camera_rig := corner.get_node_or_null("DioramaCamera") as DioramaCamera
	var weather := corner.get_node_or_null("WeatherManager") as WeatherManager
	var player := corner.get_node_or_null("Ranger/GlbVisual/Visual/AnimationPlayer") as AnimationPlayer
	if not (hud and ranger and dog and ranger_visual and dog_visual and camera_rig and weather and player):
		push_error("Beauty Corner is missing a character, camera, weather, or HUD node needed for capture.")
		quit(1)
		return
	if not player.has_animation(&"walk"):
		push_error("The ranger walk clip is required for the Beauty Corner close-up.")
		quit(1)
		return

	hud.hide()
	dog.position = ranger.position + Vector3(-1.25, 0.0, 0.25)
	ranger_visual.rotation.y = -2.2
	dog_visual.rotation.y = -2.65
	await create_timer(0.55).timeout
	if not _save_shot("beauty_corner_sunny_exploration.png"):
		quit(1)
		return

	camera_rig.set_build_mode(true)
	await create_timer(0.40).timeout
	if not _save_shot("beauty_corner_sunny_build.png"):
		quit(1)
		return

	camera_rig.set_build_mode(false)
	for i in 3:
		weather.cycle_mood(true)
	await create_timer(1.30).timeout
	if not _save_shot("beauty_corner_lantern_dusk_exploration.png"):
		quit(1)
		return

	ranger.set_physics_process(false)
	dog.set_physics_process(false)
	ranger.position += Vector3(0.4, 0.0, 0.9)
	dog.position += Vector3(0.4, 0.0, 0.9)
	camera_rig.distance = camera_rig.min_distance
	player.play(&"walk")
	player.seek(player.get_animation(&"walk").length * 0.435, true)
	player.pause()
	await create_timer(0.55).timeout
	var success := _save_shot("beauty_corner_lantern_closeup.png")
	quit(0 if success else 1)



func _save_shot(filename: String) -> bool:
	# Render twice so environment and post-processing have a completed frame.
	RenderingServer.force_draw()
	RenderingServer.force_draw()
	var picture := root.get_texture().get_image()
	if picture == null or picture.get_size() != Vector2i(1280, 720):
		push_error("Expected a 1280x720 viewport capture for %s." % filename)
		return false
	var path := SHOT_DIR + filename
	var result := picture.save_png(path)
	if result != OK:
		push_error("Could not save %s: %s." % [path, error_string(result)])
		return false
	print(ProjectSettings.globalize_path(path))
	return true
