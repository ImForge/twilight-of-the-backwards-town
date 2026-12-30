extends CanvasLayer
# dialogue.gd - the speech box. All the words live in data/lines.json.
# One line looks like this:
#   "roti": { "who": "Burnt roti", "text": "Sorry.", "choices": [ {"say": "It is fine", "goto": "roti_2"} ] }
# A line with no choices ends the talk when you press E. A line can also have:
#   "again": ["...", "..."]    what they say when you come back, one after the other
#   "sound": "rimshot"         a sound when the last letter appears (any file in sounds/)
#   "do": "cow"                something from chaos.gd that happens when the talk ends

signal finished
signal wish(event: String)

@onready var sounds := $"../Sounds"

var open := false
var lines := {}

var _panel: PanelContainer
var _who: Label
var _text: Label
var _choices: VBoxContainer
var _footer: Label
var _current := {}
var _typed := 0.0
var _visits := {}             # how many times you have heard each line
var _next_syllable := 0


func _ready() -> void:
	var file := FileAccess.get_file_as_string("res://data/lines.json")
	var data = JSON.parse_string(file)
	if data == null:
		push_error("data/lines.json has a typing mistake. Check for a missing comma or quote.")
	else:
		lines = data
	_build()


func _build() -> void:
	_panel = PanelContainer.new()
	_panel.anchor_left = 0.18
	_panel.anchor_right = 0.82
	_panel.anchor_top = 0.98
	_panel.anchor_bottom = 0.98
	_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN   # grows upward when text is long
	_panel.add_theme_stylebox_override("panel", _style(Color("2b1a24f2"), Color("c98a4b"), 16))
	add_child(_panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	_panel.add_child(column)
	_who = Label.new()
	_who.add_theme_font_size_override("font_size", 21)
	_who.add_theme_color_override("font_color", Color("ffb765"))
	column.add_child(_who)
	_text = Label.new()
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.add_theme_font_size_override("font_size", 19)
	_text.add_theme_color_override("font_color", Color("fff1d6"))
	column.add_child(_text)
	_choices = VBoxContainer.new()
	_choices.add_theme_constant_override("separation", 4)
	column.add_child(_choices)
	_footer = Label.new()
	_footer.add_theme_font_size_override("font_size", 16)
	_footer.add_theme_color_override("font_color", Color("c7a89a"))
	column.add_child(_footer)
	_panel.hide()


func _style(fill: Color, border: Color, space: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = border
	s.set_border_width_all(2)
	s.set_corner_radius_all(6)
	s.set_content_margin_all(space)
	return s


func typing() -> bool:           # are letters still appearing?
	return open and _text.visible_ratio < 1.0


func start(id: String) -> void:
	open = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_show(id)


func _show(id: String) -> void:
	if not lines.has(id):
		push_error("No line called '%s' in data/lines.json" % id)
		_close()
		return
	_current = lines[id]
	_who.text = _current.who
	_text.text = _words(id)
	_next_syllable = 0
	_text.visible_characters = 0
	_typed = 0.0
	for old in _choices.get_children():
		_choices.remove_child(old)
		old.queue_free()
	var number := 1
	for choice in _current.get("choices", []):
		var b := Button.new()
		b.text = "%d.  %s" % [number, choice.say]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		b.add_theme_font_size_override("font_size", 17)
		b.add_theme_stylebox_override("normal", _style(Color("44293a"), Color("6d4654"), 7))
		b.add_theme_stylebox_override("hover", _style(Color("6b3b41"), Color("ffb765"), 7))
		b.add_theme_stylebox_override("focus", _style(Color("6b3b4100"), Color("ffb765"), 7))
		b.pressed.connect(_choose.bind(number - 1))
		_choices.add_child(b)
		number += 1
	_choices.hide()
	_footer.text = "E to continue"
	_panel.show()
	_shrink()


# The normal words the first time. After that, the "again" list from top to bottom, and round again.
func _words(id: String) -> String:
	var visit: int = _visits.get(id, 0)
	_visits[id] = visit + 1
	var again: Array = _current.get("again", [])
	if visit == 0 or again.is_empty():
		return _current.text
	return again[(visit - 1) % again.size()]


func _shrink() -> void:   # make the box fit the new text exactly
	await get_tree().process_frame
	_panel.size.y = 0
	_panel.offset_top = 0
	_panel.offset_bottom = 0


func _process(delta: float) -> void:
	if not open or _text.visible_ratio >= 1.0:
		return
	_typed += delta * 55.0        # letters per second
	_text.visible_characters = int(_typed)
	if _typed >= _next_syllable:          # a silly noise every few letters
		_next_syllable += 5
		sounds.babble(_current.who)
	if _typed >= _text.text.length():
		_all_typed()


func _all_typed() -> void:
	_text.visible_ratio = 1.0
	if _current.has("sound"):
		sounds.sting(_current.sound, -3.0)
	if _choices.get_child_count() > 0:
		_choices.show()
		_choices.get_child(0).grab_focus()
		_footer.text = "Press a number, or click"
	else:
		_footer.text = "E to leave"


func _input(event: InputEvent) -> void:
	if not open:
		return
	if event.is_action_pressed("interact") or event.is_action_pressed("jump"):
		get_viewport().set_input_as_handled()
		if _text.visible_ratio < 1.0:
			_all_typed()                       # impatient? show it all now
		elif _choices.get_child_count() == 0:
			_close()
		elif get_viewport().gui_get_focus_owner() in _choices.get_children():
			_choose(get_viewport().gui_get_focus_owner().get_index())
	elif event is InputEventKey and event.pressed and not event.echo and _choices.visible:
		var number: int = event.physical_keycode - KEY_1
		if number >= 0 and number < _choices.get_child_count():
			get_viewport().set_input_as_handled()
			_choose(number)


func _choose(index: int) -> void:
	var next: String = _current.choices[index].get("goto", "")
	if next:
		_show(next)
	else:
		_close()


func _close() -> void:
	open = false
	_panel.hide()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	finished.emit()
	if _current.has("do"):
		wish.emit(_current.do)
