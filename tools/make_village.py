"""make_village.py - builds every building and object from single planks, stones and straws.
Writes models/<name>.glb and models/village.json (invisible walls to bump into, and light spots)."""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector, noise
OUT = os.path.join(os.path.dirname(__file__), '..', 'models'); rng = np.random.default_rng(11); pi = math.pi; U = rng.uniform
def nz(p, s=1.0): return noise.noise(Vector((float(p[0] * s), float(p[1] * s), float(p[2] * s))))
def rot(rx=0, ry=0, rz=0):
    c, s = math.cos, math.sin; X = np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]]); Y = np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]]); Z = np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]]); return Y @ X @ Z
class Build:
    def __init__(s): s.P, s.UV, s.F, s.M, s.C, s.N = [], [], [], [], [], []; s.box, s.light = [], []; s.at()
    def at(s, x=0, y=0, z=0, ry=0): s.R = rot(0, ry); s.T = np.array([x, y, z], float); s.ry = ry; return s
    def inside(s, x=0, y=0, z=0, ry=0): b = Build.__new__(Build); b.__dict__ = dict(s.__dict__); b.T = s.T + s.R @ np.array([x, y, z], float); b.R = s.R @ rot(0, ry); b.ry = s.ry + ry; return b
    def put(s, p, uv, f, mat, col, nrm=None):
        k = len(s.P); p = np.asarray(p, float) @ s.R.T + s.T; s.P.extend(p); s.UV.extend(uv); s.F.extend([[i + k for i in q] for q in f]); s.M.extend([mat] * len(f)); c = np.asarray(col, float); s.C.extend(np.tile(c, (len(p), 1)) if c.ndim == 1 else c); s.N.extend([None] * len(p) if nrm is None else list(np.asarray(nrm) @ s.R.T))
    def solid(s, x, y, z, w, h, d, rx=0, ry=0, rz=0): c = s.T + s.R @ np.array([x, y, z], float); s.box.append([*np.round(c, 3).tolist(), w, h, d, rx, s.ry + ry, rz])
    def lamp(s, x, y, z, kind): s.light.append([*np.round(s.T + s.R @ np.array([x, y, z], float), 3).tolist(), kind])
    # A plank, post or stone: rounded edges, slightly crooked, grain running along it.
    def beam(s, a, b, w, h, mat='wood', col=(1, 1, 1), seg=0, rough=.012, up=(0, 1, 0), taper=1.0, bevel=.18):
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; up = np.array(up, float); up = np.array([0, 0, 1.]) if abs(up @ d) > .95 else up; sd = np.cross(up, d); sd /= np.linalg.norm(sd); u = np.cross(d, sd); seg = seg or max(1, int(L / .7)); e = min(w, h) * bevel; w2, h2 = w / 2, h / 2
        ring = [(-w2 + e, -h2), (w2 - e, -h2), (w2, -h2 + e), (w2, h2 - e), (w2 - e, h2), (-w2 + e, h2), (-w2, h2 - e), (-w2, -h2 + e)]; per = np.cumsum([0] + [math.dist(ring[i], ring[(i + 1) % 8]) for i in range(8)]); o = U(0, 9, 2); q = .95 if mat == 'wood' else .5; sv = 1.1 if mat == 'wood' else .5
        P, uv, F, C = [], [], [], []; t0 = np.array(col) * U(.78, 1.16); sag = U(-1, 1, 2) * rough
        for i in range(seg + 1):
            t = i / seg; k = 1 + (taper - 1) * t; c = a + d * L * t + (sd * sag[0] + u * sag[1]) * math.sin(t * pi)
            for j in range(9):
                x, y = ring[j % 8]; p = c + sd * x * k + u * y * k; n = nz(s.T + p + o[0], 3.1) * rough; P.append(p + (sd * x + u * y) / (abs(x) + abs(y)) * n); uv.append((o[0] + L * t * q, o[1] + per[j] * sv)); C.append(t0 * (.92 + .16 * nz(p + o[1], 2.2)))
        for i in range(seg): F += [[i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1][::-1] for j in range(8)]
        for i, fl in ((0, 1), (seg, 0)):
            k = len(P); P += [P[i * 9 + j] for j in range(8)]; uv += [(o[0] + ring[j][0], o[1] + ring[j][1]) for j in range(8)]; C += [t0 * .7] * 8; F.append([k + j for j in range(8)][::1 if fl else -1])
        s.put(P, uv, F, mat, np.array(C)); return s
    def block(s, x, y, z, w, h, d, mat='rock', col=(1, 1, 1), ry=0, rough=.02, rx=0, rz=0): # a box through its centre, longest side = grain
        R = rot(rx, ry, rz); ax = int(np.argmax([w, h, d])); v = np.zeros(3); v[ax] = [w, h, d][ax] / 2; c = np.array([x, y, z], float)
        if ax == 0: a = (d, h, R @ [0, 1, 0])
        elif ax == 1: a = (w, d, R @ [0, 0, 1])
        else: a = (w, h, R @ [0, 1, 0])
        return s.beam(c - R @ v, c + R @ v, a[0], a[1], mat, col, rough=rough, up=a[2], bevel=.12)
    def lathe(s, prof, x=0, y=0, z=0, mat='clay', col=(1, 1, 1), n=20, flute=0, k=0, wob=.0, sy=1):  # spin a profile round, like a potter
        P, uv, F, C = [], [], [], []; o = U(0, 5); l = 0
        for i, (r, h) in enumerate(prof):
            if i: l += math.dist(prof[i - 1], (r, h))
            for j in range(n + 1):
                a = j / n * 2 * pi; q = r * (1 + (flute * abs(math.sin(a * k / 2)) if k else 0) * (1 if r > .02 else 0)) + wob * nz((math.sin(a) * 2 + o, h * 6, math.cos(a) * 2)); P.append((x + math.sin(a) * q, y + h * sy, z + math.cos(a) * q)); uv.append((a / 2 / pi * max(1, round(6.28 * max(p[0] for p in prof) * .8)), l * .8 + o)); C.append(np.array(col) * (.9 + .2 * nz((math.sin(a) + o, h * 4, math.cos(a)))))
            if i: F += [[(i - 1) * (n + 1) + j, (i - 1) * (n + 1) + j + 1, i * (n + 1) + j + 1, i * (n + 1) + j] for j in range(n)]
        s.put(P, uv, F, mat, np.clip(C, 0, 2)); return s
    def tube(s, pts, rad, mat='bark', col=(1, 1, 1), n=9):
        P, uv, F, C = [], [], [], []; pts = [np.array(p, float) for p in pts]; l = 0; o = U(0, 5); u = None
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, [.13, .2, 1]) if u is None else u - d * (u @ d); u /= np.linalg.norm(u); v = np.cross(d, u); l += np.linalg.norm(p - pts[i - 1]) if i else 0
            for j in range(n + 1): a = j / n * 2 * pi; q = p + (u * math.cos(a) + v * math.sin(a)) * rad[i] * (1 + .16 * nz((math.cos(a) * 1.5 + o, l * 2, math.sin(a) * 1.5))); P.append(q); uv.append((j / n * max(1, round(rad[0] * 5)), l * .7)); C.append(np.array(col) * (.85 + .25 * nz(q, 3)))
            if i: F += [[(i - 1) * (n + 1) + j, (i - 1) * (n + 1) + j + 1, i * (n + 1) + j + 1, i * (n + 1) + j] for j in range(n)]
        s.put(P, uv, F, mat, np.clip(C, 0, 2)); return s
    def card(s, c, u, v, mat, col=(1, 1, 1), nrm=None): c, u, v = map(lambda a: np.array(a, float), (c, u, v)); s.put([c - u, c + u, c + u + v, c - u + v], [(0, 1), (1, 1), (1, 0), (0, 0)], [[0, 1, 2, 3]], mat, col, None if nrm is None else [nrm] * 4); return s
    # A thick hand-made wall with holes for doors and windows. Runs along local x, centred at z.
    def wall(s, x0, x1, y0, y1, z, thick=.32, holes=(), mat='mud', col=(1, 1, 1), gable=0, cell=.42, amp=.045, collide=True):
        def marks(a, b, extra): e = sorted({a, b, *[q for q in extra if a < q < b]}); out = []; [out.extend(np.linspace(p, q, max(1, int(round((q - p) / cell))) + 1)[:-1]) for p, q in zip(e, e[1:])]; return np.array(out + [b])
        xs = marks(x0, x1, [h[0] for h in holes] + [h[1] for h in holes]); ys = marks(y0, y1, [h[2] for h in holes] + [h[3] for h in holes]); nx, ny = len(xs), len(ys)
        op = lambda i, j: any(h[0] - 1e-6 <= xs[i] and xs[i + 1] <= h[1] + 1e-6 and h[2] - 1e-6 <= ys[j] and ys[j + 1] <= h[3] + 1e-6 for h in holes)
        def sheet(sg):
            P, uv, C = [], [], []
            for y in ys:
                for x in xs: q = s.R @ [x, y, z] + s.T; n = nz(q, .9) * amp + nz(q, 3.2) * amp * .4; P.append((x, y, z + sg * (thick / 2 + n + .05 * max(0, .5 - (y - y0)) ))); uv.append((x * .42, -y * .42)); C.append(np.array(col) * (.86 + .2 * nz(q, .6)) * (.62 + .38 * min(1, max(0, (y - max(y0, 0)) / .9))))
            return P, uv, C
        A, B_ = sheet(1), sheet(-1); I = lambda i, j: j * nx + i; f1, f2 = [], []
        for j in range(ny - 1):
            for i in range(nx - 1):
                if not op(i, j): f1.append([I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)]); f2.append([I(i, j), I(i, j + 1), I(i + 1, j + 1), I(i + 1, j)])
        s.put(*A[:2], f1, mat, np.array(A[2])); s.put(*B_[:2], f2, mat, np.array(B_[2])); P, uv, F, C = [], [], [], []
        def edge(a, b): k = len(P); P.extend([A[0][a], A[0][b], B_[0][b], B_[0][a]]); uv.extend([(0, A[0][a][0] + A[0][a][1]), (0, A[0][b][0] + A[0][b][1]), (.15, A[0][b][0] + A[0][b][1]), (.15, A[0][a][0] + A[0][a][1])]); C.extend([A[2][a], A[2][b], A[2][b], A[2][a]]); F.append([k + 3, k + 2, k + 1, k]); 
        full = lambda i, j: 0 <= i < nx - 1 and 0 <= j < ny - 1 and not op(i, j)
        for j in range(ny - 1):
            for i in range(nx - 1):
                if full(i, j):
                    if not full(i - 1, j): edge(I(i, j + 1), I(i, j))
                    if not full(i + 1, j): edge(I(i + 1, j), I(i + 1, j + 1))
                    if not full(i, j - 1): edge(I(i, j), I(i + 1, j))
                    if not full(i, j + 1): edge(I(i + 1, j + 1), I(i, j + 1))
        s.put(P, uv, F, mat, np.array(C))
        if gable:   # triangle on top
            P, uv, F = [], [], []; n = 8; mid = (x0 + x1) / 2
            for sg in (1, -1):
                k = len(P)
                for i in range(n + 1): x = x0 + (x1 - x0) * i / n; t = 1 - abs(x - mid) / (x1 - mid); P += [(x, y1 - .02, z + sg * thick / 2), (x, y1 + gable * t, z + sg * thick / 2)]; uv += [(x * .42, -y1 * .42), (x * .42, -(y1 + gable * t) * .42)]
                F += [[k + i * 2, k + i * 2 + 2, k + i * 2 + 3, k + i * 2 + 1][::sg] for i in range(n)]
            s.put(P, uv, F, mat, np.array(col) * .92)
        if collide:
            cx = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
            for a, b in zip(cx, cx[1:]):
                hs = [h for h in holes if h[0] <= a + 1e-6 and h[1] >= b - 1e-6]; spans = [(y0, y1)] if not hs else [(y0, hs[0][2]), (hs[0][3], y1)]
                for p, q in spans:
                    if q - p > .05: s.solid((a + b) / 2, (p + q) / 2, z, b - a, q - p, thick)
        return s
    def boards(s, x0, x1, y0, y1, z, holes=(), wide=.2, thick=.05, col=(1, 1, 1), collide=.16):  # wall of upright planks
        x = x0
        while x < x1 - .02:
            w = min(wide * U(.8, 1.25), x1 - x); c = x + w / 2; hs = [h for h in holes if h[0] < c < h[1]]; spans = [(y0, y1)] if not hs else [(y0, hs[0][2]), (hs[0][3], y1)]
            for p, q in spans:
                if q - p > .08: s.beam((c, p + U(0, .02), z + U(-.008, .008)), (c, q - U(0, .02), z), w - .008, thick, col=col, up=(0, 0, 1), rough=.005, seg=2, bevel=.14)
            x += w
        if collide: b = Build(); b.R, b.T, b.ry = s.R, s.T, s.ry; b.box = s.box; b.wall(x0, x1, y0, y1, z, collide, holes)
        return s
    def floor(s, x0, x1, z0, z1, y, wide=.24, col=(1, 1, 1), thick=.06):
        z = z0
        while z < z1 - .02: w = min(wide * U(.85, 1.2), z1 - z); s.beam((x0, y - thick / 2, z + w / 2), (x1, y - thick / 2 + U(-.004, .004), z + w / 2), w - .008, thick, col=col, seg=2, rough=.004, bevel=.12); z += w
        s.solid((x0 + x1) / 2, y - .1, (z0 + z1) / 2, x1 - x0, .2, z1 - z0); return s
    def thatch(s, L, half, rise, y, rows=7, thick=.15):   # ridge along x; each row overlaps the one below, with loose straw hanging
        ang = math.atan2(rise, half); sl = math.hypot(half, rise)
        for sd in (1, -1):
            dn = np.array([0, -math.sin(ang), sd * math.cos(ang)]); out = np.array([0, math.cos(ang), sd * math.sin(ang)]); top = np.array([0, y + rise, 0]); nx = 26
            for r in range(rows):
                a, b = r / rows * sl, min(sl, (r + 1) / rows * sl + .16); P, uv, C = [], [], []; k = 5; o = U(0, 1); E = U(-.07, .07, nx + 1)
                for j in range(k + 1):
                    t = j / k
                    for i in range(nx + 1): x = -L / 2 + L * i / nx; e = b + E[i] * t; q = top + dn * (a + (e - a) * t) + out * (.05 + thick * .62 * t ** .6 + .035 * nz((x * 1.4, r * 3 + t, sd * 3))) + [x, 0, 0]; P.append(q); uv.append((x * .5 + o, (a + (e - a) * t) * .5)); C.append(np.array([1, 1, 1]) * (.82 + .3 * nz((x * .7, r, sd)) + .14 * t))
                F = [[j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1][::sd] for j in range(k) for i in range(nx)]
                kk = len(P); P += [P[k * (nx + 1) + i] - out * thick * .7 for i in range(nx + 1)]; uv += [(u, v + .06) for u, v in uv[k * (nx + 1):kk]]; C += [np.array([.45] * 3)] * (nx + 1); F += [[k * (nx + 1) + i, kk + i, kk + i + 1, k * (nx + 1) + i + 1][::sd] for i in range(nx)]
                s.put(P, uv, F, 'thatch', np.array(C)); n = int(L / .42)
                for i in range(n): x = -L / 2 + (i + .5) * L / n + U(-.08, .08); p = top + dn * (b - .1) + out * thick * .6 + [x, 0, 0]; v = dn * U(.24, .4) + np.array([0, -.06, 0]); s.card(p, [.27 * sd, 0, 0], v, 'fringe', np.array([1, 1, 1]) * U(.65, 1.05), nrm=out)
            un = [top + dn * q + [x, 0, 0] - out * .02 for q in (0, sl) for x in (-L / 2, L / 2)]; s.put(un, [(0, 0), (L * .5, 0), (0, sl * .5), (L * .5, sl * .5)], [[0, 1, 3, 2][::sd]], 'thatch', (.4, .36, .32))
            for i in range(int(L / .75) + 1): x = -L / 2 + .2 + i * (L - .4) / int(L / .75); s.tube([top + dn * .02 + [x, -.07, 0], top + dn * (sl - .12) + [x + U(-.05, .05), -.07, 0]], [.05, .042], 'bark', (1.5, 1.3, 1.1), 6)
            for q in (.35, .7): s.tube([top + dn * sl * q + [-L / 2 + .1, -.13, 0], top + dn * sl * q + [L / 2 - .1, -.13, 0]], [.045, .045], 'bark', (1.5, 1.3, 1.1), 6)
            c = top + dn * sl / 2 + out * .06; s.solid(*c, L, .16, sl, sd * ang)
        for i in range(int(L / .3)): x = -L / 2 + (i + .5) * .3; s.lathe([(.0, -.17), (.13, -.17), (.15 * U(.9, 1.1), 0), (.13, .17), (0, .17)], 0, 0, 0, 'thatch', (.85, .8, .72), 8) if False else None
        s.tube([[-L / 2 + L * i / 10, y + rise + .10 + .03 * math.sin(i * 1.7), 0] for i in range(11)], [.15 * U(.9, 1.1) for _ in range(11)], 'thatch', (.8, .76, .7), 10); return s

    # ---------------------------------------------------------------- furniture and small things
    def pot(s, x, y, z, r=.2, col=(.62, .34, .22), mat='clay'): s.lathe([(0, 0), (r * .5, 0), (r * .86, r * .35), (r, r * .85), (r * .88, r * 1.35), (r * .52, r * 1.62), (r * .5, r * 1.75), (r * .66, r * 1.86), (r * .6, r * 1.88), (r * .42, r * 1.7), (r * .4, r * 1.2), (0, r * 1.1)], x, y, z, mat, np.array(col) * U(.8, 1.15), 18, wob=.006); return s
    def lantern(s, x, y, z, kind='warm', hang=.5):
        I = (.09, .085, .09); s.lathe([(0, .30), (.05, .29), (.115, .22), (.125, .20), (.0, .20)], x, y, z, 'iron', I, 8); s.lathe([(0, -.03), (.10, -.03), (.11, 0), (0, 0)], x, y, z, 'iron', I, 8)
        for i in range(4): a = i * pi / 2 + pi / 4; s.beam((x + math.sin(a) * .1, y, z + math.cos(a) * .1), (x + math.sin(a) * .115, y + .2, z + math.cos(a) * .115), .013, .013, 'iron', I, rough=0)
        s.lathe([(.0, .0), (.078, .005), (.09, .19), (0, .195)], x, y, z, 'glass_' + kind, (1, 1, 1), 8); s.lathe([(0, .02), (.022, .05), (.012, .10), (0, .13)], x, y, z, 'flame_' + kind, (1, 1, 1), 6); s.beam((x, y + .3, z), (x, y + .3 + hang, z), .012, .012, 'iron', I, rough=0); s.lamp(x, y + .1, z, kind); return s
    def stool(s, x, y, z, h=.45):
        s.lathe([(0, h), (.17, h), (.185, h - .02), (.17, h - .05), (0, h - .05)], x, y, z, 'wood', (.9, .8, .7), 14)
        for i in range(3): a = i * 2.1 + x; s.beam((x + math.sin(a) * .11, y + h - .04, z + math.cos(a) * .11), (x + math.sin(a) * .17, y, z + math.cos(a) * .17), .035, .035, col=(.7, .6, .5))
        return s
    def table(s, x, y, z, w=1.1, d=.75, h=.76, ry=0, solid=True):
        t = s.inside(x, y, z, ry); n = 4
        for i in range(n): t.beam((-w / 2, h, (i + .5) * d / n - d / 2), (w / 2, h + U(-.004, .004), (i + .5) * d / n - d / 2), d / n - .006, .045, seg=2, rough=.005)
        for a in (-1, 1):
            for b in (-1, 1): t.beam((a * (w / 2 - .09), h - .02, b * (d / 2 - .08)), (a * (w / 2 - .07), 0, b * (d / 2 - .06)), .065, .065, col=(.8, .72, .64))
            t.beam((a * (w / 2 - .09), h - .09, -d / 2 + .08), (a * (w / 2 - .09), h - .09, d / 2 - .08), .03, .1, col=(.75, .66, .58))
        if solid: t.solid(0, h / 2, 0, w, h, d)
        return s
    def bed(s, x, y, z, ry=0):    # a charpai: wooden frame strung with rope
        t = s.inside(x, y, z, ry); w, d, h = 1.0, 1.9, .42
        for a in (-1, 1):
            for b in (-1, 1): t.lathe([(0, 0), (.035, 0), (.05, .1), (.03, .2), (.05, .3), (.045, h + .07), (0, h + .08)], a * w / 2, 0, b * d / 2, 'wood', (.8, .62, .48), 10)
            t.beam((a * w / 2, h, -d / 2), (a * w / 2, h, d / 2), .05, .06, col=(.8, .66, .54)); t.beam((-w / 2, h, a * d / 2), (w / 2, h, a * d / 2), .05, .06, col=(.8, .66, .54))
        for i in range(17): q = (i + .5) / 17 - .5; t.beam((-w / 2, h + .01, q * d), (w / 2, h - .0, q * d), .035, .014, 'cloth_plain', (.55, .45, .32), seg=4, rough=.03)
        for i in range(10): q = (i + .5) / 10 - .5; t.beam((q * w, h + .015, -d / 2), (q * w, h + .01, d / 2), .035, .014, 'cloth_plain', (.5, .41, .3), seg=5, rough=.03)
        t.blanket(-.05, h + .035, .28, .94, 1.15, (.30, .10, .09)); t.lathe([(0, -.24), (.07, -.22), (.10, -.1), (.105, .1), (.07, .22), (0, .24)], 0, 0, 0, 'cloth_plain', (.6, .55, .45), 12) if False else None; t.beam((-.32, h + .1, -d / 2 + .22), (.32, h + .1, -d / 2 + .22), .26, .13, 'cloth_plain', (.62, .55, .43), seg=5, rough=.02, bevel=.48); t.solid(0, .25, 0, w, .5, d); return s
    def blanket(s, x, y, z, w, d, col):
        n, m = 16, 20; P, uv, C = [], [], []
        for j in range(m + 1):
            for i in range(n + 1): a, b = i / n - .5, j / m - .5; e = max(0, abs(a) - .42) * 5; h = .018 * nz((a * 7, b * 7, x)) + .012 * math.sin(b * 34 + 3 * math.sin(a * 5)); P.append((x + a * w, y + .02 + h - e * .3, z + b * d)); uv.append((a * w * 2, b * d * 2)); q = abs(b) > .4 or abs(abs(b) - .3) < .03; C.append(np.array((.55, .42, .2) if q else col) * (.9 + .5 * h * 20))
        s.put(P, uv, [[j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1] for j in range(m) for i in range(n)], 'cloth_plain', np.clip(C, 0, 1)); return s
    def shelf(s, x, y, z, w=1.4, ry=0, fill='pots', rows=2):
        t = s.inside(x, y, z, ry)
        for r in range(rows):
            h = r * .5; t.beam((-w / 2, h, .13), (w / 2, h, .13), .26, .035, rough=.004)
            for a in (-1, 1): t.beam((a * (w / 2 - .12), h - .22, .02), (a * (w / 2 - .12), h - .02, .24), .035, .035, col=(.7, .6, .5))
            q = -w / 2 + .14
            while q < w / 2 - .1:
                rr = U(.05, .09); q += rr
                if fill == 'pots': t.pot(q, h + .018, .13, rr, *(((.62, .34, .22),) if U() < .6 else ((.75, .55, .25), 'brass')))
                else: hh = U(.18, .27); t.lathe([(0, 0), (rr * .6, 0), (rr * .65, hh * .55), (rr * .25, hh * .72), (rr * .22, hh), (rr * .28, hh), (0, hh)], q, h + .018, .13, 'bottle', [(.10, .22, .12), (.28, .14, .05), (.12, .14, .22), (.30, .08, .07)][rng.integers(4)], 10)
                q += rr + U(.02, .08)
        return s
    def crate(s, x, y, z, w=.8, h=.6, d=.6, ry=0, col=(.72, .72, .7)):
        t = s.inside(x, y, z, ry); n = 4; e = .03
        for i in range(n):
            q = (i + .5) * h / n
            for a in (-1, 1): t.beam((-w / 2, q, a * (d / 2 - e / 2)), (w / 2, q, a * (d / 2 - e / 2)), e, h / n - .01, col=col, rough=.004); t.beam((a * (w / 2 - e / 2), q, -d / 2 + e), (a * (w / 2 - e / 2), q, d / 2 - e), e, h / n - .01, col=col, rough=.004)
        for i in range(5): q = (i + .5) * w / 5 - w / 2; t.beam((q, h + .012, -d / 2 - .01), (q, h + .012, d / 2 + .01), w / 5 - .01, .03, col=col, rough=.004)
        for a in (-1, 1):
            for b in (-1, 1): t.beam((a * (w / 2 - .04), 0, b * (d / 2 + .012)), (a * (w / 2 - .04), h, b * (d / 2 + .012)), .08, .025, col=col, up=(0, 0, 1))
            t.beam((-w / 2 + .06, .06, a * (d / 2 + .012)), (w / 2 - .06, h - .06, a * (d / 2 + .012)), .025, .075, col=col)
        t.solid(0, h / 2, 0, w, h, d); return s
    def barrel(s, x, y, z, r=.3, h=.8, solid=True):
        n = 14
        for i in range(n):
            a = (i + .5) / n * 2 * pi; c = np.array([math.sin(a), 0, math.cos(a)]); k = r * (.5 + .5 * U(.8, 1.1)); P, uv = [], []; o = U(0, 5); w = pi / n * .97
            for j in range(7): t = j / 6; q = r * (.82 + .18 * math.sin(t * pi)); P += [(math.sin(a - w) * q, t * h, math.cos(a - w) * q), (math.sin(a + w) * q, t * h, math.cos(a + w) * q)]; uv += [(o + t * h, o), (o + t * h, o + .16)]
            s.inside(x, y, z).put(P, uv, [[j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2] for j in range(6)], 'wood', np.array([.8, .68, .56]) * U(.75, 1.15))
        for t in (.1, .3, .7, .9): q = r * (.83 + .18 * math.sin(t * pi)) + .006; s.lathe([(q - .01, t * h - .025), (q + .006, t * h - .022), (q + .006, t * h + .022), (q - .01, t * h + .025)], x, y, z, 'iron', (.13, .11, .10), 20)
        s.lathe([(r * .83, h - .03), (0, h - .03)], x, y, z, 'wood', (.7, .6, .5), 14)
        if solid: s.solid(x, y + h / 2, z, r * 1.7, h, r * 1.7)
        return s
    def fire(s, x, y, z, stew=True):
        for i in range(9): a = i / 9 * 2 * pi; s.block(x + math.sin(a) * .36, y + .09, z + math.cos(a) * .36, U(.17, .24), U(.16, .24), U(.14, .2), 'rock', (.5, .45, .42), ry=a, rough=.05)
        for i in range(6): a = i * 1.1; s.tube([(x + math.sin(a) * .3, y + .05, z + math.cos(a) * .3), (x - math.sin(a) * .05, y + .2, z - math.cos(a) * .05)], [.035, .03], 'bark', (.5, .4, .36), 6)
        s.lathe([(0, .02), (.24, .04), (.12, .1), (0, .12)], x, y, z, 'ember', (1, .3, .05), 10); s.lamp(x, y + .3, z, 'fire')
        if stew: s.lathe([(0, .30), (.18, .31), (.29, .42), (.31, .56), (.27, .68), (.30, .71), (.27, .71), (.25, .62), (0, .60)], x, y, z, 'iron', (.10, .09, .09), 20)
        s.solid(x, y + .2, z, .8, .5, .8); return s
    def tuft(s, x, y, z, mat='blades', size=.6, col=(1, 1, 1), n=3):
        o = U(0, 3)
        for i in range(n): a = o + i * pi / n; s.card((x, y - .03, z), [math.cos(a) * size / 2, 0, math.sin(a) * size / 2], [U(-.05, .05), size * U(.8, 1.1), U(-.05, .05)], mat, np.array(col) * U(.8, 1.1), nrm=(0, 1, 0))
        return s
    def door(s, x, z, w, h, open_=1.9, y=.0):
        for a in (-1, 1): s.beam((x + a * (w / 2 + .05), y - .05, z), (x + a * (w / 2 + .05), y + h + .06, z), .13, .40, col=(.72, .56, .44), up=(0, 0, 1))
        s.beam((x - w / 2 - .2, y + h + .07, z), (x + w / 2 + .2, y + h + .07, z), .42, .16, col=(.72, .56, .44)); s.beam((x - w / 2, y + .02, z), (x + w / 2, y + .02, z), .4, .06, col=(.7, .6, .5))
        t = s.inside(x - w / 2 + .02, y, z - .14, open_); n = 5      # the leaf, standing open
        for i in range(n): t.beam(((i + .5) * w / n, .05, 0), ((i + .5) * w / n, h - .03, 0), w / n - .008, .045, col=(.62, .5, .42), up=(0, 0, 1), rough=.004)
        for q in (.35, h / 2, h - .35): t.beam((.04, q, .035), (w - .04, q, .035), .035, .12, col=(.55, .43, .35)); t.beam((0, q, .058), (w * .6, q, .058), .012, .04, 'iron', (.12, .10, .09))
        t.lathe([(.05, 0), (.06, .012), (.05, .024)], w - .12, h * .48, .05, 'iron', (.13, .11, .1), 10); return s
    def window(s, x, y, z, w, h, side=1):
        for a in (-1, 1): s.beam((x + a * w / 2, y - h / 2 - .04, z), (x + a * w / 2, y + h / 2 + .04, z), .09, .37, col=(.7, .55, .44), up=(0, 0, 1)); s.beam((x - w / 2 - .1, y + a * h / 2, z), (x + w / 2 + .1, y + a * h / 2, z), .39, .09, col=(.7, .55, .44))
        for i in range(4): s.beam((x + (i - 1.5) * w / 4.4, y - h / 2, z), (x + (i - 1.5) * w / 4.4, y + h / 2, z), .032, .032, col=(.6, .48, .38))
        for a in (-1, 1):
            t = s.inside(x + a * (w / 2 + .03), y, z + side * .2, 0); q = a * w / 2 * .96
            for i in range(3): t.beam((q * (i + .5) / 3, -h / 2, side * .05 * i), (q * (i + .5) / 3, h / 2, side * .05 * i), w / 6 - .008, .028, col=(.45, .55, .55), up=(0, 0, 1), rough=.004)
            for b in (-.3, .3): t.beam((0, b * h, side * .04), (q, b * h, side * .14), .025, .06, col=(.42, .5, .5))
        return s

# ==================================================================== buildings (front faces +z)
def house(b, w, d, kind):
    h = 2.75; f = .12; tint = [(1, 1, 1), (1.12, 1.08, 1.02), (.92, .86, .84)][kind % 3]; W, D = w / 2, d / 2; wx = w * .32
    b.wall(-W, W, -.9, h, D - .16, holes=[(-.58, .58, f, 2.2), (wx - .42, wx + .42, 1.05, 1.95)], col=tint); b.wall(-W, W, -.9, h, -D + .16, holes=[(-wx - .42, -wx + .42, 1.05, 1.95)], col=tint)
    for a in (-1, 1): b.inside(a * (W - .16), 0, 0, pi / 2 * a).wall(-D, D, -.9, h, 0, holes=[(-.4, .4, 1.05, 1.9)] if a < 0 else [], col=tint, gable=1.75 * (D / (D + .8)) * 1.0)
    b.door(0, D - .16, 1.1, 2.06, y=f); b.window(wx, 1.5, D - .16, .84, .9); b.window(-wx, 1.5, -D + .16, .84, .9, -1); b.inside(-(W - .16), 0, 0, -pi / 2).window(0, 1.475, 0, .8, .85)
    b.thatch(w + 1.3, D + .8, 1.95 + .12, h - .42 + .1); b.block(0, 0, 0, w - .5, .24, d - .5, 'mud', (.7, .62, .56)); b.solid(0, 0, 0, w - .3, .24, d - .3); b.block(0, -.02, D + .3, 1.5, .2, .5, 'rock', (.9, .85, .8)); b.solid(0, -.03, D + .3, 1.5, .18, .5)
    for q in (-W * .5, W * .5): b.tube([(q, h - .3, -D + .1), (q, h - .3, D - .1)], [.085, .08], 'bark', (1.4, 1.2, 1.0), 8)
    # inside
    b.bed(-W + .95, f, -D + 1.35); b.fire(W - .85, f, -D + .85); b.shelf(W * .15, 1.35, -D + .33, 1.5); b.crate(-W + .8, f, D - .85, .85, .5, .5, .1, (.75, .6, .48)); b.stool(.75, f, -.1); b.stool(1.35, f, .55, .38); b.lantern(-.3, 1.75, .1, 'warm', .62)
    for i in range(5): b.pot(W - .5 - (i % 2) * .34, f, D - .9 - i * .24, U(.12, .22))
    b.blanket(.4, f + .0, .45, 1.7, 1.1, (.16, .20, .24)); 
    # outside
    b.lantern(-.95, 1.72, D + .22, 'cold', .12); b.beam((-.95, 2.12, D - .02), (-.95, 2.12, D + .3), .04, .05)
    for i in range(3 + kind % 2): b.pot(-W + .5 + i * .42, -.05, D + .35 + (i % 2) * .2, U(.16, .28))
    for i in range(16): r, c = divmod(i, 6); b.tube([(W + .3, .08 + r * .13, -D + .6 + c * .15 + r * .07), (W + .95, .08 + r * .13, -D + .6 + c * .15 + r * .07)], [.065, .06], 'bark', (1, .9, .8), 7)
    b.solid(W + .62, .2, -D + 1.0, .7, .5, 1.0)
    for i in range(12): b.tuft(U(-W, W), -.05, -D - U(.1, .5), size=U(.4, .8)); b.tuft(-W - U(.1, .4), -.05, U(-D, D), size=U(.4, .8))
def bar(b):
    P = (.9, .78, .66); w2, d2 = 4.5, 3.25; H = 6.15; fl = 3.12
    b.block(0, -.35, 0, 9.2, .8, 6.7, 'rock', (.8, .76, .74)); b.solid(0, -.4, 0, 9, .9, 6.5)
    b.boards(-w2, w2, .05, fl - .1, d2, [(-2.1, -.9, .05, 2.25), (1.2, 2.6, 1.05, 2.0)], col=P); b.boards(-w2, w2, fl - .1, H, d2, [(-3.05, -2.15, 4.2, 5.2), (2.15, 3.05, 4.2, 5.2), (-.55, .55, fl, 5.25)], col=P); b.boards(-w2, w2, .05, H, -d2, [(-1, 0, 1.1, 2.0)], col=P)
    for a in (-1, 1): b.inside(a * w2, 0, 0, pi / 2 * a).boards(-d2, d2, .05, H + .35, 0, [(-.45, .45, 4.2, 5.1)] if a > 0 else [(-.45, .45, 1.1, 2.0)], col=P); b.inside(a * w2, 0, 0, pi / 2 * a).wall(-d2, d2, H, H + .4, 0, .06, mat='wood', gable=1.6, collide=False, col=(.7, .6, .52), amp=.01)
    for x in (-w2, -.75 if False else 0, w2):
        for z in (-d2, d2):
            if x or z < 0: b.beam((x, -.1, z), (x, H + .1, z), .22, .22, col=(.62, .5, .42), seg=6)
    for y in (.1, fl - .2, H):
        for z in (-d2 - .02, d2 + .02): b.beam((-w2, y, z), (w2, y, z), .2, .2, col=(.62, .5, .42)) if y > .2 else None
        for x in (-w2, w2): b.beam((x, y, -d2), (x, y, d2), .2, .2, col=(.62, .5, .42))
    b.floor(-w2, w2, -d2, d2, .08); b.floor(-w2 + .05, w2 - .05, -d2 + .05, d2 - .02, fl)
    for i in range(8): b.beam((-w2 + .5 + i * 1.14, fl - .17, -d2), (-w2 + .5 + i * 1.14, fl - .17, 5.45), .12, .17, col=(.6, .48, .4))
    b.thatch(10.6, 4.5, 2.5, H - .55); b.door(-1.5, d2, 1.1, 2.12, 1.9, .08); b.window(1.9, 1.52, d2, 1.3, .92); [b.window(x, 4.7, d2, .86, .96) for x in (-2.6, 2.6)]; b.door(0, d2, 1.0, 2.05, 1.7, fl)
    # balcony, railing and stairs
    b.floor(-w2, w2, d2 + .02, 5.6, fl + .005, col=(.95, .85, .75))
    for x in (-4.3, .6, 4.3): b.beam((x, -.3, 5.4), (x, 4.1, 5.4), .19, .19, col=(.66, .54, .45), seg=5); b.solid(x, 1.4, 5.4, .22, 3.3, .22); [b.beam((x, 2.35, 5.4), (x + q * .6, fl - .1, 5.4), .1, .1, col=(.6, .5, .42)) for q in (-1, 1)]
    def rail(p, q, n): p, q = np.array(p, float), np.array(q, float); b.beam(p + [0, .95, 0], q + [0, .95, 0], .1, .07, col=(.8, .68, .58)); b.beam(p + [0, .12, 0], q + [0, .12, 0], .07, .05, col=(.7, .6, .5)); [b.beam(p + (q - p) * (i + .5) / n + [0, .1, 0], p + (q - p) * (i + .5) / n + [0, .95, 0], .045, .045, col=(.7, .6, .5), rough=.006) for i in range(n)]
    rail((-4.4, fl, 5.5), (4.4, fl, 5.5), 32); rail((-4.42, fl, 3.4), (-4.42, fl, 5.45), 8); b.solid(0, fl + .5, 5.55, 9, 1.0, .1); b.solid(-4.45, fl + .5, 4.45, .1, 1.0, 2.2)
    for i in range(13): b.beam((9.45 - i * .41, .12 + i * .25, 3.58), (9.45 - i * .41, .12 + i * .25, 5.22), .40, .06, col=(.9, .8, .7))
    for z in (3.6, 5.2): b.beam((9.75, -.1, z), (4.5, 3.05, z), .07, .28, col=(.65, .53, .45), seg=6)
    rail((9.4, .15, 5.22), (4.55, fl - .05, 5.22), 14); b.solid(7.02, 1.52, 4.4, 5.95, .2, 1.7, 0, 0, -.545)
    # inside: counter, bottles, barrels, tables
    for i in range(12): b.beam((-3.9 + i * .3, .08, -1.35), (-3.9 + i * .3, 1.02, -1.35), .29, .05, col=(.7, .52, .4), up=(0, 0, 1))
    b.beam((-4.1, 1.06, -1.5), (-.4, 1.06, -1.5), .62, .07, col=(.85, .66, .5), seg=6); b.solid(-2.25, .55, -1.5, 3.7, 1.1, .5); [b.shelf(-2.9 + i * 1.75, 1.35, -d2 + .06, 1.6, 0, 'bottles', 3) for i in (0,)]; b.shelf(1.2, 1.4, -d2 + .06, 1.5, 0, 'bottles', 2)
    for i in range(4): b.pot(-3.6 + i * .5, 1.1, -1.5, .07, (.75, .55, .25), 'brass')
    for x, z in ((3.7, -2.6), (3.05, -2.65), (3.75, -1.95)): b.barrel(x, .08, z)
    b.barrel(-3.9, .08, -2.75, .26, .7)
    for x, z, r in ((2.4, 1.3, .2), (-3.2, 1.6, 0), (1.0, -.7, -.3)):
        b.table(x, .08, z, ry=r); [b.stool(x + math.sin(a) * .85, .08, z + math.cos(a) * .72) for a in (.4, 2.2, 4.1)]; [b.pot(x + U(-.35, .35), .86, z + U(-.2, .2), .055, (.75, .55, .25), 'brass') for _ in range(3)]
    b.lantern(-2.3, 2.05, .4, 'warm', .72); b.lantern(2.2, 2.05, .3, 'warm', .72); b.lantern(0, fl + 2.0, 0, 'warm', 1.2); b.lantern(-3.1, 2.3, 4.6, 'cold', .5); b.lantern(3.0, 2.3, 4.6, 'cold', .5)
    b.bed(-3.6, fl, -1.9); b.table(2.6, fl, -2.2); b.stool(2.5, fl, -1.4); b.crate(3.7, fl, 1.6); b.crate(-3.7, fl, 2.3, .7, .5, .5); b.barrel(3.6, -.05, 6.4); b.barrel(4.35, -.05, 6.2, .27, .7); b.crate(-5.2, -.05, 4.3, .85, .62, .62, .2); b.crate(-5.3, .6, 4.35, .6, .45, .5, -.2); b.crate(-5.1, -.05, 3.3, .7, .55, .6, -.1)
def cowroof(b):
    W, D, h = 5, 4, 4.1; T = (1.08, 1.02, .96)
    b.wall(-W, W, -.9, h, D - .16, holes=[(-.75, .75, .08, 2.4), (2.4, 3.3, 1.5, 2.4)], col=T); b.wall(-W, W, -.9, h, -D + .16, col=T)
    for a in (-1, 1): b.inside(a * (W - .16), 0, 0, pi / 2 * a).wall(-D, D, -.9, h, 0, holes=[(-.4, .4, 1.5, 2.3)] if a < 0 else [], col=T)
    b.door(0, D - .16, 1.4, 2.3, 1.9, .06); b.window(2.85, 1.95, D - .16, .9, .9); b.block(0, 0, 0, 9.6, .16, 7.6, 'mud', (.68, .6, .54)); b.solid(0, -.02, 0, 9.7, .2, 7.7)
    for i in range(11): q = -W + .3 + i * .94; b.tube([(q, h - .06, -D - .35), (q, h - .06, D + .35)], [.095, .085], 'bark', (1.4, 1.2, 1.0), 8)
    b.floor(-W - .1, W + .1, -D - .1, D + .1, h + .15, .3, (.8, .72, .64), .1)
    b.inside(-W, 0, 0, pi / 2).wall(-D - .1, D + .1, h + .1, h + .85, 0, .28, col=T); b.wall(-W, W, h + .1, h + .85, -D, .28, col=T); r = b.inside(W, 0, 0, pi / 2); r.wall(-D - .1, .35, h + .1, h + .85, 0, .28, col=T); r.wall(3.4, D + .1, h + .1, h + .85, 0, .28, col=T)
    for i in range(14): b.block(5.95, -.2 + i * .15 + .06, 6.2 - i * .5, 1.55, .32 + i * .3, .54, 'mud', (.86, .78, .7))
    b.solid(5.95, 1.74, 3.5, 1.6, .2, 9.4, .541); b.solid(5.95, 4.1, -1.9, 1.6, .3, 3.0); b.block(5.95, 2.0, -1.9, 1.55, 4.45, 3.0, 'mud', (.86, .78, .7)); b.solid(5.95, 1.9, -1.9, 1.5, 4.0, 2.9)
    def hay(t, x, y, z, w, k): 
        for i in range(k): a = U(0, 6.28); r = w * U() ** .5; t.card((x + math.sin(a) * r, y + U(0, .45) * (1 - r / w) + .3, z + math.cos(a) * r), [math.cos(a) * .3, 0, -math.sin(a) * .3], [math.sin(a) * .22, -.36, math.cos(a) * .22], 'fringe', np.array([1.2, 1.05, .8]) * U(.7, 1.1), nrm=(math.sin(a) * .5, .8, math.cos(a) * .5))
        t.lathe([(w * 1.02, 0), (w * .75, .35), (w * .3, .62), (0, .66)], x, y, z, 'thatch', (1.1, 1, .85), 14, wob=.08)
    hay(b, -3.0, h + .15, -2.6, 1.0, 110); b.solid(-3, h + .4, -2.6, 1.3, .6, 1.3); hay(b, 3.3, .08, -2.6, 1.1, 120); hay(b, -3.4, .08, -2.8, .8, 80)
    b.crate(1.9, h + .15, -3.2, .8, .6, .6, .1); b.crate(2.7, h + .15, -3.3, .6, .5, .5, -.2)
    t = b.inside(-2.6, .08, 1.0); [t.beam((-1.2, .5, q), (1.2, .5, q), .05, .3, rough=.01) for q in (-.3, .3)]; t.beam((-1.2, .35, 0), (1.2, .35, 0), .6, .05); [t.beam((q, 0, 0), (q, .4, 0), .5, .1, up=(0, 0, 1)) for q in (-.9, .9)]; t.solid(0, .35, 0, 2.4, .7, .7)
    b.lantern(0, 2.5, -.3, 'warm', 1.3); b.lantern(1.2, 2.2, D + .25, 'cold', .1); b.beam((1.2, 2.6, D), (1.2, 2.6, D + .32), .05, .05)
def tower(b):
    R = lambda: np.array([1, .95, .9]) * U(.72, 1.12)
    def ring(y, h, s, n, mat='rock', off=0):
        for k in range(4):
            t = b.inside(0, 0, 0, k * pi / 2); L = 2 * s; e = [-s] + sorted([-s + L * (i + (off + U(-.09, .09)) ) / n for i in range(1, n)]) + [s]
            for p, q in zip(e, e[1:]): t.block((p + q) / 2, y + h / 2, s - .2, q - p - .02, h - .02, .42 + U(-.03, .05), mat, R(), rough=.028)
    for i, s in enumerate((3.5, 3.3, 3.1)): ring(-.7 + i * .55, .55, s, 5)
    for i in range(20): ring(.95 + i * .74, .74, 2.6, 4, off=.5 * (i % 2) - .25)
    b.block(0, 8, 0, 4.9, 15, 4.9, 'rock', (.3, .28, .28)); ring(15.35, .36, 3.0, 5); b.block(0, 15.7, 0, 9.4, .48, 9.4, 'rock', (.9, .85, .82)); [b.beam((a * 4.2, 13.9, c * 4.2), (a * 2.4, 13.0, c * 2.4), .01, .01) for a, c in ()]
    for k in range(4):
        t = b.inside(0, 0, 0, k * pi / 2)
        for x in (-2, 0, 2): t.beam((x, 14.1, 2.5), (x, 15.45, 4.4), .3, .34, 'wood', (.62, .52, .45))
        t.beam((-4.55, 16.95, 4.5), (4.55, 16.95, 4.5), .14, .12, col=(.7, .6, .52), seg=8); [t.lathe([(.05, 0), (.07, .1), (.035, .3), (.06, .55), (.035, .8), (.05, .98)], -4.4 + i * .55, 15.94, 4.5, 'wood', (.7, .58, .5), 8) for i in range(17)]
        # a pointed window low, a door, and the clock face
        for y in (6.2, 10.6):
            for a in (-1, 1): t.block(a * .62, y, 2.72, .26, 1.9, .3, 'rock', R())
            t.block(0, y - 1.0, 2.76, 1.6, .2, .42, 'rock', R()); [t.block(math.sin(q) * .6, y + .95 + math.cos(q) * .6, 2.72, .3, .3, .3, 'rock', R(), rz=-q) for q in np.linspace(-1.3, 1.3, 6)]; t.block(0, y, 2.62, 1.05, 2.3, .1, 'wood', (.16, .14, .16)); [t.beam((q, y - .9, 2.7), (q, y + 1.3, 2.7), .035, .035, 'iron', (.1, .09, .1)) for q in (-.28, 0, .28)]
        t.block(0, 18.4, 2.75, 5.7, 5.0, .22, 'mud', (1.05, .95, .86)); [t.beam((x, 15.95, 2.9), (x, 21, 2.9), .3, .3, col=(.5, .4, .35), seg=7) for x in (-2.75, 2.75)]; [t.beam((-2.9, y, 2.92), (2.9, y, 2.92), .24, .26, col=(.5, .4, .35), seg=7) for y in (16.1, 20.85)]
        c = Build.inside(t, 0, 18.4, 2.88); P = [(0, 0, .06)] + [(math.sin(a) * 2.02, math.cos(a) * 2.02, .06) for a in np.linspace(0, 2 * pi, 49)]; c.put(P, [(p[0] * .3, p[1] * .3) for p in P], [[0, i + 1, i][::-1] for i in range(1, 49)], 'dial', np.array([[.62, .5, .32]] + [np.array([.5, .38, .22]) * (.9 + .2 * nz(p, 3)) for p in P[1:]]))
        for r, wd, m, cc in ((2.12, .16, 'wood', (.42, .3, .24)), (1.42, .02, 'iron', (.1, .08, .07))): [c.beam((math.sin(a) * r, math.cos(a) * r, .08), (math.sin(a + .1366) * r, math.cos(a + .1366) * r, .08), wd, .14 if wd > .1 else .02, m, cc, 1, 0, up=(0, 0, 1)) for a in np.linspace(0, 2 * pi, 47)[:-1]]
        ROM = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
        for i, num in enumerate(ROM):   # Roman numerals from little bars
            a = i * pi / 6; g = np.array([math.sin(a) * 1.7, math.cos(a) * 1.7]); r = np.array([math.cos(a), -math.sin(a)]); o = np.array([math.sin(a), math.cos(a)]); wds = {'I': .075, 'V': .17, 'X': .17}; q = -sum(wds[ch] for ch in num) / 2
            for ch in num:
                w = wds[ch]; m = q + w / 2; q += w; L = {'I': [(0, 0)], 'V': [(-.055, 0), (.055, 0)], 'X': [(-.055, .055), (.055, -.055)]}[ch]
                for u0, u1 in L: p0, p1 = g + r * (m + u0) + o * .16, g + r * (m + u1) - o * .16; c.beam((*p0, .075), (*p1, .075), .035, .02, 'iron', (.07, .05, .05), 1, 0, up=(0, 0, 1))
    for i in range(16):   # shingled roof
        y, r = 21.0 + i * .42, 3.75 * (1 - i / 16.6) ** 1.12 + .06
        for k in range(4):
            t = b.inside(0, 0, 0, k * pi / 2); n = max(1, int(r * 2 / .42)); [t.block(-r + (j + .5) * 2 * r / n, y + .2, r - .12, 2 * r / n - .02, .62, .06, 'wood', np.array([.46, .40, .44]) * U(.75, 1.2), rx=-.48) for j in range(n)]
    b.lathe([(3.4, 21.0), (.1, 27.6), (0, 27.6)], 0, 0, 0, 'wood', (.2, .17, .19), 4); b.lathe([(.05, 27.4), (.2, 27.7), (.05, 27.9), (.13, 28.1), (.02, 28.4), (.015, 29.6), (0, 29.6)], 0, 0, 0, 'brass', (.7, .5, .2), 10); b.block(0, 21, 0, 6.6, .25, 6.6, 'wood', (.45, .37, .33))
    b.solid(0, .1, 0, 7, 1.6, 7); b.solid(0, 8, 0, 5.4, 15.5, 5.4); b.solid(0, 15.7, 0, 9.4, .5, 9.4); b.solid(0, 19, 0, 5.8, 6, 5.8); b.at(0, .3, 0).door(0, 3.5, 1.3, 2.2, .02); b.at(); b.block(0, 1.5, 3.3, 1.3, 2.3, .1, 'wood', (.4, .3, .25)); b.block(0, .0, 4.1, 2, .5, 1.1, 'rock'); b.solid(0, 0, 4.1, 2, .5, 1.1); b.lantern(1.15, 2.2, 3.75, 'cold', .1); b.beam((1.15, 2.6, 3.4), (1.15, 2.6, 3.8), .05, .05)
def fountain(b):
    n = 26; T = np.array([1.05, 1, .97])
    for i in range(n):
        a = i / n * 2 * pi; t = b.inside(math.sin(a) * 3.4, 0, math.cos(a) * 3.4, a); t.block(0, .22, 0, .83, .62, .5, 'rock', T * U(.7, 1.05), rough=.035); t.block(0, .60, .0, .84, .17, .68, 'rock', T * U(.95, 1.2), rough=.022); t.solid(0, .3, 0, .86, .76, .6)
        if i % 2: t.block(0, .3, .27, .34, .34, .08, 'rock', T * .85); t.lathe([(0, .05), (.07, .03), (.10, 0)], 0, .3, .31, 'rock', T, 8) if False else None
    for i in range(34): a = i / 34 * 2 * pi; b.inside(math.sin(a) * 4.05, 0, math.cos(a) * 4.05, a).block(0, .02, 0, .74, .2, .72, 'cobble' if i % 3 == 0 else 'rock', T * U(.6, .95), rough=.03)
    b.lathe([(3.2, .06), (0, .06)], mat='cobble', col=(.35, .4, .42), n=30); b.lathe([(3.15, .40), (0, .40)], mat='water', col=(1, 1, 1), n=40)
    b.lathe([(.95, 0), (.95, .3), (.8, .42), (.62, .5), (.5, .62), (.44, .8), (.40, 1.0), (.42, 1.2), (.5, 1.3), (.52, 1.36), (.40, 1.42), (.5, 1.5)], mat='rock', col=T, n=48, flute=.10, k=16)
    b.lathe([(.4, 1.45), (.8, 1.55), (1.12, 1.72), (1.28, 1.92), (1.36, 1.96), (1.34, 2.04), (1.22, 2.02), (1.1, 1.9), (.5, 1.82), (0, 1.8)], mat='rock', col=T * 1.05, n=56, flute=.07, k=14); b.lathe([(1.15, 1.94), (0, 1.94)], mat='water', n=24)
    b.solid(0, .8, 0, .9, 1.6, .9); b.solid(0, 1.75, 0, 1.9, .4, 1.9)
def pool(b):    # the floating one; y = 0 is the surface you stand on
    T = np.array([1.05, 1, .97]); b.lathe([(0, -1.5), (.16, -1.45), (.3, -1.25), (.5, -1.15), (1.0, -.95), (1.8, -.66), (2.4, -.3), (2.62, -.1), (2.78, -.02), (2.8, .1), (2.66, .13), (2.5, .1), (2.42, -.06)], mat='rock', col=T, n=72, flute=.05, k=18); b.lathe([(2.45, -.02), (0, -.02)], mat='water', n=40)
    for i in range(18): a = i / 18 * 2 * pi; b.inside(math.sin(a) * 2.7, .0, math.cos(a) * 2.7, a).lathe([(0, -.14), (.09, -.1), (.12, 0), (.07, .1), (0, .13)], mat='rock', col=T * 1.1, n=10)
def bridge(b):
    n = 26; T = lambda: np.array([1, .95, .92]) * U(.7, 1.12); Y = lambda t: math.sin(t * pi) * 2.0 - .45
    for i in range(n):
        t = (i + .5) / n; x = -9 + t * 18; an = math.atan(math.cos(t * pi) * pi * 2 / 18)
        for j in range(6): b.block(x, Y(t) - .2, -1.9 + j * .76 + (.3 if i % 2 else 0) * .3, 18 / n * 1.0, .4 + U(-.02, .03), .75, 'rock', T(), rz=an, rough=.025)
        for z in (-2.2, 2.2): b.block(x, Y(t) + .22, z, 18 / n * .99, .55, .38, 'rock', T(), rz=an, rough=.03); b.block(x, Y(t) + .58, z, 18 / n * 1.02, .2, .54, 'rock', T() * 1.12, rz=an, rough=.02); b.block(x, Y(t) - .6, z * .98, 18 / n, .55, .4, 'rock', T() * .9, rz=an, rough=.03)
    for i in range(20): t = (i + .5) / 20; b.solid(-9 + t * 18, sin_(t) - .65, 0, 1.0, .4, 4.6, 0, 0, math.atan(math.cos(t * pi) * pi * 2 / 18)); [b.solid(-9 + t * 18, sin_(t) - .13, z, 1.0, .9, .35, 0, 0, math.atan(math.cos(t * pi) * pi * 2 / 18)) for z in (-2.2, 2.2)]
    for x in (-2.6, 2.6):
        for k in range(8): [b.block(x, -3.5 + k * .58, -1.65 + j * 1.1 + (k % 2) * .1, 1.2, .56, 1.08, 'rock', T(), rough=.04) for j in range(4)]
        b.solid(x, -1.4, 0, 1.1, 5, 4.2)
    for i in range(9): b.lantern(*(0, 0, 0)) if False else None
def sin_(t): return math.sin(t * pi) * 2.0
def tree(b, seed, h=4.2, dry=False, weep=False):
    global rng, U; rng = np.random.default_rng(seed); U = rng.uniform; tips = []
    def grow(p, d, L, r, k):
        pts, q, dd = [p], p, d
        for i in range(5): dd = dd + U(-.17, .17, 3) + np.array([0, .05 if not weep else -.02 * k, 0]); dd /= np.linalg.norm(dd); q = q + dd * L / 5; pts.append(q)
        b.tube(pts, np.linspace(r * (1.0), r * .62, 6) if k else [r * 1.7, r * 1.15, r, r * .92, r * .85, r * .75], 'bark', (1, 1, 1), 10 if k < 2 else 6)
        if k >= 2: tips.extend(pts[2:])
        if k < 3:
            for i in range(4 if k == 0 else 3): a = U(0, 6.28); s = pts[-1] if i < 2 else pts[3 + i % 2]; n = dd * U(.4, .75) + np.array([math.cos(a), U(.0, .45), math.sin(a)]) * U(.6, .95); grow(s, n / np.linalg.norm(n), L * U(.6, .8), r * U(.5, .64), k + 1)
    grow(np.array([0, -.3, 0.]), np.array([U(-.1, .1), 1, U(-.1, .1)]), h * .56, .2 * h / 4, 0); c = np.mean(tips, 0)
    for a in np.linspace(0, 6.28, 7)[:-1]: b.tube([(math.sin(a) * .15, .35, math.cos(a) * .15), (math.sin(a) * .5, .05, math.cos(a) * .5), (math.sin(a + .2) * 1.0, -.15, math.cos(a + .2) * 1.0)], [.13, .09, .03], 'bark', n=7)
    pick = [tips[i] for i in rng.permutation(len(tips))[:300]]
    for p in pick:
        z = U(.55, .95); a = U(-1, 1, 3); u = np.cross(a, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(u, a / np.linalg.norm(a)); v = np.array([0, -1, 0]) * z * 2.3 + v * .2 if weep else v * z * 2; n = p - c + [0, .6, 0]; n /= np.linalg.norm(n); q = p + U(-.35, .35, 3); inner = np.clip(np.linalg.norm(p - c) / 2.4, .45, 1.05); b.card(q - v / 2 * (0 if weep else 1), u * z * (.6 if weep else 1), v, 'leaves_dry' if dry and U() < .8 else 'leaves', np.array([1, 1, 1]) * inner * U(.8, 1.15), nrm=n)
    b.solid(0, 1.5, 0, .45, 3.4, .45)
def bamboo(b):
    for i in range(17):
        x, z = rng.normal(0, .45), rng.normal(0, .35); H = U(4, 6.6); lx, lz = x * .35 + U(-.2, .2), z * .35 + U(-.2, .2); m = int(H / .38); r = U(.03, .05); prof = []; pt = []
        for k in range(m): t = k / m; pt += [(x + lx * t * t * 2, t * H - .1, z + lz * t * t * 2), (x + lx * t * t * 2, t * H + .3 - .1, z + lz * t * t * 2)]; prof += [r * 1.2 * (1 - t * .5), r * (1 - t * .5)]
        b.tube(pt, prof, 'bamboo', (.42, .46, .16), 7)
        for k in range(12): t = U(.35, 1); a = U(0, 6.28); p = np.array([x + lx * t * t * 2, t * H, z + lz * t * t * 2]); d = np.array([math.sin(a), -.25, math.cos(a)]); b.card(p, np.cross(d, [0, 1, 0]) * .28, d * .8, 'blades', (.8, 1.0, .6), nrm=(d[0] * .5, .8, d[2] * .5))
    b.solid(0, 1.5, 0, 1.1, 3.4, .9)
def fence(b, L=4.0):
    n = 3
    for i in range(n): x = -L / 2 + i * L / (n - 1) * .999; b.beam((x, -.4, 0), (x + U(-.03, .03), 1.12 + U(-.06, .06), 0), .15, .15, col=(.74, .72, .68), rough=.02)
    for y in (.42, .82): b.beam((-L / 2 - .12, y + U(-.04, .04), .09), (L / 2 + .12, y + U(-.05, .05), .09), .045, .15, col=(.78, .75, .70), rough=.02, seg=8)
    b.solid(0, .5, 0, L, 1.2, .2)
def garden(b, L=3.4, W=1.9):
    b.block(0, .02, 0, L, .22, W, 'dirt', (.55, .46, .42), rough=.05)
    for a in (-1, 1): b.beam((-L / 2, .1, a * W / 2), (L / 2, .1, a * W / 2), .07, .24, col=(.7, .62, .55), rough=.02); b.beam((a * L / 2, .1, -W / 2), (a * L / 2, .1, W / 2), .07, .24, col=(.7, .62, .55), rough=.02)
    for i in range(6):
        for j in range(4): x, z = -L / 2 + .35 + i * (L - .7) / 5 + U(-.08, .08), -W / 2 + .3 + j * (W - .6) / 3 + U(-.07, .07); b.tuft(x, .1, z, 'flowers' if j % 2 else 'leaves', U(.5, .78) if j % 2 else U(.36, .5), n=3)
    b.pot(L / 2 + .3, 0, W / 2 - .2, .2); b.solid(0, .05, 0, L, .3, W)
def stall(b, cloth):
    for x in (-1.45, 1.45):
        for z in (-.7, .7): b.beam((x, -.2, z), (x + U(-.03, .03), 2.35 + (.28 if z < 0 else 0), z), .085, .085, col=(.75, .64, .55), rough=.02)
    for i in range(5): b.beam((-1.6, .88, -.5 + i * .25), (1.6, .88 + U(-.01, .01), -.5 + i * .25), .24, .05, col=(.85, .74, .62))
    for i in range(3): b.beam((-1.5, .2 + i * .25, .62), (1.5, .2 + i * .25, .62), .04, .2, col=(.7, .6, .52), rough=.01)
    b.solid(0, .45, 0, 3.1, .95, 1.3); n, m = 26, 14; P, uv, C = [], [], []
    for j in range(m + 1):
        for i in range(n + 1): u, v = i / n, j / m; x = (u - .5) * 3.5; z = -1.0 + v * 2.2; sag = -.13 * math.sin(u * pi) * math.sin(v * pi) - .5 * max(0, v - .9) * 4 * (1 + .3 * math.sin(u * 30)); P.append((x, 2.66 - v * .32 + sag + .015 * nz((x * 3, z * 3, 1)), z)); uv.append((x * 2, z * 2)); C.append(np.array(cloth) * ((.62 if int(u * 9) % 2 else 1) * (.9 + .25 * nz((x, z, 5), 1.5))))
    s = [[j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1] for j in range(m) for i in range(n)]; b.put(P, uv, s, 'cloth_plain', np.clip(C, 0, 1))
    for k in range(4):   # baskets of fruit
        x = -1.12 + k * .75; b.lathe([(0, 0), (.2, 0), (.27, .1), (.29, .2), (.31, .22), (.27, .2), (0, .12)], x, .91, .05, 'thatch', (1.0, .85, .62), 18); cc = [(.55, .07, .05), (.62, .36, .05), (.28, .34, .07), (.40, .16, .25)][k]
        for i in range(15): a = i * 2.4; r = .035 * math.sqrt(i) * 1.55; b.lathe([(0, -.062), (.045, -.045), (.066, 0), (.05, .045), (.012, .056), (0, .05)], x + math.sin(a) * r, 1.17 - r * .28 + (.0 if i else .03), .05 + math.cos(a) * r, 'fruit', np.array(cc) * U(.75, 1.2), 9)
    b.lantern(0, 1.85, -.1, 'cold', .4); b.crate(1.0, 0, -1.2, .7, .5, .5, .2)
def lamppost(b):
    b.beam((0, -.4, 0), (0, 2.95, 0), .15, .15, col=(.66, .58, .52), seg=6, rough=.02, taper=.8); b.beam((-.1, 2.7, 0), (.62, 2.76, 0), .08, .09, col=(.62, .54, .48)); b.beam((.03, 2.3, 0), (.4, 2.7, 0), .06, .06, col=(.6, .52, .46)); b.lantern(.5, 2.22, 0, 'cold', .22); [b.block(math.sin(a) * .2, .02, math.cos(a) * .2, .2, .2, .18, 'rock', (.8, .76, .74), ry=a, rough=.04) for a in np.linspace(0, 6.28, 6)[:-1]]
def cart(b):
    O = (1.0, .72, .52); L0, L1, W = -2.3, 1.35, .74
    for i in range(6): x = -W + .125 + i * .25; b.beam((x, .82, L0), (x, .82, L1), .24, .05, col=O, seg=4, rough=.006)
    for z in (L0 + .1, -.5, L1 - .1): b.beam((-W - .08, .75, z), (W + .08, .75, z), .1, .1, col=(.7, .55, .45))
    for a in (-1, 1):
        for y in (.98, 1.20): b.beam((a * W, y, L0), (a * W, y, L1), .045, .2, col=O, seg=5, rough=.01)
        for z in (L0 + .06, -1.4, -.5, .4, L1 - .06): b.beam((a * (W + .04), .72, z), (a * (W + .04), 1.42, z), .06, .07, col=(.62, .6, .57), rough=.008)
        b.beam((a * (W + .04), 1.44, L0 - .08), (a * (W + .04), 1.44, L1 + .1), .08, .07, col=(.68, .66, .63), seg=5); b.beam((a * .46, .80, -.4), (a * .40, .95, 3.35), .085, .085, col=O, seg=7, taper=.8); b.beam((a * (W + .12), .62, -1.55), (a * (W + .12), .62, .2), .08, .08, col=(.6, .5, .42))
    b.beam((-.48, .95, 3.0), (.48, .95, 3.0), .07, .07, col=O); [b.beam((-W, y, L0), (W, y, L0), .045, .2, col=O, rough=.008) for y in (.98, 1.2)]; b.beam((-W - .28, .66, -.62), (W + .28, .66, -.62), .1, .1, col=(.5, .42, .36))
    for a in (-1, 1): [b.tube([(a * .46 + math.sin(q) * .06, .93 + math.cos(q) * .06, 1.2 + q * .012) for q in np.linspace(0, 25, 60)], [.011] * 60, 'cloth_plain', (.5, .4, .26), 5)]
def wheel(b):   # turns about x; radius 0.72
    n = 36; R = .66
    for i in range(n): a, c = i / n * 2 * pi, (i + 1.02) / n * 2 * pi; b.beam((0, math.sin(a) * R, math.cos(a) * R), (0, math.sin(c) * R, math.cos(c) * R), .09, .07, col=(.95, .62, .42), seg=1, rough=.003, up=(1, 0, 0)) if False else b.beam((0, math.sin(a) * R, math.cos(a) * R), (0, math.sin(c) * R, math.cos(c) * R), .085, .07, col=(.95, .62, .42), seg=1, rough=.002, up=(0, math.sin((a + c) / 2), math.cos((a + c) / 2))); b.beam((0, math.sin(a) * .705, math.cos(a) * .705), (0, math.sin(c) * .705, math.cos(c) * .705), .075, .016, 'iron', (.16, .13, .12), seg=1, rough=0, up=(0, math.sin((a + c) / 2), math.cos((a + c) / 2)))
    for i in range(12): a = i / 12 * 2 * pi; b.beam((0, math.sin(a) * .08, math.cos(a) * .08), (0, math.sin(a) * .64, math.cos(a) * .64), .05, .04, col=(.72, .70, .66), rough=.004, taper=.8, up=(1, 0, 0))
    k = len(b.P); b.lathe([(0, -.16), (.06, -.16), (.075, -.12), (.115, -.07), (.12, .07), (.075, .12), (.06, .16), (0, .16)], mat='wood', col=(.7, .64, .58), n=16); b.P[k:] = [np.array([p[1], p[0], p[2]]) for p in b.P[k:]]; b.F[-112:] = [q[::-1] for q in b.F[-112:]]
def one(kind):
    def f(b):
        if kind == 'pot': b.pot(0, 0, 0, .27)
        elif kind == 'plate': b.lathe([(0, .01), (.2, .01), (.3, .05), (.31, .06), (.29, .055), (0, .03)], mat='brass', col=(.75, .52, .24), n=24); [b.lathe([(0, 0), (.15, .002), (.165, .01), (.14, .02), (0, .022)], .02 * i, .035 + i * .02, .015 * i, 'mud', (1.6, 1.35, .95), 18, wob=.012) for i in range(4)]; b.lathe([(0, 0), (.05, 0), (.075, .05), (.06, .05), (0, .035)], .19, .04, .12, 'brass', (.75, .52, .24), 12)
        elif kind == 'basket': b.lathe([(0, 0), (.24, 0), (.33, .14), (.36, .28), (.38, .3), (.33, .28), (0, .2)], mat='thatch', col=(1, .85, .62), n=22); [b.lathe([(0, -.08), (.07, -.05), (.09, 0), (.06, .06), (0, .07)], math.sin(i * 2.4) * .055 * i ** .6, .33 - i * .006, math.cos(i * 2.4) * .055 * i ** .6, 'fruit', np.array([(.55, .07, .05), (.62, .36, .05), (.25, .33, .07)][i % 3]) * U(.8, 1.1), 10) for i in range(13)]
        elif kind == 'crate': b.crate(0, 0, 0, .75, .55, .55); b.box.clear()
        elif kind == 'barrel': b.barrel(0, 0, 0)
        elif kind == 'lantern': b.lantern(0, -.38, 0, 'warm', .06)
        elif kind == 'tuft': b.tuft(0, 0, 0, size=.55)
        elif kind == 'flowers': b.tuft(0, 0, 0, 'flowers', .7)
        elif kind == 'bush': [b.card((U(-.45, .45), U(-.05, .35), U(-.45, .45)), [math.cos(a) * .45, 0, math.sin(a) * .45], [U(-.2, .2), .75, U(-.2, .2)], 'leaves', np.array([1, 1, 1]) * U(.6, 1.05), nrm=(math.sin(a) * .5, .8, math.cos(a) * .5)) for a in U(0, 6.28, 14)]
        elif kind == 'stone': b.lathe([(0, 0), (.15, .0), (.17, .06), (.11, .13), (0, .15)], mat='rock', col=(.9, .82, .76), n=9, wob=.07)
        elif kind == 'shutdoor': b.door(0, 0, 1.1, 2.1, .02)
        elif kind == 'whip': b.beam((0, 0, 0), (0, 0, 1.25), .028, .028, col=(.5, .38, .3), rough=.012, taper=.6); b.tube([(0, 0, 1.25), (0, .06, 1.6), (0, .02, 2.0), (0, -.12, 2.35)], [.009, .007, .005, .003], 'leather', (.12, .07, .04), 5)
        elif kind == 'oven': b.lathe([(1.25, -.2), (1.25, .5), (1.12, .95), (.8, 1.3), (.35, 1.47), (0, 1.5)], mat='mud', col=(.95, .85, .78), n=30, wob=.05); b.lathe([(0, 0), (.3, .02), (.38, .3), (.2, .5), (0, .52)], 0, .35, 1.02, 'ember', (1, .3, .05), 12); [b.block(math.sin(q) * .5, .45 + math.cos(q) * .42, 1.13, .2, .2, .34, 'rock', (.6, .55, .52), rz=-q) for q in np.linspace(-1.7, 1.7, 9)]; b.solid(0, .6, 0, 2.1, 1.6, 2.1); b.lamp(0, .7, 1.6, 'fire')
        elif kind == 'arch':
            T = np.array([1, .95, .92])
            for a in (-1, 1): [b.block(a * 1.05, .22 + i * .45, 0, .52 + U(-.03, .03), .44, .62, 'rock', T * U(.72, 1.1), rough=.035) for i in range(5)]; b.solid(a * 1.05, 1.1, 0, .5, 2.3, .6)
            [b.block(math.cos(q) * 1.05, 2.25 + math.sin(q) * 1.05, 0, .54, .40, .62, 'rock', T * U(.72, 1.12), rz=q, rough=.03) for q in np.linspace(.17, pi - .17, 9)]; [b.tuft(a * 1.35, -.05, U(-.3, .3), size=.6) for a in (-1, 1, -1, 1)]
    return f
JOBS = {'house_a': lambda b: house(b, 6.6, 5.4, 0), 'house_b': lambda b: house(b, 6.2, 5.2, 1), 'house_c': lambda b: house(b, 7.4, 5.8, 2), 'bar': bar, 'cowroof': cowroof, 'tower': tower, 'fountain': fountain, 'pool': pool, 'bridge': bridge,
 'tree_a': lambda b: tree(b, 4), 'tree_b': lambda b: tree(b, 9, 4.8, True), 'tree_c': lambda b: tree(b, 21, 5.0, False, True), 'bamboo': bamboo, 'fence': fence, 'garden': garden, 'stall_a': lambda b: stall(b, (.42, .07, .05)), 'stall_b': lambda b: stall(b, (.40, .24, .07)), 'lamppost': lamppost, 'cart': cart, 'wheel': wheel,
 **{k: one(k) for k in ('pot', 'plate', 'basket', 'crate', 'barrel', 'tuft', 'flowers', 'bush', 'stone', 'whip', 'oven', 'arch', 'shutdoor', 'lantern')}}
def export(name):
    global rng, U; rng = np.random.default_rng(abs(hash_(name))); U = rng.uniform; b = Build(); JOBS[name](b); bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new(name); P = np.array(b.P); me.from_pydata(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).tolist(), [], b.F); mats = sorted(set(b.M)); [me.materials.append(bpy.data.materials.new(m)) for m in mats]; me.polygons.foreach_set('material_index', [mats.index(m) for m in b.M]); me.polygons.foreach_set('use_smooth', [True] * len(b.F))
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); uv = np.array(b.UV, float)[lv]; uv[:, 1] = 1 - uv[:, 1]; me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel()); C = np.clip(np.array(b.C) * .5, 0, 1); me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1))], 1).ravel().astype(np.float32)); me.update()
    if any(n is not None for n in b.N): vn = np.empty(len(P) * 3); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3); [vn.__setitem__(i, (n[0], -n[2], n[1])) for i, n in enumerate(b.N) if n is not None]; me.normals_split_custom_set_from_vertices(vn.tolist())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_tangents=False); print('BUILT', name, len(P)); return {'boxes': b.box, 'lights': b.light}
def hash_(s): return sum(ord(c) * (i + 3) for i, c in enumerate(s))
if __name__ == '__main__':
    part = sys.argv[1:] or list(JOBS); r = {n: export(n) for n in part}; json.dump(r, open(f'{OUT}/_part_{part[0]}.json', 'w'))
