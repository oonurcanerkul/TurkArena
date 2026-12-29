"""Eşekteki Hoca'nın kostümü. Oyundaki etek zincirleri bu oturuşa yetmez: cübbe, entari ve yenler burada kumaş benzetimiyle semerin, uylukların ve kolların üstüne dökülür,
sonra gövdenin kemiklerine sabit bağlanır. Dikiş, malzeme yuvaları ve kemik listesi HocaKostum ile aynıdır; yalnız yerler, ağırlıklar ve kuytu gölgesi değişir.
Hesap "semer uzayı"nda yapılır: eşeğin sırt kemiği durağan yerinde durur (metre; X hayvanın solu, Y önü, Z yukarı). Hoca orada -Y'ye bakar.
Kullanım: blender -b --factory-startup -P Art/hoca_ride.py -- <çalışma klasörü> <iş> [seçenek ...]          işler sırayla: kalip, yama, entari, cubbe, bagla; denetim: olc, bak <önizleme klasörü> [eski]
Ortam değişkenleri: BASTON (HocaCane.glb; yoksa düz çubuk çarpışır), önizleme için KAVUK (HocaKavuk.glb), DOKU (doku klasörleri), ANLAR ("1.0,3.7"), YAN ("oyun,yan,etek")."""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import donkey_rig as D
import moves as M
from tailor import RNG, Body, Field, blur, carve, compact, edges, normals, rims, smooth, solid, step, tree

BEAST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ara_esek")
FPS = 30
SHOTS = (1.0, 2.5, 3.7)                                                                    # kumaşın yerleştiği anlar: yolda, dönerken, selamda
RISE, LEGS, ARMS = (26, 54), (1, 30), (22, 50)                                             # benzetimde semerin yükseldiği, bacakların açıldığı ve kolların geldiği kareler
KEYS = ((78, 1.0), (84, 1.5), (90, 2.0), (95, 2.5), (108, 2.5), (113, 2.9), (118, 3.3), (122, 3.7))             # (kare, hareketin anı): kollar gerçek yolundan geçer
TAKE = (78, 108, 140)                                                                      # SHOTS için kumaşın alındığı kareler
CANE = (54, 66)                                                                            # baston kumaş yerleşince yukarıdan iner
LOWER = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"] + [b + s for s in ("_l", "_r") for b in ("thigh", "calf", "foot", "ball")]
DRIVE = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04"] + [b + s for s in ("_l", "_r") for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot")]


def turned(q):
    """Dördey -> dönüş matrisi."""
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def solids(q, t):
    out = np.zeros(np.shape(q)[:-1] + (4, 4)); out[..., :3, :3] = turned(q); out[..., :3, 3] = t; out[..., 3, 3] = 1; return out


class Rider:
    """Hoca'nın giriş duruşu: her an için kemiklerin deri dönüşümü (metre)."""
    def __init__(s, folder, beast=BEAST):
        bones = json.load(open(folder + "/iskelet.json")); s.names = [b[0] for b in bones]; s.at = {n: i for i, n in enumerate(s.names)}; s.up = [b[1] for b in bones]; L = np.array([b[2] for b in bones], float); s.t, s.q = L[:, :3] / 100, L[:, 3:]
        clip = json.load(open(folder + "/hoca_hareket.json")); s.ids = np.array([s.at[n] for n in clip["bones"]]); c = clip["clips"]["Intro"]; s.ct, s.cq, s.curves, s.n = np.array(c["t"]) / 100, np.array(c["q"]), c["curves"], c["frames"]; s.rest = s.chain(s.t, s.q); s.back = np.linalg.inv(s.rest)
        y = np.load(beast + "/e_yuru.npz"); s.R, s.P = y["r"], y["p"]; s.spine = D.ROW["sirt"]

    def chain(s, t, q):
        A = solids(q, t); W = np.zeros_like(A)
        for i, p in enumerate(s.up): W[i] = A[i] if p < 0 else W[p] @ A[i]
        return W

    def saddle(s, t):
        """Durağan eşekten sahneye: semerin o anki yeri."""
        f = int(round(t * FPS)); m = np.eye(4); m[:3, :3] = s.R[f, s.spine]; m[:3, 3] = s.P[f, s.spine] - m[:3, :3] @ D.REST[s.spine]; return m

    def world(s, t, share=1., reach=None):
        """Kemiklerin yeri, semer uzayında. share 0: aynı kalçada ayakta duran beden, 1: o andaki oturuş; reach aynısı kollar için."""
        f = int(round(t * FPS)); lt, lq = s.t.copy(), s.q.copy(); a, b = s.q[s.ids], s.cq[f]; k = np.array([share if reach is None or s.names[i] in LOWER else reach for i in s.ids]); lq[s.ids] = np.stack([M.slerp(u, v, w) for u, v, w in zip(a, b, k)]); lt[s.ids] = s.t[s.ids] + (s.ct[f] - s.t[s.ids]) * k[:, None]
        for n in ("root", "pelvis"): i = list(s.ids).index(s.at[n]); lq[s.at[n]], lt[s.at[n]] = s.cq[f][i], s.ct[f][i]
        return np.linalg.inv(s.saddle(t)) @ s.chain(lt, lq)

    def lead(s, name):
        """Kemiği sürükleyen ana kemik (ikizler ve düzelticiler ona sabittir)."""
        i = s.at.get(name, s.at["pelvis"])
        while i >= 0 and s.names[i] not in DRIVE: i = s.up[i]
        return s.names[i] if i >= 0 else "pelvis"

    def skin(s, t, share=1., reach=None): return s.world(t, share, reach) @ s.back

    def cane(s, t):
        """Bastonun yeri (ArenaAnimInstance.cpp ile aynı): avuç, Grip, Spin, Tip."""
        f = int(round(t * FPS)); g, spin, tip = (s.curves[k][f] for k in ("Grip", "Spin", "Tip")); q = M.mul(M.turn((0, 0, 1), tip), M.turn((0, 1, 0), spin)); return s.world(t)[s.at["hand_r"]] @ solids(q, (np.array([-7.0, 2.9, 0.]) + M.rot(q, (0, 0, -g))) / 100)


def bend(P, wi, ww, A):
    """Doğrusal deri: A kemik dönüşümleri."""
    out = np.zeros((len(P), 3))
    for a in range(0, len(P), 40000): m = np.einsum("ij,ijkl->ikl", ww[a:a + 40000], A[wi[a:a + 40000]][:, :, :3]); out[a:a + 40000] = np.einsum("ikl,il->ik", m[:, :, :3], P[a:a + 40000]) + m[:, :, 3]
    return out


# ---------- dikilmiş kostüm
class Sewn:
    """kostum.blend ve kostum_kemik.bin: noktalar (metre), ağırlıklar, yüzler, malzeme, bağlı parçalar."""
    def __init__(s, folder, file="kostum"):
        from hoca_dress import pairs
        bpy.ops.wm.open_mainfile(filepath=folder + "/%s.blend" % file); s.ob = next(o for o in bpy.data.objects if o.type == "MESH"); me = s.ob.data; raw = open(folder + "/%s_kemik.bin" % file, "rb").read(); n = s.n = int.from_bytes(raw[:4], "little"); s.v = np.frombuffer(raw, np.float32, 3 * n, 4).reshape(n, 3) / 100.; s.v = s.v.astype(float); s.wi = np.frombuffer(raw, np.uint16, 8 * n, 4 + 12 * n).reshape(n, 8).astype(int); s.ww = np.frombuffer(raw, np.float32, 8 * n, 4 + 28 * n).reshape(n, 8).astype(float)
        s.head = json.load(open(folder + "/kostum_kemik.json")); s.bones = s.head["bones"]; m = len(me.polygons); mi, ls, lt = (np.empty(m, np.int32) for _ in range(3)); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
        s.mi, s.ls, s.lt, s.lv = mi, ls, lt, lv; s.slots = [q.name for q in me.materials]; s.mat = np.zeros(n, int); s.mat[lv] = np.repeat(mi, lt); s.E = pairs(lv, ls, lt); a = lv[ls][:, None]; k = np.arange(m); T = np.stack([lv[ls], lv[ls + 1], lv[ls + 2]], 1); four = lt == 4; s.T = np.concatenate([T, np.stack([lv[ls[four]], lv[ls[four] + 2], lv[ls[four] + 3]], 1)])[:, ::-1]; s.Tm = np.concatenate([mi, mi[four]])
        top = np.arange(n)
        while True:
            a, b = top[s.E[:, 0]], top[s.E[:, 1]]
            if (a == b).all(): break
            low = np.minimum(a, b); np.minimum.at(top, a, low); np.minimum.at(top, b, low); top = top[top[top]]
        s.part = top; s.size = np.bincount(top, minlength=n)[top]; pel = s.bones.index("pelvis"); s.solid = np.array([pel if q.startswith(("etek_", "cubbe_")) else i for i, q in enumerate(s.bones)])          # zincir kemiği yoksa kalça

    def of(s, *names): return np.isin(s.mat, [s.slots.index(q) for q in names])

    def moved(s, rider, t, share=1., rows=None):
        A = rider.skin(t, share)[[rider.at.get(b, rider.at["pelvis"]) for b in s.bones]]; rows = slice(None) if rows is None else rows; return bend(s.v[rows], s.solid[s.wi[rows]], s.ww[rows], A)


def nearest(at, P, K, reach=9.):
    """P'nin her noktasına en yakın K komşu ve uzaklıkları."""
    kd = KDTree(len(at)); [kd.insert(p, i) for i, p in enumerate(at.tolist())]; kd.balance(); got = [kd.find_n(p, K) for p in P.tolist()]; return np.array([[g[1] for g in q] for q in got]), np.array([[g[2] for g in q] for q in got])


def few(W, k=8):
    top = np.argpartition(-W, k - 1, 1)[:, :k]; v = np.take_along_axis(W, top, 1); return top, v / v.sum(1)[:, None]


def thin(V, F, count):
    """Ağı count noktaya indirir (üçgen)."""
    me = bpy.data.meshes.new("t"); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m = o.modifiers.new("d", "DECIMATE"); m.ratio = count / len(V); m.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", P); e.calc_loop_triangles(); T = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get("vertices", T); bpy.data.objects.remove(o); V, F, _ = compact(P.reshape(-1, 3).astype(float), T.reshape(-1, 3)); return V, F


def bodyweights(folder, body):
    """body.fbx'in deri ağırlıkları: yoğun tablo ve kemik adları."""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=folder + "/body.fbx"); src = next(o for o in bpy.data.objects if o.type == "MESH"); names = [g.name for g in src.vertex_groups]; W = np.zeros((len(body.v), len(names)))
    for v in src.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    return W / np.maximum(1e-6, W.sum(1))[:, None], names


# ---------- kalıp: çarpışma yüzeyleri ve seyrek kumaşlar
LO, HI = (-.52, -.80, .46), (.52, .72, 1.62)


def donkeyfield(f, t, rider, fur=.011):
    """Eşek, semer, heybe: işaretli uzaklık. Açık deride tüyün payı eklenir."""
    made = D.parts(BEAST); W = D.weights(BEAST, made); k = int(round(t * FPS)); back = np.linalg.inv(rider.saddle(t)); V = D.bend(made["beden"][0], W["beden"], rider.R[k], rider.P[k]) @ back[:3, :3].T + back[:3, 3]; skin = f.of(V, three(made["beden"][1]), .06) - fur; gear = np.full(tuple(f.n), 1., np.float32)
    for mat, rig, v, F, *_ in D.worn(BEAST):
        if mat in ("donkey_wood", "donkey_felt", "donkey_cul", "donkey_sack", "donkey_heybe") and v[:, 1].max() < .6: gear = np.minimum(gear, np.abs(shell(f, v, F)) - (.003 if fur else .001))
    return solid(np.minimum(skin, gear))


def three(F): return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def shell(f, V, F, band=.05):
    import openvdb as vdb
    kw = {"triangles": F.astype(np.uint32)} if F.shape[1] == 3 else {"quads": F.astype(np.uint32)}; g = vdb.FloatGrid.createLevelSetFromPolygons(V.astype(np.float32), transform=f.t, halfWidth=band / f.h, **kw); a = np.empty(tuple(f.n), np.float32); g.copyToArray(a, ijk=tuple(int(q) for q in f.i0)); return a


def moulds(folder):
    """Çarpışma yüzeyleri ve kumaşların seyrek hali: k_esek_kalip.npz."""
    start = time.time(); body = Body(folder); BW, bn = bodyweights(folder, body); np.savez_compressed(folder + "/k_esek_beden.npz", w=BW.astype(np.float32), n=bn); sewn = Sewn(folder); r = Rider(folder); out = {}; index = [r.at.get(b, r.at["pelvis"]) for b in bn]; full = np.zeros((len(body.v), len(r.names)))
    for j, i in enumerate(index): full[:, i] += BW[:, j]
    cw = np.zeros((sewn.n, len(r.names))); to = np.array([r.at.get(b, r.at["pelvis"]) for b in sewn.bones])
    for j in range(8): np.add.at(cw, (np.arange(sewn.n), to[sewn.wi[:, j]]), sewn.ww[:, j])
    sal = sewn.of("hoca_salvar"); ent = np.load(folder + "/k_entari.npz"); f = Field((-.60, -.30, -.03), (.60, .36, 1.56), .010); bare = np.minimum(f.of(body.v, body.f, .06), f.of(body.hv, body.hf, .06)); T = sewn.T[sewn.mat[sewn.T[:, 0]] == sewn.slots.index("hoca_salvar")]; SV, SF, _ = compact(sewn.v, T); trouser = f.of(SV, SF, .06); inner = np.minimum(bare, trouser)
    X = np.broadcast_to(np.abs(f.x), inner.shape); z = np.broadcast_to(f.z, inner.shape); dress = f.of(ent["v"], three(ent["f"]), .06); T = sewn.T[sewn.mat[sewn.T[:, 0]] == sewn.slots.index("hoca_sash")]; T = T[sewn.size[T[:, 0]] > 9000]; SV, SF, _ = compact(sewn.v, T); sash = np.abs(shell(f, SV, SF)) - .003; outer = np.minimum(inner, np.where((z > .93) | ((X > .24) & (z > .84)), np.minimum(dress, sash), 1.)); outer = solid(outer)
    pool = np.concatenate([body.v, sewn.v[sal]]); PW = np.concatenate([full, cw[sal]])
    for name, a, count in (("ic", inner, 9000), ("dis", outer, 11000)):
        V, F = f.skin(blur(a, 1)); V, F = thin(V, F, count); ids, d = nearest(pool, V, 5); g = 1 / np.maximum(d, .004) ** 2; g /= g.sum(1)[:, None]; w = np.einsum("ij,ijk->ik", g, PW[ids]); w = smooth(w, edges(F), 3); i, w = few(w); out.update({name + "_v": V, name + "_f": F, name + "_i": i, name + "_w": w}); print("DUVAR %s %d nokta" % (name, len(V)), flush=True)
    coat = sewn.of("hoca_coat") & (sewn.size > 40000); robe = sewn.of("hoca_entari") & (sewn.size > 9000); T = sewn.T[coat[sewn.T].all(1)]; CV, CF, _ = compact(sewn.v, T); CV, CF = thin(CV, CF, 15000); m = len(ent["f"]) // 4; EF = np.stack([ent["f"][k * m:(k + 1) * m, 0] for k in range(4)], 1); EV, EF, _ = compact(ent["v"], EF); EV, EF = thin(EV, EF, 13000)
    for name, V, F, src in (("c", CV, CF, coat), ("e", EV, EF, robe)):
        rows = np.flatnonzero(src); ids, d = nearest(sewn.v[rows], V, 4); g = 1 / np.maximum(d, .001) ** 2; g /= g.sum(1)[:, None]; w = np.einsum("ij,ijk->ik", g, cw[rows][ids]); w = smooth(w, edges(F), 2); i, w = few(w); out.update({name + "_v": V, name + "_f": F, name + "_i": i, name + "_w": w}); print("KUMAS %s %d nokta %d ucgen, kenar %s" % (name, len(V), len(F), [len(l) for l in rims(F)]), flush=True)
    t = SHOTS[-1]; f = Field(LO, HI, .009); beast = donkeyfield(f, t, r); me = f.of(bend(out["ic_v"], out["ic_i"], out["ic_w"], r.skin(t)), out["ic_f"], .06); road = blur(np.maximum(beast, .032 - me), 1); out["road"] = road.astype(np.float32); V, F = carve(*f.skin(road), lambda c: c[:, 2] > 0, 4000); V, F = thin(V, F, 16000); out.update(d_v=V, d_f=F); print("DUVAR esek %d nokta" % len(V), flush=True)            # kalçayla semer arasında kumaşa yol kalır
    cv, cf = canemesh(); out.update(b_v=cv, b_f=cf); np.savez(folder + "/k_esek_kalip.npz", **out); print("KALIP %.0f sn" % (time.time() - start), flush=True)


def canemesh():
    """Baston: eksen çizgisi yerine modelin kendisi (yoksa kalın çubuk), elin uzayında."""
    path = os.environ.get("BASTON", "")
    if os.path.exists(path):
        had = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in had and o.type == "MESH"]; V, F, n = [], [], 0
        for o in new:
            me = o.data; me.calc_loop_triangles(); p = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", p); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); m = np.array(o.matrix_world); V.append(p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]); F.append(T.reshape(-1, 3) + n); n += len(p) // 3
        V, F = np.concatenate(V) * [1, -1, 1], np.concatenate(F)[:, ::-1]; f = Field(V.min(0) - .03, V.max(0) + .03, .006); V, F = f.skin(np.abs(shell(f, V, F, .03)) - .004); return thin(V, F, 1800)
    a = np.linspace(0, 2 * math.pi, 9)[:-1]; s = np.linspace(-.146, .89, 40); P = np.stack([np.stack([.017 * np.cos(a), .017 * np.sin(a), 0 * a + z], 1) for z in s]).reshape(-1, 3); I = np.arange(len(P)).reshape(40, 8); J = np.roll(I, -1, 1); return P, np.concatenate([np.stack([I[:-1], J[:-1], J[1:]], -1).reshape(-1, 3), np.stack([I[:-1], J[1:], I[1:]], -1).reshape(-1, 3)])


# ---------- benzetim: küçük adımlı konum tabanlı kumaş; çarpışma işaretli uzaklık alanıyladır, kumaş hiçbir katının içinden geçemez
STEPS, RATE = 24, 25.                                                                      # kare başına adım, saniyede kare


def soft(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def when(f):
    """Benzetim karesi -> (hareketin anı, bacak payı, kol payı, semerin alçaklığı)."""
    a = [k[0] for k in KEYS]; ease = lambda q: soft((f - q[0]) / (q[1] - q[0])); return float(np.interp(f, a, [k[1] for k in KEYS])), ease(LEGS), ease(ARMS), -.85 * (1 - ease(RISE))


def put(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


class Hill:
    """Izgaradaki uzaklık alanından değer ve eğim okur."""
    def __init__(s, f, a): s.o, s.h, s.a, s.n = np.array(f.i0) * f.h, f.h, a.astype(np.float32).ravel(), a.shape

    def read(s, P):
        u = (P - s.o) / s.h; far = ((u < 0) | (u > np.array(s.n) - 1.01)).any(1); u = np.clip(u, 0, np.array(s.n) - 1.01); i = u.astype(np.int64); x, y, z = (u - i).T; k = (i[:, 0] * s.n[1] + i[:, 1]) * s.n[2] + i[:, 2]; a, b, c = s.n[1] * s.n[2], s.n[2], 1; g = lambda q: s.a[k + q]
        v000, v001, v010, v011, v100, v101, v110, v111 = g(0), g(c), g(b), g(b + c), g(a), g(a + c), g(a + b), g(a + b + c); y1, z1, x1 = 1 - y, 1 - z, 1 - x; p00, p01, p10, p11 = v000 * z1 + v001 * z, v010 * z1 + v011 * z, v100 * z1 + v101 * z, v110 * z1 + v111 * z; q0, q1 = p00 * y1 + p01 * y, p10 * y1 + p11 * y
        d = q0 * x1 + q1 * x; G = np.stack([q1 - q0, (p01 - p00) * x1 + (p11 - p10) * x, ((v001 - v000) * y1 + (v011 - v010) * y) * x1 + ((v101 - v100) * y1 + (v111 - v110) * y) * x], 1); G /= np.maximum(1e-6, np.linalg.norm(G, axis=1))[:, None]; return np.where(far, 9., d), G


def colours(C, n):
    """Ortak noktası olmayan bağ kümeleri."""
    used = [0] * n; own = np.empty(len(C), int)
    for i, (a, b) in enumerate(C.tolist()):
        m = used[a] | used[b]; k = (~m & (m + 1)).bit_length() - 1; own[i] = k; used[a] |= 1 << k; used[b] |= 1 << k
    return [np.flatnonzero(own == k) for k in range(own.max() + 1)]


def hinges(F):
    """Ortak kenarlı üçgen çiftlerinin karşı köşeleri: kumaşın bükülme direnci."""
    H = {}; out = []
    for a, b, c in F.tolist():
        for u, v, w in ((a, b, c), (b, c, a), (c, a, b)):
            k = (u, v) if u < v else (v, u)
            if k in H: out.append((H[k], w))
            else: H[k] = w
    return np.array(out)


class Cloth:
    def __init__(s, V, F, pin, stiff, squash, own, rub):
        s.rest, s.pin, s.own, s.rub, s.squash = V.astype(np.float32), pin.astype(np.float32), own, rub, squash; s.w = np.where(pin > .995, 0., 1.).astype(np.float32); s.sets = []
        for C, k in ((edges(F), None), (hinges(F), stiff)):
            C = C[s.w[C].sum(1) > 0]; L = np.linalg.norm(V[C[:, 0]] - V[C[:, 1]], axis=1).astype(np.float32)
            for q in colours(C, len(V)): i, j = C[q].T; W = s.w[i] + s.w[j]; s.sets.append((i, j, L[q], (s.w[i] / W)[:, None], (s.w[j] / W)[:, None], k))
        s.x = s.v = s.goal = None; s.pairs = None

    def sweep(s):
        x = s.x
        for i, j, L, wi, wj, k in s.sets:
            d = x[j] - x[i]; far = np.sqrt((d * d).sum(1)); c = (far - L) / np.maximum(far, 1e-6); c = np.where(c > 0, c, c * s.squash) if k is None else c * k; d *= c[:, None]; x[i] += wi * d; x[j] -= wj * d

    def crowd(s):
        """Kendi kendine yaklaşan nokta çiftleri (durağan halde uzak olanlar)."""
        r = s.own * 1.7; q = np.floor(s.x / r).astype(np.int64); key = lambda c: (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791); K = key(q); o = np.argsort(K); S = K[o]; out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k = key(q + [dx, dy, dz]); a, b = np.searchsorted(S, k), np.searchsorted(S, k, "right"); m = b - a
                    for t in range(min(int(m.max()), 12)): i = np.flatnonzero(m > t); j = o[a[i] + t]; g = i < j; out.append(np.stack([i[g], j[g]], 1))
        C = np.concatenate(out); d = np.linalg.norm(s.x[C[:, 0]] - s.x[C[:, 1]], axis=1); L = np.linalg.norm(s.rest[C[:, 0]] - s.rest[C[:, 1]], axis=1); s.pairs = C[(d < r) & (L > s.own * 2.2)]

    def apart(s):
        if s.pairs is None or not len(s.pairs): return
        i, j = s.pairs.T; d = s.x[j] - s.x[i]; far = np.linalg.norm(d, axis=1); hit = far < s.own; i, j, d, far = i[hit], j[hit], d[hit], far[hit]; W = s.w[i] + s.w[j]; good = W > 0; i, j, d, far, W = i[good], j[good], d[good], far[good], W[good]; c = d * ((s.own - far) / np.maximum(far, 1e-5) / W * .4)[:, None]
        for k in range(3): s.x[:, k] += np.bincount(j, c[:, k] * s.w[j], len(s.x)) - np.bincount(i, c[:, k] * s.w[i], len(s.x))

    def frame(s, goal, walls, calm=.9955):
        """Bir kare. walls: [(oku(P, pay) -> uzaklık, eğim, katının adımdaki kayması), boşluk, sürtünme]."""
        dt = 1 / RATE / STEPS; old = s.goal; s.goal = goal.astype(np.float32); hard = s.pin * .10; s.crowd()
        for k in range(1, STEPS + 1):
            u = k / STEPS; prev = s.x.copy(); at = old + (s.goal - old) * u; s.v *= calm; s.v[:, 2] -= 9.81 * dt; speed = np.linalg.norm(s.v, axis=1); s.v *= np.minimum(1, 2.6 / np.maximum(speed, 1e-6))[:, None]; s.x += s.v * dt; s.x += (at - s.x) * np.where(s.w == 0, 1., hard)[:, None]; s.sweep(); s.sweep(); s.apart()
            for read, gap, rub in walls:
                d, G, slide = read(s.x, u); hit = np.flatnonzero((d < gap) & (s.w > 0))
                if not len(hit): continue
                push = (gap - d[hit])[:, None]; push = np.minimum(push, .006); g = G[hit]; s.x[hit] += g * push; go = s.x[hit] - prev[hit] - slide; go -= g * (go * g).sum(1)[:, None]; far = np.linalg.norm(go, axis=1)[:, None]; s.x[hit] -= go * np.minimum(1, rub * push / np.maximum(far, 1e-7))
            s.v = (s.x - prev) / dt


def sleeved(arm, V):
    from hoca_tailor import mirror
    s, far = arm.along(mirror(V)); return s, (np.abs(V[:, 0]) > .20) & (far < .17) & (V[:, 2] > .86) & (s > .02)


def pins(which, V, sleeve, s):
    """Kumaşın bedene tutunma payı: belin üstü ve omuz 1, sarkan yerler 0."""
    h, x = V[:, 2], np.abs(V[:, 0])
    if which == "entari": return np.maximum(step(.955, 1.0, h), step(.235, .26, x) * (h > .84))
    return np.where(sleeve, step(.75, .25, s), step(.99, 1.04, h))


def sim(folder, which):
    start = time.time(); r = Rider(folder); z = np.load(folder + "/k_esek_kalip.npz"); f0 = Field(LO, HI, .011); fine = Field(LO, HI, .009); k = "e" if which == "entari" else "c"; V, F = z[k + "_v"], z[k + "_f"]; h, x = V[:, 2], np.abs(V[:, 0]); frames = TAKE[-1]; memo = {}
    from hoca_tailor import Arm, mirror
    arm = Arm(Body(folder)); s, sleeve = sleeved(arm, V)

    def skins(f):
        t, a, b, _ = when(f); return r.skin(t, a, b)
    posed = lambda q, f: bend(z[q + "_v"], z[q + "_i"], z[q + "_w"], skins(f)); name = "ic" if which == "entari" else "dis"; BF = z[name + "_f"]; bs, _ = arm.along(mirror(z[name + "_v"])); limb = (np.abs(z[name + "_v"][:, 0]) > .24) & (bs > .3) & (z[name + "_v"][:, 2] > .72); trunk = BF[~limb[BF].any(1)] if which == "entari" else BF; fist = np.flatnonzero(limb & (bs > 1.6)); TV, TF, tu = compact(z[name + "_v"], trunk); HF = BF[(limb & (bs > 1.6))[BF].all(1)]; HV, HF, hu = compact(z[name + "_v"], HF)

    def bodyfield(f):
        P = posed(name, f); a = f0.of(P[tu], TF, .055)
        if which == "entari": drop = .5 * (1 - soft((f - CANE[0]) / (CANE[1] - CANE[0]))); a = np.minimum(a, f0.of(P[hu] + [0, 0, drop], HF, .055))                       # eller kucağa yukarıdan iner
        return Hill(f0, a)
    pin = pins(which, V, sleeve, s)
    if which == "entari": keep = h < 1.03; tune = dict(stiff=.05, squash=.45, own=.008, rub=.45)
    else: keep = (h < 1.08) | (sleeve & (s > .15)); tune = dict(stiff=.22, squash=.55, own=.011, rub=.55)
    mask = keep[F].any(1); SV, SF, used = compact(V, F[mask]); pin = pin[used]; edge_ = np.zeros(len(V), bool); edge_[np.unique(F[~mask])] = True; pin = np.where(edge_[used], 1., pin); c = Cloth(SV, SF, pin, **tune); goal = lambda f: bend(V[used], z[k + "_i"][used], z[k + "_w"][used], skins(f)); beast = Hill(fine, donkeyroad(z, fine))
    c.goal = goal(1).astype(np.float32); c.x = c.goal.copy(); c.v = np.zeros_like(c.x); full = np.empty((frames, len(V), 3), np.float32); now = bodyfield(1); cane = Hill(*canefield()) if which == "cubbe" else None; under = None
    if which == "cubbe": robe = np.load(folder + "/k_esek_entari.npz")["v"].astype(float); EF = z["e_f"]; EF = EF[z["e_v"][EF][:, :, 2].max(1) < 1.0]; EV, EF, eu = compact(z["e_v"], EF); sheet = lambda f: Hill(f0, solid_(np.minimum(np.abs(shell(f0, robe[f - 1][eu], EF, .055)) - .004, now.a.reshape(now.n)))); under = sheet(1)
    E = edges(SF); L0 = np.linalg.norm(SV[E[:, 0]] - SV[E[:, 1]], axis=1); loose = (pin[E] < .5).all(1)
    for f in range(1, frames + 1):
        last, now = now, bodyfield(f); drop0, drop1 = when(max(1, f - 1))[3], when(f)[3]; still = np.zeros(3)

        def legs(P, u, last=last, now=now): a, A = last.read(P); b, B = now.read(P); return a + (b - a) * u, A + (B - A) * u, still
        walls = [(legs, .005, .35)] if which == "entari" else [(legs, .006, .35)]
        walls.append((lambda P, u: (*beast.read(P - np.array([0, 0, drop0 + (drop1 - drop0) * u], np.float32)), np.array([0, 0, (drop1 - drop0) / STEPS])), .005 if which == "entari" else .007, tune["rub"]))
        if which == "cubbe":
            before, under = under, sheet(f) if f < 60 or f % 3 == 0 else under
            walls.append((lambda P, u, a=before, b=under: (lambda p, q: (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, still))(a.read(P), b.read(P)), .006, .45))
            if f > CANE[0]:
                m = r.cane(when(f)[0]); m[2, 3] += .5 * (1 - soft((f - CANE[0]) / (CANE[1] - CANE[0]))); mi = np.linalg.inv(m)
                walls.append((lambda P, u, m=m, mi=mi: (lambda q: (q[0], q[1] @ m[:3, :3].T, still))(cane.read(P @ mi[:3, :3].T + mi[:3, 3])), .007, .3))
        c.frame(goal(f), walls); full[f - 1] = bend(V, z[k + "_i"], z[k + "_w"], skins(f)); full[f - 1][used] = c.x
        if f % 10 == 0: g = np.linalg.norm(c.x[E[:, 0]] - c.x[E[:, 1]], axis=1) / L0; print("KARE %s %d/%d %.0f sn, gerilme ort %.3f y99 %.2f, hiz %.2f, bacakta en derin %.1f mm" % (which, f, frames, time.time() - start, g[loose].mean(), np.percentile(g[loose], 99), np.linalg.norm(c.v, axis=1).mean(), 1e3 * min(0, now.read(c.x)[0][c.w > 0].min())), flush=True)
    np.savez_compressed(folder + "/k_esek_%s.npz" % which, v=full if which == "entari" else full[np.array(TAKE) - 1])


def solid_(d):
    """Yatay kesitlerde dışarıdan ulaşılamayan boşluk katı sayılır (tailor.solid, sessiz)."""
    full = d < 0; out = np.zeros(d.shape, bool); out[0] = out[-1] = True; out[:, 0] = out[:, -1] = True; out &= ~full; last = -1
    for _ in range(60):
        new = out.copy(); new[1:] |= out[:-1]; new[:-1] |= out[1:]; new[:, 1:] |= out[:, :-1]; new[:, :-1] |= out[:, 1:]; out = new & ~full
    for _ in range(400):
        n = out.sum()
        if n == last: break
        last = n
        for _ in range(6): new = out.copy(); new[1:] |= out[:-1]; new[:-1] |= out[1:]; new[:, 1:] |= out[:, :-1]; new[:, :-1] |= out[:, 1:]; out = new & ~full
    return np.where(~full & ~out, -.012, d)


def donkeyroad(z, f): return z["road"]


def canefield():
    V, F = canemesh(); f = Field(V.min(0) - .05, V.max(0) + .05, .006); return f, f.of(V, F, .04)


# ---------- cübbenin altında kaldığı için dikilmemiş entari parçaları (otururken yandan görünür)
def mend(folder):
    """Entarinin eksik yanlarını asıl kumaştan tamamlar: k_esek_tam.blend ve k_esek_tam_kemik.bin."""
    from hoca_dress import weave, whole
    s = Sewn(folder); r = Rider(folder); z = np.load(folder + "/k_esek_kalip.npz"); e = np.load(folder + "/k_entari.npz"); V, F, U = e["v"].astype(float), e["f"], e["u"].astype(float); T = s.T[s.Tm == s.slots.index("hoca_entari")]; b = tree(s.v, T); mid = V[F].mean(1); low = np.flatnonzero(mid[:, 2] < 1.02); far = np.zeros(len(F)); far[low] = [b.find_nearest(p)[3] or 1. for p in mid[low].tolist()]; miss = far > .004; hold = miss.copy()
    for _ in range(4): on = np.zeros(len(V), bool); on[F[hold]] = True; hold = on[F].any(1) & (mid[:, 2] < 1.02)
    keep = whole(V, F, hold); inner = np.ones(len(V), bool); inner[F[miss]] = False; W = V - normals(V, F) * (.0012 * inner)[:, None]; uv = weave(U, Body(folder))(F)[keep]; P, K, _ = compact(W, F[keep]); me = bpy.data.meshes.new("yama"); me.from_pydata((P * [1, -1, 1]).tolist(), [], K[:, ::-1].tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[:, ::-1].astype(np.float32).ravel()); c = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="POINT"); c.data.foreach_set("color", np.stack([.5 + 0 * P[:, 0], .06 + .35 * step(.55, .34, P[:, 2]), .7 + 0 * P[:, 0], 1 + 0 * P[:, 0]], 1).astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", np.ones(len(K), bool)); me.materials.append(bpy.data.materials["hoca_entari"]); o = bpy.data.objects.new("yama", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m = o.modifiers.new("d", "DECIMATE"); m.ratio = .36; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); n = len(o.data.vertices)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); s.ob.select_set(True); bpy.context.view_layer.objects.active = s.ob; bpy.ops.object.join(); me = s.ob.data; Q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", Q); Q = Q.reshape(-1, 3) * [1, -1, 1]; assert np.abs(Q[:s.n] - s.v).max() < 1e-4 and len(Q) == s.n + n; ids, _ = nearest(z["e_v"], Q[s.n:], 1); ids = ids[:, 0]; wi = np.array([s.bones.index(r.names[i]) if r.names[i] in s.bones else 0 for i in range(len(r.names))])[z["e_i"][ids]]; wi = np.concatenate([s.wi, wi]); ww = np.concatenate([s.ww, z["e_w"][ids]])
    with open(folder + "/k_esek_tam_kemik.bin", "wb") as f: f.write(np.uint32(len(Q)).tobytes()); f.write((Q * 100).astype(np.float32).tobytes()); f.write(wi.astype(np.uint16).tobytes()); f.write(ww.astype(np.float32).tobytes())
    bpy.ops.wm.save_as_mainfile(filepath=folder + "/k_esek_tam.blend", compress=False); print("YAMA %d nokta eklendi, yuvalar ayni %s" % (n, [m.name for m in me.materials] == s.slots), flush=True)


# ---------- seyrek kumaştan dikilmiş kostüme
def frames(rest, F, now):
    """Seyrek kumaşın her noktasında durağandan yeni yere dönüş."""
    E = edges(F); E = np.concatenate([E, E[:, ::-1]]); a, b = rest[E[:, 1]] - rest[E[:, 0]], now[E[:, 1]] - now[E[:, 0]]; C = np.zeros((len(rest), 3, 3)); n0, n1 = normals(rest, F), normals(now, F); size = np.bincount(E[:, 0], (a * a).sum(1), len(rest))
    for i in range(3):
        for j in range(3): C[:, i, j] = np.bincount(E[:, 0], b[:, i] * a[:, j], len(rest)) + size * n1[:, i] * n0[:, j]
    U, _, W = np.linalg.svd(C); D_ = np.sign(np.linalg.det(U @ W)); U[:, :, 2] *= D_[:, None]; return U @ W


def fit(rider, Y, prior, may, E, calm=1e-3, rounds=8):
    """Üç andaki yere birlikte en iyi uyan durağan nokta ve kemik payları. Y: [an, nokta, 3]; prior: başlangıç payları (nokta, DRIVE); may: izinli kemikler."""
    A = np.stack([rider.skin(t)[[rider.at[b] for b in DRIVE]] for t in SHOTS])[:, :, :3]; W = prior.copy(); heavy = np.array([1., 1., 1.6])

    def simplex(w):
        w = np.where(may, w, -9.); u = -np.sort(-w, 1); c = np.cumsum(u, 1) - 1; k = np.arange(1, w.shape[1] + 1); m = (u - c / k > 0).sum(1); return np.maximum(w - (c[np.arange(len(w)), m - 1] / m)[:, None], 0)

    def still(W):
        M_ = np.einsum("nb,tbij->ntij", W, A); L = M_[..., :3]; d = np.moveaxis(Y, 0, 1) - M_[..., 3]; v = np.linalg.solve(np.einsum("t,ntji,ntjk->nik", heavy, L, L) + 1e-6 * np.eye(3), np.einsum("t,ntji,ntj->ni", heavy, L, d)[..., None])[..., 0]; return v, np.einsum("ntij,nj->nti", L, v) + M_[..., 3]
    for k in range(rounds):
        v, _ = still(W); Q = np.einsum("tbij,nj->ntib", A[..., :3], v) + np.moveaxis(A[..., 3], 1, 2)[None]; Q = Q * np.sqrt(heavy)[None, :, None, None]; G = np.moveaxis(Y, 0, 1) * np.sqrt(heavy)[None, :, None]; H_ = np.einsum("ntib,ntic->nbc", Q, Q) + calm * np.eye(len(DRIVE)); g = np.einsum("ntib,nti->nb", Q, G) + calm * prior; top = np.linalg.eigvalsh(H_)[:, -1][:, None]; old = W; m = 1.; now = W
        for _ in range(150): n = (1 + math.sqrt(1 + 4 * m * m)) / 2; Z = now + (m - 1) / n * (now - old); old = now; m = n; now = simplex(Z - (np.einsum("nbc,nc->nb", H_, Z) - g) / top)
        W = smooth(now, E, 4); W = np.maximum(W, 0) * may; W /= W.sum(1)[:, None]
    v, P = still(W); return W, P[:, -1], np.linalg.norm(P - np.moveaxis(Y, 0, 1), axis=2)


def bind(folder):
    """Kumaşın yerini ve kemik paylarını yüksek ayrıntılı kostüme geçirir; HocaKostumEsek.glb ve kostum_esek_kemik.bin/json yazar."""
    from hoca_tailor import Arm
    start = time.time(); r = Rider(folder); s = Sewn(folder, "k_esek_tam"); z = np.load(folder + "/k_esek_kalip.npz"); body = Body(folder); arm = Arm(body); t = SHOTS[-1]; A = r.skin(t); P = s.moved(r, t); free = np.zeros(s.n); W = np.zeros((s.n, len(s.bones))); stand = {}; [stand.setdefault(r.lead(b), b) for b in sorted(s.bones, key=lambda b: (b not in DRIVE, "twist" not in b, b)) if not b.startswith(("etek_", "cubbe_"))]; to = [s.bones.index(stand.get(b, "pelvis")) for b in DRIVE]; print("KEMIK", {b: stand.get(b) for b in DRIVE if stand.get(b) != b}, flush=True)
    for j in range(8): np.add.at(W, (np.arange(s.n), s.solid[s.wi[:, j]]), s.ww[:, j])
    foot = [np.linalg.norm(r.world(q)[r.at["foot_l"]][:3, 3] - r.world(t)[r.at["foot_l"]][:3, 3]) * 100 for q in (.5, 1., 1.7, 2.5, 3.2, 4.5)]; print("AYAK semere gore oynama %.2f cm" % max(foot), flush=True)
    main = {"c": s.of("hoca_coat", "hoca_lining"), "e": s.of("hoca_entari", "hoca_sash")}; rest = s.of("hoca_cord", "hoca_gold", "hoca_thread_red"); near = {k: nearest(s.v[main[k]][::3], s.v[rest], 1)[1][:, 0] for k in main}; own = np.zeros(s.n); own[rest] = near["c"] - near["e"]; own = np.bincount(s.part, own, s.n)[s.part]; group = {"c": main["c"] | s.of("hoca_gold") | (rest & (own <= 0) & ~s.of("hoca_thread_red"))}; group["e"] = (main["e"] | rest) & ~group["c"]
    for k, which in (("e", "entari"), ("c", "cubbe")):
        V, F, now = z[k + "_v"], z[k + "_f"], np.load(folder + "/k_esek_%s.npz" % which)["v"].astype(float); now = now[np.array(TAKE) - 1] if which == "entari" else now; sl, sleeve = sleeved(arm, V); pin = pins(which, V, sleeve, sl); prior = np.zeros((len(V), len(DRIVE)))
        names = [r.names[i] for i in range(len(r.names))]; own_ = z[k + "_i"], z[k + "_w"]
        for j in range(8): prior[np.arange(len(V)), [DRIVE.index(r.lead(names[b])) for b in own_[0][:, j]]] += own_[1][:, j]
        low = np.zeros(len(DRIVE)); low[[DRIVE.index(b) for b in ("pelvis", "foot_l", "foot_r")]] = .4, .3, .3; hang = np.clip(1 - pin, 0, 1) * (~sleeve | (which == "entari")); prior = prior * (1 - hang)[:, None] + low * hang[:, None]; prior = smooth(prior, edges(F), 3); prior /= prior.sum(1)[:, None]; side = V[:, 0] > 0; limb = lambda b: ~sleeve | (b.endswith("_l") == side) | ("_" + b[-1] not in ("_l", "_r")); may = np.stack([limb(b) & (sleeve == b.startswith(("clavicle", "upperarm", "lowerarm", "hand", "spine_04", "spine_03"))) for b in DRIVE], 1) | (prior > .02); w, still_, err = fit(r, now, prior, may, edges(F)); now[-1] = np.where((pin < .85)[:, None], still_, now[-1]); w = w * np.clip((1 - pin) * 5, 0, 1)[:, None] + prior * (1 - np.clip((1 - pin) * 5, 0, 1))[:, None]; w /= w.sum(1)[:, None]; loose = pin < .5; print("UYUM %s sapma cm (ort, yuzde 95, en cok): %s; yen %s" % (which, [(round(q.mean() * 100, 2), round(np.percentile(q, 95) * 100, 2), round(q.max() * 100, 1)) for q in err[loose].T], (err[loose & sleeve].mean(0) * 100).round(2)), flush=True)
        rows = np.flatnonzero(group[k]); ids, d = nearest(V, s.v[rows], 6); g = np.exp(-(d / (d[:, 2:3] + .004)) ** 2); g /= g.sum(1)[:, None]; R = frames(V, F, now[-1]); at = s.v[rows][:, None] - V[ids]; Q = np.einsum("nk,nki->ni", g, np.einsum("nkij,nkj->nki", R[ids], at) + now[-1][ids]); f = step(0., .15, np.einsum("nk,nk->n", g, 1 - pin[ids])); f = np.where(s.of("hoca_sash")[rows], step(.945, .90, s.v[rows, 2]), f); P[rows] = P[rows] * (1 - f)[:, None] + Q * f[:, None]; new = np.zeros((len(rows), len(s.bones))); new[:, to] = np.einsum("nk,nkb->nb", g, w[ids]); W[rows] = W[rows] * (1 - f)[:, None] + new * f[:, None]; free[rows] = f; print("BAGLA %s %d nokta %.0f sn" % (which, len(rows), time.time() - start), flush=True)
    P = tidy(s, r, body, P, free, group, folder, t); coat = s.of("hoca_coat"); trim = np.flatnonzero(group["c"] & ~coat & (free > 0)); ride_on(s, P, W, trim, ("hoca_coat",)); fringe = np.flatnonzero(s.of("hoca_thread_red") & (free > 0)); ride_on(s, P, W, fringe, ("hoca_sash",))
    _, sleeve = sleeved(arm, s.v); follow(s, P, W, np.flatnonzero(s.of("hoca_entari", "hoca_sash") & ~sleeve), ("hoca_coat",), .05, "entari, kusak"); follow(s, P, W, np.flatnonzero(s.of("hoca_salvar")), ("hoca_entari",), .06, "salvar"); wi, ww = few(W); ww = np.where(ww < .005, 0, ww); ww /= ww.sum(1)[:, None]; B = A[[r.at.get(b, r.at["pelvis"]) for b in s.bones]]; M_ = np.einsum("ij,ijkl->ikl", ww, B[wi]); det = np.linalg.det(M_[:, :3, :3]); print("DERI en kucuk hacim %.2f, zincir payi %.3f" % (det.min(), sum(ww[np.char.startswith(np.array(s.bones)[wi], q)].sum() for q in ("etek_", "cubbe_"))), flush=True); v0 = np.einsum("nij,nj->ni", np.linalg.inv(M_), np.concatenate([P, np.ones((s.n, 1))], 1))[:, :3]; v0 = lonely(v0, wi, ww)
    ao = shadow(s, body, r, z, P, free, t); me = s.ob.data;                 # alt sınır: kolun kıvrımında sıfıra yakın çıkan gölge kumaşta siyah leke gibi duruyordu
    col = me.color_attributes["Col"]; c = np.empty(s.n * 4, np.float32); col.data.foreach_get("color", c); c = c.reshape(-1, 4); c[:, 2] = c[:, 2] * (1 - free) + ao * free; face = s.of("hoca_coat", "hoca_entari", "hoca_gold", "hoca_salvar"); c[face, 2] = np.maximum(c[face, 2], .80); col.data.foreach_set("color", c.ravel()); me.color_attributes.active_color = col; me.vertices.foreach_set("co", (v0 * [1, -1, 1]).astype(np.float32).ravel()); me.update(); s.ob.name = me.name = "HocaKostumEsek"; mi = turnover(s, P, z, bend(z["ic_v"], z["ic_i"], z["ic_w"], A)); me.polygons.foreach_set("material_index", mi.astype(np.int32)); me.update(); np.savez_compressed(folder + "/k_esek_yuz.npz", mi=mi)
    bpy.ops.object.select_all(action="DESELECT"); s.ob.select_set(True); bpy.context.view_layer.objects.active = s.ob; path = folder + "/HocaKostumEsek.glb"; bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_tangents=False, export_apply=False, export_vertex_color="ACTIVE", export_image_format="NONE")
    with open(folder + "/kostum_esek_kemik.bin", "wb") as f: f.write(np.uint32(s.n).tobytes()); f.write((v0 * 100).astype(np.float32).tobytes()); f.write(wi.astype(np.uint16).tobytes()); f.write(ww.astype(np.float32).tobytes())
    json.dump(s.head, open(folder + "/kostum_esek_kemik.json", "w")); print("CIKTI %s %.1f MB, yuva %s, %.0f sn" % (path, os.path.getsize(path) / 1e6, ",".join(s.slots), time.time() - start), flush=True)


def underlay(f, s, r, body, P, t, folder, apart=False):
    """Bacaklar, gövde ve şalvar: tek işaretli uzaklık."""
    BW, bn = bodyweights_cached(folder, body); i, w = few(BW); Q = bend(body.v, i, w, r.skin(t)[[r.at.get(b, r.at["pelvis"]) for b in bn]]); T = s.T[s.Tm == s.slots.index("hoca_salvar")]; SV, SF, _ = compact(P, T); a, b = f.of(Q, body.f, .06), f.of(SV, SF, .06); return (a, b) if apart else np.minimum(a, b)


def bodyweights_cached(folder, body):
    """Beden ağırlıkları: açık sahneyi bozmamak için ayrı süreçte bir kez hesaplanır (kalip işi yazar)."""
    z = np.load(folder + "/k_esek_beden.npz"); return z["w"].astype(float), z["n"].tolist()


def tidy(s, r, body, P, free, group, folder, t):
    """Yüksek ayrıntıda kalan küçük girişleri dışarı iter: şalvar semerden, entari bacaktan, cübbe entariden."""
    f = Field(LO, HI, .007); beast = Hill(f, donkeyfield(f, t, r, 0.)); E = s.E; sal = s.of("hoca_salvar", "hoca_sock", "hoca_leather", "hoca_sole")

    def out(rows, hill, gap, times=3):
        for _ in range(times):
            d, G = hill.read(P[rows]); m = np.zeros((s.n, 3)); m[rows] = G * np.clip(gap - d, 0, .02)[:, None] * (d < gap)[:, None]; hit = (d < gap).sum(); a = m.copy(); deg = np.maximum(1, np.bincount(E.ravel(), minlength=s.n))[:, None]
            for _ in range(4): b = np.zeros_like(a); np.add.at(b, E[:, 0], a[E[:, 1]]); np.add.at(b, E[:, 1], a[E[:, 0]]); b /= deg; big = np.linalg.norm(m, axis=1) > np.linalg.norm(b, axis=1); a = np.where(big[:, None], m, b)
            P[rows] += a[rows]
        d = hill.read(P[rows])[0]; bad = rows[d < 0]; print("ITME %d nokta vardi, kalan %d, en derin %.1f mm %s" % (hit, len(bad), -1e3 * min(0, d.min()), (P[bad].mean(0).round(2), s.v[bad].mean(0).round(2), s.v[bad].std(0).round(2), {s.slots[q]: int((s.mat[bad] == q).sum()) for q in np.unique(s.mat[bad])}) if len(bad) else ""), flush=True)
    P[sal] += 0; rows = np.flatnonzero(s.of("hoca_salvar")); out(rows, beast, .001); legs = Hill(f, underlay(f, s, r, body, P, t, folder)); rows = np.flatnonzero(group["e"] & (free > .5)); out(rows, legs, .003); out(rows, beast, .002); rows = np.flatnonzero(group["c"] & (free > .5)); out(rows, legs, .005); out(rows, beast, .003)
    layer(s, P, np.flatnonzero(s.of("hoca_sash") & (free > 0)), ("hoca_entari",), .002, "kusak ucu-entari"); rows = np.flatnonzero(group["c"] & (free > 0)); layer(s, P, rows, ("hoca_entari", "hoca_sash"), np.where(s.of("hoca_lining")[rows], .002, .007), "cubbe-entari")
    return P


def ride_on(s, P, W, rows, over):
    """Astarı, sırmayı, püskülü dikildiği yüzeyin üçgenine oturtur: yer de pay da o üçgenden gelir."""
    T = s.T[np.isin(s.Tm, [s.slots.index(q) for q in over])]; b = tree(s.v, T); a = s.v[T]; n0 = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n0 /= np.maximum(1e-12, np.linalg.norm(n0, axis=1))[:, None]; N0, N1 = normals(s.v, T), normals(P, T); got = [b.find_nearest(p) for p in s.v[rows].tolist()]; q = np.array([g[0] for g in got]); k = np.array([g[2] for g in got]); t = T[k]; A, B, C = s.v[t[:, 0]], s.v[t[:, 1]], s.v[t[:, 2]]; e, f, g = B - A, C - A, q - A; ee, ef, ff, ge, gf = (e * e).sum(1), (e * f).sum(1), (f * f).sum(1), (g * e).sum(1), (g * f).sum(1); D_ = np.maximum(ee * ff - ef * ef, 1e-18); v = (ff * ge - ef * gf) / D_; w = (ee * gf - ef * ge) / D_; bary = np.clip(np.stack([1 - v - w, v, w], 1), 0, 1); bary /= bary.sum(1)[:, None]
    high = ((s.v[rows] - q) * np.einsum("nk,nki->ni", bary, N0[t])).sum(1); up = np.einsum("nk,nki->ni", bary, N1[t]); up /= np.maximum(1e-9, np.linalg.norm(up, axis=1))[:, None]; thin_ = s.of("hoca_lining")[rows]; high = np.where(thin_, np.minimum(high, -.0025), np.clip(high, -.006, .008)); P[rows] = np.einsum("nk,nki->ni", bary, P[t]) + up * high[:, None]; W[rows] = np.einsum("nk,nkb->nb", bary, W[t])


def lonely(v, wi, ww, cell=2000.):
    """Unreal'da paylar noktanın yerinden (yarım milimetrelik göz) bulunur (keloglan.costume): aynı göze düşen, payı farklı noktalar boş göze kayar."""
    k = np.rint(v * cell).astype(int); v = v.copy(); owner = {}; moved = 0; near = sorted(((a, b, c) for a in range(-3, 4) for b in range(-3, 4) for c in range(-3, 4)), key=lambda q: q[0] ** 2 + q[1] ** 2 + q[2] ** 2); used = set(map(tuple, k.tolist()))
    for i, q in enumerate(map(tuple, k.tolist())):
        j = owner.setdefault(q, i)
        if j == i or (np.array_equal(wi[i], wi[j]) and np.abs(ww[i] - ww[j]).max() < .003): continue
        for a, b, c in near[1:]:
            n = (q[0] + a, q[1] + b, q[2] + c)
            if n not in used: used.add(n); owner[n] = i; v[i] = np.array(n) / cell; moved += 1; break
    print("GOZ kaydirilan %d nokta, en cok %.2f mm" % (moved, np.linalg.norm(v - (k / cell), axis=1).max() * 1e3), flush=True); return v


def turnover(s, P, z, legs, small=.012):
    """Kıvrılan etekte astarın yüzünü dışarı veren küçük kat uçları leke gibi durur: yalnız o yüzler cübbe kumaşına geçer. Geniş astar (etek ucunun devriği) kalır."""
    lin, coat = s.slots.index("hoca_lining"), s.slots.index("hoca_coat"); faces = np.flatnonzero(s.mi == lin); ring = [s.lv[s.ls[i]:s.ls[i] + s.lt[i]] for i in faces]; n = len(P); b = tree(np.concatenate([P, z["d_v"], legs]), np.concatenate([s.T, z["d_f"] + n, z["ic_f"] + n + len(z["d_v"])])); seen = np.zeros(len(faces), bool); area = np.zeros(len(faces))
    for j, q in enumerate(ring):
        c = P[q].mean(0); m = -np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]]); area[j] = np.linalg.norm(m) / 2 * (len(q) - 2); m = m / max(1e-12, np.linalg.norm(m)); u = np.cross(m, [.3, .2, .93]); u /= np.linalg.norm(u); w = np.cross(m, u); o = (c + m * .001).tolist()
        seen[j] = any(b.ray_cast(o, (m + .7 * (u * x + w * y)).tolist(), 2.)[0] is None for x, y in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
    root = np.arange(n)
    while True:
        old = root.copy()
        for j in np.flatnonzero(seen): root[ring[j]] = root[ring[j]].min()
        root = root[root]
        if (old == root).all(): break
    size = np.zeros(n); [size.__setitem__(root[ring[j][0]], size[root[ring[j][0]]] + area[j]) for j in np.flatnonzero(seen)]; turn = seen & np.array([size[root[q[0]]] < small for q in ring]); on = np.zeros(n, bool)
    for j in np.flatnonzero(turn): on[ring[j]] = True
    turn |= np.array([on[q].any() for q in ring]) & ~(seen & ~turn); big = sorted((round(float(v) * 1e4) for v in size[size > small]), reverse=True); mi = s.mi.copy(); mi[faces[turn]] = coat; print("ASTAR disari bakan %d yuz, cubbe kumasina gecen %d; kalan genis devrikler cm2 %s" % (seen.sum(), turn.sum(), big), flush=True); return mi


def follow(s, P, W, rows, over, reach, note):
    """Üstteki kumaşın örttüğü kat onun paylarını alır: iki kat birlikte oynar, alttaki sızmaz."""
    T = s.T[np.isin(s.Tm, [s.slots.index(q) for q in over])]; b = tree(P, T); N = normals(P, s.T); hide = np.zeros(s.n); at = {}
    for i in rows.tolist():
        q, n, k, l = b.find_nearest(P[i].tolist(), reach)
        if q is None: continue
        at[i] = k; hide[i] = b.ray_cast((P[i] + N[i] * .0005).tolist(), N[i].tolist(), reach)[0] is not None
    m = np.zeros(s.n, bool); m[rows] = True; E = s.E[m[s.E].all(1)]; hide = smooth(hide[:, None], E, 12)[:, 0]; i = np.array(list(at)); t = T[np.array([at[j] for j in at])]; h = np.clip(hide[i], 0, 1)[:, None]; W[i] = W[i] * (1 - h) + W[t].mean(1) * h; print("ORTU %s: %d nokta ustundekiyle birlikte" % (note, (h > .5).sum()), flush=True)


def layer(s, P, rows, under, gap, note):
    """rows'u alttaki kumaşın dış yüzünde tutar."""
    E = s.E; T = s.T[np.isin(s.Tm, [s.slots.index(q) for q in under])]; gap = np.broadcast_to(gap, len(rows)); deg = np.maximum(1, np.bincount(E.ravel(), minlength=s.n))[:, None]; hits = []
    b = tree(P, T); N = normals(P, s.T); C = N[T].mean(1)
    for _ in range(5):
        m = np.zeros((s.n, 3)); hit = 0
        for i, h in zip(rows.tolist(), gap.tolist()):
            q, n, k, l = b.find_nearest(P[i].tolist(), .025)
            if q is None: continue
            e = C[k]; side = float((P[i] - np.array(q)) @ e)
            if side < h: m[i] = e * (h - side); hit += side < 0
        hits.append(hit)
        for _ in range(3): b_ = np.zeros_like(m); np.add.at(b_, E[:, 0], m[E[:, 1]]); np.add.at(b_, E[:, 1], m[E[:, 0]]); b_ /= deg; m = np.where((np.linalg.norm(m, axis=1) > np.linalg.norm(b_, axis=1))[:, None], m, b_)
        P[rows] += m[rows]
    print("KAT %s: iceride kalan %s" % (note, hits), flush=True)


def shadow(s, body, r, z, P, free, t, rays=10, reach=.10):
    """Oturuştaki kuytu gölgesi (tailor.Dress.shade ile aynı ölçü)."""
    n = s.n; b = tree(np.concatenate([P, z["d_v"], bend(z["ic_v"], z["ic_i"], z["ic_w"], r.skin(t))]), np.concatenate([s.T, z["d_f"] + n, z["ic_f"] + n + len(z["d_v"])])); k = np.arange(rays) + .5; phi = math.pi * (1 + 5 ** .5) * k; h = np.sqrt(1 - k / rays); D_ = np.stack([np.cos(phi) * np.sqrt(1 - h * h), np.sin(phi) * np.sqrt(1 - h * h), h], 1); N = normals(P, s.T); a = np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); X = np.cross(a, N); X /= np.maximum(1e-9, np.linalg.norm(X, axis=1))[:, None]; Y = np.cross(N, X); ao = np.ones(n)
    for i in np.flatnonzero(free > 0).tolist():
        o = (P[i] + N[i] * .0012).tolist(); hit = 0.
        for q in (D_[:, :1] * X[i] + D_[:, 1:2] * Y[i] + D_[:, 2:] * N[i]).tolist():
            l = b.ray_cast(o, q, reach)[3]
            if l is not None: hit += 1 - l / reach
        ao[i] = 1 - hit / rays
    return smooth(ao[:, None], s.E, 2)[:, 0]


# ---------- denetim
def worn_(folder, s):
    """Üretilmiş kostümün yer ve payları."""
    raw = open(folder + "/kostum_esek_kemik.bin", "rb").read(); n = int.from_bytes(raw[:4], "little"); s.v = np.frombuffer(raw, np.float32, 3 * n, 4).reshape(n, 3).astype(float) / 100; s.wi = np.frombuffer(raw, np.uint16, 8 * n, 4 + 12 * n).reshape(n, 8).astype(int); s.ww = np.frombuffer(raw, np.float32, 8 * n, 4 + 28 * n).reshape(n, 8).astype(float)


def measure(folder, times):
    """Kumaşın bedene, eşeğe ve semere girişini sayar."""
    from hoca_tailor import Arm
    r = Rider(folder); s = Sewn(folder, "k_esek_tam"); body = Body(folder); base = s.v.copy(); arm = Arm(body); _, sleeve = sleeved(arm, base); worn_(folder, s); low = (base[:, 2] < .98) & ~sleeve; coat = s.of("hoca_coat", "hoca_lining", "hoca_gold"); robe = s.of("hoca_entari"); print("ZINCIR kemigine bagli nokta %d" % (np.char.startswith(np.array(s.bones)[s.wi], ("etek_",)) & (s.ww > 0)).any(1).sum(), flush=True); full = Rider(folder)
    for t in times:
        P = s.moved(r, t); f = Field(LO, HI, .007); legs, slack = (Hill(f, a) for a in underlay(f, s, r, body, P, t, folder, True)); beast = Hill(f, donkeyfield(f, t, r, 0.)); made = D.parts(BEAST); W = D.weights(BEAST, made); k = int(round(t * FPS)); back = np.linalg.inv(r.saddle(t)); V = D.bend(made["beden"][0], W["beden"], r.R[k], r.P[k]) @ back[:3, :3].T + back[:3, 3]; skin = Hill(f, f.of(V, three(made["beden"][1]), .06)); m = np.linalg.inv(r.cane(t)); cane = Hill(*canefield()) if t == times[0] else cane
        for name, rows in (("cubbe etegi", low & coat), ("entari", low & robe), ("yen", sleeve & coat)):
            Q = P[rows]; out = []
            for what, d in (("salvar", slack.read(Q)[0]), ("giysi alti beden", legs.read(Q)[0]), ("esek derisi", skin.read(Q)[0]), ("semer+heybe", beast.read(Q)[0]), ("baston", cane.read(Q @ m[:3, :3].T + m[:3, 3])[0])): out.append("%s %d (en derin %.1f cm)" % (what, (d < -.001).sum(), -100 * min(0, d.min())))
            print("OLCU t=%.1f %s, %d nokta: %s" % (t, name, rows.sum(), "; ".join(out)), flush=True)


# ---------- önizleme
COLOR = {"hoca_entari": (.72, .66, .55), "hoca_coat": (.115, .135, .045), "hoca_lining": (.075, .040, .020), "hoca_sash": (.40, .11, .05), "hoca_cord": (.050, .034, .016), "hoca_gold": (.44, .27, .070), "hoca_salvar": (.090, .052, .028), "hoca_sock": (.40, .33, .24), "hoca_leather": (.115, .045, .020), "hoca_sole": (.050, .028, .016), "hoca_cherry": (.17, .055, .024), "hoca_thread_red": (.26, .045, .025), "hoca_muslin": (.60, .58, .52), "hoca_felt": (.026, .105, .048), "hoca_walnut": (.098, .046, .021), "hoca_brass": (.66, .43, .15), "hoca_iron": (.17, .16, .15), "ten": (.42, .22, .13),
         "donkey_felt": (.30, .245, .175), "donkey_cul": (.24, .05, .04), "donkey_piping": (.23, .030, .022), "donkey_sack": (.36, .275, .165), "donkey_rope": (.40, .30, .17), "donkey_yarn_red": (.33, .030, .022), "donkey_yarn_blue": (.022, .050, .15), "donkey_yarn_gold": (.46, .245, .045), "donkey_wood": (.150, .078, .036), "donkey_kolan": (.3, .05, .04), "donkey_heybe": (.3, .06, .04)}
PAINT = {"hoca_entari": ("T_cizgi_D.png", 3.125), "donkey_cul": ("T_cul_D.png", 1.), "donkey_heybe": ("T_heybe_D.png", 1.), "donkey_kolan": ("T_kolan_D.png", 1.)}


def paints(name):
    """Önizleme malzemesi: oyundaki rengin yakını, varsa dokuması."""
    m = bpy.data.materials.get("on_" + name)
    if m: return m
    m = bpy.data.materials.new("on_" + name); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .85; b.inputs["Base Color"].default_value = (*COLOR.get(name, (.3, .3, .3)), 1); b.inputs["Specular IOR Level"].default_value = .2; dirs = [q for q in os.environ.get("DOKU", "").split(";") if q] + [BEAST + "/doku"]; file, tile = PAINT.get(name, ("", 1)); path = next((d + "/" + file for d in dirs if file and os.path.exists(d + "/" + file)), None)
    if path: i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(path); u = t.nodes.new("ShaderNodeUVMap"); s = t.nodes.new("ShaderNodeVectorMath"); s.operation = "SCALE"; s.inputs["Scale"].default_value = tile; t.links.new(u.outputs[0], s.inputs[0]); t.links.new(s.outputs[0], i.inputs[0]); t.links.new(i.outputs[0], b.inputs["Base Color"])
    if name in ("donkey_skin", "donkey_eye", "donkey_hoof", "donkey_bead"): c = t.nodes.new("ShaderNodeVertexColor"); c.layer_name = "Color" if name else ""; t.links.new(c.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .8 if name == "donkey_skin" else .3
    return m


def model(path, world, name):
    """GLB'yi bir kemiğin uzayına koyar."""
    from mathutils import Matrix
    had = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); S = np.diag([1., -1, 1, 1])
    for o in [o for o in bpy.data.objects if o not in had and o.parent is None]: o.matrix_world = Matrix((S @ world @ S).tolist()) @ o.matrix_world
    for o in [o for o in bpy.data.objects if o not in had and o.type == "MESH"]:
        for i, m in enumerate(o.data.materials): o.data.materials[i] = paints(m.name.split(".")[0])


def stage(folder, t, old=False):
    """t anındaki sahne, oyundaki yerinde."""
    r = Rider(folder); body = Body(folder); BW, bn = bodyweights(folder, body); s = Sewn(folder, "kostum" if old else "k_esek_tam"); at = r.saddle(t)
    if not old: raw = open(folder + "/kostum_esek_kemik.bin", "rb").read(); n = int.from_bytes(raw[:4], "little"); s.v = np.frombuffer(raw, np.float32, 3 * n, 4).reshape(n, 3).astype(float) / 100; s.wi = np.frombuffer(raw, np.uint16, 8 * n, 4 + 12 * n).reshape(n, 8).astype(int); s.ww = np.frombuffer(raw, np.float32, 8 * n, 4 + 28 * n).reshape(n, 8).astype(float); s.ob.data.polygons.foreach_set("material_index", np.load(folder + "/k_esek_yuz.npz")["mi"].astype(np.int32))
    P = s.moved(r, t) @ at[:3, :3].T + at[:3, 3]; A = r.skin(t)[[r.at.get(b, 1) for b in bn]]; i, w = few(BW); Q = bend(body.v, i, w, A) @ at[:3, :3].T + at[:3, 3]; raw = open(folder + "/ten.bin", "rb").read(); C = np.frombuffer(raw, np.float32, -1, 4).reshape(-1, 3); gone = {tuple(q) for q in np.rint(C * 20).astype(int).tolist()}; keep = np.array([tuple(q) not in gone for q in np.rint((body.v[body.f].mean(1) * 100).astype(np.float32) * 20).astype(int).tolist()]); head = r.skin(t)[r.at["head"]]; H = body.hv @ head[:3, :3].T + head[:3, 3]; H = H @ at[:3, :3].T + at[:3, 3]
    me = s.ob.data; me.vertices.foreach_set("co", (P * [1, -1, 1]).astype(np.float32).ravel()); me.update(); uv = me; keepob = s.ob; sc = bpy.context.scene; sc.render.fps = FPS
    for o in list(bpy.data.objects):
        if o is not keepob: bpy.data.objects.remove(o)
    for k, m in enumerate(me.materials): me.materials[k] = paints(m.name)
    for name, V, F in (("el", Q, body.f[keep]), ("yuz", H, body.hf)): o = put(name, V * [1, -1, 1], F[:, ::-1]); o.data.materials.append(paints("ten")); o.data.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    had = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BEAST + "/HocaEsek.glb"); sc.frame_set(int(round(t * FPS)))
    for o in [o for o in bpy.data.objects if o not in had and o.type == "MESH"]:
        layer = o.data.color_attributes[0].name if o.data.color_attributes else ""
        for i, m in enumerate(o.data.materials):
            n = paints(m.name.split(".")[0]); o.data.materials[i] = n
            for q in n.node_tree.nodes:
                if q.type == "VERTEX_COLOR": q.layer_name = layer
    for env, bone in (("BASTON", None), ("KAVUK", "head")):
        if os.path.exists(os.environ.get(env, "")): model(os.environ[env], at @ (r.cane(t) if bone is None else r.world(t)[r.at[bone]]), env)
    return r, at


def shoot(path, eye, aim, lens, size):
    from mathutils import Vector
    sc = bpy.context.scene; cam = sc.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if not sc.camera: sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = "HORIZONTAL"; cam.data.angle = math.radians(lens); cam.data.clip_start = .02; e, a = (Vector((p[0], -p[1], p[2])) / 100 for p in (eye, aim)); cam.location = e; cam.rotation_euler = (a - e).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def light():
    from mathutils import Vector
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in type(sc.render).bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"; sc.view_settings.view_transform = "AgX"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .62, .75, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    for way, power, color in (((-.75, .25, -.38), 4.2, (1, .82, .60)), ((.6, .7, -.5), .8, (.8, .88, 1))): o = bpy.data.objects.new("g", bpy.data.lights.new("g", "SUN")); o.data.energy = power; o.data.color = color; o.data.angle = .03; o.rotation_euler = Vector(way).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    g = put("yer", np.array([[-6, -6, 0], [6, -6, 0], [6, 6, 0], [-6, 6, 0.]]), np.array([[0, 1, 2, 3]])); g.data.materials.append(paints("yer"))
    try: sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = True
    except AttributeError: pass


def shotview(t):
    """Oyunun çekimi (Tools/hoca.py SHOT, ArenaFighter::IntroView): bileşen uzayında göz ve hedef. İleri = +Y, sağ = -X."""
    q = min(1., max(0., (t - .5) / (5.0 - .5 - .4))); e = q * q * (3 - 2 * q); a, b, c, d = (np.array(v, float) for v in ((-60, -560, 125), (-95, -255, 168), (-95, 0, 112), (36, 0, 162))); turn = lambda v: (-v[1], v[0], v[2]); return turn(a + (b - a) * e), turn(c + (d - c) * e)


AROUND = {"yan": (20, -190, 25), "arkadan": (150, -150, 60), "onden": (-150, -140, 55), "obur": (20, 200, 40), "obur_on": (-150, 140, 55), "dirsek": (15, -95, 35), "etek": (25, -85, 5)}


def review(folder, out, old, times, views):
    os.makedirs(out, exist_ok=True)
    for t in times:
        r, at = stage(folder, t, old); light()
        if "oyun" in views: shoot("%s/oyun_%.1f.png" % (out, t), *shotview(t), 62, (1280, 800))
        hip = (at @ r.world(t)[r.at["pelvis"]])[:3, 3] * 100
        for v in views:
            if v in AROUND: e = AROUND[v]; aim = {"dirsek": (-10, -15, 25), "etek": (5, -20, -12)}.get(v, (0, 0, -5)); shoot("%s/%s_%.1f.png" % (out, v, t), hip + np.array([-e[1], e[0], e[2]]), hip + np.array([-aim[1], aim[0], aim[2]]), 46, (900, 700))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; folder, job = a[0], a[1]
    if job == "kalip": moulds(folder)
    if job in ("entari", "cubbe"): sim(folder, job)
    if job == "yama": mend(folder)
    if job == "bagla": bind(folder)
    if job == "olc": measure(folder, SHOTS)
    if job == "bak": review(folder, a[2], "eski" in a, [float(x) for x in os.environ.get("ANLAR", "1.0,2.5,3.7").split(",")], os.environ.get("YAN", "oyun,yan,arkadan,onden,obur").split(","))
