# robot_player.gd - plays the game by itself and checks that nothing is broken.
# Run it from a terminal in this folder:
#   godot --headless --fixed-fps 60 --path . -s tests/robot_player.gd
# It has four parts: tour, talk, weird and funny. To run only one, add:  -- tour
extends SceneTree
var m; var p; var v; var fails := 0
func _init(): go()
func ok(c, t): print("PASS " if c else "FAIL ", t); fails += 0 if c else 1
func frames(n): for i in n: await physics_frame
func walk(to: Vector2, run := false, limit := 900, tol := 0.7) -> bool:
	Input.action_press("move_forward"); if run: Input.action_press("run")
	var done := false
	for i in limit:
		var d := to - Vector2(p.position.x, p.position.z)
		if d.length() < tol: done = true; break
		p._pivot.rotation.y = atan2(-d.x, -d.y)
		await physics_frame
	Input.action_release("move_forward"); Input.action_release("run"); await frames(12)
	return done
func at(x, z): p.teleport(Vector3(x, v.height(x, z) + 0.2, z)); p.velocity = Vector3.ZERO; await frames(15)
func loc(o: Vector3, turn: float, l: Vector3) -> Vector2:
	var w := o + Basis(Vector3.UP, deg_to_rad(turn)) * l; return Vector2(w.x, w.z)
func key(code):
	var e := InputEventKey.new(); e.physical_keycode = code; e.keycode = code; e.pressed = true; Input.parse_input_event(e); await frames(2)
	if code == KEY_SPACE: return   # keep holding jump; the test lets go itself
	e = e.duplicate(); e.pressed = false; Input.parse_input_event(e); await frames(2)
func go():
	m = load("res://scenes/main.tscn").instantiate(); root.add_child(m); await frames(20); p = m.player; v = m.village; m.get_node("Chaos").enabled = false     # no surprise cows while measuring
	var only := OS.get_cmdline_user_args()
	if only.is_empty() or "tour" in only: await tour()
	if only.is_empty() or "talk" in only: await talk()
	if only.is_empty() or "weird" in only: await weird()
	if only.is_empty() or "funny" in only: await funny()
	print("FAILS: ", fails); quit()

func tour():
	m.get_node("PhysicsBreaks").clock = 9999.0      # no surprise breaks while measuring
	ok(p.is_on_floor(), "standing at the start")
	var y0: float = p.position.y; var top := y0
	Input.action_press("jump"); await key(KEY_SPACE)
	for i in 60: await physics_frame; top = maxf(top, p.position.y)
	Input.action_release("jump"); ok(top - y0 > 1.2, "jump height %.2f m" % (top - y0))
	# one continuous tour of all 8 places on foot
	for w in [[0,20],[-6,12.5],[-10,11.5],[-6,12.5],[-5,6],[-14,0.5],[-22,0.5],[-10,-1.5],[-3,-9],[-12,-14],[-3,-9],[3,-9],[12,-14],[5,-8],[10,0],[20,1],[32,0],[40,0],[44,-1.5],[40,0],[20,1],[10,9.5],[12,13]]:
		ok(await walk(Vector2(w[0], w[1]), true), "walk to %s, now at %s" % [w, p.position.snapped(Vector3.ONE*.1)])
	ok(m.found.size() == 8, "places found: %s" % [m.found.keys()])
	await at(22,0); await walk(Vector2(32,0)); ok(p.position.y > 1.2, "on top of the bridge y=%.2f" % p.position.y)
	await at(32,20); ok(p.position.y < -2.5, "down in the riverbed y=%.2f" % p.position.y); ok(await walk(Vector2(22,20)), "climb out of the riverbed")
	# walk in through every front door, to the middle of the room, and out again
	for h in [[-34,13,160,0],[-33,-15,20,0],[-9,35,90,0],[10,32,-90,0],[27,32,-150,0],[18,19,-135,0],[46,-7.5,0,0],[-17,20,135,-1.5],[-19,-23,25,0]]:
		var c := Vector3(h[0], 0, h[1]); var deep := 3.0 if h[3] == 0 else 4.0
		if h[0] == -19: deep = 4.2
		var out := loc(c, h[2], Vector3(h[3], 0, deep + 2.2)); var inside := loc(c, h[2], Vector3(h[3], 0, deep - 2.0)); await at(out.x, out.y)
		var went: bool = await walk(inside, false, 200, 0.4); ok(went and p.is_on_floor(), "go into the house at %s" % c); ok(await walk(out, false, 200, 0.8), "  and out again %s" % p.position.snapped(Vector3.ONE*.1))
	# bar balcony
	var o := Vector3(-17,0,20); var s = loc(o,135,Vector3(10.9,0,4.4)); await at(s.x,s.y)
	await walk(loc(o,135,Vector3(3.6,0,4.4))); ok(p.position.y > 2.8, "on the bar balcony y=%.2f" % p.position.y)
	o = Vector3(-19,0,-23); s = loc(o,25,Vector3(5.95,0,7.6)); await at(s.x,s.y)
	await walk(loc(o,25,Vector3(5.95,0,-1.5))); print("   top of stairs ", p.position); await walk(loc(o,25,Vector3(3.0,0,-1.5))) 
	Input.action_press("jump"); await key(KEY_SPACE); ok(p.position.y > 3.8, "on the cow roof y=%.2f" % p.position.y); Input.action_release("jump")
	for w in [[0,54,0,60,"south"],[0,-54,0,-60,"north"],[54,0,60,0,"east"],[-54,0,-60,0,"west"]]:
		await at(w[0],w[1]); await walk(Vector2(w[2],w[3]), true, 60); ok(p.position.x*w[0] + p.position.z*w[1] < 0 and p.is_on_floor(), "wrap %s -> %s" % [w[4], p.position.snapped(Vector3.ONE*.1)])

func talk():
	# talk to everybody with real key presses, take every choice
	for t in v.talkers:
		if t.has("stand"): var hc = m.get_node("Villagers").walkers[1]; hc.travelled = hc.road.get_closest_offset(Vector2(9.5, -1.7)); hc.patience = 5.0; await frames(2)   # a flat bit of road, not the bridge
		var n: Vector3 = t.node.global_position; var f: Vector3 = n + t.node.global_transform.basis * t.get("stand", Vector3(0, 0, 1.6))
		await at(f.x, f.z); ok(m.near == t, "prompt for " + t.who)
		var c: int = m.dialogue.lines[t.line].get("choices", []).size()
		for i in maxi(c, 1):
			await key(KEY_E); var opened: bool = m.dialogue.open; await key(KEY_E)
			if c: await key(KEY_1 + i)
			for k in 4: if m.dialogue.open: await key(KEY_E)
			ok(opened and not m.dialogue.open and not p.frozen, "  talk %s choice %d" % [t.who, i + 1])
	var L: Dictionary = m.dialogue.lines; var used := {}
	for t in v.talkers: used[t.line] = 1
	for id in L: for ch in L[id].get("choices", []): if ch.has("goto"): used[ch.goto] = 1; ok(L.has(ch.goto), "link " + ch.goto)
	for id in L: if not used.has(id): ok(false, "unused line " + id)
	var chaos = m.get_node("Chaos")
	for id in L:
		if L[id].has("sound"): ok(ResourceLoader.exists("res://sounds/%s.wav" % L[id].sound), "sound for " + id)
		if L[id].has("do"): ok(chaos.has_method("event_" + L[id].do) and not L[id].has("choices"), "event for " + id)
	ok(m.get_node("Sounds").played.keys().any(func(k): return k.begins_with("babble")), "people have voices")
	m.dialogue._visits.erase("bar"); m.dialogue._current = L.bar; ok(m.dialogue._words("bar") == L.bar.text and m.dialogue._words("bar") == L.bar.again[0], "they say something new when you come back")

func weird():
	var ph = m.get_node("PhysicsBreaks"); var vi = m.get_node("Villagers")
	var spots := []; for w in vi.walkers: spots.append(w.node.position)
	await at(0, 52); ph.clock = 500.0
	for w in vi.walkers:                       # follow every road all the way round and look for bumps into walls
		var bad := ""; var len: float = w.road.get_baked_length()
		for i in int(len):
			var c: Vector2 = w.road.sample_baked(i); var q := PhysicsShapeQueryParameters3D.new(); var b := BoxShape3D.new(); b.size = Vector3(2.0, 1.2, 1.0); q.shape = b; q.collision_mask = 1
			q.transform = Transform3D(Basis(), Vector3(c.x, v.walk_height(c.x, c.y) + 1.5, c.y))
			for hit in m.get_world_3d().direct_space_state.intersect_shape(q): bad += "%s at %s; " % [hit.collider.get_parent().position.snapped(Vector3.ONE*.1), c.snapped(Vector2.ONE*.1)]
		ok(bad == "", "road is clear for %s %s" % [w.key, bad.left(200)])
	await frames(120); for i in vi.walkers.size(): ok(vi.walkers[i].node.position.distance_to(spots[i]) > 1.0, "%s is moving" % vi.walkers[i].key)
	var cw = vi.walkers[0]; var fr: Vector3 = cw.node.to_global(Vector3(0,0,4.9)); await at(fr.x, fr.z); await frames(60); var c0: Vector3 = cw.node.position; await frames(60)
	ok(cw.node.position.distance_to(c0) < 0.05, "cart stops for you")
	await at(0, 4.6); Input.action_press("move_forward"); p.face(Vector3(0,0,-1)); await key(KEY_SPACE); var hi := 0.0
	for i in 150: await physics_frame; hi = maxf(hi, p.position.y); if p.position.y > 2: Input.action_release("move_forward")
	Input.action_release("jump"); Input.action_release("move_forward"); await frames(60); ok(hi > 6.5 and absf(p.position.y - 6.3) < 0.3, "fountain throws you to the pool (top %.1f, now %.1f)" % [hi, p.position.y])
	ok(await walk(Vector2(7,0), true), "can leave the pool, y=%.2f" % p.position.y)
	await at(32, 20); var r0: float = p.position.y; hi = r0; await key(KEY_SPACE)
	for i in 150: await physics_frame; hi = maxf(hi, p.position.y)
	Input.action_release("jump"); ok(hi - r0 > 4.3, "riverbed jump %.1f m" % (hi - r0))
	await at(2, 28); ph.start_break(); await frames(200); ok(ph.loose[0].node.position.y - ph.loose[0].ground > 1.0, "pots float"); r0 = p.position.y; hi = r0; await key(KEY_SPACE)
	for i in 150: await physics_frame; hi = maxf(hi, p.position.y)
	Input.action_release("jump"); ok(hi - r0 > 6.0, "gravity break jump %.1f m" % (hi - r0)); ph.end_break(); await frames(240)
	ok(ph.loose.all(func(o): return absf(o.node.position.y - o.ground) < 0.01), "everything came back down"); ok(is_equal_approx(p.gravity_scale, 1.0) and p.is_on_floor(), "gravity is normal again")
	await at(-35.6, 5.4); await walk(Vector2(-37.6, 5.4), false, 40, 0.2); ok(p.position.y > 4.0, "arch leads to the roof %s" % p.position.snapped(Vector3.ONE*.1))
	await frames(70); var back: Vector3 = ph.arches[1].global_position; await walk(Vector2(back.x, back.z), false, 30, 0.1); ok(p.position.y < 1.0 and p.position.x < -34, "and back down %s" % p.position.snapped(Vector3.ONE*.1))
	await at(2.4, 26); await frames(90); ok(v.lamps[0].basis.y.x < -0.15, "lamp leans to you (%.2f)" % v.lamps[0].basis.y.x)
	ok(vi.morse("MOO") == "MOOO MOOO  /  MOOO MOOO MOOO  /  MOOO MOOO MOOO", "morse"); var h0: float = v.clock_hands[0][0].rotation.z; await create_timer(0.2, true, false, true).timeout; ok(v.clock_hands[0][0].rotation.z > h0, "clock runs backwards")
	ph.clock = 45.0
	# the horse cart: the whip cracks, the man jumps and runs faster
	var hc = vi.walkers[1]; var so = m.get_node("Sounds"); var cracks: int = so.played.get("whip", 0); await at(0, 52); var top := 0.0
	for i in 1100: await physics_frame; top = maxf(top, hc.puller.speed)
	ok(so.played.get("whip", 0) > cracks and top > 4.0, "whip cracks %d, fastest run %.1f m/s" % [so.played.get("whip", 0) - cracks, top])
	# random wandering: never fall out of the world or get stuck inside something
	seed(3); var low := 0.0; await at(0,20)
	for i in 60:
		await walk(Vector2(randf_range(-55,55), randf_range(-55,55)), true, 100); low = minf(low, p.position.y)
		if i % 3 == 0:
			await key(KEY_SPACE); Input.action_release("jump")
	ok(low > -4.0, "never fell through the ground (lowest %.2f)" % low)

func funny():
	var ch = m.get_node("Chaos"); var so = m.get_node("Sounds"); var vi = m.get_node("Villagers"); m.get_node("PhysicsBreaks").clock = 9999.0
	for t in v.talkers: if not t.line in ["cart", "rider_1", "rider_2"]: ok(vi.chatter.has("heckle_" + t.line), "%s has something to shout" % t.who)
	for e in ch.EVENTS: ok(ch.has_method("event_" + e), "event " + e)
	await at(0, 30); await frames(700)                  # let the first sounds finish
	for e in ch.EVENTS:
		await at(0, 9 if e == "sneeze" else 30); p.face(Vector3(0, 0, -1))
		if e == "sneeze": await at(4.6, 7.0)
		if e == "toot": var cart = vi.walkers[0]; await at(cart.node.position.x + 5.0, cart.node.position.z)
		var before: int = ch.get_child_count(); var where: Vector3 = p.position; var heads: float = 1.0; var moved := 0.0
		ok(ch.start(e), "%s starts" % e)
		for i in 1000:
			await physics_frame; heads = maxf(heads, ch._heads); moved = maxf(moved, p.position.distance_to(where))
		ok(ch.get_child_count() == before, "%s cleans up after itself (%d things left)" % [e, ch.get_child_count() - before])
		if e == "heads": ok(heads > 2.0 and is_equal_approx(ch._heads, 1.0), "heads grew to %.1f and shrank again" % heads)
		if e == "sneeze": ok(moved > 1.5, "the sneeze threw you %.1f m" % moved)
		if e == "pot": ok(ch._pot == null and so.played.get("bonk", 0) > 0, "the pot landed and left")
		ok(p.is_on_floor() and p.position.y > -4.0, "  and you are still standing")
	for spot in [[0, -28], [-21.4, 3.2], [40, 0], [-13, -14], [0, 20]]: await at(spot[0], spot[1]); ok(ch.start("trousers"), "the trousers find a way past you at %s" % [spot])
	await frames(500)
	await at(0, 30); p.position.y += 14.0; await frames(150); ok(p.falls >= 1, "a hard landing is noticed")
	ch.enabled = true; ch.wait = 1.0; var total: int = ch.happened.values().reduce(func(a, b): return a + b, 0)
	for i in 5: await walk(Vector2(randf_range(-4, 4), randf_range(-40, 40)), true, 900)
	ok(ch.happened.values().reduce(func(a, b): return a + b, 0) > total, "events happen by themselves: %s" % ch.happened)
