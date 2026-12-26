# Twilight of the Backwards Town: build plan

**Engine:** Godot 4 (a real game, not a browser page)
**Status:** draft for you to edit. Nothing gets built until you say "go for it".

**How to edit this file**
- Change, delete or add anything you like.
- Every weird idea has a number (W1, W2...), so you can just write "W12: make the tree angrier".
- Lines that start with `YOUR NOTES:` are empty spaces for you.

---

## 1. The rule we follow: exist first, better later

Every single thing in the game gets made twice.

| Pass | What it means | Example: the flying cows |
|---|---|---|
| **1. Exist** | Ugly but working. Simple shapes, plain colours, no sound. | Seven boxes fly in a V over the village |
| **2. Better** | Now make it look, move and sound good. | Real cow shapes, paddling legs, mooing, dust when they land |

Why do it this way?
- You can **play the whole game early**, even if it is ugly.
- If an idea is not fun, we find out before wasting time making it pretty.
- There is always a working game. We never have a half-broken pile of pretty parts.

---

## 2. The game in short

You are a traveller. You walk into a tiny, dusty village in the 1700s, where it is always evening. It looks normal for about ten seconds. Then a man walks past pulling a cart with the bullocks sitting inside it.

- **Type:** 3D, third person (the camera is behind you)
- **Feeling:** weird, funny, a little uneasy. You should think "what is going on?" and then laugh.
- **Not:** horror, blood, jump scares or fighting
- **Action comes from:** chases, timed runs, being launched, riding, flying
- **Goal:** fix six silly problems, then hang the moon

YOUR NOTES:

---

## 3. The look

Main guide: your second picture (mud houses, bullock cart, purple and orange sky).

- **Houses:** cracked mud walls, thatched roofs, wooden doors, 1 or 2 floors
- **Ground:** dirt paths, small stones, dry grass, broken low walls
- **Sky:** purple clouds, orange horizon, sun stuck just above the ground
- **Light:** oil lamps, cooking fires, warm doorways, long soft shadows
- **Dust:** always floating in the light, and kicked up by feet, hooves and wheels
- **People:** turbans, dhotis, shawls, saris in faded but colourful cloth
- **Nothing modern:** no fridge, phone, bicycle or tuba. Those jokes get 1700s versions (see section 5).

**Honest limit:** the models are made by code, so the game will look like a stylised painting, not as realistic as your picture. Better models can be swapped in later without changing how the game works.

YOUR NOTES:

---

## 4. The village map

Small on purpose. You can run across it in under a minute.

```
                      N   (sun sets this way)

              hills       [KITE FIELD]
                               |
        [COW ROOF]             |        [CLOCK TOWER]
        house 1                |         the only tall building
                               |
 [LAUNDRY LINES]----------( FOUNTAIN )---------[BRIDGE]----[POST HUT]
  house 2   house 3        market stalls     dry riverbed
                               |
        [WOODEN BAR]           |         [MIRROR BAKERY]
        2 floors + balcony     |          house 4
                               |
        house 5                |         [TREE COUNCIL]
                               |
                      S   YOU START HERE
```

| # | Place | What it is for |
|---|---|---|
| 1 | Fountain square | Centre of everything. Water falls up and launches you. |
| 2 | Wooden bar | Gossip, music, and a balcony to stand on |
| 3 | Clock tower | Big old clock running backwards. The ending happens on top. |
| 4 | Laundry lines | Arguing clothes, and the arch that leads to a roof |
| 5 | Cow roof | Flying cows clock in and out here |
| 6 | Bridge and riverbed | Low gravity, leaves that never land |
| 7 | Mirror bakery | Shows you as a pastry, and as your older self |
| 8 | Post hut | Letters to tomorrow, "sorry for the future" stamps |

**Edge of the map:** walk out of one side and you come back in on the other side. No invisible walls.

YOUR NOTES:

---

## 5. All the weird stuff

Everything from both of your lists, with repeats joined together. **Step** says when its first version is made (steps are in section 7).

### People and animals

| ID | The idea | First version (exists) | Better version (later) | Step |
|---|---|---|---|---|
| W1 | Bullocks sit in the cart, a man pulls it | Cart moves along a path with box animals in it | Turning wheels, dust trail, bullocks chewing and looking around | 6 |
| W2 | Horses ride humans to work; tiny saddles; sugar cubes as bonus | Horse shape on top of a walking man | Horse holds reins and tips him; the man looks tired of it all | 6 |
| W3 | Cows fly south in a V, mooing Morse code to a bored pigeon | Seven cow boxes circle the village | Paddling legs, moos in real dots and dashes, pigeon answers | 6 |
| W4 | Cats walk upright in tiny coats and pay rent in mouse IOUs | Cat shape walks on two legs | Cat hands an IOU to the landlord; you can read it | 11 |
| W5 | Bread kneads the baker | Dough moves up and down on a man | Dough has hands and political opinions | 11 |
| W6 | Musicians: one instrument plays itself, one is made of smoke | Drum and flute float near the bar | A dhol drums itself, a smoke sarangi bends in the wind, real music | 11 |
| W7 | Grandmothers play chess with clouds, and the clouds cheat | Woman, board, small cloud | The cloud steals a piece when you look away | 11 |
| W8 | Kites fly the children, then return them politely | Child goes up and down on a string | You can ride the kite across the village | 9 |
| W9 | Postman delivers letters to tomorrow | Postman walks between doors | People thank him before he arrives | 11 |
| W10 | Dust piles sweep the shopkeeper back inside | Dust pile pushes a man | The pile grabs the broom at closing time | 11 |
| W11 | Town crier shouts yesterday's news proudly | Man with speech lines | His news is about what you did earlier | 11 |

### Physics that quit its job

| ID | The idea | First version (exists) | Better version (later) | Step |
|---|---|---|---|---|
| W12 | Gravity takes breaks; everyone's lunch floats up into a second moon made of food | Everything gets light for 12 seconds | Rotis and pots join into a moon, then remember and thud down | 7 |
| W13 | Fountain water falls up into a floating basin | Stepping in launches you | Real rising water, mist, and a floating pool to stand in | 7 |
| W14 | Low gravity riverbed with leaves that never land | You jump three times higher there | Slow drifting leaves that swirl when you pass | 7 |
| W15 | The clock runs backwards, scratches itself, and only moves on gossip | Hands turn backwards | Tower stops until you share gossip at the bar | 7 |
| W16 | Shadows peel off, gossip on benches, rent a room, and demand rent money | One loose shadow figure on a bench | Rent notes arrive by pigeon and get ruder | 9 |
| W17 | Puddles show a reversed village, give life advice, then charge a fee | Puddle talks and asks for a coin | Fish walk dogs in the reflection; umbrellas rain on clouds | 11 |
| W18 | Mirrors show you in 40 years, disappointed | Mirror shows an old version of you | He shakes his head and comments on your choices | 11 |
| W19 | Bakery window shows customers as pastry | Pastry shape behind the window | It copies your movement and wears your scarf | 11 |
| W20 | Echoes arrive before the sound | The words appear, then someone says them | People say sorry for things they have not said yet | 11 |
| W21 | Doors open into yesterday; closing one wrong sends you to next Tuesday's tooth-puller | Door lets out snow | Close it wrong and you wake in the tooth-puller's chair | 11 |
| W22 | An alley that comes out on a rooftop | Walk through an arch, appear on the cow roof | Smooth change with no black screen | 7 |

### Sky and weather

| ID | The idea | First version (exists) | Better version (later) | Step |
|---|---|---|---|---|
| W23 | The sun called in sick; a nervous intern star burns everything slightly to the left | Small star with a face line | Light slides left now and then, and it says sorry | 12 |
| W24 | The moon is a lantern moved with a long pole | Moon hangs near the tower | A lamp keeper pokes it and it swings | 8 |
| W25 | Rain falls up every third evening | Drops move upward | Timetable posted on the fountain | 12 |
| W26 | Glitter rain that tastes of citrus and gives lamps hiccups | Gold particles fall | Each lamp jumps with a "hic" | 12 |
| W27 | Clouds complain about being stared at and want your consent | Sign: "Ask before viewing sky" | Stare too long and a cloud files a complaint against you | 12 |
| W28 | Chimneys breathe out tiny weather | Small cloud above a chimney | A teacup-sized thunderstorm follows you | 12 |
| W29 | Wind carries unfinished sentences | Words drift past sometimes | Some of them are hints for quests | 12 |

### Objects and plants

| ID | The idea | First version (exists) | Better version (later) | Step |
|---|---|---|---|---|
| W30 | Burnt toast says sorry, then sues you (here: a burnt roti) | Roti talks | A court case with the roti as its own lawyer | 11 |
| W31 | Fridge cooks you an ice bath because you look thirsty (here: a clay water pot) | Pot splashes you | Pot follows you around the village, worried | 11 |
| W32 | A stew cooks the kettle for a change | Pot with a spoon stirs a kettle | The kettle complains and steam forms words | 9 |
| W33 | Apples argue about which traveller looks hungriest | Talking apple stall | They vote on you as you walk past | 11 |
| W34 | Lamps lean in to hear secrets | Lamps bend toward you | They gossip what they heard to other lamps | 8 |
| W35 | Keys unlock moods, not doors | Two keys: nostalgic, speak bird | Colours and voices of the whole street change | 13 |
| W36 | Bicycle trains for a race that never starts (here: a cartwheel) | Wheel rolls in circles | It wears a number and asks you to time it | 11 |
| W37 | Books rearrange into stories that have not happened (here: a scribe's scrolls) | Scrolls swap places | One scroll tells you your next quest | 12 |
| W38 | Socks unionise and refuse to be separated; shirts hold hands; trousers escape | Clothes move and talk | Tiny protest signs, chants and a union leader | 9 |
| W39 | Trees vote, with one loud bamboo with a megaphone | Trees talk; the bamboo is louder | You can cast the deciding vote (its megaphone is a horn) | 11 |
| W40 | Fish need permits in triplicate before a wave may crash | Fish at the fountain asks for a permit | Three stamps from three fish, all closed for lunch | 11 |
| W41 | Stalls sell things that should not be for sale | Three things to buy | A used Tuesday, spare gravity, a portable hole | 13 |
| W42 | Ivy grows in spirals against gravity | Spiral of leaves on a wall | It grows while you watch | 14 |

YOUR NOTES (new ideas go here):

---

## 6. The six quests and the ending

| # | Quest | What you do | Type of action |
|---|---|---|---|
| Q1 | Horse to work | A horse rides **you**. Get it to the bar before time runs out. More time left means more sugar cubes. | Timed run |
| Q2 | Runaway shadow | It refuses to go home. Catch it three times, then walk it back to its owner. | Chase |
| Q3 | Escaped trousers | They ran from the washing. Catch them before the hills. | Fast chase |
| Q4 | Cow traffic | Cows and kites keep crashing. Hear all three sides, ride the kite, make a fair deal. | Flying and talking |
| Q5 | Stew against kettle | Convince the stew to stop cooking the kettle. | Funny talking puzzle |
| Q6 | Laundry union | The socks are on strike. Bring back missing partners from odd places. | Jumping and finding |

**Ending:** after all six, the crier names you Mayor of the Universe. You climb the tower and hang the moon wherever you want. The village celebrates, and then you can keep playing.

**Extra: Almost-True Rumours.** Seven glowing papers are hidden around the map. Each one lets you switch a rule on or off:
1. Light gravity everywhere
2. Rain falls up
3. Lamps fall in love with you
4. Everyone gets a giant head
5. Everyone floats a little
6. The moon comes down for dinner
7. The whole village runs at double speed

**Controls:** `WASD` move, mouse looks, `Space` jump, `Shift` run, `E` interact, `J` journal, `Esc` pause

YOUR NOTES:

---

## 7. The build steps

### PART A: MAKE IT EXIST (ugly but playable)

**Step 1. Empty project**
- Make the Godot project, folders and controls
- *Done when:* the game opens and shows a flat floor

**Step 2. The traveller**
- A simple figure that can walk, run and jump, with a camera behind
- *Done when:* you can run around and it feels good. We tune this early because you feel it every second.

**Step 3. Grey village**
- Plain boxes for each house, the bar, tower, fountain and bridge, placed like the map
- Walls you cannot walk through
- *Done when:* you can walk to all 8 places

**Step 4. Evening**
- Purple and orange sky, low sun, haze, basic dust
- *Done when:* the grey boxes already feel like your picture

**Step 5. Talking and interacting**
- `E` prompt, speech box, answer choices
- *Done when:* you can talk to a box and it answers

### PART B: MAKE IT WEIRD (still simple shapes)

**Step 6. The big three:** bullock cart, horse riders, flying cows (W1 to W3)
- *Done when:* you stand still for ten seconds and say "what is going on?"

**Step 7. Broken physics:** gravity breaks, fountain launch, riverbed, backwards clock, rooftop alley (W12 to W15, W22)
- *Done when:* moving around the village is fun without any quests

**Step 8. Lamps and moon:** lamps that lean, moon on a pole (W24, W34)
- *Done when:* the lamps react to you

### PART C: MAKE IT A GAME

**Step 9. The six quests** and what they need (W8, W16, W32, W38)
- *Done when:* each quest can be started, failed, retried and finished

**Step 10. Ending and saving**
- *Done when:* **the whole game can be played from start to end.** It is ugly, but it is a complete game. This is the most important point in the plan.

### PART D: MAKE IT BETTER

**Step 11. The rest of the villagers and objects** (W4 to W7, W9 to W11, W17 to W21, W30, W31, W33, W36, W39, W40)

**Step 12. Sky and weather** (W23, W25 to W29, W37)

**Step 13. Rumours, shop and mood keys** (W35, W41)

**Step 14. Make it beautiful** (W42) - *mostly done early, right after Part B*
- Replace grey boxes with mud walls, thatch, wood and stone
- Better people and animals, animation, lamp glow, proper dust
- Every "better version" from section 5

**Step 15. Sound** - *first version done early, right after Part B*
- Wind, footsteps, moos, bells, cooking fires, crowd murmur, soft evening music

### PART E: FINISH IT

**Step 16. Menus and settings:** start screen, pause, volume, mouse speed, graphics quality

**Step 17. Test and fix:** play every quest, try to break it, make it run smoothly

**Step 18. Make the final game file** you can double-click and share with friends

---

## 8. Files in the project

| File or folder | Job |
|---|---|
| `project.godot` | Godot's settings file. Open this one to open the game. |
| `scenes/main.tscn` | The main scene that loads everything |
| `scripts/player.gd` | Walking, jumping, camera |
| `scripts/village.gd` | Ground, houses, tower, fountain, bridge |
| `scripts/sky.gd` | Sky, sun, moon, weather |
| `scripts/dust.gd` | Dust in the air and under feet |
| `scripts/villagers.gd` | People and animals, and how they move |
| `scripts/physics_breaks.gd` | Gravity breaks and other broken rules |
| `scripts/dialogue.gd` | Speech box and choices |
| `scripts/quests.gd` | The six quests and the ending |
| `scripts/sound.gd` | Music and sounds |
| `scripts/save.gd` | Saving and loading |
| `data/lines.json` | **All the talking.** You can change jokes here without touching code. |
| `README.md` | Explains everything, for learning |

The code is GDScript, which looks a lot like Python. Every file gets comments that explain what it does and why.

---

## 9. How we work together

1. You edit this file and give it back to me.
2. You say "go for it".
3. I build one part, run it, and show you screenshots.
4. You play it and tell me what feels wrong.
5. I fix it, then start the next part.

**Things that could go wrong**

| Problem | What we do |
|---|---|
| Too many ideas at once | Parts A to C come first. Everything else waits. |
| It runs slowly on your computer | I cannot test your computer from here, so you try it after each part |
| An idea is not funny in the game | We change it or drop it while it is still a simple version |
| Models do not look good enough | We swap in better ones later; the game code stays the same |

---

## 10. Questions for you

If you leave one empty, I use the answer in the middle column.

| Question | If you do not answer | Your answer |
|---|---|---|
| Is "the big watch" a clock tower? | Yes, one old tower, the only tall thing | |
| Indian-style village, or European? | Indian-style, like your second picture | |
| Who is the player? | A traveller with a long scarf | |
| How creepy? | Uneasy and funny, never scary | |
| What does the bar serve? | Drinks that change your mood | |
| Windows, Mac or Linux for the final file? | Windows | |
| Is there anything you want to remove? | Keep everything | |

YOUR NOTES:
