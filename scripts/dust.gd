extends Node3D
# dust.gd - dust hanging in the evening light, and dust kicked up by your feet.

@onready var player := $"../Player"
var _air: GPUParticles3D
var _feet: GPUParticles3D


func _ready() -> void:
	_air = _make(420, 9.0, 0.026, Color(0.85, 0.66, 0.48, 0.45))
	var a: ParticleProcessMaterial = _air.process_material
	a.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	a.emission_box_extents = Vector3(20, 4.5, 20)
	a.direction = Vector3(1, 0.1, 0.2)
	a.spread = 40
	a.initial_velocity_min = 0.15
	a.initial_velocity_max = 0.6
	a.gravity = Vector3.ZERO
	a.turbulence_enabled = true
	a.turbulence_noise_strength = 0.4
	a.turbulence_noise_scale = 3.0
	_air.visibility_aabb = AABB(Vector3(-25, -8, -25), Vector3(50, 16, 50))
	_air.preprocess = 9.0

	_feet = _puffs()
	_feet.emitting = false


# A cloud of dust that stays behind whatever is moving.
func trail(node: Node3D, at: Vector3) -> void:
	var p := _puffs()
	p.reparent(node, false)
	p.position = at


# One big cloud, all at once: for things that land badly.
func burst(at: Vector3, size := 1.0) -> void:
	var p := _puffs()
	p.one_shot = true
	p.explosiveness = 0.95
	p.global_position = at
	p.scale = Vector3.ONE * size
	var f: ParticleProcessMaterial = p.process_material
	f.emission_sphere_radius = 0.6 * size
	f.initial_velocity_max = 3.0 * size
	f.scale_max = 2.2 * size
	p.finished.connect(p.queue_free)
	p.restart()


func _puffs() -> GPUParticles3D:
	var p := _make(46, 1.3, 0.75, Color(0.24, 0.17, 0.17, 0.20))
	var f: ParticleProcessMaterial = p.process_material
	f.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	f.emission_sphere_radius = 0.22
	f.direction = Vector3.UP
	f.spread = 65
	f.initial_velocity_min = 0.3
	f.initial_velocity_max = 0.9
	f.gravity = Vector3(0.2, 0.12, 0)
	f.damping_min = 0.6
	f.damping_max = 1.0
	f.scale_min = 0.5
	f.scale_max = 1.3
	var grow := Curve.new()
	grow.add_point(Vector2(0, 0.3))
	grow.add_point(Vector2(1, 1))
	var tex := CurveTexture.new()
	tex.curve = grow
	f.scale_curve = tex
	p.visibility_aabb = AABB(Vector3(-6, -2, -6), Vector3(12, 6, 12))
	return p


func _make(amount: int, life: float, size: float, c: Color) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = amount
	p.lifetime = life
	p.local_coords = false          # dust stays where it was made
	var process := ParticleProcessMaterial.new()
	var fade := Gradient.new()      # appear softly, disappear softly
	fade.offsets = PackedFloat32Array([0.0, 0.2, 0.7, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
	var ramp := GradientTexture1D.new()
	ramp.gradient = fade
	process.color_ramp = ramp
	p.process_material = process
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_color = c
	m.albedo_texture = _soft_dot()
	quad.material = m
	p.draw_pass_1 = quad
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)
	return p


func _soft_dot() -> GradientTexture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0)])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	return t


func _process(_delta: float) -> void:
	_air.global_position = player.global_position + Vector3(0, 3, 0)
	_feet.global_position = player.global_position + Vector3(0, 0.1, 0)
	_feet.emitting = player.ground_speed() > 2.0
	_feet.amount_ratio = clampf(player.ground_speed() / 8.0, 0.2, 1.0)
