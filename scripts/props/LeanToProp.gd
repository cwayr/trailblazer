@tool
class_name LeanToProp
extends MatteProp

## Timber lean-to. The frame collider and the interior shelter volume are
## authored on this scene. ShelterHearth supplies the hearth light, crackle,
## and the ShelterHearth reference the ranger already understands; its own
## generated flame mesh and default cylinder are turned off so the glTF
## hearth and this scene's interior box stay in charge.

func _ready() -> void:
	super._ready()
	if Engine.is_editor_hint():
		return
	_bind_hearth_zone()


func _bind_hearth_zone() -> void:
	var hearth := get_node_or_null("Hearth") as ShelterHearth
	var zone := get_node_or_null("ShelterZone") as Area3D
	if hearth == null or zone == null:
		push_warning("LeanToProp: expected Hearth and ShelterZone children on %s." % name)
		return
	zone.set_meta("shelter_hearth", hearth)
	if hearth.area_node != null:
		hearth.area_node.collision_layer = 0
		hearth.area_node.monitoring = false
		hearth.area_node.monitorable = false
	for child in hearth.get_children():
		if child is MeshInstance3D:
			child.visible = false
