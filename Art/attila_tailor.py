"""Attila'nın terzisi: vişne yün kaftan, bol keçe şalvar, kolsuz pullu zırhın deri gövdesi, kurt kürkü pelerinin postu (Docs/ATTILA.md).
Beden 1,68 m'dir; bütün ölçüler Battal'ın boyunda (1,88 m) verilir, çıktı K'ya bölünür. Böylece battal_dress.py ve hoca_dress.py'nin araçları olduğu gibi kullanılır.
Kullanım: blender -b --factory-startup -P Art/attila_tailor.py -- <çalışma klasörü> <kaftan|salvar|zirh|kurk|prova|hepsi|agirlik> [önizleme klasörü]"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hoca_tailor
from hoca_tailor import Arm, hull, mirror, oval
from tailor import *

K = 188 / 168                                                                              # terzi ölçeği
HEM, ARM_HEM = .555, .672                                                                  # kaftan dizin hemen üstüne, zırh uyluğun ortasına iner
WAIST = 1.055                                                                              # kemerin ortası
CY = .055                                                                                  # belin ortası
hoca_tailor.CY = CY


class Tall(Body):
    """Battal'ın boyuna büyütülmüş beden."""
    def __init__(s, folder):
        super().__init__(folder); s.v, s.hv, s.av = s.v * K, s.hv * K, s.av * K; s.bones = {n: p * K for n, p in s.bones.items()}


def cloth(f, V, F, wide=12):
    """Kumaşın işaretsiz uzaklığı."""
    g = vdb.FloatGrid.createLevelSetFromPolygons(V.astype(np.float32), quads=F.astype(np.uint32), transform=f.t, halfWidth=wide); u = np.empty(tuple(f.n), np.float32); g.copyToArray(u, ijk=tuple(int(q) for q in f.i0)); return np.abs(u)


def told(name, V, F):
    print(name, len(V), "nokta, kenar", [(len(l), V[l].mean(0).round(2).tolist()) for l in rims(F)], flush=True)


def robe(body, folder):
    """Kaftan: kalın yün; kolu bilekte daralır, dirsekte katlanır, eteği dizin üstünde biter."""
    f = Field((-.64, -.30, .46), (.64, .40, 1.68)); arm = Arm(body); d = np.minimum(f.of(body.v, body.f), f.of(body.hv, body.hf)); X = np.abs(f.x); z = np.broadcast_to(f.z, d.shape); P = np.stack(np.broadcast_arrays(X, f.y, f.z), -1); t, _ = arm.along(P)
    w = step(.235, .295, np.broadcast_to(X, d.shape)); a = d - (.0085 * (1 - w) + ramp(t, (0, .012), (.5, .017), (.9, .022), (1.25, .026), (1.6, .018), (1.9, .010), (2., .008)) * w)
    skirt = oval(f, ((.46, .272), (.60, .264), (.80, .246), (.95, .224), (1.06, .203)), ((.46, .262), (.60, .256), (.80, .244), (.95, .228), (1.06, .230)), ((.46, -.186), (.60, -.176), (.80, -.158), (.95, -.144), (1.06, -.118)), ((.46, .015), (.70, .011), (.90, .004), (1.0, 0)), 5); k = step(1.07, .96, z); near = np.broadcast_to(X, d.shape) < .33; a = np.where(near & (z < 1.07), np.minimum(a, skirt + .02 * (1 - k)), a)
    V, F = f.skin(blur(a, 4))
    def keep(c):
        s, _ = arm.along(mirror(c)); neck = ((c[:, 0] / .090) ** 2 + ((c[:, 1] + .010) / .100) ** 2 < 1) & (c[:, 2] > 1.50); return (c[:, 2] > HEM) & (c[:, 2] < np.where(c[:, 1] > .03, 1.585, 1.645)) & ~neck & ((s < 1.93) | (np.abs(c[:, 0]) < .34))
    V, F = carve(V, F, keep, 1500); V = even(V, F, rims(F)); V = smooth(V, edges(F), 5); x = np.abs(V[:, 0]); s, _ = arm.along(mirror(V)); told("KAFTAN", V, F)
    pin = np.where((V[:, 2] > WAIST - .05) & (V[:, 2] < WAIST + .05) & (x < .29), .5, 0.)
    for loop in rims(F):
        c = V[loop]; pin[loop] = 1. if c[:, 2].mean() > 1.45 else .7 if np.abs(c[:, 0]).mean() > .30 else 0.
    sleeve = step(.255, .32, x) * (V[:, 2] > .90); low = sleeve * step(.35, .75, s) * step(1.9, 1.6, s); grow = np.clip(.05 + .95 * low + .55 * step(.98, .84, V[:, 2]) * (1 - sleeve), 0, 1); U = V.copy(); walls = [wall(body, (-.68, -.34, .30), (.68, .42, 1.68))]
    out = drape(V, F, walls, 36, pin, grow, .0, .14, mass=.34, pull=16, shear=7, bend=1.6, gap=.0025, quality=4, note="kaftan"); out, F, U, pin, grow = finer(out, F, U, pin, grow); E = edges(F); out = smooth(out, E, 2); U = smooth(U, E, 2)
    out = drape(out, F, walls, 7, pin, grow, .0, .13, mass=.34, pull=22, shear=9, bend=2.6, gap=.002, quality=4, note="kaftan ince", rest=U); np.savez(folder + "/k_kaftan.npz", v=out, f=F, u=U); return out, F


def legs_(body, folder):
    """Keçe şalvar: bol, paçası çizmenin kürklü ağzına toplanır ve üstünden taşar."""
    f = Field((-.32, -.24, .34), (.32, .30, .98)); d = f.of(body.v, body.f); X = np.broadcast_to(np.abs(f.x), d.shape); z = np.broadcast_to(f.z, d.shape); a = d - ramp(z, (.34, .004), (.405, .006), (.45, .034), (.56, .042), (.70, .030), (.86, .016), (.98, .010)); a = np.maximum(a, .006 - X)
    V, F = f.skin(blur(a, 3)); V, F = carve(V, F, lambda c: (c[:, 2] > .385) & (c[:, 2] < .92)); V = even(V, F, rims(F)); V = smooth(V, edges(F), 4); pin = np.zeros(len(V))
    for loop in rims(F): pin[loop] = 1
    pin = np.maximum(pin, step(.425, .405, V[:, 2])); grow = np.clip(.25 + .75 * step(.85, .62, V[:, 2]), 0, 1) * step(.40, .46, V[:, 2]); U = V.copy(); walls = [wall(body, (-.32, -.26, .20), (.32, .32, 1.06))]
    out = drape(V, F, walls, 32, pin, grow, .0, .16, mass=.34, pull=16, shear=7, bend=1.2, gap=.002, quality=4, note="salvar"); out, F, U = finer(out, F, U); out = smooth(out, edges(F), 4); told("SALVAR", out, F); np.savez(folder + "/k_salvar.npz", v=out, f=F, u=U); return out, F


def plate(body, folder):
    """Zırhın deri gövdesi: kolsuz, belde sıkılır, eteği dört parçadır (ön, arka ve iki yan yırtmaç). Kalın olduğu için dökülmez, biçimi hesapla verilir."""
    k = np.load(folder + "/k_kaftan.npz"); G, GF = k["v"], k["f"]; f = Field((-.40, -.32, .62), (.40, .38, 1.74), .007); arm = Arm(body); X = np.broadcast_to(np.abs(f.x), f.n); z = np.broadcast_to(f.z, f.n); P = np.stack(np.broadcast_arrays(np.abs(f.x), f.y, f.z), -1); t, far = arm.along(P)
    base = np.minimum(f.of(body.v, body.f, .08), cloth(f, G, GF) - .002); base = np.where((t > .16) & (far < .13) & (X > .235), .09, base); trunk = solid(blur(np.where(X < .30, base, .09), 4) - ramp(z, (.62, .012), (.98, .010), (1.02, .006), (1.09, .006), (1.18, .012), (1.34, .013), (1.50, .009), (1.60, .007)))
    skirt = oval(f, ((.62, .298), (.80, .272), (.95, .244), (1.06, .216)), ((.62, .284), (.80, .268), (.95, .246), (1.06, .240)), ((.62, -.204), (.80, -.180), (.95, -.158), (1.06, -.126)), ((.62, .006), (.80, .004), (1.0, 0)), 9, ((3, .8), (5, 1.))); a = np.minimum(trunk, np.where(z < 1.06, skirt + .02 * step(.94, 1.06, z), 1.))
    ring = hull(G[(G[:, 2] < 1.0) & (np.abs(G[:, 0]) < .33)], np.arange(.52, 1.02, .02)); env = np.where(z < 1.0, np.hypot(f.x, f.y - CY) - ring(z, np.broadcast_to(np.arctan2(f.y - CY, f.x), f.n)) - .005, 1.); a = np.minimum(a, env); V, F = f.skin(blur(a, 5))
    def keep(c):
        x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; neck = ((c[:, 0] / .122) ** 2 + ((y + .008) / .124) ** 2 < 1) & (z > 1.48); hole = x > .200 + .16 * step(1.335, 1.265, z); front = (y > CY) & (x < ramp(z, (ARM_HEM, .050), (.80, .034), (.955, .009), (.985, -.01))); back = (y < CY) & (x < ramp(z, (ARM_HEM, .020), (.955, .006), (.985, -.01))); side = (np.abs(y - .035) < ramp(z, (ARM_HEM, .015), (.93, .005), (.955, -.01))) & (x > .12)
        return (z > ARM_HEM) & (z < 1.70) & ~neck & ~hole & ~front & ~back & ~side
    V, F = carve(V, F, keep, 2500); V = even(V, F, rims(F), 40); V = smooth(V, edges(F), 6); V, F, U = finer(V, F, V); V = smooth(V, edges(F), 5); told("ZIRH", V, F); np.savez(folder + "/k_zirh.npz", v=V, f=F, u=V); return V, F


def cape(body, folder):
    """Pelerinin postu: omuz başını, kolun üst yarısını ve kürek kemiklerini örter, önü açıktır. Kürkü attila_fur.py eker."""
    k, p = np.load(folder + "/k_kaftan.npz"), np.load(folder + "/k_zirh.npz"); f = Field((-.46, -.34, 1.16), (.46, .34, 1.74), .007); arm = Arm(body); P = np.stack(np.broadcast_arrays(np.abs(f.x), f.y, f.z), -1); t, far = arm.along(P); z = np.broadcast_to(f.z, f.n)
    base = np.minimum(np.minimum(f.of(body.v, body.f, .08), f.of(body.hv, body.hf, .08)), np.minimum(cloth(f, k["v"], k["f"]), cloth(f, p["v"], p["f"]) - .003)); base = blur(base, 6) - .0175 - .002 * step(1.50, 1.60, z); V, F = f.skin(blur(solid(base), 3))
    def keep(c):
        x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; s, r = arm.along(mirror(c)); wave = .010 * np.sin(c[:, 0] * 21 + 1.3) + .007 * np.sin(c[:, 0] * 47 + 2 * y * 30); neck = ((c[:, 0] / .108) ** 2 + ((y + .004) / .112) ** 2 < 1) & (z > 1.50); face = y > .015
        low = np.where(face, 1.385 + .02 * step(.20, .13, x), 1.330 - .020 * step(.16, .0, x)) + wave; open_ = face & (x < ramp(z, (1.36, .128), (1.42, .104), (1.50, .098), (1.56, .104), (1.62, .110))); out = (s > .40 + wave * 1.5) & (x > .24); return (z > np.where((x > .245) & (s > .05), 1.16, low)) & ~neck & ~open_ & ~out
    V, F = carve(V, F, keep, 2500); V = even(V, F, rims(F), 20); V = smooth(V, edges(F), 8); told("KURK", V, F); np.savez(folder + "/k_post.npz", v=V, f=F, u=V); return V, F


COLOR = {"kaftan": (.36, .07, .09), "salvar": (.42, .38, .32), "zirh": (.24, .15, .10), "kurk": (.44, .43, .42)}


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; folder, job = a[0], a[1]; body = Tall(folder)
    if job in ("hepsi", "agirlik"):
        import attila_dress; attila_dress.reweigh(body, folder) if job == "agirlik" else attila_dress.dress(body, folder, a[2] if len(a) > 2 else None)
    elif job == "prova":                                                                   # gölge ve ağırlık hesaplamadan yalnız biçime bakılır
        import attila_dress; attila_dress.show(attila_dress.dress(body, folder, "bak"), a[2])
    else:
        V, F = {"kaftan": robe, "salvar": legs_, "zirh": plate, "kurk": cape}[job](body, folder)
        if len(a) > 2:
            extra = []
            for name, on in (("kaftan", job in ("zirh", "kurk")), ("zirh", job == "kurk")):
                if on: q = np.load(folder + "/k_%s.npz" % name); extra.append((q["v"], q["f"], COLOR[name]))
            low = job == "salvar"; preview([(body.av, body.af, (.75, .52, .40)), (V, F, COLOR[job])] + extra, a[2] + "/on_a" + job, ((0, 0), (180, 0), (90, 0)), (0, .02, .62 if low else 1.05 if job != "kurk" else 1.38), .85 if low else 1.35 if job != "kurk" else .75, (620, 860) if job != "kurk" else (860, 760))
