class_name HudPackCharges
extends CanvasLayer

var _slots: Array[PanelContainer] = []
var _filled_style: StyleBoxFlat
var _empty_style: StyleBoxFlat
var _chill_vignette: ColorRect
var _retreat_overlay: ColorRect
var _prompt_panel: PanelContainer
var _prompt_label: Label
var _build_panel: PanelContainer
var _build_title: Label
var _build_hint: Label
var _toast_label: Label
var _toast_tween: Tween

func _ready() -> void:
	_init_styles()
	_build_ui()

func _init_styles() -> void:
	_filled_style = StyleBoxFlat.new()
	_filled_style.bg_color = Color("#EFE6D5")
	_filled_style.border_color = Color("#2E3238")
	_filled_style.set_border_width_all(2)
	_filled_style.set_corner_radius_all(6)

	_empty_style = StyleBoxFlat.new()
	_empty_style.bg_color = Color(0.18, 0.20, 0.22, 0.45)
	_empty_style.border_color = Color("#5A6573")
	_empty_style.set_border_width_all(2)
	_empty_style.set_corner_radius_all(6)

func _build_ui() -> void:
	# Subtle cool screen-edge vignette when warmth < 40 (alpha 0.0 .. 0.35)
	_chill_vignette = ColorRect.new()
	_chill_vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	_chill_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chill_vignette.color = Color(0.247, 0.302, 0.388, 0.0) # #3F4D63 Rain & Dusk Shadow Tint
	add_child(_chill_vignette)

	# Warm amber fade overlay for Warm Retreat (no death)
	_retreat_overlay = ColorRect.new()
	_retreat_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_retreat_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_retreat_overlay.color = Color(0.95, 0.72, 0.40, 0.0)
	add_child(_retreat_overlay)

	# Bottom-left Pack Charges (3 small physical bundle slots — no health/hunger/minimap!)
	var pack_box := HBoxContainer.new()
	pack_box.anchor_left = 0.0
	pack_box.anchor_right = 0.0
	pack_box.anchor_top = 1.0
	pack_box.anchor_bottom = 1.0
	pack_box.offset_left = 24.0
	pack_box.offset_top = -66.0
	pack_box.offset_right = 210.0
	pack_box.offset_bottom = -22.0
	pack_box.add_theme_constant_override("separation", 8)
	pack_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(pack_box)

	for i in range(3):
		var slot := PanelContainer.new()
		slot.custom_minimum_size = Vector2(36, 40)
		slot.add_theme_stylebox_override("panel", _filled_style)
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		# Inner waxed-cord strap bar so it reads like a tactile bundle
		var strap := ColorRect.new()
		strap.color = Color("#8C735B")
		strap.custom_minimum_size = Vector2(24, 6)
		strap.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		strap.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		strap.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.add_child(strap)
		pack_box.add_child(slot)
		_slots.append(slot)

	# Quiet interaction prompt pill (bottom-center, hidden unless near interactable)
	_prompt_panel = PanelContainer.new()
	var pill := StyleBoxFlat.new()
	pill.bg_color = Color(0.937, 0.902, 0.835, 0.92) # #EFE6D5
	pill.border_color = Color("#2E3238")
	pill.set_border_width_all(2)
	pill.set_corner_radius_all(8)
	pill.content_margin_left = 14
	pill.content_margin_right = 14
	pill.content_margin_top = 6
	pill.content_margin_bottom = 6
	_prompt_panel.add_theme_stylebox_override("panel", pill)
	_prompt_panel.anchor_left = 0.5
	_prompt_panel.anchor_right = 0.5
	_prompt_panel.anchor_top = 1.0
	_prompt_panel.anchor_bottom = 1.0
	_prompt_panel.offset_left = -150.0
	_prompt_panel.offset_right = 150.0
	_prompt_panel.offset_top = -108.0
	_prompt_panel.offset_bottom = -70.0
	_prompt_panel.visible = false
	_prompt_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_prompt_panel)

	_prompt_label = Label.new()
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.add_theme_color_override("font_color", Color("#2E3238"))
	_prompt_label.add_theme_font_size_override("font_size", 15)
	_prompt_panel.add_child(_prompt_label)

	# Build Mode tool strip (visible ONLY while in Build Mode)
	_build_panel = PanelContainer.new()
	_build_panel.add_theme_stylebox_override("panel", pill.duplicate())
	_build_panel.anchor_left = 0.5
	_build_panel.anchor_right = 0.5
	_build_panel.anchor_top = 1.0
	_build_panel.anchor_bottom = 1.0
	_build_panel.offset_left = -250.0
	_build_panel.offset_right = 250.0
	_build_panel.offset_top = -84.0
	_build_panel.offset_bottom = -20.0
	_build_panel.visible = false
	_build_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_build_panel)

	var bvbox := VBoxContainer.new()
	bvbox.alignment = BoxContainer.ALIGNMENT_CENTER
	bvbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_panel.add_child(bvbox)

	_build_title = Label.new()
	_build_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_build_title.add_theme_color_override("font_color", Color("#2E3238"))
	_build_title.add_theme_font_size_override("font_size", 16)
	bvbox.add_child(_build_title)

	_build_hint = Label.new()
	_build_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_build_hint.add_theme_color_override("font_color", Color("#5C4A3B"))
	_build_hint.add_theme_font_size_override("font_size", 12)
	bvbox.add_child(_build_hint)

	# Quiet transient toast (top-center, fades out quickly for mood/save feedback)
	_toast_label = Label.new()
	_toast_label.anchor_left = 0.5
	_toast_label.anchor_right = 0.5
	_toast_label.anchor_top = 0.0
	_toast_label.anchor_bottom = 0.0
	_toast_label.offset_left = -220.0
	_toast_label.offset_right = 220.0
	_toast_label.offset_top = 18.0
	_toast_label.offset_bottom = 46.0
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.add_theme_color_override("font_color", Color("#EFE6D5"))
	_toast_label.add_theme_color_override("font_shadow_color", Color(0.18, 0.20, 0.22, 0.75))
	_toast_label.add_theme_constant_override("shadow_offset_x", 1)
	_toast_label.add_theme_constant_override("shadow_offset_y", 1)
	_toast_label.add_theme_font_size_override("font_size", 15)
	_toast_label.modulate.a = 0.0
	_toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_toast_label)

func set_pack_charges(current: int, _maximum: int) -> void:
	for i in range(_slots.size()):
		var filled := i < current
		_slots[i].add_theme_stylebox_override("panel", _filled_style if filled else _empty_style)
		if _slots[i].get_child_count() > 0:
			(_slots[i].get_child(0) as ColorRect).visible = filled

func set_warmth(warmth: float) -> void:
	# Subtle cool vignette alpha 0.0 to 0.35 below 40 warmth
	var alpha := 0.0
	if warmth < 40.0:
		alpha = clampf((40.0 - warmth) / 40.0, 0.0, 1.0) * 0.35
	_chill_vignette.color.a = alpha

func set_interact_prompt(prompt: String) -> void:
	if prompt.is_empty():
		_prompt_panel.visible = false
	else:
		_prompt_label.text = "[E] " + prompt
		_prompt_panel.visible = true

func set_build_mode(active: bool, tool: BuildableData = null) -> void:
	_build_panel.visible = active
	if active and tool != null:
		update_build_tool(tool)

func update_build_tool(tool: BuildableData) -> void:
	var cost_txt := "Free" if tool.pack_cost == 0 else ("%d Charge" % tool.pack_cost if tool.pack_cost == 1 else "%d Charges" % tool.pack_cost)
	_build_title.text = "%s  (%s)" % [tool.display_name, cost_txt]
	_build_hint.text = "%s  |  [1/2] Cycle  [Z/X] Rotate  [LMB] Place  [B/Esc] Exit" % tool.description

func show_toast(msg: String) -> void:
	_toast_label.text = msg
	if _toast_tween != null and _toast_tween.is_valid():
		_toast_tween.kill()
	_toast_label.modulate.a = 0.0
	_toast_tween = create_tween()
	_toast_tween.tween_property(_toast_label, "modulate:a", 0.95, 0.25)
	_toast_tween.tween_interval(1.8)
	_toast_tween.tween_property(_toast_label, "modulate:a", 0.0, 0.55)

func play_warm_retreat_fade(on_midpoint: Callable) -> void:
	var tw := create_tween()
	tw.tween_property(_retreat_overlay, "color:a", 0.96, 1.2).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(on_midpoint)
	tw.tween_interval(0.35)
	tw.tween_property(_retreat_overlay, "color:a", 0.0, 0.9).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
