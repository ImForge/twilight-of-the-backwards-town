extends Node3D
# chaos.gd - weird things that happen TO you. Every so often it picks one from the bag.
# Press G to make the next one happen right now.
#
# To add your own: write a function called  event_something() , and put "something" in EVENTS.
# Return false if it cannot happen here (for example indoors) and another one is tried instead.

const EVENTS := ["cow", "trousers", "pot", "splat", "parade", "heads", "toot", "sneeze", "news", "goat"]
const SHORTEST_WAIT := 9.0       # seconds between events. Smaller = more chaos.
const LONGEST_WAIT := 17.0
const HEAD_SIZE := 2.3

@onready var village := $"../Village"
@onready var player := $"../Player"
@onready var villagers := $"../Villagers"
@onready var sounds := $"../Sounds"
@onready var dust := $"../Dust"
@onready var hud := $"../Hud"
@onready var main := $".."

var enabled := true               # the robot test turns this off while it measures things
var happened := {}                # how many times each event has happened
var wait := 8.0
var _bag := []                    # every event comes once before any comes twice
var _heckle_wait := 3.0
var _still := 0.0                 # how long you have been standing around
var _pot: Node3D                  # the one on your head, if there is one
var _heads := 1.0
var _parade: Array[Figure] = []
var _lap := 0.0                   # how far round the pigeons have marched


func _ready() -> void:
	$"../Dialogue".wish.connect(start)


func _process(delta: float) -> void:
	_wear_pot()
	if player.frozen:             # it is rude to drop a cow on a conversation
		return
	_still = 0.0 if player.velocity.length() > 0.5 else _still + delta
	if not enabled:
		return
	wait -= delta
	if wait <= 0.0:
		next()
	_heckle_wait -= delta
	if _heckle_wait <= 0.0:
		_heckle_wait = randf_range(4.0, 7.0)
		_heckle()


func _physics_process(delta: float) -> void:
	_march(delta)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_G and not player.frozen:
		next()


func next() -> void:
	wait = randf_range(SHORTEST_WAIT, LONGEST_WAIT)
	for i in EVENTS.size():
		if _bag.is_empty():
			_bag = EVENTS.duplicate()
			_bag.shuffle()
		if start(_bag.pop_back()):
			return


func start(event: String) -> bool:
	if not has_method("event_" + event):
		push_error("chaos.gd has no function called event_%s" % event)
		return false
	if call("event_" + event) == false:
		return false
	happened[event] = happened.get(event, 0) + 1
	return true


# ---------------------------------------------------------------- helpers

func _line(key: String) -> String:
	return villagers.chatter[key].pick_random()


func _say(who: String, on: Node3D, key: String, above: float) -> void:      # a speech bubble with a voice
	villagers.hush()
	_heckle_wait = maxf(_heckle_wait, 4.5)
	villagers.bubble(on, _line(key), above, 54)
	sounds.mumble(who, on.global_position + Vector3.UP)


func _pause(seconds: float) -> Signal:
	return get_tree().create_timer(seconds).timeout


func _indoors() -> bool:
	return village._inside_a_house(player.position.x, player.position.z)


func _ground(x: float, z: float) -> Vector3:
	return Vector3(x, village.walk_height(x, z), z)


# The highest thing at this point. Cows are happy to land on a roof.
func _landing_place(x: float, z: float) -> Vector3:
	var ray := PhysicsRayQueryParameters3D.create(Vector3(x, 40, z), Vector3(x, -10, z), 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	return hit.position if hit else _ground(x, z)


# Can somebody run from a to b without going through a wall?
func _clear(a: Vector2, b: Vector2) -> bool:
	var look := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 0.5
	look.shape = ball
	look.collision_mask = 1
	for i in int(a.distance_to(b)) + 1:
		var p := a.move_toward(b, i)
		look.transform.origin = _ground(p.x, p.y) + Vector3(0, 1.1, 0)
		if get_world_3d().direct_space_state.intersect_shape(look, 1):
			return false
	return true


func _closest_villager(reach: float):        # people who stand still: {node, who, line, figure} or null
	var best = null
	for t in village.talkers:
		var d: float = t.node.global_position.distance_to(player.global_position)
		if d < reach and villagers.chatter.has("heckle_" + t.line):
			reach = d
			best = t
	return best


func _heckle() -> void:           # nobody lets you walk past in peace
	if get_tree().get_nodes_in_group("bubbles").any(func(b): return b.visible):
		_heckle_wait = 1.5                     # wait for your turn to be rude
		return
	var t = _closest_villager(14.0)
	if t:
		_say(t.who, t.node, "heckle_" + t.line, 2.2 if t.figure.kind == "man" else 1.7)


# ---------------------------------------------------------------- a cow falls out of the sky

func event_cow() -> bool:
	if _indoors():
		return false
	for i in 12:                               # next to you, not behind your own head, and not on a cart
		var turn: float = randf_range(0.30, 0.50) * [-1.0, 1.0].pick_random()
		var spot: Vector3 = player.global_position + player.facing().rotated(Vector3.UP, turn) * randf_range(5.0, 7.0)
		if villagers.walkers.all(func(w): return Vector2(w.node.position.x - spot.x, w.node.position.z - spot.z).length() > 4.5):
			_drop_cow(_landing_place(spot.x, spot.z))
			return true
	return false


func _drop_cow(ground: Vector3) -> void:
	var cow := Node3D.new()                    # the holder is squashed, the cow inside it is turned
	add_child(cow)
	cow.global_position = ground + Vector3(0, 32, 0)
	cow.rotation.y = randf() * TAU
	var body := Figure.create("bullock", {"hide": [Color.WHITE, Color(0.60, 0.42, 0.32)].pick_random()}, 1.15)
	body.pose = "fly"
	cow.add_child(body)
	sounds.sting("falling", -5.0)
	sounds.play("moo_long", player.global_position + Vector3(0, 4, 0), 6.0, 1.5)
	var fall := create_tween().set_parallel()
	fall.tween_property(cow, "global_position", ground, 1.3).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	fall.tween_property(body, "rotation:x", TAU, 1.3)
	await fall.finished
	sounds.sting("big_thud", 0.0)
	dust.burst(ground, 2.2)
	player.shake(0.22)
	if player.global_position.distance_to(ground) < 8.0 and player.is_on_floor():
		player.launch(1.1)
	body.rotation = Vector3.ZERO
	cow.scale = Vector3(1.7, 0.32, 1.7)        # a very flat cow
	await _pause(0.9)
	sounds.play("boing", ground, 8.0, 0.8)
	var up := create_tween()
	up.tween_property(cow, "scale", Vector3.ONE, 0.9).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	await up.finished
	body.talking = true
	_say("Cow", cow, "cow_down", 2.5)
	sounds.sting("crowd_laugh", -9.0)
	await _pause(3.8)
	_say("Cow", cow, "cow_up", 2.5)
	sounds.play("moo_short", ground, 6.0)
	await _pause(1.4)
	var leave := create_tween()
	leave.tween_property(cow, "global_position", ground + Vector3(0, 45, 0), 5.0).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	leave.tween_callback(cow.queue_free)


# ---------------------------------------------------------------- the escaped trousers, and the woman who wants them back

func event_trousers() -> bool:
	if _indoors():
		return false
	var you := Vector2(player.position.x, player.position.z)
	for long: float in [13.0, 8.0]:                   # look for a clear road across your view...
		for turn: float in [0.0, 0.5, -0.5, 1.0, -1.0, 0.25, -0.25]:
			for far: float in [6.0, 4.0]:
				var ahead: Vector3 = player.facing().rotated(Vector3.UP, turn)
				var middle := you + Vector2(ahead.x, ahead.z) * far
				var side := Vector2(-ahead.z, ahead.x) * long
				if _clear(middle - side, middle + side):
					_run_trousers(middle - side, middle + side)
					return true
	for i in 32:                               # ...or for any road that goes right past you
		var way := Vector2.from_angle(atan2(player.facing().z, player.facing().x) + ceilf(i / 2.0) * 0.2 * (1.0 if i % 2 else -1.0))
		var beside := way.orthogonal() * (1.3 if i % 4 < 2 else -1.3)
		if _clear(you + way * 14.0 + beside, you - way * 6.0 + beside):
			_run_trousers(you + way * 14.0 + beside, you - way * 6.0 + beside)
			return true
	return false


func _run_trousers(from: Vector2, to: Vector2) -> void:
	var legs := _make_trousers()
	var woman := Figure.create("woman", {"cloth_a": Color("8a2f4c"), "cloth_b": Color("b97a2c"), "cloth_c": Color("b97a2c")})
	add_child(woman)
	woman.speed = 6.5
	woman.talking = true
	_run(legs, from, to, 4.2, 0.0)
	_run(woman, from, to, 4.2, 1.1)
	sounds.play("scream", legs.global_position + Vector3.UP, 10.0, 1.0, 50.0)
	_say("Trousers", legs, "trousers", 1.7)
	await _pause(1.5)
	_say("Washing woman", woman, "chaser", 2.2)
	await _pause(1.0)
	sounds.play("scream", legs.global_position + Vector3.UP, 8.0, 1.25, 50.0)


func _run(who: Node3D, from: Vector2, to: Vector2, seconds: float, late: float) -> void:
	who.position = _ground(from.x, from.y)
	who.rotation.y = atan2(to.x - from.x, to.y - from.y)
	who.visible = late <= 0.0
	var t := who.create_tween()
	t.tween_interval(maxf(late, 0.01))
	t.tween_callback(who.show)
	t.tween_method(_run_step.bind(who, from, to), 0.0, 1.0, seconds)
	t.tween_callback(who.queue_free)


func _run_step(k: float, who: Node3D, from: Vector2, to: Vector2) -> void:
	var p := from.lerp(to, k)
	who.position = _ground(p.x, p.y)
	if who.has_meta("legs"):                   # trousers have to do their own legs
		var beat := k * from.distance_to(to) * 2.6
		who.position.y += absf(sin(beat)) * 0.18
		who.rotation.z = sin(beat) * 0.12
		var pair: Array = who.get_meta("legs")
		for i in 2:
			pair[i].rotation.x = sin(beat + PI * i) * 0.95
			pair[i].get_child(1).rotation.x = maxf(0.0, cos(beat + PI * i)) * 1.2


func _make_trousers() -> Node3D:
	var all := Node3D.new()
	add_child(all)
	var blue := Color("3f6fb0")
	var waist := Shapes.cylinder(all, 0.21, 0.25, 0.30, Vector3(0, 1.0, 0), blue)
	waist.scale.z = 0.75
	Shapes.cylinder(all, 0.225, 0.225, 0.07, Vector3(0, 1.13, 0), Color("d9b45a")).scale.z = 0.78      # belt
	Shapes.cylinder(all, 0.19, 0.19, 0.02, Vector3(0, 1.165, 0), Color("120d14")).scale.z = 0.75       # nobody inside
	var pair := []
	for side in [-1.0, 1.0]:
		var hip := Node3D.new()
		hip.position = Vector3(side * 0.12, 0.92, 0)
		all.add_child(hip)
		Shapes.cylinder(hip, 0.125, 0.11, 0.46, Vector3(0, -0.22, 0), blue)
		var knee := Node3D.new()
		knee.position.y = -0.44
		hip.add_child(knee)
		Shapes.cylinder(knee, 0.11, 0.14, 0.44, Vector3(0, -0.21, 0), blue)
		Shapes.box(knee, Vector3(0.15, 0.13, 0.02), Vector3(0, -0.06, 0.115), Color("c9683a"), false)   # a patch on the knee
		pair.append(hip)
	all.set_meta("legs", pair)
	return all


# ---------------------------------------------------------------- a pot, sent by air

func event_pot() -> bool:
	if _pot or player.frozen:
		return false
	_drop_pot()
	return true


func _drop_pot() -> void:
	var pot := Look.model("pot", self)
	pot.scale = Vector3.ONE * 1.25
	sounds.sting("falling", -6.0, 1.7)
	var t := create_tween()
	t.tween_method(func(k: float):
		pot.global_position = player.head() + Vector3(0, 0.45 + 9.0 * (1.0 - k * k), 0)
		pot.rotation = Vector3(PI + k * TAU, k * 5.0, 0), 0.0, 1.0, 0.8)
	await t.finished
	_pot = pot
	sounds.sting("bonk", 0.0)
	player.flatten(0.55)
	player.shake(0.10)
	_stars()
	await _pause(0.7)
	sounds.sting("crowd_laugh", -6.0)
	var t2 = _closest_villager(20.0)
	if t2:
		_say(t2.who, t2.node, "pot", 2.2 if t2.figure.kind == "man" else 1.7)
	else:
		hud.news(_line("pot"))
	await _pause(8.0)
	_pot = null
	sounds.sting("pop", -2.0)
	var away: Vector3 = pot.global_position - player.facing() * 1.5
	var off := create_tween()
	off.tween_property(pot, "global_position", pot.global_position + Vector3(0, 1.6, 0), 0.3).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	off.tween_property(pot, "global_position", _ground(away.x, away.z), 0.45).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	await off.finished
	sounds.play("crash", pot.global_position, 2.0)
	dust.burst(pot.global_position, 0.5)
	pot.queue_free()


func _wear_pot() -> void:
	if _pot:
		_pot.global_position = player.head() + Vector3(0, 0.36, 0)
		_pot.rotation = Vector3(PI + sin(Time.get_ticks_msec() * 0.004) * 0.08, player.figure().global_rotation.y, 0.12)


func _stars() -> void:            # the ones you see when a pot hits you
	var ring := Node3D.new()
	add_child(ring)
	for i in 5:
		Shapes.ball(ring, Vector3.ONE * 0.09, Vector3(0.42, 0, 0).rotated(Vector3.UP, TAU * i / 5.0), Color("ffc21a"), 0.9)
	var t := ring.create_tween()
	t.tween_method(func(k: float):
		ring.global_position = player.head() + Vector3(0, 0.30 + 0.06 * sin(k * 30.0), 0)
		ring.rotation.y = k * 16.0, 0.0, 1.0, 3.0)
	t.tween_callback(ring.queue_free)


# ---------------------------------------------------------------- pigeons

func event_splat() -> bool:
	if _indoors():
		return false
	_fly_over()
	return true


func _fly_over() -> void:
	var ahead: Vector3 = player.facing()
	var side := ahead.cross(Vector3.UP)
	var start_at: Vector3 = player.global_position + ahead * 5.0 - side * 12.0 + Vector3(0, 4.6, 0)
	var bird := Figure.create("pigeon", {}, 1.5)
	bird.talking = true                        # for a pigeon this means flapping
	add_child(bird)
	bird.global_position = start_at
	bird.rotation.y = atan2(side.x, side.z)
	sounds.play("coo", start_at, 10.0, 1.2)
	var t := bird.create_tween()
	t.tween_property(bird, "global_position", start_at + side * 24.0, 3.6)
	t.tween_callback(bird.queue_free)
	await _pause(1.4)
	sounds.sting("falling", -9.0, 2.6)
	await _pause(0.45)
	sounds.sting("splat", 0.0)
	hud.splat()
	_say("Cow traffic pigeon", bird, "splat", 0.9)
	await _pause(0.6)
	sounds.sting("one_laugh", -4.0, 1.5)


# Six pigeons march round and round you to a kazoo. They think you are important. It does not last.
func event_parade() -> bool:
	if _indoors() or not _parade.is_empty():
		return false
	for i in 6:
		var bird := Figure.create("pigeon", {}, 1.3)
		add_child(bird)
		_parade.append(bird)
	_march(0.0)
	_lead_parade()
	return true


func _lead_parade() -> void:
	sounds.sting("pop", -4.0)
	sounds.sting("kazoo_march", -4.0)
	await _pause(1.5)
	_say("Cow traffic pigeon", _front_pigeon(), "parade", 1.0)
	await _pause(2.7)
	sounds.sting("kazoo_march", -4.0, 1.06)
	await _pause(2.5)
	_say("Cow traffic pigeon", _front_pigeon(), "parade", 1.0)
	await _pause(1.6)
	sounds.sting("kazoo_march", -4.0, 1.12)
	await _pause(3.4)
	sounds.sting("sad_trombone", -4.0)
	_say("Cow traffic pigeon", _front_pigeon(), "parade_end", 1.0)
	await _pause(2.6)
	while not _parade.is_empty():
		var bird: Figure = _parade.pop_back()
		sounds.play("pop", bird.global_position, 4.0, 1.0 + _parade.size() * 0.1)
		dust.burst(bird.global_position + Vector3(0, 0.3, 0), 0.4)
		bird.queue_free()
		await _pause(0.13)


func _march(delta: float) -> void:
	if _parade.is_empty():
		return
	_lap += delta * 0.85
	for i in _parade.size():
		var bird := _parade[i]
		var a := _lap + TAU * i / 6.0
		var x: float = player.global_position.x + cos(a) * 2.0
		var z: float = player.global_position.z + sin(a) * 2.0
		bird.position = Vector3(x, maxf(village.walk_height(x, z), player.global_position.y - 0.4), z)
		bird.rotation.y = -a                   # beak forward along the circle
		bird.model.position.y = absf(sin(_lap * 7.4)) * 0.12
		bird.model.rotation.z = sin(_lap * 7.4) * 0.22


func _front_pigeon() -> Figure:                # the one you can see best
	var best: Figure = _parade[0]
	for bird in _parade:
		if (bird.global_position - best.global_position).dot(player.facing()) > 0.0:
			best = bird
	return best


# ---------------------------------------------------------------- big heads

func _everybody() -> Array:
	var all := [player.figure()]
	for t in village.talkers:
		if not t.figure in all:
			all.append(t.figure)
	for w in villagers.walkers:
		for f in [w.puller] + w.riders:
			if not f in all:
				all.append(f)
	return all


func event_heads() -> bool:
	if _heads > 1.0:
		return false
	_swell()
	return true


func _swell() -> void:
	hud.announce("Everybody is feeling very clever", "It has gone to their heads")
	sounds.sting("stretch", -4.0)
	var t := create_tween()
	t.tween_method(_set_heads, 1.0, HEAD_SIZE, 1.1).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	sounds.voice_scale = 1.5
	await _pause(13.0)
	sounds.voice_scale = 1.0
	sounds.sting("toot_1", -4.0, 1.6)                # the air has to go somewhere
	t = create_tween()
	t.tween_method(_set_heads, HEAD_SIZE, 1.0, 0.9)


func _set_heads(size: float) -> void:
	_heads = size
	for f in _everybody():
		f.big_head(size)


# ---------------------------------------------------------------- the one on the left, and other noises

func event_toot() -> bool:
	var cart = villagers.walkers[0]
	if cart.node.global_position.distance_to(player.global_position) > 24.0:
		return false
	_toot(cart)
	return true


func _toot(cart) -> void:
	var guilty: Figure = cart.riders[0]
	sounds.play("toot_%d" % (randi() % 3), guilty.global_position, 12.0, 0.9, 50.0)
	dust.burst(guilty.global_position + Vector3(0, 0.5, 0), 0.9)
	await _pause(1.0)
	_say("Cart puller", cart.puller, "toot", 2.1)
	await _pause(0.8)
	sounds.sting("one_laugh", -6.0, 0.7)


func event_sneeze() -> bool:      # somebody close to you did not cover their mouth
	var t = _closest_villager(12.0)
	if t == null or _indoors():
		return false
	_sneeze(t)
	return true


func _sneeze(t) -> void:
	sounds.play("sneeze", t.node.global_position + Vector3.UP, 12.0, 1.0, 45.0)
	villagers.bubble(t.node, "Ah... ah...", 2.2)
	await _pause(0.68)
	t.figure.hurt = 1.0
	dust.burst(t.node.global_position + Vector3(0, 1.3, 0), 1.2)
	player.shake(0.12)
	if not player.frozen:
		var away: Vector3 = player.global_position - t.node.global_position
		away.y = 0.0
		player.shove(away.normalized() * 9.0 + Vector3(0, 6.0, 0))
	await _pause(1.2)
	villagers.bubble(t.node, "Excuse YOU.", 2.6)
	sounds.mumble(t.who, t.node.global_position + Vector3.UP, 4)
	sounds.sting("one_laugh", -6.0)


func event_goat() -> bool:
	sounds.play("goat", player.global_position - player.facing() * 3.0 + Vector3.UP, 6.0)
	hud.news(_line("goat"))
	return true


# ---------------------------------------------------------------- the town news

func event_news() -> bool:
	var choices := ["news_any"]
	if _still > 9.0:
		choices = ["news_idle"]                # caught you
	elif _pot:
		choices = ["news_pot"]
	else:
		if player.jumps >= 5:
			choices.append("news_jump")
		if player.falls >= 2:
			choices.append("news_fall")
		if main.talks >= 3:
			choices.append("news_talk")
	_read_news(_line(choices.pick_random()).format({"jumps": player.jumps, "falls": player.falls, "talks": main.talks}))
	return true


func _read_news(text: String) -> void:
	sounds.sting("bell", -8.0, 2.0)
	hud.news("TOWN NEWS:  " + text)
	await _pause(0.5)
	for i in mini(text.length() / 5, 22):
		sounds.babble("News")
		await _pause(0.1)
	await _pause(0.3)
	sounds.sting("rimshot", -4.0)
