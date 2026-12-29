"""Keloğlan kostümünün terzisi: ölçüyü gövdeden alır, kumaşı fizik benzetimiyle döker, dikiş ve kenar ekler.
Koordinat: Unreal beden uzayı, metre; X karakterin solu, Y önü, Z yukarı.
Kullanım: blender -b --factory-startup -P Art/tailor.py -- <çalışma klasörü> <iş> [önizleme klasörü]"""
import bpy, json, math, os, sys, time
import numpy as np
import openvdb as vdb
from mathutils.bvhtree import BVHTree

H = .008                                                                                   # uzaklık alanının adımı
RNG = np.random.default_rng(7)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def ramp(x, *pairs):
    q = np.array(sorted(pairs)); return np.interp(x, q[:, 0], q[:, 1])


# ---------- ağ yardımcıları
def compact(V, F):
    used = np.unique(F); back = np.full(len(V), -1); back[used] = np.arange(len(used)); return V[used], back[F], used


def edges(F):
    E = np.concatenate([F[:, [k, (k + 1) % F.shape[1]]] for k in range(F.shape[1])]); return np.unique(np.sort(E, 1), axis=0)


def rims(F):
    """Açık kenar halkaları; yüzün sağ tarafında kaldığı sırada."""
    E = np.concatenate([F[:, [k, (k + 1) % F.shape[1]]] for k in range(F.shape[1])]); key = {(int(a), int(b)) for a, b in E}; nxt = {a: b for a, b in key if (b, a) not in key}; loops = []
    while nxt:
        a = next(iter(nxt)); loop = [a]
        while a in nxt:
            a = nxt.pop(a)
            if a == loop[0]: break
            loop.append(a)
        loops.append(np.array(loop))
    return sorted(loops, key=len, reverse=True)


def cap(V, F):
    V, F = [V], [F]; n = len(V[0])
    for loop in rims(F[0]):
        V.append(V[0][loop].mean(0)[None]); F.append(np.stack([np.roll(loop, -1), loop, np.full(len(loop), n)], 1)); n += 1
    return np.concatenate(V), np.concatenate(F)


def smooth(V, E, times=10, power=.5, mask=None):
    n = len(V); deg = np.maximum(1, np.bincount(E.ravel(), minlength=n)); V = V.copy(); shape = V.shape; V = V.reshape(n, -1)
    for _ in range(times):
        S = np.stack([np.bincount(E[:, 0], V[E[:, 1], k], n) + np.bincount(E[:, 1], V[E[:, 0], k], n) for k in range(V.shape[1])], 1) / deg[:, None]
        V += (S - V) * (power if mask is None else power * mask[:, None])
    return V.reshape(shape)


def normals(V, F):
    n = np.zeros_like(V); T = F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for k in range(3):
        for a in range(3): n[:, a] += np.bincount(T[:, k], c[:, a], len(V))
    return n / np.maximum(1e-12, np.linalg.norm(n, axis=1))[:, None]


def even(V, F, loops, times=12):
    """Kesilen kenarın basamağını giderir."""
    V = V.copy()
    for loop in loops:
        for _ in range(times): V[loop] = .5 * V[loop] + .25 * (np.roll(V[loop], 1, 0) + np.roll(V[loop], -1, 0))
    return V


def tree(V, F):
    return BVHTree.FromPolygons(V.tolist(), F.tolist())


# ---------- beden ve uzaklık alanı
class Body:
    def __init__(s, folder):
        d = np.load(folder + "/govde.npz"); s.v, s.f = d["body_v"].astype(float), d["body_f"]; m = d["face_m"]; hv, hf = d["face_v"].astype(float), d["face_f"]
        kinds, count = np.unique(m, return_counts=True); skin = kinds[count.argmax()]; s.hv, s.hf, _ = compact(hv, hf[m == skin]); s.bones = {k: np.array(v) for k, v in json.loads(str(d["body_b"])).items()}
        s.av = np.concatenate([s.v, s.hv]); s.af = np.concatenate([s.f, s.hf + len(s.v)])


class Field:
    """Izgaradaki işaretli uzaklık. copy ile kendi biçimlerimizi kurarız."""
    def __init__(s, lo, hi, h=H):
        s.h = h; s.i0 = np.floor(np.array(lo) / h).astype(int); s.n = np.ceil(np.array(hi) / h).astype(int) - s.i0; s.t = vdb.createLinearTransform(h)
        s.x, s.y, s.z = np.meshgrid(*[(s.i0[k] + np.arange(s.n[k])) * h for k in range(3)], indexing="ij", sparse=True)

    def of(s, V, F, band=.13):
        V, F = cap(V, F); g = vdb.FloatGrid.createLevelSetFromPolygons(V.astype(np.float32), triangles=F.astype(np.uint32), transform=s.t, halfWidth=band / s.h); a = np.empty(tuple(s.n), np.float32); g.copyToArray(a, ijk=tuple(int(q) for q in s.i0)); return a

    def skin(s, a):
        g = vdb.FloatGrid(1.); g.transform = s.t; g.copyFromArray(a.astype(np.float32), ijk=tuple(int(q) for q in s.i0)); P, Q = g.convertToQuads(0.); P = np.asarray(P, float); Q = np.asarray(Q).astype(np.int64)
        c = np.einsum("ij,ij->", P[Q[:, 0]], np.cross(P[Q[:, 1]], P[Q[:, 2]])); return P, (Q if c > 0 else Q[:, ::-1])


def blur(a, times=1):
    for _ in range(times):
        for ax in range(3): a = .5 * a + .25 * (np.roll(a, 1, ax) + np.roll(a, -1, ax))
    return a


def solid(d):
    """Her yatay kesitte dışarıdan ulaşılamayan boşlukları doldurur: gövdeyle gömlek arasında kalan hava kumaşa dönüşmesin."""
    full = d < 0; out = np.zeros(d.shape, bool); out[0] = out[-1] = True; out[:, 0] = out[:, -1] = True; out &= ~full; last = -1
    while out.sum() != last:
        last = out.sum(); new = out.copy(); new[1:] |= out[:-1]; new[:-1] |= out[1:]; new[:, 1:] |= out[:, :-1]; new[:, :-1] |= out[:, 1:]; out = new & ~full
    hole = ~full & ~out; print("DOLGU %d hucre" % hole.sum(), flush=True); d = np.where(hole, -.010, d); near = blur(d, 2); wide = hole.astype(np.float32)
    return np.where(blur(wide, 3) > .02, np.minimum(d, near), d)


def carve(V, F, keep, least=400):
    """Yüzleri eler, en büyük parçaları bırakır."""
    F = F[keep(V[F].mean(1))]; n = len(V); lab = np.arange(n); E = edges(F)
    for _ in range(400):
        low = np.minimum(lab[E[:, 0]], lab[E[:, 1]]); new = lab.copy(); np.minimum.at(new, E[:, 0], low); np.minimum.at(new, E[:, 1], low); new = new[new]
        if (new == lab).all(): break
        lab = new
    size = np.bincount(lab[F[:, 0]], minlength=n); V, F, _ = compact(V, F[size[lab[F[:, 0]]] > least]); return V, F


# ---------- kumaş fiziği
def wall(body, lo, hi, h=.013):
    """Bedenin sade, su geçirmez hali: kumaş çarpışması hızlı olsun."""
    f = Field(lo, hi, h); return f.skin(np.minimum(f.of(body.v, body.f, .06), f.of(body.hv, body.hf, .06)) - .0015)


def finer(V, F, *more):
    """Dörtgenleri dörde böler; verilen öbür dizileri de aynı yerlerde aralar."""
    n = len(V); E = np.sort(np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]), 1); U, back = np.unique(E, axis=0, return_inverse=True); back = back.ravel(); m = len(F); e = [n + back[k * m:(k + 1) * m] for k in range(4)]; c = n + len(U) + np.arange(m)
    grow = lambda A: np.concatenate([A, A[U].mean(1), A[F].mean(1)]); G = np.concatenate([np.stack([F[:, k], e[k], c, e[(k + 3) % 4]], 1) for k in range(4)]); return (grow(V), G) + tuple(grow(A) for A in more)


def drape(V, F, walls, frames=60, pin=None, grow=None, grow_min=.0, grow_max=.15, mass=.25, pull=14., shear=6., bend=.6, own=.0, gap=.002, quality=5, rub=12., drag=1.4, down=-9.81, note="", rest=None):
    start = time.time(); scene = bpy.context.scene; scene.frame_start, scene.frame_end = 1, frames; scene.gravity = (0, 0, down)
    for i, (A, B) in enumerate(walls):
        me = bpy.data.meshes.new("duvar%d" % i); me.from_pydata(A.tolist(), [], B.tolist()); o = bpy.data.objects.new("duvar%d" % i, me); scene.collection.objects.link(o); o.modifiers.new("k", "COLLISION"); o.collision.thickness_outer = gap; o.collision.thickness_inner = .02; o.collision.cloth_friction = rub; o.collision.damping = .5; o.collision.use_culling = True
    me = bpy.data.meshes.new("kumas"); me.from_pydata((V + RNG.normal(0, .0004, V.shape)).tolist(), [], F.tolist()); ob = bpy.data.objects.new("kumas", me); scene.collection.objects.link(ob)
    md = ob.modifiers.new("c", "CLOTH"); s, c = md.settings, md.collision_settings
    if rest is not None:
        ob.shape_key_add(name="Basis"); key = ob.shape_key_add(name="rest"); key.data.foreach_set("co", rest.astype(np.float32).ravel()); s.rest_shape_key = key
    s.quality = quality; s.mass = mass; s.tension_stiffness = s.compression_stiffness = pull; s.shear_stiffness = shear; s.bending_model = "ANGULAR"; s.bending_stiffness = bend; s.air_damping = drag; s.tension_damping = s.compression_damping = 8; s.shear_damping = 6; s.bending_damping = .8
    if pin is not None:
        g = ob.vertex_groups.new(name="pin")
        for w in np.unique(np.round(pin[pin > 0], 2)): g.add(np.flatnonzero(np.round(pin, 2) == w).tolist(), float(w), "REPLACE")
        s.vertex_group_mass = "pin"; s.pin_stiffness = 1.
    s.shrink_min = -grow_min
    if grow is not None:
        g = ob.vertex_groups.new(name="grow"); r = np.round(grow, 2)
        for w in np.unique(r): g.add(np.flatnonzero(r == w).tolist(), float(w), "REPLACE")
        s.vertex_group_shrink = "grow"; s.shrink_max = -grow_max
    c.use_collision = True; c.distance_min = gap; c.collision_quality = 2; c.friction = 8; c.use_self_collision = own > 0; c.self_distance_min = max(own, .001); c.self_friction = 6
    md.point_cache.frame_start, md.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
        if f % 8 == 0: print("KARE %s %d/%d %.0f sn" % (note, f, frames, time.time() - start), flush=True)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); out = np.empty(len(V) * 3, np.float32); e.vertices.foreach_get("co", out); out = out.reshape(-1, 3).astype(float)
    print("KUMAS %s %d nokta, %d kare, %.0f sn, en buyuk yer degistirme %.3f" % (note, len(V), frames, time.time() - start, np.linalg.norm(out - V, axis=1).max()), flush=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    return out


# ---------- önizleme
def preview(parts, path, views=((0, 0), (180, 0), (90, 0)), look=(0, 0, .95), tall=1.0, size=(520, 760)):
    """parts: [(V, F, renk)]. Düz ışıkta hızlı biçim denetimi."""
    bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene; scene.render.engine = "BLENDER_WORKBENCH"; sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = True
    for i, (V, F, color) in enumerate(parts):
        W = V * [1, -1, 1]; me = bpy.data.meshes.new("p%d" % i); me.from_pydata(W.tolist(), [], F[:, ::-1].tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); o = bpy.data.objects.new("p%d" % i, me); o.color = (*color, 1); scene.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = tall; scene.render.resolution_x, scene.render.resolution_y = size
    from mathutils import Matrix, Vector
    for k, (turn, up) in enumerate(views):
        a, b = math.radians(turn), math.radians(up); d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); target = Vector((look[0], -look[1], look[2])); cam.location = target + d * 3; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); scene.render.filepath = "%s_%d.png" % (path, k); bpy.ops.render.render(write_still=True)


# ---------- giysiler
def shirt(body, folder):
    f = Field((-.52, -.24, .90), (.52, .26, 1.60)); d = np.minimum(f.of(body.v, body.f), f.of(body.hv, body.hf)); S, L = body.bones["upperarm_l"], body.bones["lowerarm_l"]; axis = (L - S) / np.linalg.norm(L - S); long = np.linalg.norm(L - S)
    X = np.abs(f.x); t = ((X - S[0]) * axis[0] + (f.y - S[1]) * axis[1] + (f.z - S[2]) * axis[2]) / long
    trunk = ramp(np.broadcast_to(f.z, d.shape), (.90, .013), (1.00, .014), (1.04, .024), (1.12, .034), (1.24, .026), (1.33, .012), (1.40, .008), (1.47, .009)); arm = ramp(t, (-.2, .010), (.1, .022), (.45, .036), (.8, .034), (1., .024), (1.3, .022))
    w = step(.17, .235, np.broadcast_to(X, d.shape)); V, F = f.skin(blur(d - (trunk * (1 - w) + arm * w), 3))
    def keep(c):
        x = np.abs(c[:, 0]); reach = (np.stack([x, c[:, 1], c[:, 2]], 1) - S) @ axis / long; out = x > .22; neck = ~(((c[:, 0] / .080) ** 2 + ((c[:, 1] + .010) / .084) ** 2 < 1) & (c[:, 2] > 1.34)); slit = (x < ramp(c[:, 2], (1.262, 0), (1.30, .006), (1.36, .017), (1.43, .034))) & (c[:, 1] > .02) & (c[:, 2] > 1.262)
        return (c[:, 2] > 1.0) & (c[:, 2] < 1.475) & neck & ~slit & (~out | (reach < .97))
    V, F = carve(V, F, keep); V = even(V, F, rims(F)); E = edges(F); V = smooth(V, E, 4)
    pin = np.zeros(len(V)); grow = np.zeros(len(V)); x = np.abs(V[:, 0]); reach = (np.stack([x, V[:, 1], V[:, 2]], 1) - S) @ axis / long
    for loop in rims(F):
        c = V[loop]; low = c[:, 2] < 1.03; cuff = np.abs(c[:, 0]) > .25; neck = (c[:, 2] > 1.34); pin[loop[low | cuff]] = 1; pin[loop[neck]] = np.where(c[neck, 1] < .045, 1., .4)
    grow = np.clip(.25 + .75 * step(.2, .27, x) * step(1.2, .6, reach) + .55 * step(1.30, 1.12, V[:, 2]) * (x < .24), 0, 1)
    U = V.copy(); out = drape(V, F, [wall(body, (-.62, -.30, .84), (.62, .34, 1.52))], 46, pin, grow, .03, .17, mass=.22, pull=16, shear=7, bend=.35, gap=.0025, note="gomlek")
    out, F, U, pin, grow = finer(out, F, U, pin, grow); E = edges(F); out = smooth(out, E, 2); U = smooth(U, E, 2)
    out = drape(out, F, [wall(body, (-.62, -.30, .84), (.62, .34, 1.52))], 9, pin, grow, .03, .16, mass=.22, pull=22, shear=9, bend=1.6, gap=.002, note="gomlek ince", rest=U)
    np.savez(folder + "/k_gomlek.npz", v=out, f=F, u=U)
    return out, F


def trousers(body, folder):
    f = Field((-.36, -.30, .28), (.36, .30, 1.10)); d = f.of(body.v, body.f); hand = np.abs(f.x) > .33; X = np.abs(f.x); z = np.broadcast_to(f.z, d.shape)
    d = np.where(np.broadcast_to(X, d.shape) > ramp(z, (.30, .30), (.8, .30), (1.0, .27), (1.10, .24)), .1, d); ease = ramp(z, (.30, .008), (.355, .010), (.40, .026), (.47, .050), (.60, .066), (.74, .062), (.86, .040), (.96, .020), (1.03, .013), (1.1, .012))
    a = d - ease; a = np.maximum(a, np.where(z < .66, .012 - np.broadcast_to(X, d.shape), -.2)); V, F = f.skin(blur(a, 5)); V, F = carve(V, F, lambda c: (c[:, 2] > .352) & (c[:, 2] < 1.03)); V = even(V, F, rims(F)); E = edges(F); V = smooth(V, E, 4); pin = np.zeros(len(V))
    for loop in rims(F): pin[loop] = 1
    grow = np.clip(.25 + .75 * step(.95, .75, V[:, 2]), 0, 1); U = V.copy()
    out = drape(V, F, [wall(body, (-.30, -.26, .20), (.30, .26, 1.16))], 50, pin, grow, .03, .19, mass=.30, pull=16, shear=7, bend=.5, gap=.0025, note="salvar")
    out, F, U, pin, grow = finer(out, F, U, pin, grow); E = edges(F); out = smooth(out, E, 2); U = smooth(U, E, 2)
    out = drape(out, F, [wall(body, (-.30, -.26, .20), (.30, .26, 1.16))], 8, pin, grow, .03, .17, mass=.30, pull=22, shear=9, bend=7., gap=.002, note="salvar ince", rest=U)
    out = smooth(out, edges(F), 9, .5, step(.70, .84, out[:, 2]) * .9)
    np.savez(folder + "/k_salvar.npz", v=out, f=F, u=U)
    return out, F


def vest(body, folder):
    """Turkuaz yün yelek: gömleğin üstüne oturan kalın kumaş, önü açık, kolsuz."""
    k = np.load(folder + "/k_gomlek.npz"); G, GF = k["v"], k["f"]; f = Field((-.36, -.26, .98), (.36, .26, 1.56), .0065); S, L = body.bones["upperarm_l"], body.bones["lowerarm_l"]; axis = (L - S) / np.linalg.norm(L - S)
    mid = G[GF].mean(1); q = np.stack([np.abs(mid[:, 0]), mid[:, 1], mid[:, 2]], 1) - S; GF = GF[~((q @ axis > .035) & (np.abs(mid[:, 0]) > .195))]
    g = vdb.FloatGrid.createLevelSetFromPolygons(G.astype(np.float32), quads=GF.astype(np.uint32), transform=f.t, halfWidth=12); u = np.empty(tuple(f.n), np.float32); g.copyToArray(u, ijk=tuple(int(q) for q in f.i0))
    bare = np.where((np.abs(f.x) > .205) & (f.z < 1.36), .09, np.minimum(f.of(body.v, body.f, .08), f.of(body.hv, body.hf, .08))); d = blur(np.minimum(bare, np.abs(u) - .002), 9); z = np.broadcast_to(f.z, d.shape); d = solid(d - ramp(z, (1.0, .020), (1.06, .018), (1.11, .010), (1.2, .006), (1.4, .0045))); V, F = f.skin(d)
    def keep(c):
        x = np.abs(c[:, 0]); arm = x > .180 + .15 * step(1.285, 1.225, c[:, 2]); neck = ((c[:, 0] / .099) ** 2 + ((c[:, 1] - .008) / .096) ** 2 < 1) & (c[:, 2] > 1.33)
        return (c[:, 2] > 1.046 + .01 * np.cos(c[:, 0] * 9)) & (c[:, 2] < 1.49) & ~arm & ~neck & ~((c[:, 1] > .02) & (x < ramp(c[:, 2], (1.04, .070), (1.12, .054), (1.22, .043), (1.34, .044), (1.42, .070))))
    V, F = carve(V, F, keep, 2000); V = even(V, F, rims(F), 16); V = smooth(V, edges(F), 5); W, WF = f.skin(d + ramp(z, (1.0, .020), (1.06, .018), (1.11, .010), (1.2, .006), (1.4, .0045)) - .002)
    pin = step(1.345, 1.395, V[:, 2]); out = drape(V, F, [(W, WF)], 26, pin, None, .035, .035, mass=.6, pull=30, shear=14, bend=9., gap=.002, rub=40, note="yelek"); out, F, U = finer(out, F, V); out = smooth(out, edges(F), 5); np.savez(folder + "/k_yelek.npz", v=out, f=F, u=U)
    return out, F


# ---------- dikiş, kenar, süs
class Dress:
    """Parçaları toplar, kuytu gölgesini hesaplar, tek modele yazar."""
    def __init__(s): s.parts = []

    def add(s, mat, V, F, UV, tone=.5, dirt=0., ratio=1.):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, np.int64); UV = np.asarray(UV, float); UV = UV if UV.ndim == 3 else UV.reshape(-1, 2)[F]; s.parts.append([mat, V, F, UV, np.broadcast_to(np.asarray(tone, float), (len(V),)).copy(), np.broadcast_to(np.asarray(dirt, float), (len(V),)).copy(), ratio])

    def shade(s, others, rays=14, reach=.10, pit=None):
        start = time.time(); V, T, n = [], [], 0
        for A, B in [(p[1], p[2]) for p in s.parts] + others:
            V.append(A); T += [B + n] if B.shape[1] == 3 else [np.concatenate([B[:, [0, 1, 2]], B[:, [0, 2, 3]]]) + n]; n += len(A)
        b = tree(np.concatenate(V), np.concatenate(T)); k = np.arange(rays) + .5; phi = math.pi * (1 + 5 ** .5) * k; h = np.sqrt(1 - k / rays); D = np.stack([np.cos(phi) * np.sqrt(1 - h * h), np.sin(phi) * np.sqrt(1 - h * h), h], 1)
        for p in s.parts:
            N = normals(p[1], p[2]); A = np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); X = np.cross(A, N); X /= np.maximum(1e-9, np.linalg.norm(X, axis=1))[:, None]; Y = np.cross(N, X); O = (p[1] + N * .0012); dirs = D[None, :, :1] * X[:, None] + D[None, :, 1:2] * Y[:, None] + D[None, :, 2:] * N[:, None]; ao = np.empty(len(O)); O = O.tolist(); dirs = dirs.tolist()
            for i in range(len(O)):
                o = O[i]; hit = 0.
                for q in dirs[i]:
                    r = b.ray_cast(o, q, reach)[3]
                    if r is not None: hit += 1 - r / reach
                ao[i] = 1 - hit / rays
            if pit is not None and p[0] in ("linen", "wool"):                              # kol dururken koltuk altı karanlık; kol açılınca leke olmasın
                far = np.linalg.norm(np.abs(p[1]) * [1, 0, 1] + p[1] * [0, 1, 0] - pit, axis=1); ao = np.maximum(ao, .74 * step(.21, .12, far))
            p.append(smooth(ao[:, None], edges(p[2]), 2)[:, 0])
        print("GOLGE %.0f sn" % (time.time() - start), flush=True)

    def export(s, name, folder):
        bpy.ops.wm.read_factory_settings(use_empty=True); made = []; total = 0
        for i, (mat, V, F, UV, tone, dirt, ratio, ao) in enumerate(s.parts):
            me = bpy.data.meshes.new("p%d" % i); W = V * [1, -1, 1]; me.vertices.add(len(W)); me.vertices.foreach_set("co", W.astype(np.float32).ravel()); G = F[:, ::-1]; k = F.shape[1]; me.loops.add(G.size); me.loops.foreach_set("vertex_index", G.astype(np.int32).ravel()); me.polygons.add(len(G)); me.polygons.foreach_set("loop_start", (np.arange(len(G)) * k).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(G), bool)); me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); me.update(calc_edges=True)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[:, ::-1].astype(np.float32).ravel()); c = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="POINT"); c.data.foreach_set("color", np.clip(np.stack([tone, dirt, ao, np.ones(len(V))], 1), 0, 1).astype(np.float32).ravel()); me.color_attributes.active_color = c
            ob = bpy.data.objects.new("p%d" % i, me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
            if ratio < 1:
                m = ob.modifiers.new("d", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d")
            n = sum(len(p.vertices) - 2 for p in ob.data.polygons); total += n; made.append(ob); print("PARCA %-14s %7d ucgen" % (mat, n), flush=True)
        bpy.ops.object.select_all(action="DESELECT")
        for ob in made: ob.select_set(True)
        bpy.context.view_layer.objects.active = made[0]; bpy.ops.object.join(); ob = bpy.context.object; ob.name = ob.data.name = name; path = os.path.join(folder, name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_tangents=False, export_apply=False, export_vertex_color="ACTIVE", export_image_format="NONE"); print("CIKTI %s %d ucgen %.1f MB | %s" % (name, total, os.path.getsize(path) / 1e6, ",".join(m.name for m in ob.data.materials)), flush=True); return ob


UVS = .5                                                                                   # bir UV birimi yarım metre kumaş


def grid(P, close=False):
    r, s = P.shape[:2]; I = np.arange(r * s).reshape(r, s); return np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)


def outward(V, F, ref):
    n = normals(V, F); return F if ((V - ref) * n).sum() > 0 else F[:, ::-1]


def along(P, gap, close=True):
    P = np.concatenate([P, P[:1]]) if close else P; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(3, int(L[-1] / gap)); t = np.linspace(0, L[-1], n, endpoint=not close); return np.stack([np.interp(t, L, P[:, k]) for k in range(3)], 1)


def rope(dress, mat, P, N, r=.0016, strands=2, pitch=.011, seg=4, close=True, lift=.6, tone=.5):
    """Bükümlü kordon. N: yüzey normali."""
    n = len(P); t = np.roll(P, -1, 0) - np.roll(P, 1, 0) if close else np.gradient(P, axis=0); t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]; w = np.cross(t, N); w /= np.maximum(1e-9, np.linalg.norm(w, axis=1))[:, None]; u = np.cross(w, t); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); C = P + N * r * lift; a = np.linspace(0, 2 * math.pi, seg + 1)
    for k in range(strands):
        b = L / pitch * 2 * math.pi + 2 * math.pi * k / strands; off = r * .62 if strands > 1 else 0; c = C + off * (np.cos(b)[:, None] * u + np.sin(b)[:, None] * w); q = r * (.72 if strands > 1 else 1); R = c[:, None] + q * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])
        if close: R = np.concatenate([R, R[:1]])
        V = R.reshape(-1, 3); F = grid(R); l = np.concatenate([L, L[-1:] + .003]) if close else L; nr = normals(V, F); mid = np.repeat(np.concatenate([c, c[:1]]) if close else c, seg + 1, 0); F = F if ((V - mid) * nr).sum() > 0 else F[:, ::-1]
        dress.add(mat, V, F, np.stack(np.broadcast_arrays(l[:, None] / UVS, a[None] * r / UVS), -1).reshape(-1, 2), tone)


def stitches(dress, mat, A, B, N, r=.0006, tone=.5):
    """A'dan B'ye tek tek iplik dikişleri; N yüzey normali."""
    m = len(A); t = B - A; long = np.linalg.norm(t, axis=1)[:, None]; t = t / np.maximum(long, 1e-9); w = np.cross(t, N); w /= np.maximum(1e-9, np.linalg.norm(w, axis=1))[:, None]; q = np.linspace(0, 1, 4); a = np.linspace(-.1, math.pi + .1, 4); rows = []
    for x in q:
        high = r * (2.2 * math.sin(math.pi * x) - .8); fat = r * (.55 + .45 * math.sin(math.pi * x)); rows.append(A[:, None] + t[:, None] * (long * x)[:, None] + N[:, None] * (high + fat * np.sin(a))[None, :, None] + w[:, None] * (fat * np.cos(a))[None, :, None])
    P = np.stack(rows, 1); k = 16; F = np.concatenate([grid(P[0]) + i * k for i in range(m)]); V = P.reshape(-1, 3); nr = normals(V, F); F = F if (nr * np.repeat(N, k, 0)).sum() > 0 else F[:, ::-1]; uv = np.stack(np.meshgrid(q * .01, a * r, indexing="ij"), -1).reshape(-1, 2) / UVS; dress.add(mat, V, F, np.tile(uv, (m, 1)), tone)


def border(V, F, loop):
    """Kenar noktalarının normali ve kumaşın dışına bakan yönü."""
    N = normals(V, F)[loop]; P = V[loop]; inner = np.zeros_like(P); C = V[F].mean(1); at = {int(v): i for i, v in enumerate(loop)}; count = np.zeros(len(loop))
    for k in range(F.shape[1]):
        hit = np.isin(F[:, k], loop)
        for v, c in zip(F[hit, k], C[hit]): inner[at[int(v)]] += c; count[at[int(v)]] += 1
    out = P - inner / np.maximum(1, count)[:, None]; t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]; out -= t * (out * t).sum(1)[:, None]; out -= N * (out * N).sum(1)[:, None]; out /= np.maximum(1e-9, np.linalg.norm(out, axis=1))[:, None]
    for _ in range(16): out = .5 * out + .25 * (np.roll(out, 1, 0) + np.roll(out, -1, 0))        # tek noktada ters dönen yön komşularına uyar
    out -= t * (out * t).sum(1)[:, None]; out -= N * (out * N).sum(1)[:, None]; return N, out / np.maximum(1e-9, np.linalg.norm(out, axis=1))[:, None]


def hem(dress, mat, V, F, loop, thick, back=.008, tone=.5, dirt=0.):
    """Kenara kalınlık verir, içe kıvırır."""
    N, out = border(V, F, loop); P = V[loop]; rows = np.stack([P, P - N * thick * .5 + out * thick * .5, P - N * thick, P - N * thick - out * back]); rows = np.concatenate([rows, rows[:, :1]], 1); I = np.arange(rows.shape[0] * rows.shape[1]).reshape(rows.shape[:2]); G = np.stack([I[:-1, 1:], I[:-1, :-1], I[1:, :-1], I[1:, 1:]], -1).reshape(-1, 4)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows[0], axis=0), axis=1))]); uv = np.stack(np.broadcast_arrays(L[None], np.array([0, thick, thick * 2, thick * 2 + back])[:, None]), -1) / UVS; dress.add(mat, rows.reshape(-1, 3), G, uv.reshape(-1, 2), tone, dirt)


def inside(V, F, P, d, tr=None):
    """P noktalarını kumaşa indirir, d kadar yukarı kaldırır; normaliyle döner."""
    tr = tr or tree(V, F); got = [tr.find_nearest(p) for p in P.tolist()]; N = normals(V, F); T = F[[g[2] for g in got]]; n = N[T].mean(1); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; return np.array([g[0] for g in got]) + n * d, n


def tuck(V, over, OF, gap=.0035, near=.03, edge=.006):
    """Üstteki kumaşın altında kalan noktaları içeri bastırır; örtülenleri döner."""
    tr = tree(over, OF); N = normals(over, OF); rim = np.concatenate([over[l] for l in rims(OF)]); rt = tree(rim, np.stack([np.arange(len(rim) - 2), np.arange(1, len(rim) - 1), np.arange(2, len(rim))], 1)); V = V.copy(); under = np.zeros(len(V))
    for i, p in enumerate(V.tolist()):
        q, _, k, r = tr.find_nearest(p, near)
        if q is None: continue
        far = rt.find_nearest(q)[3]
        if far < edge: continue
        n = N[OF[k]].mean(0); n /= np.linalg.norm(n); h = (np.array(p) - np.array(q)) @ n; under[i] = far
        if h > -gap: V[i] -= n * (h + gap) * min(1, (far - edge) / .006 + .3)
    return V, under


def panels(U, body):
    """Gömleğin dokuma yönü: gövde dik, kollar kol boyunca. Köşe başına UV döner."""
    S, L = body.bones["upperarm_l"], body.bones["lowerarm_l"]; axis = (L - S) / np.linalg.norm(L - S)
    def of(F):
        P = U[F]; x = np.abs(P[..., 0]); mid = P.mean(1); q = np.stack([x, P[..., 1], P[..., 2]], -1) - S; t = q @ axis; sleeve = ((np.stack([np.abs(mid[:, 0]), mid[:, 1], mid[:, 2]], 1) - S) @ axis > .0) & (np.abs(mid[:, 0]) > .19); e1 = np.array([0, 1., 0]); e2 = np.cross(axis, e1)
        a = np.arctan2(P[..., 0], P[..., 1]); b = np.arctan2(q @ e1, q @ e2); near = lambda g: g[:, :1] + (g - g[:, :1] + math.pi) % (2 * math.pi) - math.pi; body_uv = np.stack([near(a) * .165, P[..., 2]], -1); arm_uv = np.stack([near(b) * .075, t], -1); return np.where(sleeve[:, None, None], arm_uv, body_uv) / UVS
    return of


def legs(U):
    def of(F):
        P = U[F]; side = np.where(P.mean(1)[:, 0] > 0, 1, -1)[:, None]; low = P.mean(1)[:, 2] < .66; c = np.where(low, .105, 0.)[:, None] * side; a = np.arctan2(P[..., 0] - c, P[..., 1]); a = a[:, :1] + (a - a[:, :1] + math.pi) % (2 * math.pi) - math.pi; return np.stack([a * np.where(low, .10, .17)[:, None], P[..., 2]], -1) / UVS
    return of


def ring_table(cast, zs, axis, n=72, far=.17):
    """Bir eksen çevresinde, yüksekliğe ve açıya göre dış yarıçap."""
    T = np.zeros((len(zs), n)); a = np.arange(n) * 2 * math.pi / n
    for i, z in enumerate(zs):
        c = axis(z)
        for j in range(n):
            d = np.array([math.cos(a[j]), math.sin(a[j]), 0]); r = 0.
            for tr in cast:
                h = tr.ray_cast((c + d * far).tolist(), (-d).tolist(), far)
                if h[3] is not None: r = max(r, far - h[3])
            T[i, j] = r
    for i in range(len(zs)):
        bad = T[i] <= .01
        if bad.any() and not bad.all(): T[i, bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), T[i, ~bad], period=n)
    def read(z, ang):
        u = np.clip(np.interp(z, zs, np.arange(len(zs))), 0, len(zs) - 1.001); v = (np.asarray(ang) / (2 * math.pi) * n) % n; i, j = u.astype(int), v.astype(int) % n; fu, fv = u - i, v - np.floor(v); k = (j + 1) % n; return (T[i, j] * (1 - fv) + T[i, k] * fv) * (1 - fu) + (T[i + 1, j] * (1 - fv) + T[i + 1, k] * fv) * fu
    return read, T


COLORS = {"gomlek": (.78, .70, .56), "salvar": (.32, .05, .07), "yelek": (.05, .32, .34), "kusak": (.55, .30, .10)}


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; folder, job = a[0], a[1]; body = Body(folder)
    if job == "hepsi":
        import tailor_dress; tailor_dress.dress(body, folder, a[2] if len(a) > 2 else None); return
    V, F = {"gomlek": shirt, "salvar": trousers, "yelek": vest}[job](body, folder)
    if len(a) > 2:
        extra = []
        if job == "yelek": k = np.load(folder + "/k_gomlek.npz"); extra = [(k["v"], k["f"], COLORS["gomlek"])]
        preview([(body.av, body.af, (.75, .52, .40)), (V, F, COLORS[job])] + extra, a[2] + "/on_" + job, look=(0, 0, .70 if job == "salvar" else 1.22), tall=.95)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); main()