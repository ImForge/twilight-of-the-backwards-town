class_name Figure
extends Node3D
# figure.gd - a person or an animal with bones.
# There are no recorded animations. Every frame we work out each joint's angle with sin() waves.
# Figures face +Z. In "turn", a NEGATIVE x angle swings a leg or an arm forward.

var kind := "man"              # man, horse, bullock or pigeon
var model: Node3D
var bones: Skeleton3D

# Change these from outside:
var speed := 0.0               # metres per second. The legs follow this.
var pose := "stand"            # stand, pull, sit, fly, poke
var in_air := false
var carrying := false          # left hand holds up a lantern
var talking := false
var watch: Node3D              # looks at this when it is close
var hold := []                 # two points (in this node's space) the hands hold on to
var hurt := 0.0                # 1 = just got whipped
var strike := 0.0              # sitting horse: 0 = whip ready, 1 = whip down
var step := 0.0                # goes up by TAU every two footsteps
var plant := true              # keep the lowest foot exactly on the ground

var _pre := {}                 # helper rotations for each bone
var _post := {}
var _id := {}
var _clock := randf() * 50.0
var _blink := 2.0
var _look := Vector2.ZERO
var _foot_rest := 0.0
var _smooth := 0.0


static func create(model_name: String, tints := {}, size := 1.0) -> Figure:
	var f := Figure.new()
	f.kind = model_name if model_name in ["horse", "bullock", "pigeon"] else "man"
	f.model = load("res://models/%s.glb" % model_name).instantiate()
	f.model.scale = Vector3.ONE * size
	f.add_child(f.model)
	f.bones = f.model.find_children("*", "Skeleton3D", true, false)[0]
	for mesh: MeshInstance3D in f.model.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var n: String = mesh.mesh.surface_get_material(i).resource_name
			mesh.set_surface_override_material(i, Look.body(n, tints.get(n, Color.WHITE)))
		mesh.extra_cull_margin = 1.0
	for i in f.bones.get_bone_count():
		var n := f.bones.get_bone_name(i)
		var up := f.bones.get_bone_parent(i)
		f._id[n] = i
		f._pre[n] = f.bones.get_bone_global_rest(up).basis.get_rotation_quaternion().inverse() if up >= 0 else Quaternion.IDENTITY
		f._post[n] = f.bones.get_bone_global_rest(i).basis.get_rotation_quaternion()
	f._foot_rest = f._rest("foot_L" if f.kind == "man" else "hhoof_L").y if f.kind != "pigeon" else 0.0
	return f


func _rest(bone: String) -> Vector3:
	return bones.get_bone_global_rest(_id[bone]).origin


func bone_at(bone: String) -> Vector3:       # where a bone is now, in this node's space
	return model.transform * (bones.transform * bones.get_bone_global_pose(_id[bone]).origin)


func big_head(size: float) -> void:           # 1.0 is normal
	bones.set_bone_pose_scale(_id["head"], Vector3.ONE * size)


# Turns one joint. The angles are easy to think about: x = nod, y = turn, z = tilt.
func turn(bone: String, x: float, y := 0.0, z := 0.0) -> void:
	spin(bone, Quaternion.from_euler(Vector3(x, y, z)))


func spin(bone: String, q: Quaternion) -> void:
	bones.set_bone_pose_rotation(_id[bone], _pre[bone] * q * _post[bone])


func _process(delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam and cam.global_position.distance_squared_to(global_position) > 85.0 * 85.0:
		return                       # too far away for anybody to notice
	animate(minf(delta, 0.05))


func animate(delta: float) -> void:
	_clock += delta
	_smooth = lerpf(_smooth, speed, 1.0 - exp(-10.0 * delta))
	hurt = move_toward(hurt, 0.0, delta * 1.6)
	match kind:
		"man": _person(delta)
		"pigeon": _pigeon(delta)
		_: _animal(delta)


# ---------------------------------------------------------------- people

func _person(delta: float) -> void:
	var v := _smooth
	var go := clampf(v / 1.2, 0.0, 1.0)                  # 0 = standing, 1 = walking or faster
	var run := smoothstep(3.0, 7.0, v)
	step += v * delta * TAU / (0.95 + 0.36 * v)          # long steps when fast
	var breath := sin(_clock * (1.5 + v * 0.8))
	var pull := 1.0 if pose == "pull" else 0.0
	var bow := 0.03 + 0.03 * v * go * (1.0 - pull) + pull * (0.40 + 0.05 * v) - hurt * 0.55 * pull

	var wide := (0.25 + 0.062 * v) * go
	for i in 2:
		var side: String = ["_L", "_R"][i]
		var s := step + PI * i
		var forward := sin(s) * wide + 0.06 * go + pull * 0.12
		var knee := 0.06 + go * (0.14 + (0.75 + 0.11 * v) * pow(maxf(cos(s + 0.35), 0.0), 1.4)) + pull * 0.15
		if in_air:
			forward = 0.75 if i == 0 else -0.15
			knee = 1.1 if i == 0 else 0.6
		turn("upperleg01" + side, -forward, 0.0, (0.05 if i == 0 else -0.05) * (1.0 - go))
		turn("lowerleg01" + side, knee)
		turn("foot" + side, -(knee - forward) * 0.72 + (0.35 if in_air else 0.0))
		turn("toe2-1" + side, -0.35 * go * maxf(-sin(s), 0.0))

	turn("root", bow * 0.35, sin(step) * 0.10 * go, sin(step) * 0.03 * go)
	turn("spine05", bow * 0.30, -sin(step) * 0.06 * go)
	turn("spine03", bow * 0.25 + breath * 0.008, -sin(step) * 0.08 * go)
	turn("spine01", bow * 0.20 + breath * 0.012, -sin(step) * 0.06 * go)
	if hold.size() == 2:
		for i in 2:
			_reach(["_L", "_R"][i], hold[i])
	else:
		for i in 2:
			_arm(i, go, run, breath)
	_head(delta, bow)

	if plant:                       # lower the body until the lowest foot touches the ground
		var low := minf(bones.get_bone_global_pose(_id["foot_L"]).origin.y, bones.get_bone_global_pose(_id["foot_R"]).origin.y)
		var fly := absf(cos(step)) * 0.05 * run
		var goal := 0.0 if in_air else (_foot_rest - low + fly) * model.scale.y
		model.position.y = lerpf(model.position.y, goal, 1.0 - exp(-25.0 * delta))


func _arm(i: int, go: float, run: float, breath: float) -> void:
	var side: String = ["_L", "_R"][i]
	var out := -1.0 if i == 0 else 1.0
	var swing := sin(step + PI * i) * (0.32 + 0.35 * run) * go       # opposite to the leg on that side
	var bend := 0.32 + 0.12 * go + 1.05 * run + maxf(-swing, 0.0) * 0.4
	var down := 0.60 + breath * 0.008
	if in_air:
		swing = -0.5
		down = 0.15
	if pose == "poke":
		swing = -2.0 - strike * 0.3
		bend = 0.5
	if carrying and i == 0:                                         # holding the lantern out in front
		swing = -0.62 + sin(step) * 0.05 * go
		bend = 0.75
		down = 0.40
	elif talking:                                                   # hands talk too
		swing = -0.35 - 0.25 * sin(_clock * 2.3 + i * 1.7)
		bend = 1.1 + 0.35 * sin(_clock * 3.1 + i)
	spin("upperarm01" + side, Quaternion(Vector3.RIGHT, swing) * Quaternion(Vector3.BACK, out * down))
	var a := (_rest("lowerarm01" + side) - _rest("upperarm01" + side)).normalized()
	var b := (_rest("wrist" + side) - _rest("lowerarm01" + side)).normalized()
	spin("lowerarm01" + side, Quaternion(a.cross(b).normalized(), bend - a.angle_to(b)))
	turn("finger3-1" + side, 0.0, 0.0, 0.0)


# Two-bone reach: puts a wrist exactly on a point, with the elbow pointing back and out.
func _reach(side: String, point: Vector3) -> void:
	var goal := (model.transform * bones.transform).affine_inverse() * point
	var top: int = _id["upperarm01" + side]
	var up := bones.get_bone_global_pose(bones.get_bone_parent(top))
	var shoulder := up * bones.get_bone_rest(top).origin
	var elbow_rest := _rest("lowerarm01" + side)
	var l1 := elbow_rest.distance_to(_rest("upperarm01" + side))
	var l2 := _rest("wrist" + side).distance_to(elbow_rest)
	var way := goal - shoulder
	var d := clampf(way.length(), 0.05, (l1 + l2) * 0.999)
	way = way.normalized()
	var angle := acos(clampf((l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d), -1.0, 1.0))
	var hint := Vector3(0.7 if side == "_L" else -0.7, -0.1, -1.0)
	var axis := way.cross(hint).normalized()
	var upper := way.rotated(axis, angle)
	var lower := (shoulder + way * d - (shoulder + upper * l1)).normalized()
	_aim("upperarm01" + side, "lowerarm01" + side, upper)
	_aim("lowerarm01" + side, "wrist" + side, lower)


func _aim(bone: String, next: String, way: Vector3) -> void:
	var id: int = _id[bone]
	var from := (_rest(next) - _rest(bone)).normalized()
	var world := Quaternion(from, way) * bones.get_bone_global_rest(id).basis.get_rotation_quaternion()
	var up := bones.get_bone_global_pose(bones.get_bone_parent(id)).basis.get_rotation_quaternion()
	bones.set_bone_pose_rotation(id, up.inverse() * world)


func _head(delta: float, bow: float) -> void:
	var goal := Vector2(sin(_clock * 0.37) * 0.22, sin(_clock * 0.23) * 0.05)      # looking around
	if watch and is_instance_valid(watch):
		var p := to_local(watch.global_position + Vector3(0, 1.45, 0)) - Vector3(0, 1.5, 0)
		if p.length() < 6.0 and p.z > -0.6:
			goal = Vector2(clampf(atan2(p.x, p.z), -1.1, 1.1), clampf(-atan2(p.y, Vector2(p.x, p.z).length()), -0.5, 0.5))
	if pose == "pull":
		goal *= 0.4
	_look = _look.lerp(goal, 1.0 - exp(-4.0 * delta))
	var nod := (sin(_clock * 5.0) * 0.05 if talking else 0.0) - hurt * 0.5
	turn("neck01", _look.y * 0.4 - bow * 0.35, _look.x * 0.45)
	turn("head", _look.y * 0.6 - bow * 0.35 + nod, _look.x * 0.55, sin(_clock * 0.31) * 0.03)
	var mouth := 0.0
	if talking:
		mouth = 0.13 * maxf(0.0, sin(_clock * 13.0) * 0.6 + sin(_clock * 7.3) * 0.5)
	turn("jaw", mouth + hurt * 0.32 + (0.05 if pose == "pull" else 0.0))
	_blink -= delta
	if _blink < 0.0:
		_blink = randf_range(1.8, 5.0)
	var shut := 1.0 if _blink < 0.13 else 0.0
	shut = maxf(shut, minf(hurt * 2.0, 1.0))
	for side in ["_L", "_R"]:
		turn("orbicularis03" + side, shut * 0.42)


# ---------------------------------------------------------------- animals

func _animal(delta: float) -> void:
	var go := clampf(_smooth / 0.8, 0.0, 1.0)
	step += _smooth * delta * TAU / 1.7
	var breath := sin(_clock * 1.9)
	if pose == "sit":
		_sit_like_a_person(breath)
	else:
		var beats := [0.0, PI, PI * 0.5, PI * 1.5] if pose != "fly" else [0.0, PI, PI * 0.8, PI * 1.8]
		var p := step if pose != "fly" else _clock * 2.4
		var k := go if pose != "fly" else 1.3
		for i in 4:
			var leg: String = ["fleg", "fleg", "hleg", "hleg"][i]
			var side: String = ["_L", "_R", "_L", "_R"][i]
			var s: float = p + beats[i]
			var lift := pow(maxf(cos(s + 0.3), 0.0), 1.5) * k
			turn(leg + "1" + side, -sin(s) * 0.36 * k)
			turn(leg + "2" + side, lift * (0.75 if i < 2 else -0.45))
			turn(leg + "3" + side, lift * (0.35 if i < 2 else 0.75))
			turn(("fhoof" if i < 2 else "hhoof") + side, lift * 0.5)
		turn("pelvis", sin(p * 2.0) * 0.015 * k)
		turn("spine", breath * 0.006)
		turn("neck1", sin(p * 2.0) * 0.05 * k + breath * 0.01)
		turn("neck2", 0.0, sin(_clock * 0.4) * 0.12)
		turn("head", 0.0, sin(_clock * 0.33) * 0.1)
	turn("tail1", (1.75 if pose == "sit" else 0.0) + (-0.7 if pose == "fly" else 0.0), sin(_clock * 1.3) * 0.25)
	turn("tail2", 0.0, sin(_clock * 1.3 - 0.8) * 0.45)
	for i in 2:                      # ears flick now and then
		var flick := pow(maxf(sin(_clock * (0.9 + i * 0.23) + i * 2.0), 0.0), 24.0)
		turn("ear" + ["_L", "_R"][i], -0.2 * flick, 0.7 * flick * (1.0 if i == 0 else -1.0))
	var open := 0.0
	if talking:
		open = 0.22 * maxf(0.0, sin(_clock * 9.0) * 0.7 + 0.3)
	turn("jaw", open + hurt * 0.3)


# A horse sitting the way you sit on a chair: upright, back legs in front, one front leg free.
func _sit_like_a_person(breath: float) -> void:
	var look := 0.0
	if watch and is_instance_valid(watch):
		var p := to_local(watch.global_position)
		if p.length() < 6.0:
			look = clampf(atan2(p.x, p.z), -0.9, 0.9)
	_look.x = lerpf(_look.x, look, 0.05)
	var jolt := strike * 0.10
	turn("pelvis", -1.12 + jolt)
	turn("spine", 0.10 + breath * 0.01)
	turn("chest", 0.10 + breath * 0.015)
	turn("neck1", 0.38, _look.x * 0.3)
	turn("neck2", 0.28, _look.x * 0.4)
	turn("head", 0.22 + jolt, _look.x * 0.3)
	for i in 2:
		var side: String = ["_L", "_R"][i]
		var out := 1.0 if i == 0 else -1.0
		turn("hleg1" + side, -0.42, out * 0.30, 0.0)
		turn("hleg2" + side, 0.12)
		turn("hleg3" + side, 0.30)
		turn("hhoof" + side, 0.35)
	turn("fleg1_L", 0.75, 0.0, 0.10)                             # resting on the knee
	turn("fleg2_L", 0.45)
	turn("fleg3_L", 0.3)
	turn("fhoof_L", 0.7)
	if hold.is_empty():                                          # no whip: the other one rests too
		turn("fleg1_R", 0.70, 0.0, -0.10)
		turn("fleg2_R", 0.55)
		turn("fleg3_R", 0.3)
	else:
		turn("fleg1_R", lerpf(-0.75, 0.15, strike), 0.0, -0.12)  # the whip arm
		turn("fleg2_R", lerpf(0.75, 0.10, strike))
		turn("fleg3_R", lerpf(0.25, 0.05, strike))


func _pigeon(_delta: float) -> void:
	var peck := pow(maxf(sin(_clock * 0.8), 0.0), 12.0)
	var jerk := snappedf(sin(_clock * 0.9) * 0.7, 0.35)          # pigeons turn their heads in little jumps
	turn("body", 0.05 * sin(_clock * 2.0))
	turn("neck", 0.5 * peck)
	turn("head", 0.3 * peck, jerk)
	var flap := (sin(_clock * 16.0) * 0.6 + 0.6) if talking else 0.0      # directing the cow traffic
	turn("wing_L", 0.0, 0.0, flap)
	turn("wing_R", 0.0, 0.0, -flap)
