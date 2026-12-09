@tool
class_name MatteProp
extends Node3D

## Visual root for a Beauty Corner prop. Physics lives on sibling bodies,
## never on the imported mesh.

func _ready() -> void:
	var visual := get_node_or_null("Visual")
	MatteSurfaceLibrary.apply(visual if visual != null else self)
	if Engine.is_editor_hint():
		return
	var interact := get_node_or_null("Interact") as Area3D
	if interact != null and not interact.has_meta("interact_target"):
		interact.set_meta("interact_target", self)
