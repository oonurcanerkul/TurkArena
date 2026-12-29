"""Attila'nın saçı: alından arkaya taranır, ensede deri bağla toplanır, kısa bir kuyruk olur; şakakları ve alın çizgisi kırdır (Docs/Attila/attila_yuz.jpg).

blender -b --factory-startup -P Art/attila_hair.py -- <çalışma klasörü> [önizleme klasörü]     # attila_sac.abc yazar; Tools/attila.py hair() oyuna alır"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attila_fur as A
import donkey_rig as K
from tailor import step, tree

RNG = np.random.default_rng(29); A.RNG = RNG; K.RNG = RNG
# Saç çizgisi: başın ekseninden bakış açısı (0 ön, 180 ense) ve o açıda saçın başladığı yükseklik
LINE = ((0, 1.6435), (18, 1.6440), (32, 1.6420), (44, 1.6290), (54, 1.6050), (62, 1.5840), (70, 1.5700), (78, 1.5760), (88, 1.5960), (100, 1.5960), (112, 1.5780), (124, 1.5480), (140, 1.5180), (180, 1.5080))
KNOT, TAIL = (0., 1.528), .100                                                            # bağın x ve z'si; kuyruğun boyu


def head(folder):
    """Kafa derisi, çarpışma duvarı ve kafatasının merkezi."""
    b = np.load(folder + "/govde.npz"); V, F = b["face_v"].astype(float), b["face_f"].astype(np.int64); m = b["face_m"]; F = F[m == np.bincount(m).argmax()]; k = np.load(folder + "/k_kurk.npz"); wv, wf = k["duvar_v"].astype(float), A.tri(k["duvar_f"].astype(np.int64))
    band = V[np.unique(F)]; band = band[(np.abs(band[:, 2] - 1.60) < .012) & (np.abs(band[:, 0]) < .02)]; mid = np.array([0., (band[:, 1].min() + band[:, 1].max()) / 2, 1.592])
    return V, F, tree(V, F), tree(np.concatenate([V, wv]), np.concatenate([F, wf + len(V)])), mid


def around(P, mid):
    """Bakış açısı (derece) ve saç çizgisinin üstünde kalan pay (metre)."""
    az = np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1] - mid[1])); return az, P[:, 2] - np.interp(az, *np.array(LINE).T)


def skull(skin, mid, D):
    """Merkezden dışa ışın: kafatasının o yöndeki yeri. Kulağın içi değil ilk rastlanan deri alınır."""
    cast = skin.ray_cast; o = mid.tolist(); out = np.empty_like(D)
    for i, d in enumerate(D.tolist()):
        hit = cast(o, d, .3)[0]; out[i] = hit if hit is not None else mid + np.array(d) * .095
    return out


def strands(folder):
    V, F, skin, wall, mid = head(folder); az, over = around(V, mid); back = skull(skin, mid, np.array([[0., -1., (KNOT[1] - mid[2]) / .1]]) / np.linalg.norm([1., (KNOT[1] - mid[2]) / .1]))[0]; tie = back + np.array([0., -.013, 0.]); print("BAS merkez %s bag %s" % (mid.round(3), tie.round(3)), flush=True)
    edge = step(-.001, .010, over) * (V[:, 2] > 1.49); P, M, _ = K.pick(V, F, np.zeros((len(V), 3)), edge, 15000); az, over = around(P, mid); n = len(P); q = np.linspace(0, 1, 15)
    # 1) kökten bağa, kafanın üstünden en kısa yol
    a = P - mid; a /= np.linalg.norm(a, axis=1)[:, None]; b = tie - mid; b /= np.linalg.norm(b); w = np.arccos(np.clip(a @ b, -1, 1))[:, None]; s = q[None] ** 1.05; D = (np.sin((1 - s) * w)[..., None] * a[:, None] + np.sin(s * w)[..., None] * b) / np.maximum(1e-4, np.sin(w))[..., None]; D /= np.linalg.norm(D, axis=2)[..., None]
    S = skull(skin, mid, D.reshape(-1, 3)).reshape(n, len(q), 3); S[:, 1:-1] = .5 * S[:, 1:-1] + .25 * (S[:, :-2] + S[:, 2:]); S[:, 0] = P
    top = step(1.60, 1.655, P[:, 2]); high = (.0025 + RNG.random(n) ** 1.3 * (.0065 + .0065 * top)) * (.45 + .55 * step(0, .018, over)); lift = high[:, None] * step(0, .16, q)[None] * (1 - .55 * step(.72, 1., q))[None]; S += D * lift[..., None]
    side = np.cross(D, np.gradient(S, axis=1)); side /= np.maximum(1e-6, np.linalg.norm(side, axis=2))[..., None]; wave = (A.noise3(P, .012, 5) * .0022)[:, None] * np.sin(q * 5.2 + 3 * A.noise3(P, .03, 7)[:, None]) + RNG.normal(0, .0005, (n, 1)) * np.sin(q * 9)[None]; S += side * (wave * np.sin(np.pi * q)[None])[..., None]
    S, cid = A.clump_pull(S, P, M, 520, .30, .62, free_rate=.14)
    # 2) bağda toplanır, kuyruk olup aşağı iner
    ang, r = RNG.uniform(0, 2 * np.pi, n), .0085 * np.sqrt(RNG.random(n)); disk = np.stack([np.cos(ang) * r, np.zeros(n), np.sin(ang) * r], 1); fold = step(.62, 1., q)[None, :, None]; S = S * (1 - fold) + (tie + disk)[:, None] * fold
    t = np.linspace(0, 1, 9)[1:]; long = TAIL * RNG.uniform(.42, 1.12, n)[:, None]; way = np.stack([np.zeros(8), -.034 * np.sin(np.minimum(1, t * 1.5) * np.pi / 2), -(t ** 1.25)], 1); fan = (1 + 1.5 * np.sin(np.pi * np.minimum(1, t * .82)))[None, :, None]; drop = np.stack([disk[:, 0], disk[:, 2] * .8, np.zeros(n)], 1)
    tail = tie + disk[:, None] * (1 - step(0, .35, t))[None, :, None] + drop[:, None] * step(0, .35, t)[None, :, None] * fan + np.stack([np.zeros((n, 8)), np.repeat(way[None, :, 1], n, 0), way[None, :, 2] * long], 2); tail[..., 0] += .004 * np.sin(4 * t + 6 * RNG.random(n)[:, None]) * t
    S = np.concatenate([S, tail], 1)
    # 3) bağdan kaçan teller: yolun bir yerinde ayrılır, biraz havalanıp düşer
    free = RNG.random(n) < .035; cut = RNG.uniform(.45, .8, n)
    for i in np.flatnonzero(free):
        u = np.linspace(0, cut[i], S.shape[1]); one = np.stack([np.interp(u, q, S[i, :15, k]) for k in range(3)], 1); e = np.linspace(0, 1, len(one)); one += np.stack([np.interp(u, q, D[i, :, k]) for k in range(3)], 1) * (e ** 2 * RNG.uniform(.004, .012))[:, None]; one[:, 2] -= e ** 3 * RNG.uniform(.004, .016); S[i] = one
    S = A.push(S, wall, gap=.0016, reach=.05, smooth=False)
    # 4) alın ve şakak çizgisindeki ince, kısa teller
    va, vo = around(V, mid); rim = step(-.006, .0, vo) * step(.012, .003, vo) * (va < 125) * (V[:, 2] > 1.55); p, m, _ = K.pick(V, F, np.zeros((len(V), 3)), rim, 1700); e = np.linspace(0, 1, 8); a = p - mid; a /= np.linalg.norm(a, axis=1)[:, None]; go = b - a * (a @ b)[:, None]; go /= np.linalg.norm(go, axis=1)[:, None]; ln = RNG.uniform(.010, .034, len(p))[:, None]
    baby = p[:, None] + go[:, None] * (e[None] * ln)[..., None] + m[:, None] * ((.16 * e - .10 * e ** 2)[None] * ln)[..., None] + np.cross(m, go)[:, None] * (e[None] ** 2 * ln * RNG.normal(0, .16, (len(p), 1)))[..., None]; baby = A.push(baby, skin, gap=.0008, reach=.04, smooth=False)
    # 5) deri bağ
    c = np.linspace(0, 2 * np.pi, 15); coil = np.stack([np.stack([np.cos(c) * k, np.full(15, y), np.sin(c) * k], 1) for y, k in zip(RNG.uniform(-.0045, .0045, 260), RNG.uniform(.0102, .0116, 260))]) + tie
    return S, P, cid, baby, p, coil, mid


def colors(P, mid, cid=None, extra=0.):
    """Koyu kül kahvesi; ak teller şakakta ve alın çizgisinde sık, tepede seyrek, tutam tutam."""
    az, over = around(P, mid); n = len(P); temple = step(34, 52, az) * step(112, 92, az) * step(1.655, 1.625, P[:, 2]); brow = step(.022, .004, over) * step(75, 55, az); lock = RNG.normal(0, 1, 4000)[cid] if cid is not None else RNG.normal(0, 1, n)
    share = np.clip(.13 + .17 * temple + .12 * brow + extra + .13 * lock, .03, .85); grey = RNG.random(n) < share; dark = np.array([.030, .024, .020]) * np.exp(RNG.normal(0, .28, n))[:, None]; ash = np.array([.205, .206, .208]) * np.exp(RNG.normal(-.12, .30, n))[:, None]; return np.clip(np.where(grey[:, None], ash, dark), .008, .75), float(grey.mean())


def hair(folder):
    start = time.time(); S, P, cid, baby, p, coil, mid = strands(folder); C, share = colors(P, mid, cid); B, _ = colors(p, mid, None, .10); rows = [(S, C, 0), (baby, B, 1), (coil, np.tile([.040, .020, .011], (len(coil), 1)), 1)]; K.write(rows, folder, "attila_sac"); long = np.linalg.norm(np.diff(S, axis=1), axis=2)
    print("SAC %d tel, ak %.0f%%, boy %.1f cm (en uzun ara %.1f cm), sure %.1f sn" % (len(S) + len(baby), share * 100, long.sum(1).mean() * 100, long.max() * 100, time.time() - start), flush=True); return rows


def look(folder, out, rows):
    """Önizleme: önden, çaprazdan, yandan ve arkadan."""
    import bpy
    from mathutils import Vector
    V, F, _, _, _ = head(folder); k = np.load(folder + "/k_kurk.npz"); bpy.ops.wm.read_factory_settings(use_empty=True); A._add_mesh("kafa", V, F, A._make_mat("ten", (.62, .42, .31, 1))); A._add_mesh("duvar", k["duvar_v"], k["duvar_f"], A._make_mat("beden", (.21, .12, .11, 1)))
    for i, (S, C, g) in enumerate(rows):
        light = C.mean(1) > .12
        for name, on, col in (("koyu", ~light, (.055, .045, .04, 1)), ("ak", light, (.60, .58, .55, 1))): A._add_curves(name + str(i), list(S[on][::2 if i == 0 else 1]), A._make_mat(name + str(i), col), .00016 if i < 2 else .0006)
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x = sc.render.resolution_y = 640; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"; sc.display.shading.show_shadows = True; sc.world = bpy.data.worlds.new("d"); sc.world.color = (.3, .31, .33); cam = bpy.data.objects.new("k", bpy.data.cameras.new("k")); cam.data.lens = 85; cam.data.clip_start = .02; bpy.context.collection.objects.link(cam); sc.camera = cam; os.makedirs(out, exist_ok=True)
    for name, at in (("on", (0, .95, 1.62)), ("capraz", (.62, .74, 1.66)), ("yan", (.97, .02, 1.62)), ("arka", (-.45, -.85, 1.66))):
        cam.location = at; cam.rotation_euler = (Vector((0, 0, 1.56)) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = "%s/sac_%s.png" % (out, name); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; made = hair(a[0])
    if len(a) > 1: look(a[0], a[1], made)
