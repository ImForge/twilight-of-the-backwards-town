extends CanvasLayer
# hud.gd - the words on the screen: the E prompt, place names and the controls hint.

var _prompt: Label
var _title: Label
var _small: Label
var _hint: Label
var _count: Label
var _flash: ColorRect
var _tween: Tween


func _ready() -> void:
	_flash = ColorRect.new()
	_flash.color = Color(0.72, 0.5, 0.38, 0)
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_flash)
	_title = _label(40, 0.11, 0.2)
	_small = _label(20, 0.195, 0.25)
	_prompt = _label(22, 0.7, 0.76)
	_count = _label(20, 0.02, 0.07)
	_hint = _label(16, 0.93, 0.98)
	_hint.text = "WASD move    Mouse look    Wheel zoom    Shift run    Space jump    E talk    M music    F2 faster picture    Esc free mouse"
	announce("Twilight of the Backwards Town", "It is always evening here")
	var t := create_tween()
	t.tween_interval(14.0)
	t.tween_property(_hint, "modulate:a", 0.0, 2.0)


func _label(size: int, top: float, bottom: float) -> Label:
	var l := Label.new()
	l.anchor_right = 1.0
	l.anchor_top = top
	l.anchor_bottom = bottom
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Color("fff1d6"))
	l.add_theme_color_override("font_outline_color", Color("2a1730"))
	l.add_theme_constant_override("outline_size", 8)
	add_child(l)
	return l


func show_prompt(text: String) -> void:
	_prompt.text = "E   " + text if text else ""


func countdown(text: String) -> void:
	_count.text = text


func announce(big: String, small: String) -> void:
	_title.text = big
	_small.text = small
	if _tween:
		_tween.kill()
	_title.modulate.a = 0.0
	_small.modulate.a = 0.0
	_tween = create_tween()
	_tween.tween_property(_title, "modulate:a", 1.0, 0.4)
	_tween.parallel().tween_property(_small, "modulate:a", 1.0, 0.4)
	_tween.tween_interval(2.6)
	_tween.tween_property(_title, "modulate:a", 0.0, 0.8)
	_tween.parallel().tween_property(_small, "modulate:a", 0.0, 0.8)


func dust_flash() -> void:      # hides the moment you wrap around the village
	_flash.color.a = 1.0
	create_tween().tween_property(_flash, "color:a", 0.0, 1.0)


func _process(_delta: float) -> void:      # nothing in the way while somebody talks
	var quiet: bool = not $"../Dialogue".open
	_hint.visible = quiet
	_title.visible = quiet
	_small.visible = quiet
