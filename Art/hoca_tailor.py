"""Nasreddin Hoca'nın terzisi: çizgili entari, önü açık yün cübbe, şalvar. Kumaş, gövdenin üstüne fizik benzetimiyle dökülür (tailor.py).
Kullanım: blender -b --factory-startup -P Art/hoca_tailor.py -- <çalışma klasörü> <entari|salvar|cubbe|hepsi|agirlik> [önizleme klasörü]"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import *

HEM, COAT_HEM = .345, .245                                                                 # entari diz altına, cübbe baldıra iner
WAIST = (.955, 1.095)                                                                      # kuşağın alt ve üst kenarı
CY = .058                                                                                  # belin ortası


class Arm:
    """Kol ekseni: omuz, dirsek, bilek."""
    def __init__(s, body):
        s.p = [body.bones[k + "_l"] for k in ("upperarm", "lowerarm", "hand")]; s.a = s.p[1] - s.p[0]; s.b = s.p[2] - s.p[1]; s.la, s.lb = np.linalg.norm(s.a), np.linalg.norm(s.b); s.a, s.b = s.a / s.la, s.b / s.lb

    def along(s, P):
        """Omuzdan bileğe uzaklık oranı (0 omuz, 1 dirsek, 2 bilek) ve eksene uzaklık. P: |x| alınmış noktalar."""
        q = P - s.p[0]; t = np.clip((q @ s.a) / s.la, -.6, 1); d = np.linalg.norm(q - t[..., None] * s.a * s.la, axis=-1); r = P - s.p[1]; u = np.clip((r @ s.b) / s.lb, 0, 1.6); e = np.linalg.norm(r - u[..., None] * s.b * s.lb, axis=-1); return np.where(d <= e, t, 1 + u), np.minimum(d, e)


def mirror(c):
    return np.stack([np.abs(c[:, 0]), c[:, 1], c[:, 2]], 1)


def hull(V, zs, n=96):
    """Eteği saran düzgün zarf: her yükseklik ve yönde en dış yarıçap; kat aralarına girmez, etek ucundan aşağı da sürer."""
    a, r = np.arctan2(V[:, 1] - CY, V[:, 0]), np.hypot(V[:, 0], V[:, 1] - CY); T = np.zeros((len(zs), n)); np.maximum.at(T, (np.clip(np.searchsorted(zs, V[:, 2]), 0, len(zs) - 1), (a / (2 * math.pi) * n).astype(int) % n), r); first = np.flatnonzero((T > 0).mean(1) > .9)[0] + 2; T[:first] = T[first]
    for _ in range(3): T = np.maximum(T, np.maximum(np.roll(T, 1, 1), np.roll(T, -1, 1)))
    for _ in range(2): T[1:-1] = np.maximum(T[1:-1], np.maximum(T[:-2], T[2:]))
    for _ in range(6): T = .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1)); T[1:-1] = .5 * T[1:-1] + .25 * (T[:-2] + T[2:])
    def read(z, ang):
        u = np.clip(np.interp(z, zs, np.arange(len(zs))), 0, len(zs) - 1.001); v = (ang / (2 * math.pi) * n - .5) % n; i, j = u.astype(int), v.astype(int) % n; fu, fv = u - i, v - np.floor(v); k = (j + 1) % n; return (T[i, j] * (1 - fv) + T[i, k] * fv) * (1 - fu) + (T[i + 1, j] * (1 - fv) + T[i + 1, k] * fv) * fu
    return read


def tube_hull(t, ang, far, n=48):
    """Kolu saran düzgün zarf: kol boyunca ve çevresinde kumaşın en dış uzaklığı."""
    ts = np.arange(.30, 2.06, .05); T = np.zeros((len(ts), n)); np.maximum.at(T, (np.clip(np.searchsorted(ts, t), 0, len(ts) - 1), (ang / (2 * math.pi) * n).astype(int) % n), far); T[T <= 0] = np.median(far)
    for _ in range(3): T = np.maximum(T, np.maximum(np.roll(T, 1, 1), np.roll(T, -1, 1)))
    T[1:-1] = np.maximum(T[1:-1], np.maximum(T[:-2], T[2:]))
    for _ in range(5): T = .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1)); T[1:-1] = .5 * T[1:-1] + .25 * (T[:-2] + T[2:])
    def read(z, a):
        u = np.clip(np.interp(z, ts, np.arange(len(ts))), 0, len(ts) - 1.001); v = (a / (2 * math.pi) * n - .5) % n; i, j = u.astype(int), v.astype(int) % n; fu, fv = u - i, v - np.floor(v); k = (j + 1) % n; return (T[i, j] * (1 - fv) + T[i, k] * fv) * (1 - fu) + (T[i + 1, j] * (1 - fv) + T[i + 1, k] * fv) * fu
    return read


def oval(f, x, front, back, pleat=(), seed=0, waves=((7, .8), (11, 1.), (17, .55), (26, .25))):
    """Yüksekliğe göre değişen elips kesit: etek. pleat: aşağı indikçe açılan kat derinliği (yükseklik, metre)."""
    z = f.z.ravel(); a = ramp(z, *x); y0, y1 = ramp(z, *back), ramp(z, *front); c, b = (y0 + y1) / 2, (y1 - y0) / 2; q = np.sqrt((f.x / a[None, None]) ** 2 + ((f.y - c[None, None]) / b[None, None]) ** 2); d = (q - 1) * np.minimum(a, b)[None, None]
    if not len(pleat): return d
    g = np.random.default_rng(seed); ang = np.arctan2((f.y - c[None, None]) / b[None, None], f.x / a[None, None]); wave = np.zeros(d.shape)
    for n, amp in waves: wave = wave + amp * np.sin(n * ang + g.uniform(0, 6.28) + .5 * np.sin(2 * ang + g.uniform(0, 6.28)) + 1.1 * (f.z - .6))
    return d - ramp(z, *pleat)[None, None] * (wave / 1.6)


def robe(body, folder):
    """Entari: göğüste oturur, göbekten aşağı düz dökülür."""
    f = Field((-.56, -.26, .27), (.56, .36, 1.50)); arm = Arm(body); d = np.minimum(f.of(body.v, body.f), f.of(body.hv, body.hf)); X = np.abs(f.x); z = np.broadcast_to(f.z, d.shape)
    trunk = ramp(z, (.27, .020), (.95, .012), (1.02, .009), (1.09, .012), (1.17, .022), (1.26, .026), (1.33, .013), (1.42, .009)); w = step(.20, .26, np.broadcast_to(X, d.shape)); a = d - (trunk * (1 - w) + .026 * w)
    skirt = oval(f, ((.27, .262), (.60, .232), (.85, .208), (1.05, .204)), ((.27, .238), (.60, .236), (.85, .243), (1.0, .250), (1.05, .246)), ((.27, -.172), (.60, -.156), (.85, -.142), (1.05, -.132)), ((.27, .017), (.60, .012), (.85, .006), (.97, 0)), 3); k = step(1.03, .90, z); near = np.broadcast_to(X, d.shape) < .30; a = np.where(near, np.minimum(a, np.where(z < 1.03, skirt + .02 * (1 - k), 1.)), a)
    V, F = f.skin(blur(a, 4))
    def keep(c):
        t, _ = arm.along(mirror(c)); neck = ((c[:, 0] / .081) ** 2 + ((c[:, 1] + .024) / .093) ** 2 < 1) & (c[:, 2] > 1.34); return (c[:, 2] > HEM) & (c[:, 2] < np.where(c[:, 1] > .03, 1.425, 1.49)) & ~neck & ((t < 1.93) | (np.abs(c[:, 0]) < .30))
    V, F = carve(V, F, keep, 1500); V = even(V, F, rims(F)); V = smooth(V, edges(F), 5); t, _ = arm.along(mirror(V)); x = np.abs(V[:, 0]); print("ENTARI", len(V), "nokta, kenar", [(len(l), V[l].mean(0).round(2).tolist()) for l in rims(F)], flush=True)
    pin = np.where((V[:, 2] > WAIST[0] + .02) & (V[:, 2] < WAIST[1] - .02) & (x < .27), .45, 0.)
    for loop in rims(F):
        c = V[loop]; pin[loop] = 1. if c[:, 2].mean() > 1.3 else .55 if np.abs(c[:, 0]).mean() > .30 else 0.
    sleeve = step(.20, .28, x) * (V[:, 2] > .80); grow = np.clip(.10 + .85 * sleeve + .70 * step(.93, .80, V[:, 2]) * (1 - sleeve) + .35 * step(1.12, 1.18, V[:, 2]) * (1 - sleeve), 0, 1); U = V.copy(); walls = [wall(body, (-.62, -.30, .10), (.62, .36, 1.52))]
    out = drape(V, F, walls, 40, pin, grow, .01, .115, mass=.26, pull=16, shear=7, bend=1.3, gap=.0025, quality=4, note="entari"); out, F, U, pin, grow = finer(out, F, U, pin, grow); E = edges(F); out = smooth(out, E, 2); U = smooth(U, E, 2)
    out = drape(out, F, walls, 7, pin, grow, .01, .11, mass=.26, pull=22, shear=9, bend=2.2, gap=.002, quality=4, note="entari ince", rest=U); np.savez(folder + "/k_entari.npz", v=out, f=F, u=U); return out, F


def legs_(body, folder):
    """Şalvar: entarinin altından görünen paça, yün çorabın ağzına toplanır."""
    f = Field((-.30, -.22, .08), (.30, .24, .72)); d = f.of(body.v, body.f); X = np.broadcast_to(np.abs(f.x), d.shape); z = np.broadcast_to(f.z, d.shape); a = d - ramp(z, (.08, .006), (.15, .008), (.20, .026), (.30, .040), (.45, .044), (.60, .036), (.72, .030)); a = np.maximum(a, .008 - X)
    V, F = f.skin(blur(a, 4)); V, F = carve(V, F, lambda c: (c[:, 2] > .148) & (c[:, 2] < .68)); V = even(V, F, rims(F)); V = smooth(V, edges(F), 4); pin = np.zeros(len(V))
    for loop in rims(F): pin[loop] = 1
    grow = np.clip(.3 + .7 * step(.62, .45, V[:, 2]), 0, 1); U = V.copy(); walls = [wall(body, (-.30, -.24, .0), (.30, .26, .80))]; out = drape(V, F, walls, 34, pin, grow, .02, .16, mass=.30, pull=16, shear=7, bend=.7, gap=.0025, quality=4, note="salvar"); out, F, U = finer(out, F, U); out = smooth(out, edges(F), 4); np.savez(folder + "/k_salvar.npz", v=out, f=F, u=U); return out, F


def coat(body, folder):
    """Cübbe: omuzdan dökülen kalın yün, geniş kol, önü açık."""
    k = np.load(folder + "/k_entari.npz"); G, GF = k["v"], k["f"]; f = Field((-.62, -.30, .17), (.62, .40, 1.52)); arm = Arm(body); X = np.broadcast_to(np.abs(f.x), f.n); z = np.broadcast_to(f.z, f.n)
    g = vdb.FloatGrid.createLevelSetFromPolygons(G.astype(np.float32), quads=GF.astype(np.uint32), transform=f.t, halfWidth=12); u = np.empty(tuple(f.n), np.float32); g.copyToArray(u, ijk=tuple(int(q) for q in f.i0)); bare = np.minimum(f.of(body.v, body.f, .08), f.of(body.hv, body.hf, .08)); belt = .026 * step(WAIST[0] - .03, WAIST[0], z) * step(WAIST[1] + .03, WAIST[1], z) * (X < .29); base = np.where(X < .30, np.minimum(bare, np.abs(u) - .002 - belt), bare)
    P = np.stack(np.broadcast_arrays(np.abs(f.x), f.y, f.z), -1); t, far = arm.along(P); tube = far - ramp(t, (-.6, .055), (0, .074), (.5, .080), (1., .088), (1.5, .100), (2., .114), (2.6, .114)); trunk = solid(blur(base, 5) - ramp(z, (.17, .02), (.95, .020), (1.10, .020), (1.25, .016), (1.34, .012), (1.42, .010)))
    skirt = oval(f, ((.17, .305), (.60, .268), (.85, .240), (1.05, .232)), ((.17, .272), (.60, .268), (.85, .272), (1.0, .282), (1.10, .262)), ((.17, -.212), (.60, -.190), (.85, -.170), (1.05, -.158)), ((.17, .024), (.60, .015), (.90, .005), (1.05, 0)), 8, ((5, .9), (8, 1.), (13, .4))); body_part = np.where(X < .31, np.minimum(trunk, np.where(z < 1.05, skirt + .03 * step(.90, 1.05, z), 1.)), 1.); sleeve = np.where(X > .13, tube, 1.); a = np.minimum(body_part, sleeve); m = np.clip(.5 + .5 * (sleeve - body_part) / .03, 0, 1); a = np.where((X > .13) & (X < .34) & (z > 1.05), sleeve * (1 - m) + body_part * m - .03 * m * (1 - m), a)
    ring = hull(G[G[:, 2] < .93], np.arange(.17, .95, .02)); env = np.where(z < .93, np.hypot(f.x, f.y - CY) - ring(z, np.broadcast_to(np.arctan2(f.y - CY, f.x), f.n)) - .003, 1.); q = mirror(G); st, sf = arm.along(q); on = (q[:, 0] > .205) & (sf < .17) & (st > .3) & (G[:, 2] > .84); e1 = np.array([0, 1., 0]); e2 = np.cross(arm.a, e1); round_ = lambda A: np.arctan2((A - arm.p[0]) @ e2 - np.clip((A - arm.p[0]) @ arm.a / arm.la, 0, 1) * 0, (A - arm.p[0]) @ e1)
    cuff = tube_hull(st[on], round_(q[on]), sf[on]); env = np.minimum(env, np.where((t > .45) & (t < 1.93) & (X > .20), far - cuff(np.clip(t, .45, 1.93), round_(P)) - .003, 1.)); full = solid(np.minimum(np.where(X < .30, np.minimum(bare, np.abs(u) - .003 - belt), np.minimum(bare, np.abs(u) - .003)), env)); a = np.minimum(blur(a, 4), np.where((X < .30) | (t < 1.9), blur(full, 2) - .009, 1.)); V, F = f.skin(blur(a, 2))                     # cübbe hep entarinin dışında başlar
    def keep(c):
        x = np.abs(c[:, 0]); s, _ = arm.along(mirror(c)); neck = ((c[:, 0] / .099) ** 2 + ((c[:, 1] + .024) / .110) ** 2 < 1) & (c[:, 2] > 1.33); gap = (c[:, 1] > .0) & (x < ramp(c[:, 2], (.17, .098), (.60, .090), (1.0, .080), (1.2, .072), (1.33, .074), (1.40, .088)))
        return (c[:, 2] > COAT_HEM) & (c[:, 2] < 1.47) & ~neck & ~gap & ~((s > 1.90) & (x > .30))
    V, F = carve(V, F, keep, 2500); V = even(V, F, rims(F), 16); V = smooth(V, edges(F), 5); x = np.abs(V[:, 0]); print("CUBBE", len(V), "nokta, kenar", [(len(l), V[l].mean(0).round(2).tolist()) for l in rims(F)], flush=True)
    W, WF = f.skin(full); pin = .95 * step(1.325, 1.385, V[:, 2]) * step(.20, .15, x); sleeve = step(.20, .28, x) * (V[:, 2] > .80); grow = np.clip(.15 + .5 * sleeve + .5 * step(.95, .75, V[:, 2]) * (1 - sleeve), 0, 1); U = V.copy()
    out = drape(V, F, [(W, WF)], 34, pin, grow, .0, .07, mass=.55, pull=26, shear=12, bend=5., gap=.0025, quality=4, rub=30, note="cubbe"); out, F, U, pin = finer(out, F, U, pin); out = smooth(out, edges(F), 5); np.savez(folder + "/k_cubbe.npz", v=out, f=F, u=U); return out, F


COLOR = {"entari": (.80, .72, .56), "salvar": (.22, .14, .09), "cubbe": (.22, .25, .10)}


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; folder, job = a[0], a[1]; body = Body(folder)
    if job == "agirlik":
        import hoca_dress; hoca_dress.reweigh(body, folder)
    elif job == "hepsi":
        import hoca_dress; hoca_dress.dress(body, folder, a[2] if len(a) > 2 else None)
    else:
        V, F = {"entari": robe, "salvar": legs_, "cubbe": coat}[job](body, folder)
        if len(a) > 2:
            extra = []
            if job == "cubbe": k = np.load(folder + "/k_entari.npz"); extra = [(k["v"], k["f"], COLOR["entari"])]
            preview([(body.av, body.af, (.75, .52, .40)), (V, F, COLOR[job])] + extra, a[2] + "/on_" + job, ((0, 0), (180, 0), (90, 0)), (0, .02, .40 if job == "salvar" else .86), .85 if job == "salvar" else 1.55, (620, 760))
