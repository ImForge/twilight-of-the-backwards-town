extends Node3D
# physics_breaks.gd - the laws of nature, not doing their job.
#   - gravity takes a break every so often
#   - the fountain throws you up to a floating pool
#   - gravity is lazy in the dry riverbed, where leaves never land
#   - an arch in the laundry comes out on the cow roof

const WORK_TIME := 45.0         # seconds between breaks
const BREAK_TIME := 12.0
const BREAK_GRAVITY := 0.22     # 1.0 is normal
const RIVER_GRAVITY := 0.33     # a third of the pull = jumps three times higher
const POOL_TOP := 6.3

@onready var village := $"../Village"
@onready var player := $"../Player"
@onready var villagers := $"../Villagers"
@onready var hud := $"../Hud"

var on_break := false
var clock := WORK_TIME * 0.6    # the first break comes a little sooner
var lift := 0.0
var loose := []                 # things that float up during a break
var arches := []
var _arch_rest := 0.0           # stops you bouncing between the two arches
var _pool: StaticBody3D
var _pool_shape: CollisionShape3D
var _leaves: MultiMesh
var _leaf_info := []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 12
	_loose_things()
	_floating_pool()
	_river_leaves()
	_two_arches()


func _physics_process(delta: float) -> void:
	_run_clock(delta)
	player.gravity_scale = _gravity_here()
	_fountain_launch()
	_arch_travel(delta)
	# You can fly up through the pool, but you land on it when you come down.
	_pool_shape.disabled = player.position.y < POOL_TOP - 0.25


func _process(delta: float) -> void:
	_float_things(delta)
	_move_leaves()


# ---------------------------------------------------------------- gravity

func _run_clock(delta: float) -> void:
	clock -= delta
	if clock <= 0.0:
		if on_break:
			end_break()
		else:
			start_break()
	if on_break:
		hud.countdown("Gravity is on its break: %d" % ceili(clock))
	lift = move_toward(lift, 1.0 if on_break else 0.0, delta * (0.5 if on_break else 1.6))
	villagers.lift = smoothstep(0.0, 1.0, lift)


func start_break() -> void:
	on_break = true
	clock = BREAK_TIME
	hud.announce("Gravity has gone on its break", "Jump!")
	$"../Sounds".sting("stretch", -9.0, 0.8)


func end_break() -> void:
	on_break = false
	clock = WORK_TIME
	hud.countdown("")
	hud.announce("Gravity is back", "It says sorry. It does not look sorry.")
	$"../Sounds".sting("falling", -9.0, 1.4)


func in_riverbed(p: Vector3) -> bool:
	var on_bridge: bool = absf(p.z) < 2.6 and p.y > village.walk_height(p.x, 0.0) - 0.5
	return absf(p.x - village.RIVER_X) < 6.5 and p.y < 6.0 and not on_bridge


func _gravity_here() -> float:
	var g := 1.0
	if in_riverbed(player.position):
		g = RIVER_GRAVITY
	if on_break:
		g = minf(g, BREAK_GRAVITY)
	return g


# Pots, baskets and lunches that sit around the village until gravity stops caring.
func _loose_things() -> void:
	var spots := [[-5.6, 33], [-5.2, 30.5], [6.4, 30.6], [5.6, 33.8], [-6.2, 9.8], [-9.4, 9.2], [6.6, 10.4], [7.4, 3.6], [-7.0, -7.4], [-10.6, -4.0], [9.6, -13.8],
		[12.6, -11.6], [-20.6, 4.8], [-22.2, 5.6], [-14.6, -15.6], [-11.4, -17.4], [14.2, 12.8], [10.4, 17.0], [20.4, -3.2], [41.0, -5.0], [48.6, -4.0], [3.4, 19.5], [-3.4, 21.0], [3.2, -16.0], [-3.2, -20.5]]
	for i in spots.size():
		var n := Node3D.new()
		n.position = Vector3(spots[i][0], village.height(spots[i][0], spots[i][1]), spots[i][1])
		add_child(n)
		Look.model(["pot", "basket", "plate", "crate"][i % 4], n)
		n.rotation.y = _rng.randf() * TAU
		loose.append({"node": n, "ground": n.position.y, "high": _rng.randf_range(1.6, 4.2), "beat": _rng.randf() * TAU, "fall": 0.0, "squash": 0.0})


func _float_things(delta: float) -> void:
	var t := Time.get_ticks_msec() * 0.001
	for o in loose:
		var n: Node3D = o.node
		if on_break:
			var goal: float = o.ground + o.high + sin(t * 1.3 + o.beat) * 0.25
			n.position.y = lerpf(n.position.y, goal, 1.0 - exp(-0.7 * delta))
			n.rotation.x += delta * 0.5 * sin(o.beat)
			n.rotation.z += delta * 0.4 * cos(o.beat)
			o.fall = 0.0
		elif n.position.y > o.ground:      # remember to fall, then thud
			o.fall += 14.0 * delta
			n.position.y = maxf(n.position.y - o.fall * delta, o.ground)
			n.rotation.x = lerp_angle(n.rotation.x, 0.0, 1.0 - exp(-8.0 * delta))
			n.rotation.z = lerp_angle(n.rotation.z, 0.0, 1.0 - exp(-8.0 * delta))
			if n.position.y <= o.ground:
				$"../Sounds".play("thud", n.global_position, 0.0, 1.3, 20.0)
				o.squash = 0.35
				n.rotation.x = 0.0
				n.rotation.z = 0.0
		o.squash = move_toward(o.squash, 0.0, delta * 1.4)
		n.scale = Vector3(1.0 + o.squash * 0.5, 1.0 - o.squash, 1.0 + o.squash * 0.5)


# ---------------------------------------------------------------- the fountain

func _floating_pool() -> void:
	Look.model("pool", self, Vector3(0, POOL_TOP, 0))
	_pool = StaticBody3D.new()
	_pool_shape = CollisionShape3D.new()
	var disc := CylinderShape3D.new()
	disc.radius = 2.65
	disc.height = 0.3
	_pool_shape.shape = disc
	_pool.position.y = POOL_TOP - 0.15
	_pool.add_child(_pool_shape)
	add_child(_pool)
	_water(420, 0.55, Vector3(0, 1.7, 0), 0.30, Vector3.UP, 5.6, Vector3(0, 2.5, 0), Vector2(0.10, 0.55), 0.55)   # rising
	_water(200, 1.9, Vector3(0, 0.5, 0), 2.9, Vector3.UP, 0.4, Vector3(0, 1.6, 0), Vector2(0.045, 0.14), 0.8)       # drops leaving the pool
	_water(320, 2.6, Vector3(0, POOL_TOP - 0.2, 0), 2.9, Vector3.DOWN, 0.4, Vector3(0, -1.6, 0), Vector2(0.03, 0.26), 0.8)  # mist raining back


func _water(amount: int, life: float, from: Vector3, radius: float, way: Vector3, speed: float, pull: Vector3, size: Vector2, alpha: float) -> void:
	var p := GPUParticles3D.new()
	p.amount = amount
	p.lifetime = life
	p.preprocess = life
	p.position = from
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	m.emission_ring_axis = Vector3.UP
	m.emission_ring_radius = radius
	m.emission_ring_inner_radius = 0.0 if radius < 1.0 else radius - 0.7
	m.emission_ring_height = 0.1
	m.direction = way
	m.spread = 4.0
	m.initial_velocity_min = speed * 0.85
	m.initial_velocity_max = speed * 1.15
	m.gravity = pull
	p.process_material = m
	var quad := QuadMesh.new()
	quad.size = size
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	mat.albedo_color = Color(0.50, 0.60, 0.82, alpha * 0.55)
	var fade := Gradient.new()              # drops with soft edges
	fade.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0)])
	var drop := GradientTexture2D.new()
	drop.gradient = fade
	drop.fill = GradientTexture2D.FILL_RADIAL
	drop.fill_from = Vector2(0.5, 0.5)
	drop.fill_to = Vector2(0.5, 0.0)
	mat.albedo_texture = drop
	quad.material = mat
	p.draw_pass_1 = quad
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-4, -8, -4), Vector3(8, 16, 8))
	add_child(p)


func _fountain_launch() -> void:
	var p: Vector3 = player.position
	if Vector2(p.x, p.z).length() < 2.95 and p.y < 1.2 and player.velocity.y <= 0.5:
		player.launch(15.0 if on_break else 8.4)
		$"../Sounds".play("splash", p, 4.0)


# ---------------------------------------------------------------- leaves that never land

func _river_leaves() -> void:
	var tool := SurfaceTool.new()               # a pointed leaf, folded a little along the middle
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim := [Vector3(-0.11, 0, 0), Vector3(-0.04, 0.045, 0.02), Vector3(0.03, 0.04, 0.02), Vector3(0.10, 0, 0), Vector3(0.03, -0.04, 0.02), Vector3(-0.04, -0.045, 0.02)]
	for i in 6:
		for v in [Vector3(0, 0, -0.012), rim[i], rim[(i + 1) % 6]]:
			tool.set_normal(Vector3(0, v.y * 6.0, 1).normalized())
			tool.set_color(Color.WHITE)
			tool.add_vertex(v)
	var leaf := tool.commit()
	var mat := StandardMaterial3D.new()
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.roughness = 0.8
	leaf.surface_set_material(0, mat)
	_leaves = MultiMesh.new()
	_leaves.transform_format = MultiMesh.TRANSFORM_3D
	_leaves.use_colors = true
	_leaves.mesh = leaf
	_leaves.instance_count = 260
	for i in 260:
		_leaves.set_instance_color(i, [Color("a85f28"), Color("8a3a26"), Color("b08636"), Color("6e5630")][i % 4])
		_leaf_info.append([village.RIVER_X + _rng.randf_range(-5.5, 5.5), _rng.randf_range(-1.8, 3.0), _rng.randf_range(-38, 38), _rng.randf() * TAU, _rng.randf_range(0.3, 0.9)])
	var node := MultiMeshInstance3D.new()
	node.multimesh = _leaves
	node.custom_aabb = AABB(Vector3(20, -5, -45), Vector3(24, 14, 90))
	add_child(node)


func _move_leaves() -> void:
	if absf(player.position.x - village.RIVER_X) > 45.0:
		return                     # too far away to see, so do not waste time
	var t := Time.get_ticks_msec() * 0.001
	for i in _leaf_info.size():
		var l: Array = _leaf_info[i]
		var s: float = t * l[4] + l[3]
		var at := Vector3(l[0] + sin(s) * 0.8, l[1] + sin(s * 1.7) * 0.35, l[2] + cos(s * 0.8) * 0.8)
		_leaves.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(s * 0.9, s, sin(s) * 1.2)), at))


# ---------------------------------------------------------------- the alley that ends on a roof

func _two_arches() -> void:
	var low := _arch(self, Vector3(-37.5, village.height(-37.5, 5.4), 5.4), PI / 2)
	var high := _arch(village.cow_roof, Vector3(-3.6, 4.25, 2.2), PI / 2)
	arches = [low, high]


func _arch(parent: Node3D, pos: Vector3, turn: float) -> Node3D:
	var a := Node3D.new()
	a.position = pos
	a.rotation.y = turn
	parent.add_child(a)
	Look.model("arch", a, Vector3.ZERO, 0.0, true)
	Shapes.box(a, Vector3(1.7, 2.3, 0.05), Vector3(0, 1.15, -0.05), Color("b5562f"), false, Vector3.ZERO, 0.35)
	Shapes.cylinder(a, 0.85, 0.85, 0.05, Vector3(0, 2.28, -0.05), Color("b5562f"), false, Vector3(PI / 2, 0, 0), 0.35)
	village.add_flame(Look.light(a, Vector3(0, 1.6, 0.9), "warm", 1.4, 5.0), null, false)
	return a


func _arch_travel(delta: float) -> void:
	_arch_rest -= delta
	if _arch_rest > 0.0:
		return
	for i in 2:
		var p: Vector3 = arches[i].to_local(player.global_position)
		if absf(p.x) < 0.85 and absf(p.z) < 0.4 and p.y > -0.6 and p.y < 2.6:
			var exit: Node3D = arches[1 - i]
			_arch_rest = 1.0
			player.teleport(exit.to_global(Vector3(0, 0.05, 1.1)))
			player.face(exit.global_basis.z)
			hud.announce("Was that not an alley?" if i == 0 else "And back down again", "")
			return
