class_name AudioSynth
extends RefCounted

const SAMPLE_RATE := 22050

static var _cache: Dictionary = {}

static func _make_wav(samples: PackedFloat32Array, loop: bool = false) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in range(samples.size()):
		var v := int(clampf(samples[i], -1.0, 1.0) * 32767.0)
		data[i * 2] = v & 0xFF
		data[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = SAMPLE_RATE
	wav.stereo = false
	wav.data = data
	if loop:
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = samples.size()
	return wav

## Looping warm rain / coastal wind noise for Ambient_Weather bus
static func get_rain_loop() -> AudioStreamWAV:
	if _cache.has("rain"):
		return _cache["rain"]
	var rng := RandomNumberGenerator.new()
	rng.seed = 4242
	var n := SAMPLE_RATE * 3
	var samples := PackedFloat32Array()
	samples.resize(n)
	var lp := 0.0
	for i in range(n):
		var white := rng.randf_range(-1.0, 1.0)
		lp = lp * 0.65 + white * 0.35
		# Soft raindrop ticks
		var drop := 0.0
		if rng.randf() < 0.0025:
			drop = rng.randf_range(-0.35, 0.35)
		samples[i] = (lp * 0.42 + drop) * 0.55
	var wav := _make_wav(samples, true)
	_cache["rain"] = wav
	return wav

## Looping cozy hearth crackle for SFX_Foley bus
static func get_hearth_loop() -> AudioStreamWAV:
	if _cache.has("hearth"):
		return _cache["hearth"]
	var rng := RandomNumberGenerator.new()
	rng.seed = 9001
	var n := SAMPLE_RATE * 2
	var samples := PackedFloat32Array()
	samples.resize(n)
	var lp := 0.0
	for i in range(n):
		var white := rng.randf_range(-1.0, 1.0)
		lp = lp * 0.92 + white * 0.08
		var pop := 0.0
		if rng.randf() < 0.0012:
			pop = rng.randf_range(0.35, 0.75) * (1.0 if rng.randf() > 0.5 else -1.0)
		samples[i] = clampf(lp * 0.45 + pop * 0.45, -0.9, 0.9) * 0.45
	var wav := _make_wav(samples, true)
	_cache["hearth"] = wav
	return wav

## Warm two-note dog whistle
static func get_whistle() -> AudioStreamWAV:
	if _cache.has("whistle"):
		return _cache["whistle"]
	var dur := 0.34
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	var phase := 0.0
	for i in range(n):
		var t := float(i) / float(n)
		var freq := lerpf(1180.0, 1520.0, smoothstep(0.15, 0.65, t))
		var env := sin(PI * t) * (1.0 - 0.15 * t)
		phase += TAU * freq / float(SAMPLE_RATE)
		samples[i] = (sin(phase) * 0.8 + sin(phase * 2.0) * 0.12) * env * 0.32
	var wav := _make_wav(samples, false)
	_cache["whistle"] = wav
	return wav

## Friendly chunky dog bark
static func get_dog_bark() -> AudioStreamWAV:
	if _cache.has("bark"):
		return _cache["bark"]
	var dur := 0.18
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	var phase := 0.0
	for i in range(n):
		var t := float(i) / float(n)
		var freq := lerpf(320.0, 175.0, t)
		var env := pow(sin(PI * t), 0.7)
		phase += TAU * freq / float(SAMPLE_RATE)
		samples[i] = clampf((sin(phase) + 0.4 * sin(phase * 2.0) + 0.2 * sin(phase * 3.0)) * env * 0.32, -0.9, 0.9)
	var wav := _make_wav(samples, false)
	_cache["bark"] = wav
	return wav

## Heavy wooden clunk on build placement
static func get_wood_clunk() -> AudioStreamWAV:
	if _cache.has("clunk"):
		return _cache["clunk"]
	var dur := 0.16
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	var rng := RandomNumberGenerator.new()
	rng.seed = 33
	for i in range(n):
		var t := float(i) / float(SAMPLE_RATE)
		var env := exp(-t * 28.0)
		var body := sin(TAU * 155.0 * t) * 0.65 + sin(TAU * 285.0 * t) * 0.25
		var knock := rng.randf_range(-0.3, 0.3) * exp(-t * 75.0)
		samples[i] = (body + knock) * env * 0.55
	var wav := _make_wav(samples, false)
	_cache["clunk"] = wav
	return wav

## Dry iron flint tink for lanterns
static func get_iron_tink() -> AudioStreamWAV:
	if _cache.has("tink"):
		return _cache["tink"]
	var dur := 0.22
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	for i in range(n):
		var t := float(i) / float(SAMPLE_RATE)
		var env := exp(-t * 18.0)
		var s := sin(TAU * 1420.0 * t) * 0.45 + sin(TAU * 2180.0 * t) * 0.35 + sin(TAU * 3190.0 * t) * 0.18
		samples[i] = s * env * 0.35
	var wav := _make_wav(samples, false)
	_cache["tink"] = wav
	return wav

## Soft warm chime on Pack Charge refill or Craftsperson reconnect
static func get_warm_chime() -> AudioStreamWAV:
	if _cache.has("chime"):
		return _cache["chime"]
	var dur := 0.55
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	for i in range(n):
		var t := float(i) / float(SAMPLE_RATE)
		var e1 := exp(-t * 6.0)
		var e2 := exp(-maxf(0.0, t - 0.10) * 6.5) if t > 0.10 else 0.0
		var s := sin(TAU * 523.25 * t) * e1 * 0.4 + sin(TAU * 659.25 * t) * e2 * 0.4
		samples[i] = s * 0.38
	var wav := _make_wav(samples, false)
	_cache["chime"] = wav
	return wav

## Subtle wooden-tap for dialogue beats
static func get_dialogue_tap() -> AudioStreamWAV:
	if _cache.has("tap"):
		return _cache["tap"]
	var dur := 0.06
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	for i in range(n):
		var t := float(i) / float(SAMPLE_RATE)
		var env := exp(-t * 55.0)
		samples[i] = sin(TAU * 420.0 * t) * env * 0.3
	var wav := _make_wav(samples, false)
	_cache["tap"] = wav
	return wav

## Footstep sound (kind: "grass", "gravel", "water")
static func get_footstep(kind: String) -> AudioStreamWAV:
	var key := "step_" + kind
	if _cache.has(key):
		return _cache[key]
	var dur := 0.11 if kind == "water" else 0.075
	var n := int(SAMPLE_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(key)
	var lp := 0.0
	for i in range(n):
		var t := float(i) / float(SAMPLE_RATE)
		var white := rng.randf_range(-1.0, 1.0)
		var env := exp(-t * (22.0 if kind == "water" else 42.0))
		if kind == "water":
			lp = lp * 0.45 + white * 0.55
			samples[i] = lp * env * 0.32
		elif kind == "gravel":
			lp = lp * 0.25 + white * 0.75
			samples[i] = (lp * 0.7 + sin(TAU * 180.0 * t) * 0.3) * env * 0.26
		else:
			lp = lp * 0.75 + white * 0.25
			samples[i] = lp * env * 0.22
	var wav := _make_wav(samples, false)
	_cache[key] = wav
	return wav

static func play_one_shot(parent: Node, stream: AudioStream, bus: String = "SFX_Foley", volume_db: float = -4.0, pitch_scale: float = 1.0) -> void:
	var asp := AudioStreamPlayer.new()
	asp.stream = stream
	asp.bus = bus
	asp.volume_db = volume_db
	asp.pitch_scale = pitch_scale
	parent.add_child(asp)
	asp.finished.connect(asp.queue_free)
	asp.play()
