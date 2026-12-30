extends Node3D
# villagers.gd - everyone who MOVES: the bullock cart, the horse cart and the flying cows.
# A walker follows a loop of points for ever, but stops politely if you are close.

const SEAT := {"horse": 0.42, "bullock": 0.42}     # how high the sitting animals are placed
const COW_CIRCLE := 42.0        # radius of the cows' flight path
const COW_HEIGHT := 18.0
const COW_SPEED := 7.0

const MORSE := {"A": ".-", "E": ".", "G": "--.", "H": "....", "L": ".-..", "M": "--", "O": "---", "R": ".-.", "S": "...", "T": "-", "Y": "-.--"}

@onready var village := $"../Village"
@onready var player := $"../Player"
@onready var dust := $"../Dust"
@onready var sounds := $"../Sounds"

var lift := 0.0                 # physics_breaks.gd raises this during a gravity break (0 to 1)
var chatter := {}
var walkers: Array[Walker] = []
var cows: Array[Dictionary] = []
var _flock: Node3D
var _flown := 0.0
var _bubble_wait := 4.0
var _signals := ["MOO", "LATE", "GRASS", "HAY", "STEER LEFT"]


class Walker:
	var node: AnimatableBody3D
	var road := Curve2D.new()
	var travelled := 0.0
	var speed := 1.5
	var front := 1.0            # how far the body reaches forward
	var puller: Figure
	var riders: Array[Figure] = []
	var whip: Node3D            # only the horse cart has one
	var whip_wait := 4.0
	var hit := false
	var boost := 0.0            # 1 = just whipped, running for his life
	var last_step := 0
	var wheels: Array = []
	var talk: Node3D
	var key := ""
	var step := 0.0
	var going := 1.0            # 0 = standing, 1 = full speed
	var patience := 5.0


func _ready() -> void:
	chatter = JSON.parse_string(FileAccess.get_file_as_string("res://data/chatter.json"))
	_bullock_cart()
	_horse_cart()
	_flying_cows()


# ---------------------------------------------------------------- building

func _new_walker(points: Array, start: float, speed: float, size: Vector3, middle: Vector3) -> Walker:
	var w := Walker.new()
	var n := points.size()
	for i in n + 1:           # smooth corners: each point bends towards its neighbours
		var here := Vector2(points[i % n][0], points[i % n][1])
		var before := Vector2(points[(i - 1 + n) % n][0], points[(i - 1 + n) % n][1])
		var after := Vector2(points[(i + 1) % n][0], points[(i + 1) % n][1])
		var bend := (after - before).normalized() * minf(here.distance_to(before), here.distance_to(after)) * 0.33
		w.road.add_point(here, -bend, bend)
	w.travelled = start
	w.speed = speed
	w.node = AnimatableBody3D.new()
	w.node.sync_to_physics = false
	w.node.collision_layer = 2      # layer 2 = moving things, so the camera ignores them
	w.node.collision_mask = 0
	var shape := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = size
	shape.shape = b
	shape.position = middle
	w.node.add_child(shape)
	add_child(w.node)
	walkers.append(w)
	return w


# The cart itself: wood from tools/make_village.py, two wheels, and a man between the shafts.
func _cart(points: Array, speed: float, body: String, clothes: Dictionary) -> Walker:
	var w := _new_walker(points, 0.0, speed, Vector3(1.9, 1.7, 5.6), Vector3(0, 0.9, 0.5))
	w.front = 3.4
	Look.model("cart", w.node, Vector3(0, 0.06, 0))
	for side in [-1.0, 1.0]:
		var wheel := Node3D.new()
		wheel.position = Vector3(side * 0.96, 0.72, -0.62)
		w.node.add_child(wheel)
		Look.model("wheel", wheel)
		w.wheels.append(wheel)
	w.puller = Figure.create(body, clothes)
	w.puller.pose = "pull"
	w.puller.position = Vector3(0, 0, 2.62)
	w.puller.hold = [Vector3(0.36, 1.03, 0.40), Vector3(-0.36, 1.03, 0.40)]      # the bar between the shafts
	w.node.add_child(w.puller)
	dust.trail(w.node, Vector3(0, 0.1, -0.8))
	sounds.loop("cart_loop", w.node, 0.0, 20.0)
	return w


func _rider(w: Walker, body: String, at: Vector3, turn: float, size: float, coat: Color) -> Figure:
	var f := Figure.create(body, {"hide": coat}, size)
	f.pose = "sit"
	f.watch = player
	f.position = at
	f.rotation.y = turn
	w.node.add_child(f)
	w.riders.append(f)
	return f


func _bullock_cart() -> void:
	var w := _cart([[1.7, 45], [1.7, 14], [-3, 9.4], [-9.5, 1.7], [-44, 1.6], [-46.5, 0], [-44, -1.6], [-10, -1.5], [-6.6, 3], [-4.4, 8.4], [-1.7, 14], [-1.7, 45], [0, 47]],
		1.35, "farmer", village.dress("a08a62", "a8a08c", "a8452a"))
	w.travelled = w.road.get_closest_offset(Vector2(-1.7, 24))     # so you meet it at the start
	w.key = "cart"
	w.talk = w.puller
	village.talkers.append({"node": w.puller, "who": "Cart puller", "line": "cart", "figure": w.puller})
	_rider(w, "bullock", Vector3(-0.05, SEAT.bullock, 0.62), 0.12, 0.86, Color.WHITE)
	_rider(w, "bullock", Vector3(0.05, SEAT.bullock, -1.0), -0.1, 0.82, Color(0.72, 0.60, 0.50))


# Two horses out for a drive. The front one has the whip.
func _horse_cart() -> void:
	var w := _cart([[-1.7, -45], [-1.7, -14], [3, -9.4], [9.5, -1.7], [21, -1.1], [43, -1.0], [45.6, 0], [43, 1.0], [21, 1.1], [10, 1.5], [6.6, -3], [4.4, -8.4], [1.7, -14], [1.7, -45], [0, -47]],
		2.7, "farmer", village.dress("6e5a44", "8f8672", "8a2a1e"))
	w.travelled = w.road.get_closest_offset(Vector2(9.5, -1.7))
	w.key = "rider"
	var first := _rider(w, "horse", Vector3(-0.05, SEAT.horse, 0.60), 0.0, 0.90, Color.WHITE)
	var second := _rider(w, "horse", Vector3(0.05, SEAT.horse, -1.05), 0.0, 0.88, Color(0.58, 0.54, 0.52))
	first.hold = [Vector3.ZERO]                 # a full hand: this one holds the whip
	w.whip = Look.model("whip", w.node)
	w.talk = first
	village.talkers.append({"node": first, "who": "Horse in a hurry", "line": "rider_1", "figure": first, "stand": Vector3(2.0, 0, 0.3)})
	village.talkers.append({"node": second, "who": "Polite horse", "line": "rider_2", "figure": second, "stand": Vector3(2.0, 0, -0.5)})


func _flying_cows() -> void:
	_flock = Node3D.new()
	add_child(_flock)
	var colours := [Color.WHITE, Color(0.60, 0.42, 0.32), Color(0.85, 0.75, 0.65)]
	for i in 7:                     # 0 is the leader, then left, right, left, right...
		var row := (i + 1) / 2
		var side := -1.0 if i % 2 else 1.0
		var c := Figure.create("bullock", {"hide": colours[i % 3]}, 2.0)
		c.pose = "fly"
		c.position = Vector3(side * row * 4.2, 0, -row * 4.0)
		_flock.add_child(c)
		cows.append({"node": c, "beat": i * 1.7, "high": row * 1.7})


# ---------------------------------------------------------------- moving

func _physics_process(delta: float) -> void:
	for w in walkers:
		_move_walker(w, delta)
	_move_cows(delta)


func _process(delta: float) -> void:
	_bubble_wait -= delta
	if _bubble_wait <= 0.0:
		_bubble_wait = randf_range(3.5, 6.0)
		_someone_speaks()


func _move_walker(w: Walker, delta: float) -> void:
	var to_you: Vector3 = w.node.to_local(player.global_position)
	var in_the_way := to_you.z > 0.0 and to_you.z < w.front + 1.7 and absf(to_you.x) < 1.35 and absf(to_you.y) < 2.5
	var gap: float = w.talk.global_position.distance_to(player.global_position)
	for r in w.riders:              # standing next to a passenger counts too
		gap = minf(gap, r.global_position.distance_to(player.global_position))
	if gap > 5.0 or (player.frozen and gap < 3.5):      # after a talk they are patient again
		w.patience = 5.0
	var stop: bool = in_the_way or (gap < 2.7 and w.patience > 0.0) or (player.frozen and gap < 3.5) or _behind_another(w)
	if stop and not player.frozen:
		w.patience -= delta        # they wait for you, but not for ever
	w.going = move_toward(w.going, 0.0 if stop else 1.0, delta * 3.0)
	if w.whip:
		_use_whip(w, delta)
	var moved := w.speed * (1.0 + w.boost * 0.75) * w.going * delta
	w.travelled = fposmod(w.travelled + moved, w.road.get_baked_length())

	var here := w.road.sample_baked(w.travelled)
	var ahead := w.road.sample_baked(fposmod(w.travelled + 0.5, w.road.get_baked_length()))
	var d := ahead - here
	w.node.rotation.y = lerp_angle(w.node.rotation.y, atan2(d.x, d.y), 1.0 - exp(-6.0 * delta))
	var tilt: float = atan2(village.walk_height(ahead.x, ahead.y) - village.walk_height(here.x, here.y), 0.5) if w.front > 2.0 else 0.0
	w.node.rotation.x = lerpf(w.node.rotation.x, -tilt, 0.1)
	var bob := sin(w.travelled * 5.0) * 0.012 * w.going       # the road is bumpy
	var hover := lift * (0.55 + sin(Time.get_ticks_msec() * 0.002 + w.speed * 9.0) * 0.15)
	w.node.position = Vector3(here.x, village.walk_height(here.x, here.y) + bob + hover, here.y)
	w.puller.speed = moved / delta
	for r in w.riders.size():      # passengers rock with the cart
		w.riders[r].rotation.z = sin(w.travelled * 2.5 + r) * 0.025 * w.going
	for wheel in w.wheels:
		wheel.rotate_object_local(Vector3.RIGHT, moved / 0.72)
	var s := int(floorf(w.puller.step / PI))
	if s != w.last_step:
		w.last_step = s
		if w.going > 0.3:
			sounds.step(w.puller.global_position, "dirt", -10.0)


# Up goes the whip... crack! The man jumps, says "ungh", and runs faster for a while.
func _use_whip(w: Walker, delta: float) -> void:
	var driver := w.riders[0]
	w.boost = move_toward(w.boost, 0.0, delta * 0.22)
	if w.going > 0.9:
		w.whip_wait -= delta
	if w.whip_wait < 0.0:
		w.whip_wait = randf_range(4.5, 8.0)
		w.hit = false
	var goal := 0.0
	if w.whip_wait < 0.30:                    # coming down
		goal = 1.0
		if w.whip_wait < 0.12 and not w.hit:
			w.hit = true
			w.boost = 1.0
			w.puller.hurt = 1.0
			sounds.play("whip", w.puller.global_position + Vector3.UP, 4.0, 1.0, 45.0)
			sounds.play("grunt_%d" % (randi() % 3), w.puller.global_position + Vector3.UP, 0.0, 1.0, 28.0)
			if randf() < 0.45:
				sounds.play("neigh", driver.global_position + Vector3.UP, -2.0, 1.0, 45.0)
	driver.strike = move_toward(driver.strike, goal, delta * (9.0 if goal > 0.5 else 1.4))
	driver.talking = w.boost > 0.75 or (driver.talking and player.frozen)
	var hoof := driver.transform * driver.bone_at("fhoof_R")
	w.whip.transform = Transform3D(Basis(Vector3.RIGHT, lerpf(-1.15, 0.06, driver.strike)), hoof - Vector3(0, 0.02, 0.1))


# Later walkers in the list give way to earlier ones, so two can never wait for each other.
func _behind_another(w: Walker) -> bool:
	for other in walkers:
		if other == w:
			return false
		var p: Vector3 = w.node.to_local(other.node.global_position)
		if p.z > 0.0 and p.z < 4.5 and absf(p.x) < 2.2:
			return true
	return false


func _move_cows(delta: float) -> void:
	_flown += COW_SPEED * delta
	var a := _flown / COW_CIRCLE - PI * 0.72      # the start angle makes them cross in front of you
	_flock.position = Vector3(cos(a) * COW_CIRCLE, COW_HEIGHT, sin(a) * COW_CIRCLE)
	_flock.rotation.y = -a
	for c in cows:
		var t: float = _flown * 0.55 + c.beat
		c.node.position.y = c.high + sin(t * 0.7) * 0.35    # each row flies higher, so you can see the V
		c.node.rotation.x = sin(t * 0.7 + 1.0) * 0.08


# ---------------------------------------------------------------- speech bubbles

func _someone_speaks() -> void:
	if player.frozen:
		return
	var best: Node3D = null
	var key := ""
	var nearest := 13.0
	for w in walkers:
		var d: float = w.talk.global_position.distance_to(player.global_position)
		if d < nearest:
			nearest = d
			best = w.talk
			key = w.key
			if w.key == "rider":        # either of the two horses
				var i := randi() % 2
				best = w.riders[i]
				key = "rider_%d" % (i + 1)
			if w.going < 0.2:
				key += "_stop"
	if best:
		bubble(best, chatter[key].pick_random(), 2.1)
		var who: String = "Cart puller" if key.begins_with("cart") else ("Horse in a hurry" if key.begins_with("rider_1") else "Polite horse")
		sounds.mumble(who, best.global_position + Vector3.UP)
		if key.begins_with("rider") and randf() < 0.5:
			sounds.play(["snort", "neigh"].pick_random(), best.global_position + Vector3.UP, 0.0)
	elif randf() < 0.6:
		var word: String = _signals.pick_random()
		bubble(cows[0].node, morse(word), 3.6, 72)
		_moo(word)


# Long moo = dash, short moo = dot. These are real words in Morse code!
func morse(word: String) -> String:
	var letters := []
	for l in word:
		if MORSE.has(l):
			letters.append(" ".join(Array(MORSE[l].split("")).map(func(s): return "MOOO" if s == "-" else "mu")))
	return "  /  ".join(letters)


# You can hear the Morse code too.
func _moo(word: String) -> void:
	for l in word:
		for s in MORSE.get(l, ""):
			sounds.play("moo_long" if s == "-" else "moo_short", cows[0].node.global_position, 14.0, 1.0, 110.0)
			await get_tree().create_timer(1.15 if s == "-" else 0.45).timeout
		await get_tree().create_timer(0.35).timeout


# Something important is about to be said, so everybody else stops.
func hush() -> void:
	_bubble_wait = maxf(_bubble_wait, 4.5)
	get_tree().call_group("bubbles", "hide")


func bubble(on: Node3D, text: String, above: float, size := 40) -> void:
	var l := Label3D.new()
	l.text = text
	l.font_size = size
	l.outline_size = 14
	l.pixel_size = 0.006 if size < 60 else 0.013
	l.modulate = Color("fff1d6")
	l.outline_modulate = Color("2a1730")
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.width = 620
	l.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	l.top_level = false
	l.no_depth_test = true          # nothing can stand in front of the joke
	l.render_priority = 11
	l.outline_render_priority = 10
	l.add_to_group("bubbles")
	l.position.y = above
	on.add_child(l)
	var t := l.create_tween()
	t.tween_property(l, "position:y", above + 0.25, 3.6)
	t.parallel().tween_property(l, "modulate:a", 0.0, 0.6).set_delay(3.0)
	t.parallel().tween_property(l, "outline_modulate:a", 0.0, 0.6).set_delay(3.0)
	t.tween_callback(l.queue_free)
