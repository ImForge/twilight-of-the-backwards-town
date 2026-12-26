"""make_animals.py - sculpts the horse, the humped bullock and the pigeon.
An animal is a list of "bones with flesh" (round cones). They melt together into one smooth
skin (a signed distance field), and each point of skin follows the bones it is closest to."""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector, noise
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
from make_humans import new_obj, read, apply_mod, active, to_b, strands, normals, OUT, rng

def field(P, a, b, ra, rb, sx=1.0):
    a, b = np.array(a, float), np.array(b, float); q = (P - a) * [1 / sx, 1, 1]; d = (b - a) * [1 / sx, 1, 1]; h = np.clip((q @ d) / max(d @ d, 1e-9), 0, 1)
    return (np.linalg.norm(q - h[..., None] * d, axis=-1) - (ra + (rb - ra) * h)) * min(1, sx ** .5)
# (bone, z1, y1, z2, y2, r1, r2, x, squash, melt). x > 0 means "make one on each side".
HORSE = [
 ('pelvis', -.45, 1.13, .02, 1.11, .295, .30, 0, .84, .06), ('pelvis', -.52, 1.24, -.70, 1.12, .25, .20, 0, .95, .07), ('spine', .02, 1.11, .35, 1.11, .30, .285, 0, .84, .06), ('spine', .02, .99, .28, 1.0, .25, .23, 0, .85, .06),
 ('chest', .28, 1.33, .06, 1.33, .12, .10, 0, .8, .08), ('chest', .36, 1.12, .52, 1.08, .27, .23, 0, .85, .06), ('chest', .56, 1.04, .62, 1.12, .15, .13, .07, 1, .06),
 ('neck1', .46, 1.24, .66, 1.46, .22, .155, 0, .66, .08), ('neck1', .40, 1.38, .64, 1.62, .10, .075, 0, .6, .07), ('neck2', .66, 1.46, .90, 1.76, .155, .098, 0, .66, .06), ('neck2', .64, 1.62, .88, 1.86, .075, .055, 0, .6, .06),
 ('head', .95, 1.84, 1.08, 1.80, .082, .08, 0, .9, .04), ('head', 1.03, 1.71, 1.06, 1.68, .10, .098, .028, .55, .035), ('head', 1.08, 1.80, 1.30, 1.44, .074, .054, 0, .92, .045), ('head', 1.06, 1.66, 1.25, 1.39, .062, .042, 0, .8, .04),
 ('head', 1.30, 1.42, 1.335, 1.36, .056, .05, 0, 1.05, .035), ('head', 1.355, 1.395, 1.36, 1.375, .024, .022, .034, 1, .02), ('jaw', 1.275, 1.335, 1.31, 1.315, .034, .028, 0, 1.2, .022), ('head', 1.125, 1.768, 1.10, 1.745, .026, .026, .070, 1, .03), ('head', 1.10, 1.66, 1.24, 1.47, .02, .014, .058, 1, .04),
 ('fleg1', .33, 1.22, .42, .93, .15, .112, .135, .62, .06), ('fleg2', .42, .92, .43, .56, .092, .05, .150, .92, .045), ('fleg2', .455, .84, .45, .66, .05, .032, .165, 1, .03), ('fleg2', .435, .54, .438, .50, .053, .048, .150, .95, .03),
 ('fleg3', .435, .49, .432, .20, .036, .033, .150, .9, .03), ('fleg3', .412, .44, .408, .20, .02, .02, .150, 1, .02), ('fleg3', .425, .175, .43, .165, .044, .044, .150, .95, .03), ('fhoof', .435, .15, .485, .08, .036, .038, .150, 1, .025), ('fhoof', .49, .07, .505, .012, .05, .062, .150, .92, .015),
 ('hleg1', -.52, 1.10, -.40, .86, .215, .125, .135, .62, .07), ('hleg1', -.70, 1.08, -.60, .84, .13, .09, .13, .6, .07), ('hleg2', -.42, .86, -.63, .62, .105, .056, .150, .75, .05), ('hleg2', -.56, .80, -.68, .63, .05, .024, .150, .7, .035), ('hleg2', -.665, .585, -.655, .53, .053, .05, .150, .8, .03),
 ('hleg3', -.655, .53, -.625, .20, .042, .036, .150, .85, .03), ('hleg3', -.688, .60, -.655, .20, .022, .02, .150, 1, .02), ('hleg3', -.625, .175, -.62, .165, .046, .046, .150, .95, .03), ('hhoof', -.615, .15, -.565, .08, .037, .039, .150, 1, .025), ('hhoof', -.56, .07, -.545, .012, .05, .062, .150, .92, .015),
 ('tail1', -.80, 1.24, -.90, 1.08, .045, .034, 0, 1, .04), ('tail2', -.90, 1.08, -.93, .90, .032, .02, 0, 1, .02),
 ('ear', .955, 1.905, .965, 1.985, .03, .027, .052, .55, .02), ('ear', .965, 1.985, .985, 2.055, .027, .004, .056, .5, .01)]
HORSE_CUT = [(1.392, 1.392, 1.375, 1.372, .013, .010, .040), (1.36, 1.332, 1.27, 1.358, .004, .003, .035), (.985, 1.94, .99, 2.03, .012, .002, .056)]
COW = [
 ('pelvis', -.50, 1.02, .0, .98, .285, .32, 0, .86, .06), ('pelvis', -.60, 1.16, -.74, 1.10, .15, .12, 0, 1.2, .08), ('pelvis', -.52, 1.20, -.56, 1.17, .07, .06, .17, 1, .07), ('spine', .0, .98, .34, .98, .32, .29, 0, .86, .06), ('spine', -.55, 1.20, .30, 1.20, .09, .09, 0, 1, .09),
 ('chest', .36, .98, .50, .94, .28, .22, 0, .82, .06), ('chest', .30, 1.30, .36, 1.42, .16, .115, 0, .75, .06), ('chest', .20, 1.24, .30, 1.36, .12, .12, 0, .7, .06),
 ('neck1', .48, 1.08, .68, 1.17, .20, .15, 0, .66, .07), ('neck2', .68, 1.17, .86, 1.27, .15, .115, 0, .7, .05), ('neck1', .50, .72, .74, .96, .10, .10, 0, .16, .05), ('neck2', .74, .98, .90, 1.10, .09, .07, 0, .18, .04),
 ('head', .90, 1.33, .98, 1.28, .11, .11, 0, .95, .045), ('head', .98, 1.28, 1.20, 1.06, .098, .068, 0, .85, .045), ('head', 1.00, 1.18, 1.14, 1.03, .075, .052, 0, .85, .04), ('head', 1.20, 1.055, 1.225, 1.03, .072, .068, 0, 1.08, .03), ('jaw', 1.13, .985, 1.18, .965, .042, .038, 0, 1.2, .025), ('head', 1.245, 1.07, 1.25, 1.055, .024, .022, .038, 1, .02),
 ('head', 1.045, 1.285, 1.03, 1.27, .03, .03, .082, 1, .03), ('head', .90, 1.40, .92, 1.41, .05, .05, .06, 1, .05),
 ('fleg1', .32, 1.02, .40, .74, .15, .10, .15, .62, .06), ('fleg2', .40, .74, .41, .47, .085, .052, .165, .92, .045), ('fleg2', .413, .45, .413, .42, .055, .05, .165, 1, .03), ('fleg3', .41, .41, .408, .17, .038, .034, .165, .95, .03), ('fleg3', .405, .145, .408, .135, .044, .044, .165, 1, .03), ('fhoof', .415, .12, .445, .07, .037, .04, .165, 1, .02), ('fhoof', .448, .06, .462, .012, .046, .054, .165, 1, .015),
 ('hleg1', -.54, .98, -.44, .74, .20, .115, .15, .62, .07), ('hleg1', -.70, .98, -.62, .72, .10, .08, .14, .6, .07), ('hleg2', -.46, .74, -.64, .52, .095, .055, .165, .75, .05), ('hleg2', -.655, .50, -.65, .46, .054, .05, .165, .85, .03), ('hleg3', -.65, .45, -.62, .17, .042, .036, .165, .9, .03), ('hleg3', -.62, .145, -.617, .135, .046, .046, .165, 1, .03), ('hhoof', -.61, .12, -.575, .07, .037, .04, .165, 1, .02), ('hhoof', -.57, .06, -.555, .012, .046, .054, .165, 1, .015),
 ('tail1', -.80, 1.14, -.88, .88, .035, .024, 0, 1, .04), ('tail2', -.88, .88, -.88, .50, .02, .016, 0, 1, .02)]
COW_CUT = [(1.268, 1.068, 1.262, 1.052, .011, .010, .042), (1.215, .995, 1.12, 1.03, .004, .003, .045)]
BIRD = [('body', -.10, .20, .06, .22, .085, .095, 0, .9, .04), ('body', .06, .20, .10, .26, .09, .075, 0, .92, .04), ('body', -.14, .19, -.24, .165, .055, .03, 0, 1, .04), ('neck', .10, .26, .125, .36, .062, .042, 0, .95, .03), ('head', .125, .375, .145, .378, .044, .038, 0, .95, .02), ('head', .172, .372, .205, .358, .013, .004, 0, .9, .008), ('head', .176, .383, .182, .38, .011, .008, 0, 1, .006),
 ('wing', .07, .24, -.10, .205, .06, .05, .062, .34, .015), ('wing', -.08, .205, -.24, .17, .046, .014, .058, .3, .015), ('body', -.18, .17, -.34, .145, .02, .012, 0, 2.6, .02),
 ('leg', .0, .15, .015, .10, .032, .014, .035, 1, .02), ('leg', .015, .10, .01, .012, .008, .007, .035, 1, .006), ('leg', .01, .008, .06, .006, .007, .004, .035, 1, .004), ('leg', .01, .008, -.03, .006, .006, .004, .035, 1, .004)]
SKEL = {
 'horse': {'pelvis': (None, (0, 1.16, -.45), (0, 1.14, .0)), 'spine': ('pelvis', (0, 1.14, 0), (0, 1.14, .3)), 'chest': ('spine', (0, 1.14, .3), (0, 1.2, .5)), 'neck1': ('chest', (0, 1.24, .46), (0, 1.46, .66)), 'neck2': ('neck1', (0, 1.46, .66), (0, 1.76, .9)), 'head': ('neck2', (0, 1.78, .93), (0, 1.4, 1.32)), 'jaw': ('head', (0, 1.62, 1.06), (0, 1.33, 1.3)),
  'tail1': ('pelvis', (0, 1.24, -.8), (0, 1.08, -.9)), 'tail2': ('tail1', (0, 1.08, -.9), (0, .8, -.93)), 'ear': ('head', (.05, 1.9, .955), (.056, 2.05, .985)), 'fleg1': ('chest', (.13, 1.2, .34), (.14, .92, .42)), 'fleg2': ('fleg1', (.15, .92, .42), (.15, .52, .435)), 'fleg3': ('fleg2', (.15, .51, .435), (.15, .17, .43)), 'fhoof': ('fleg3', (.15, .16, .43), (.15, .02, .5)),
  'hleg1': ('pelvis', (.14, 1.1, -.5), (.14, .86, -.42)), 'hleg2': ('hleg1', (.15, .86, -.42), (.15, .58, -.66)), 'hleg3': ('hleg2', (.15, .57, -.66), (.15, .17, -.62)), 'hhoof': ('hleg3', (.15, .16, -.62), (.15, .02, -.55))},
 'pigeon': {'body': (None, (0, .2, -.05), (0, .22, .06)), 'neck': ('body', (0, .26, .1), (0, .35, .125)), 'head': ('neck', (0, .36, .125), (0, .38, .2)), 'wing': ('body', (.06, .25, .06), (.06, .18, -.2)), 'leg': ('body', (.035, .15, 0), (.035, .01, .01))}}
SKEL['bullock'] = dict(SKEL['horse'], pelvis=(None, (0, 1.05, -.45), (0, 1, 0)), spine=('pelvis', (0, 1, 0), (0, 1, .3)), chest=('spine', (0, 1, .3), (0, 1.02, .5)), neck1=('chest', (0, 1.08, .48), (0, 1.17, .68)), neck2=('neck1', (0, 1.17, .68), (0, 1.27, .86)), head=('neck2', (0, 1.3, .88), (0, 1.05, 1.2)), jaw=('head', (0, 1.17, .98), (0, .97, 1.17)),
  tail1=('pelvis', (0, 1.14, -.8), (0, .88, -.88)), tail2=('tail1', (0, .88, -.88), (0, .5, -.88)), ear=('head', (.1, 1.36, .9), (.3, 1.3, .88)), fleg1=('chest', (.14, 1.0, .33), (.15, .74, .4)), fleg2=('fleg1', (.165, .74, .4), (.165, .44, .413)), fleg3=('fleg2', (.165, .43, .41), (.165, .14, .405)), fhoof=('fleg3', (.165, .13, .41), (.165, .02, .46)),
  hleg1=('pelvis', (.15, .98, -.52), (.15, .74, -.45)), hleg2=('hleg1', (.165, .74, -.46), (.165, .5, -.65)), hleg3=('hleg2', (.165, .49, -.65), (.165, .14, -.62)), hhoof=('hleg3', (.165, .13, -.615), (.165, .02, -.56)))
SIDED = {'ear', 'fleg1', 'fleg2', 'fleg3', 'fhoof', 'hleg1', 'hleg2', 'hleg3', 'hhoof', 'wing', 'leg'}

def build(name, prims, cuts, res, faces, colour, extras):
    bpy.ops.wm.read_factory_settings(use_empty=True); L = []
    for b, z1, y1, z2, y2, r1, r2, x, sx, k in prims:
        for s in ((1, -1) if x else (0,)): L.append((b + ('' if b not in SIDED else '_L' if s > 0 else '_R'), (x * s, y1, z1), (x * s, y2, z2), r1, r2, sx, k))
    lo = np.min([np.minimum(a[1], a[2]) - np.array(max(a[3], a[4]) * max(1, a[5])) for a in L], 0) - .05; hi = np.max([np.maximum(a[1], a[2]) + np.array(max(a[3], a[4]) * max(1, a[5])) for a in L], 0) + .05
    ax = [np.arange(l, h, res) for l, h in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(np.float32); D = np.full(G.shape[:3], 9., np.float32)
    for b, a, c, r1, r2, sx, k in L:
        m = max(r1, r2) * max(1, sx) + k * 2 + .03; i0 = [max(0, np.searchsorted(ax[i], min(a[i], c[i]) - m) - 1) for i in range(3)]; i1 = [np.searchsorted(ax[i], max(a[i], c[i]) + m) + 1 for i in range(3)]; sl = tuple(slice(p, q) for p, q in zip(i0, i1))
        d = field(G[sl], a, c, r1, r2, sx).astype(np.float32); e = D[sl]; h = np.clip(.5 + .5 * (e - d) / k, 0, 1); D[sl] = e * (1 - h) + d * h - k * h * (1 - h)
    for z1, y1, z2, y2, r1, r2, x in cuts:
        for s in (1, -1): d = -field(G, (x * s, y1, z1), (x * s * (1 if x > .037 else -1), y2, z2), r1, r2); h = np.clip(.5 - .5 * (D - d) / .008, 0, 1); D = D * (1 - h) + d * h + .008 * h * (1 - h)
    v, f, _, _ = marching_cubes(D, 0, spacing=(res,) * 3); v += lo; v[:, 1] = np.maximum(v[:, 1], 0); o = new_obj('a', v, f[:, ::-1]); apply_mod(o, 'DECIMATE', ratio=min(1, faces / len(f))); apply_mod(o, 'SMOOTH', factor=.35, iterations=2); v, f = read(o); bpy.data.objects.remove(o)
    n = normals(v, f)
    if ((v - v.mean(0)) * n).sum() < 0: f = [q[::-1] for q in f]; n = -n
    BN, sk = [], {}
    for b, (p, h, t) in SKEL[name].items():
        for s in ((1, -1) if b in SIDED else (0,)):
            nm = b + ('' if not s else '_L' if s > 0 else '_R'); pp = p + ('_L' if s > 0 else '_R') if p in SIDED else p; sk[nm] = (pp, np.array(h, float) * [s or 1, 1, 1], np.array(t, float) * [s or 1, 1, 1]); BN.append(nm)
    def weigh(p):
        W = np.full((len(p), len(BN)), 9.)
        for b, a, c, r1, r2, sx, k in L: W[:, BN.index(b)] = np.minimum(W[:, BN.index(b)], field(p, a, c, r1, r2, sx))
        W = np.exp(-(W - W.min(1, keepdims=True)) / (.045 if name != 'pigeon' else .008)); W[W < .04] = 0; return W / W.sum(1, keepdims=True)
    parts = [('hide', v, f, weigh(v), colour(v, n))]; T = cKDTree(v); extras(parts, v, n, T, lambda p: parts[0][3][T.query(p)[1]], BN)
    A, F, Wt, Cl, mat, k = [], [], [], [], [], 0; mats = []
    for m, p, g, w, c in parts:
        if m not in mats: mats.append(m)
        A.append(p); F += [[int(i) + k for i in q] for q in g]; mat += [mats.index(m)] * len(g); Wt.append(w); Cl.append(c); k += len(p)
    o = new_obj(name, np.concatenate(A), F); me = o.data; Wt = np.concatenate(Wt); Cl = np.clip(np.concatenate(Cl), 0, 1); [me.materials.append(bpy.data.materials.new(m)) for m in mats]; me.polygons.foreach_set('material_index', mat); me.polygons.foreach_set('use_smooth', [True] * len(F))
    rest = np.concatenate(A); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)   # remember where each point was before moving, so textures stick to the body
    for nm_, a_, b_ in (('UVMap', rest[:, 0], 1 - rest[:, 1]), ('UV2', rest[:, 2], rest[:, 0] * 0)): me.uv_layers.new(name=nm_).data.foreach_set('uv', np.stack([a_[lv], b_[lv]], 1).ravel().astype(np.float32))
    me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([Cl, np.ones((len(Cl), 1))], 1).ravel().astype(np.float32))
    for j, b in enumerate(BN):
        g = o.vertex_groups.new(name=b)
        for i in np.nonzero(Wt[:, j] > .02)[0]: g.add([int(i)], float(Wt[i, j]), 'REPLACE')
    ar = bpy.data.objects.new('Skeleton', bpy.data.armatures.new('Skeleton')); bpy.context.collection.objects.link(ar); active(ar); bpy.ops.object.mode_set(mode='EDIT'); eb = {}
    for b in BN: e = ar.data.edit_bones.new(b); e.head = to_b(sk[b][1][None])[0]; e.tail = to_b(sk[b][2][None])[0]; e.parent = eb.get(sk[b][0]); eb[b] = e
    bpy.ops.object.mode_set(mode='OBJECT'); o.parent = ar; o.modifiers.new('a', 'ARMATURE').object = ar; bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', export_yup=True, export_skins=True, export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True); print('BUILT', name, len(me.vertices))

nz = lambda v, s, o=0: np.array([noise.noise(Vector((p[0] * s + o, p[1] * s, p[2] * s))) for p in v])
mix = lambda C, m, col: C * (1 - np.clip(m, 0, 1)[:, None]) + np.array(col) * np.clip(m, 0, 1)[:, None]
near = lambda v, c, r: np.exp(-(((np.abs(v[:, :1]) * [1, 0, 0] + v * [0, 1, 1] - c) / np.array(r)) ** 2).sum(1))
def ball(parts, c, r, bone, BN, col=(.012, .008, .006)):
    for s in (1, -1):
        p, f = [], []
        for i in range(9):
            for j in range(14): a, b = i / 8 * math.pi, j / 14 * 2 * math.pi; p.append([c[0] * s + r * math.sin(a) * math.cos(b), c[1] + r * math.cos(a), c[2] + r * math.sin(a) * math.sin(b)])
        for i in range(8):
            for j in range(14): f.append([i * 14 + j, i * 14 + (j + 1) % 14, i * 14 + 14 + (j + 1) % 14, i * 14 + 14 + j])
        w = np.zeros((len(p), len(BN))); w[:, BN.index(bone)] = 1; parts.append(('eye', np.array(p), f, w, np.tile(col, (len(p), 1))))
def hair(parts, roots, dirs, L, w, sag, seg, col, weight, side=None):
    n = np.tile([1., 0, 0], (len(roots), 1)) if side is None else side; a, b = strands(roots, dirs, n, L, w, sag, seg); per = 3 * (seg + 1); W = weight(np.repeat(np.array(roots), per, 0)); parts.append(('hair', a, b, W, np.tile(col, (len(a), 1)) * rng.uniform(.6, 1.5, (len(a) // per, 1)).repeat(per, 0)))

def horse_colour(v, n):
    C = np.tile([.30, .135, .04], (len(v), 1)); C *= (1 + .22 * nz(v, 3) + .10 * nz(v, 14))[:, None]; C = mix(C, (v[:, 1] < .62) * np.clip((.62 - v[:, 1]) / .25, 0, 1) * .85, (.035, .02, .014)); C = mix(C, near(v, (0, 1.36, 1.36), (.09, .09, .1)) * 1.1, (.05, .032, .03)); C = mix(C, near(v, (.078, 1.755, 1.11), (.02, .03, .045)) * .8, (.05, .028, .018))
    C = mix(C, np.exp(-(v[:, 0] / .018) ** 2) * (v[:, 2] > 1.08) * (v[:, 1] > 1.5) * (n[:, 2] > .2) * (.8 + nz(v, 30)), (.55, .5, .43)); C = mix(C, np.clip((.9 - v[:, 1]) / .3, 0, 1) * (v[:, 1] > .7) * .25, (.42, .25, .12)); return mix(C, np.clip((.085 - v[:, 1]) / .012, 0, 1), (.045, .035, .03))
def horse_extra(parts, v, n, T, W, BN):
    ball(parts, (.083, 1.757, 1.118), .0225, 'head', BN); R, D = [], []
    for t in rng.uniform(0, 1, 1500):
        if t < .86: u = t / .86; z = .42 + (.93 - .42) * u; y = 1.47 + (1.915 - 1.47) * u ** .92; R.append([rng.uniform(-.018, .018), y, z - .03 * (1 - u)]); D.append([1.0, rng.uniform(.1, .5), rng.uniform(-.5, -.1)])
        else: R.append([rng.uniform(.0, .03), 1.90, .96 + rng.uniform(-.02, .02)]); D.append([1.2, .1, -.1])
    hair(parts, R, D, .23, .0045, 1.7, 6, (.05, .024, .011), W, np.array([[0, .9, -.3]] * len(R)))
    a = rng.uniform(0, 6.28, 700); q = rng.uniform(0, 1, 700); hair(parts, [[math.sin(i) * .03, 1.2 - j * .32, -.86 - j * .07 + math.cos(i) * .03] for i, j in zip(a, q)], [[math.sin(i) * .25, -.7, -.35] for i in a], .62, .005, .35, 6, (.05, .024, .011), W)
def cow_colour(v, n):
    C = np.tile([.40, .345, .27], (len(v), 1)); C *= (1 + .16 * nz(v, 3.2) + .10 * nz(v, 16))[:, None]; g = (.15, .125, .105); C = mix(C, near(v, (0, 1.38, .32), (.2, .16, .2)) * .65, g); C = mix(C, near(v, (0, 1.12, .6), (.2, .3, .25)) * .4, g); C = mix(C, near(v, (0, 1.03, 1.24), (.1, .07, .07)) * 1.3, (.03, .024, .024)); C = mix(C, near(v, (.09, 1.285, 1.045), (.03, .035, .05)), (.04, .03, .026)); C = mix(C, np.clip((.55 - v[:, 1]) / .3, 0, 1) * .4, (.17, .12, .085)); return mix(C, np.clip((.07 - v[:, 1]) / .012, 0, 1), (.03, .024, .02))
def tube(parts, mat, pts, rad, bone, BN, col0, col1, flat=1.0, nseg=12):
    for s in (1, -1):
        P, f, c = [], [], []; pts_ = [np.array(p) * [s, 1, 1] for p in pts]
        for i, p in enumerate(pts_):
            d = pts_[min(i + 1, len(pts_) - 1)] - pts_[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, [0, .2, 1]); u /= np.linalg.norm(u); w = np.cross(d, u); t = i / (len(pts_) - 1)
            for j in range(nseg): a = j / nseg * 2 * math.pi; P.append(p + (u * math.cos(a) * flat + w * math.sin(a)) * rad[i] * (1 + .05 * math.sin(i * 2.2))); c.append(np.array(col0) * (1 - t) + np.array(col1) * t)
            if i: f += [[(i - 1) * nseg + j, (i - 1) * nseg + (j + 1) % nseg, i * nseg + (j + 1) % nseg, i * nseg + j][::s] for j in range(nseg)]
        W = np.zeros((len(P), len(BN))); W[:, BN.index(bone if bone != 'ear' else 'ear_L' if s > 0 else 'ear_R')] = 1; parts.append((mat, np.array(P), f, W, np.array(c)))
def cow_extra(parts, v, n, T, W, BN):
    ball(parts, (.098, 1.287, 1.05), .023, 'head', BN)
    q = np.linspace(0, 1, 16); tube(parts, 'horn', [(.075 + .15 * math.sin(t * 1.9), 1.42 + .36 * t ** 1.15, .90 - .10 * math.sin(t * 2.6)) for t in q], .034 * (1 - q) ** .6 + .002, 'head', BN, (.14, .11, .085), (.02, .016, .014))
    q = np.linspace(0, 1, 12); tube(parts, 'hide', [(.095 + .24 * t, 1.36 - .02 * t - .10 * t * t, .90 - .03 * t) for t in q], .055 * np.sin(np.clip(q * 1.0 + .12, 0, 1) * math.pi) ** .7 + .004, 'ear', BN, (.38, .32, .25), (.2, .15, .12), .32)
    a = rng.uniform(0, 6.28, 260); hair(parts, [[math.sin(i) * .012, .56 + rng.uniform(-.07, .05), -.88 + math.cos(i) * .012] for i in a], [[math.sin(i) * .3, -1, math.cos(i) * .3] for i in a], .2, .0035, .1, 4, (.03, .024, .02), W)
def bird_colour(v, n):
    C = np.tile([.20, .22, .26], (len(v), 1)); C *= (1 + .3 * nz(v, 60))[:, None]; C = mix(C, near(v, (0, .31, .115), (.09, .045, .09)) * 1.2, (.035, .13, .10)); C = mix(C, near(v, (0, .27, .13), (.05, .025, .06)) * .8, (.17, .06, .15)); C = mix(C, near(v, (0, .39, .13), (.06, .035, .05)), (.13, .15, .19)); C = mix(C, (v[:, 2] > .168) * 1., (.10, .08, .075)); C = mix(C, near(v, (0, .385, .18), (.02, .008, .008)) * 1.4, (.5, .47, .43))
    bar = ((np.abs(v[:, 2] + .11) < .013) | (np.abs(v[:, 2] + .165) < .012)) & (np.abs(v[:, 0]) > .04); C[bar] = [.03, .032, .04]; C = mix(C, (v[:, 2] < -.29) * 1., (.03, .032, .04)); return mix(C, (v[:, 1] < .1) * 1., (.42, .10, .07))
def bird_extra(parts, v, n, T, W, BN): ball(parts, (.034, .388, .15), .009, 'head', BN, (.45, .10, .01)); ball(parts, (.0392, .389, .1515), .0055, 'head', BN, (.004, .003, .003))
JOBS = {'horse': (HORSE, HORSE_CUT, .0095, 26000, horse_colour, horse_extra), 'bullock': (COW, COW_CUT, .0095, 24000, cow_colour, cow_extra), 'pigeon': (BIRD, [], .0028, 9000, bird_colour, bird_extra)}
for n in sys.argv[1:] or JOBS: build(n, *JOBS[n])
