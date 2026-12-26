extends Node3D
# moon.gd - the moon is a lantern, and a lamp keeper on the tower moves it with a long pole.

const SIZE := 5.2
const POKE_EVERY := 11.0

@onready var village := $"../Village"

var _hook: Node3D             # the moon hangs from this point and swings
var _moon: Node3D
var _pole: Node3D
var _keeper: Figure
var _swing := 0.0
var _speed := 0.0
var _wait := 4.0


func _ready() -> void:
	var tower: Vector3 = village.tower.position
	_hook = Node3D.new()
	_hook.position = tower + Vector3(-13.5, 60, 1)
	add_child(_hook)
	Shapes.cylinder(_hook, 0.03, 0.03, 36, Vector3(0, -18, 0), Color("c9b48a"), false, Vector3.ZERO, 0.0, 5)
	_moon = Node3D.new()
	_moon.position.y = -38.5
	_hook.add_child(_moon)
	var paper := Color("f0d9a0")
	Shapes.ball(_moon, Vector3.ONE * SIZE, Vector3.ZERO, paper, 0.85)
	for c in [[0.5, 0.6, 0.62, 1.2], [-0.55, 0.1, 0.83, 0.9], [0.2, -0.55, 0.81, 0.8], [0.75, -0.1, 0.65, 0.6], [-0.25, 0.75, 0.6, 0.6]]:
		var d := Vector3(c[0], c[1], c[2]).normalized()
		Shapes.ball(_moon, Vector3.ONE * c[3], d * (SIZE * 0.5 - c[3] * 0.4), paper.darkened(0.22), 0.6)
	Shapes.cylinder(_moon, 0.5, 0.8, 0.5, Vector3(0, SIZE * 0.5, 0), Color("5a3b29"))
	var light := OmniLight3D.new()
	light.light_color = Color(1.0, 0.86, 0.6)
	light.light_energy = 2.5
	light.omni_range = 26.0
	_moon.add_child(light)

	_keeper = Figure.create("farmer", village.dress("4a4f7a", "8a8068", "c0862f"))
	_keeper.position = tower + Vector3(-3.9, 15.95, 1.6)
	_keeper.rotation.y = -PI / 2
	_keeper.pose = "poke"
	add_child(_keeper)
	_pole = Node3D.new()
	_pole.position = _keeper.position + Vector3(-0.35, 1.3, 0)
	add_child(_pole)
	Shapes.cylinder(_pole, 0.05, 0.08, 9.6, Vector3(0, 4.3, 0), Color("6b4730"), false, Vector3.ZERO, 0.0, 6)
	Shapes.ball(_pole, Vector3.ONE * 0.35, Vector3(0, 9.1, 0), Color("b8432f"))


func _process(delta: float) -> void:
	delta = minf(delta, 0.05)
	_wait -= delta
	if _wait <= 0.0:
		_wait = POKE_EVERY
		_speed -= 0.055                       # poke!
	# A pendulum: it is always pulled back to the middle, and slowly calms down.
	_speed += (-_swing * 1.3 - _speed * 0.22) * delta
	_swing += _speed * delta
	_hook.rotation.z = _swing
	_moon.rotation.y = sin(Time.get_ticks_msec() * 0.0002) * 0.3
	# The pole leans towards the moon and jabs just before a poke.
	var jab := smoothstep(0.6, 0.0, _wait) + smoothstep(POKE_EVERY - 0.8, POKE_EVERY, _wait)
	var to_moon: Vector3 = _moon.global_position - _pole.global_position
	_pole.rotation.z = -atan2(to_moon.x, to_moon.y) + 0.12 * (1.0 - jab)
	_keeper.strike = jab
