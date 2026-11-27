class_name BuildableData
extends Resource

enum PlacementMode {
	SPLINE,
	WATER_SHALLOW,
	GROUND_SLOPE,
	FLAT_CLEARING,
}

@export var id: String = ""
@export var display_name: String = ""
@export var pack_cost: int = 0
@export var placement_mode: PlacementMode = PlacementMode.GROUND_SLOPE
@export var max_slope_deg: float = 20.0
@export var clearing_radius: float = 0.0
@export var description: String = ""
