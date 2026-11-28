class_name MatteSurfaceLibrary
extends RefCounted

## Maps glTF surface names onto the shared matte diorama materials.
## The Beauty Corner meshes ship with an embedded palette copy; wrappers
## replace those surfaces so every prop samples master_palette.png.

const BY_NAME: Dictionary = {
	"matte_world": preload("res://assets/materials/matte_world.tres"),
	"matte_foliage": preload("res://assets/materials/matte_foliage.tres"),
	"matte_iron": preload("res://assets/materials/matte_iron.tres"),
	"matte_flame": preload("res://assets/materials/matte_flame.tres"),
}

static func apply(root: Node) -> void:
	_walk(root)


static func _walk(node: Node) -> void:
	if node is MeshInstance3D:
		_apply_mesh(node as MeshInstance3D)
	for child in node.get_children():
		_walk(child)


static func _apply_mesh(mi: MeshInstance3D) -> void:
	var mesh := mi.mesh
	if mesh == null:
		return
	for i in mesh.get_surface_count():
		var mat_name := _surface_name(mesh, i)
		var shared := _match(mat_name)
		if shared == null:
			push_warning("MatteSurfaceLibrary: no shared material for surface '%s' on %s." % [mat_name, mi.name])
			continue
		mi.set_surface_override_material(i, shared)


static func _surface_name(mesh: Mesh, surface: int) -> String:
	var named := ""
	var mat := mesh.surface_get_material(surface)
	if mat != null:
		named = mat.resource_name
	if named.is_empty():
		named = mesh.surface_get_name(surface)
	return named


static func _match(mat_name: String) -> ShaderMaterial:
	var key := mat_name.strip_edges()
	if BY_NAME.has(key):
		return BY_NAME[key]
	for known in BY_NAME.keys():
		if not key.begins_with(known):
			continue
		var suffix := key.substr(known.length())
		if suffix.is_valid_int():
			return BY_NAME[known]
	return null
