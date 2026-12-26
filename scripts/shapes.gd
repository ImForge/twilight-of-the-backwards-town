class_name Shapes
# shapes.gd - a toolbox for making simple 3D shapes with one line of code.
# "static" means you can call these from anywhere, e.g. Shapes.box(self, ...).

static var _materials := {}  # we reuse one material per colour, which is faster


static func colour(c: Color, glow := 0.0) -> StandardMaterial3D:
	var key := c.to_html() + str(glow)
	if not _materials.has(key):
		var m := StandardMaterial3D.new()
		m.albedo_color = c
		m.roughness = 0.95
		if glow > 0.0:
			m.emission_enabled = true
			m.emission = c
			m.emission_energy_multiplier = glow
		_materials[key] = m
	return _materials[key]


# Puts any mesh in the world. If solid is true, you also cannot walk through it.
static func add(parent: Node3D, mesh: Mesh, pos: Vector3, material: Material, solid := false, rot := Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = pos
	node.rotation = rot
	parent.add_child(node)
	if solid:
		var body := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		if mesh is BoxMesh:
			var b := BoxShape3D.new()
			b.size = mesh.size
			shape.shape = b
		else:
			shape.shape = mesh.create_convex_shape()
		body.add_child(shape)
		node.add_child(body)
	return node


static func box(parent: Node3D, size: Vector3, pos: Vector3, c: Color, solid := true, rot := Vector3.ZERO, glow := 0.0) -> MeshInstance3D:
	var m := BoxMesh.new()
	m.size = size
	return add(parent, m, pos, colour(c, glow), solid, rot)


static func cylinder(parent: Node3D, top: float, bottom: float, height: float, pos: Vector3, c: Color, solid := false, rot := Vector3.ZERO, glow := 0.0, sides := 20) -> MeshInstance3D:
	var m := CylinderMesh.new()
	m.top_radius = top
	m.bottom_radius = bottom
	m.height = height
	m.radial_segments = sides
	m.rings = 1
	return add(parent, m, pos, colour(c, glow), solid, rot)


static func ball(parent: Node3D, size: Vector3, pos: Vector3, c: Color, glow := 0.0) -> MeshInstance3D:
	var m := SphereMesh.new()
	m.radius = 0.5
	m.height = 1.0
	m.radial_segments = 20
	m.rings = 10
	var node := add(parent, m, pos, colour(c, glow))
	node.scale = size
	return node


# A triangle-shaped roof. The ridge runs along the local Z axis.
static func roof(parent: Node3D, size: Vector3, pos: Vector3, c: Color, rot := Vector3.ZERO) -> MeshInstance3D:
	var m := PrismMesh.new()
	m.size = size
	return add(parent, m, pos, colour(c), true, rot)


# A warm light, for lamps, fires and doorways.
static func warm_light(parent: Node3D, pos: Vector3, energy := 2.0, reach := 7.0) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = Color(1.0, 0.55, 0.22)
	l.light_energy = energy
	l.omni_range = reach
	parent.add_child(l)
	return l
