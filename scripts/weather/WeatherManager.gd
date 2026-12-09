class_name WeatherManager
extends Node3D

signal mood_changed(preset: WeatherPreset)

const AUTO_CYCLE_SECONDS := 50.0
const TRANSITION_SECONDS := 4.5

@export var auto_cycle_enabled: bool = true

var presets: Array[WeatherPreset] = []
var current_index: int = 0
var _cycle_timer: float = 0.0
var _blend_t: float = 1.0
var _from_preset: WeatherPreset
var _to_preset: WeatherPreset

var world_env: WorldEnvironment
var env: Environment
var sky_mat: ProceduralSkyMaterial
var sun_light: DirectionalLight3D
var rain_particles: GPUParticles3D
var rain_process_mat: ParticleProcessMaterial
var rain_audio: AudioStreamPlayer
var _muffle_tween: Tween

var follow_target: Node3D
var island_terrain: IslandTerrain
var current_warmth_drain: float = 0.0
var is_raining: bool = false

func _ready() -> void:
	_build_presets()
	_build_environment_and_sun()
	_build_rain_particles()
	_build_rain_audio()

	_from_preset = presets[0]
	_to_preset = presets[0]
	_apply_interpolated(_from_preset, _to_preset, 1.0)

func _build_presets() -> void:
	# 0: Sunny Morning
	var sunny := WeatherPreset.new()
	sunny.id = "sunny_morning"
	sunny.display_name = "Sunny Morning"
	sunny.sun_color = Color("#FFF1D6")
	sunny.sun_energy = 1.2
	sunny.sun_pitch_deg = -48.0
	sunny.sun_yaw_deg = -35.0
	sunny.sky_top_color = Color("#7C9BB5")
	sunny.sky_horizon_color = Color("#EFE4CE")
	sunny.ground_color = Color("#4A5568")
	sunny.ambient_color = Color("#EFE4CE")
	sunny.ambient_energy = 0.72
	sunny.fog_color = Color("#DDD7C9")
	sunny.fog_density = 0.004
	sunny.rain_intensity = 0.0
	sunny.rain_angle_deg = 0.0
	sunny.wind_strength = 0.035
	sunny.wetness = 0.0
	sunny.warmth_drain_per_sec = 0.0
	sunny.is_dusk = false

	# 1: Overcast Drizzle
	var drizzle := WeatherPreset.new()
	drizzle.id = "overcast_drizzle"
	drizzle.display_name = "Overcast Drizzle"
	drizzle.sun_color = Color("#C8D4E0")
	drizzle.sun_energy = 0.65
	drizzle.sun_pitch_deg = -52.0
	drizzle.sun_yaw_deg = -25.0
	drizzle.sky_top_color = Color("#637487")
	drizzle.sky_horizon_color = Color("#7C8C9E")
	drizzle.ground_color = Color("#3F4D63")
	drizzle.ambient_color = Color("#7C8C9E")
	drizzle.ambient_energy = 0.62
	drizzle.fog_color = Color("#7C8C9E")
	drizzle.fog_density = 0.012
	drizzle.rain_intensity = 0.45
	drizzle.rain_angle_deg = 6.0
	drizzle.wind_strength = 0.065
	drizzle.wetness = 0.55
	drizzle.warmth_drain_per_sec = -1.5
	drizzle.is_dusk = false

	# 2: Coastal Squall
	var squall := WeatherPreset.new()
	squall.id = "coastal_squall"
	squall.display_name = "Coastal Squall"
	squall.sun_color = Color("#8EA2B8")
	squall.sun_energy = 0.35
	squall.sun_pitch_deg = -55.0
	squall.sun_yaw_deg = -20.0
	squall.sky_top_color = Color("#2E3A4D")
	squall.sky_horizon_color = Color("#3F4D63")
	squall.ground_color = Color("#2A3444")
	squall.ambient_color = Color("#3F4D63")
	squall.ambient_energy = 0.50
	squall.fog_color = Color("#3F4D63")
	squall.fog_density = 0.022
	squall.rain_intensity = 1.0
	squall.rain_angle_deg = 24.0
	squall.wind_strength = 0.16
	squall.wetness = 1.0
	squall.warmth_drain_per_sec = -4.0
	squall.is_dusk = false

	# 3: Lantern-Lit Dusk
	var dusk := WeatherPreset.new()
	dusk.id = "lantern_dusk"
	dusk.display_name = "Lantern-Lit Dusk"
	dusk.sun_color = Color("#E89A68")
	dusk.sun_energy = 0.36
	dusk.sun_pitch_deg = -16.0
	dusk.sun_yaw_deg = -68.0
	dusk.sky_top_color = Color("#1F283D")
	dusk.sky_horizon_color = Color("#2D3952")
	dusk.ground_color = Color("#242E42")
	dusk.ambient_color = Color("#384661")
	dusk.ambient_energy = 0.42
	dusk.fog_color = Color("#2D3952")
	dusk.fog_density = 0.015
	dusk.rain_intensity = 0.0
	dusk.rain_angle_deg = 0.0
	dusk.wind_strength = 0.045
	dusk.wetness = 0.25
	dusk.warmth_drain_per_sec = -1.0
	dusk.is_dusk = true

	presets = [sunny, drizzle, squall, dusk]

func _build_environment_and_sun() -> void:
	world_env = WorldEnvironment.new()
	world_env.name = "WorldEnvironment"
	env = Environment.new()

	sky_mat = ProceduralSkyMaterial.new()
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky

	# AgX tonemapping (design-spec.md Section 3)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0

	# SSAO enabled, SDFGI strictly disabled!
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 2.0
	env.sdfgi_enabled = false

	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.85

	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_density = 0.004

	world_env.environment = env
	add_child(world_env)

	sun_light = DirectionalLight3D.new()
	sun_light.name = "DirectionalSun"
	sun_light.shadow_enabled = true
	sun_light.shadow_blur = 2.5
	sun_light.directional_shadow_max_distance = 70.0
	add_child(sun_light)

func _build_rain_particles() -> void:
	rain_particles = GPUParticles3D.new()
	rain_particles.name = "RainParticles"
	rain_particles.amount = 360
	rain_particles.lifetime = 0.95
	rain_particles.emitting = false
	rain_particles.visibility_aabb = AABB(Vector3(-18, -14, -18), Vector3(36, 20, 36))

	rain_process_mat = ParticleProcessMaterial.new()
	rain_process_mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	rain_process_mat.emission_box_extents = Vector3(14.0, 0.4, 14.0)
	rain_process_mat.direction = Vector3(0.15, -1.0, 0.05)
	rain_process_mat.spread = 3.0
	rain_process_mat.initial_velocity_min = 14.0
	rain_process_mat.initial_velocity_max = 18.0
	rain_process_mat.gravity = Vector3(0.0, -4.0, 0.0)
	rain_particles.process_material = rain_process_mat

	# Thin matte rain streak mesh
	var bm := BoxMesh.new()
	bm.size = Vector3(0.025, 0.55, 0.025)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.82, 0.87, 0.92, 0.42)
	bm.material = mat
	rain_particles.draw_pass_1 = bm
	rain_particles.position = Vector3(0.0, 12.0, 0.0)
	add_child(rain_particles)

func _build_rain_audio() -> void:
	rain_audio = AudioStreamPlayer.new()
	rain_audio.name = "AmbientWeatherRain"
	rain_audio.stream = AudioSynth.get_rain_loop()
	rain_audio.bus = "Ambient_Weather"
	rain_audio.volume_db = -60.0
	rain_audio.autoplay = true
	add_child(rain_audio)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_cycle_weather"):
		cycle_mood(true)

func cycle_mood(fast: bool = false) -> void:
	_cycle_timer = 0.0
	_from_preset = presets[current_index]
	current_index = (current_index + 1) % presets.size()
	_to_preset = presets[current_index]
	_blend_t = 0.75 if fast else 0.0
	mood_changed.emit(_to_preset)

func set_shelter_muffle(in_shelter: bool) -> void:
	var bus_idx := AudioServer.get_bus_index("Ambient_Weather")
	if bus_idx < 0 or AudioServer.get_bus_effect_count(bus_idx) == 0:
		return
	var lpf := AudioServer.get_bus_effect(bus_idx, 0) as AudioEffectLowPassFilter
	if lpf == null:
		return
	if _muffle_tween != null and _muffle_tween.is_valid():
		_muffle_tween.kill()
	_muffle_tween = create_tween()
	var target_hz := 1400.0 if in_shelter else 20000.0
	_muffle_tween.tween_property(lpf, "cutoff_hz", target_hz, 0.4).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)

func _process(delta: float) -> void:
	if follow_target != null:
		rain_particles.global_position = follow_target.global_position + Vector3(0.0, 12.0, 0.0)

	if auto_cycle_enabled:
		_cycle_timer += delta
		if _cycle_timer >= AUTO_CYCLE_SECONDS:
			cycle_mood(false)

	if _blend_t < 1.0:
		_blend_t = minf(1.0, _blend_t + delta / TRANSITION_SECONDS)
		_apply_interpolated(_from_preset, _to_preset, smoothstep(0.0, 1.0, _blend_t))

func _apply_interpolated(a: WeatherPreset, b: WeatherPreset, t: float) -> void:
	sun_light.light_color = a.sun_color.lerp(b.sun_color, t)
	sun_light.light_energy = lerpf(a.sun_energy, b.sun_energy, t)
	sun_light.rotation_degrees = Vector3(
		lerpf(a.sun_pitch_deg, b.sun_pitch_deg, t),
		lerpf(a.sun_yaw_deg, b.sun_yaw_deg, t),
		0.0
	)

	sky_mat.sky_top_color = a.sky_top_color.lerp(b.sky_top_color, t)
	sky_mat.sky_horizon_color = a.sky_horizon_color.lerp(b.sky_horizon_color, t)
	sky_mat.ground_bottom_color = a.ground_color.lerp(b.ground_color, t)
	sky_mat.ground_horizon_color = a.sky_horizon_color.lerp(b.sky_horizon_color, t)

	env.ambient_light_color = a.ambient_color.lerp(b.ambient_color, t)
	env.ambient_light_energy = lerpf(a.ambient_energy, b.ambient_energy, t)
	env.fog_light_color = a.fog_color.lerp(b.fog_color, t)
	env.fog_density = lerpf(a.fog_density, b.fog_density, t)

	var rain_amt := lerpf(a.rain_intensity, b.rain_intensity, t)
	is_raining = rain_amt > 0.12
	rain_particles.emitting = is_raining
	rain_particles.amount_ratio = clampf(rain_amt, 0.05, 1.0)
	var angle_rad := deg_to_rad(lerpf(a.rain_angle_deg, b.rain_angle_deg, t))
	rain_process_mat.direction = Vector3(sin(angle_rad), -cos(angle_rad), 0.08).normalized()
	rain_particles.rotation.z = angle_rad * 0.65

	# Ambient rain sound volume on Ambient_Weather bus
	var target_db := lerpf(-44.0, -3.5, rain_amt) if rain_amt > 0.03 else -60.0
	rain_audio.volume_db = target_db

	# Wind sway & terrain wetness
	var wind := lerpf(a.wind_strength, b.wind_strength, t)
	DioramaMeshBuilder.mat_foliage().set_shader_parameter("wind_strength", wind)
	DioramaMeshBuilder.mat_foliage().set_shader_parameter("wind_speed", lerpf(1.4, 3.6, clampf(wind * 5.0, 0.0, 1.0)))
	if island_terrain != null:
		island_terrain.set_wetness(lerpf(a.wetness, b.wetness, t))

	current_warmth_drain = lerpf(a.warmth_drain_per_sec, b.warmth_drain_per_sec, t)

func get_current_preset() -> WeatherPreset:
	return presets[current_index]
