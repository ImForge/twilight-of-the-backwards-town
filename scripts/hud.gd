extends CanvasLayer
# hud.gd - the words on the screen: the E prompt, place names and the controls hint.

var _prompt: Label
var _title: Label
var _small: Label
var _hint: Label
var _count: Label
var _news: Label
var _news_tween: Tween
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
	_news = _label(23, 0.79, 0.91)
	_news.anchor_left = 0.12
	_news.anchor_right = 0.88
	_news.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_news.add_theme_color_override("font_color", Color("ffd27a"))
	_news.modulate.a = 0.0
	_hint.text = "WASD move    Mouse look    Wheel zoom    Shift run    Space jump    E talk    G something weird    M music    F2 faster picture    Esc free mouse"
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


func news(text: String) -> void:      # the town crier. You cannot see him. He can see you.
	_news.text = text
	if _news_tween:
		_news_tween.kill()
	_news.modulate.a = 1.0
	_news_tween = create_tween()
	_news_tween.tween_interval(5.0)
	_news_tween.tween_property(_news, "modulate:a", 0.0, 0.8)


func splat() -> void:                 # a present from a pigeon, on your screen
	var mess := Node2D.new()
	mess.position = Vector2(randf_range(0.36, 0.64), randf_range(0.24, 0.40)) * _flash.size
	add_child(mess)
	var white := Color("efece0")
	_blob(mess, Vector2.ZERO, 74.0, white, 0.10)
	for i in 11:                      # a bumpy edge
		_blob(mess, Vector2.from_angle(TAU * i / 11.0 + randf() * 0.4) * randf_range(52.0, 80.0), randf_range(16.0, 36.0), white, 0.08)
	for i in 13:                      # drops thrown outwards, each at the end of a thin streak
		var way := Vector2.from_angle(TAU * i / 13.0 + randf() * 0.4)
		var far := randf_range(105.0, 215.0)
		var streak := Line2D.new()
		streak.points = PackedVector2Array([way * 60.0, way * far])
		streak.width = randf_range(5.0, 11.0)
		var thin := Curve.new()
		thin.add_point(Vector2(0, 1))
		thin.add_point(Vector2(1, 0.25))
		streak.width_curve = thin
		streak.default_color = white
		mess.add_child(streak)
		_blob(mess, way * far, randf_range(6.0, 15.0), white, 0.08)
	for i in 5:                       # you do not want to know
		_blob(mess, Vector2.from_angle(randf() * TAU) * randf_range(0.0, 26.0), randf_range(8.0, 20.0), Color("6f7355"), 0.12)
	for i in 4:                       # and long ones running down
		var drip := Line2D.new()
		drip.default_color = Color("efece0")
		drip.width = randf_range(11.0, 22.0)
		drip.begin_cap_mode = Line2D.LINE_CAP_ROUND
		drip.end_cap_mode = Line2D.LINE_CAP_ROUND
		var x := -66.0 + i * 42.0 + randf_range(-8.0, 8.0)
		drip.points = PackedVector2Array([Vector2(x, 20), Vector2(x, 60)])
		mess.add_child(drip)
		drip.create_tween().tween_method(func(y: float): drip.set_point_position(1, Vector2(x, y)), 60.0, randf_range(150.0, 330.0), 3.6)
	mess.scale = Vector2.ONE * 0.2
	var t := mess.create_tween()
	t.tween_property(mess, "scale", Vector2.ONE, 0.09)
	t.tween_interval(2.8)
	t.tween_property(mess, "modulate:a", 0.0, 1.2)
	t.tween_callback(mess.queue_free)


func _blob(on: Node2D, at: Vector2, size: float, c: Color, rough: float) -> void:      # a round shape with an uneven edge
	var shape := Polygon2D.new()
	var points := PackedVector2Array()
	var wave := randf() * TAU
	for i in 48:
		var a := TAU * i / 48.0
		var bump := sin(a * 5.0 + wave) * 0.45 + sin(a * 9.0 + wave * 2.0) * 0.35 + sin(a * 14.0) * 0.2
		points.append(Vector2.from_angle(a) * size * (1.0 + bump * rough))
	shape.polygon = points
	shape.color = c
	shape.position = at
	shape.antialiased = true
	on.add_child(shape)


func dust_flash() -> void:      # hides the moment you wrap around the village
	_flash.color.a = 1.0
	create_tween().tween_property(_flash, "color:a", 0.0, 1.0)


func _process(_delta: float) -> void:      # nothing in the way while somebody talks
	var quiet: bool = not $"../Dialogue".open
	_hint.visible = quiet
	_title.visible = quiet
	_small.visible = quiet
	_news.visible = quiet
