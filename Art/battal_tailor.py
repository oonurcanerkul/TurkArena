"""Battal Gazi'nin terzisi: lacivert keten cübbe, deri astarlı pullu zırhın gövdesi, şalvar. Kumaş, gövdenin üstüne fizik benzetimiyle dökülür (tailor.py).
Kullanım: blender -b --factory-startup -P Art/battal_tailor.py -- <çalışma klasörü> <cubbe|salvar|zirh|hepsi|agirlik> [önizleme klasörü]"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoca_tailor
from hoca_tailor import Arm, hull, mirror, oval, tube_hull
from tailor import *

HEM, ARM_HEM = .335, .530                                                                  # cübbe baldıra, zırh dizin hemen üstüne iner
WAIST = 1.075                                                                              # kemerin ortası
CY = .042                                                                                  # belin ortası
hoca_tailor.CY = CY


def robe(body, folder):
    """Cübbe: gövdede dar (zırhın altında kalır), kolu ve eteği boldur."""
    f = Field((-.62, -.28, .26), (.62, .38, 1.68)); arm = Arm(body); d = np.minimum(f.of(body.v, body.f), f.of(body.hv, body.hf)); X = np.abs(f.x); z = np.broadcast_to(f.z, d.shape); P = np.stack(np.broadcast_arrays(X, f.y, f.z), -1); t, _ = arm.along(P)
    w = step(.215, .275, np.broadcast_to(X, d.shape)); a = d - (.0075 * (1 - w) + ramp(t, (0, .009), (.75, .012), (1.05, .026), (1.4, .024), (1.75, .012), (2., .009)) * w)
    skirt = oval(f, ((.26, .268), (.60, .236), (.90, .208), (1.08, .180)), ((.26, .238), (.60, .222), (.90, .198), (1.08, .192)), ((.26, -.178), (.60, -.150), (.90, -.124), (1.08, -.100)), ((.26, .021), (.60, .015), (.90, .004), (1.02, 0)), 5); k = step(1.08, .96, z); near = np.broadcast_to(X, d.shape) < .31; a = np.where(near & (z < 1.08), np.minimum(a, skirt + .02 * (1 - k)), a)
    V, F = f.skin(blur(a, 4))
    def keep(c):
        s, _ = arm.along(mirror(c)); neck = ((c[:, 0] / .086) ** 2 + ((c[:, 1] + .016) / .096) ** 2 < 1) & (c[:, 2] > 1.50); return (c[:, 2] > HEM) & (c[:, 2] < np.where(c[:, 1] > .03, 1.585, 1.645)) & ~neck & ((s < 1.90) | (np.abs(c[:, 0]) < .32))
    V, F = carve(V, F, keep, 1500); V = even(V, F, rims(F)); V = smooth(V, edges(F), 5); x = np.abs(V[:, 0]); s, _ = arm.along(mirror(V)); print("CUBBE", len(V), "nokta, kenar", [(len(l), V[l].mean(0).round(2).tolist()) for l in rims(F)], flush=True)
    pin = np.where((V[:, 2] > WAIST - .05) & (V[:, 2] < WAIST + .05) & (x < .26), .5, 0.)
    for loop in rims(F):
        c = V[loop]; pin[loop] = 1. if c[:, 2].mean() > 1.45 else .6 if np.abs(c[:, 0]).mean() > .30 else 0.
    sleeve = step(.235, .30, x) * (V[:, 2] > .90); low = sleeve * step(.70, 1.0, s) * step(1.9, 1.6, s); grow = np.clip(.05 + .95 * low + .70 * step(.98, .84, V[:, 2]) * (1 - sleeve), 0, 1); U = V.copy(); walls = [wall(body, (-.66, -.32, .10), (.66, .40, 1.68))]
    out = drape(V, F, walls, 36, pin, grow, .0, .12, mass=.26, pull=16, shear=7, bend=1.0, gap=.0025, quality=4, note="cubbe"); out, F, U, pin, grow = finer(out, F, U, pin, grow); E = edges(F); out = smooth(out, E, 2); U = smooth(U, E, 2)
    out = drape(out, F, walls, 7, pin, grow, .0, .115, mass=.26, pull=22, shear=9, bend=1.9, gap=.002, quality=4, note="cubbe ince", rest=U); np.savez(folder + "/k_cubbe.npz", v=out, f=F, u=U); return out, F


def legs_(body, folder):
    """Şalvar: eteğin altından yalnız koşarken görünür, paçası çizmenin içine girer."""
    f = Field((-.30, -.22, .30), (.30, .28, .94)); d = f.of(body.v, body.f); X = np.broadcast_to(np.abs(f.x), d.shape); z = np.broadcast_to(f.z, d.shape); a = d - ramp(z, (.30, .003), (.46, .004), (.53, .022), (.62, .028), (.80, .016), (.94, .010)); a = np.maximum(a, .006 - X)
    V, F = f.skin(blur(a, 3)); V, F = carve(V, F, lambda c: (c[:, 2] > .36) & (c[:, 2] < .88)); V = even(V, F, rims(F)); V = smooth(V, edges(F), 4); pin = np.zeros(len(V))
    for loop in rims(F): pin[loop] = 1
    pin = np.maximum(pin, step(.47, .44, V[:, 2])); grow = np.clip(.25 + .75 * step(.75, .55, V[:, 2]), 0, 1) * step(.44, .52, V[:, 2]); U = V.copy(); walls = [wall(body, (-.30, -.24, .16), (.30, .30, 1.02))]
    out = drape(V, F, walls, 28, pin, grow, .0, .13, mass=.30, pull=16, shear=7, bend=.8, gap=.002, quality=4, note="salvar"); out, F, U = finer(out, F, U); out = smooth(out, edges(F), 4); np.savez(folder + "/k_salvar.npz", v=out, f=F, u=U); return out, F


def plate(body, folder):
    """Zırhın deri gövdesi: belde kemerle sıkılır, dize kadar iner, önü ve arkası yırtmaçlıdır. Kalın olduğu için dökülmez, biçimi hesapla verilir."""
    k = np.load(folder + "/k_cubbe.npz"); G, GF = k["v"], k["f"]; f = Field((-.50, -.30, .48), (.50, .36, 1.74), .007); arm = Arm(body); X = np.broadcast_to(np.abs(f.x), f.n); z = np.broadcast_to(f.z, f.n)
    g = vdb.FloatGrid.createLevelSetFromPolygons(G.astype(np.float32), quads=GF.astype(np.uint32), transform=f.t, halfWidth=12); u = np.empty(tuple(f.n), np.float32); g.copyToArray(u, ijk=tuple(int(q) for q in f.i0)); bare = f.of(body.v, body.f, .08); base = np.minimum(bare, np.abs(u) - .002); P = np.stack(np.broadcast_arrays(np.abs(f.x), f.y, f.z), -1); t, far = arm.along(P)
    trunk = solid(blur(np.where(X < .30, base, .09), 4) - ramp(z, (.48, .012), (.98, .010), (1.04, .005), (1.11, .005), (1.20, .012), (1.34, .012), (1.50, .008), (1.60, .007)))
    skirt = oval(f, ((.48, .292), (.60, .272), (.90, .232), (1.08, .190)), ((.48, .262), (.60, .254), (.90, .224), (1.08, .200)), ((.48, -.200), (.60, -.184), (.90, -.146), (1.08, -.108)), ((.48, .009), (.80, .005), (1.0, 0)), 9, ((3, .8), (5, 1.))); body_part = np.where(X < .33, np.minimum(trunk, np.where(z < 1.08, skirt + .02 * step(.94, 1.08, z), 1.)), 1.)
    ring = hull(G[G[:, 2] < 1.0], np.arange(.30, 1.02, .02)); env = np.where(z < 1.0, np.hypot(f.x, f.y - CY) - ring(z, np.broadcast_to(np.arctan2(f.y - CY, f.x), f.n)) - .005, 1.); q = mirror(G); st, sf = arm.along(q); on = (q[:, 0] > .235) & (sf < .15) & (st > .28) & (st < 1.2) & (G[:, 2] > .95); e1 = np.array([0, 1., 0]); e2 = np.cross(arm.a, e1); round_ = lambda A: np.arctan2((A - arm.p[0]) @ e2, (A - arm.p[0]) @ e1)
    cuff = tube_hull(st[on], round_(q[on]), sf[on]); sleeve = np.where(X > .14, far - np.maximum(ramp(t, (-.6, .058), (0, .078), (.4, .077), (.9, .080)), np.where(t > .3, cuff(np.clip(t, .32, .95), round_(P)) + .006, 0)), 1.); m = np.clip(.5 + .5 * (sleeve - body_part) / .035, 0, 1); a = np.minimum(np.minimum(body_part, sleeve), env); a = np.where((X > .14) & (X < .36) & (z > 1.10), np.minimum(a, sleeve * (1 - m) + body_part * m - .035 * m * (1 - m)), a)
    V, F = f.skin(blur(a, 5))
    def keep(c):
        x = np.abs(c[:, 0]); s, _ = arm.along(mirror(c)); neck = ((c[:, 0] / .116) ** 2 + ((c[:, 1] + .016) / .116) ** 2 < 1) & (c[:, 2] > 1.50); slit = x < ramp(c[:, 2], (ARM_HEM, .019), (.70, .013), (.875, .0045), (.90, -.01))
        return (c[:, 2] > ARM_HEM) & (c[:, 2] < 1.70) & ~neck & ~slit & ~((s > .80) & (x > .27) & (c[:, 2] > .95))
    V, F = carve(V, F, keep, 2500); V = even(V, F, rims(F), 16); V = smooth(V, edges(F), 6); V, F, U = finer(V, F, V); V = smooth(V, edges(F), 5); print("ZIRH", len(V), "nokta, kenar", [(len(l), V[l].mean(0).round(2).tolist()) for l in rims(F)], flush=True); np.savez(folder + "/k_zirh.npz", v=V, f=F, u=V); return V, F


COLOR = {"cubbe": (.13, .18, .32), "salvar": (.24, .20, .16), "zirh": (.30, .19, .12)}


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; folder, job = a[0], a[1]; body = Body(folder)
    if job in ("hepsi", "agirlik"):
        import battal_dress; battal_dress.reweigh(body, folder) if job == "agirlik" else battal_dress.dress(body, folder, a[2] if len(a) > 2 else None)
    else:
        V, F = {"cubbe": robe, "salvar": legs_, "zirh": plate}[job](body, folder)
        if len(a) > 2:
            extra = []
            if job == "zirh": k = np.load(folder + "/k_cubbe.npz"); extra = [(k["v"], k["f"], COLOR["cubbe"])]
            preview([(body.av, body.af, (.75, .52, .40)), (V, F, COLOR[job])] + extra, a[2] + "/on_b" + job, ((0, 0), (180, 0), (90, 0)), (0, .02, .62 if job == "salvar" else .95), .85 if job == "salvar" else 1.75, (620, 860))
