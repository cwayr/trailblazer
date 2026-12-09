extends SceneTree
## Run after importing: godot --headless --path . --script tools/measure_clip_speed.gd

const SAMPLE_HZ := 24.0
const MAX_MARKER_SPREAD := 0.15
const MODELS := {
	"ranger": {
		"clips": ["walk", "walk_chilled"],
		"feet": ["ball_l", "ball_r"],
		"contact_windows_mm": [2, 12],
	},
	"dog": {
		"clips": ["trot", "sniff_track"],
		"feet": ["FF.L", "FF.R", "FFB.L", "FFB.R"],
		"contact_windows_mm": [2],
	},
}


var _failed := false


func _initialize() -> void:
	_measure.call_deferred()


func _measure() -> void:
	for model_name in MODELS:
		var packed := load("res://assets/models/char_%s.glb" % model_name) as PackedScene
		if packed == null:
			quit(1)
			return
		var model := packed.instantiate() as Node3D
		root.add_child(model)
		var rig := model.find_child("Skeleton3D", true, false) as Skeleton3D
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if rig == null or player == null:
			push_error("Missing Skeleton3D or AnimationPlayer on %s." % model_name)
			quit(1)
			return
		var root_bone := rig.find_bone("root")
		var feet: Array[int] = []
		for foot in MODELS[model_name].feet:
			feet.append(rig.find_bone(foot))
		if root_bone < 0 or feet.has(-1):
			push_error("Missing root or stance bone on %s." % model_name)
			quit(1)
			return
		for clip in MODELS[model_name].clips:
			if not player.has_animation(clip):
				push_error("Missing clip %s on %s." % [clip, model_name])
				quit(1)
				return
			_measure_clip(rig, player, clip, root_bone, feet, MODELS[model_name].contact_windows_mm)
		model.free()
	quit(1 if _failed else 0)


func _measure_clip(rig: Skeleton3D, player: AnimationPlayer, clip: String,
		root_bone: int, feet: Array[int], windows_mm: Array) -> void:
	var length := player.get_animation(clip).length
	var sample_count := maxi(2, roundi(length * SAMPLE_HZ))
	var step := length / sample_count
	var paths: Array[PackedVector3Array] = []
	for _foot in feet:
		paths.append(PackedVector3Array())
	player.play(clip)
	for i in sample_count:
		player.seek(i * step, true)
		# Subtract the animated root translation in rig space. Both rigs face -Z,
		# so a planted foot travels in +Z while the model plays in place.
		var root_pose := rig.get_bone_global_pose(root_bone).origin
		for foot in feet.size():
			var relative := rig.get_bone_global_pose(feet[foot]).origin - root_pose
			paths[foot].append(rig.global_basis * relative)
	print("%s: %d frames at 24 fps / %.3f s" % [clip, sample_count, length])
	for window_mm: int in windows_mm:
		print("  %d mm contact window" % window_mm)
		_report_window(rig, feet, paths, step, clip, window_mm)


func _report_window(rig: Skeleton3D, feet: Array[int], paths: Array[PackedVector3Array],
		step: float, clip: String, window_mm: int) -> void:
	var speeds: Array[float] = []
	for foot in feet.size():
		var stance := _measure_stance(paths[foot], step, window_mm / 1000.0)
		if stance.y <= 0.0:
			push_error("No stance phase detected for %s on %s." % [rig.get_bone_name(feet[foot]), clip])
			_failed = true
			return
		var speed := stance.x / stance.y
		print("    %s: %.3f m / %.3f s = %.3f m/s" %
			[rig.get_bone_name(feet[foot]), stance.x, stance.y, speed])
		speeds.append(speed)
	var median := _median(speeds)
	var spread := (speeds[-1] - speeds[0]) / median
	print("    Median %.3f m/s, range %.3f–%.3f m/s (%.1f%% spread), stride %.3f m/loop" %
		[median, speeds.front(), speeds.back(), spread * 100.0, median * step * paths[0].size()])
	if spread > MAX_MARKER_SPREAD:
		push_error("%s stance-marker speed spread %.1f%% exceeds %.0f%%." %
			[clip, spread * 100.0, MAX_MARKER_SPREAD * 100.0])
		_failed = true


func _median(values: Array[float]) -> float:
	values.sort()
	@warning_ignore("integer_division")
	var middle := values.size() / 2
	return values[middle] if values.size() % 2 == 1 else (values[middle - 1] + values[middle]) * 0.5


func _measure_stance(path: PackedVector3Array, step: float, window_m: float) -> Vector2:
	var low := INF
	for point in path:
		low = minf(low, point.y)
	var contact_y := low + window_m
	var travel := 0.0
	var duration := 0.0
	# Include every low interval, even across the loop seam. Keeping slow or
	# briefly reversing contact samples makes the result comparable to the art tool.
	for i in path.size():
		var a := path[i]
		var b := path[(i + 1) % path.size()]
		if maxf(a.y, b.y) <= contact_y:
			travel += absf(b.z - a.z)
			duration += step
	return Vector2(travel, duration)
