"""make_sounds.py - every sound is made from maths: noise, vibrating strings and voices."""
import numpy as np, os, wave
from scipy.signal import butter, sosfilt, fftconvolve
OUT = os.path.join(os.path.dirname(__file__), '..', 'sounds'); R = 32000; rng = np.random.default_rng(8)
T = lambda s: np.arange(int(s * R)) / R
def band(x, lo, hi, o=2): return sosfilt(butter(o, [lo / (R / 2), min(hi, R * .49) / (R / 2)], 'band', output='sos'), x)
def low(x, f, o=2): return sosfilt(butter(o, f / (R / 2), output='sos'), x)
def env(t, a, d, p=1.0): return np.clip(t / a, 0, 1) * np.exp(-np.maximum(t - a, 0) / d) ** p
nz = lambda n: rng.normal(size=n)
def save(name, x, peak=.8, loop=False):
    x = np.asarray(x, float); x = x - x.mean()
    if loop: k = int(.8 * R); f = np.linspace(0, 1, k); h = x[:k] * np.sqrt(f) + x[-k:] * np.sqrt(1 - f); x = np.concatenate([h, x[k:-k]])   # blend the end into the start
    else: x[-300:] *= np.linspace(1, 0, 300)
    x = np.tanh(x / np.abs(x).max() * 1.15) * peak / np.tanh(1.15)
    with wave.open(f'{OUT}/{name}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x * 32767).astype('<i2').tobytes())
def voice(f0, formants, breath=.03, rough=0.):       # a buzzing throat, shaped by a mouth
    n = len(f0); ph = np.cumsum(f0 / R + rough * nz(n) * .002); src = low((1 - 2 * (ph % 1)) ** 3, 4200) + breath * nz(n); return sum(g * band(src, f * (1 - b), f * (1 + b)) for f, b, g in formants)
for i in range(4):   # footsteps on earth
    t = T(.3); g = sum(band(nz(len(t)), 900, 5200) * env(np.clip(t - q, 0, 1), .003, .012) * (t > q) * rng.uniform(.15, .5) for q in rng.uniform(.0, .14, 9)); save(f'step_dirt_{i}', low(nz(len(t)), 170) * env(t, .004, .035) * 3.2 + g * .55 + band(nz(len(t)), 300, 1600) * env(t, .008, .05) * .5, .5)
for i in range(3):   # footsteps on boards
    t = T(.32); f = rng.uniform(95, 130); save(f'step_wood_{i}', np.sin(2 * np.pi * f * t) * env(t, .002, .05) + .5 * np.sin(2 * np.pi * f * 2.7 * t) * env(t, .002, .03) + band(nz(len(t)), 250, 1500) * env(t, .002, .02) * 1.2, .5)
t = T(.75); w = band(nz(len(t)), 500, 2600) * np.clip(t / .16, 0, 1) ** 3 * (t < .165) * .5; k = np.clip(t - .165, 0, 1); hit = (t >= .165) * (nz(len(t)) * np.exp(-k / .0035) * 5 + band(nz(len(t)), 1400, 9000) * np.exp(-k / .028) * 1.8 + band(nz(len(t)), 300, 1200) * np.exp(-k / .05)); x = w + hit; echo = np.zeros(len(t)); d = int(.11 * R); echo[d:] = low(x, 2600)[:-d] * .22; save('whip', x + echo, .95)
for i, (f, L) in enumerate(((165, .34), (142, .42), (185, .28))):   # "ungh!"
    t = T(L); p = t / L; f0 = f * (1.12 - .42 * p) * (1 + .02 * np.sin(2 * np.pi * 27 * t)); a = voice(f0, [(560 - 160 * p.mean(), .16, 1.), (1050, .12, .55), (2450, .1, .2)], .07, .8) * env(t, .018, L * .42); save(f'grunt_{i}', a + band(nz(len(t)), 700, 3000) * env(t, .01, .04) * .1, .75)
t = T(1.7); p = t / 1.7; f0 = np.interp(p, [0, .1, .28, .6, 1], [520, 980, 1080, 760, 330]) * (1 + .085 * np.sin(2 * np.pi * (11 + 4 * p) * t)); a = voice(f0, [(1000, .3, 1), (1900, .25, .8), (3300, .2, .45)], .16, .7) * np.interp(p, [0, .06, .5, .85, 1], [0, 1, .85, .4, 0]) * (.72 + .28 * np.sin(2 * np.pi * (12 + 5 * p) * t)); save('neigh', a, .7)
t = T(.8); save('snort', band(nz(len(t)), 180, 2300) * (.55 + .45 * np.sin(2 * np.pi * (24 - 8 * t) * t)) * env(t, .05, .22), .55)
def moo(L, f): t = T(L); p = t / L; f0 = f * np.interp(p, [0, .15, .7, 1], [.86, 1, 1.05, .8]) * (1 + .012 * np.sin(2 * np.pi * 5.5 * t)); o = np.interp(p, [0, .25, .8, 1], [0, 1, 1, .2]); return (voice(f0, [(260, .3, 1.)], .02, .5) * (1 - .55 * o) + voice(f0, [(480, .22, 1), (820, .16, .6), (2100, .12, .12)], .03, .5) * o) * np.interp(p, [0, .1, .8, 1], [0, 1, .8, 0])
save('moo_long', moo(1.25, 132), .8); save('moo_short', moo(.38, 146), .75)
t = T(5); f = 196; b = sum(g * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t / d) for r, g, d in ((.5, .5, 2.6), (1, 1, 1.9), (1.19, .6, 1.4), (1.5, .4, 1.2), (2, .55, .9), (2.74, .3, .5), (3.76, .2, .3), (5.4, .12, .14))); save('bell', b * np.clip(t / .002, 0, 1), .7)
t = T(1.1); save('coo', voice(np.interp(t, [0, .2, .3, .8, 1.1], [330, 420, 350, 440, 330]), [(420, .25, 1)], .05, .3) * np.interp(t, [0, .05, .22, .27, .4, .9, 1.1], [0, .8, .6, .1, 1, .7, 0]), .5)
t = T(.5); save('thud', np.sin(2 * np.pi * (78 - 40 * t) * t) * env(t, .003, .07) * 2 + band(nz(len(t)), 200, 1800) * env(t, .003, .03), .7)
t = T(1.6); x = band(nz(len(t)), 250, 3800) * np.interp(t, [0, .08, .5, 1.6], [0, 1, .35, 0]) + low(nz(len(t)), 180) * np.interp(t, [0, .1, .6, 1.6], [0, 3, 1, 0]); save('splash', x, .75)
n = int(7.8 * R); t = np.arange(n) / R; slow = lambda f: (lambda q: (q - q.min()) / (q.max() - q.min()))(low(nz(n), f, 1))
x = band(nz(n), 90, 520) * (.25 + slow(.5)) + band(nz(n), 480, 760) * slow(.7) ** 2 * .8; save('wind_loop', x, .5, True)
x = band(nz(n), 500, 6000) * .18 + low(nz(n), 420) * .25
for q in rng.uniform(0, 7.6, 900): i = int(q * R); L = int(rng.uniform(.012, .05) * R); s = np.arange(L) / R; f = rng.uniform(500, 2600); x[i:i + L] += (np.sin(2 * np.pi * (f + f * 5 * s) * s) * np.sin(np.pi * np.arange(L) / L) * rng.uniform(.02, .16))[:len(x[i:i + L])]
save('water_loop', x, .5, True)
x = low(nz(n), 300) * .10 + band(nz(n), 600, 3000) * .02
for q in rng.exponential(.045, 170).cumsum(): i = int(q * R) % (n - 900); x[i:i + 900] += nz(900) * np.exp(-np.arange(900) / rng.uniform(20, 160)) * rng.uniform(.05, .8)
save('fire_loop', x, .5, True)
x = sum(np.sin(2 * np.pi * f * t) * (np.sin(2 * np.pi * r * t + o) > .1) * (np.sin(2 * np.pi * g * t + o * 2) > -.2) * v for f, r, g, o, v in ((4300, 17, .52, 0, .5), (3850, 14, .385, 2, .35), (4900, 21, .64, 4, .28))); save('crickets_loop', band(x, 3000, 6500), .3, True)
x = low(nz(n), 130) * (1.2 + .5 * np.sin(2 * np.pi * 1.28 * t)) + band(nz(n), 400, 1600) * .06
for q in np.arange(.4, 7.2, .78): L = int(.26 * R); i = int(q * R); s = np.arange(L) / R; f = rng.uniform(420, 620); x[i:i + L] += band(np.sign(np.sin(2 * np.pi * (f + 90 * np.sin(s * 14)) * s)) * nz(L) * .3 + np.sin(2 * np.pi * (f + 90 * np.sin(s * 14)) * s), 350, 2600) * np.sin(np.pi * s / s[-1]) ** 2 * .13
save('cart_loop', x, .55, True)
# Quiet evening music: a tanpura drone with a wooden flute wandering over it (32 seconds)
L = 32; n = L * R; x = np.zeros(n + 6 * R); base = 130.81
for k in range(int(L / 1.0)):
    f = base * [1.5 / 2, 1, 1, .5][k % 4]; s = T(5.5); y = sum(np.sin(2 * np.pi * f * h * s + .5 * np.sin(2 * np.pi * .7 * s)) * np.exp(-s * (.5 + .13 * h)) * (1 / h ** .75) * (1 + .6 * np.sin(2 * np.pi * (.35 + .11 * h) * s + h)) for h in range(1, 13)) * np.clip(s / .012, 0, 1); i = int(k * R); x[i:i + len(y)] += y * .16
q = 3.0
for deg, d in ((7, 2.6), (8, .7), (7, 1.6), (5, 2.8), (3, .8), (5, 1.0), (1, 3.4), (0, 3.4), (3, .9), (5, .9), (7, 3.0), (5, .8), (1, 2.6)):
    s = T(d + .35); f = base * 2 * 2 ** (deg / 12); y = np.sin(2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 5 * s) * np.clip(s - .4, 0, 1) - .03 * np.exp(-s / .05))) / R); y = y + .22 * np.sin(2 * np.pi * 2 * f * s) + band(nz(len(s)), f * .9, f * 2.4) * .16; i = int(q * R); x[i:i + len(y)] += y * np.interp(s, [0, .12, d, d + .35], [0, 1, .8, 0]) * .30; q += d
ir = nz(int(2.4 * R)) * np.exp(-T(2.4) / .55); ir /= np.sqrt((ir ** 2).sum()); x = x + low(fftconvolve(x, ir)[:len(x)], 3000) * .5; x[:6 * R] += x[n:]; x = x[:n]; save('music', x, .5)
print('sounds done', len(os.listdir(OUT)))
