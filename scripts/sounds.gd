extends Node3D
# sounds.gd - everything you can hear. The sounds themselves were made by tools/make_sounds.py.
#   play("whip", place)        one sound at one place
#   loop("fire_loop", node)    a sound that never stops, stuck to something

@onready var player := $"../Player"
@onready var village := $"../Village"

const AMBIENT := {"wind_loop": -19.0, "crickets_loop": -27.0, "music": -21.0}

var played := {}                  # how many times each sound was played (the robot test looks here)
var _files := {}
var _music: AudioStreamPlayer
var _bell_wait := 20.0


func _ready() -> void:
	for n in AMBIENT:
		var a := AudioStreamPlayer.new()
		a.stream = _file(n, true)
		a.volume_db = AMBIENT[n]
		add_child(a)
		a.play()
		if n == "music":
			_music = a
	loop("water_loop", village.fountain, -7.0, 16.0)
	for spot in village.fires:
		loop("fire_loop", spot, -9.0, 9.0)


func _process(delta: float) -> void:
	_bell_wait -= delta
	if _bell_wait <= 0.0:
		_bell_wait = randf_range(70.0, 120.0)
		play("bell", village.tower.global_position + Vector3(0, 19, 0), 2.0, 1.0, 90.0)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_M:
		_music.stream_paused = not _music.stream_paused


func _file(sound: String, forever := false) -> AudioStreamWAV:
	var key := sound + str(forever)
	if not _files.has(key):
		var s: AudioStreamWAV = load("res://sounds/%s.wav" % sound)
		if forever:
			s = s.duplicate()
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_end = int(s.get_length() * s.mix_rate)
		_files[key] = s
	return _files[key]


func play(sound: String, at: Vector3, loud := 0.0, pitch := 1.0, reach := 30.0) -> void:
	played[sound] = played.get(sound, 0) + 1
	if at.distance_to(player.global_position) > reach:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = _file(sound)
	p.volume_db = loud
	p.pitch_scale = pitch * randf_range(0.94, 1.06)
	p.unit_size = 6.0
	p.max_distance = reach
	add_child(p)
	p.global_position = at
	p.play()
	p.finished.connect(p.queue_free)


func loop(sound: String, on: Node3D, loud := 0.0, reach := 14.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = _file(sound, true)
	p.volume_db = loud
	p.unit_size = 4.0
	p.max_distance = reach
	on.add_child(p)
	p.play()
	return p


func step(at: Vector3, floor_kind: String, loud := -12.0) -> void:
	if floor_kind == "wood":
		play("step_wood_%d" % (randi() % 3), at, loud, 1.0, 14.0)
	else:
		play("step_dirt_%d" % (randi() % 4), at, loud, 1.0, 14.0)
