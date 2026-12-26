"""make_humans.py - builds the villagers. Run with Blender's Python module:
    MH=<path to makehuman/makehuman/data> python tools/make_humans.py [name ...]
The bodies come from MakeHuman's CC0 (free for any use) base mesh and shape targets.
Clothes are draped with Blender's cloth simulation. Units: metres, Y up, facing +Z."""
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector, noise
from scipy.spatial import cKDTree
MH = os.environ['MH']; OUT = os.path.join(os.path.dirname(__file__), '..', 'models')
rng = np.random.default_rng(5)

# ---------------------------------------------------------------- read the base mesh
V0, groups, cur = [], {}, None
for l in open(f'{MH}/3dobjs/base.obj'):
    p = l.split()
    if not p: continue
    if p[0] == 'v': V0.append([float(x) for x in p[1:4]])
    elif p[0] == 'g': cur = p[1]
    elif p[0] == 'f': groups.setdefault(cur, []).append([int(x.split('/')[0]) - 1 for x in p[1:]])
V0 = np.array(V0)
rig = json.load(open(f'{MH}/rigs/default.mhskel')); W = json.load(open(f'{MH}/rigs/default_weights.mhw'))['weights']
def target(path):
    d = np.zeros_like(V0)
    for l in open(f'{MH}/targets/{path}.target'):
        if l[0] != '#' and l.strip():
            i, x, y, z = l.split(); d[int(i)] = [float(x), float(y), float(z)]
    return d

# ---------------------------------------------------------------- the simplified skeleton
KEEP = {'root': None, 'spine05': 'root', 'spine03': 'spine05', 'spine01': 'spine03', 'neck01': 'spine01', 'head': 'neck01', 'jaw': 'head'}
for s in 'LR':
    KEEP |= {f'eye.{s}': 'head', f'orbicularis03.{s}': 'head', f'clavicle.{s}': 'spine01', f'upperarm01.{s}': f'clavicle.{s}', f'lowerarm01.{s}': f'upperarm01.{s}',
             f'wrist.{s}': f'lowerarm01.{s}', f'finger3-1.{s}': f'wrist.{s}', f'finger3-2.{s}': f'finger3-1.{s}', f'finger1-2.{s}': f'wrist.{s}',
             f'upperleg01.{s}': 'root', f'lowerleg01.{s}': f'upperleg01.{s}', f'foot.{s}': f'lowerleg01.{s}', f'toe2-1.{s}': f'foot.{s}'}
def home(b):  # which simplified bone does this detailed bone belong to?
    s = b[-1]
    if b.startswith('finger') and b[6] != '1': return ('finger3-1.' if b[8] == '1' else 'finger3-2.') + s
    if b.startswith('finger1'): return ('finger1-2.' if b[8] != '1' else 'wrist.') + s
    if b.startswith('toe'): return 'toe2-1.' + s
    while b not in KEEP: b = rig['bones'][b]['parent']
    return b
BONES = list(KEEP); BW = np.zeros((len(V0), len(BONES)))
for b, lst in W.items():
    j = BONES.index(home(b))
    for i, w in lst: BW[i, j] += w
BW[BW.sum(1) == 0, 0] = 1; BW /= BW.sum(1, keepdims=True)

# ---------------------------------------------------------------- Blender helpers
to_b = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)      # our Y-up <-> Blender Z-up
from_b = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
def new_obj(name, v, f):
    m = bpy.data.meshes.new(name); m.from_pydata(to_b(np.asarray(v)).tolist(), [], [list(map(int, q)) for q in f]); m.update()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o
def read(o):
    d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); m = e.to_mesh()
    v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); f = [list(p.vertices) for p in m.polygons]; e.to_mesh_clear()
    return from_b(v.reshape(-1, 3)), f
def active(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply_mod(o, kind, **k):
    m = o.modifiers.new('m', kind)
    for a, b in k.items(): setattr(m, a, b)
    active(o); bpy.ops.object.modifier_apply(modifier=m.name)
def used(v, f):   # drop unused points
    ids = np.unique(np.concatenate([np.asarray(q) for q in f])); r = -np.ones(len(v), int); r[ids] = np.arange(len(ids)); return v[ids], [[r[i] for i in q] for q in f], ids
def normals(v, f):
    n = np.zeros_like(v)
    for q in f:
        a = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]); n[q] += a
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def hull_ring(pts, n, grow):   # a smooth loop round a slice of the body
    c = (pts.min(0) + pts.max(0)) / 2; a = np.linspace(0, 2 * np.pi, n, endpoint=False); d = np.stack([np.sin(a), np.cos(a)], 1)
    r = ((pts - c) @ d.T).max(0); r = (r + np.roll(r, 1) + np.roll(r, -1)) / 3
    return c + d * (r + grow)[:, None]
def loft(rings, cap=True):
    n = len(rings[0]); v = np.concatenate(rings); f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(rings) - 1) for j in range(n)]
    if cap: f += [list(range(n))[::-1], [(len(rings) - 1) * n + j for j in range(n)]]
    return v, f

def garment(name, pieces, cut, body, voxel=.016, frames=34, pin=None, shrink=-.03, smooth=3):
    """Melt rough pieces together, open the holes, then let physics drape the cloth."""
    allv, allf, k = [], [], 0
    for v, f in pieces: allv.append(v); allf += [[i + k for i in q] for q in f]; k += len(v)
    o = new_obj(name, np.concatenate(allv), allf)
    apply_mod(o, 'REMESH', mode='VOXEL', voxel_size=voxel); apply_mod(o, 'SMOOTH', factor=.5, iterations=smooth)
    v, f = read(o); bpy.data.objects.remove(o)
    keep = [q for q in f if not cut(v[q].mean(0))]; v, f, _ = used(v, keep)
    o = new_obj(name, v, f)
    # keep only the biggest connected sheet (this throws away the hidden inside)
    bm = bmesh.new(); bm.from_mesh(o.data); left = set(bm.verts); parts = []
    while left:
        st = [left.pop()]; isl = {st[0]}
        while st:
            for e in st.pop().link_edges:
                for w in e.verts:
                    if w in left: left.discard(w); isl.add(w); st.append(w)
        parts.append(isl)
    parts.sort(key=len); [bmesh.ops.delete(bm, geom=list(p), context='VERTS') for p in parts[:-1]]; bm.to_mesh(o.data); bm.free()
    v, f = read(o); hem_edges = {}
    for q in f:
        for a, b in zip(q, q[1:] + q[:1]): k = (min(a, b), max(a, b)); hem_edges[k] = hem_edges.get(k, 0) + 1
    nb = {}
    for (a, b), n in hem_edges.items():
        if n == 1: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    ring = [i for i in nb if len(nb[i]) == 2]
    for _ in range(14): v[ring] = v[ring] * .5 + .25 * (v[[nb[i][0] for i in ring]] + v[[nb[i][1] for i in ring]])
    bpy.data.objects.remove(o); o = new_obj(name, v, f)
    if frames:
        g = o.vertex_groups.new(name='pin'); v, f = read(o)
        for i, p in enumerate(v):
            w = pin(p) if pin else 0
            if w > 0: g.add([i], float(w), 'REPLACE')
        c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 7; s.mass = .25; s.tension_stiffness = s.compression_stiffness = 12; s.shear_stiffness = 4; s.bending_stiffness = .35; s.shrink_min = shrink; s.air_damping = 2
        s.vertex_group_mass = 'pin'; c.collision_settings.distance_min = .006; c.collision_settings.collision_quality = 3
        sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; c.point_cache.frame_end = frames
        for fr in range(1, frames + 1): sc.frame_set(fr)
        v, f = read(o); bpy.data.objects.remove(o); bpy.context.scene.frame_set(1); o = new_obj(name, v, f)
    apply_mod(o, 'SMOOTH', factor=.4, iterations=1); v, f = read(o); bpy.data.objects.remove(o)
    return v, f

# ---------------------------------------------------------------- hair: many thin tapered strands
def strands(roots, dirs, nrm, length, width, sag=.0, seg=3):
    v, f = [], []
    for p, d, n in zip(roots, dirs, nrm):
        d = d / np.linalg.norm(d); s = np.cross(d, n); s /= np.linalg.norm(s) + 1e-9; L = length * rng.uniform(.7, 1.25); k = len(v)
        for i in range(seg + 1):
            t = i / seg; c = p + d * L * t + n * (.0016 + L * .10 * math.sin(t * 2.4)) + np.array([0, -sag * L * t * t, 0]); w = width * (1 - t) ** .6 + 1e-5
            v += [c - s * w, c + n * w * 1.1, c + s * w]
        for i in range(seg):
            a, b = k + i * 3, k + i * 3 + 3; f += [[a, a + 1, b + 1, b], [a + 1, a + 2, b + 2, b + 1]]
    return np.array(v), f
def cast(tree_obj, x, y):   # shoot a ray at the face from the front
    hit, loc, n, _ = tree_obj.ray_cast(Vector((x, -1, y)), Vector((0, 1, 0)))
    return (np.array([loc[0], loc[2], -loc[1]]), np.array([n[0], n[2], -n[1]])) if hit else None

PEOPLE = {
    # sex, age (0 young .. 1 old), muscle/weight, face changes, outfit
    'traveller': dict(sex='male', old=.06, build='averagemuscle-averageweight', face={'nose/nose-hump-incr': .3, 'chin/chin-prominent-incr': .3}, wear='kurta', turban='small', moustache=.35, skin=(.50, .30, .19), hair=(.035, .025, .02)),
    'farmer': dict(sex='male', old=.42, build='averagemuscle-minweight', face={'nose/nose-hump-incr': .6, 'cheek/{s}-cheek-bones-incr': .6, 'cheek/{s}-cheek-volume-decr': .6}, wear='kurta_dhoti', turban='big', moustache=1.0, stubble=1, skin=(.37, .205, .125), hair=(.30, .28, .26)),
    'elder': dict(sex='male', old=.85, build='minmuscle-averageweight', face={'nose/nose-hump-incr': .4, 'eyes/{s}-eye-bag-incr': .5}, wear='kurta_dhoti', turban='big', moustache=.9, beard=1, skin=(.42, .25, .155), hair=(.72, .69, .64)),
    'innkeeper': dict(sex='male', old=.3, build='averagemuscle-maxweight', face={'cheek/{s}-cheek-volume-incr': .7, 'chin/chin-width-incr': .5}, wear='kurta_dhoti', turban='small', moustache=1.3, skin=(.44, .26, .16), hair=(.03, .022, .02)),
    'woman': dict(sex='female', old=.28, build='averagemuscle-averageweight', face={'cheek/{s}-cheek-bones-incr': .3}, wear='sari', skin=(.45, .265, .165), hair=(.03, .022, .02)),
}

def build(name):
    P = PEOPLE[name]; bpy.ops.wm.read_factory_settings(use_empty=True)
    v = V0.copy(); sx, bd = P['sex'], P['build']
    for age, a in (('young', 1 - P['old']), ('old', P['old'])):
        for race in ('african', 'asian', 'caucasian'): v += target(f'macrodetails/{race}-{sx}-{age}') * a * {'african': .22, 'asian': .2, 'caucasian': .58}[race]
        v += target(f'macrodetails/universal-{sx}-{age}-{bd}') * a
    for t, a in P['face'].items():
        for s in ('l', 'r') if '{s}' in t else ('',): v += target(t.replace('{s}', s)) * a
    v /= 10.0; body_f = groups['body']; ids = np.unique(np.concatenate(body_f)); v[:, 1] -= v[ids, 1].min()
    k = 1.68 / v[ids, 1].max() if sx == 'male' else 1.57 / v[ids, 1].max(); v *= k
    J = {b: v[rig['joints'][rig['bones'][b]['head']]].mean(0) for b in BONES}; T = {b: v[rig['joints'][rig['bones'][b]['tail']]].mean(0) for b in BONES}
    N = normals(v, body_f); main = BW.argmax(1); nm = np.array(BONES)[main]
    parts = []   # (material, points, faces, weights, colours)

    # -- the body as something cloth can lie on
    bo = new_obj('body', *used(v, body_f)[:2]); bo.modifiers.new('c', 'COLLISION'); bo.collision.thickness_outer = .006; bo.collision.cloth_friction = 12
    face_cast = new_obj('cast', *used(v, body_f)[:2]); bpy.context.view_layer.update()

    # -- skin colour, painted point by point
    skin = np.array(P['skin']) * .66; C = np.tile(skin, (len(v), 1)); hd = J['head']; eyes = [J['eye.L'], J['eye.R']]
    tip = v[ids][np.argmax(np.where((np.abs(v[ids, 0]) < .01) & (v[ids, 1] > hd[1] - .05), v[ids, 2], -9))]
    mouth = np.array([0, 0, 0.]); lip = [i for i in ids if abs(v[i, 0]) < .004 and tip[1] - .055 < v[i, 1] < tip[1] - .012]
    ml = v[lip]; zz = ml[np.argsort(-ml[:, 1])]; mouth[1] = J['jaw'][1]*0 + (tip[1] - .036 * (v[ids, 1].max() - J['neck01'][1]) / .27); mouth[2] = tip[2] - .02
    def tint(mask, col, a): m = np.clip(mask, 0, 1)[:, None] * a; C[:] = C * (1 - m) + C * np.array(col) * m
    blob = lambda c, r: np.exp(-(((v - c) / np.array(r)) ** 2).sum(1))
    neck0 = J['neck01'][1]
    front = np.clip(N[:, 2] * 2, 0, 1)
    tint(blob(mouth, (.024, .0085, .03)) * 1.5 * front, (1.02, .52, .52), .85)                       # lips
    tint(blob(tip, (.018, .02, .03)), (1.15, .85, .8), .6)
    for e in eyes: tint(blob(e, (.026, .019, .04)) * 1.2, (.62, .55, .56), .75); tint(blob(e + [np.sign(e[0]) * .012, -.035, .01], (.022, .018, .04)), (1.15, .84, .78), .6)
    if P.get('stubble') or P.get('beard'): tint(blob(mouth + [0, -.03, -.03], (.065, .042, .07)), (.55, .55, .6), .55)
    for i, (x, y, z) in enumerate(v): C[i] *= .86 + .28 * noise.noise(Vector((x * 26, y * 26, z * 26))) * .5 + .14 + .06 * noise.noise(Vector((x * 90, y * 90, z * 90)))
    if sx == 'female':   # hair combed back from a middle parting
        line = eyes[0][1] + .062 - np.clip((v[:, 2] - eyes[0][2] + .03) * -.9, 0, .2) + .25 * np.abs(v[:, 0]) * (v[:, 2] > eyes[0][2] - .02); m = np.clip((v[:, 1] - line) / .008, 0, 1) * (v[:, 1] > neck0 + .04) * np.clip(np.abs(v[:, 0]) / .003, .35, 1)
        C[:] = C * (1 - .9 * m[:, None]) + np.array(P['hair']) * .7 * m[:, None]
    if sx == 'male':   # short hair showing under the turban
        ear = eyes[0][1]; m = np.clip((v[:, 1] - ear + .055 - np.clip((v[:, 2] - J['head'][2] - .0) * 1.1, -.06, .2)) / .02, 0, 1) * (v[:, 1] > neck0 + .05) * (np.abs(v[:, 0]) < .088) * (v[:, 2] < eyes[0][2] - .035)
        C[:] = C * (1 - .85 * m[:, None]) + np.array(P['hair']) * .85 * m[:, None]
    fing = np.isin(nm, ['finger3-2.L', 'finger3-2.R', 'toe2-1.L', 'toe2-1.R']); C[fing] *= [.92, .82, .8]; feet = v[:, 1] < .05; C[feet] *= .72

    # -- clothes
    tights = groups['helper-tights']; hip = J['upperleg01.L'][1]; waist = J['spine05'][1] + .03; knee = J['lowerleg01.L'][1]; neck = J['neck01'][1]; ank = J['foot.L'][1]
    offs = lambda d: v + normals(v, tights) * d; TN = nm
    is_leg = np.char.startswith(TN, 'upperleg') | np.char.startswith(TN, 'lowerleg') | np.char.startswith(TN, 'foot') | np.char.startswith(TN, 'toe')
    # the clothes helper has no weights of its own: borrow from the nearest skin
    kt = cKDTree(v[ids]); tid = np.unique(np.concatenate(tights)); near = nm[ids][kt.query(v[tid])[1]]; tnm = np.full(len(v), '', dtype=object); tnm[tid] = near
    arm = lambda q: any('arm01' in tnm[i] or 'wrist' in tnm[i] or 'finger' in tnm[i] for i in q)
    bare = v[ids][~np.isin(np.char.partition(nm[ids].astype(str), '.')[:, 0], ['upperarm01', 'lowerarm01', 'wrist', 'finger3-1', 'finger3-2', 'finger1-2', 'clavicle'])]
    def slab(y, n, grow, pleat=0, k=17):
        q = bare[np.abs(bare[:, 1] - y) < .022][:, [0, 2]]; r = hull_ring(q, n, grow)
        if pleat: a = np.arange(n) / n * 2 * np.pi; c = r.mean(0); r = c + (r - c) * (1 + pleat * np.sin(a * k + np.sin(a * 3)))[:, None]
        return np.stack([r[:, 0], np.full(n, y), r[:, 1]], 1)
    def solid(rf):  # thicken the clothes helper; closed enough for the voxel melt
        o = new_obj('t', *used(v, rf)[:2]); apply_mod(o, 'SOLIDIFY', thickness=.021, offset=1.0); r = read(o); bpy.data.objects.remove(o); return r
    wr = {s: J[f'wrist.{s}'] for s in 'LR'}; el = {s: J[f'lowerarm01.{s}'] for s in 'LR'}
    def sleeve_cut(p, t):   # true past a point along the lower arm
        s = 'L' if p[0] > 0 else 'R'; d = wr[s] - el[s]; q = (p - el[s]) @ d / (d @ d); return abs(p[0]) > .16 and q > t and np.linalg.norm(p - el[s] - d * q) < .11
    def body_weights(p):
        kk = kt.query(p, k=6); w = 1 / (kk[0] + .004); return (BW[ids][kk[1]] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
    def skirt_weights(p, strength=.8):   # hanging cloth follows both thighs softly
        w = body_weights(p); g = lambda b: BONES.index(b); m = np.clip((hip + .04 - p[:, 1]) / .16, 0, 1); l = np.clip(p[:, 0] / .22 + .5, 0, 1); l = l * l * (3 - 2 * l); low = np.clip((knee + .1 - p[:, 1]) / .3, 0, 1) * .45
        s = np.zeros_like(w); st = strength; s[:, g('root')] = 1 - st
        s[:, g('upperleg01.L')] = st * l * (1 - low); s[:, g('upperleg01.R')] = st * (1 - l) * (1 - low); s[:, g('lowerleg01.L')] = st * l * low; s[:, g('lowerleg01.R')] = st * (1 - l) * low
        return w * (1 - m[:, None]) + s * m[:, None]
    def leg_weights(p):   # baggy trousers: soft at the hips, but below the thigh each leg follows its own shin
        k = np.clip((hip - .12 - p[:, 1]) / .14, 0, 1)[:, None]; return skirt_weights(p, .9) * (1 - k) + body_weights(p) * k
    def shade(p, f, col, seed=0):  # worn cloth: darker in folds, dusty at the hem
        n = normals(p, f); nb = np.zeros(len(p)); cnt = np.zeros(len(p))
        for q in f:
            c = p[q].mean(0)
            for i in q: nb[i] += (c - p[i]) @ n[i]; cnt[i] += 1
        cav = np.clip(1 - nb / np.maximum(cnt, 1) * 260, .55, 1.12); c = np.tile(np.array(col, float), (len(p), 1)) * cav[:, None]
        c *= np.array([.93 + .16 * noise.noise(Vector((*(q * 7),))) for q in p])[:, None]; d = np.clip((.62 - p[:, 1]) / .5, 0, 1)[:, None] * .35; return c * (1 - d) + np.array([.30, .20, .135]) * d
    hide = np.zeros(len(v), bool); wear = P['wear']; upper = [q for q in tights if np.mean([v[i, 1] for i in q]) > hip - .05]
    if wear.startswith('kurta'):
        hem = knee + (.0 if wear == 'kurta' else .12)
        low = [q for q in tights if np.mean([v[i, 1] for i in q]) < waist + .02 and not arm(q)]; lo = new_obj('l', *used(v, low)[:2]); apply_mod(lo, 'SOLIDIFY', thickness=.036 if 'dhoti' in wear else .028, offset=1.0); lp = [read(lo)]; bpy.data.objects.remove(lo)
        end = ank + .16 if 'dhoti' in wear else ank + .03
        if 'dhoti' in wear: lp.append(loft([slab(y, 48, .016, .03, 9) for y in np.linspace(knee + .07, waist, 9)]))
        dv, df = garment('legs', lp, lambda p: p[1] < end or p[1] > waist - .01, bo, pin=lambda p: 1 if p[1] > waist - .05 else 0, shrink=-.05)
        parts.append(('cloth_b', dv, df, leg_weights(dv) if 'dhoti' in wear else body_weights(dv), shade(dv, df, (1, 1, 1))))
        lg = new_obj('legs_solid', dv, df); lg.modifiers.new('c', 'COLLISION'); lg.collision.thickness_outer = .008
        rings = [slab(y, 56, .03 + (.055 if wear == 'kurta' else .095) * min(1, max(0, (waist - y) / (waist - hem)) * 1.8), .03 * max(0, (waist - y) / (waist - hem)), 11) for y in np.linspace(hem - .03, waist + .12, 16)]
        kv, kf = garment('kurta', [solid(upper), loft(rings)], lambda p: p[1] < hem or sleeve_cut(p, .86) or ((p[0] / .078) ** 2 + ((p[2] - J['neck01'][2] - .012) / .085) ** 2 < 1 and p[1] > neck - .075) or p[1] > neck + .02 or (abs(p[0]) < .013 and p[2] > J['neck01'][2] + .03 and p[1] > neck - .16), bo, pin=lambda p: 1 if p[1] > neck - .06 and abs(p[0]) < .12 else 0)
        parts.append(('cloth_a', kv, kf, skirt_weights(kv, .72), shade(kv, kf, (1, 1, 1))))
        sash = [slab(y, 60, g, 0) for y, g in ((waist - .035, .034), (waist - .03, .047), (waist, .053), (waist + .03, .047), (waist + .037, .034))]
        sv, sf = loft(sash, False); a = np.arctan2(sv[:, 0], sv[:, 2]); sv[:, 1] += .006 * np.sin(a * 3) + .003 * np.sin(a * 11); parts.append(('cloth_c', sv, sf, body_weights(sv), shade(sv, sf, (1, 1, 1))))
        hide = ((v[:, 1] < neck - .2) & (v[:, 1] > end + .07) & ~np.isin(np.char.partition(nm.astype(str), '.')[:, 0], ['wrist', 'finger3-1', 'finger3-2', 'finger1-2', 'lowerarm01']))
    else:   # sari: blouse, pleated skirt, and a shawl over head and shoulder
        rings = [slab(y, 84, .014 + .075 * ((waist - y) / waist) ** 1.0 if y < waist else .014, .05 * np.clip((waist - y) / .5, 0, 1), 17) for y in np.linspace(.0, waist + .06, 24)]
        kv, kf = garment('skirt', [loft(rings)], lambda p: p[1] < .035 or p[1] > waist + .04, bo, pin=lambda p: 1 if p[1] > waist else 0)
        parts.append(('cloth_a', kv, kf, skirt_weights(kv, .7), shade(kv, kf, (1, 1, 1))))
        bv, bf = garment('blouse', [solid(upper)], lambda p: p[1] < waist or (abs(p[0]) > .16 and (p - el['L' if p[0] > 0 else 'R'])[1] < .09) or (p[1] > neck - .03 and abs(p[0]) < .1), bo, voxel=.013, frames=0)
        parts.append(('cloth_c', bv, bf, body_weights(bv), shade(bv, bf, (1, 1, 1))))
        top = v[ids, 1].max(); hc = np.array([0, (hd[1] + top) / 2 + .025, hd[2] + .012]); sh = []
        for t in np.linspace(0, 1, 22):   # rings from the crown down over the shoulders to the elbows
            y = top + .028 - t * (top - neck + .24); r = .128 * math.sin(min(1, t * 3.4) * math.pi / 2) + np.clip((t - .42) / .3, 0, 1) * .15; a = np.linspace(0, 2 * np.pi, 64, endpoint=False)
            sh.append(np.stack([np.sin(a) * r * (1.0 if t < .42 else 1.0 + min(1, (t - .42) * 4) * .12), np.full(64, y), hc[2] - .012 + np.cos(a) * r * (1.05 if t < .42 else .72)], 1))
        def open_front(p): w = .068 if p[1] > neck + .02 else .068 + (neck + .02 - p[1]) * .35; return p[2] > hc[2] + .015 and abs(p[0] + (.0 if p[1] > neck else (neck - p[1]) * .3)) < w and p[1] < top - .012 or p[1] < neck - .2
        wv, wf = garment('shawl', [loft(sh)], open_front, bo, voxel=.015, pin=lambda p: 1 if p[1] > top - .02 else .0, frames=46, shrink=-.02)
        w = body_weights(wv); sp = BONES.index('spine01'); m = np.clip((neck + .06 - wv[:, 1]) / .1, 0, 1)[:, None]; tw = np.zeros_like(w); tw[:, sp] = 1; hw = np.zeros_like(w); hw[:, BONES.index('head')] = 1
        parts.append(('cloth_b', wv, wf, hw * (1 - m) + tw * m, shade(wv, wf, (1, 1, 1))))
        hide = (v[:, 1] < waist + .02) & (v[:, 1] > ank + .08) & ~np.isin(np.char.partition(nm.astype(str), '.')[:, 0], ['wrist', 'finger3-1', 'finger3-2', 'finger1-2', 'lowerarm01'])
    bf = [q for q in body_f if not all(hide[i] for i in q)]; x, y, i = used(v, bf); parts.append(('skin', x, y, BW[i], C[i]))

    # -- eyes: a ball with a painted iris, plus lashes from the helper
    for s in 'LR':
        g = np.unique(np.concatenate(groups[f'helper-{s.lower()}-eye'])); c = (v[g].min(0) + v[g].max(0)) / 2; r = np.linalg.norm(v[g] - c, axis=1).max() * .985
        rs = [0, .16, .3, .42, .46, .58, .8, 1.1, 1.5]; ev, ef, ec = [], [], []
        for ri, t in enumerate(rs):
            for j in range(24):
                a = j / 24 * 2 * math.pi; ev.append(c + r * np.array([math.sin(t) * math.sin(a), math.sin(t) * math.cos(a), math.cos(t) * (1.03 if t < .4 else 1)]))
                ec.append((.012, .009, .008) if t < .17 else (np.array([.13, .06, .025]) * (1 + .5 * math.sin(a * 7)) if t < .31 else ((.03, .02, .015) if t < .43 else (.62, .57, .52) if t < 1 else (.5, .33, .3))))
            if ri: ef += [[(ri - 1) * 24 + j, (ri - 1) * 24 + (j + 1) % 24, ri * 24 + (j + 1) % 24, ri * 24 + j] for j in range(24)]
        w = np.zeros((len(ev), len(BONES))); w[:, BONES.index(f'eye.{s}')] = 1; parts.append(('eye', np.array(ev), ef, w, np.array(ec, float)))
    headw = lambda n, b='head': np.eye(len(BONES))[BONES.index(b)][None].repeat(n, 0)
    # -- brows, moustache, beard
    hair_col = np.array(P['hair']) * .6; R, D, NN = [], [], []
    def add_hair(pts, dirs, L, w, sag=0, bone='head'):
        rr, dd, nn = [], [], []
        for (x, y), d in zip(pts, dirs):
            h = cast(face_cast, x, y)
            if h is not None: d = np.array(d, float); d -= h[1] * (d @ h[1]); rr.append(h[0]); dd.append(d); nn.append(h[1])
        if rr: a, b = strands(rr, dd, nn, L, w, sag); parts.append(('hair', a, b, headw(len(a), bone), np.tile(hair_col, (len(a), 1)) * rng.uniform(.7, 1.3, (len(a) // 12, 1)).repeat(12, 0)))
    for e in eyes:
        s = np.sign(e[0]); t = rng.uniform(0, 1, 150 if sx == 'male' else 80); th = .0065 if sx == 'male' else .0036
        add_hair([(e[0] + s * (-.021 + .046 * q), e[1] + .0185 + .006 * math.sin(q * 2.6) - .004 * q + rng.uniform(-th, th) * (1 - q * .65)) for q in t], [(s, .55 - q * .9, 0) for q in t], .0095, .0006)
    m = P.get('moustache', 0)
    if m:
        n = int(420 * min(m, 1.2)); t = rng.uniform(-1, 1, n); t = np.sign(t) * np.abs(t) ** .8; ym = (tip[1] + mouth[1]) / 2 - .006
        add_hair([(q * .029, ym - .0045 * abs(q) + rng.uniform(-.005, .005)) for q in t], [(np.sign(q) * (.35 + abs(q)), -.55 + abs(q) * .75 * min(m, 1.1), .1) for q in t], .013 + .013 * m, .0008, -.1 * m)
    if P.get('beard'):
        n = 1500; a = rng.uniform(-1, 1, n); b = rng.uniform(0, 1, n); add_hair([(q * .062, mouth[1] - .012 - .042 * h * (1 - .4 * q * q) + .055 * abs(q) ** 2.2) for q, h in zip(a, b)], [(q * .3, -1, .35) for q in a], .05, .0013, .3, 'jaw')
    # -- turban: long cloth wound round and round, each winding a fold
    if P.get('turban'):
        big = P['turban'] == 'big'; top = v[ids, 1].max(); H = v[(v[:, 1] > eyes[0][1] + .045)][:]; H = H[np.isin(np.arange(len(v))[(v[:, 1] > eyes[0][1] + .045)], ids)]
        cy = eyes[0][1] + .05; cz = (H[:, 2].min() + H[:, 2].max()) / 2; rx = np.abs(H[:, 0]).max() + .004; rz = (H[:, 2].max() - H[:, 2].min()) / 2 + .004; hh = top - cy; tv, tf = [], []
        def grid(pts, nu, nv, wrap_v): k = len(tv); tv.extend(pts); tf.extend([[k + i * nu + j, k + i * nu + (j + 1) % nu, k + (i + 1) % nv * nu + (j + 1) % nu, k + (i + 1) % nv * nu + j] for i in range(nv if wrap_v else nv - 1) for j in range(nu)])
        cap = []                       # the inner cap that the windings sit on
        for i in range(14):
            q = i / 13 * math.pi / 2
            for j in range(60): a = j / 60 * 2 * math.pi; cap.append([math.sin(a) * (rx + .012) * math.cos(q), cy - .015 + (hh + .02) * math.sin(q), cz + math.cos(a) * (rz + .012) * math.cos(q)])
        grid(cap, 60, 14, False)
        tr = np.random.default_rng(len(name) * 7 + 1); layers = 15 if big else 10
        for L in range(layers):        # every winding is a flattened, slightly twisted loop of cloth at its own angle
            u = L / (layers - 1); lean = tr.uniform(.10, .30) * (1 if L % 2 else -1); fwd = tr.uniform(-.16, .05); hgt = (.004 + (hh * 1.02) * u ** 1.1) ; shrink = math.cos(min(u * 1.12, 1.25)) ** .5 + .05; fat = (.021 if big else .0135) * tr.uniform(.8, 1.25); tall = fat * tr.uniform(1.25, 1.9); out = (.020 if big else .009) * math.sin(math.pi * min(1, u + .25)); ring = []; s0 = tr.uniform(0, 9)
            for i in range(14):
                q = i / 14 * 2 * math.pi
                for j in range(110):
                    a = j / 110 * 2 * math.pi; tw = q + .5 * math.sin(a + s0); swell = 1 + .28 * math.sin(a * 2 + s0) + .12 * noise.noise(Vector((math.sin(a) * 3, math.cos(a) * 3, L * 3.1))); ridge = 1 + .10 * math.sin(q * 7 + a * 2 + s0) + .05 * math.sin(q * 13 - a * 3)
                    rr = math.cos(tw) * fat * swell * ridge; yy = math.sin(tw) * tall * swell * ridge; R1 = shrink * rx + out + rr; R2 = shrink * rz + out + rr
                    ring.append([math.sin(a) * R1, cy + hgt + yy + math.sin(a) * R1 * lean + math.cos(a) * R2 * -fwd * .9, cz + math.cos(a) * R2])
            grid(ring, 110, 14, True)
        tv = np.array(tv); tf = [q[::-1] for q in tf]; parts.append(('cloth_c', tv, tf, headw(len(tv)), shade(tv, tf, (1, 1, 1))))

    # ---------------------------------------------------------------- join, rig, export
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    A, F, Wt, Cl, mat = [], [], [], [], []; k = 0; mats = []
    for m, p, f, w, c in parts:
        if m not in mats: mats.append(m)
        A.append(p); F += [[i + k for i in q] for q in f]; mat += [mats.index(m)] * len(f); Wt.append(w); Cl.append(c); k += len(p)
    o = new_obj(name, np.concatenate(A), F); me = o.data; Wt = np.concatenate(Wt); Cl = np.clip(np.concatenate(Cl), 0, 1)
    for m in mats: me.materials.append(bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index', mat); me.polygons.foreach_set('use_smooth', [True] * len(F))
    rest = np.concatenate(A); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)   # remember where each point was before moving, so textures stick to the body
    for nm_, a_, b_ in (('UVMap', rest[:, 0], 1 - rest[:, 1]), ('UV2', rest[:, 2], rest[:, 0] * 0)): me.uv_layers.new(name=nm_).data.foreach_set('uv', np.stack([a_[lv], b_[lv]], 1).ravel().astype(np.float32))
    ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.concatenate([Cl, np.ones((len(Cl), 1))], 1).ravel().astype(np.float32))
    for j, b in enumerate(BONES):
        g = o.vertex_groups.new(name=b.replace('.', '_'))
        for i in np.nonzero(Wt[:, j] > .02)[0]: g.add([int(i)], float(Wt[i, j]), 'REPLACE')
    ar = bpy.data.objects.new('Skeleton', bpy.data.armatures.new('Skeleton')); bpy.context.collection.objects.link(ar); active(ar); bpy.ops.object.mode_set(mode='EDIT'); eb = {}
    for b in BONES:
        e = ar.data.edit_bones.new(b.replace('.', '_')); e.head = to_b(J[b][None])[0]; e.tail = to_b(T[b][None])[0]
        if (e.tail - e.head).length < .01: e.tail = e.head + Vector((0, 0, .03))
        if KEEP[b]: e.parent = eb[KEEP[b]]
        eb[b] = e
    bpy.ops.object.mode_set(mode='OBJECT'); o.parent = ar; o.modifiers.new('a', 'ARMATURE').object = ar
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', export_yup=True, export_skins=True, export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_influence_nb=4)
    print('BUILT', name, len(me.vertices), 'points', {m: int(sum(np.array(mat) == i)) for i, m in enumerate(mats)}, 'mouth', mouth.round(3), 'tip', tip.round(3), 'eye', eyes[0].round(3))
if __name__ == '__main__':
    for n in sys.argv[1:] or PEOPLE: build(n)
