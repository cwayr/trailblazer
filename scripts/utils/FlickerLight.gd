class_name FlickerLight
extends OmniLight3D

@export var base_energy: float = 2.4
@export var flicker_ratio: float = 0.08
@export var flicker_speed: float = 5.5

var _phase: float = 0.0
var _dim_multiplier: float = 1.0

func _ready() -> void:
	_phase = randf() * TAU
	light_color = Color("#FFB35C")
	omni_range = 7.5
	omni_attenuation = 1.35
	light_energy = base_energy

func set_dim_multiplier(mult: float) -> void:
	_dim_multiplier = clampf(mult, 0.15, 1.5)

func _process(delta: float) -> void:
	_phase += delta * flicker_speed
	var wave := sin(_phase) * 0.65 + sin(_phase * 2.37 + 1.1) * 0.35
	light_energy = base_energy * _dim_multiplier * (1.0 + wave * flicker_ratio)
