"""make_textures.py - paints every surface with maths. All pictures tile without seams.
name_c.jpg is the colour, name_n.png is the bumpiness (a normal map)."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
OUT = os.path.join(os.path.dirname(__file__), '..', 'textures'); N = 1024; rng = np.random.default_rng(3)
Y, X = np.mgrid[0:N, 0:N] / N
def noise(fx, fy=None, slope=1.6, seed=None):      # smooth random clouds; fx, fy = how many blobs across
    fy = fy or fx; r = np.random.default_rng(seed) if seed is not None else rng; F = np.fft.fft2(r.normal(size=(N, N))); u = np.fft.fftfreq(N, 1 / N)
    k = np.sqrt((u[None] / fx) ** 2 + (u[:, None] / fy) ** 2); a = np.real(np.fft.ifft2(F / (1 + k ** (slope * 2)))); return (a - a.mean()) / a.std()
def cells(n, squash=1.0, seed=1):                  # distance to nearest and second nearest point: stones, cracks
    r = np.random.default_rng(seed); p = r.uniform(size=(n, 2)); q = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); d, i = cKDTree(q * [1, squash]).query(np.stack([X, Y * squash], -1).reshape(-1, 2), k=2); s = (N, N); return d[:, 0].reshape(s) * n ** .5, d[:, 1].reshape(s) * n ** .5, (i[:, 0] % n).reshape(s)
sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def ramp(t, cols): t = np.clip(t, 0, 1) * (len(cols) - 1); i = np.minimum(t.astype(int), len(cols) - 2); f = (t - i)[..., None]; c = np.array(cols, float); return c[i] * (1 - f) + c[i + 1] * f
def save(name, col, h, strength, alpha=None):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(f'{OUT}/{name}_n.png'); im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    if alpha is None: im.save(f'{OUT}/{name}_c.jpg', quality=90)
    else: im.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8))); im.save(f'{OUT}/{name}_c.png')
def roll_sample(a, dx, dy): return a[(np.arange(N)[:, None] + (dy * N).astype(int)) % N, (np.arange(N)[None] + (dx * N).astype(int)) % N]

# WOOD - the grain runs left to right. Old, grey-brown, split and stained.
warp = noise(1, 4) * .0045 + noise(4, 9) * .0012; g = roll_sample(noise(1.2, 60, 1.1), warp * 0, warp); fine = roll_sample(noise(3, 260, .9), warp * 0, warp); ringy = np.sin((Y + warp * 2.2) * 2 * np.pi * 14 + noise(2, 4) * 1.6)
crack = sm(1.55, 2.3, roll_sample(noise(1.6, 120, 1.3), warp * 0, warp)); h = g * .35 + fine * .28 + ringy * .22 - crack * 2.4
t = .5 + .13 * g + .10 * fine + .08 * ringy + .10 * noise(3, 3); c = ramp(t, [(38, 25, 17), (78, 54, 37), (116, 84, 58), (150, 118, 86), (172, 146, 116)]); grey = sm(-.2, 1.4, noise(2, 4))[..., None] * .5; c = c * (1 - grey) + c.mean(-1, keepdims=True) * np.array([1.02, 1, .96]) * grey; c *= (1 - .75 * crack)[..., None]; save('wood', c, h, 1.1)
# MUD - hand-smoothed clay wall with cracks and bits of straw.
a, b, _ = cells(46, seed=4); w1 = noise(6) * .5; a2, b2, _ = cells(260, seed=5); edge = roll_sample(b - a, noise(7) * .008, noise(7) * .008); edge2 = roll_sample(b2 - a2, noise(14) * .003, noise(14) * .003)
cr = (1 - sm(.0, .035, edge)) * sm(-.3, .6, noise(3)) + (1 - sm(0, .06, edge2)) * sm(.5, 1.3, noise(3)) * .7; st = Image.new('L', (N, N), 0); d = ImageDraw.Draw(st)
for _ in range(900):
    x, y, q, L = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(0, 3.14), rng.uniform(8, 34)
    for ox in (-N, 0, N):
        for oy in (-N, 0, N): d.line([x + ox, y + oy, x + ox + np.cos(q) * L, y + oy + np.sin(q) * L], fill=int(rng.uniform(90, 255)), width=int(rng.integers(1, 3)))
st = np.array(st) / 255.; h = noise(5) * .5 + noise(18) * .35 + noise(120, slope=.8) * .13 + st * .5 - cr * 3
c = ramp(.5 + .14 * noise(3) + .09 * noise(16) + .05 * noise(160, slope=.7), [(94, 66, 47), (139, 101, 73), (168, 128, 95), (193, 156, 121)]); c = c * (1 - .62 * cr[..., None]) + np.array([60, 45, 25]) * st[..., None] * .8; save('mud', c, h, 1.5)
# THATCH - thousands of straws, all running down the roof.
im = Image.new('RGB', (N, N), (52, 38, 26)); hi = Image.new('L', (N, N), 0); d, e = ImageDraw.Draw(im), ImageDraw.Draw(hi); M = 15000
for k in range(M):
    x, y, L, q = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(60, 260), rng.normal(0, .07); s = .35 + .65 * k / M; col = np.array([[142, 112, 74], [118, 92, 62], [92, 72, 52], [160, 132, 92], [104, 90, 72]][rng.integers(5)]) * s * rng.uniform(.7, 1.12); w = int(rng.integers(1, 4))
    for ox in (-N, 0, N):
        if -30 < x + ox < N + 30:
            for oy in (-N, 0): d.line([x + ox, y + oy, x + ox + q * L, y + oy + L], fill=tuple(col.astype(int)), width=w); e.line([x + ox, y + oy, x + ox + q * L, y + oy + L], fill=int(255 * s), width=w)
c = np.array(im, float) * (1 + .12 * noise(3, 2))[..., None]; save('thatch', c, gaussian_filter(np.array(hi) / 255., .7, mode='wrap') * 4, 1.6)
# COBBLE and ROCK
a, b, i = cells(190, seed=9); e = roll_sample(b - a, noise(9) * .006, noise(9) * .006); tone = np.random.default_rng(2).uniform(.72, 1.18, 190)[i]; top = sm(.02, .34, e); h = top * 2.6 + noise(30) * .22 + noise(170, slope=.7) * .16
c = ramp(.5 + .16 * noise(12) + .1 * noise(130, slope=.7), [(76, 68, 66), (114, 104, 99), (146, 134, 124), (168, 154, 138)]) * tone[..., None]; m = 1 - sm(.0, .13, e); c = c * (1 - m[..., None]) + np.array([58, 43, 32]) * m[..., None]; moss = sm(.7, 1.8, noise(5) + m * .8)[..., None] * .55; c = c * (1 - moss) + np.array([62, 72, 38]) * moss; save('cobble', c, h, 1.5)
pits = sm(1.2, 2.4, noise(60)); h = noise(4) * .6 + noise(22) * .5 + noise(140, slope=.7) * .24 - pits * 1.6; c = ramp(.5 + .13 * noise(4) + .13 * noise(28) + .08 * noise(200, slope=.6), [(84, 76, 74), (124, 113, 107), (152, 140, 129), (176, 163, 147)]); moss = sm(.9, 2.1, noise(5))[..., None] * .5; c = c * (1 - moss) + np.array([70, 78, 44]) * moss - pits[..., None] * 26; save('rock', c, h, 1.3)
# DIRT - trodden earth with pebbles, twigs and dry leaves
h = noise(7) * .7 + noise(34) * .42 + noise(200, slope=.6) * .28; c = ramp(.5 + .13 * noise(3) + .12 * noise(26) + .1 * noise(240, slope=.5), [(66, 48, 36), (104, 77, 57), (134, 102, 76), (162, 130, 100)]); im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); hi = Image.new('L', (N, N), 0); d, e = ImageDraw.Draw(im), ImageDraw.Draw(hi)
def stamp(f):
    for ox in (-N, 0, N):
        for oy in (-N, 0, N): f(ox, oy)
for _ in range(1500):
    x, y, r = rng.uniform(0, N), rng.uniform(0, N), rng.exponential(3.0) + 1.5; q = rng.uniform(.6, 1.1); g = rng.uniform(.65, 1.25); col = tuple((np.array([[132, 116, 102], [112, 88, 70], [150, 138, 126]][rng.integers(3)]) * g).clip(0, 255).astype(int))
    def f(ox, oy): d.ellipse([x + ox - r + 1.5, y + oy - r * q + 2, x + ox + r + 1.5, y + oy + r * q + 2], fill=(46, 33, 25)); d.ellipse([x + ox - r, y + oy - r * q, x + ox + r, y + oy + r * q], fill=col); e.ellipse([x + ox - r, y + oy - r * q, x + ox + r, y + oy + r * q], fill=int(90 + min(r, 12) * 11))
    stamp(f)
for _ in range(110):
    p = [rng.uniform(0, N, 2)]; q = rng.uniform(0, 6.28)
    for _ in range(5): q += rng.normal(0, .3); p.append(p[-1] + np.array([np.cos(q), np.sin(q)]) * rng.uniform(8, 22))
    w = int(rng.integers(1, 5)); col = tuple(int(v) for v in np.array([96, 74, 55]) * rng.uniform(.5, 1.3))
    def f(ox, oy): d.line([(a[0] + ox + 2, a[1] + oy + 3) for a in p], fill=(44, 32, 24), width=w + 1); d.line([(a[0] + ox, a[1] + oy) for a in p], fill=col, width=w); e.line([(a[0] + ox, a[1] + oy) for a in p], fill=170, width=w)
    stamp(f)
save('dirt', np.array(im, float), h * .8 + gaussian_filter(np.array(hi) / 255., 1.1, mode='wrap') * 5, 1.4)
# GRASSY EARTH
im = Image.fromarray(np.clip(c * .62, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); hi = Image.new('L', (N, N), 0); e = ImageDraw.Draw(hi)
for k in range(15000):
    x, y, q, L = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(0, 6.28), rng.uniform(8, 30); s = .4 + .6 * k / 15000; col = tuple(int(v) for v in np.array([[92, 98, 48], [118, 110, 60], [138, 120, 74], [70, 82, 40]][rng.integers(4)]) * s)
    for ox in (-N, 0, N):
        for oy in (-N, 0, N):
            if -40 < x + ox < N + 40 and -40 < y + oy < N + 40: d.line([x + ox, y + oy, x + ox + np.cos(q) * L, y + oy + np.sin(q) * L], fill=col, width=2); e.line([x + ox, y + oy, x + ox + np.cos(q) * L, y + oy + np.sin(q) * L], fill=int(s * 255), width=2)
save('grass', np.array(im, float), gaussian_filter(np.array(hi) / 255., .8, mode='wrap') * 2.5, 1.5)
# BARK, CLOTH, HIDE, SKIN (the last three mostly add bumps; colour comes from the model)
a, b, _ = cells(120, .28, 12); e = roll_sample(b - a, noise(9) * .01, noise(9) * .01); h = sm(0, .5, e) * 2.4 + noise(60, 14) * .4; c = ramp(.25 + .5 * sm(0, .5, e) + .08 * noise(40), [(40, 31, 25), (82, 66, 52), (118, 100, 80)]); save('bark', c, h, 1.5)
th = 128; u, v = np.sin(X * 2 * np.pi * th), np.sin(Y * 2 * np.pi * th); over = np.sign(np.sin(X * np.pi * th) * np.sin(Y * np.pi * th)); h = np.where(over > 0, np.abs(u), np.abs(v)) * .8 + noise(3, 220, .8) * .16 + noise(220, 3, .8) * .16; c = np.repeat((226 + 11 * noise(3, 200, .8) + 11 * noise(200, 3, .8) + 7 * noise(4))[..., None], 3, 2) * [1, .985, .95]; save('cloth', c, h, .7)
h = noise(180, 30, 1.0) * .6 + noise(6) * .1; c = np.repeat((222 + 13 * noise(190, 28, 1.0) + 8 * noise(8))[..., None], 3, 2); save('hide', c, h, .75)
a, b, _ = cells(9000, seed=7); h = sm(0, .5, b - a) * .8 + noise(80) * .3; c = np.repeat((236 + 5 * noise(120) + 6 * noise(12))[..., None], 3, 2) * [1, .985, .97]; save('skin', c, h, .55)

# LEAF and GRASS CARDS - small pictures with see-through edges
def leafcard(name, cols, n, shape, size=512):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(n):
        s = .45 + .55 * k / n; col = tuple(int(v) for v in np.array(cols[rng.integers(len(cols))]) * s * rng.uniform(.85, 1.12)); shape(d, col, s, size)
    a = np.array(im); rgb = a[..., :3].astype(float); al = a[..., 3] > 0; bl = np.stack([gaussian_filter(rgb[..., i] * al, 9) for i in range(3)], -1) / (gaussian_filter(al.astype(float), 9)[..., None] + 1e-3); rgb[~al] = bl[~al]; Image.fromarray(np.dstack([rgb.clip(0, 255), al * 255]).astype(np.uint8)).save(f'{OUT}/{name}_c.png')
def leaf(d, col, s, z, L=(36, 62), wid=.42, spread=.40):
    q = rng.uniform(0, 6.28); r = z * spread * rng.uniform() ** .5; x, y = z / 2 + np.cos(q) * r, z / 2 + np.sin(q) * r; q += rng.normal(0, .8); l = rng.uniform(*L); w = l * wid; u, v = np.array([np.cos(q), np.sin(q)]), np.array([-np.sin(q), np.cos(q)]); P = np.array([x, y])
    pts = [P + u * l * t + v * w * np.sin(np.pi * t ** .75) * .5 for t in np.linspace(0, 1, 8)]; pt2 = [P + u * l * t - v * w * np.sin(np.pi * t ** .75) * .5 for t in np.linspace(1, 0, 8)]; d.polygon([tuple(p) for p in pts + pt2], fill=col); d.polygon([tuple(p) for p in pts + [P]], fill=tuple(int(c * .8) for c in col[:3])); d.line([tuple(P), tuple(P + u * l)], fill=tuple(int(c * 1.25) for c in col[:3]), width=2)
G = [(86, 104, 46), (70, 88, 40), (108, 116, 54), (124, 112, 52), (60, 78, 38)]
leafcard('leaves', G, 130, leaf); leafcard('leaves_dry', [(150, 98, 44), (132, 76, 38), (164, 122, 58), (104, 92, 46)], 105, leaf)
def frond(d, col, s, z): x = z * (.5 + rng.normal(0, .06)); y = z * .98; L = rng.uniform(.45, .95) * z; q = rng.normal(0, .32); w = rng.uniform(3, 7); p = [(x + np.sin(q * (1 + t)) * L * t, y - L * t * np.cos(q * t)) for t in np.linspace(0, 1, 9)]; d.polygon([(a - w * (1 - t) / 2, b) for (a, b), t in zip(p, np.linspace(0, 1, 9))] + [(a + w * (1 - t) / 2 + 1, b) for (a, b), t in list(zip(p, np.linspace(0, 1, 9)))[::-1]], fill=col)
leafcard('blades', [(120, 112, 62), (142, 128, 78), (98, 102, 52), (84, 92, 46)], 70, frond)
def plant(d, col, s, z):
    x = z * (.5 + rng.normal(0, .02)); q = rng.normal(0, .6); L = rng.uniform(.3, .85) * z; a = np.array([x, z * .98]); b = a + np.array([np.sin(q), -np.cos(q)]) * L; d.line([tuple(a), tuple(b)], fill=(72, 82, 40), width=3)
    for t in np.linspace(.3, 1, 6):
        for sd in (-1, 1): c = a + (b - a) * t; e = c + np.array([np.sin(q + sd * 1.1), -np.cos(q + sd * 1.1)]) * z * .085; m = (c + e) / 2; p = np.array([-(e - c)[1], (e - c)[0]]) * .3; d.polygon([tuple(c), tuple(m + p), tuple(e), tuple(m - p)], fill=col)
    if rng.uniform() < .8: fc = [(214, 122, 30), (226, 160, 44), (178, 62, 78), (196, 176, 206)][rng.integers(4)]; [d.ellipse([b[0] + np.cos(k) * 9 - 7, b[1] + np.sin(k) * 9 - 7, b[0] + np.cos(k) * 9 + 7, b[1] + np.sin(k) * 9 + 7], fill=tuple(int(v * rng.uniform(.75, 1)) for v in fc)) for k in np.linspace(0, 6.28, 8)]; d.ellipse([b[0] - 6, b[1] - 6, b[0] + 6, b[1] + 6], fill=tuple(int(v * .7) for v in fc))
leafcard('flowers', G, 22, plant)
def fringe(d, col, s, z): x = rng.uniform(0, z); L = rng.uniform(.35, .98) * z; q = rng.normal(0, .06); w = rng.uniform(3, 8); d.polygon([(x - w / 2, 0), (x + w / 2, 0), (x + q * L, L)], fill=col)
leafcard('fringe', [(142, 112, 74), (118, 92, 62), (92, 72, 52), (160, 132, 92)], 260, fringe)
print('textures done')
