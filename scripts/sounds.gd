extends Node3D
# sounds.gd - everything you can hear. The sounds themselves were made by tools/make_sounds.py.
#   play("whip", place)        one sound at one place
#   loop("fire_loop", node)    a sound that never stops, stuck to something
#   sting("rimshot")           a sound inside your head, equally loud everywhere
#   babble("Baker")            one silly syllable in somebody's voice
#   mumble("Baker", place, 6)  a few of them, coming from a place
# The slapstick sounds come from tools/make_funny_sounds.py. Loudness is in decibels: +6 is about twice as strong.

@onready var player := $"../Player"
@onready var village := $"../Village"

const AMBIENT := {"wind_loop": -15.0, "crickets_loop": -24.0, "music": -12.0}

const STING_LOUDNESS := -9.0      # all the slapstick at once: make it louder or quieter here
const PLACE_LOUDNESS := -6.0      # the same, for everything that comes from a place in the village

# How high everybody's voice is. 1.0 is a normal man.
const VOICES := {"Fountain keeper": 0.85, "Bar owner": 0.72, "Tower guard": 0.95, "Washing woman": 1.45, "Cow traffic pigeon": 2.1, "Bridge sitter": 1.1, "Baker": 0.8,
	"Postman": 1.2, "Cart puller": 1.05, "Horse in a hurry": 0.62, "Polite horse": 0.54, "Cow": 0.42, "Trousers": 1.9, "News": 1.3}

# Things you hear from somewhere in the village. Nobody will explain them.
const SOMEWHERE := ["goat", "chicken", "sneeze", "crash", "one_laugh", "toot_0", "chicken", "goat", "boing"]

var played := {}                  # how many times each sound was played (the robot test looks here)
var _files := {}
var _music: AudioStreamPlayer
var _bell_wait := 20.0
var _somewhere_wait := 6.0
var voice_scale := 1.0            # chaos.gd makes everybody squeaky with this


func _ready() -> void:
	var limiter := AudioEffectHardLimiter.new()      # many loud things at once never crackle
	limiter.ceiling_db = -1.0
	AudioServer.add_bus_effect(0, limiter)
	for n in AMBIENT:
		var a := AudioStreamPlayer.new()
		a.stream = _file(n, true)
		a.volume_db = AMBIENT[n]
		add_child(a)
		a.play()
		if n == "music":
			_music = a
	loop("water_loop", village.fountain, -1.0, 20.0)
	for spot in village.fires:
		loop("fire_loop", spot, -2.0, 11.0)


func _process(delta: float) -> void:
	_bell_wait -= delta
	if _bell_wait <= 0.0:
		_bell_wait = randf_range(70.0, 120.0)
		play("bell", village.tower.global_position + Vector3(0, 19, 0), 8.0, 1.0, 90.0)
	_somewhere_wait -= delta
	if _somewhere_wait <= 0.0:
		_somewhere_wait = randf_range(5.0, 11.0)
		var way := Vector3(randf_range(9.0, 16.0), 1.0, 0).rotated(Vector3.UP, randf() * TAU)
		play(SOMEWHERE.pick_random(), player.global_position + way, 1.0, randf_range(0.85, 1.15), 40.0)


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
	p.volume_db = loud + PLACE_LOUDNESS
	p.pitch_scale = pitch * randf_range(0.94, 1.06)
	p.unit_size = 6.0
	p.max_distance = reach
	add_child(p)
	p.global_position = at
	p.play()
	p.finished.connect(p.queue_free)


func sting(sound: String, loud := 0.0, pitch := 1.0) -> AudioStreamPlayer:
	played[sound] = played.get(sound, 0) + 1
	var p := AudioStreamPlayer.new()
	p.stream = _file(sound)
	p.volume_db = loud + STING_LOUDNESS
	p.pitch_scale = pitch
	add_child(p)
	p.play()
	p.finished.connect(p.queue_free)
	return p


func _voice(who: String) -> float:
	return VOICES.get(who, 1.0) * voice_scale * randf_range(0.92, 1.10)


func babble(who: String) -> void:
	sting("babble_%d" % (randi() % 8), -5.0, _voice(who))


func mumble(who: String, at: Vector3, syllables := 7) -> void:
	for i in syllables:
		play("babble_%d" % (randi() % 8), at, 4.0, _voice(who), 32.0)
		await get_tree().create_timer(0.11).timeout


func loop(sound: String, on: Node3D, loud := 0.0, reach := 14.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = _file(sound, true)
	p.volume_db = loud
	p.unit_size = 4.0
	p.max_distance = reach
	on.add_child(p)
	p.play()
	return p


func step(at: Vector3, floor_kind: String, loud := -7.0) -> void:
	if floor_kind == "wood":
		play("step_wood_%d" % (randi() % 3), at, loud, 1.0, 14.0)
	else:
		play("step_dirt_%d" % (randi() % 4), at, loud, 1.0, 14.0)
