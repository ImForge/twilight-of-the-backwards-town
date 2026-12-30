extends Node3D
# main.gd - the boss. It connects the other parts:
#   - finds the thing you are standing next to, and starts talking when you press E
#   - notices when you discover a place
#   - brings you back on the other side when you walk out of the village

const EDGE := 56.0        # how far from the fountain you can walk before you wrap around
const TALK_DISTANCE := 3.0

@onready var village := $Village
@onready var player := $Player
@onready var hud := $Hud
@onready var dialogue := $Dialogue

var talks := 0            # the town news counts these
var found := {}           # names of places you have discovered
var near = null           # the talker you are standing next to (or null)
var _speaker = null       # the figure whose mouth is moving


func _ready() -> void:
	player.position = Vector3(0, village.height(0, 40) + 0.5, 40)
	dialogue.finished.connect(_stop_talking)


func _stop_talking() -> void:
	player.frozen = false
	if _speaker:
		_speaker.talking = false
	_speaker = null


func _process(_delta: float) -> void:
	if _speaker:
		_speaker.talking = dialogue.typing()        # the mouth stops when the words stop
	near = null
	if not dialogue.open:
		near = _closest_talker()
	hud.show_prompt("Talk to " + near.who if near else "")
	_check_places()
	_check_edge()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact") and near and not dialogue.open:
		player.frozen = true
		talks += 1
		player.look_towards(near.node.global_position)
		_speaker = near.figure
		dialogue.start(near.line)
		get_viewport().set_input_as_handled()


func _closest_talker():
	var best = null
	var best_distance := TALK_DISTANCE
	for t in village.talkers:
		var d: float = t.node.global_position.distance_to(player.global_position)
		if d < best_distance:
			best = t
			best_distance = d
	return best


func _check_places() -> void:
	for place in village.places:
		if found.has(place.name):
			continue
		var gap := Vector2(player.position.x - place.at.x, player.position.z - place.at.y)
		if gap.length() < place.radius:
			found[place.name] = true
			hud.announce(place.name, "%d of %d places found" % [found.size(), village.places.size()])


# Walk out of one side and you come back in on the opposite side.
func _check_edge() -> void:
	var p: Vector3 = player.position
	if absf(p.x) <= EDGE and absf(p.z) <= EDGE:
		return
	if absf(p.x) > EDGE:
		p.x = -signf(p.x) * (EDGE - 1.0)
	if absf(p.z) > EDGE:
		p.z = -signf(p.z) * (EDGE - 1.0)
	p.y = maxf(p.y, village.height(p.x, p.z) + 0.1)
	player.teleport(p)
	hud.dust_flash()
	hud.announce("Wait. Were you not leaving?", "")
