"""Aşkar'ın iskeleti, deri ağırlıkları, dörtnala koşusu, şaha kalkışı, yelesi ve Unreal çıktısı. Beden Art/horse.py'den, koşum Art/horse_tack.py'den gelir.
Koşu kuruludur: dört toynağın bastığı an ve yer bellidir, bacak eklemleri ona göre çözülür. Klip yerinde koşar; atı oyunun kodu götürür.
Kullanım: blender -b --factory-startup -P Art/horse_rig.py -- <çalışma klasörü> <iş> [önizleme klasörü]     işler: hafif, kos, tuy, cikti"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import horse as H
import donkey as D
import donkey_rig as K
from donkey_rig import about, bend, bump, far, links, rx, ry, rz, settle, soft, straight
from horse import EYE, EYE_R, FACE, LID, LONG, NOSE, OUT, POLL, SLIT, X, at, lip
from tailor import compact, edges, normals, smooth, step, tree

FPS, SPEED, STRIDE = 60, 15., 6.5                                                          # oyundaki koşu hızı (m/sn), bir adım döngüsünün yolu (m)
FRAMES = int(round(STRIDE / SPEED * FPS)); LOOP = FRAMES / FPS; REAR = 1.3                   # döngü 26 kare; şaha kalkış süresi
RNG = np.random.default_rng(23)

# ---------- iskelet
BONES = [("kok", None, (0, 0, 0)), ("sagri", "kok", (0, -.48, 1.38)), ("bel", "sagri", (0, -.22, 1.36)), ("sirt", "bel", (0, .06, 1.34)), ("gogus", "sirt", (0, .36, 1.32)),
         ("boyun1", "gogus", (0, .64, 1.35)), ("boyun2", "boyun1", (0, .79, 1.475)), ("boyun3", "boyun2", (0, .97, 1.615)), ("bas", "boyun3", (0, 1.150, 1.750)), ("cene", "bas", tuple(at(.20, -.020))),
         ("kuyruk1", "sagri", (0, -.850, 1.465)), ("kuyruk2", "kuyruk1", (0, -.925, 1.330)), ("kuyruk3", "kuyruk2", (0, -.946, 1.140)), ("kuyruk4", "kuyruk3", (0, -.946, .920)), ("kuyruk5", "kuyruk4", (0, -.945, .690))]
FORE = (("kurek", (.130, .420, 1.460)), ("pazu", (.165, .740, 1.130)), ("onkol", (.168, .500, .965)), ("onincik", (.168, .521, .505)), ("onbilek", (.175, .489, .225)), ("ontirnak", (.178, .545, .090)))
HIND = (("uyluk", (.130, -.640, 1.270)), ("baldir", (.185, -.455, .985)), ("incik", (.171, -.785, .570)), ("bilek", (.181, -.797, .215)), ("tirnak", (.182, -.748, .088)))
for side, m in (("_l", 1), ("_r", -1)):
    BONES += [("kulak" + side, "bas", (.074 * m, 1.215, 1.850)), ("uzengi" + side, "sirt", (.375 * m, .205, 1.330))]
    for chain, top in ((FORE, "gogus"), (HIND, "sagri")):
        for i, (n, p) in enumerate(chain): BONES.append((n + side, chain[i - 1][0] + side if i else top, (p[0] * m, p[1], p[2])))
NAMES = [b[0] for b in BONES]; ROW = {n: i for i, n in enumerate(NAMES)}; UP = [ROW[b[1]] if b[1] else -1 for b in BONES]; REST = np.array([b[2] for b in BONES], float)
K.BONES, K.NAMES, K.ROW, K.UP, K.REST = BONES, NAMES, ROW, UP, REST
SPINE = ("sagri", "bel", "sirt", "gogus"); TAIL = ["kuyruk%d" % k for k in range(1, 6)]
def trunk_share(P): return links(P, ((0, -.95, 1.38), (0, -.24, 1.36), (0, .04, 1.34), (0, .34, 1.33), (0, .80, 1.32)), (.13, .13, .13))


def weigh(name, V, F):
    W = np.zeros((len(V), len(BONES)))
    if name.startswith("kulak"): W[:, ROW[name]] = 1; return W
    if name.startswith("goz"): W[:, ROW["bas"]] = 1; return W
    if "toynak" in name: W[:, ROW[name.replace("toynak", "tirnak").replace("arka", "")]] = 1; return W
    if name == "kuyruk":
        t = links(V, [BONES[ROW[n]][2] for n in TAIL] + [(0, -.95, .45)], (.06, .07, .08, .08)); near = step(-.76, -.86, V[:, 1])
        for k, n in enumerate(TAIL): W[:, ROW[n]] = t[:, k] * near
        W[:, ROW["sagri"]] += 1 - near; return W
    A = V * [0, 1, 1] + np.abs(V) * [1, 0, 0]; body = trunk_share(V); neck = links(V, ((0, .30, 1.10), (0, .64, 1.35), (0, .79, 1.475), (0, .97, 1.615), (0, 1.20, 1.79)), (.11, .085, .085), ((0, .8, .6), None, None)); neck[:, 1:] *= step(1.02, 1.28, V[:, 2])[:, None]; neck[:, 0] = 1 - neck[:, 1:].sum(1)
    for k, n in enumerate(SPINE): W[:, ROW[n]] = body[:, k] * neck[:, 0]
    for k, n in enumerate(("boyun1", "boyun2", "boyun3")): W[:, ROW[n]] = neck[:, k + 1]
    r, s, v = D.deep(V); near = np.flatnonzero((s > -.25) & (s < 1.1) & (np.abs(v) < .28)); h = np.zeros(len(V)); h[near] = step(.065, .006, far(V[near], D.head())); h = np.where((s > .42) & (s < 1.1) & (np.abs(v) < .16), 1, h); W *= (1 - h)[:, None]
    c = lip(s) - v; wide = np.interp(s, (.72, .90), (.040, .004)); j = step(-1, 1, c / wide) * step(.30, .72, s); W[:, ROW["cene"]] = h * j; W[:, ROW["bas"]] += h * (1 - j)
    if name == "bas": return smooth(W, edges(F), 2)
    q = (A - [.15, .54, 1.28]) @ D.turned(20) / [.13, .16, .27]; high, off = A[:, 2], A[:, 0]; blade = .72 * step(1.30, .50, np.linalg.norm(q, axis=1)) * step(.04, .13, off)
    for chain, model, wide, turn in ((FORE, D.FORE, (.10, .08, .034, .026, .016), None), (HIND, D.HIND, (.10, .042, .026, .016), (None, (0, -.75, -.66), None, None))):
        front = chain is FORE; joints = [p for _, p in chain]; last = np.array(joints[-1]); inner = links(A, joints + [tuple(last + [0, .03, -.09])], wide, turn); d = far(A, D.tube(model, n=60)); room = np.interp(high, (.84, 1.06), (.034 if front else .085, .11 if front else .15))
        m = step(room, .0, d) * (step(1.30, .98, high) * (1 - step(.66, .82, A[:, 1]) * step(.86, 1.02, high)) * np.maximum(step(.90, .80, high), step(.03, .11, off)) if front else step(1.46, 1.08, high) * np.maximum(step(.95, .80, high), step(.01, .09, off)))
        if front: m = np.maximum(m, blade)
        W *= (1 - m)[:, None]
        for sign, side in ((1, "_l"), (-1, "_r")):
            here = m * (V[:, 0] * sign > 0)
            for k, (n, _) in enumerate(chain): W[:, ROW[n + side]] += here * inner[:, k]
    E = edges(F); W = smooth(W, E, 10); used = np.flatnonzero(W.max(0) > 1e-4); soft_ = np.zeros_like(W); soft_[:, used] = smooth(W[:, used].astype(np.float32), E, 260); t = (step(.72, 1.02, V[:, 2]) * step(.98, .80, V[:, 1]))[:, None]; W = W * (1 - t) + soft_ * t; return W / W.sum(1)[:, None]          # kalça ve omuzda geniş geçiş, eklemlerde keskin


# ---------- hafif model: seyreltilmiş ağ, görsel yerleri, gölge, ağırlık
KEEP = {"beden": .17, "bas": .12, "kuyruk": .5, "kulak_l": .5, "kulak_r": .5, "goz_l": .6, "goz_r": .6}
THIN = {"horse_ortu": .16, "battal_leather": .22, "battal_hide": .30, "battal_board": .40, "battal_belt": .45, "battal_thread": .45}


def tri(F): return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def thin(V, F, ratio, UV=None):
    """Blender'ın seyreltmesi; köşe başına UV korunur."""
    me = bpy.data.meshes.new("t"); k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * k).astype(np.int32)); me.update(calc_edges=True)
    if UV is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.astype(np.float32).ravel())
    ob = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; m = ob.modifiers.new("d", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); me = ob.data
    A = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", A); G = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", G); out = [A.reshape(-1, 3).astype(float), G.reshape(-1, 3).astype(np.int64)]
    if UV is not None: U = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", U); out.append(U.reshape(-1, 3, 2).astype(float))
    bpy.data.objects.remove(ob); return out


def pit(V, F, b, rays=12, reach=.16):
    """Kuytu gölgesi."""
    k = np.arange(rays) + .5; phi = math.pi * (1 + 5 ** .5) * k; h = np.sqrt(1 - k / rays); Q = np.stack([np.cos(phi) * np.sqrt(1 - h * h), np.sin(phi) * np.sqrt(1 - h * h), h], 1); N = normals(V, F); A = np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = np.cross(A, N); x /= np.maximum(1e-9, np.linalg.norm(x, axis=1))[:, None]; y = np.cross(N, x); O = (V + N * .003).tolist(); W = (Q[None, :, :1] * x[:, None] + Q[None, :, 1:2] * y[:, None] + Q[None, :, 2:] * N[:, None]).tolist(); out = np.ones(len(V))
    for i, o in enumerate(O):
        for q in W[i]:
            r = b.ray_cast(o, q, reach)[3]
            if r is not None: out[i] -= (1 - r / reach) / rays
    return smooth(out[:, None], edges(F), 3)[:, 0]


def follow(V, rig, mat, skin):
    """Koşumun ağırlıkları."""
    W = np.zeros((len(V), len(BONES))); kd, S = skin; mid = V.mean(0); side = "_l" if mid[0] > 0 else "_r"
    if rig == "semer":
        if abs(mid[0]) > .28 and mid[2] < 1.25: W[:, ROW["uzengi" + side]] = 1; return W                 # üzengi kayışından sallanır
        t = step(1.36, 1.24, V[:, 2]) * (mat == "battal_belt"); W[:, ROW["uzengi" + side]] = t; W[:, ROW["sirt"]] = 1 - t; return W
    if rig == "govde":
        Q = trunk_share(V)
        for k, n in enumerate(SPINE): W[:, ROW[n]] = Q[:, k]
        return W
    if rig == "bas": W[:, ROW["bas"]] = 1; return W
    if rig == "ip": t = step(1.18, .56, V[:, 1]); W[:, ROW["bas"]] = 1 - t; W[:, ROW["gogus"]] = t; return W
    near = np.array([[(i, max(q, 1e-3)) for _, i, q in kd.find_n(p, 8)] for p in V.tolist()]); w = 1 / near[..., 1]; W = (S[near[..., 0].astype(int)] * (w / w.sum(1)[:, None])[..., None]).sum(1)
    for s in ("_l", "_r"):                                                                  # zırh ve kayış bacağa yarım uyar, gövdeye bağlı kalır
        for n, keep in (("kurek", .55), ("pazu", .60), ("onkol", .35), ("onincik", 0.)): i = ROW[n + s]; W[:, ROW["gogus"]] += W[:, i] * (1 - keep); W[:, i] *= keep
    if rig.startswith("pul:"): k = int(rig[4:]); W = np.repeat(W.reshape(-1, k, W.shape[1]).mean(1), k, 0)
    if rig == "plaka": W = np.broadcast_to(W.mean(0), W.shape).copy()
    return W


def light(folder):
    """Oyuna gidecek ağlar: a_hafif.npz."""
    from mathutils.kdtree import KDTree
    start = time.time(); z = np.load(folder + "/a_beden.npz"); k = np.load(folder + "/a_kosum.npz"); names = [q[:-2] for q in z.files if q.endswith("_v")]; out, made = {}, {}
    for n in names: made[n] = thin(z[n + "_v"], z[n + "_f"], KEEP[n]) if n in KEEP else [z[n + "_v"].astype(float), z[n + "_f"]]
    gear = [(str(m), str(r), k["v%d" % i].astype(float), k["f%d" % i], k["u%d" % i].astype(float), k["t%d" % i], k["a%d" % i]) for i, (m, r) in enumerate(zip(k["mat"], k["rig"]))]; T, G, c = [], [], 0
    for v, f in list(made.values()) + [(g[2], g[3]) for g in gear]: T.append(v); G.append(tri(f) + c); c += len(v)
    b = tree(np.concatenate(T), np.concatenate(G)); hold = []; print("AGLAR %.0f sn" % (time.time() - start), flush=True)
    for n, (v, f) in made.items(): a, q, w = H.photo(v, normals(v, f), n); W = weigh(n, v, f); out.update({"%s_%s" % (n, t): x for t, x in zip("vfabwgs", (v, f, a, q, w, pit(v, f, b), W))}); hold += [(v, W)] if n in ("beden", "bas") else []
    print("AGIRLIK %.0f sn" % (time.time() - start), flush=True); P = np.concatenate([p for p, _ in hold]); S = np.concatenate([w for _, w in hold]); kd = KDTree(len(P)); total = sum(len(tri(f)) for _, f in made.values())
    for i, p in enumerate(P.tolist()): kd.insert(p, i)
    kd.balance(); keep = []
    for i, (mat, rig, v, f, u, t, a) in enumerate(gear):
        if mat in THIN and len(v) > 400:
            v0, a0, t0 = v, a, t; v, f, u = thin(v, f, THIN[mat], u); q = KDTree(len(v0))
            for j, p in enumerate(v0.tolist()): q.insert(p, j)
            q.balance(); j = np.array([q.find(p)[1] for p in v.tolist()]); a, t = a0[j], t0[j]
        keep.append((mat, rig)); total += len(tri(f)); out.update({"k%d_%s" % (i, n): x for n, x in zip("vfutas", (v, f, u, t, a, follow(v, rig, mat, (kd, S))))})
    np.savez_compressed(folder + "/a_hafif.npz", names=np.array(names), mat=np.array([m for m, _ in keep]), rig=np.array([r for _, r in keep]), **{n: (x.astype(np.float32) if x.dtype.kind == "f" else x) for n, x in out.items()}); print("HAFIF %d ucgen %.0f sn" % (total, time.time() - start), flush=True)


# ---------- hareket
LEGS = {"arka_l": (HIND, 1, 0., .185, .115), "arka_r": (HIND, -1, .135, .185, .165), "on_l": (FORE, 1, .375, .190, -.010), "on_r": (FORE, -1, .525, .190, .050)}      # basış anı (döngü payı), yerde kalış, basışın ortası; önder bacak daha ileri basar


def swing(u, front):
    """Havadaki toynak: (yerin payı 0-1 ve taşması, yükseklik, tırnak eğimi, bilek açısı, bükülme)."""
    m = -1.7; go = (3 * u ** 2 - 2 * u ** 3) + m * (u ** 3 - 2 * u ** 2 + u) * .55 + m * (u ** 3 - u ** 2) * .75
    if front: return go, np.interp(u, (0, .10, .25, .45, .62, .80, .92, 1), (0, .13, .40, .60, .52, .25, .07, 0)), np.interp(u, (0, .10, .28, .50, .68, .85, 1), (-48, -86, -138, -120, -62, -6, 7)), np.interp(u, (0, .10, .28, .50, .68, .85, 1), (-34, -78, -128, -108, -52, -10, 0)), np.interp(u, (0, .12, .32, .52, .72, .9, 1), (.05, .45, .95, 1, .55, .12, 0))
    return go, np.interp(u, (0, .10, .28, .48, .66, .84, 1), (0, .14, .38, .46, .34, .13, 0)), np.interp(u, (0, .12, .30, .52, .72, .88, 1), (-52, -88, -112, -72, -26, 2, 6)), np.interp(u, (0, .12, .30, .52, .72, .88, 1), (-40, -78, -96, -58, -18, 0, 0)), np.interp(u, (0, .12, .32, .52, .72, .9, 1), (0, .45, .95, 1, .6, .15, 0))


def curveful(f, u, *a):
    """Köşeli anahtarları yumuşatır."""
    w = np.array([1, 4, 6, 4, 1.]) / 16; q = [f(min(1., max(0., u + d * .035)), *a) for d in range(-2, 3)]; mix = [sum(c * p[i] for c, p in zip(w, q)) for i in range(len(q[0]))]; ends = f(u, *a); t = step(0, .10, min(u, 1 - u)); return [e * (1 - t) + v * t for e, v in zip(ends, mix)]


def gallop(f):
    """Döngünün f. karesi: gövde dönüşleri, kök yeri, bacakların işi."""
    p = f / FRAMES; w = lambda at_: math.cos(2 * math.pi * (p - at_)); w2 = lambda at_: math.cos(4 * math.pi * (p - at_)); deg = math.radians; L = {}
    pitch, tuck = 3.6 * w(.10), 8.5 * w(.93); L["sagri"] = rz(deg(1.6 * w(.05))) @ ry(deg(1.8 * w(.10))) @ rx(deg(pitch + tuck)); L["bel"] = rx(deg(-.50 * tuck)); L["sirt"] = rx(deg(-.32 * tuck)); L["gogus"] = rz(deg(-1.6 * w(.05))) @ ry(deg(-1.5 * w(.15))) @ rx(deg(-.18 * tuck))
    nod = 6.5 * w(.12) - 13
    for b, k in (("boyun1", .42), ("boyun2", .33), ("boyun3", .25)): L[b] = rx(deg(k * nod))
    L["bas"] = rx(deg(11 - .75 * 6.5 * w(.16) - .30 * pitch)); L["cene"] = rx(deg(-5 - 2 * w(.4)))
    for m, s in ((1, "_l"), (-1, "_r")): L["kulak" + s] = rx(deg(34 + 5 * w(.3))) @ ry(deg(m * (7 + 2 * w2(.1)))); L["uzengi" + s] = rx(deg(-7 + 15 * w(.75 + .05 * m))) @ ry(deg(-m * (7 + 6 * w(.55))))
    for k, n in enumerate(TAIL): L[n] = rx(deg((-33, -21, -11, -5, 0)[k] + (6, 8, 10, 11, 12)[k] * w(.35 + .13 * k))) @ ry(deg((2, 3, 5, 6, 7)[k] * math.sin(2 * math.pi * (p - .15 * k))))
    legs = {}
    for key, (chain, m, land, duty, mid) in LEGS.items():
        q = (p - land) % 1.; long = SPEED * LOOP * duty; front = chain is FORE
        if q < duty: u = q / duty; legs[key] = ("yer", mid + long * (.5 - u), 0., deg(7 * (1 - soft(u / .18)) - 48 * soft((u - .72) / .28)), deg((25 if front else 21) * math.sin(math.pi * min(1, u / .86)) * (1 - soft((u - .72) / .28)) - (34 if front else 40) * soft((u - .72) / .28)), 0.)
        else: go, high, tilt, fold, b = curveful(swing, (q - duty) / (1 - duty), front); legs[key] = ("yer", mid + long * (go - .5), high, deg(tilt), deg(fold), b)
    return L, np.array([.006 * w(.3), 0., -.050 + .045 * w(.87)]), legs


def rear(f):
    """Şaha kalkış: arka toynaklar yere saplanır, göğüs kalkar, ön ayaklar havayı döver, sonra iner."""
    t = f / FPS; deg = math.radians; up = soft((t - .06) / .40) * (1 - soft((t - .84) / .42)); brace = bump(t, -.18, .30); shake = up * math.sin(2 * math.pi * 1.9 * (t - .30)); L = {}; pitch = 47 * up - 7 * brace
    L["sagri"] = rx(deg(pitch + 10 * brace)); L["bel"] = rx(deg(4 * up - 5 * brace)); L["sirt"] = rx(deg(4 * up - 3 * brace)); L["gogus"] = rx(deg(3 * up - 2 * brace))
    for b, k in (("boyun1", .42), ("boyun2", .33), ("boyun3", .25)): L[b] = rz(deg(k * 12 * up * math.sin(2.4 * t + .6))) @ rx(deg(k * (-19 * up + 8 * brace + 6 * shake)))
    neigh = up * (.75 + .25 * math.sin(2 * math.pi * 6 * t)); L["bas"] = rz(deg(9 * up * math.sin(3.1 * t))) @ rx(deg(-20 * up - 7 * shake + 5 * brace)); L["cene"] = rx(deg(-2 - 17 * neigh))
    for m, s in ((1, "_l"), (-1, "_r")): L["kulak" + s] = rx(deg(12 + 16 * up)) @ ry(deg(m * 6)); L["uzengi" + s] = rx(deg(-pitch * .85 + 9 * math.sin(7 * t + m) * (1 - .5 * up))) @ ry(deg(-m * 5 * up))
    for k, n in enumerate(TAIL): L[n] = rx(deg((-24, -14, -4, 4, 6)[k] * (1 - up) - (8, 10, 6, 2, 0)[k] * up - pitch * (.35, .20, .10, 0, 0)[k] + 7 * math.sin(6 * t - .8 * k))) @ ry(deg(8 * math.sin(5.2 * t - .7 * k)))
    legs = {"arka_l": ("yer", .24 * 1., 0., 0., deg(9 * up), 0.), "arka_r": ("yer", .10, 0., 0., deg(9 * up), 0.)}
    for key, lag, r in (("on_l", 0., .06), ("on_r", .26, -.06)):
        beat = .5 + .5 * math.sin(2 * math.pi * (1.9 * t - lag)); a = pitch * .9; free = [deg(q) for q in (a * .55 + 8 * up, a * .55 + (30 + 12 * beat) * up, a * .35 + (50 + 22 * beat) * up, a * .30 - (46 + 48 * (1 - beat)) * up, a * .3 - (72 + 50 * (1 - beat)) * up, a * .3 - (86 + 50 * (1 - beat)) * up)]; legs[key] = ("bos", up, free, r)
    return L, np.array([0., -.05 * brace - .10 * up, -.035 - .10 * brace - .13 * up]), legs


def solve(L, move, legs):
    """Bütün kemiklerin dönüşü ve yeri; en büyük bacak sapması."""
    R, P = np.zeros((len(BONES), 3, 3)), np.zeros((len(BONES), 3)); R[0] = np.eye(3); worst = 0.; deg = math.radians
    for b, (name, _, _) in enumerate(BONES[1:], 1): u = UP[b]; P[b] = P[u] + R[u] @ (REST[b] - REST[u]) + (move if name == "sagri" else 0); R[b] = R[u] @ L.get(name, np.eye(3))
    for key, (chain, m, _, _, _) in LEGS.items():
        side = "_l" if m > 0 else "_r"; ids = [ROW[c + side] for c, _ in chain]; rest = REST[ids]; u = UP[ids[0]]; top = P[u] + R[u] @ (rest[0] - REST[u]); seg = np.diff(rest[:-1], axis=0)[:, 1:]; job = legs[key]; front = chain is FORE; tie = ((2, 3, 9., 0.),) if front else ((0, 2, 5., 0.),)
        def ground(spot, high, tilt, fold, b):
            toe, heel = rest[-1][1] + .105, rest[-1][1] - .040; pivot = np.array([rest[-1][0], toe if tilt < 0 else heel, 0.]); share = 1 - soft(high / .12); base = pivot * share + rest[-1] * (1 - share); C = base + rx(tilt) @ (rest[-1] - base) + [0, spot, high]; J = C + rx(fold) @ (rest[-2] - rest[-1]); a0, a1 = rest[-2] - rest[0], J - top; lean = math.atan2(a1[1], -a1[2]) - math.atan2(a0[1], -a0[2])
            if front: a, miss = settle(top[1:], J[1:], seg, (.42 * lean + deg(4) * b, .90 * lean + deg(26) * b, lean + deg(46) * b, lean - deg(66) * b), (3., 1.0, 1.2, 1.0), ((2, 3, 9. * (1 - b) ** 2, 0.),))
            else: a, miss = settle(top[1:], J[1:], seg, (.62 * lean + deg(12) * b, .95 * lean - deg(34) * b, .95 * lean + deg(34) * b), (9., 1., 1.), ((0, 2, 1.2 * (1 - b), 0.),))
            slant = -math.asin(np.clip(((C - rest[-1])[0] - (top - rest[0])[0]) / np.linalg.norm(a1), -.3, .3)); return list(a) + [fold, tilt], slant, miss
        if job[0] == "yer": a, slant, miss = ground(*job[1:]); worst = max(worst, miss)
        else: a0, slant, _ = ground(job[3], 0., 0., 0., 0.); t = job[1]; q = soft(min(1., t / .22)); a = [x * (1 - q) + y * q for x, y in zip(a0, job[2])]; slant *= 1 - q
        roll = ry(slant); tilt_only = job[0] == "yer"
        for k, b in enumerate(ids): P[b] = top if k == 0 else P[ids[k - 1]] + R[ids[k - 1]] @ (REST[b] - REST[ids[k - 1]]); R[b] = (np.eye(3) if tilt_only and k >= len(ids) - 2 else roll) @ rx(a[k])
    return R, P, worst


def clip(name):
    """(R, P, süre, basış anları)"""
    n = FRAMES + 1 if name == "dortnal" else int(round(REAR * FPS)) + 1; rows = [solve(*(gallop(f % FRAMES) if name == "dortnal" else rear(f))) for f in range(n)]; print("%s %d kare, en buyuk bacak sapmasi %.1f mm" % (name.upper(), n, max(r[2] for r in rows) * 1000), flush=True); return np.stack([r[0] for r in rows]), np.stack([r[1] for r in rows])


def dressed(folder):
    """Önizleme parçaları: (V, F, renk, ağırlık)."""
    from horse_tack import PAINT
    z = np.load(folder + "/a_hafif.npz"); out = []
    for n in z["names"]: out.append((z[n + "_v"].astype(float), z[n + "_f"], H.shade(folder, str(n), z) * (.35 + .65 * z[n + "_g"])[:, None], z[n + "_s"].astype(float)))
    V, F, C, S, c = [], [], [], [], 0
    for i, m in enumerate(z["mat"]): v = z["k%d_v" % i].astype(float); V.append(v); F.append(tri(z["k%d_f" % i]) + c); C.append(np.outer(.35 + .65 * z["k%d_a" % i], PAINT[str(m)])); S.append(z["k%d_s" % i].astype(float)); c += len(v)
    return out + [(np.concatenate(V), np.concatenate(F), np.concatenate(C), np.concatenate(S))]


def reel(folder, look):
    """İki hareketin kareleri, yandan ve çapraz."""
    parts = dressed(folder); start = time.time()
    for name, shots in (("dortnal", [(f, 90) for f in range(0, FRAMES, 3)] + [(4, 25), (15, 25), (20, 140)]), ("saha", [(f, 90) for f in (0, 12, 24, 36, 52, 66)] + [(34, 30)])):
        R, P = clip(name)
        for f, turn in shots: pose = [(bend(v, s, R[f], P[f]), q, c) for v, q, c, s in parts]; D.show(pose, look, [("/%s_%02d_%d" % (name, f, turn), (0, .10, 1.05 if name == "dortnal" else 1.35), 3.3 if name == "dortnal" else 3.8, (560, 420), ((turn, 4),))])
    print("KARELER %.0f sn" % (time.time() - start), flush=True)


SLOT = {"beden": "horse_coat", "bas": "horse_coat", "kuyruk": "horse_coat", "kulak": "horse_coat", "goz": "horse_eye", "ontoynak": "horse_hoof", "arkatoynak": "horse_hoof"}


def export(folder):
    """Kemikli model ve iki klip: Askar.glb. UV0 yandan, UV1 önden/arkadan görünüş; köşe renginin kırmızısı yanın payı, yeşili kuytu gölgesi."""
    from mathutils import Matrix, Vector
    start = time.time(); z = np.load(folder + "/a_hafif.npz"); items = []; full = lambda x: x.astype(float); flip = lambda q: q * [1, -1] + [0, 1]
    for n in map(str, z["names"]):
        V, F = full(z[n + "_v"]), z[n + "_f"]; C = np.sqrt(np.clip(H.shade(folder, n, z), 0, 1)) if n.startswith("goz") else np.stack([z[n + "_w"], z[n + "_g"], 0 * z[n + "_g"]], 1); items.append((SLOT[n.split("_")[0]], V, F, flip(full(z[n + "_a"]))[F], flip(full(z[n + "_b"]))[F], full(C), full(z[n + "_s"])))
    for i, m in enumerate(z["mat"]): g = lambda k: z["k%d_%s" % (i, k)]; V, F = full(g("v")), g("f"); items.append((str(m), V, F, full(g("u")), np.zeros((len(F), F.shape[1], 2)), np.stack([full(g("t")), np.full(len(V), .30), full(g("a"))], 1), full(g("s"))))
    bpy.ops.wm.read_factory_settings(use_empty=True); made = []; total = 0; col = bpy.context.collection
    for i, (mat, V, F, A, B, C, w) in enumerate(items):
        me = bpy.data.meshes.new("p%d" % i); G = F[:, ::-1]; k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * [1, -1, 1]).astype(np.float32).ravel()); me.loops.add(G.size); me.loops.foreach_set("vertex_index", G.astype(np.int32).ravel()); me.polygons.add(len(G)); me.polygons.foreach_set("loop_start", (np.arange(len(G)) * k).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(G), bool)); me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); me.update(calc_edges=True)
        for name, uv in (("UVMap", A), ("UVOn", B)): me.uv_layers.new(name=name).data.foreach_set("uv", uv[:, ::-1].astype(np.float32).ravel())
        c = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="POINT"); c.data.foreach_set("color", np.concatenate([straight(C), np.ones((len(V), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = c; ob = bpy.data.objects.new("p%d" % i, me); col.objects.link(ob); q = np.round(w, 3)
        for b in np.flatnonzero(q.max(0) > .004):
            g = ob.vertex_groups.new(name=NAMES[b]); order = np.argsort(q[:, b], kind="stable"); val, first = np.unique(q[order, b], return_index=True)
            for x, ids in zip(val, np.split(order, first[1:])):
                if x > .004: g.add(ids.tolist(), float(x), "REPLACE")
        total += len(F) * (k - 2); made.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in made: ob.select_set(True)
    bpy.context.view_layer.objects.active = made[0]; bpy.ops.object.join(); body = bpy.context.object; body.name = body.data.name = "Askar"; S = np.array([1, -1, 1.]); arm = bpy.data.armatures.new("askar"); rig = bpy.data.objects.new("askar", arm); col.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    for n, up, p in BONES: e = arm.edit_bones.new(n); e.head = Vector(np.array(p) * S); e.tail = e.head + Vector((0, 0, .05)); e.parent = arm.edit_bones[up] if up else None
    bpy.ops.object.mode_set(mode="OBJECT"); body.parent = rig; body.modifiers.new("iskelet", "ARMATURE").object = rig; scene = bpy.context.scene; scene.render.fps = FPS; rest = {n: np.array(arm.bones[n].matrix_local) for n in NAMES}; mirror = np.diag(S); far_ = 0
    for name in ("dortnal", "saha"):
        R, P = clip(name); rig.animation_data_create(); rig.animation_data.action = bpy.data.actions.new("Askar_" + name); far_ = max(far_, len(R) - 1)
        for f in range(len(R)):
            pose = {}
            for b, n in enumerate(NAMES):
                M = np.eye(4); M[:3, :3] = mirror @ R[f, b] @ mirror @ rest[n][:3, :3]; M[:3, 3] = P[f, b] * S; pose[n] = M; up = BONES[b][1]; base = pose[up] @ np.linalg.inv(rest[up]) @ rest[n] if up else rest[n]; pb = rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"; q = Matrix((np.linalg.inv(base) @ M).tolist()); pb.matrix_basis = q; pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
        act = rig.animation_data.action; rig.animation_data.action = None; track = rig.animation_data.nla_tracks.new(); track.name = "Askar_" + name; track.strips.new("Askar_" + name, 0, act)
    scene.frame_start, scene.frame_end = 0, far_; bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; path = folder + "/Askar.glb"
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_tangents=False, export_apply=False, export_vertex_color="ACTIVE", export_image_format="NONE", export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_skins=True, export_all_influences=True, export_optimize_animation_size=False, export_def_bones=False, export_morph=False)
    beats = sorted(round(leg[2] * LOOP, 3) for leg in LEGS.values()); json.dump({"steps": beats, "loop": LOOP, "rear": REAR, "fps": FPS}, open(folder + "/askar_yol.json", "w")); print("CIKTI %.1f MB, %d ucgen, %d kemik, %s | %.0f sn" % (os.path.getsize(path) / 1e6, total, len(BONES), ",".join(m.name for m in body.data.materials), time.time() - start), flush=True)


def sheet(look, names, wide, out):
    """Önizleme karelerini tek görselde toplar."""
    a = []
    for n in names: i = bpy.data.images.load(look + "/" + n); w, h = i.size; p = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(p); p = p.reshape(h, w, 4)[::-1]; a.append(p[..., :3] * p[..., 3:] + .62 * (1 - p[..., 3:])); bpy.data.images.remove(i)
    while len(a) % wide: a.append(np.zeros_like(a[0]))
    H.save(look + "/" + out, np.clip(np.concatenate([np.concatenate(a[i:i + wide], 1) for i in range(0, len(a), wide)]), 0, 1))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; folder, job = args[0], args[1]; look = args[2] if len(args) > 2 else None
    if job == "hafif": light(folder)
    if job == "cikti": export(folder)
    if job == "kos":
        reel(folder, look); have = sorted(os.listdir(look)); sheet(look, [n for n in have if n.startswith("dortnal_")], 4, "kosu.png"); sheet(look, [n for n in have if n.startswith("saha_")], 4, "saha.png")
