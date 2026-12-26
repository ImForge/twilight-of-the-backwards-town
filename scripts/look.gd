class_name Look
# look.gd - decides what everything is MADE OF (wood, mud, skin, water...)
# The 3D models only carry the NAMES of their materials. Here each name gets its real look.

static var _made := {}         # every material we already made, so we never make one twice
static var _info := {}         # models/village.json: walls you can bump into, and light spots

# name: [roughness, bumpiness, shows both sides]
const SOLID := {"wood": [0.82, 1.0, false], "mud": [0.97, 0.9, false], "thatch": [1.0, 1.2, true], "rock": [0.86, 1.1, false],
	"cobble": [0.8, 1.2, false], "bark": [0.95, 1.2, true], "dirt": [1.0, 1.0, false]}
# name: [colour, roughness, metal]
const PLAIN := {"clay": [Color.WHITE, 0.72, 0.0], "brass": [Color.WHITE, 0.32, 0.85], "iron": [Color.WHITE, 0.55, 0.6], "bamboo": [Color.WHITE, 0.55, 0.0],
	"bottle": [Color.WHITE, 0.08, 0.0], "fruit": [Color.WHITE, 0.35, 0.0], "leather": [Color.WHITE, 0.5, 0.0], "dial": [Color(1.3, 1.25, 1.1), 0.7, 0.0]}
const CARDS := {"leaves": 0.05, "leaves_dry": 0.05, "blades": 0.09, "flowers": 0.05, "fringe": 0.012}   # how much the wind moves them
const LIGHTS := {"warm": Color(1.0, 0.70, 0.43), "fire": Color(1.0, 0.55, 0.26), "cold": Color(0.66, 0.80, 1.0)}

const CARD_CODE := "
shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap;
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic;
uniform float sway;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float move = sin(TIME * 1.7 + w.x * 0.8 + w.z * 0.6) + 0.5 * sin(TIME * 4.1 + w.x * 2.3 + w.y * 2.0);
	VERTEX.xz += move * sway * clamp(VERTEX.y * 0.6, 0.0, 1.0) * vec2(0.8, 0.5);
}
void fragment() {
	vec4 c = texture(tex, UV);
	ALBEDO = c.rgb * COLOR.rgb * 2.0;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.38;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(tex, 0));
	ROUGHNESS = 0.9; SPECULAR = 0.15;
	BACKLIGHT = c.rgb * 0.25;
}"

# Skin, cloth and fur. The pattern is glued to the resting body, so it does not slide when they move.
const BODY_CODE := "
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D bumps : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint = vec3(1.0);
uniform float size = 3.0;
uniform float depth = 1.0;
uniform float rough = 0.85;
uniform float shine = 0.3;
uniform float fuzz = 0.0;
uniform float red = 0.0;
varying vec3 rest;
void vertex() { rest = vec3(UV, UV2.x); }
vec3 bump(vec2 uv, vec3 n, vec3 p) {
	vec3 px = dFdx(p), py = dFdy(p); vec2 ux = dFdx(uv), uy = dFdy(uv);
	vec3 a = cross(py, n), b = cross(n, px);
	vec3 t = a * ux.x + b * uy.x, s = a * ux.y + b * uy.y;
	float k = inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-20));
	vec2 m = (texture(bumps, uv).xy * 2.0 - 1.0) * depth;
	return t * k * m.x + s * k * m.y;
}
void fragment() {
	vec3 flat_n = normalize(cross(dFdx(rest), dFdy(rest)) + 1e-9);
	vec3 w = pow(abs(flat_n), vec3(3.0)); w /= w.x + w.y + w.z;
	vec3 p = rest * size;
	vec3 c = texture(tex, p.zy).rgb * w.x + texture(tex, p.xz).rgb * w.y + texture(tex, p.xy).rgb * w.z;
	vec3 n = normalize(NORMAL);
	vec3 d = bump(p.zy, n, VERTEX) * w.x + bump(p.xz, n, VERTEX) * w.y + bump(p.xy, n, VERTEX) * w.z;
	NORMAL = normalize(n - d);
	ALBEDO = c * COLOR.rgb * tint;
	ROUGHNESS = rough; SPECULAR = shine;
	RIM = fuzz; RIM_TINT = 0.6;
	BACKLIGHT = vec3(red, red * 0.25, red * 0.15);
}"

const WATER_CODE := "
shader_type spatial;
render_mode cull_disabled;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float wave(vec2 p) {
	float r = length(p);
	return sin(r * 9.0 - TIME * 5.0) * 0.5 + sin(p.x * 7.0 + TIME * 2.1) * 0.3 + sin(p.y * 9.0 - TIME * 1.7 + p.x * 3.0) * 0.3 + sin((p.x + p.y) * 17.0 + TIME * 3.0) * 0.12;
}
void fragment() {
	vec2 e = vec2(0.02, 0.0);
	float h = wave(w.xz);
	vec3 n = normalize(vec3(h - wave(w.xz + e.xy), 0.55, h - wave(w.xz + e.yx)));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = vec3(0.035, 0.06, 0.075) + 0.05 * smoothstep(0.7, 1.1, h);
	ROUGHNESS = 0.06; SPECULAR = 0.8;
}"

# Washing on the line, blowing in the evening wind.
const CLOTH_CODE := "
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D bumps : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color;
uniform float stripes = 0.0;
uniform float phase = 0.0;
void vertex() {
	float down = UV.y;
	float a = UV.x * 13.0 + phase;
	float puff = sin(TIME * 1.1 + phase) * 0.5 + 0.7;
	VERTEX.z += (sin(a) * 0.045 + sin(a * 2.3 + 1.0) * 0.018) * (1.0 - down * 0.4);
	VERTEX.z += down * down * (0.22 * puff + 0.06 * sin(TIME * 2.7 - down * 4.0 + UV.x * 3.0 + phase));
	VERTEX.y -= 0.05 * sin(UV.x * 3.1416) * (1.0 - down) + 0.03 * sin(a * 0.7) * down;
	NORMAL = normalize(vec3(-cos(a) * 0.55 - cos(a * 2.3 + 1.0) * 0.25, 0.1, 1.0));
}
void fragment() {
	vec3 c = tint * texture(tex, UV * 2.2).rgb;
	float s = step(0.5, fract(UV.y * stripes));
	c *= mix(1.0, 0.55, s * step(0.5, stripes));
	c *= mix(1.0, 0.45, smoothstep(0.93, 0.95, UV.y) * (1.0 - smoothstep(0.97, 0.98, UV.y)));
	ALBEDO = c; NORMAL_MAP = texture(bumps, UV * 2.2).rgb; ROUGHNESS = 0.95; SPECULAR = 0.2; BACKLIGHT = tint * 0.35;
}"


static func tex(name: String) -> Texture2D:
	return load("res://textures/" + name)


static func _shader(code: String) -> Shader:
	var key := "shader" + str(code.hash())
	if not _made.has(key):
		var s := Shader.new()
		s.code = code
		_made[key] = s
	return _made[key]


static func material(name: String) -> Material:
	if _made.has(name):
		return _made[name]
	var m: Material
	var s := StandardMaterial3D.new()
	s.vertex_color_use_as_albedo = true
	s.albedo_color = Color(1.353, 1.353, 1.353)       # the models store colours at half brightness
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m = s
	if SOLID.has(name) or name == "cloth_plain":
		var info: Array = SOLID.get(name, [0.95, 1.0, true])
		var file := "cloth" if name == "cloth_plain" else name
		s.albedo_texture = tex(file + "_c.jpg")
		s.normal_enabled = true
		s.normal_texture = tex(file + "_n.png")
		s.normal_scale = info[1]
		s.roughness = info[0]
		s.metallic_specular = 0.35
		if name == "wood":
			s.albedo_color *= Color(0.90, 0.95, 1.02)       # old wood goes a little grey
		if name == "cloth_plain":
			s.vertex_color_is_srgb = true
			s.albedo_color = Color(1.95, 1.95, 1.95)
		if info[2]:
			s.cull_mode = BaseMaterial3D.CULL_DISABLED
	elif PLAIN.has(name):
		s.vertex_color_is_srgb = true
		s.albedo_color = Color(1.95, 1.95, 1.95) * PLAIN[name][0]
		s.roughness = PLAIN[name][1]
		s.metallic = PLAIN[name][2]
		s.cull_mode = BaseMaterial3D.CULL_DISABLED
	elif CARDS.has(name):
		var c := ShaderMaterial.new()
		c.shader = _shader(CARD_CODE)
		c.set_shader_parameter("tex", tex(name + "_c.png"))
		c.set_shader_parameter("sway", CARDS[name])
		m = c
	elif name == "water":
		var w := ShaderMaterial.new()
		w.shader = _shader(WATER_CODE)
		m = w
	elif name.begins_with("flame_") or name == "ember":
		s.vertex_color_use_as_albedo = false
		s.albedo_color = Color.BLACK
		s.emission_enabled = true
		s.emission = LIGHTS[name.trim_prefix("flame_")] if name != "ember" else Color(1.0, 0.25, 0.04)
		s.emission_energy_multiplier = 7.0 if name != "ember" else 2.2
	elif name.begins_with("glass_"):
		s.vertex_color_use_as_albedo = false
		s.albedo_color = Color(0.9, 0.9, 0.9, 0.35)
		s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		s.roughness = 0.1
		s.emission_enabled = true
		s.emission = LIGHTS[name.trim_prefix("glass_")]
		s.emission_energy_multiplier = 1.3
	_made[name] = m
	return m


# Wood, mud or stone for simple shapes that have no texture layout of their own.
static func paint(name: String, c := Color.WHITE, scale := 0.7) -> StandardMaterial3D:
	var key := "paint" + name + c.to_html() + str(scale)
	if not _made.has(key):
		var s: StandardMaterial3D = material(name).duplicate()
		s.vertex_color_use_as_albedo = false
		s.albedo_color = c
		s.uv1_triplanar = true
		s.uv1_scale = Vector3.ONE * scale
		_made[key] = s
	return _made[key]


static func body(name: String, tint := Color.WHITE) -> Material:
	var key := "body" + name + tint.to_html()
	if _made.has(key):
		return _made[key]
	tint = tint.srgb_to_linear()
	if name == "eye":
		var e := StandardMaterial3D.new()
		e.vertex_color_use_as_albedo = true
		e.roughness = 0.08
		e.metallic_specular = 0.7
		_made[key] = e
		return e
	var kind: String = {"skin": "skin", "hide": "hide", "hair": "hide", "horn": "skin"}.get(name, "cloth")
	var m := ShaderMaterial.new()
	m.shader = _shader(BODY_CODE)
	m.set_shader_parameter("tex", tex(kind + "_c.jpg"))
	m.set_shader_parameter("bumps", tex(kind + "_n.png"))
	m.set_shader_parameter("tint", Vector3(tint.r, tint.g, tint.b))
	var p: Array = {"skin": [6.0, 0.5, 0.52, 0.45, 0.0, 0.10], "hide": [2.2, 0.5, 0.62, 0.4, 0.05, 0.0]}.get(kind, [2.6, 0.9, 0.95, 0.15, 0.0, 0.0])
	for i in 6:
		m.set_shader_parameter(["size", "depth", "rough", "shine", "fuzz", "red"][i], p[i])
	_made[key] = m
	return m


# Puts a model in the world, dressed in the right materials.
static func model(name: String, parent: Node3D = null, pos := Vector3.ZERO, turn := 0.0, solid := false) -> Node3D:
	var node: Node3D = load("res://models/%s.glb" % name).instantiate()
	node.position = pos
	node.rotation.y = turn
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			mesh.set_surface_override_material(i, material(mesh.mesh.surface_get_material(i).resource_name))
	if parent:
		parent.add_child(node)
	if solid:
		walls(name, node)
	return node


static func mesh_of(name: String) -> Mesh:          # only the mesh, for drawing thousands of copies
	var node: Node3D = load("res://models/%s.glb" % name).instantiate()
	var mesh: Mesh = node.find_children("*", "MeshInstance3D", true, false)[0].mesh.duplicate()
	for i in mesh.get_surface_count():
		mesh.surface_set_material(i, material(mesh.surface_get_material(i).resource_name))
	node.free()
	return mesh


static func info(name: String) -> Dictionary:
	if _info.is_empty():
		_info = JSON.parse_string(FileAccess.get_file_as_string("res://models/village.json"))
	return _info.get(name, {"boxes": [], "lights": []})


static func walls(name: String, node: Node3D) -> StaticBody3D:
	var body_node := StaticBody3D.new()
	for b in info(name).boxes:
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(b[3], b[4], b[5])
		shape.shape = box
		shape.position = Vector3(b[0], b[1], b[2])
		shape.rotation = Vector3(b[6], b[7], b[8])
		body_node.add_child(shape)
	body_node.set_meta("floor", "wood" if name in ["bar", "cowroof"] else "dirt")
	node.add_child(body_node)
	return body_node


static func light(parent: Node3D, pos: Vector3, kind: String, energy := 1.0, reach := 7.0, shadow := false) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = LIGHTS[kind]
	l.light_energy = energy
	l.omni_range = reach
	l.omni_attenuation = 1.3
	l.light_size = 0.04
	l.light_volumetric_fog_energy = 1.6
	l.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID
	l.shadow_enabled = shadow
	l.shadow_bias = 0.06
	l.shadow_blur = 1.5
	l.distance_fade_enabled = true           # far lights switch off by themselves, to stay fast
	l.distance_fade_begin = 38.0
	l.distance_fade_length = 10.0
	l.distance_fade_shadow = 12.0
	parent.add_child(l)
	return l
