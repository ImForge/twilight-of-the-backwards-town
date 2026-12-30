"""make_funny_sounds.py - the slapstick: boings, bonks, screams, kazoos and silly voices.
Run it with:   python tools/make_funny_sounds.py      (needs numpy and scipy)
Every sound is maths. Change a number, run it again, and listen to what happens."""
import os
import wave

import numpy as np
from scipy.signal import butter, sosfilt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds")
RATE = 32000
rng = np.random.default_rng(42)


# ---------------------------------------------------------------- the toolbox

def time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def noise(n):
    return rng.normal(size=n)


def band(x, lo, hi):                      # keep only the notes between lo and hi
    return sosfilt(butter(2, [lo / (RATE / 2), min(hi, RATE * 0.49) / (RATE / 2)], "band", output="sos"), x)


def low(x, hi):                           # keep only the deep part
    return sosfilt(butter(2, hi / (RATE / 2), output="sos"), x)


def shape(t, points):                     # volume or pitch that changes over time: [(second, value), ...]
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def tone(pitch):                          # a smooth wave that follows a changing pitch
    return np.sin(2 * np.pi * np.cumsum(pitch) / RATE)


def buzz(pitch):                          # a rough wave, like a throat or a brass instrument
    return 1 - 2 * ((np.cumsum(pitch) / RATE) % 1)


def mouth(source, formants):              # a mouth is just a few filters: (note, width, strength)
    return sum(g * band(source, f * (1 - w), f * (1 + w)) for f, w, g in formants)


def put(track, sound, at, loud=1.0):      # drop one sound into a longer one
    i = int(at * RATE)
    n = min(len(sound), len(track) - i)
    track[i:i + n] += sound[:n] * loud


def save(name, x, peak=0.9, push=1.6):    # push = squash the loud parts, so the whole sound feels louder
    x = np.asarray(x, float)
    x = x - x.mean()
    x[-300:] *= np.linspace(1, 0, 300)
    x = np.tanh(x / np.abs(x).max() * push) / np.tanh(push) * peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((x * 32767).astype("<i2").tobytes())


AH = [(800, .20, 1.0), (1250, .15, .7), (2700, .12, .30)]
EH = [(550, .20, 1.0), (1850, .12, .6), (2600, .12, .30)]
EE = [(320, .25, 1.0), (2300, .12, .6), (3000, .12, .35)]
OH = [(480, .22, 1.0), (850, .18, .7), (2500, .12, .15)]
OO = [(330, .25, 1.0), (750, .20, .5), (2300, .12, .10)]


# ---------------------------------------------------------------- hits and falls

t = time(0.9)                             # a spring
save("boing", (tone(170 + 150 * np.exp(-t * 3) + 90 * np.sin(2 * np.pi * (17 - 7 * t) * t) * np.exp(-t * 2.2))
    + .4 * tone(2 * (170 + 150 * np.exp(-t * 3) + 90 * np.sin(2 * np.pi * (17 - 7 * t) * t)))) * np.exp(-t * 3.6))

t = time(0.7)                             # a clay pot meets a head
save("bonk", sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, g, d in ((410, 1, .10), (655, .7, .09), (1120, .5, .16), (1790, .3, .12)))
    + band(noise(len(t)), 800, 5000) * np.exp(-t / .006))

t = time(1.35)                            # something heavy, on its way down
save("falling", tone(shape(t, [(0, 1900), (1.35, 420)]) * (1 + .012 * np.sin(2 * np.pi * 7 * t))) * shape(t, [(0, 0), (.08, .7), (1.2, 1), (1.35, .6)]))

t = time(1.5)                             # one cow has landed
x = tone(95 * np.exp(-t * 5) + 32) * np.exp(-t * 4.5) * 2.4 + low(noise(len(t)), 700) * np.exp(-t * 7) * 2
for at in rng.uniform(.03, .7, 26):
    k = time(.09)
    put(x, band(noise(len(k)), 600, 4500) * np.exp(-k / .012), at, .5 * (1 - at))
save("big_thud", x, .97, 2.4)

t = time(0.65)                            # a pigeon has opinions
save("splat", band(noise(len(t)), 250, 2600) * shape(t, [(0, 0), (.006, 1), (.05, .3), (.65, 0)])
    + tone(shape(t, [(0, 620), (.09, 130), (.65, 90)])) * np.exp(-t * 14) * .5
    + band(noise(len(t)), 500, 1500) * np.exp(-((t - .14) / .035) ** 2) * .5)

t = time(0.13)
save("pop", tone(shape(t, [(0, 380), (.05, 1250), (.13, 1500)])) * np.exp(-t * 32))

t = time(1.1)                             # rubbing a balloon
save("stretch", buzz(shape(t, [(0, 260), (.25, 520), (.5, 480), (1.1, 1300)]) * (1 + .05 * np.sin(2 * np.pi * 31 * t))) * shape(t, [(0, 0), (.05, .7), (.95, 1), (1.1, 0)]), .75)

x = np.zeros(int(1.4 * RATE))             # somebody else dropped the plates
for at in np.concatenate([[0, .03, .05], rng.uniform(.05, .95, 20)]):
    k = time(.35)
    f = rng.uniform(900, 4200)
    put(x, sum(np.sin(2 * np.pi * f * m * k) * np.exp(-k / d) for m, d in ((1, .05), (1.71, .035), (2.43, .02))) + band(noise(len(k)), 2000, 9000) * np.exp(-k / .008), at, (1.1 - at) * rng.uniform(.3, 1))
save("crash", x)


# ---------------------------------------------------------------- music for bad moments

def brass(pitch, volume):                 # a trombone with a hand over the end
    return low(buzz(pitch), 1500) * volume + band(buzz(pitch), 500, 1100) * volume * .8


x = np.zeros(int(3.3 * RATE))             # wah wah wah waaaah
for i, note in enumerate((233, 220, 208)):
    k = time(.42)
    put(x, brass(note * (1 - .02 * np.exp(-k * 20)) * np.ones(len(k)), shape(k, [(0, 0), (.04, 1), (.30, .8), (.42, 0)])), i * .46)
k = time(1.8)
put(x, brass(shape(k, [(0, 196), (.5, 194), (1.8, 165)]) * (1 + .045 * np.sin(2 * np.pi * 5.5 * k) * np.clip(k * 2, 0, 1)), shape(k, [(0, 0), (.05, 1), (1.2, .8), (1.8, 0)])), 1.40)
save("sad_trombone", x, .85)

x = np.zeros(int(1.5 * RATE))             # ba dum, tss
for at, f in ((0, 190), (.17, 130)):
    k = time(.25)
    put(x, tone(f * (1 + .6 * np.exp(-k * 40))) * np.exp(-k * 16) + band(noise(len(k)), 400, 3000) * np.exp(-k * 60) * .5, at, 1.3)
k = time(1.0)
put(x, band(noise(len(k)), 5000, 14000) * np.exp(-k * 5), .42, 1.1)
save("rimshot", x)

BEAT = 0.25                               # the pigeon march, played on a kazoo by somebody proud
march = [(67, 1), (67, .5), (67, .5), (72, 1), (67, 1), (64, 1), (67, 1), (60, 2), (62, 1), (62, .5), (64, .5), (65, 1), (62, 1), (67, 1.5), (65, .5), (64, 1), (0, 1)]
x = np.zeros(int(16.0 * BEAT * RATE) + RATE // 4)
at = 0.0
for note, beats in march:
    if note:
        k = time(beats * BEAT * .93)
        pitch = 440 * 2 ** ((note - 69) / 12) * (1 + .018 * np.sin(2 * np.pi * 6.5 * k)) * (1 - .06 * np.exp(-k * 30))
        put(x, mouth(buzz(pitch) + .15 * noise(len(k)), [(700, .4, 1), (1500, .3, 1), (2900, .25, .8)]) * shape(k, [(0, 0), (.02, 1), (k[-1] - .03, .8), (k[-1], 0)]), at * BEAT)
    at += beats
for i in range(16):                       # boots. Very small boots.
    k = time(.12)
    put(x, tone(90 + 80 * np.exp(-k * 50)) * np.exp(-k * 30) if i % 2 == 0 else band(noise(len(k)), 1500, 7000) * np.exp(-k * 45), i * BEAT, .35 if i % 2 == 0 else .10)
save("kazoo_march", x, .8)


# ---------------------------------------------------------------- bodies

for i, (length, note) in enumerate(((.55, 105), (.95, 82), (.35, 150))):      # the bullock did that
    t = time(length)
    wobble = np.cumsum(noise(len(t))) / RATE * 60
    pitch = note * (1 + .22 * np.sin(2 * np.pi * 9 * t + i) + .12 * np.sin(2 * np.pi * 23 * t)) * shape(t, [(0, 1.25), (length * .7, .9), (length, 1.5)]) + wobble
    save(f"toot_{i}", mouth(np.sign(buzz(np.clip(pitch, 40, 400)) - .35) + .12 * noise(len(t)), [(260, .5, 1), (620, .4, .7), (1300, .3, .25)]) * shape(t, [(0, 0), (.02, 1), (length * .8, .8), (length, 0)]))

t = time(1.9)                             # empty trousers, full of fear
pitch = shape(t, [(0, 420), (.15, 780), (1.2, 860), (1.9, 560)]) * (1 + .05 * np.sin(2 * np.pi * 8.5 * t))
save("scream", mouth(buzz(pitch) + .12 * noise(len(t)), AH) * shape(t, [(0, 0), (.07, 1), (1.5, .9), (1.9, 0)]))

t = time(1.15)                            # ah... ah... CHOO
x = np.zeros(len(t))
for at, pitch, loud in ((0, 260, .4), (.30, 340, .6)):
    k = time(.22)
    put(x, mouth(buzz(pitch * (1 + k)) + .5 * noise(len(k)), AH) * np.sin(np.pi * k / k[-1]), at, loud)
k = time(.5)
put(x, band(noise(len(k)), 1200, 9000) * shape(k, [(0, 0), (.015, 1.6), (.12, .5), (.5, 0)]) + mouth(buzz(shape(k, [(0, 420), (.5, 170)])), OO) * np.exp(-k * 8) * 2, .64, 1.6)
save("sneeze", x)

t = time(1.0)                             # goat. We do not have a goat. That is the worrying part.
pitch = 330 * shape(t, [(0, .9), (.12, 1.05), (1, .86)]) * (1 + .07 * np.sign(np.sin(2 * np.pi * 8 * t)))
save("goat", mouth(buzz(pitch) + .15 * noise(len(t)), EH) * shape(t, [(0, 0), (.05, 1), (.8, .8), (1, 0)]) * (.7 + .3 * np.sin(2 * np.pi * 8 * t)))

x = np.zeros(int(1.5 * RATE))             # chicken
for at, note, length in ((0, 520, .10), (.18, 500, .09), (.34, 540, .10), (.52, 620, .55)):
    k = time(length)
    put(x, mouth(buzz(note * shape(k, [(0, .8), (length * .3, 1.35), (length, .85)])) + .2 * noise(len(k)), [(1000, .3, 1), (2000, .25, .8), (3300, .2, .4)]) * np.sin(np.pi * k / k[-1]) ** .6, at)
save("chicken", x)


def laugh(seconds, note, speed):          # one person who should not be laughing at you
    out = np.zeros(int((seconds + .4) * RATE))
    at = rng.uniform(0, .25)
    while at < seconds:
        k = time(.12)
        fall = 1 - .35 * at / seconds
        put(out, mouth(buzz(note * fall * shape(k, [(0, 1.15), (.12, .9)])) + .45 * noise(len(k)), [AH, EH, OH][rng.integers(3)]) * np.sin(np.pi * k / k[-1]) ** .7, at, fall)
        at += speed * rng.uniform(.85, 1.2) * (3.0 if rng.random() < .08 else 1)
    return out


x = np.zeros(int(2.8 * RATE))             # the whole village saw that
for _ in range(16):
    voice = laugh(2.1, rng.uniform(125, 340), rng.uniform(.15, .22))
    put(x, voice, 0, rng.uniform(.4, 1))
save("crowd_laugh", x * shape(time(2.8), [(0, .3), (.3, 1), (1.6, .9), (2.8, 0)]), .85)
save("one_laugh", laugh(1.1, 300, .15), .8)
save("gasp", mouth(noise(int(.6 * RATE)), [(900, .5, 1), (2200, .4, .8)]) * shape(time(.6), [(0, 0), (.35, 1), (.42, .2), (.6, 0)]), .7)


# ---------------------------------------------------------------- everyone's voice: nonsense syllables
# The game plays these quickly while the letters appear, higher or lower for each person.

for i, (first, second) in enumerate(((AH, EH), (OH, AH), (EH, EE), (OO, OH), (AH, OO), (EE, AH), (OH, EE), (EH, OO))):
    t = time(.135)
    pitch = 170 * shape(t, [(0, rng.uniform(.9, 1.1)), (.07, rng.uniform(1.0, 1.25)), (.135, rng.uniform(.8, 1.0))])
    throat = buzz(pitch) + .05 * noise(len(t))
    slide = np.clip(t / .09, 0, 1)
    click = band(noise(len(t)), 1500, 5000) * np.exp(-t / .006) * (.5 if i % 2 else 0)      # some start with a hard letter
    save(f"babble_{i}", (mouth(throat, first) * (1 - slide) + mouth(throat, second) * slide + click * .4) * shape(t, [(0, 0), (.012, 1), (.09, .9), (.135, 0)]), .8, 1.4)

print("funny sounds done")
