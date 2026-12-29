"""Eşeğin iskeleti, deri ağırlıkları, yürüyüşü, tüyü ve Unreal çıktısı. Beden Art/donkey.py'den, semer ve yular Art/donkey_tack.py'den gelir.
Yürüyüş kuruludur: her toynağın bastığı yer ve an önce belirlenir, bacak eklemleri o yere göre çözülür; toynak yerde kaymaz.
Kullanım: blender -b --factory-startup -P Art/donkey_rig.py -- <çalışma klasörü> <iş> [önizleme klasörü]     işler: yuru, tuy, cikti"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import donkey as D
from donkey import EYE, FACE, LID, LONG, NOSE, OUT, POLL, SLIT, X, at, lip
from tailor import compact, edges, normals, smooth, step, tree

FPS, SPAN = 30, 5.6                                                                        # tanıtım kısa sürer, artanı son pozdur
SPEED, SLOW, STOP = 1.15, 1.95, 2.65                                                       # yürüyüş hızı, yavaşlamanın başı, duruş (sn)
BEAT, DUTY = 1.02, .62                                                                     # adım döngüsü (sn), toynağın yerde kaldığı pay
WAY = SPEED * (SLOW + (STOP - SLOW) / 2)                                                   # giriş yolu, metre
BRAY = ((.10, .62), (1.12, .60), (2.15, .58), (3.18, .50))                                  # gerçek anırma kaydının dört "ii-aa"sı: başlangıç, güç. "ii" a..a+.34, "aa" a+.48..a+.90
HUSH = 4.1                                                                                 # anırma biter, uzanan baş iner

# ---------- iskelet
BONES = [("kok", None, (0, 0, 0)), ("sagri", "kok", (0, -.36, .98)), ("bel", "sagri", (0, -.20, .98)), ("sirt", "bel", (0, -.02, .97)), ("gogus", "sirt", (0, .18, .96)),
         ("boyun1", "gogus", (0, .40, .985)), ("boyun2", "boyun1", (0, .50, 1.075)), ("boyun3", "boyun2", (0, .61, 1.175)), ("bas", "boyun3", (0, .715, 1.285)), ("cene", "bas", tuple(at(.20, -.012))),
         ("kuyruk1", "sagri", (0, -.46, 1.02)), ("kuyruk2", "kuyruk1", (0, -.545, .93)), ("kuyruk3", "kuyruk2", (0, -.562, .81)), ("kuyruk4", "kuyruk3", (0, -.566, .68))]
FORE = (("kurek", (.090, .310, 1.040)), ("pazu", (.113, .425, .800)), ("onkol", (.117, .325, .625)), ("onincik", (.109, .304, .345)), ("onbilek", (.106, .298, .138)), ("ontirnak", (.106, .322, .082)))
HIND = (("uyluk", (.100, -.335, .930)), ("baldir", (.124, -.262, .665)), ("incik", (.110, -.462, .440)), ("bilek", (.1065, -.449, .148)), ("tirnak", (.106, -.424, .084)))
for side, m in (("_l", 1), ("_r", -1)):
    BONES += [("kulak" + side, "bas", (.041 * m, .708, 1.352)), ("kapak" + side, "bas", tuple(EYE * [m, 1, 1]))]
    for chain, top in ((FORE, "gogus"), (HIND, "sagri")):
        for i, (n, p) in enumerate(chain): BONES.append((n + side, chain[i - 1][0] + side if i else top, (p[0] * m, p[1], p[2])))
NAMES = [b[0] for b in BONES]; ROW = {n: i for i, n in enumerate(NAMES)}; UP = [ROW[b[1]] if b[1] else -1 for b in BONES]; REST = np.array([b[2] for b in BONES], float)


def links(P, joints, wide, turn=None):
    """Zincirin parçalarına yumuşak paylaşım: her eklemde iki yanın açıortay düzlemi ayırır."""
    J = np.array(joints, float); d = np.diff(J, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; W = []; left = np.ones(len(P))
    for k in range(1, len(J) - 1):
        n = d[k - 1] + d[k] if not turn or turn[k - 1] is None else np.array(turn[k - 1], float); n = n / np.linalg.norm(n); b = step(-wide[k - 1], wide[k - 1], (P - J[k]) @ n); W.append(left * (1 - b)); left = left * b
    return np.stack(W + [left], 1)


def far(P, part):
    """Noktanın bir kesit modelinin yüzüne uzaklığı."""
    b = tree(*part); return np.array([b.find_nearest(p)[3] for p in P.tolist()])


def weigh(name, V, F):
    W = np.zeros((len(V), len(BONES)))
    if name[:-2] in ("kulak",): W[:, ROW[name]] = 1; return W
    if name[:-2] == "goz" or name == "disust": W[:, ROW["bas"]] = 1; return W
    if name == "disalt": W[:, ROW["cene"]] = 1; return W
    if "toynak" in name: W[:, ROW[name.replace("toynak", "tirnak").replace("arka", "")]] = 1; return W
    A = V * [0, 1, 1] + np.abs(V) * [1, 0, 0]; body = links(V, ((0, -.60, .98), (0, -.24, .98), (0, -.04, .97), (0, .16, .96), (0, .40, .96)), (.09, .09, .09)); neck = links(V, ((0, .18, .81), (0, .42, 1.0), (0, .505, 1.08), (0, .612, 1.178), (0, .74, 1.31)), (.07, .055, .055), ((0, .8, .6), None, None))
    trunk = np.zeros_like(W)
    for k, n in enumerate(("sagri", "bel", "sirt", "gogus")): trunk[:, ROW[n]] = body[:, k] * neck[:, 0]
    for k, n in enumerate(("boyun1", "boyun2", "boyun3")): trunk[:, ROW[n]] = neck[:, k + 1]
    r, s, v = D.deep(V); near = np.flatnonzero((s > -.25) & (s < 1.1) & (np.abs(v) < .20)); h = np.zeros(len(V)); h[near] = step(.045, .004, far(V[near], D.head())); h = np.where((s > .45) & (s < 1.1) & (np.abs(v) < .11), 1, h); W = trunk * (1 - h)[:, None]                                          # baş payı
    c = lip(s) - v; wide = np.interp(s, (.72, .90), (.028, .003)); j = step(-1, 1, c / wide) * step(.30, .72, s); e = A - EYE; u, up, w = e @ SLIT, e @ LID, e @ OUT; angle = np.degrees(np.arctan2(up, np.maximum(w, 1e-6))); gap = 1 - (u / .0235) ** 2
    lid = np.where((np.linalg.norm(e, axis=1) < .045) & (w > 0) & (up > -.002), np.clip(gap, 0, 1) * step(78, 34, angle) * step(.045, .034, np.linalg.norm(e, axis=1)), 0); W[:, ROW["cene"]] = h * j
    for side, m in (("_l", 1), ("_r", -1)): W[:, ROW["kapak" + side]] = h * (1 - j) * lid * (V[:, 0] * m > 0)
    W[:, ROW["bas"]] += h * (1 - j) * (1 - lid)
    if name == "bas": return smooth(W, edges(F), 2)
    q = (A - [.10, .33, .885]) @ D.turned(18) / [.085, .11, .19]; high, wide_ = A[:, 2], A[:, 0]; blade = .70 * step(1.30, .50, np.linalg.norm(q, axis=1)) * step(.03, .09, wide_)
    for chain, model, room, wide, turn, slack in ((FORE, D.FORE, .075, (.07, .055, .022, .016, .010), None, 1.), (HIND, D.HIND, .100, (.07, .028, .016, .010), (None, (0, -.75, -.66), None, None), None)):
        joints = [p for _, p in chain]; last = np.array(joints[-1]); inner = links(A, joints + [tuple(last + [0, .02, -.08])], wide, turn); d = far(A, D.tube(model, n=60)); near = np.interp(high, (.56, .72), (.022 if slack else .060, room)); m = step(near, .0, d) * (step(1.02, .74, high) if slack is None else step(.90, .66, high) * (1 - step(.345, .43, A[:, 1]) * step(.57, .68, high))) * (1 if slack is None else np.maximum(step(.60, .52, high), step(.015, .075, wide_))); m = np.maximum(m, blade) if slack else m; W *= (1 - m)[:, None]
        for sign, side in ((1, "_l"), (-1, "_r")):
            here = m * np.where(V[:, 0] * sign > 0, 1, 0)
            for k, (n, _) in enumerate(chain): W[:, ROW[n + side]] += here * inner[:, k]
    t = links(V, ((0, -.46, 1.02), (0, -.545, .93), (0, -.562, .81), (0, -.566, .68), (0, -.565, .56)), (.03, .03, .03)); m = step(.030, .004, far(V, D.tube(D.TAIL))) * step(-.470, -.525, V[:, 1]); W *= (1 - m)[:, None]
    for k in range(4): W[:, ROW["kuyruk%d" % (k + 1)]] += m * t[:, k]
    W = smooth(W, edges(F), 40); return W / W.sum(1)[:, None]


# ---------- yürüyüş
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def about(axis, a): k = np.asarray(axis, float); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def soft(x): x = min(1., max(0., x)); return x * x * x * (10 - 15 * x + 6 * x * x)
def bump(t, a, b): return math.sin(math.pi * min(1., max(0., (t - a) / (b - a)))) ** 2
def held(t, a, b): return soft((t - a + .03) / .12) * (1 - soft((t - b + .10) / .15))          # çabuk açılır, ses sürdükçe açık kalır


def road(t):
    """Gövdenin yolu: sabit hız, sonra yumuşak duruş. Sıfırda biter."""
    if t <= SLOW: return SPEED * t - WAY
    u = min(1., (t - SLOW) / (STOP - SLOW)); return SPEED * SLOW - WAY + SPEED * (STOP - SLOW) * (u - u ** 3 + .5 * u ** 4)


LEGS = {"arka_l": (HIND, 1, 0., .035), "on_l": (FORE, 1, .25, -.020), "arka_r": (HIND, -1, .5, -.065), "on_r": (FORE, -1, .75, .030)}                     # basış sırası: sol arka, sol ön, sağ arka, sağ ön; duruşta ayakların doğal dağınıklığı


def footfalls(phase, rest):
    """[(bastığı an, kalktığı an, yer)]"""
    out = []; k = -2
    while True:
        land = (k + phase) * BEAT; spot = road(land + .5 * DUTY * BEAT) + (rest if land + .5 * DUTY * BEAT > SLOW else 0); k += 1
        if out and land > SLOW and spot - out[-1][2] < .03: out[-1][1] = 99.; return out
        out.append([land, land + DUTY * BEAT, spot])


def hoof(t, falls, high):
    """(yer, yükseklik, eğim, bilek açısı, bükülme) t anında."""
    for i, (land, off, spot) in enumerate(falls):
        if t < off:
            u = (t - land) / (DUTY * BEAT); tilt = math.radians(7) * (1 - soft((t - land) / .07)); heel = soft((u - .80) / .20) if off < 90 else 0; sink = math.radians(15) * math.sin(math.pi * min(1, max(0, u))) if off < 90 else math.radians(4) * soft(u); return spot, 0., tilt - math.radians(34) * heel, sink * (1 - heel) - math.radians(24) * heel, 0.
        after = falls[i + 1] if i + 1 < len(falls) else None
        if after and t < after[0]:
            u = (t - off) / (after[0] - off); go = u - math.sin(2 * math.pi * u) / (2 * math.pi); lift = high * math.sin(math.pi * u ** .8) ** 1.15; tilt = np.interp(u, (0, .22, .60, .85, 1), (-34, -52, -14, 9, 7)); fold = np.interp(u, (0, .25, .65, 1), (-24, -44, -14, 0)); return spot + (after[2] - spot) * go, lift, math.radians(float(tilt)), math.radians(float(fold)), math.sin(math.pi * u ** .85) ** 1.2
    raise ValueError(t)


def settle(top, goal, R, want, weight, ties):
    """Bacak açıları: hedefe tam değer, istenen açılara ve bağlara olabildiğince yakın kalır."""
    a = np.array(want, float); n = len(a)
    for _ in range(14):
        c, s = np.cos(a), np.sin(a); at_ = np.array([(R[:, 0] * c - R[:, 1] * s).sum(), (R[:, 0] * s + R[:, 1] * c).sum()]); J = np.stack([-R[:, 0] * s - R[:, 1] * c, R[:, 0] * c - R[:, 1] * s]); H = np.diag(np.asarray(weight, float)); g = H @ (np.asarray(want) - a)
        for i, k, w, d in ties: q = np.zeros(n); q[i], q[k] = 1, -1; H = H + w * np.outer(q, q); g = g + w * q * (d - (a[i] - a[k]))
        e = np.asarray(goal) - top - at_; H = H + 4e5 * J.T @ J; g = g + 4e5 * J.T @ e; a = a + np.linalg.solve(H, g)
    c, s = np.cos(a), np.sin(a); miss = np.linalg.norm(np.asarray(goal) - top - np.array([(R[:, 0] * c - R[:, 1] * s).sum(), (R[:, 0] * s + R[:, 1] * c).sum()])); return a, miss


def walk():
    """Kare kare bütün kemiklerin dönüşü ve yeri; deri dönüşümü M = [R | p - R·durağan]."""
    n = int(round(SPAN * FPS)) + 1; R = np.zeros((n, len(BONES), 3, 3)); P = np.zeros((n, len(BONES), 3)); plans = {k: footfalls(p, r) for k, (_, _, p, r) in LEGS.items()}; worst = 0.; ears = np.zeros((2, 2)); speed = np.zeros((2, 2)); past = None
    steps = sorted(land for f in plans.values() for land, _, _ in f if land > .02)
    for f in range(n):
        t = f / FPS; y = road(t); go = 1 - soft((t - SLOW) / (STOP + .25 - SLOW)); ph = 2 * math.pi * t / BEAT; L = {}
        thin = sum(g * held(t, a, a + .34) for a, g in BRAY) / .62; wide = sum(g * held(t, a + .48, a + .90) for a, g in BRAY) / .62; call = .40 * thin + wide; reach = 1 - soft((t - HUSH) / .6)                                    # anırırken baş uzanır; tiz "ii"de ağız az, kalın "aa"da iyice açılır
        rest = 1 - go; sway = lambda a, b, c: rest * (a * math.sin(1.25 * t + c) + b * math.sin(2.35 * t + 2 * c + 1))                                      # dururken baş ve kulak kıpırdar
        L["sagri"] = rz(math.radians(2.4 * go * math.sin(ph))) @ ry(math.radians(2.2 * go * math.sin(ph + .6))) @ rx(math.radians(.7 * go * math.sin(2 * ph + 1.0)))
        for b, k in (("bel", .35), ("sirt", .35), ("gogus", .5)): L[b] = rz(math.radians(-2.6 * k * go * math.sin(ph + .25))) @ ry(math.radians(-2.6 * k * go * math.sin(ph + .8)))
        turn = soft((t - 2.95) / .75) * (1 - .55 * soft((t - 4.5) / .8)); nod = 2.6 * go * math.sin(2 * ph + .5) + 1.2 * (1 - go) * math.sin(1.9 * t); low = -7 * go * (1 - reach) + 5 * reach + 2.5 * (1 - go) - 3.5 * wide + sway(1.2, .7, .4); shake = call * 1.4 * math.sin(2 * math.pi * 7 * t)
        for b, k in (("boyun1", .40), ("boyun2", .35), ("boyun3", .25)): L[b] = rz(math.radians(-24 * k * turn)) @ rx(math.radians(k * (low + nod)))
        L["bas"] = rz(math.radians(-15 * turn + sway(2.0, 1.1, 0.))) @ ry(math.radians(7 * turn + sway(1.4, .8, 1.7))) @ rx(math.radians(-.55 * nod + 9 * reach - 3 * (1 - go) * (1 - turn) + 2.5 * thin - 5 * wide + sway(1.3, .9, 2.6) + shake)); L["cene"] = rx(math.radians(1.15 - 19 * call - .8 * bump(t, 4.6, 5.0)))
        wink = max(bump(t, a, a + .20) for a in (.62, 1.9, 2.92, 3.30, 4.55));
        for i, m in enumerate((1, -1)):
            side = "_l" if m > 0 else "_r"; flick = bump(t, 1.15 + 1.9 * i, 1.42 + 1.9 * i) + bump(t, 4.05 + .35 * i, 4.35 + .35 * i) + .6 * bump(t, 2.72 + .85 * i, 2.98 + .85 * i) + .7 * bump(t, 4.95 + .25 * i, 5.22 + .25 * i); want = np.array([-14 * reach + 9 * turn - 4 * go + 24 * flick + sway(3.2, 2.4, 1.9 * i), 7 * go + 10 * flick + 4 * turn * m + sway(2.6, 1.8, 2.3 + 1.4 * i)]); push = np.array([-2.6 * go * math.cos(2 * ph + .5), 1.5 * go * math.sin(ph)]) * 6
            for _ in range(8): speed[i] += ((want + push - ears[i]) * 260 - speed[i] * 19) / (FPS * 8); ears[i] += speed[i] / (FPS * 8)
            L["kulak" + side] = rx(math.radians(ears[i][0])) @ ry(math.radians(m * ears[i][1])) @ rz(math.radians(-m * 16 * turn)); L["kapak" + side] = about(SLIT * [m, 1, 1], -m * math.radians(54 * wink + 5))                                                  # kapak gözün çevresinde döner
        for k in range(4): lag = .10 * k; q = 6.5 * go * math.sin(ph - .5 - 2 * math.pi * lag) + 11 * bump(t, 2.75 + lag, 3.25 + lag) - 10 * bump(t, 3.10 + lag, 3.70 + lag) + 3 * (1 - go) * math.sin(1.4 * t - k * .5); L["kuyruk%d" % (k + 1)] = ry(math.radians(q * (.5 + .22 * k))) @ rx(math.radians((-13, -6, 5, 9)[k] - 1.5 * go))                                      # önce geriye, sonra aşağı kıvrılır; yana az savrulur, binicinin ayağına değmez
        P[f, 0] = 0; R[f, 0] = np.eye(3); sway = .008 * go * math.sin(ph); drop = -.017 + .007 * go * math.sin(2 * ph + .9)
        for b, (name, _, _) in enumerate(BONES[1:], 1):
            u = UP[b]; P[f, b] = P[f, u] + R[f, u] @ (REST[b] - REST[u])
            if name == "sagri": P[f, b] = REST[b] + [sway, y, drop]
            R[f, b] = R[f, u] @ L.get(name, np.eye(3))
        for key, (chain, m, _, _) in LEGS.items():
            side = "_l" if m > 0 else "_r"; ids = [ROW[c + side] for c, _ in chain]; rest = REST[ids]; spot, high, tilt, fold, bend = hoof(t, plans[key], .062 if chain is FORE else .050); front, back = rest[-1][1] + .0735, rest[-1][1] - .0115
            pivot = np.array([rest[-1][0], front if tilt < 0 else back, 0.]); K = pivot + rx(tilt) @ (rest[-1] - pivot) + [0, spot, high]; F = K + rx(fold) @ (rest[-2] - rest[-1]); u = UP[ids[0]]; top = P[f, u] + R[f, u] @ (rest[0] - REST[u]); seg = np.diff(rest[:-1], axis=0)[:, 1:]; a0, a1 = rest[-2] - rest[0], F - top; lean = math.atan2(a1[1], -a1[2]) - math.atan2(a0[1], -a0[2]); deg = math.radians
            if chain is FORE: a, miss = settle(top[1:], F[1:], seg, (.42 * lean - deg(3) * bend, .95 * lean + deg(10) * bend, lean + deg(17) * bend, lean - deg(52) * bend), (3., 1.0, 1.2, 1.2), ((2, 3, 9. * (1 - bend) ** 2, 0.),))
            else: a, miss = settle(top[1:], F[1:], seg, (.85 * lean + deg(17) * bend, .95 * lean - deg(15) * bend, .95 * lean + deg(14) * bend), (1.5, 1., 1.), ((0, 2, 6., 0.),))
            worst = max(worst, miss); slant = ry(-math.asin(np.clip(((K - rest[-1])[0] - (top - rest[0])[0]) / np.linalg.norm(a1), -.3, .3)))
            for k, b in enumerate(ids[:-2]): P[f, b] = top if k == 0 else P[f, ids[k - 1]] + R[f, ids[k - 1]] @ (REST[b] - REST[ids[k - 1]]); R[f, b] = slant @ rx(a[k])
            b, h = ids[-2], ids[-1]; P[f, b] = P[f, ids[-3]] + R[f, ids[-3]] @ (REST[b] - REST[ids[-3]]); R[f, b] = rx(fold); P[f, h] = P[f, b] + R[f, b] @ (REST[h] - REST[b]); R[f, h] = rx(tilt)
    print("YURUYUS %d kare, yol %.2f m, adim sesleri %s, en buyuk bacak sapmasi %.1f mm" % (n, WAY, [round(s, 2) for s in steps], worst * 1000), flush=True); return R, P, steps


def bend(V, W, R, P):
    """Tek karenin deri dönüşümü."""
    out = np.zeros_like(V)
    for b in np.flatnonzero(W.max(0) > 1e-4): i = np.flatnonzero(W[:, b] > 1e-4); out[i] += W[i, b][:, None] * ((V[i] - REST[b]) @ R[b].T + P[b])
    return out


def parts(folder):
    d = np.load(folder + "/e_beden.npz"); names = [k[:-2] for k in d.files if k.endswith("_v")]; return {n: (d[n + "_v"], d[n + "_f"], d[n + "_c"]) for n in names}


def weights(folder, made):
    """Ağırlıklar bir kez hesaplanır, dosyada durur."""
    path = folder + "/e_agirlik.npz"; start = time.time()
    if os.path.exists(path) and os.path.getmtime(path) > max(os.path.getmtime(folder + "/e_beden.npz"), os.path.getmtime(os.path.abspath(__file__)) if "taze" in sys.argv else 0):
        d = np.load(path); return {n: d[n].astype(float) for n in made}
    W = {n: weigh(n, p[0], p[1]) for n, p in made.items()}; np.savez_compressed(path, **{n: w.astype(np.float32) for n, w in W.items()}); print("AGIRLIK %.0f sn" % (time.time() - start), flush=True); return W


def reel(folder, look):
    """Yürüyüşün kareleri: yandan ve önden."""
    made = parts(folder); W = weights(folder, made); R, P, steps = walk(); np.savez_compressed(folder + "/e_yuru.npz", r=R, p=P, steps=np.array(steps))
    if not look: return
    shots = [(0., 90), (.12, 90), (.25, 90), (.38, 90), (.51, 90), (.64, 90), (.77, 90), (.90, 90), (.45, 25), (2.3, 90), (3.05, 60), (3.8, -40)]
    for k, (t, turn) in enumerate(shots):
        f = min(len(R) - 1, int(round(t * FPS))); pose = [(bend(p[0], W[n], R[f], P[f]), p[1], p[2]) for n, p in made.items()]; y = road(t); D.show(pose, look + "/yuru%d" % k, [("", (0, y + .20, .78), 2.0, (640, 560), ((turn, 5),))])


# ---------- tüy
RNG = np.random.default_rng(5)


def worn(folder):
    """Koşumun bütün parçaları: (malzeme, bağ, V, F, UV, ton, gölge, renk)."""
    z = np.load(folder + "/e_kosum.npz"); return [(str(m), str(r), *(z[k + str(i)].astype(float) if k != "f" else z[k + str(i)] for k in "vfutac")) for i, (m, r) in enumerate(zip(z["mat"], z["rig"]))]


def shell(items):
    """Bütün parçalar tek ışın ağacında."""
    V, T, n = [], [], 0
    for v, f in items: V.append(v); T.append((f if f.shape[1] == 3 else np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])) + n); n += len(v)
    return tree(np.concatenate(V), np.concatenate(T))


def pick(V, F, C, weight, count):
    """Yüzeyde ağırlığa göre kökler: yer, yön, renk."""
    T = F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); N = normals(V, F); area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); w = area * weight[T].mean(1); k = RNG.choice(len(T), count, p=w / w.sum()); b = RNG.dirichlet((1, 1, 1), count)[..., None]; n = (N[T[k]] * b).sum(1); return (V[T[k]] * b).sum(1), n / np.linalg.norm(n, axis=1)[:, None], (C[T[k]] * b).sum(1)


def comb(P, N, flow, long, lift, points=6, fall=.55, jitter=11., gather=.35, clump=14):
    """Kökten çıkıp deriye yatan teller; komşular uçta toplanır."""
    n = len(P); f = flow - N * (flow * N).sum(1)[:, None]; f /= np.maximum(1e-6, np.linalg.norm(f, axis=1))[:, None]; a = np.radians(RNG.normal(0, jitter, n) + 9 * D.noise(P, .05, 21)); f = f * np.cos(a)[:, None] + np.cross(N, f) * np.sin(a)[:, None]; lift = np.radians(lift * RNG.uniform(.65, 1.4, n)); s = np.linspace(0, 1, points)
    L = (long * RNG.uniform(.62, 1.25, n))[:, None, None]; S = P[:, None] - N[:, None] * .0005 + L * (f[:, None] * (s[None] * np.cos(lift)[:, None])[..., None] + N[:, None] * ((s[None] - fall * s[None] ** 2) * np.sin(lift)[:, None])[..., None]); S += (RNG.normal(0, .05, (n, 1, 3)) * L) * (s ** 2)[None, :, None]
    if clump:
        from mathutils.kdtree import KDTree
        m = max(1, n // clump); lead = RNG.choice(n, m, replace=False); t = KDTree(m)
        for i, p in enumerate(P[lead].tolist()): t.insert(p, i)
        t.balance(); own = lead[np.array([t.find(p)[1] for p in P.tolist()])]; S += (S[own] - P[own][:, None] - (S - P[:, None]) + (P[own] - P)[:, None] * .5) * (gather * s ** 1.6)[None, :, None]
    return S


def fur(folder):
    """Bütün tüy: gövde, baş, kulak, yele, kuyruk, kirpik. Renk her telde ayrı; koşumun altı tüysüz."""
    start = time.time(); z = parts(folder); gear = shell([(p[2], p[3]) for p in worn(folder)]); rows = []; sets = {}
    for name in ("beden", "bas"):
        V, F, C = z[name]; N = normals(V, F); O = (V + N * .0008).tolist(); hid = np.array([gear.ray_cast(o, n, .055)[0] is not None for o, n in zip(O, N.tolist())]); near = np.array([(q[3] if q[3] is not None else .03) for q in (gear.find_nearest(o, .03) for o in O)]); pale, dark, bare = D.marks(V, N); r, s, v = D.deep(V); inner = (s > .78) & (s < 1.03) & (r < .90) & (np.abs(v) < .1); sets[name] = (V, F, C, N, hid, near, bare, inner)
    print("ORTU %.0f sn" % (time.time() - start), flush=True)
    def dyed(C, spread_=.24, white=.03, black=.07, at=None):
        q = RNG.random(len(C)); m = np.exp(RNG.normal(0, spread_, len(C))) * np.where(q < white, 1.5, np.where(q > 1 - black, .42, 1.))
        if at is not None: m *= 1.06 + .20 * D.noise(at, .022, 31) + .16 * D.noise(at, .075, 33)          # tutam tutam ton farkı
        return np.clip(C * m[:, None], .004, .85)
    V, F, C, N, hid, near, bare, inner = sets["beden"]; z_ = V[:, 2]; leg = step(.56, .44, z_); keep = (~hid) * step(.0015, .004, near) * (1 - .9 * step(.115, .085, z_) * 0); P, M, K = pick(V, F, C, keep * (1 + .9 * leg), 150000); h = P[:, 2]; low = step(.56, .44, h); d = np.array([gear.find_nearest(p, .03)[3] or .03 for p in P.tolist()])
    back = step(.15, .10, h) * step(.0, -.6, M[:, 1]); belly = step(-.35, -.8, M[:, 2]) * step(.40, .55, h); long = (.0165 * (1 - low) + .0085 * low + .010 * belly + .016 * back) * step(.0, .016, d) ** .6; side = np.abs(M[:, 0]); flow = np.stack([P[:, 0] * 0, -.85 * (1 - low) * (1 - .5 * step(.42, .50, P[:, 1])), -(.25 + .55 * side) * (1 - low) - low - .5 * step(.42, .50, P[:, 1])], 1)
    rump = step(-.44, -.53, P[:, 1]) * (1 - low); flow = flow * (1 - rump)[:, None] + rump[:, None] * [0, 0, -1.]; rows.append((comb(P, M, flow, long, 21 + 9 * belly), dyed(K, at=P), 0))
    V, F, C, N, hid, near, bare, inner = sets["bas"]; P, M, K = pick(V, F, C, (~hid) * step(.0015, .004, near) * (1 - .85 * bare) * (~inner) * (1 + 1.2 * step(.0, .15, (V - POLL) @ NOSE / LONG)), 72000); s, v = (P - POLL) @ NOSE / LONG, (P - POLL) @ FACE; face = step(-.05, .08, s) * step(-.19, -.15, v); cheek = step(.012, -.04, v) * step(.70, .45, s); d = np.array([gear.find_nearest(p, .03)[3] or .03 for p in P.tolist()])
    eye = np.linalg.norm(np.abs(P) * [1, 0, 0] + P * [0, 1, 1] - EYE, axis=1); flow = (NOSE[None] * (1 - .65 * cheek)[:, None] - FACE[None] * (.95 * cheek)[:, None]) * face[:, None] + np.array([0, -.80, -.62])[None] * (1 - face)[:, None]; away = (np.abs(P) * [1, 0, 0] + P * [0, 1, 1] - EYE) * np.where(P[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]]); ringy = step(.050, .030, eye)[:, None]; flow = flow * (1 - ringy) + away / np.maximum(1e-6, eye)[:, None] * ringy
    long = (.0145 * (1 - face) + face * (.0090 - .0050 * step(.55, .85, s) + .004 * cheek)) * step(.0, .016, d) ** .6 * (1 - .55 * ringy[:, 0]); chin = step(-.055, -.085, v) * face; rows.append((comb(P, M, flow, long + .008 * chin * step(.35, .8, s), 20.), dyed(K, .20, at=P), 0))
    for m, name in ((1, "kulak_l"), (-1, "kulak_r")):
        V, F, C = z[name]; w = 44; k = np.arange(len(V) - 2) % (2 * w); inside = np.append(k >= w, [False, False]); a = np.array([.33 * m, -.13, .94]); a /= np.linalg.norm(a); edge = np.append(np.minimum(k % w, w - 1 - k % w), [9, 9])
        P, M, K = pick(V, F, C, (~inside).astype(float), 13000); rows.append((comb(P, M, np.broadcast_to(a, P.shape), np.full(len(P), .0080), 17.), dyed(K, .20, at=P), 0)); P, M, K = pick(V, F, C, inside * (1 + 3.5 * step(7, 1, edge)) * step(1.62, 1.50, V[:, 2]) + inside * .3, 8500); rows.append((comb(P, M, a[None] * .8 + M * .4 + RNG.normal(0, .25, P.shape), np.full(len(P), .0195), 38., fall=.35, clump=9, gather=.5), dyed(K * 1.15, .14, .15, .02), 1))
    crest = []
    for name, count in (("beden", 5200), ("bas", 4600)):                                    # dik yele ve perçem
        V, F, C, N, hid, near, bare, inner = sets[name]; s = (V - POLL) @ NOSE / LONG; w = step(.0145, .009, np.abs(V[:, 0])) * step(.33, .39, V[:, 1]) * step(.12, .5, N[:, 2]) * step(.16, .05, s) * (V[:, 2] > .98) * (~hid); P, M, K = pick(V, F, C, w, count); y = P[:, 1]; s = (P - POLL) @ NOSE / LONG; long = np.interp(y, (.33, .42, .55, .68, .74, .80), (.022, .052, .072, .070, .055, .030)); up = M + np.array([0, .10, .25]) + np.stack([P[:, 0] * 11 + .10 * np.sin(y * 34), 0 * y, 0 * y], 1) + RNG.normal(0, .075, P.shape); front = step(.02, .10, s)[:, None]; up = up * (1 - front) + (NOSE * .8 + M * .7) * front; up /= np.linalg.norm(up, axis=1)[:, None]; q = np.linspace(0, 1, 7); L = (long * RNG.uniform(.72, 1.12, count))[:, None, None]
        S = P[:, None] - M[:, None] * .0008 + L * (up[:, None] * q[None, :, None] + np.stack([.22 * np.sin(y * 21 + 1), -.10 + 0 * y, -.12 + 0 * y], 1)[:, None] * (q ** 2.4)[None, :, None]); root = np.array([.105, .088, .072]); crest.append((S, dyed(np.where(RNG.random(count)[:, None] < .16, root[None] * 1.5, D.DARK[None] * 1.5), .22, .02, .0), 1))
    rows += crest; V, F, C, N, hid, near, bare, inner = sets["beden"]; w = step(-.535, -.552, V[:, 1]) * step(.84, .76, V[:, 2]) * (V[:, 2] > .50) * (np.abs(V[:, 0]) < .04); P, M, K = pick(V, F, C, w, 5200); down = np.array([0, -.05, -1.])[None] + M * .32 + RNG.normal(0, .06, P.shape); long = .055 + .155 * step(.83, .62, P[:, 2]); q = np.linspace(0, 1, 9); L = (long * RNG.uniform(.6, 1.1, len(P)))[:, None, None]                                         # kuyruk püskülü
    S = P[:, None] + L * (down[:, None] * q[None, :, None] - M[:, None] * (.26 * q ** 2)[None, :, None]) + np.stack([np.sin(q[None] * 7 + P[:, :1] * 300), np.cos(q[None] * 6 + P[:, 2:] * 40), 0 * (q[None] + P[:, :1])], -1) * (.004 * q)[None, :, None]; rows.append((S, dyed(np.broadcast_to(D.DARK * 1.4, (len(P), 3)), .25, .03, 0.), 1))
    for m in (1, -1):                                                                       # kirpik
        n = 120; u = RNG.uniform(-.0195, .0195, n); e = .0128 * (1 - (u / .0222) ** 2); dep = np.sqrt(np.maximum(1e-8, .0268 ** 2 - u * u - e * e)); P = EYE + SLIT * u[:, None] + LID * e[:, None] + OUT * dep[:, None]; q = np.linspace(0, 1, 6); L = (.0150 * RNG.uniform(.6, 1.1, n))[:, None, None]; way = OUT * .93 + LID * .05 + SLIT * (u * 14)[:, None] + RNG.normal(0, .07, (n, 3)); S = P[:, None] + L * (way[:, None] * q[None, :, None] + LID * (.42 * q ** 2 - .16 * q)[None, :, None]); rows.append((S * [m, 1, 1], np.broadcast_to(np.array([.012, .010, .009]), (n, 3)), 1))
    n = 130; V, F, C, N, hid, near, bare, inner = sets["bas"]; s, v = (V - POLL) @ NOSE / LONG, (V - POLL) @ FACE; P, M, K = pick(V, F, C, step(.80, .90, s) * step(.0, -.03, v) * (~inner) * (np.abs(v) < .1), n); rows.append((comb(P, M, M + NOSE * .4, np.full(n, .034), 62., fall=.2, clump=0, jitter=25), np.broadcast_to(D.DARK * 1.2, (n, 3)), 1))          # bıyık telleri
    write(rows, folder); print("TUY %.0f sn" % (time.time() - start), flush=True)


def write(rows, folder, name="esek_tuy"):
    """Bütün telleri tek Alembic dosyasına yazar: groom_color her noktada, groom_group_id her telde (0 kısa tüy, 1 uzun kıl)."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sizes = np.concatenate([np.full(len(S), S.shape[1]) for S, _, _ in rows]); made = bpy.data.hair_curves.new(name); made.add_curves(sizes.tolist()); Q = np.concatenate([S.reshape(-1, 3) for S, _, _ in rows]) * 100; made.attributes["position"].data.foreach_set("vector", np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1).astype(np.float32).ravel())
    tip = np.concatenate([np.tile(np.linspace(0, 1, S.shape[1]), len(S)) for S, _, _ in rows]); C = np.concatenate([np.repeat(c, S.shape[1], 0) for S, c, _ in rows]) * (.72 + .42 * tip)[:, None]; C = np.clip(C, 0, 1); made.attributes.new("groom_color", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([C[:, 0], -C[:, 2], C[:, 1]], 1).astype(np.float32).ravel())          # Blender yön sandığı rengi de çevirir; konum gibi ters yazılır
    made.attributes.new("groom_group_id", "INT", "CURVE").data.foreach_set("value", np.concatenate([np.full(len(S), g) for S, _, g in rows]).astype(np.int32))
    rad = made.attributes.get("radius") or made.attributes.new("radius", "FLOAT", "POINT"); rad.data.foreach_set("value", (.012 * (1 - .6 * tip)).astype(np.float32)); ob = bpy.data.objects.new(name, made); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); path = folder + "/" + name + ".abc"; bpy.ops.wm.alembic_export(filepath=path, selected=True, start=1, end=1, export_hair=True, export_custom_properties=False, check_existing=False); print("KIL %d tel, %d nokta, %.1f MB, alt %s ust %s" % (len(sizes), sizes.sum(), os.path.getsize(path) / 1e6, Q.min(0).round(1), Q.max(0).round(1)), flush=True)


# ---------- Unreal çıktısı
THIN = {"beden": .30, "bas": .32, "donkey_felt": .14, "donkey_cul": .14, "donkey_piping": .18, "donkey_sack": .30, "donkey_heybe": .26, "donkey_wood": .45, "donkey_kolan": .45, "donkey_rope": .5, "donkey_yarn_red": .6, "donkey_yarn_blue": .6, "donkey_yarn_gold": .6}
CLOTHES = {"beden": "donkey_skin", "bas": "donkey_skin", "kulak": "donkey_skin", "goz": "donkey_eye", "ontoynak": "donkey_hoof", "arkatoynak": "donkey_hoof", "dis": "donkey_hoof"}


def straight(C):
    """Unreal kemikli modelde köşe rengini kendisi parlatır (sRGB); burada tersi yazılır ki malzeme verilen sayıyı okusun."""
    C = np.clip(C, 0, 1); return np.where(C <= .04045, C / 12.92, ((C + .055) / 1.055) ** 2.4)


def follow(V, rig, mat, skin):
    """Koşumun ağırlıkları: ahşap ve minder sırta, dokumalar gövdenin boyuna, kayışlar altındaki deriye bağlı."""
    W = np.zeros((len(V), len(BONES))); body = lambda Q: links(Q, ((0, -.60, .98), (0, -.24, .98), (0, -.04, .97), (0, .16, .96), (0, .60, .96)), (.09, .09, .09))
    if rig == "semer" and mat in ("donkey_wood", "donkey_sack", "hoca_cord"): W[:, ROW["sirt"]] = 1; return W
    if rig in ("semer", "govde"):
        Q = V if np.ptp(V, axis=0).max() > .15 else np.broadcast_to(V.mean(0), V.shape)
        for k, n in enumerate(("sagri", "bel", "sirt", "gogus")): W[:, ROW[n]] = body(Q)[:, k]
        return W
    if rig == "ip": t = step(.93, .10, V[:, 1]); W[:, ROW["bas"]] = 1 - t; W[:, ROW["sirt"]] = t; return W
    kd, S = skin; near = np.array([[(i, max(q, 1e-4)) for _, i, q in kd.find_n(p, 6)] for p in V.tolist()]); w = 1 / near[..., 1]; W = (S[near[..., 0].astype(int)] * (w / w.sum(1)[:, None])[..., None]).sum(1); return np.broadcast_to(W.mean(0), W.shape).copy() if np.linalg.norm(np.ptp(V, axis=0)) < .11 else W


def export(folder):
    """Kemikli model ve yürüyüş klibi: esek.glb."""
    from mathutils import Matrix, Vector
    from mathutils.kdtree import KDTree
    start = time.time(); z = parts(folder); W = weights(folder, z); hold = np.concatenate([W["beden"], W["bas"]]); all_ = np.concatenate([z["beden"][0], z["bas"][0]]); kd = KDTree(len(all_))
    for i, p in enumerate(all_.tolist()): kd.insert(p, i)
    kd.balance(); items = [(CLOTHES[n.split("_")[0] if not n.startswith("dis") else "dis"], n, V, F, np.zeros((len(F), F.shape[1], 2)), np.sqrt(np.clip(C, 0, 1)), W[n]) for n, (V, F, C) in z.items()]
    for mat, rig, V, F, UV, tone, ao, C in worn(folder): items.append((mat, mat, V, F, UV, np.sqrt(np.clip(C, 0, 1)) if len(C) else np.stack([tone, np.zeros(len(V)) + .25, ao], 1), follow(V, rig, mat, (kd, hold))))
    bpy.ops.wm.read_factory_settings(use_empty=True); made = []; total = 0; col = bpy.context.collection
    for i, (mat, key, V, F, UV, C, w) in enumerate(items):
        me = bpy.data.meshes.new("p%d" % i); G = F[:, ::-1]; k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * [1, -1, 1]).astype(np.float32).ravel()); me.loops.add(G.size); me.loops.foreach_set("vertex_index", G.astype(np.int32).ravel()); me.polygons.add(len(G)); me.polygons.foreach_set("loop_start", (np.arange(len(G)) * k).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(G), bool)); me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); me.update(calc_edges=True)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[:, ::-1].astype(np.float32).ravel()); c = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="POINT"); c.data.foreach_set("color", np.concatenate([straight(C), np.ones((len(V), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = c; ob = bpy.data.objects.new("p%d" % i, me); col.objects.link(ob); q = np.round(w, 3)
        for b in np.flatnonzero(q.max(0) > .004):
            g = ob.vertex_groups.new(name=NAMES[b]); order = np.argsort(q[:, b], kind="stable"); val, first = np.unique(q[order, b], return_index=True)
            for x, ids in zip(val, np.split(order, first[1:])):
                if x > .004: g.add(ids.tolist(), float(x), "REPLACE")
        ratio = THIN.get(key, 1.)
        if ratio < 1: bpy.context.view_layer.objects.active = ob; m = ob.modifiers.new("d", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d")
        total += sum(len(p.vertices) - 2 for p in ob.data.polygons); made.append(ob)
    print("PARCALAR %d ucgen %.0f sn" % (total, time.time() - start), flush=True); bpy.ops.object.select_all(action="DESELECT")
    for ob in made: ob.select_set(True)
    bpy.context.view_layer.objects.active = made[0]; bpy.ops.object.join(); body = bpy.context.object; body.name = body.data.name = "HocaEsek"; S = np.array([1, -1, 1.]); arm = bpy.data.armatures.new("esek"); rig = bpy.data.objects.new("esek", arm); col.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    for n, up, p in BONES: e = arm.edit_bones.new(n); e.head = Vector(np.array(p) * S); e.tail = e.head + Vector((0, 0, .05)); e.parent = arm.edit_bones[up] if up else None
    bpy.ops.object.mode_set(mode="OBJECT"); body.parent = rig; body.modifiers.new("iskelet", "ARMATURE").object = rig; R, P, steps = walk(); np.savez_compressed(folder + "/e_yuru.npz", r=R, p=P, steps=np.array(steps)); scene = bpy.context.scene; scene.render.fps = FPS; scene.frame_start, scene.frame_end = 0, len(R) - 1; rest = {n: np.array(arm.bones[n].matrix_local) for n in NAMES}; mirror = np.diag(S)
    for f in range(len(R)):
        pose = {}
        for b, n in enumerate(NAMES):
            M = np.eye(4); M[:3, :3] = mirror @ R[f, b] @ mirror @ rest[n][:3, :3]; M[:3, 3] = P[f, b] * S; pose[n] = M; up = BONES[b][1]; base = pose[up] @ np.linalg.inv(rest[up]) @ rest[n] if up else rest[n]; pb = rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"; pb.matrix_basis = Matrix((np.linalg.inv(base) @ M).tolist()); pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
    rig.animation_data.action.name = "EsekGiris"; bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; path = folder + "/HocaEsek.glb"
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_tangents=False, export_apply=False, export_vertex_color="ACTIVE", export_image_format="NONE", export_animations=True, export_force_sampling=True, export_skins=True, export_all_influences=True, export_optimize_animation_size=False, export_def_bones=False, export_morph=False)
    json.dump({"steps": [round(float(s), 3) for s in steps], "seat": [0., -14., 115.6], "way": WAY, "fps": FPS, "saddle": [[*(P[f, ROW["sirt"]] * 100).round(3).tolist(), *R[f, ROW["sirt"]].round(6).ravel().tolist()] for f in range(len(R))], "rest": (REST[ROW["sirt"]] * 100).tolist()}, open(folder + "/esek_yol.json", "w")); print("CIKTI %.1f MB, %d ucgen, %d kemik, %s | %.0f sn" % (os.path.getsize(path) / 1e6, total, len(BONES), ",".join(m.name for m in body.data.materials), time.time() - start), flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; folder, job = args[0], args[1]; look = args[2] if len(args) > 2 and "/" in args[2] else None
    if job == "yuru": reel(folder, look)
    if job == "tuy": fur(folder)
    if job == "cikti": export(folder)
