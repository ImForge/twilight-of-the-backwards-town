extends CharacterBody3D
# player.gd - the traveller: walking, running, jumping and the camera.
# Change the numbers below to change how the game FEELS.

const WALK_SPEED := 4.2
const RUN_SPEED := 8.0
const ACCELERATION := 45.0     # how fast you reach full speed
const AIR_CONTROL := 14.0      # how much you can steer in the air
const JUMP_SPEED := 8.4
const GRAVITY := 22.0
const COYOTE_TIME := 0.12      # you can still jump this long after leaving a ledge
const JUMP_MEMORY := 0.12      # pressing jump this early before landing still counts
const MOUSE_SPEED := 0.0028
const HARD_LANDING := 14.0     # hit the ground faster than this and everybody laughs. A normal jump is 8.4

var gravity_scale := 1.0       # later, gravity breaks will change this number
var frozen := false            # true while talking

var _coyote := 0.0
var _jump_wanted := 0.0
var _squash := 0.0             # landing bounce
var _air_time := 0.0
var jumps := 0                 # the town news counts these
var falls := 0
var _shake := 0.0              # camera shake, in metres
var _launched := false         # true while something else threw us upward

var _pivot: Node3D             # the camera turns around this point
var _arm: SpringArm3D          # pulls the camera closer if a wall is in the way
var _camera: Camera3D
var _body: Node3D
var _figure: Figure            # the traveller with bones
var _lantern: Node3D           # swings from the left hand
var _light: OmniLight3D
var _zoom := 2.7               # how far behind you the camera is (mouse wheel changes it)
var _last_step := 0
var _talk_side := 0.0         # the direction the camera takes during a talk
var _lantern_swing := Vector2.ZERO


func _ready() -> void:
	floor_max_angle = deg_to_rad(50)
	floor_snap_length = 0.35
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.35
	capsule.height = 1.7
	shape.shape = capsule
	shape.position.y = 0.85
	add_child(shape)
	collision_mask = 1 | 2       # 1 = the village, 2 = things that move
	_build_body()
	_build_camera()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _build_camera() -> void:
	_pivot = Node3D.new()
	_pivot.top_level = true    # does not turn or snap with the body; we move it smoothly
	add_child(_pivot)
	_arm = SpringArm3D.new()
	_arm.spring_length = _zoom
	_arm.margin = 0.12
	_arm.rotation.x = -0.16
	var ball := SphereShape3D.new()
	ball.radius = 0.16
	_arm.shape = ball
	_arm.add_excluded_object(get_rid())
	_pivot.add_child(_arm)
	_camera = Camera3D.new()
	_camera.fov = 56            # smaller = closer and calmer, bigger = wider
	_camera.near = 0.08
	_camera.far = 400
	_camera.position.x = 0.0
	_arm.add_child(_camera)
	_camera.make_current()


# The traveller model from tools/make_humans.py, with a lantern to see the evening by.
func _build_body() -> void:
	_body = Node3D.new()
	add_child(_body)
	_figure = Figure.create("traveller", {"cloth_a": Color("56614a"), "cloth_b": Color("a08c68"), "cloth_c": Color("a83e22")})
	_figure.rotation.y = PI        # models look towards +Z, but the player walks towards -Z
	_figure.carrying = true
	_body.add_child(_figure)
	_lantern = Node3D.new()
	_lantern.top_level = true
	add_child(_lantern)
	Look.model("lantern", _lantern)
	_light = Look.light(_lantern, Vector3(0, -0.28, 0), "warm", 1.5, 8.0)
	_light.shadow_bias = 0.12
	_light.shadow_normal_bias = 3.0
	_light.light_volumetric_fog_energy = 0.5


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not frozen:
		_pivot.rotation.y -= event.relative.x * MOUSE_SPEED
		_arm.rotation.x = clampf(_arm.rotation.x - event.relative.y * MOUSE_SPEED, -1.2, 0.45)
	elif event.is_action_pressed("ui_cancel"):          # Esc lets go of the mouse
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		_zoom = clampf(_zoom + (0.3 if event.button_index == MOUSE_BUTTON_WHEEL_DOWN else -0.3), 1.6, 5.5)
	elif event is InputEventMouseButton and event.pressed and not frozen:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("jump"):
		_jump_wanted = JUMP_MEMORY


func _physics_process(delta: float) -> void:
	var stick := Vector2.ZERO
	if not frozen:
		stick = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	# Turn the keys into a direction as seen by the camera.
	var direction := Vector3(stick.x, 0, stick.y).rotated(Vector3.UP, _pivot.rotation.y)
	var speed := RUN_SPEED if Input.is_action_pressed("run") else WALK_SPEED
	var grip := ACCELERATION if is_on_floor() else AIR_CONTROL
	var flat := Vector3(velocity.x, 0, velocity.z).move_toward(direction * speed, grip * delta)
	velocity.x = flat.x
	velocity.z = flat.z

	_coyote = COYOTE_TIME if is_on_floor() else _coyote - delta
	_jump_wanted -= delta
	if _jump_wanted > 0.0 and _coyote > 0.0 and not frozen:
		velocity.y = JUMP_SPEED
		jumps += 1
		$"../Sounds".play("boing", global_position, -11.0, 1.7)
		_jump_wanted = 0.0
		_coyote = 0.0
	elif not is_on_floor():
		# Let go of jump early for a small hop.
		var pull := 2.0 if velocity.y > 0.0 and not _launched and not Input.is_action_pressed("jump") else 1.0
		velocity.y -= GRAVITY * gravity_scale * pull * delta
	var falling := -velocity.y
	move_and_slide()
	if is_on_floor() and falling > HARD_LANDING:
		_hard_landing()

	if velocity.y <= 0.0:
		_launched = false
	if is_on_floor():
		if _air_time > 0.25:
			_squash = minf(_air_time * 0.12, 0.10)
			$"../Sounds".play("thud", global_position, -8.0)
		_air_time = 0.0
	else:
		_air_time += delta
	if direction.length() > 0.1:
		_body.rotation.y = lerp_angle(_body.rotation.y, atan2(-direction.x, -direction.z), 1.0 - exp(-12.0 * delta))
	_animate(delta, flat.length())


func _process(delta: float) -> void:
	# The camera follows a little behind you, which feels softer than being glued on.
	var target := global_position + Vector3(0, 1.30 if frozen else 1.42, 0)   # look lower while talking, so the box does not cover you
	_pivot.global_position = _pivot.global_position.lerp(target, 1.0 - exp(-14.0 * delta))
	# While talking the camera moves over your shoulder, so you can see the other face.
	var side := 0.62 if frozen else (0.0 if _arm.get_hit_length() < 1.2 else 0.30)
	_arm.position.x = lerpf(_arm.position.x, side, 1.0 - exp(-5.0 * delta))
	_shake = move_toward(_shake, 0.0, delta * 0.5)
	_camera.h_offset = randf_range(-_shake, _shake)
	_camera.v_offset = randf_range(-_shake, _shake)
	_arm.spring_length = lerpf(_arm.spring_length, 1.9 if frozen else _zoom, 1.0 - exp(-8.0 * delta))
	if frozen:
		_pivot.rotation.y = lerp_angle(_pivot.rotation.y, _talk_side, 1.0 - exp(-5.0 * delta))
		_arm.rotation.x = lerpf(_arm.rotation.x, -0.36, 1.0 - exp(-5.0 * delta))
	_figure.visible = _arm.get_hit_length() > 0.55      # squeezed against a wall: do not look inside your own head
	_swing_lantern(delta)


func _animate(delta: float, speed: float) -> void:
	_figure.speed = speed
	_figure.in_air = _air_time > 0.12
	_figure.plant = true
	_squash = move_toward(_squash, 0.0, delta * 0.6)
	_body.scale = Vector3(1.0 + _squash * 0.5, 1.0 - _squash, 1.0 + _squash * 0.5)
	var s := int(floorf(_figure.step / PI))          # one footstep every half turn of the leg wave
	if s != _last_step:
		_last_step = s
		if is_on_floor() and speed > 0.8:
			$"../Sounds".step(global_position, _floor_kind(), -14.0 + speed)


func _floor_kind() -> String:
	for i in get_slide_collision_count():
		var hit := get_slide_collision(i).get_collider()
		if hit and hit.has_meta("floor"):
			return hit.get_meta("floor")
	return "dirt"


func _swing_lantern(delta: float) -> void:
	var hand := _figure.global_transform * _figure.bone_at("finger3-1_L")
	var t := Time.get_ticks_msec() * 0.001
	var v := Vector2(velocity.x, velocity.z)
	_lantern_swing = _lantern_swing.lerp(-v * 0.05 + Vector2(sin(_figure.step), cos(_figure.step)) * 0.012 * v.length(), 1.0 - exp(-6.0 * delta))
	_lantern.global_transform = Transform3D(Basis.from_euler(Vector3(_lantern_swing.y, _body.rotation.y, -_lantern_swing.x)), hand - Vector3(0, 0.01, 0))
	_light.light_energy = 1.45 + 0.10 * sin(t * 8.3) + 0.07 * sin(t * 14.9)


func ground_speed() -> float:
	return Vector2(velocity.x, velocity.z).length() if is_on_floor() else 0.0


# Throws the traveller up so that they reach this many metres, whatever gravity is doing.
func launch(metres: float) -> void:
	velocity.y = sqrt(2.0 * GRAVITY * gravity_scale * metres)
	_launched = true
	_coyote = 0.0


func _hard_landing() -> void:
	falls += 1
	flatten(0.6)
	shake(0.12)
	$"../Sounds".sting("big_thud", -6.0, 1.3)
	$"../Sounds".sting("crowd_laugh", -7.0)


func flatten(how_much: float) -> void:      # squashed like a cartoon, then slowly back to normal
	_squash = how_much


func shake(metres: float) -> void:
	_shake = maxf(_shake, metres)


func shove(push: Vector3) -> void:          # knocked away by something rude
	velocity = push
	_launched = true
	_coyote = 0.0


func head() -> Vector3:
	return _figure.global_transform * _figure.bone_at("head")


func figure() -> Figure:
	return _figure


func facing() -> Vector3:                   # the way the camera looks, flat on the ground
	return Vector3.FORWARD.rotated(Vector3.UP, _pivot.rotation.y)


func face(way: Vector3) -> void:      # turns the body and the camera
	_pivot.rotation.y = atan2(-way.x, -way.z)
	_body.rotation.y = _pivot.rotation.y


func look_towards(point: Vector3) -> void:
	var d := point - global_position
	_body.rotation.y = atan2(-d.x, -d.z)
	_talk_side = _body.rotation.y + 0.42


func teleport(to: Vector3) -> void:   # moves the camera too, so it does not swoosh across the map
	var camera_offset := _pivot.global_position - global_position
	global_position = to
	_pivot.global_position = to + camera_offset
	reset_physics_interpolation()
