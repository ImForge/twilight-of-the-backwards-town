extends Node3D
# sky.gd - the evening that never ends: sky, sun, haze and overall colours.

const SUN_HEIGHT := 9.0     # degrees above the ground. Small = long shadows.
const SUN_SIDE := 24.0      # degrees to the left of north

const SKY_CODE := "
shader_type sky;
uniform vec3 top = vec3(0.10, 0.075, 0.23);
uniform vec3 violet = vec3(0.34, 0.17, 0.42);
uniform vec3 pink = vec3(0.80, 0.33, 0.36);
uniform vec3 gold = vec3(1.0, 0.56, 0.20);

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float cloud(vec2 p) {
	float v = 0.0, a = 0.5;
	for (int i = 0; i < 5; i++) { v += a * noise(p); p = p * 2.05 + 11.0; a *= 0.5; }
	return v;
}
void sky() {
	float h = max(EYEDIR.y, 0.0);
	float sunward = max(dot(EYEDIR, LIGHT0_DIRECTION), 0.0);
	float side = dot(normalize(EYEDIR.xz), normalize(LIGHT0_DIRECTION.xz)) * 0.5 + 0.5;
	vec3 low = mix(violet * 1.1, mix(pink, gold, pow(side, 3.0)), side);
	vec3 c = mix(low, mix(violet, pink, side * 0.35), smoothstep(0.0, 0.20, h));
	c = mix(c, violet, smoothstep(0.12, 0.38, h));
	c = mix(c, top, smoothstep(0.32, 0.95, h));
	// Clouds: stretched sideways, lit from below by the low sun.
	vec2 p = EYEDIR.xz / (h + 0.13) * vec2(0.8, 1.9) + vec2(TIME * 0.006, 0.0);
	float n = cloud(p);
	float cover = smoothstep(0.47, 0.68, n) * smoothstep(0.02, 0.12, h);
	float edge = smoothstep(0.68, 0.47, n);
	vec3 dark = mix(vec3(0.17, 0.10, 0.25), vec3(0.42, 0.18, 0.30), side * (1.0 - h));
	vec3 lit = mix(vec3(0.52, 0.27, 0.45), vec3(1.0, 0.47, 0.27), pow(side, 2.0) * (1.0 - smoothstep(0.0, 0.6, h)));
	c = mix(c, mix(dark, lit, edge * 0.75), cover * 0.85);
	c += gold * (pow(sunward, 6.0) * 0.22 + pow(sunward, 60.0) * 0.5);
	c += vec3(1.0, 0.72, 0.38) * smoothstep(0.9990, 0.9995, sunward) * 3.0;
	COLOR = pow(c, vec3(1.75)) * 0.55;   // deeper, moodier colours
}"


var environment: Environment
var pretty := true


# F2 switches between pretty and fast, for slower computers.
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F2:
		pretty = not pretty
		environment.volumetric_fog_enabled = pretty
		environment.ssao_enabled = pretty
		environment.glow_enabled = pretty
		get_viewport().scaling_3d_scale = 1.0 if pretty else 0.7
		$"../Village".lamp_shadows = 3 if pretty else 0
		$"../Hud".announce("Pretty" if pretty else "Fast", "F2 changes it back")


func _ready() -> void:
	var sun := DirectionalLight3D.new()            # the last bit of sun
	sun.rotation_degrees = Vector3(-SUN_HEIGHT, 180.0 + SUN_SIDE, 0)
	sun.light_color = Color(1.0, 0.50, 0.27)
	sun.light_energy = 0.62
	sun.light_angular_distance = 0.8
	sun.shadow_enabled = true
	sun.shadow_blur = 1.6
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 42.0
	sun.light_volumetric_fog_energy = 0.7
	add_child(sun)

	var cold := DirectionalLight3D.new()           # cold blue evening light from high up behind you
	cold.rotation_degrees = Vector3(-58, 40, 0)
	cold.light_color = Color(0.50, 0.64, 1.0)
	cold.light_energy = 0.20
	cold.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	cold.light_volumetric_fog_energy = 0.2
	add_child(cold)

	var shader := Shader.new()
	shader.code = SKY_CODE
	var paint := ShaderMaterial.new()
	paint.shader = shader
	var sky := Sky.new()
	sky.sky_material = paint
	sky.process_mode = Sky.PROCESS_MODE_QUALITY   # light from the sky is worked out once

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.50, 0.80)   # cold blue in the shadows
	env.ambient_light_energy = 0.30
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.25
	env.fog_enabled = true                              # far things fade into the evening
	env.fog_light_color = Color(0.17, 0.13, 0.22)
	env.fog_sun_scatter = 0.18
	env.fog_density = 0.010
	env.fog_sky_affect = 0.0
	env.volumetric_fog_enabled = true                   # a little mist, so lamps get a soft halo
	env.volumetric_fog_density = 0.011
	env.volumetric_fog_albedo = Color(0.72, 0.78, 0.95)
	env.volumetric_fog_ambient_inject = 0.25
	env.volumetric_fog_length = 48.0
	env.volumetric_fog_anisotropy = 0.35
	env.volumetric_fog_sky_affect = 0.0
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.04
	env.ssao_enabled = true
	env.ssao_radius = 0.8
	env.ssao_intensity = 2.2
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.08
	env.adjustment_saturation = 1.05
	environment = env
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
