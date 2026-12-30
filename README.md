# Twilight of the Backwards Town

A weird little village where it is always evening. Made with **Godot 4.6** and GDScript.

**Right now: Part B, the new look, and the funny stuff.** The village exists, its rules are broken, everybody insults you, and things fall on your head. See `PLAN.md` for what comes next.

## How to play it

1. Download Godot 4.6 (the "Standard" version) from https://godotengine.org/download
2. Unzip this folder somewhere on your computer.
3. Open Godot, click **Import**, and choose the `project.godot` file in this folder.
   The first time, Godot spends a minute or so preparing the models and textures. That is normal.
4. Press **F5** to play. Press **F8** to stop.

| Key | What it does |
|---|---|
| `W A S D` or arrows | Move |
| Mouse | Look around |
| Mouse wheel | Camera closer or further |
| `Shift` | Run |
| `Space` | Jump (tap for a small hop, hold for a big one) |
| `E` | Talk |
| `1` `2` `3` | Choose an answer |
| `G` | Make something weird happen right now |
| `M` | Music on or off |
| `F2` | Faster picture for slower computers (no mist, softer look). Press again to go back |
| `Esc` | Free the mouse (click the game to go back) |

## What each file does

| File | Job |
|---|---|
| `scenes/main.tscn` | The main scene. It holds one node for each script below. |
| `scripts/main.gd` | The boss: finds who you can talk to, notices places, wraps the map edge |
| `scripts/player.gd` | Walking, jumping, camera, and the traveller's body |
| `scripts/village.gd` | The ground, and where every building, lamp, tree and garden stands |
| `scripts/look.gd` | What everything is made of: wood, mud, water, skin, cloth, leaves |
| `scripts/figure.gd` | People and animals with bones: walking, blinking, talking, pulling, sitting |
| `scripts/sounds.gd` | Plays every sound |
| `scripts/sky.gd` | Sky, sun, haze and colours |
| `scripts/dust.gd` | Dust in the air and under your feet |
| `scripts/dialogue.gd` | The speech box |
| `scripts/hud.gd` | Words on the screen |
| `scripts/shapes.gd` | A toolbox for making simple 3D shapes |
| `scripts/villagers.gd` | Everyone who moves: bullock cart, horse cart and its whip, flying cows, speech bubbles |
| `scripts/physics_breaks.gd` | Gravity breaks, fountain, riverbed, rooftop arch |
| `scripts/chaos.gd` | **Random weird events:** falling cows, runaway trousers, pigeons, town news |
| `scripts/moon.gd` | The lantern moon and its keeper |
| `data/lines.json` | **All the talking** |
| `data/chatter.json` | Short things people shout, what the cow says, and the town news |
| `models/`, `textures/`, `sounds/` | The 3D models, the surfaces and the sounds |
| `tools/` | The Python programs that made those three folders. You do not need them to play |
| `tests/robot_player.gd` | A robot that plays the game and reports what is broken |

## Weird things that find YOU

One of these happens every 9 to 17 seconds. Press `G` if you cannot wait.

| Event | What happens |
|---|---|
| `cow` | A cow falls out of the sky, goes flat, and pretends it was on purpose |
| `trousers` | Empty trousers run past screaming. The washing woman wants them back |
| `pot` | A pot lands on your head and stays there |
| `splat` | A pigeon has seen you |
| `parade` | Six pigeons march around you to a kazoo |
| `heads` | Everybody gets a giant head and a squeaky voice |
| `toot` | The bullock on the left. Only near the cart |
| `sneeze` | Somebody close to you sneezes you across the road |
| `news` | The town news. It counts your jumps and falls, and it notices if you stand still |
| `goat` | There is no goat |

Some answers in a talk also make things happen. Try calling the pigeon fat.

**To make your own:** open `scripts/chaos.gd`, write a function called `event_something()`, and add `"something"` to the `EVENTS` list at the top.

## Weird things to find

- Walk **into the houses** and the bar. Go up the stairs to the balcony.
- Find the **horse cart**: two horses for a drive, one man running.
- Step into the **fountain**.
- Wait for **gravity to go on its break** (about every 45 seconds), then jump.
- Jump in the **dry riverbed** under the bridge.
- Walk through the **arch** behind the laundry lines.
- Stand in front of the **bullock cart**.
- Listen to the cows. Long moos and short moos are **real Morse code**.
- Stand next to a **lamp**, then talk to someone near it.

## Eight easy things to change first

1. **A joke.** Open `data/lines.json` and change any `"text"`. Keep the quotes and commas. `"again"` is what they say when you come back.
2. **How you move.** Open `scripts/player.gd`. Try `JUMP_SPEED := 14.0` or `GRAVITY := 8.0`.
3. **Gravity's working hours.** Open `scripts/physics_breaks.gd`. Try `WORK_TIME := 10.0` and `BREAK_GRAVITY := 0.05`.
4. **The evening.** Open `scripts/sky.gd`. Try `volumetric_fog_density = 0.03` for thick mist.
5. **The camera.** Open `scripts/player.gd`. `_zoom` is how far away it starts, `_camera.fov` is how wide it sees.
6. **The clothes.** Open `scripts/village.gd` and look for `dress("shirt", "legs", "turban")`. They are colour codes.
7. **How often weird things happen.** Open `scripts/chaos.gd`. Try `SHORTEST_WAIT := 2.0` and `LONGEST_WAIT := 4.0`.
8. **How loud it is.** Open `scripts/sounds.gd`. `STING_LOUDNESS` and `PLACE_LOUDNESS` are the slapstick, and `AMBIENT` is the wind, crickets and music.

## Credits

The human bodies started from the free (CC0, public domain) base body of **MakeHuman**, www.makehumancommunity.org. Clothes, animals, buildings, textures and sounds were made for this game by the programs in `tools/`.

## Three ideas that explain most of the code

- **Node:** everything in Godot is a node inside another node, like folders. Move the parent and its children move too. That is how a house and its door stay together.
- **`_ready()`** runs once, when a node appears. **`_process(delta)`** runs every frame. `delta` is the time since the last frame, so the game runs at the same speed on slow and fast computers.
- **Signal:** a node shouting "this happened!" so others can react. When talking ends, `dialogue.gd` shouts `finished` and `main.gd` lets you walk again.
