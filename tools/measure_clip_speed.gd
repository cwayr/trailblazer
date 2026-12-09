extends SceneTree
## Run after importing: godot --headless --path . --script tools/measure_clip_speed.gd

const SAMPLE_HZ := 120.0
const CONTACT_HEIGHT_FRACTION := 0.32
const MAX_DOG_PAW_SPREAD := 0.15
const MODELS := {
	"ranger": {
		"clips": ["walk", "walk_chilled"],
		"feet": ["ball_l", "ball_r"],
	},
	"dog": {
		"clips": ["trot", "sniff_track"],
		"feet": ["FF.L", "FF.R", "FFB.L", "FFB.R"],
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
			_measure_clip(rig, player, clip, root_bone, feet, model_name == "dog")
		model.free()
	quit(1 if _failed else 0)


func _measure_clip(rig: Skeleton3D, player: AnimationPlayer, clip: String,
		root_bone: int, feet: Array[int], check_paw_spread: bool) -> void:
	var length := player.get_animation(clip).length
	var sample_count := roundi(length * SAMPLE_HZ)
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
	var travel := 0.0
	var duration := 0.0
	var weighted_fit := 0.0
	var speeds: Array[float] = []
	var fits: Array[float] = []
	for foot in feet.size():
		var stance := _measure_stance(paths[foot], step)
		if stance.y <= 0.0:
			push_error("No stance phase detected for %s on %s." % [rig.get_bone_name(feet[foot]), clip])
			_failed = true
			return
		var speed := stance.x / stance.y
		print("  %s: %.3f m / %.3f s = %.3f m/s, fit %.3f m/s" %
			[rig.get_bone_name(feet[foot]), stance.x, stance.y, speed, stance.z])
		speeds.append(speed)
		fits.append(stance.z)
		travel += stance.x
		duration += stance.y
		weighted_fit += stance.z * stance.y
	var median := _median(speeds)
	var spread := (speeds[-1] - speeds[0]) / median
	var weighted_speed := travel / duration
	print("%s: median %.3f m/s, range %.3f–%.3f m/s (%.1f%% spread), median fit %.3f m/s" %
		[clip, median, speeds.front(), speeds.back(), spread * 100.0, _median(fits)])
	print("  pooled stance travel/time %.3f m/s, pooled fit %.3f m/s, stride %.3f m per %.3f s loop" %
		[weighted_speed, weighted_fit / duration, (median if check_paw_spread else weighted_speed) * length, length])
	if check_paw_spread and spread > MAX_DOG_PAW_SPREAD:
		push_error("%s deforming-paw speed spread %.1f%% exceeds %.0f%%." %
			[clip, spread * 100.0, MAX_DOG_PAW_SPREAD * 100.0])
		_failed = true


func _median(values: Array[float]) -> float:
	values.sort()
	@warning_ignore("integer_division")
	var middle := values.size() / 2
	return values[middle] if values.size() % 2 == 1 else (values[middle - 1] + values[middle]) * 0.5



func _measure_stance(path: PackedVector3Array, step: float) -> Vector3:
	var low := INF
	var high := -INF
	for point in path:
		low = minf(low, point.y)
		high = maxf(high, point.y)
	var contact_y := lerpf(low, high, CONTACT_HEIGHT_FRACTION)
	# Find the longest low rearward run, including contact across the loop seam.
	var start := 0
	var run := 0
	var best_start := 0
	var best_run := 0
	for i in path.size() * 2:
		var a := path[i % path.size()]
		var b := path[(i + 1) % path.size()]
		if maxf(a.y, b.y) <= contact_y and b.z > a.z:
			if run == 0:
				start = i
			run += 1
			if run > best_run:
				best_start = start
				best_run = run
		else:
			run = 0

	if best_run == 0:
		return Vector3.ZERO
	# Compare endpoint displacement/duration with the least-squares slope
	# over the same window, so the estimate includes the stance pacing.
	var travel := path[(best_start + best_run) % path.size()].z - path[best_start % path.size()].z
	var covariance := 0.0
	var time_variance := 0.0
	for i in best_run + 1:
		var time := (i - best_run * 0.5) * step
		covariance += time * path[(best_start + i) % path.size()].z
		time_variance += time * time
	return Vector3(travel, best_run * step, covariance / time_variance)
