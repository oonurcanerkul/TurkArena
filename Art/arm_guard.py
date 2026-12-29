"""Kol gövdeye girmesin: hareketin her karesinde dirsek, ön kol ve el, giysinin gerçek kalınlığıyla karşılaştırılır; içeride kalan kol en az düzeltmeyle dışarı alınır.
Ölçü giysinin kendisinden gelir (<klasör>/kostum_kemik.bin), her dövüşçüde kendi zırhına göre çalışır. moves_<ad>.py açar: moves.GUARD = Torso(klasör, iskelet).
Yalnız elin yeri ve dirseğin yönü değişir; silahın baktığı yön aynı kalır. Ölçmek için: <Blender>/5.3/python/bin/python.exe Art/arm_guard.py -- <klasör> <ad> [hareket ...]"""
import json
import math
import os
import sys
import numpy as np

CHAIN = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
LOW, HIGH, STEP = 48., 153., 3.                                                          # ölçülen yükseklik (cm); üstü boyun, altı bacak
TURN = 36                                                                                # açı dilimi
SPOTS = [(0, .72, 5.5), (0, .88, 6.), (1, .0, 6.), (1, .22, 6.), (1, .45, 5.5), (1, .68, 5.5), (1, .88, 5.), (2, .25, 4.5), (2, .75, 4.5), (2, 1.05, 4.)]          # (parça: üst kol, ön kol, el; o parçadaki yer; kalınlık)
SPARE, SKIRT = .6, 4.5                                                                   # kumaşla kol arasında kalan boşluk; adım atan bacağın eteği belin altında fazladan ittiği kadar
FAR, WIDE = 26., 75.                                                                     # en çok kayma (cm) ve dirsek dönüşü (derece)


class Torso:
    def __init__(self, folder, rig):
        import moves as M
        self.M, self.r = M, rig; raw = open(os.path.join(folder, "kostum_kemik.bin"), "rb").read(); n = int.from_bytes(raw[:4], "little"); P = np.frombuffer(raw, np.float32, n * 3, 4).reshape(n, 3).astype(float); I = np.frombuffer(raw, np.uint16, n * 8, 4 + 12 * n).reshape(n, 8); W = np.frombuffer(raw, np.float32, n * 8, 4 + 28 * n).reshape(n, 8)
        names = json.load(open(os.path.join(folder, "kostum_kemik.json"))); names = names["bones"] if isinstance(names, dict) else names; up = {b[0]: b[1] for b in json.load(open(os.path.join(folder, "iskelet.json")))}; order = list(up)

        def trunk(name):
            if name.startswith(("etek_", "cubbe_")): return int(name[-1]) < 5
            while name not in rig.at and name in up and up[name] >= 0: name = order[up[name]]
            return name in CHAIN
        mine = np.array([trunk(k) for k in names]); share = (W * mine[I]).sum(1); P = P[share > .65]; self.zs = np.arange(LOW, HIGH + .1, STEP); row = np.rint((P[:, 2] - LOW) / STEP).astype(int); good = (row >= 0) & (row < len(self.zs)); P, row = P[good], row[good]
        self.mid = np.array([(P[row == k, 1].min() + P[row == k, 1].max()) / 2 if (row == k).any() else np.nan for k in range(len(self.zs))]); self.mid = np.interp(self.zs, self.zs[~np.isnan(self.mid)], self.mid[~np.isnan(self.mid)]); self.mid = np.convolve(np.pad(self.mid, 3, "edge"), np.ones(7) / 7, "valid")
        dy = P[:, 1] - self.mid[row]; far = np.hypot(P[:, 0], dy); col = np.rint(np.degrees(np.arctan2(P[:, 0], dy)) / 360 * TURN).astype(int) % TURN; key = row * TURN + col; sort = np.lexsort((far, key)); key, far = key[sort], far[sort]; table = np.full(len(self.zs) * TURN, np.nan); first = np.searchsorted(key, np.arange(len(table))); last = np.searchsorted(key, np.arange(len(table)), "right")
        for k in np.nonzero(last > first)[0]: table[k] = far[first[k] + int((last[k] - first[k] - 1) * .95)]
        R = table.reshape(len(self.zs), TURN)
        for k in range(len(R)):
            have = np.nonzero(~np.isnan(R[k]))[0]
            R[k] = np.interp(np.arange(TURN), np.concatenate([have - TURN, have, have + TURN]), np.tile(R[k][have], 3)) if len(have) > 3 else R[k - 1]
        self.R = (R * 2 + np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 4; self.bone = np.array([rig.at[b] for b in CHAIN]); high = rig.P[self.bone, 2]; self.high = np.append((high[:-1] + high[1:]) / 2, high[-1] + 8.)

    def radius(self, p):
        """Durağan duruşta p noktasının bulunduğu yönde gövdenin kalınlığı, p'nin eksene uzaklığı ve dışa yön."""
        z = np.clip((p[:, 2] - LOW) / STEP, 0, len(self.zs) - 1.001); i = z.astype(int); k = z - i; y = p[:, 1] - np.interp(p[:, 2], self.zs, self.mid); a = (np.degrees(np.arctan2(p[:, 0], y)) / 360 * TURN) % TURN; j = a.astype(int) % TURN; h = a - np.floor(a); m = (j + 1) % TURN
        wide = (self.R[i, j] * (1 - h) + self.R[i, m] * h) * (1 - k) + (self.R[i + 1, j] * (1 - h) + self.R[i + 1, m] * h) * k; far = np.hypot(p[:, 0], y); return wide, far, np.stack([p[:, 0], y, 0 * y], 1) / np.maximum(far, 1e-6)[:, None]

    def depth(self, pose, P, points, thick):
        """Artı = kumaşın içinde (cm). Nokta gövdenin durağan hâline taşınır: hangi omurun hizasındaysa onunla döner."""
        M, r = self.M, self.r; back = M.mul(r.Q[self.bone], np.asarray(pose.q[self.bone]) * [-1, -1, -1, 1]); home = np.stack([M.rot(np.broadcast_to(back[k], (len(points), 4)), points - P[b]) + r.P[b] for k, b in enumerate(self.bone)], 1); z = home[:, :, 2]; w = np.exp(-((z - np.append(self.high[0] - 8., self.high[1:])[None]) / 9.) ** 2) + 1e-9; w[:, 0] = np.where(z[:, 0] < self.high[0], np.maximum(w[:, 0], 1.), w[:, 0]); w /= w.sum(1)[:, None]
        p = (home * w[:, :, None]).sum(1); wide, far, out = self.radius(p); d = wide + thick + SPARE + SKIRT * np.clip((102. - p[:, 2]) / 12., 0, 1) - far; d = np.where((p[:, 2] < LOW) | (p[:, 2] > HIGH), -99., d); ahead = np.stack([M.rot(np.broadcast_to(back[k] * [-1, -1, -1, 1], (len(points), 4)), out) for k in range(len(self.bone))], 1); n = (ahead * w[:, :, None]).sum(1); return d, n / np.maximum(1e-6, np.linalg.norm(n, axis=1))[:, None]

    def joints(self, P, s): return [P[self.r.at[b + s]] for b in ("upperarm", "lowerarm", "hand", "middle_01")]

    def measure(self, pose, s):
        P = pose.place(); J = self.joints(P, s); at = np.array([J[k] + (J[k + 1] - J[k]) * t for k, t, _ in SPOTS]); d, n = self.depth(pose, P, at, np.array([k[2] for k in SPOTS])); return d, n, J

    def place(self, pose, s, wrist, pole):
        """Bileği taşır; elin dönüşü ve parmaklar aynı kalır, silah aynı yöne bakar."""
        names = [n for n in pose.under("hand" + s)]; keep = [pose.q[pose.i(n)].copy() for n in names]; pose.limb("upperarm" + s, "lowerarm" + s, "hand" + s, wrist, pole)
        for n, q in zip(names, keep): pose.q[pose.i(n)] = q

    def solve(self, pose, s, shift, spin, turns=14, reach=FAR):
        """En az kayma ve dönüşle kolu dışarı çıkarır: ele yakın nokta bileği iter, dirseğe yakın nokta dirseği omuz-bilek ekseninde döndürür."""
        A, E, H, _ = self.joints(pose.place(), s); axis = self.M.unit(H - A); pole = self.M.unit((E - A) - axis * np.dot(E - A, axis)); shift, spin = np.array(shift, float), float(spin); left = 0.
        for k in range(turns + 1):
            q = pose.copy(); q.miss = 0.; self.place(q, s, H + shift, self.M.rot(self.M.turn(axis, spin), pole)); d, n, J = self.measure(q, s); left = float(d.max())
            if left < .4 or k == turns: break
            push = np.maximum(0, d)[:, None] * n; share = np.array([t * .5 if p == 0 else t if p == 1 else 1. for p, t, _ in SPOTS]); near = np.array([1. if p == 0 else 1 - t if p == 1 else 0. for p, t, _ in SPOTS]); pick = lambda w: push[int(np.argmax(np.linalg.norm(push, axis=1) * w))] * float(np.max(np.linalg.norm(push, axis=1) * w) > .2)
            shift += pick(share) * .7; go = self.M.unit(J[2] - J[0]); arm = (J[1] - J[0]) - go * np.dot(J[1] - J[0], go); long = np.linalg.norm(arm); f = pick(near)
            if long > 3.: spin += math.degrees(float(np.dot(f, np.cross(go, arm / long))) / long) * .8
            shift *= min(1., reach / max(1e-6, np.linalg.norm(shift))); spin = float(np.clip(spin, -WIDE, WIDE))
        return shift, spin, left

    @staticmethod
    def ease(v, ker, wide, mode):
        """Zamanda yumuşatır ama tepeyi alçaltmaz: büyüklük önce iki yana yayılır, yön büyüklükle tartılarak ortalanır."""
        n, m = len(v), 2 * wide; mode = mode if n > m else "edge"; pad = np.pad(v, ((m, m), (0, 0)), mode); size = np.linalg.norm(pad, axis=1); high = np.array([size[max(0, i - wide):i + wide + 1].max() for i in range(len(size))]); env = np.convolve(np.pad(high, m, "edge"), ker, "valid")[m:m + n]
        way = np.stack([np.convolve(pad[:, k] * size, ker, "valid") for k in range(v.shape[1])], 1); long = np.linalg.norm(way, axis=1); sure = np.convolve(size * size, ker, "valid"); return way / np.maximum(long, 1e-9)[:, None] * (env * np.minimum(1., long / np.maximum(sure, 1e-9)))[:, None]

    def clear(self, poses, fps, loop=False, reach=None):
        """Bütün hareketi düzeltir. Düzeltme zamanda yumuşar: önce tepe değer iki yana yayılır, sonra yumuşatılır, sonra kalan küçük girişler giderilir."""
        n = len(poses); wide = max(1, int(round(.06 * fps))); ker = np.exp(-.5 * (np.arange(-2 * wide, 2 * wide + 1) / wide) ** 2); ker /= ker.sum(); mode = "wrap" if loop else "edge"; told = {}
        for s in ("_l", "_r"):
            before = max(float(self.measure(p, s)[0].max()) for p in poses); fix = np.zeros((n, 4))
            if before > .4:
                for lap in range(3):
                    got, old = np.zeros((n, 4)), fix
                    for i, p in enumerate(poses):
                        start = old[i] if lap else (got[i - 1] * .85 if i else old[i]); shift, spin, _ = self.solve(p, s, start[:3], start[3], 14 if lap == 0 else 5, FAR if reach is None else reach); got[i] = np.append(shift, spin)
                    if loop: got[-1] = got[0]
                    fix = np.concatenate([self.ease(got[:, :3], ker, wide, mode), self.ease(got[:, 3:], ker, wide, mode)], 1)
                for p, f in zip(poses, fix):
                    if np.linalg.norm(f[:3]) + abs(f[3]) < .02: continue
                    A, E, H, _ = self.joints(p.place(), s); axis = self.M.unit(H - A); pole = self.M.unit((E - A) - axis * np.dot(E - A, axis)); self.place(p, s, H + f[:3], self.M.rot(self.M.turn(axis, f[3]), pole))
            told[s] = (before, max(float(self.measure(p, s)[0].max()) for p in poses), float(np.linalg.norm(fix[:, :3], axis=1).max()), float(np.abs(fix[:, 3]).max()))
        return told


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import moves as M
    folder, who, *only = sys.argv[sys.argv.index("--") + 1:]; data = json.load(open(os.path.join(folder, who + "_hareket.json"))); bones = json.load(open(os.path.join(folder, "iskelet.json"))); rig = M.Rig([k[0] for k in bones], [k[2] for k in bones]); assert rig.names == data["bones"]; torso = Torso(folder, rig)

    class Still:                                                                          # yazılmış hareketin bir karesi
        def __init__(self, t, q): self.P, self.q = rig.chain(t, q); self.place = lambda: self.P
    print("govdenin kalinligi (on, sol, arka, sag):", {int(z): [round(float(torso.R[k, a])) for a in (0, 9, 18, 27)] for k, z in enumerate(torso.zs) if k % 4 == 0})
    for name, c in data["clips"].items():
        if only and name not in only: continue
        T, Q = np.array(c["t"]), np.array(c["q"]); step = max(1, len(T) // 40); rows = []
        for i in range(0, len(T), step): p = Still(T[i], Q[i]); rows.append([float(torso.measure(p, s)[0].max()) for s in ("_l", "_r")])
        rows = np.array(rows); print("%-9s sol kol en cok %5.1f cm (karelerin %3.0f%%'i icerde) | sag kol %5.1f cm (%3.0f%%)" % (name, rows[:, 0].max(), 100 * (rows[:, 0] > .5).mean(), rows[:, 1].max(), 100 * (rows[:, 1] > .5).mean()), flush=True)
