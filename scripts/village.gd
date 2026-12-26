extends Node3D
# village.gd - the ground, and where every building, tree, lamp and flower stands.
# The buildings themselves are models from tools/make_village.py. You can walk into them.
# North is -Z (towards the sun). East is +X. One unit is one metre.

const RIVER_X := 32.0            # the dry riverbed runs north to south here

# Every place you can discover: name, position (x, z) and how close counts as "there".
var places := [
	{"name": "Fountain Square", "at": Vector2(0, 0), "radius": 10.0},
	{"name": "The Wooden Bar", "at": Vector2(-17, 20), "radius": 11.5},
	{"name": "The Old Clock Tower", "at": Vector2(17, -20), "radius": 9.0},
	{"name": "The Laundry Lines", "at": Vector2(-29, -1), "radius": 9.0},
	{"name": "The Cow Roof", "at": Vector2(-19, -23), "radius": 11.5},
	{"name": "The Soft Gravity Bridge", "at": Vector2(RIVER_X, 0), "radius": 7.0},
	{"name": "The Mirror Bakery", "at": Vector2(18, 19), "radius": 9.0},
	{"name": "The Post Hut", "at": Vector2(46, -5), "radius": 8.0},
]
var lamps := []                  # the lamp posts that lean towards you
var fires := []                  # places where a fire is burning (sounds.gd puts a crackle there)
var fountain: Node3D
var clock_hands := []            # [minute hand, hour hand] on each side of the tower
var tower: Node3D
var cow_roof: Node3D
var talkers := []                # things you can press E on: {node, who, line}

# Dirt paths, as pairs of points. The ground colour reads this list.
var _paths := [
	[Vector2(0, -60), Vector2(0, 60)], [Vector2(-60, 0), Vector2(60, 0)],
	[Vector2(0, 14), Vector2(-14, 15)], [Vector2(0, 14), Vector2(14, 15)],
	[Vector2(0, -14), Vector2(16, -16)], [Vector2(0, -14), Vector2(-18, -17)],
]
# Buildings need flat ground: middle x, middle z, flat radius. Around it the ground slopes for 4 metres.
var _pads := [Vector3(-17, 20, 7.5), Vector3(17, -20, 5.0), Vector3(-19, -23, 8.0), Vector3(18, 19, 5.4), Vector3(46, -7.5, 4.8), Vector3(24.5, 16.5, 1.6),
	Vector3(-34, 13, 4.8), Vector3(-33, -15, 4.8), Vector3(-9, 35, 4.8), Vector3(10, 32, 4.8), Vector3(27, 32, 4.8)]
var _pad_height := []
var lamp_shadows := 3            # how many of the nearest lamps make shadows. Shadows are the slowest thing to draw.
var _shadow_wait := 0.0
var _flames := []                # every lamp light: {light, power, glass, cold, beat, dark}
var _bumps := FastNoiseLite.new()
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_bumps.seed = 7
	_bumps.frequency = 0.05
	_rng.seed = 1750             # same "random" village every time
	for p in _pads:
		_pad_height.append(_wild_height(p.x, p.y))
	_ground()
	_fountain()
	_bar()
	_tower()
	_laundry()
	_cow_roof()
	_bridge()
	_bakery()
	_post_hut()
	_other_houses()
	_market()
	_gardens_and_fences()
	_trees()
	_grass_and_stones()
	_far_hills()


func _process(delta: float) -> void:
	# The clock runs backwards: one lap of the minute hand every 40 seconds.
	var t := Time.get_ticks_msec() * 0.001
	for hands in clock_hands:
		hands[0].rotation.z = t * TAU / 40.0
		hands[1].rotation.z = t * TAU / 480.0 + 1.0
	_lean_lamps(delta)
	_flicker(t, delta)
	_shadow_wait -= delta
	if _shadow_wait <= 0.0:
		_shadow_wait = 0.4
		_choose_shadows()


func _choose_shadows() -> void:
	var you: Vector3 = $"../Player".global_position
	var near := _flames.duplicate()
	near.sort_custom(func(a, b): return a.light.global_position.distance_squared_to(you) < b.light.global_position.distance_squared_to(you))
	for i in near.size():
		near[i].light.shadow_enabled = i < lamp_shadows and near[i].light.global_position.distance_to(you) < 12.0


# Fires dance all the time. The cold lamps are steady, but sometimes one blinks.
func _flicker(t: float, delta: float) -> void:
	for f in _flames:
		var k := 1.0
		if f.cold:
			f.dark -= delta
			if f.dark < -f.beat:                    # time for a bad moment
				f.dark = randf_range(0.25, 1.3)
				f.beat = randf_range(5.0, 22.0)
			if f.dark > 0.0:
				k = 0.12 if sin(t * 47.0 + f.beat) + sin(t * 31.0) > 0.0 else 0.85
			else:
				k = 0.96 + 0.04 * sin(t * 9.0 + f.beat)
		else:
			k = 0.86 + 0.10 * sin(t * 7.3 + f.beat) + 0.07 * sin(t * 13.7 + f.beat * 2.0)
		f.light.light_energy = f.power * k
		if f.glass:
			f.glass.emission_energy_multiplier = 1.4 * k


# Lamps lean in to listen. They lean much further when you are talking to somebody.
func _lean_lamps(delta: float) -> void:
	var you = $"../Player"
	for l in lamps:
		var gap: Vector3 = you.global_position - l.global_position
		gap.y = 0.0
		var near := smoothstep(8.0, 2.0, gap.length()) if gap.length() > 0.3 else 0.0
		var lean := near * (0.55 if you.frozen else 0.3)
		var goal := Basis.IDENTITY
		if lean > 0.001:
			goal = Basis(Vector3.UP.cross(gap.normalized()), lean)
		l.basis = l.basis.orthonormalized().slerp(goal, 1.0 - exp(-3.0 * delta))


# ---------------------------------------------------------------- the ground

# How high the ground is at any point. Everything is placed using this.
func height(x: float, z: float) -> float:
	var h := _wild_height(x, z)
	for i in _pads.size():
		var gap: float = Vector2(x - _pads[i].x, z - _pads[i].y).length() - _pads[i].z
		if gap < 4.0:
			h = lerpf(_pad_height[i], h, smoothstep(0.0, 4.0, gap))
	return h


func _wild_height(x: float, z: float) -> float:       # before anybody built anything
	var far := maxf(absf(x), absf(z))
	var calm := 1.0 - smoothstep(44.0, 54.0, far)      # flat at the edges, so wrapping is smooth
	var h := _bumps.get_noise_2d(x, z) * 0.7 * calm * smoothstep(9.0, 18.0, Vector2(x, z).length())
	h -= 3.2 * (1.0 - smoothstep(2.6, 8.2, absf(x - RIVER_X)))
	h += smoothstep(66.0, 125.0, far) * (9.0 + 9.0 * _bumps.get_noise_2d(x * 0.5 + 90.0, z * 0.5))
	return h


# The same, but it also knows about the bridge. Walkers use this one.
func walk_height(x: float, z: float) -> float:
	var h := height(x, z)
	if absf(x - RIVER_X) < 9.0 and absf(z) < 2.6:
		h = maxf(h, sin((x - RIVER_X + 9.0) / 18.0 * PI) * 2.0 - 0.45)
	return h


func path_distance(x: float, z: float) -> float:
	var p := Vector2(x, z)
	var best := p.length() - 8.5
	for line in _paths:
		best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, line[0], line[1])) - 2.4)
	return best


const GROUND_CODE := "
shader_type spatial;
uniform sampler2D dirt : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D dirt_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cobble : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cobble_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 paths[6];
varying vec3 w; varying vec3 up;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
void vertex() { w = VERTEX; up = NORMAL; }
void fragment() {
	vec2 p = w.xz;
	float n = noise(p * 0.35) * 0.6 + noise(p * 1.4) * 0.3 + noise(p * 5.0) * 0.1;      // blotches
	float road = 99.0;
	for (int i = 0; i < 6; i++) {
		vec2 a = paths[i].xy, d = paths[i].zw - a;
		road = min(road, distance(p, a + d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0)));
	}
	float edge = min(road - 2.4, length(p) - 8.5);
	float g = smoothstep(-0.5, 2.0, edge + (n - 0.5) * 3.6);
	float river = 1.0 - smoothstep(3.0, 6.5, abs(p.x - 32.0) + (n - 0.5) * 3.0);
	g *= 1.0 - river;
	float worn = noise(p * 0.8 + 7.0);
	float square = 1.0 - smoothstep(6.6, 8.6, length(p) + (n - 0.5) * 3.0);
	square = max(square, (1.0 - smoothstep(1.2, 2.2, road + (n - 0.5) * 2.0)) * smoothstep(17.0, 11.0, length(p)));
	square *= smoothstep(0.20, 0.42, worn + 0.15);                                       // missing stones
	// two sizes of the same picture mixed together, so you do not notice it repeating
	vec3 cd = mix(texture(dirt, p * 0.36).rgb, texture(dirt, p.yx * 0.13 + 0.3).rgb, 0.45);
	vec3 cg = mix(texture(grass, p * 0.42).rgb, texture(grass, p.yx * 0.17).rgb, 0.4);
	vec3 cc = texture(cobble, p * 0.40).rgb;
	vec2 nd = texture(dirt_n, p * 0.36).xy - 0.5, ng = texture(grass_n, p * 0.42).xy - 0.5, nc = texture(cobble_n, p * 0.40).xy - 0.5;
	vec3 c = mix(cd, cg, g);
	vec2 t = mix(nd, ng, g);
	c = mix(c, cc, square); t = mix(t, nc * 1.3, square);
	// wheel ruts, pressed into the soft road by many carts
	float wob = (noise(p * 0.5) - 0.5) * 0.5;
	float rut = max(smoothstep(0.20, 0.05, abs(road - 0.75 + wob)), smoothstep(0.20, 0.05, abs(road - 2.35 + wob))) * (1.0 - g) * (1.0 - square) * step(8.0, length(p)) * (0.4 + worn);
	c *= 1.0 - 0.42 * rut;
	c *= 0.72 + 0.55 * n;
	c = mix(c, c * vec3(1.25, 1.15, 1.05), river * 0.7);
	vec3 nn = normalize(up + vec3(t.x * 1.7 + dFdx(rut) * 0.0, 0.0, -t.y * 1.7));
	NORMAL = normalize((VIEW_MATRIX * vec4(nn, 0.0)).xyz);
	ALBEDO = c * 1.12; ROUGHNESS = mix(0.96, 0.62, square * 0.7 + rut * 0.35); SPECULAR = 0.35;
}"


func _ground() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := 130
	var row := half * 2 + 1
	for i in row:
		for j in row:
			var x := float(-half + j)
			var z := float(-half + i)
			tool.add_vertex(Vector3(x, height(x, z), z))
	for i in row - 1:
		for j in row - 1:
			var a := i * row + j
			for index in [a, a + 1, a + row, a + 1, a + row + 1, a + row]:
				tool.add_index(index)
	tool.generate_normals()
	var shader := Shader.new()
	shader.code = GROUND_CODE
	var m := ShaderMaterial.new()
	m.shader = shader
	for name in ["dirt", "grass", "cobble"]:
		m.set_shader_parameter(name, Look.tex(name + "_c.jpg"))
		m.set_shader_parameter(name + "_n", Look.tex(name + "_n.png"))
	var lines := []
	for line in _paths:
		lines.append(Vector4(line[0].x, line[0].y, line[1].x, line[1].y))
	m.set_shader_parameter("paths", lines)
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = m
	add_child(node)
	node.create_trimesh_collision()


# ---------------------------------------------------------------- helpers

# An empty node standing on the ground. "turn" is in degrees. Fronts face +Z before turning.
func _spot(x: float, z: float, turn := 0.0) -> Node3D:
	var node := Node3D.new()
	node.position = Vector3(x, height(x, z), z)
	node.rotation_degrees.y = turn
	add_child(node)
	return node


# A model standing on the ground, with walls you bump into and its own lamps lit.
func _put(model: String, x: float, z: float, turn := 0.0) -> Node3D:
	var s := _spot(x, z, turn)
	_furnish(s, model)
	return s


func _furnish(s: Node3D, model: String) -> void:
	var node := Look.model(model, s, Vector3.ZERO, 0.0, true)
	var glass := {}
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var n: String = mesh.mesh.surface_get_material(i).resource_name
			if n.begins_with("glass_"):              # its own copy, so it can blink alone
				glass[n.trim_prefix("glass_")] = Look.material(n).duplicate()
				mesh.set_surface_override_material(i, glass[n.trim_prefix("glass_")])
	for l in Look.info(model).lights:
		var power: float = {"cold": 1.9, "warm": 1.7, "fire": 2.2}[l[3]]
		var reach: float = {"cold": 8.5, "warm": 6.5, "fire": 5.0}[l[3]]
		if model == "bar" and l[3] == "warm":         # a big room needs brighter lamps
			power = 3.2
			reach = 9.0
		add_flame(Look.light(s, Vector3(l[0], l[1], l[2]), l[3], power, reach), glass.get(l[3]), l[3] == "cold")
		if l[3] == "fire":
			fires.append(s.get_child(-1))


func add_flame(light: OmniLight3D, glass, cold: bool) -> void:
	light.add_to_group("lamps")
	_flames.append({"light": light, "power": light.light_energy, "glass": glass, "cold": cold, "beat": _rng.randf_range(3.0, 20.0), "dark": 0.0})


# A villager who stands still and talks.
func _talker(x: float, z: float, who: String, line: String, body: String, tints := {}) -> void:
	var t := _spot(x, z)
	var f := Figure.create(body, tints, 1.0 if body != "pigeon" else 1.25)
	f.watch = $"../Player"
	if body == "pigeon":            # stands on a barrel, because of its rank
		Look.model("barrel", t, Vector3.ZERO, 0.0, true)
		f.position.y = 0.8
	else:
		var solid := StaticBody3D.new()       # you cannot walk through people
		var shape := CollisionShape3D.new()
		var tube := CylinderShape3D.new()
		tube.radius = 0.32
		tube.height = 1.7
		shape.shape = tube
		shape.position.y = 0.85
		solid.add_child(shape)
		t.add_child(solid)
	t.add_child(f)
	# Face the middle of the village.
	t.rotation.y = atan2(-x, -z) if Vector2(x, z).length() > 7.0 else 0.0
	talkers.append({"node": t, "who": who, "line": line, "figure": f})


func dress(shirt: String, legs: String, turban: String) -> Dictionary:     # clothes in three colours
	return {"cloth_a": Color(shirt), "cloth_b": Color(legs), "cloth_c": Color(turban)}


# ---------------------------------------------------------------- the eight places

func _fountain() -> void:
	fountain = _put("fountain", 0, 0)
	_talker(3.2, 5.2, "Fountain keeper", "fountain", "elder", dress("8fa0a8", "b9ad95", "2f5f7a"))


func _bar() -> void:
	_put("bar", -17, 20, 135)          # turned to look at the square
	_talker(-10.2, 14.6, "Bar owner", "bar", "innkeeper", dress("94543f", "b3a283", "c08a35"))


func _tower() -> void:
	tower = _put("tower", 17, -20)
	for i in 4:                              # two hands for the clock on each side
		var side := Node3D.new()
		side.rotation.y = PI / 2 * i
		tower.add_child(side)
		var hands := []
		for size in [Vector3(0.12, 1.65, 0.03), Vector3(0.17, 1.1, 0.03)]:
			var hand := Node3D.new()          # turns around the middle of the clock
			hand.position = Vector3(0, 18.4, 3.05 + 0.03 * hands.size())
			side.add_child(hand)
			Shapes.box(hand, size, Vector3(0, size.y * 0.42, 0), Color("17110f"), false)
			Shapes.box(hand, Vector3(size.x * 2.2, 0.12, 0.03), Vector3(0, size.y * 0.78, 0), Color("17110f"), false, Vector3(0, 0, PI / 4))
			hands.append(hand)
		clock_hands.append(hands)
		add_flame(Look.light(side, Vector3(0, 17.2, 4.6), "warm", 2.6, 6.0), null, false)   # lights up the dial
	_talker(13.2, -13.8, "Tower guard", "tower", "farmer", dress("54486e", "8f866f", "7d2f28"))


func _laundry() -> void:
	var cloth := [Color("a8402c"), Color("c0923c"), Color("47688f"), Color("cfc3a8"), Color("7a4a78"), Color("66805a")]
	var shader := Shader.new()
	shader.code = Look.CLOTH_CODE
	for z in [-7.0, -3.6, 4.4]:
		var line := _spot(-29, z)
		for x in [-5.0, 5.0]:
			Shapes.add(line, _tube(0.07, 0.11, 3.7), Vector3(x, 1.6, 0), Look.paint("bark", Color(1.5, 1.4, 1.25)), true, Vector3(0, 0, x * 0.008))
		Shapes.cylinder(line, 0.014, 0.014, 10.0, Vector3(0, 3.2, 0), Color("8a7a5c"), false, Vector3(0, 0, PI / 2), 0.0, 5)
		for i in 7:
			var sheet := PlaneMesh.new()
			sheet.orientation = PlaneMesh.FACE_Z
			sheet.size = Vector2(_rng.randf_range(0.8, 1.2), _rng.randf_range(1.1, 1.9))
			sheet.subdivide_width = 26
			sheet.subdivide_depth = 12
			var m := ShaderMaterial.new()
			m.shader = shader
			m.set_shader_parameter("tex", Look.tex("cloth_c.jpg"))
			m.set_shader_parameter("bumps", Look.tex("cloth_n.png"))
			m.set_shader_parameter("tint", cloth[_rng.randi() % 6])
			m.set_shader_parameter("stripes", float(_rng.randi() % 3) * 3.0)
			m.set_shader_parameter("phase", _rng.randf() * TAU)
			Shapes.add(line, sheet, Vector3(-4 + i * 1.33, 3.2 - sheet.size.y / 2, 0), m)
	_talker(-23.0, 3.6, "Washing woman", "laundry", "woman", {"cloth_a": Color("8a2f4c"), "cloth_b": Color("b97a2c"), "cloth_c": Color("b97a2c")})
	for p in [Vector2(-24.2, 4.6), Vector2(-22.0, 2.2)]:
		_put("basket", p.x, p.y)


func _tube(top: float, bottom: float, tall: float) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.top_radius = top
	m.bottom_radius = bottom
	m.height = tall
	m.radial_segments = 10
	return m


func _cow_roof() -> void:
	cow_roof = _put("cowroof", -19, -23, 25)
	_talker(-13.0, -16.2, "Cow traffic pigeon", "cows", "pigeon")


func _bridge() -> void:
	var b := _spot(RIVER_X, 0)
	b.position.y = 0
	_furnish(b, "bridge")
	_talker(22.4, 3.6, "Bridge sitter", "bridge", "traveller", dress("5d6e4c", "8a7a5f", "b56a2a"))


func _bakery() -> void:
	var b := _put("house_c", 18, 19, -135)
	var mirror := StandardMaterial3D.new()      # the famous mirror
	mirror.metallic = 1.0
	mirror.roughness = 0.04
	mirror.albedo_color = Color(0.85, 0.9, 1.0)
	var glass := BoxMesh.new()
	glass.size = Vector3(1.5, 1.7, 0.04)
	Shapes.add(b, glass, Vector3(-2.6, 1.35, 3.04), mirror)
	for side in [-1.0, 1.0]:
		var post := BoxMesh.new()
		post.size = Vector3(0.12, 1.95, 0.1)
		Shapes.add(b, post, Vector3(-2.6 + side * 0.8, 1.35, 3.05), Look.paint("wood", Color(1.1, 0.9, 0.7)))
		var bar := BoxMesh.new()
		bar.size = Vector3(1.72, 0.12, 0.1)
		Shapes.add(b, bar, Vector3(-2.6, 1.35 + side * 0.9, 3.05), Look.paint("wood", Color(1.1, 0.9, 0.7)))
	_put("oven", 24.5, 16.5, -75)
	_talker(11.8, 14.8, "Baker", "bakery", "innkeeper", dress("c9bda4", "a39474", "cfc4ad"))


func _post_hut() -> void:
	_put("house_b", 46, -7.5, 0)
	_talker(43.2, -3.0, "Postman", "post", "traveller", dress("9a5426", "6f6a58", "8a2f25"))


# ---------------------------------------------------------------- everything else

func _other_houses() -> void:
	_put("house_a", -34, 13, 160)
	_put("house_b", -33, -15, 20)
	_put("house_a", -9, 35, 90)
	_put("house_b", 10, 32, -90)
	_put("house_a", 27, 32, -150)


func _market() -> void:
	_put("stall_a", 8.6, 6.4, -120)
	_put("stall_b", -8.8, -5.6, 58)
	for p in [Vector2(4.6, 26), Vector2(-4.2, 13), Vector2(5.2, -12.6), Vector2(-14, -4.0), Vector2(15, 4.0), Vector2(-4.4, -34), Vector2(4.8, 45)]:
		var l := _spot(p.x, p.y)                     # the whole lamp can lean, so the post is inside
		lamps.append(l)
		var post := Node3D.new()
		post.rotation_degrees.y = 0.0 if p.x < 0 else 180.0      # the lamp hangs over the road
		if absf(p.x) > 10.0:
			post.rotation_degrees.y = 90.0 if p.y > 0 else -90.0
		l.add_child(post)
		_furnish(post, "lamppost")
	for p in [[6.6, 24.0, 20], [6.9, 24.9, -14], [-11.6, -2.6, 30], [11.8, 8.6, 10], [21.4, 13.2, 40], [-26.0, -12.2, 5], [42.2, -9.4, 0]]:
		_put("crate", p[0], p[1], p[2])
	for p in [Vector2(7.6, 23.6), Vector2(-12.4, -3.4), Vector2(20.6, 14.0), Vector2(-25.2, -12.8), Vector2(12.4, 7.8)]:
		_put("barrel", p.x, p.y)


# A row of fence pieces. Each piece is 4 metres long and stands on its own bit of ground.
func _fence(points: Array) -> void:
	for k in points.size() - 1:
		var from: Vector2 = points[k]
		var to: Vector2 = points[k + 1]
		var count := maxi(1, roundi(from.distance_to(to) / 4.0))
		for i in count:
			var a := from.lerp(to, float(i) / count)
			var b := from.lerp(to, float(i + 1) / count)
			var f := _spot((a.x + b.x) / 2, (a.y + b.y) / 2)
			f.position.y = (height(a.x, a.y) + height(b.x, b.y)) / 2
			f.rotation = Vector3(0, -(b - a).angle(), atan2(height(b.x, b.y) - height(a.x, a.y), a.distance_to(b)))
			Look.model("fence", f, Vector3.ZERO, 0.0 if i % 2 else PI, true).scale.x = a.distance_to(b) / 4.0


func _gardens_and_fences() -> void:
	_fence([Vector2(-4.6, 26.5), Vector2(-4.6, 31.0)])
	_fence([Vector2(-4.6, 39.0), Vector2(-4.6, 50.0)])
	_fence([Vector2(5.2, 36.5), Vector2(5.2, 43.0)])
	_fence([Vector2(-20, 7), Vector2(-28, 9)])
	_fence([Vector2(-6, -19.5), Vector2(-6.4, -31)])
	_fence([Vector2(4.8, -24), Vector2(4.8, -40)])
	_fence([Vector2(20, -6), Vector2(24, -13)])
	_fence([Vector2(12.5, -4.4), Vector2(20.5, -4.4)])
	_fence([Vector2(-16, -4.6), Vector2(-24, -4.4)])
	for g in [[-6.4, 28.8, 90], [6.9, 38.6, 90], [-26.5, 11.4, 160], [-27.8, -9.6, 20], [14.6, -7.0, 0], [21.6, 25.6, 30], [-18.6, 6.0, -14], [40.4, -12.0, 90], [-9.6, -21.0, 90]]:
		_put("garden", g[0], g[1], g[2])


func _trees() -> void:
	for p in [Vector2(20, 42), Vector2(25, 45), Vector2(18, 48)]:       # the tree council
		_tree(p.x, p.y, 1.1)
	_put("bamboo", 21.5, 38.5)
	_put("bamboo", -38.5, 10.0)
	_put("bamboo", 13.6, 37.6)
	for p in [Vector2(-42, 28), Vector2(-45, -30), Vector2(-28, 34), Vector2(9, -34), Vector2(43, 25), Vector2(42, -28), Vector2(-28, -36), Vector2(24, -36), Vector2(-13.5, 41.5), Vector2(-15.6, 8.6), Vector2(22.6, 9.0), Vector2(12.4, -28.5), Vector2(-39.5, -7)]:
		_tree(p.x, p.y, _rng.randf_range(0.95, 1.4))
	for i in 46:                                # trees far away, only for looks
		var a := TAU * i / 46.0
		var r := _rng.randf_range(84, 118)
		_tree(cos(a) * r, sin(a) * r, _rng.randf_range(1.6, 2.6))
		for mesh in get_child(-1).find_children("*", "MeshInstance3D", true, false):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _tree(x: float, z: float, size: float) -> void:
	var t := _spot(x, z, _rng.randf() * 360.0)
	t.scale = Vector3.ONE * size
	_furnish(t, ["tree_a", "tree_b", "tree_c"][_rng.randi() % 3])


# Thousands of small things. MultiMesh draws many copies in one go, so it stays fast.
# The village is cut into squares, and squares far away are not drawn at all.
func _scatter(model: String, count: int, near_paths: bool, low: float, high: float, see := 46.0) -> void:
	var squares := {}
	for i in count:
		var x := _rng.randf_range(-62, 62)
		var z := _rng.randf_range(-62, 62)
		var d := path_distance(x, z)
		if (near_paths and d > 4.0) or (not near_paths and d < 0.9 + _rng.randf()) or Vector2(x, z).length() < 5.0:
			continue
		if not near_paths and (absf(x - RIVER_X) < 5.5 or _inside_a_house(x, z)):
			continue
		var turned := Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(low, high))
		var key := Vector2i(floori(x / 16.0), floori(z / 16.0))
		if not squares.has(key):
			squares[key] = []
		squares[key].append(Transform3D(turned, Vector3(x, height(x, z), z)))
	var mesh := Look.mesh_of(model)
	for key in squares:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = mesh
		many.instance_count = squares[key].size()
		var middle := Vector3(key.x * 16.0 + 8.0, 0, key.y * 16.0 + 8.0)
		for i in squares[key].size():
			many.set_instance_transform(i, squares[key][i].translated(-middle))
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.position = middle
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = see
		add_child(node)


func _inside_a_house(x: float, z: float) -> bool:
	for p in _pads:
		if Vector2(x - p.x, z - p.y).length() < minf(p.z - 0.6, 5.0):
			return true
	return false


func _grass_and_stones() -> void:
	_scatter("stone", 3800, true, 0.15, 0.9, 30.0)
	_scatter("tuft", 15000, false, 0.6, 1.35, 46.0)
	_scatter("flowers", 900, false, 0.5, 0.9, 40.0)
	_scatter("bush", 420, false, 0.8, 1.6, 90.0)


func _far_hills() -> void:
	for i in 26:
		var a := TAU * i / 26.0
		Shapes.ball(self, Vector3(90, _rng.randf_range(24, 46), 60), Vector3(cos(a) * 175, -2, sin(a) * 175), Color("241c2c"))
