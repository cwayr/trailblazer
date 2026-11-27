class_name WeatherPreset
extends Resource

@export var id: String = ""
@export var display_name: String = ""
@export var sun_color: Color = Color("#FFF1D6")
@export var sun_energy: float = 1.2
@export var sun_pitch_deg: float = -48.0
@export var sun_yaw_deg: float = -35.0
@export var sky_top_color: Color = Color("#88A2BA")
@export var sky_horizon_color: Color = Color("#EFE4CE")
@export var ground_color: Color = Color("#4A5568")
@export var ambient_color: Color = Color("#EFE4CE")
@export var ambient_energy: float = 0.75
@export var fog_color: Color = Color("#D6D8DC")
@export var fog_density: float = 0.004
@export var rain_intensity: float = 0.0
@export var rain_angle_deg: float = 0.0
@export var wind_strength: float = 0.04
@export var wetness: float = 0.0
@export var warmth_drain_per_sec: float = 0.0
@export var is_dusk: bool = false
