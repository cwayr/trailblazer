class_name DialogueBox
extends CanvasLayer

signal dialogue_finished()

var _card: PanelContainer
var _speaker_label: Label
var _body_label: Label
var _hint_label: Label

var _lines: PackedStringArray = PackedStringArray()
var _index: int = 0
var is_open: bool = false

func _ready() -> void:
	_build_card()

func _build_card() -> void:
	_card = PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color("#EFE6D5")
	style.border_color = Color("#2E3238")
	style.set_border_width_all(3)
	style.set_corner_radius_all(14)
	style.content_margin_left = 24
	style.content_margin_right = 24
	style.content_margin_top = 16
	style.content_margin_bottom = 14
	_card.add_theme_stylebox_override("panel", style)

	_card.anchor_left = 0.5
	_card.anchor_right = 0.5
	_card.anchor_top = 1.0
	_card.anchor_bottom = 1.0
	_card.offset_left = -320.0
	_card.offset_right = 320.0
	_card.offset_top = -172.0
	_card.offset_bottom = -28.0
	_card.visible = false
	add_child(_card)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 8)
	_card.add_child(vbox)

	_speaker_label = Label.new()
	_speaker_label.add_theme_color_override("font_color", Color("#5C4A3B"))
	_speaker_label.add_theme_font_size_override("font_size", 15)
	vbox.add_child(_speaker_label)

	_body_label = Label.new()
	_body_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_body_label.add_theme_color_override("font_color", Color("#2E3238"))
	_body_label.add_theme_font_size_override("font_size", 18)
	_body_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(_body_label)

	_hint_label = Label.new()
	_hint_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_hint_label.add_theme_color_override("font_color", Color("#5A6573"))
	_hint_label.add_theme_font_size_override("font_size", 12)
	_hint_label.text = "[E / Space / Click] Continue"
	vbox.add_child(_hint_label)

func open_dialogue(speaker: String, lines: PackedStringArray) -> void:
	if lines.is_empty():
		return
	_speaker_label.text = speaker
	_lines = lines
	_index = 0
	is_open = true
	_card.visible = true
	_show_current_line()

func _show_current_line() -> void:
	_body_label.text = _lines[_index]
	_hint_label.text = "[E / Space / Click] Finish" if _index == _lines.size() - 1 else "[E / Space / Click] Continue (%d/%d)" % [_index + 1, _lines.size()]
	AudioSynth.play_one_shot(self, AudioSynth.get_dialogue_tap(), "SFX_Foley", -5.0, randf_range(0.95, 1.05))

func _input(event: InputEvent) -> void:
	if not is_open:
		return
	var advance := false
	if event.is_action_pressed("interact") or event.is_action_pressed("ui_accept"):
		advance = true
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		advance = true
	if advance:
		get_viewport().set_input_as_handled()
		_index += 1
		if _index >= _lines.size():
			is_open = false
			_card.visible = false
			dialogue_finished.emit()
		else:
			_show_current_line()
