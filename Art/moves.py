"""Dövüşçülerin hareketleri. Adımlar, duruş ve sarsılmalar Unreal'la gelen gerçek hareket kayıtlarından aktarılır;
değnek savuruşları anahtar pozlardan kurulur, iki kol değneği tutacak biçimde çözülür.
<Blender>/5.3/python/bin/python.exe Art/moves.py -- <klasör> [ad] [kayıt klasörü] [hareket ...]          (Blender penceresi gerekmez, hareketler çekirdeklere bölünür)
  <klasör>/iskelet.json ve <kayıt klasörü>/hareket.json, hareket2.json okunur; moves_<ad>.py oynatılır, <klasör>/<ad>_hareket.json yazılır. Ad verilmezse keloglan.
  Hareket adı verilirse (ör. Select) yalnız onlar hesaplanır, dosyadaki öbür hareketler olduğu gibi kalır.
Eksenler: X karakterin solu, Y önü, Z yukarı, birim cm. Dönüşler derece; yaw artı = sağa dönüş, lean artı = öne eğilme, roll artı = sola yatma.
Değnek yönü: az 0 = ön, artı = sol; el artı = yukarı. d: değneğin ortasından uca doğru uzaklık."""
import json
import math
import os
import sys
import time
import numpy as np

SIDES = ("_l", "_r")
SPINE = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
FPS = 60
GRIP = -22.                                                                              # sağ elin değnekteki yeri
ELBOW = (.62, -.34, -.80)                                                                # el aşağıdayken dirseğin yönü (dışa, öne, yukarı); göbekli dövüşçüde daha dışarıda
GUARD = None                                                                             # arm_guard.Torso verilirse kollar giysinin dışında tutulur (moves_<ad>.py açar)
NECK = 0.                                                                                # baston sapının boynu eksenden ne kadar kaçık (sol el oraya kapanırken)


# ---------- dördeyler (x, y, z, w)
def mul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def rot(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float); u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)


def inv(q): return np.asarray(q, float) * [-1, -1, -1, 1]
def unit(v): v = np.asarray(v, float); return v / max(1e-9, np.linalg.norm(v))
def turn(axis, deg): a = math.radians(deg) / 2; return np.append(unit(axis) * math.sin(a), math.cos(a))


def euler(yaw=0., lean=0., roll=0.):
    """Önce dönüş; eğilme ve yatma rakibe göre (kök uzayında)."""
    return mul(turn((1, 0, 0), -lean), mul(turn((0, 1, 0), roll), turn((0, 0, 1), yaw)))


def slerp(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float); c = float(np.dot(a, b)); b = -b if c < 0 else b; c = abs(c)
    if c > .9995: q = a + (b - a) * t
    else: w = math.acos(min(1., c)); q = (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)
    return q / np.linalg.norm(q)


def frame(x, y, z):
    """Dik üç eksenden dördey (sütunlar eksenlerdir)."""
    m = np.stack([x, y, z], 1); t = np.trace(m)
    if t > 0: s = math.sqrt(t + 1) * 2; q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, .25 * s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]: s = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; q = [.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif m[1, 1] > m[2, 2]: s = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; q = [(m[0, 1] + m[1, 0]) / s, .25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else: s = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, .25 * s, (m[1, 0] - m[0, 1]) / s]
    q = np.array(q); return q / np.linalg.norm(q)


def yaw_of(q): v = rot(q, (0, 1, 0)); return math.degrees(math.atan2(-v[0], v[1]))
def aim(az, el): a, e = math.radians(az), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


# ---------- iskelet
def parent_name(n):
    s, b = n[-2:], n[:-2]; chain = ["root", "pelvis"] + SPINE + ["neck_01", "neck_02", "head"]
    if n in chain: return chain[chain.index(n) - 1] if n != "root" else None
    limb = {"clavicle": "spine_05", "upperarm": "clavicle" + s, "lowerarm": "upperarm" + s, "hand": "lowerarm" + s, "thigh": "pelvis", "calf": "thigh" + s, "foot": "calf" + s, "ball": "foot" + s}
    if b in limb: return limb[b]
    part = b.split("_")
    if len(part) != 2 or part[0] not in ("thumb", "index", "middle", "ring", "pinky"): return None
    if part[1] == "metacarpal": return "hand" + s
    if part[1] == "01": return "hand" + s if part[0] == "thumb" else part[0] + "_metacarpal" + s
    return "%s_%02d%s" % (part[0], int(part[1]) - 1, s) if part[1] in ("02", "03") else None


class Rig:
    def __init__(self, names, local, world=None):
        have = dict(zip(names, np.array(local, float))); self.names = []; todo = ["root", "pelvis"] + SPINE + ["neck_01", "neck_02", "head"]
        for s in SIDES: todo += [b + s for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")] + ["%s_%s%s" % (f, k, s) for f in ("index", "middle", "ring", "pinky") for k in ("metacarpal", "01", "02", "03")] + ["thumb_%s%s" % (k, s) for k in ("01", "02", "03")]
        self.names = [n for n in todo if n in have]; self.at = {n: i for i, n in enumerate(self.names)}; self.par = [self.at.get(parent_name(n), -1) for n in self.names]
        depth = []
        for p in self.par: depth.append(depth[p] + 1 if p >= 0 else 0)
        assert depth.count(0) == 1 and depth[1] == 1, "iskelette üst kemiği bulunamayan kemik var"
        self.levels = [(ids, np.array([self.par[i] for i in ids])) for ids in (np.array([i for i, k in enumerate(depth) if k == d]) for d in range(2, max(depth) + 1))]          # aynı derinlikteki kemikler birlikte hesaplanır
        self.t = np.array([have[n][:3] for n in self.names]); self.q = np.array([have[n][3:] for n in self.names]); self.P, self.Q = self.chain(self.t, self.q)

    def chain(self, t, q):
        P, Q = np.zeros((len(t), 3)), np.zeros((len(t), 4))
        for i, p in enumerate(self.par):
            if p < 0: P[i], Q[i] = t[i], q[i]
            else: P[i], Q[i] = P[p] + rot(Q[p], t[i]), mul(Q[p], q[i])
        return P, Q


class Clip:
    """Kaynak kayıt; kök hareketi çıkarılmış, bileşen uzayında."""
    def __init__(self, rig, names, data):
        pick = [names.index(n) for n in rig.names]; F = np.array(data["frames"], float).reshape(len(data["frames"]), len(names), 7)[:, pick]; self.dur = data["dur"]; P, Q = np.zeros(F.shape[:2] + (3,)), np.zeros(F.shape[:2] + (4,))
        for i, p in enumerate(rig.par):
            if p < 0: P[:, i], Q[:, i] = F[:, i, :3], F[:, i, 3:]
            else: P[:, i], Q[:, i] = P[:, p] + rot(Q[:, p], F[:, i, :3]), mul(Q[:, p], F[:, i, 3:])
        back = np.broadcast_to(inv(Q[:, :1]), Q.shape); self.root = P[:, 0].copy(); self.P, self.Q, self.n = rot(back, P - P[:, :1]), mul(back, Q), len(F)

    def at(self, t, loop=False):
        x = (t % self.dur if loop else min(max(t, 0), self.dur)) * 30; i = min(self.n - 1, int(x)); j = min(self.n - 1, i + 1); k = x - i; a, b = self.Q[i], self.Q[j]; b = np.where((a * b).sum(1)[:, None] < 0, -b, b); q = a + (b - a) * k
        return self.P[i] + (self.P[j] - self.P[i]) * k, q / np.linalg.norm(q, axis=1)[:, None]


# ---------- poz çözücü
class Body:
    def __init__(self, rig, src):
        self.r, self.s = rig, src; r = rig; self.scale = (r.P[r.at["thigh_l"], 2] - r.P[r.at["foot_l"], 2]) / (src.P[src.at["thigh_l"], 2] - src.P[src.at["foot_l"], 2]); self.hinge = {}
        for s in SIDES:
            for up, low, end, fixed in (("upperarm", "lowerarm", "hand", None), ("thigh", "calf", "foot", (-1, 0, 0))):
                a, b, c = (r.at[k + s] for k in (up, low, end)); n = unit(np.cross(r.P[b] - r.P[a], r.P[c] - r.P[b])) if fixed is None else np.array(fixed, float)
                self.hinge[up + s] = (unit(r.t[b]), rot(inv(r.Q[a]), n)); self.hinge[low + s] = (unit(r.t[c]), rot(inv(r.Q[b]), n))

    def carry(self, P, Q):
        """Kaynak pozu Keloğlan'ın ölçüsüne aktarır: gövde kendi duruşundan sapma olarak, kol bacak doğrudan yön olarak."""
        r, s = self.r, self.s; q = r.Q.copy(); direct = ("upperarm", "lowerarm", "thigh", "calf")
        for i, n in enumerate(r.names):
            j = s.at.get(n)
            if j is None: q[i] = mul(q[r.par[i]], r.q[i]) if r.par[i] >= 0 else r.q[i]
            elif n[:-2] in direct: q[i] = Q[j]
            elif n == "root": q[i] = r.Q[i]
            else: q[i] = mul(mul(Q[j], inv(s.Q[j])), r.Q[i])
        put = lambda n: r.P[r.at[n]] + self.scale * (P[s.at[n]] - s.P[s.at[n]]); return Pose(self, q, put("pelvis"), {x: put("foot" + x) for x in SIDES})

    def aligned(self, bone, d, n):
        x, h = self.hinge[bone]; h = unit(h - x * np.dot(h, x)); n = unit(n - d * np.dot(n, d)); return mul(frame(d, n, np.cross(d, n)), inv(frame(x, h, np.cross(x, h))))


class Pose:
    def __init__(self, body, q, pelvis, feet): self.b, self.q, self.pelvis, self.feet, self.curves, self.miss = body, q, np.array(pelvis, float), feet, {}, 0.
    def copy(self): return Pose(self.b, self.q.copy(), self.pelvis.copy(), {k: v.copy() for k, v in self.feet.items()})
    def i(self, n): return self.b.r.at[n]

    def place(self):
        r = self.b.r; P = np.zeros_like(r.P); P[1] = self.pelvis
        for ids, up in r.levels: P[ids] = P[up] + rot(self.q[up], r.t[ids])
        return P

    def spin(self, names, d):
        for n in names: self.q[self.i(n)] = mul(d, self.q[self.i(n)])

    def under(self, root):
        r = self.b.r; top = self.i(root); keep = {top}
        for i, p in enumerate(r.par):
            if p in keep: keep.add(i)
        return [r.names[i] for i in sorted(keep)]

    def torso(self, hip, chest, head=None, bend=(.10, .30, .55, .80, 1.)):
        """hip, chest: bileşen uzayında ek dönüşler. Omurga ikisinin arasını paylaşır; baş verilirse o yöne bakar."""
        r = self.b.r; legs = [b + s for s in SIDES for b in ("thigh", "calf")]; self.spin(["pelvis"] + legs, hip)
        for n, k in zip(SPINE, bend): self.spin([n], slerp(hip, chest, k))
        self.spin(["neck_01", "neck_02", "head"] + self.under("clavicle_l") + self.under("clavicle_r"), chest)
        if head is not None:
            want = mul(head, r.Q[self.i("head")]); have = self.q[self.i("head")].copy(); fix = mul(want, inv(have))
            for n, k in (("neck_01", .38), ("neck_02", .70), ("head", 1.)): self.spin([n], slerp((0, 0, 0, 1), fix, k))

    def limb(self, up, low, end, target, pole, soft=.995):
        r = self.b.r; P = self.place(); a, b, c = self.i(up), self.i(low), self.i(end); A = P[a]; l1, l2 = np.linalg.norm(r.t[b]), np.linalg.norm(r.t[c]); v = np.asarray(target, float) - A; d = np.linalg.norm(v); reach = min(d, (l1 + l2) * soft); self.miss = max(self.miss, d - reach); v = v / max(1e-6, d); reach = max(reach, abs(l1 - l2) + 1.)
        side = unit(pole - v * np.dot(pole, v)); k = (l1 * l1 + reach * reach - l2 * l2) / (2 * reach); h = math.sqrt(max(0., l1 * l1 - k * k)); knee = A + v * k + side * h; tip = A + v * reach; d1, d2 = unit(knee - A), unit(tip - knee); n = np.cross(side, v)
        self.q[a] = self.b.aligned(up, d1, n); self.q[b] = self.b.aligned(low, d2, n); return knee, tip

    def legs(self, pole=None, turn_out=None):
        """Ayakları hedeflerine basar. Ayağın kendi dönüşü q içinde kalır."""
        for s in SIDES:
            hip = self.q[self.i("pelvis")]; ref = self.b.r.Q[self.i("pelvis")]; ahead = rot(self.q[self.i("foot" + s)], rot(inv(self.b.r.Q[self.i("foot" + s)]), (0, 1, 0))); front = rot(mul(hip, inv(ref)), (0, 1, 0)); k = unit(ahead * [1, 1, 0] + front * .8 + np.array([.10 if s == "_l" else -.10, 0, 0])) if pole is None else unit(pole[s])
            keep = self.q[self.i("foot" + s)].copy(), self.q[self.i("ball" + s)].copy(); self.limb("thigh" + s, "calf" + s, "foot" + s, self.feet[s], k, .998); self.q[self.i("foot" + s)], self.q[self.i("ball" + s)] = keep

    def shoulder(self, s, target, power=1.):
        """Omuz, uzanan elin peşinden biraz gider."""
        P = self.place(); c, a = P[self.i("clavicle" + s)], P[self.i("upperarm" + s)]; pull = np.asarray(target, float) - a; far = np.linalg.norm(pull); k = np.clip((far - 24) / 40, 0, 1) * power; go = unit(pull) * (4.6 * k); go[2] += max(0., pull[2]) * .055 * power; old, new = unit(a - c), unit(a + go - c); ax = np.cross(old, new); m = np.linalg.norm(ax)
        if m > 1e-5: self.spin(self.under("clavicle" + s), turn(ax, math.degrees(math.asin(min(1., m)))))

    def hold(self, s, spot, along, pole, palm=None, lead=1., over=None):
        """Eli değneğin spot noktasına kapatır; along başparmağın baktığı yön. Avuç, ön kolun doğal devamına döner.
        over: (ağırlık, başparmak yönü, avuç yönü) verilirse el o duruşa döner: baston sapının üstüne kapanan el."""
        r = self.b.r; R = s == "_r"; g = np.array([-7.0, 2.9, 0.]) if R else np.array([7.0, -2.9, 0.]); z = unit(along); self.shoulder(s, spot, lead); wrist = np.asarray(spot, float) - z * 0; q = None
        for _ in range(5):
            P = self.place(); A = P[self.i("upperarm" + s)]; v = wrist - A; d = np.linalg.norm(v); l1, l2 = np.linalg.norm(r.t[self.i("lowerarm" + s)]), np.linalg.norm(r.t[self.i("hand" + s)]); e = min(d, (l1 + l2) * .995); u = v / d; sd = unit(pole - u * np.dot(pole, u)); k = (l1 * l1 + e * e - l2 * l2) / (2 * e); elbow = A + u * k + sd * math.sqrt(max(0., l1 * l1 - k * k)); f = unit(wrist - elbow)
            f = unit(f - z * np.dot(f, z)); p = np.cross(f, z) if R else np.cross(z, f)
            if palm is not None: w = unit(np.asarray(palm, float) - z * np.dot(palm, z)); p = unit(p * .25 + w)
            q = frame(np.cross(p, z), p, z) if R else frame(np.cross(p, z), -p, -z)
            if over is not None: z1 = unit(over[1]); p1 = np.asarray(over[2], float); p1 = unit(p1 - z1 * np.dot(p1, z1)); q = slerp(q, frame(np.cross(p1, z1), p1, z1) if R else frame(np.cross(p1, z1), -p1, -z1), over[0])
            wrist = np.asarray(spot, float) - rot(q, g)
        before = self.miss; self.limb("upperarm" + s, "lowerarm" + s, "hand" + s, wrist, pole); had = self.q[self.i("hand" + s)].copy(); self.q[self.i("hand" + s)] = q; self.wrap(s); return self.miss - before

    def wrap(self, s, curl=1., thumb=1., index=.92):
        """Parmakları kapatır; curl 1 = değneği kavrar, 0 = gevşek açık. index: işaret parmağının payı, 0'a yakınsa dümdüz kalır."""
        r = self.b.r; h = self.i("hand" + s)
        for f, k in (("index", index), ("middle", 1.), ("ring", 1.04), ("pinky", 1.08)):
            for part, deg in (("metacarpal", 0), ("01", 52), ("02", 66), ("03", 40)):
                i = self.i("%s_%s%s" % (f, part, s)); self.q[i] = mul(self.q[r.par[i]], mul(r.q[i], turn((0, 0, -1), deg * k * curl)))
        for part, ax, deg in (("01", (.35, 1., 0) if s == "_r" else (-.35, -1., 0), 0), ("02", (0, 0, -1), 24), ("03", (0, 0, -1), 34)):
            i = self.i("thumb_%s%s" % (part, s)); self.q[i] = mul(self.q[r.par[i]], mul(r.q[i], turn(ax, deg * thumb * curl)))

    def free(self, s, wrist, fingers, palm, pole, curl=.35):
        """Boş el: bileğin yeri, parmakların ve avucun yönü."""
        R = s == "_r"; f = unit(fingers); p = unit(np.asarray(palm, float) - f * np.dot(palm, f)); x = -f if R else f; y = p if R else -p; q = frame(x, y, np.cross(x, y)); self.shoulder(s, wrist); self.limb("upperarm" + s, "lowerarm" + s, "hand" + s, wrist, pole); self.q[self.i("hand" + s)] = q; self.wrap(s, curl, .6)

    def local(self):
        r = self.b.r; t = r.t.copy(); q = np.zeros_like(self.q)
        for i, p in enumerate(r.par): q[i] = self.q[i] if p < 0 else mul(inv(self.q[p]), self.q[i])
        t[1] = self.pelvis; return t, q


def pole_of(s, chest, up=0.):
    """Dirsek yönü: aşağı ve dışa; el yukarı kalktıkça dışa ve öne."""
    side = 1 if s == "_l" else -1; low, high = np.array([side * ELBOW[0], ELBOW[1], ELBOW[2]]), np.array([side * .95, .25, -.25]); return unit(rot(turn((0, 0, 1), chest), low + (high - low) * np.clip(up, 0, 1)))


# ---------- anahtar eğrileri
class Track:
    """Anahtarlar arasında yumuşak geçiş (tekdüze kübik; hedefi aşmaz)."""
    def __init__(self, keys):
        self.t = np.array([k[0] for k in keys], float); self.v = np.array([np.atleast_1d(k[1]) for k in keys], float); n = len(keys); self.m = np.zeros_like(self.v)
        if n < 2: return
        h = np.diff(self.t)[:, None]; d = np.diff(self.v, axis=0) / h
        for i in range(1, n - 1):
            a, b = d[i - 1], d[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; same = a * b > 0
            with np.errstate(divide="ignore", invalid="ignore"): self.m[i] = np.where(same, (w1 + w2) / (w1 / np.where(same, a, 1) + w2 / np.where(same, b, 1)), 0)

    def __call__(self, t):
        if len(self.t) < 2 or t <= self.t[0]: return self.v[0].copy()
        if t >= self.t[-1]: return self.v[-1].copy()
        i = int(np.searchsorted(self.t, t, "right") - 1); h = self.t[i + 1] - self.t[i]; x = (t - self.t[i]) / h; return self.v[i] * (2 * x ** 3 - 3 * x ** 2 + 1) + self.m[i] * h * (x ** 3 - 2 * x ** 2 + x) + self.v[i + 1] * (-2 * x ** 3 + 3 * x ** 2) + self.m[i + 1] * h * (x ** 3 - x ** 2)


NEUTRAL = dict(hip=(0, 0, 0), yaw=(40, 50), lean=(0, 3), roll=(0, 0), look=(0, 0, 0), right=(-22, 3, 101), staff=(14, 20), left=52., keep=1., free=(20, 20, 100, 0, 1, 0, 1, 0, 0), foot_l=(0, 0, 0, 0, 0), foot_r=(0, 0, 0, 0, 0), curl=.35, grip=0., spin=0., up=0., top=0., thumb=(1, 0, 0), palm=(0, 0, -1), flip=0., on_belly=0., on_head=0., shrug=0., loose=0., point=0.)


def act(body, base, dur, keys, lag=None, fps=FPS, floor=True, rest=None, reach=None):
    """keys: {kanal: [(zaman, değer), ...]}. Verilmeyen kanal nötr duruşta (rest) kalır. Dönüşler mutlak, ayaklar durağan duruşa göre farktır.
    base: durağan poz ya da zamana göre poz veren işlev. top 1: sağ el sapın üstüne kapanır (thumb, palm yönleriyle), staff o zaman doğrudan bastonun ucunun yönüdür; thumb (0, 0, 0) verilirse el bastonu bırakmadan yalnız avucunu palm yönüne çevirir.
    flip 1: baston ters tutulur, ucu başparmağın tersine bakar. on_belly, on_head: free o an durağan duruştaki yere göre yazılmıştır ve gövdeyle ya da başla birlikte gider
    (kuşaktaki, sakaldaki, kavuktaki el). shrug: omuzların kalkması, derece. loose 1: sağ elin parmakları açılır, eşya avuçtan çıkmıştır. point 1: boş sol elin işaret parmağı dümdüz kalır.
    reach: kol koruması eli en çok bu kadar (cm) kaydırabilir; 0 ise el yerinde kalır, yalnız dirsek döner (el bir eşyaya kilitliyse)."""
    lag = lag or {}; rest = {**NEUTRAL, **(rest or {})}; tr = {k: Track([(t, v) for t, v in keys.get(k, [(0, rest[k])])]) for k in rest}; get = lambda k, t: tr[k](t - lag.get(k, 0)); out = []; n = max(1, int(round(dur * fps / 2))) * 2 + 1; r = body.r; pose = base if callable(base) else lambda t: base.copy(); first = pose(0.); by, cy = (yaw_of(mul(first.q[r.at[b]], inv(r.Q[r.at[b]]))) for b in ("pelvis", "spine_05")); tips = []
    for i in range(n):
        t = i * dur / (n - 1); p = pose(t); yaw, lean, roll = get("yaw", t), get("lean", t), get("roll", t); face = euler(yaw[0]); hip = mul(euler(yaw[0], lean[0], roll[0]), inv(euler(by))); chest = mul(euler(yaw[1], lean[1], roll[1]), inv(euler(cy, 3))); look = get("look", t)
        p.pelvis += get("hip", t); p.torso(hip, chest, euler(*look))
        for s in SIDES:
            f = get("foot" + s, t); p.feet[s] = p.feet[s] + f[:3]; tilt = mul(turn((0, 0, 1), f[3]), np.array([0, 0, 0, 1.])); ahead = rot(mul(p.q[p.i("foot" + s)], inv(r.Q[p.i("foot" + s)])), (1, 0, 0)); d = mul(tilt, turn(ahead * [1, 1, 0], -f[4])); p.spin(["foot" + s], d); p.spin(["ball" + s], tilt if f[4] > 0 else d); heel = max(0., f[4]); p.feet[s][2] += math.sin(math.radians(heel)) * 13.; p.feet[s] = p.feet[s] + np.append(rot(mul(p.q[p.i("ball" + s)], inv(r.Q[p.i("ball" + s)])), (0, 1, 0))[:2], 0) * (1 - math.cos(math.radians(heel))) * 13.
        p.legs(); lift = float(get("shrug", t)[0])
        if abs(lift) > .01:
            for s, way in (("_l", -1), ("_r", 1)): p.spin(p.under("clavicle" + s), turn((0, way, 0), lift))
        staff = get("staff", t); d = aim(*staff); spot = get("right", t); grip, spun = float(get("grip", t)[0]), float(get("spin", t)[0]); up = float(get("up", t)[0]); P = p.place(); top = float(np.clip(get("top", t)[0], 0, 1)); back = float(get("flip", t)[0]) > .5; thumb = get("thumb", t); miss = p.hold("_r", spot, -d if back else d, pole_of("_r", yaw[1], up + (spot[2] - P[p.i("upperarm_r")][2] + 10) / 45), over=(top, thumb if np.linalg.norm(thumb) > .01 else d, get("palm", t)) if top > .001 else None); tip = None
        if top > .001 or back:                                                           # elin duruşu ne olursa olsun baston istenen yöne bakar
            v = rot(inv(p.q[p.i("hand_r")]), d); bent = math.degrees(math.acos(float(np.clip(v[2], -1, 1)))); spun -= bent; tip = math.degrees(math.atan2(-v[1], -v[0])) if bent > 1. else None
        open_, point = float(np.clip(get("loose", t)[0], 0, 1)), float(np.clip(get("point", t)[0], 0, 1))
        if open_ > .001: p.wrap("_r", 1 - .72 * open_, 1 - .9 * open_)
        tips.append(tip); keep =float(np.clip(get("keep", t)[0], 0, 1)); f = get("free", t); on = p.copy(); off = p.copy(); away = 0.; raw = f.copy()
        for key, bone in (("on_belly", "spine_02"), ("on_head", "head")):
            w = float(np.clip(get(key, t)[0], 0, 1))
            if w > .001: P = p.place(); h = p.i(bone); R = mul(p.q[h], inv(r.Q[h])); f = f + (np.concatenate([P[h] + rot(R, raw[:3] - r.P[h]), rot(R, raw[3:6]), rot(R, raw[6:9])]) - raw) * w
        if keep > .001:
            far = float(get("left", t)[0]); to = spot + d * far + rot(p.q[p.i("hand_r")], (1, 0, 0)) * NECK * np.clip((-far - 1.2) / 10.7, 0, 1); away = on.hold("_l", to, d, pole_of("_l", yaw[1], up + (to[2] - P[p.i("upperarm_l")][2] + 10) / 45))
        if keep < .999: off.free("_l", f[:3], f[3:6], f[6:9], pole_of("_l", yaw[1], up + (f[2] - P[p.i("upperarm_l")][2] + 10) / 45), float(get("curl", t)[0]))
        if keep < .999 and point > .001: off.wrap("_l", float(get("curl", t)[0]), .6 + .5 * point, .92 - .86 * point)
        k = keep * keep * (3 - 2 * keep)
        for name in p.under("clavicle_l"): j = p.i(name); p.q[j] = slerp(off.q[j], on.q[j], k)
        p.curves = {"Grip": grip, "Spin": spun}; p.miss = max(miss, away * k); out.append(p)
    known = [i for i, v in enumerate(tips) if v is not None]
    if known:                                                                            # açısı belirsiz karelerde komşunun açısı sürer
        turned = np.degrees(np.unwrap(np.radians([tips[i] for i in known])))
        for i, p in enumerate(out): p.curves["Tip"] = float(np.interp(i, known, turned))
    guard(out, (n - 1) / dur, callable(base), reach)
    return dict(dur=dur, fps=(n - 1) / dur, poses=out)


def guard(poses, fps, loop=False, reach=None):
    if GUARD is not None: poses[0].told = GUARD.clear(poses, fps, loop, reach)


# ---------- kayıttan gelenler
def carried(body, clip, dur=None, start=0., loop=True, yaw=None, sway=.35, bob=.85, fps=30, guard=None, look=.85):
    """Gövde ve bacaklar kayıttan, kollar değneği tutar; değnek göğsün hareketini yumuşak izler."""
    dur = dur or clip.dur; n = max(2, int(round(dur * fps)) + 1); r = body.r; g = {**NEUTRAL, **(guard or {})}; raw = [body.carry(*clip.at(start + i * dur / (n - 1), loop)) for i in range(n)]; chest = np.array([p.place()[r.at["spine_05"]] for p in raw]); turns = np.array([yaw_of(mul(p.q[r.at["spine_05"]], inv(r.Q[r.at["spine_05"]]))) for p in raw]); mid, mean = chest.mean(0), float(np.mean(turns)); home = body.home
    for i, p in enumerate(raw):
        hip = euler(0); d = euler((yaw if yaw is not None else mean) - mean); p.torso(slerp(hip, d, .35), d, None); fix = mul(euler(*g["look"]), r.Q[r.at["head"]]); have = p.q[r.at["head"]].copy(); full = mul(fix, inv(have))
        for name, k in (("neck_01", .38), ("neck_02", .70), ("head", 1.)): p.spin([name], slerp((0, 0, 0, 1), full, k * look))
        p.legs(); now = p.place()[r.at["spine_05"]]; swing = (turns[i] - mean); move = (now - home) * [bob, bob, bob]; az, el = g["staff"]; d = aim(az - swing * sway, el + (chest[i, 2] - mid[2]) * .5); spot = np.array(g["right"], float) + move + [0, 0, 0]; yy = yaw if yaw is not None else mean; a = p.hold("_r", spot, d, pole_of("_r", yy)); b = p.hold("_l", spot + d * g["left"], d, pole_of("_l", yy)); p.miss = max(a, b); p.curves = {"Grip": 0., "Spin": 0.}
    return dict(dur=dur, fps=(n - 1) / dur, poses=raw)


def gait(rig, clip):
    """Adım evresi: hangi ayak havada. Döngüdeki adım çifti sayısını ve sol ayağın kalktığı anı bulur."""
    z = clip.P[:, rig.at["ball_l"], 2] - clip.P[:, rig.at["ball_r"], 2]; z = z[:-1] - z[:-1].mean(); f = np.fft.rfft(z); k = int(np.argmax(np.abs(f[1:8])) + 1); phase = np.angle(f[k]); start = (-phase / (2 * math.pi)) / k * clip.dur; speed = np.linalg.norm(clip.root[-1] - clip.root[0]) / clip.dur
    return k, start % (clip.dur / k), speed


def pack(name, clip, extra=None):
    """Yerel dönüşümler: [kare][kemik] konum + dördey; dördeyler ardışık karelerde aynı yarım kürede kalır."""
    T, Q = zip(*(p.local() for p in clip["poses"])); T, Q = np.array(T), np.array(Q)
    for i in range(1, len(Q)): flip = (Q[i] * Q[i - 1]).sum(1) < 0; Q[i][flip] *= -1
    curves = {k: [round(float(p.curves.get(k, 0.)), 4) for p in clip["poses"]] for k in ("Grip", "Spin", "Tip")}; miss = max(p.miss for p in clip["poses"]); low = min(min(p.place()[p.i("ball" + s)][2] for s in SIDES) for p in clip["poses"])
    print("HAREKET %-10s %.2f sn %3d kare | elin degnekten en cok ayrildigi %.1f cm | en alcak ayak ucu %.1f cm" % (name, clip["dur"], len(Q), miss, low), flush=True)
    for s, (was, now, slid, spun) in getattr(clip["poses"][0], "told", {}).items():
        if was > .4: print("    %-9s %s kol govdede %.1f cm iceride idi, simdi %.1f | el en cok %.1f cm kaydi, dirsek %.0f derece dondu" % (name, "sol" if s == "_l" else "sag", was, now, slid, spun), flush=True)
    return dict(dur=clip["dur"], frames=len(Q), t=np.round(T, 4).tolist(), q=np.round(Q, 6).tolist(), curves=curves, **(extra or {}))


def load(folder, records=None):
    a, b = (json.load(open(os.path.join(records or folder, n))) for n in ("hareket.json", "hareket2.json")); bones = json.load(open(os.path.join(folder, "iskelet.json"))); rig = Rig([k[0] for k in bones], [k[2] for k in bones]); names = a["manny"]["names"]; src = Rig(names, a["manny"]["local"]); clips = {k: Clip(src, names, v) for d in (a, b) for k, v in d["clips"].items() if v["kind"] == "manny"}; return rig, src, clips


JOBS = {}


def ready(folder, who, records):
    import importlib
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); M = importlib.import_module("moves"); rig, src, clips = M.load(folder, records); JOBS.update(importlib.import_module("moves_" + who).jobs(M.Body(rig, src), src, clips))          # modül gerçekten içe alınır: işçinin kendi kopyasına yazılan ELBOW, NECK ve GUARD hesaba geçmiyordu


def work(name): clip, extra = JOBS[name](); return name, pack(name, clip, extra)


def build(folder, who="keloglan", records=None, *only):
    import importlib
    sys.modules.setdefault("moves", sys.modules[__name__]); K = importlib.import_module("moves_" + who); start = time.time(); rig, src, clips = load(folder, records); body = Body(rig, src); out = {"bones": rig.names, "clips": {}}
    if hasattr(K, "jobs"):                                                               # her hareket ayrı çekirdekte
        from concurrent.futures import ProcessPoolExecutor
        names = [n for n in K.jobs(body, src, clips) if not only or n in only]; long = sorted(names, key=lambda n: -K.LONG.get(n, 1))
        with ProcessPoolExecutor(min(12, max(1, (os.cpu_count() or 4) - 4), len(names)), initializer=ready, initargs=(folder, who, records)) as pool: made = dict(pool.map(work, long))
        out["clips"] = {n: made[n] for n in names}
    else:
        for name, clip, extra in K.everything(body, src, clips, only): out["clips"][name] = pack(name, clip, extra)
    if only:                                                                             # öbürleri dosyadan aynen geçer
        old = json.load(open(os.path.join(folder, who + "_hareket.json"))); assert old["bones"] == rig.names, "iskelet degismis, hepsini yeniden uret"; old["clips"].update(out["clips"]); out = old
    json.dump(out, open(os.path.join(folder, who + "_hareket.json"), "w")); print("BITTI %d hareket, %.0f sn" % (len(out["clips"]), time.time() - start), flush=True)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); build(*sys.argv[sys.argv.index("--") + 1:])
