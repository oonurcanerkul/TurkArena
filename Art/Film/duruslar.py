"""Fragmanın oyunculuğu: diz çökme, yas, ışık düşünce ayağa kalkma. Kanallar Art/moves.py act içinde anlatılır; bacaklar burada yeniden çözülür, çünkü diz yere değer.
<Blender>/5.3/python/bin/python.exe Art/Film/duruslar.py <çıktı klasörü> [ad]
Her dövüşçü için <ad>_film.json yazar; Tools/film_al.py onları /Game/Fragman altına alır."""
import json
import math
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, ".."); sys.path[:0] = [HERE, ART]
import moves
import plan
from moves import act, euler, mul, rot, slerp, turn, unit, pole_of, Track

FOLDER = dict(keloglan="ara", hoca="ara_hoca", battal="ara_battal")
ease = lambda x: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., x)))


def pulse(t, at, wide): return math.exp(-((t - at) / wide) ** 2)


def kneel(p, s, out=8., back=0., knee=6.5, tuck=False):
    """Yere değen diz: diz kalçanın önünde yerde, baldır arkada. tuck: ayak ucu yere basar, yoksa ayağın üstü yatar. Dönen: bilek, ayak dönüşü, uç dönüşü, dizin yönü."""
    r = p.b.r; w = 1 if s == "_l" else -1; H = p.place()[p.i("thigh" + s)]; L1, L2 = np.linalg.norm(r.t[p.i("calf" + s)]), np.linalg.norm(r.t[p.i("foot" + s)]); a = math.radians(out * w); f = np.array([math.sin(a), math.cos(a), 0.]); drop = min(L1 * .995, max(4., H[2] - knee)); K = np.array([H[0], H[1], knee]) + f * math.sqrt(L1 * L1 - drop * drop); za = 16. if tuck else 8.; b = math.radians(back * w); g = np.array([math.sin(b), -math.cos(b), 0.]); A = K + g * math.sqrt(L2 * L2 - (za - knee) ** 2) + [0, 0, za - knee]
    q = mul(turn((0, 0, 1), -out * w * .5), turn((1, 0, 0), -96. if tuck else -168.)); foot = mul(q, r.Q[p.i("foot" + s)]); ball = mul(mul(turn((0, 0, 1), -out * w * .5), turn((1, 0, 0), -34. if tuck else -172.)), r.Q[p.i("ball" + s)]); return A, foot, ball, unit(K - (H + A) / 2)


def planted(p, s, x, y, yaw=0., heel=0.):
    """Yere düz basan ayak."""
    r = p.b.r; q = mul(turn((0, 0, 1), yaw), turn((1, 0, 0), -heel)); return np.array([x, y, r.P[p.i("foot" + s)][2] + math.sin(math.radians(heel)) * 13.]), mul(q, r.Q[p.i("foot" + s)]), mul(turn((0, 0, 1), yaw), r.Q[p.i("ball" + s)]), unit([.12 if s == "_l" else -.12, 1., .35])


def legs(p, plan):
    """plan: taraf -> (bilek, ayak, uç, diz yönü)."""
    for s, (A, foot, ball, pole) in plan.items(): p.limb("thigh" + s, "calf" + s, "foot" + s, A, pole, .998); p.q[p.i("foot" + s)] = foot; p.q[p.i("ball" + s)] = ball; p.feet[s] = np.array(A)


def blend(a, b, k, lift=0.): return a[0] + (b[0] - a[0]) * k + np.array([0, 0, lift * math.sin(math.pi * k)]), slerp(a[1], b[1], k), slerp(a[2], b[2], k), unit(a[3] + (b[3] - a[3]) * k)
def standing(p, s): return p.feet[s].copy(), p.q[p.i("foot" + s)].copy(), p.q[p.i("ball" + s)].copy(), unit(np.array([.10 if s == "_l" else -.10, 1., .1]))


def sampled(dur, make, hz=12):
    """make(t) -> {kanal: değer}; sık anahtarlarla nefes ve titreme."""
    ts = np.linspace(0, dur, int(dur * hz) + 1); rows = [make(t) for t in ts]; return {k: [(t, r[k]) for t, r in zip(ts, rows)] for k in rows[0]}


def finish(clip, fix):
    n = len(clip["poses"])
    for i, p in enumerate(clip["poses"]): p.miss = 0.; fix(p, clip["dur"] * i / (n - 1))
    return clip


def low(b, base, z): return z - base.pelvis[2]                                             # kalçanın yerden yüksekliği -> hip kanalındaki fark


# ---------- Keloğlan
def k_mourn(b, base, M, sobs=((.35, .3), (.62, .16), (.80, .16), (3.95, .14), (4.15, .14), (4.45, .5), (5.4, .5))):
    """Topuklarının üstüne çökmüş, yazmayı iki eliyle göğsünde tutar; hıçkırık omuzlarını sarsar, son sözde alnı yazmaya iner."""
    z = low(b, base, 28.); bow = Track([(0, 0.), (.9, .2), (1.6, .05), (3.0, .0), (4.0, .45), (5.2, .95), (6.9, 1.)]); lift = Track([(0, 0.), (3.4, .0), (5.0, .8), (6.9, 1.)])
    def make(t):
        s = sum(pulse(t, a, w) for a, w in sobs); br = math.sin(2 * math.pi * .34 * t); q = .35 * math.sin(2 * math.pi * 6.7 * t) * (.4 + s); k = float(bow(t)[0]); u = float(lift(t)[0])
        return dict(yaw=(2, -4 + 2 * math.sin(.7 * t)), lean=(8 + 2 * k, 20 + 12 * k + 1.2 * br - 3.2 * s + q), roll=(0, 2.5 * math.sin(.55 * t + .4)), hip=(0, -4, z), look=(-5 + 4 * math.sin(.5 * t), 14 + 20 * k - 3 * s + q, 5 - 3 * k), shrug=5 + 6 * s + 1.2 * br, right=(-22, 20, 60), staff=(20, 10), keep=0., free=(8, 24, 60, 0, 1, 0, 0, 0, 1))
    clip = act(b, base, 6.9, sampled(6.9, make), fps=30)
    def fix(p, t):
        u = float(lift(t)[0]); s = sum(pulse(t, a, w) for a, w in sobs); C = p.place()[p.i("spine_05")]; y, h = C[1] + 25 - 5 * u, C[2] - 13 + 13 * u + 1.0 * s + .25 * math.sin(2 * math.pi * 7.1 * t)
        for side, w in (("_l", 1), ("_r", -1)): p.free(side, np.array([w * 9.5, y - 6, h]), (-w * .62, .55, .56), (-w * .35, -.80, .48), pole_of(side, 0), .62 if side == "_r" else .50)
        legs(p, {q: kneel(p, q, 13.) for q in ("_l", "_r")})
    return finish(clip, fix)


def k_release(b, base, M):
    """Avuçları açılır; yazma ışığa dönüşüp yükselirken gözleri peşinden gider."""
    z = low(b, base, 28.); up = Track([(0, 0.), (.5, .05), (1.6, .75), (3.4, 1.)])
    def make(t): u = float(up(t)[0]); br = math.sin(2 * math.pi * .3 * t); return dict(yaw=(2, -3), lean=(9 - 3 * u, 26 - 24 * u + br), roll=(0, 1.5), hip=(0, -4, z), look=(-3 + 6 * u, 30 - 52 * u, 3), shrug=5 - 3 * u, right=(-22, 20, 60), staff=(20, 10), keep=0., free=(8, 24, 60, 0, 1, 0, 0, 0, 1))
    clip = act(b, base, 3.4, sampled(3.4, make), fps=30)
    def fix(p, t):
        u = float(up(t)[0]); C = p.place()[p.i("spine_05")]
        for side, w in (("_l", 1), ("_r", -1)): p.free(side, np.array([w * (9.5 + 5 * u), C[1] + 21 + 7 * u, C[2] - 6 + 1 * u + .2 * math.sin(2 * math.pi * 6 * t)]), (-w * (.62 - .3 * u), .55 + .3 * u, .5 - .3 * u), (-w * .30 * (1 - u), -.75 + .55 * u, .5 + .5 * u), pole_of(side, 0), .5 - .28 * u)
        legs(p, {q: kneel(p, q, 13.) for q in ("_l", "_r")})
    return finish(clip, fix)


def rise(b, base, M, prop, final, dur=5.4, seat=47., rest=None, stand=1.75, up=3.3):
    """Işıkla yere çarpmış: sağ diz yerde, sol ayak önde. Başını kaldırır, eşyasına yüklenip doğrulur, dövüş duruşuna geçer. prop(k): eşyanın kanalları, final: duruşun kanalları."""
    z = low(b, base, seat); head = Track([(0, 1.), (.35, 1.), (1.25, .0), (1.7, .0)]); go = lambda t: ease((t - stand) / (up - stand)); yaw1, lean1 = final["yaw"], final["lean"]
    def make(t):
        k, h = go(t), float(head(t)[0]); br = math.sin(2 * math.pi * .55 * t) * (1 - .4 * k); push = math.sin(math.pi * k); row = dict(yaw=(14 + (yaw1[0] - 14) * k, 6 + (yaw1[1] - 6) * k), lean=(8 * (1 - k) + 12 * push + lean1[0] * k, (24 + 10 * h) * (1 - k) + 16 * push + lean1[1] * k + 1.6 * br), roll=(0, 3 * (1 - k) - 3 * push), hip=(-1 * (1 - k), -6 * (1 - k) + 6 * push, z * (1 - k)), look=(3 * h, 40 * h - 4 * (1 - h) * (1 - k) + 6 * push, 6 * h), shrug=4 * (1 - k) + 1.5 * br); row.update(prop(k)); return row
    clip = act(b, base, dur, sampled(dur, make, 15), fps=30, rest=rest)
    def fix(p, t):
        k = go(t); st = {s: standing(p, s) for s in ("_l", "_r")}; legs(p, dict(_l=blend(planted(p, "_l", 15., 34., 6.), st["_l"], ease((t - stand - .7) / .8), 4.), _r=blend(kneel(p, "_r", 10., tuck=True), st["_r"], ease((t - stand - .25) / 1.0), 6.)))
    return finish(clip, fix)


mix = lambda a, b, k: tuple(np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k)


def k_rise(b, base, M):
    spot, way, grip = M.planted((-30, 40), 80, 186, 88); G, S = moves.NEUTRAL["right"], moves.NEUTRAL["staff"]
    def prop(k): j = ease((k - .55) / .45); w = (way[0] - 180 + 180 * 0, 180 - way[1]); a = M.planted((-30, 40), 80, 186, 88 + 34 * min(1, k / .55)); return dict(right=mix(a[0], G, j), staff=mix((6, 100), S, j), grip=a[2] * (1 - j), keep=j, left=52., free=mix((21, 30, 50, -.2, .7, -.7, -.4, -.4, -.8), (4, 36, 112, -.4, .8, .1, -.6, -.2, -.6), k), curl=.35)
    return rise(b, base, M, prop, dict(yaw=(40, 50), lean=(0, 4)), seat=46.)


# ---------- Hoca
def h_mourn(b, base, M):
    """Suyun başında diz çökmüş; boş kepçe kucağında. 'Bu sefer' derken suya bakar, 'tutmadı'dan sonra omuzları çöker, gözünü kapar."""
    z = low(b, base, 27.); down = Track([(0, .75), (1.0, .55), (2.6, .15), (3.5, .0), (4.5, .35), (5.6, .9), (6.8, 1.)]); sag = Track([(0, 0.), (4.3, .0), (5.4, 1.), (6.8, 1.)])
    def make(t):
        k, g = float(down(t)[0]), float(sag(t)[0]); br = math.sin(2 * math.pi * .27 * t); no = 3.4 * math.sin(2 * math.pi * .85 * (t - 3.5)) * pulse(t, 4.0, .75); return dict(yaw=(4, 6 + 1.5 * math.sin(.5 * t)), lean=(4, 13 + 9 * g + 1.1 * br), roll=(0, 1.8 * math.sin(.45 * t)), hip=(0, -5, z), look=(6 + no, 8 + 20 * k, 3 - 2 * g), shrug=6 - 7 * g + 1.4 * br, right=(-26, 22, 48), staff=(40, 4), top=0., grip=0., keep=0., on_belly=0., free=(13, 26, 46, -.6, .7, -.2, -.2, -.3, .9), curl=.9)
    clip = act(b, base, 6.8, sampled(6.8, make), fps=30, rest=M.REST)
    def fix(p, t):
        C = p.place()[p.i("spine_03")]; q = .22 * math.sin(2 * math.pi * 5.3 * t); p.free("_l", np.array([15., C[1] + 25, 45. + q]), (-.72, .62, -.12), (-.10, -.20, .95), pole_of("_l", 0), .9); p.free("_r", np.array([-15., C[1] + 24, 43. - q]), (.72, .62, -.15), (.10, -.10, .97), pole_of("_r", 0), .42); p.curves = {"Grip": 0., "Spin": 0.}; legs(p, {s: kneel(p, s, 20.) for s in ("_l", "_r")})
    return finish(clip, fix)


def h_pour(b, base, M):
    """Diz çöktüğü yerden uzanıp kepçeyi suya devirir; eli havada kalır, bekler."""
    z = low(b, base, 29.); reach = Track([(0, .55), (.7, 1.), (3.4, 1.)]); tip = Track([(0, 0.), (.65, 0.), (1.35, 1.), (3.4, 1.)])
    def make(t): k = float(reach(t)[0]); br = math.sin(2 * math.pi * .27 * t); return dict(yaw=(4, 18), lean=(8, 20 + 14 * k + br), hip=(0, -3 + 3 * k, z), look=(8, 34, 2), right=(-24, 26, 46), staff=(40, 4), top=0., grip=0., keep=0., on_belly=0., free=(14, 44, 46, -.2, .9, -.2, -.98, 0, .1), curl=.95)
    clip = act(b, base, 3.4, sampled(3.4, make), fps=30, rest=M.REST)
    def fix(p, t):
        k, u = float(reach(t)[0]), float(tip(t)[0]); q = .28 * math.sin(2 * math.pi * 5.6 * t); a = np.array([-.15, .17, -.97]); f = unit(mix(M.LOW[3:6], M.TIPPED[3:6], u)); w = unit(mix(M.LOW[6:9], M.TIPPED[6:9], u)); p.free("_l", np.array([13., 34. + 20 * k, 47. - 4 * u + q]), f, w, pole_of("_l", 18), .95); p.free("_r", np.array([-20., 30., 27.]), (.2, .8, -.55), (.1, -.5, -.85), pole_of("_r", 0), .3); p.curves = {"Grip": 0., "Spin": 0.}; legs(p, {s: kneel(p, s, 20.) for s in ("_l", "_r")})
    return finish(clip, fix)


def h_rise(b, base, M):
    def prop(k):
        j = ease((k - .35) / .6); s, d = M.plant((-31, 27 - 2 * k), (-35, 82 - 40 * min(1, k * 1.4))); e = mix((29, 34, 56, -.25, .8, -.5, -.4, -.35, -.85), M.SASH, 0.); return dict(right=mix(s, M.S0, j), staff=mix(d, M.D0, j), top=1., grip=M.TOP, keep=0., on_belly=j, free=mix(e, M.SASH, j), curl=.26)
    return rise(b, base, M, prop, dict(yaw=(8, 10), lean=(0, 3)), seat=44., rest=M.REST, stand=1.85, up=3.7)


# ---------- Battal
def b_mourn(b, base, M):
    """Sağ dizi yerde, kılıcına dayanır; sol elinde Aşkar'ın boş dizgini. İlk cümlede karşıya, sonra dizgine bakar; adını söylerken gözleri uzaklara gider."""
    z = low(b, base, 50.); see = Track([(0, .75), (.9, .1), (3.4, .0), (4.4, .9), (6.2, 1.), (6.9, .1), (7.7, -.15), (9.4, .8)]); hand = Track([(0, 0.), (3.4, 0.), (4.6, 1.), (7.6, 1.), (9.4, .5)])
    def make(t):
        k, u = float(see(t)[0]), float(hand(t)[0]); br = math.sin(2 * math.pi * .30 * t); return dict(yaw=(16, 10), lean=(6, 15 + 5 * max(0, k) + 1.3 * br), roll=(0, -2 + 1.2 * math.sin(.4 * t)), hip=(-1, -5, z), look=(4 + 18 * max(0, k) - 8 * (k < 0) * abs(k) * 5, 2 + 25 * max(0, k), 3), shrug=5 + 1.6 * br, right=(-21, 38, 91.5 + .25 * br), staff=(0, -86), flip=1., grip=0., keep=0., free=(16, 34, 74, -.6, .6, .3, -.3, -.2, .9), curl=.85)
    clip = act(b, base, 9.4, sampled(9.4, make), fps=30, rest=M.REST)
    def fix(p, t):
        u = float(hand(t)[0]); C = p.place()[p.i("spine_05")]; q = .3 * math.sin(2 * math.pi * 5.1 * t); p.free("_l", np.array([19. - 5 * u, C[1] + 26 + 2 * u, 66. + 17 * u + q]), (-.70, .60, .35), (-.25, -.45, .85), pole_of("_l", 10), .88); legs(p, dict(_l=planted(p, "_l", 17., 33., 8.), _r=kneel(p, "_r", 10., tuck=True)))
    return finish(clip, fix)


def b_rise(b, base, M):
    def prop(k): j = ease((k - .45) / .5); turn_ = ease((k - .35) / .5); return dict(right=mix((-24, 40, 91.5 + 26 * min(1, k / .5)), M.R0, j), staff=mix((0, -86), (M.D0[0], M.D0[1]), turn_), flip=1. if turn_ < .5 else 0., grip=0., keep=0., free=mix(M.shield(27, 33, 55, 24, -8), M.G0, ease(k / .9)), curl=1.)
    return rise(b, base, M, prop, dict(yaw=(34, 42), lean=(1, 5)), seat=50., rest=M.REST, stand=1.7, up=3.6)


# ---------- ayaktaki yenilgiler (üçü de diz çökmesin)
def h_stand(b, base, M):
    """Gölün içinde dizine kadar suda, bastonuna yaslanmış; boş kepçe sol elinden sarkar. 'Bu sefer' derken suya bakar, 'tutmadı'dan sonra omuzları çöker. 7. saniyeden sonra ışığa bakar."""
    down = Track([(0, .75), (1.0, .5), (2.6, .2), (3.5, .05), (4.5, .4), (5.6, .9), (6.9, 1.), (7.7, -.55), (8.6, -.6)]); sag = Track([(0, 0.), (4.3, .0), (5.4, 1.), (7.0, 1.), (7.8, .2), (8.6, .2)]); s0, d0 = M.plant((-30, 31), (-33, 41))
    def make(t):
        k, g = float(down(t)[0]), float(sag(t)[0]); br = math.sin(2 * math.pi * .27 * t); no = 3.4 * math.sin(2 * math.pi * .85 * (t - 3.5)) * pulse(t, 4.0, .75); q = .3 * math.sin(2 * math.pi * 5.3 * t)
        return dict(yaw=(6, 9 + 1.5 * math.sin(.5 * t)), lean=(5, 15 + 8 * g + 1.1 * br), roll=(-1, -3 + 1.2 * math.sin(.45 * t)), hip=(-2.5 + .8 * math.sin(.6 * t), -3, -4 - 2.5 * g), look=(5 + no, 6 + 21 * k, 3 - 2 * g), shrug=6 - 8 * g + 1.4 * br, right=s0, staff=d0, top=1., grip=M.TOP, keep=0., on_belly=0., free=(23, 15 + q, 86 - 2 * g + q, .02, .30, -.95, -.98, .05, .12), curl=.92)
    return act(b, base, 8.6, sampled(8.6, make), fps=30, rest=M.REST)


def h_pour_up(b, base, M):
    """Suyun içinde ayakta: bastona yüklenip eğilir, kepçeyi göle devirir; eli havada kalır, bekler."""
    reach = Track([(0, .45), (.7, 1.), (3.4, 1.)]); tip = Track([(0, 0.), (.65, 0.), (1.35, 1.), (3.4, 1.)]); s0, d0 = M.plant((-30, 36), (-33, 46))
    def make(t):
        k, u = float(reach(t)[0]), float(tip(t)[0]); br = math.sin(2 * math.pi * .27 * t); q = .3 * math.sin(2 * math.pi * 5.6 * t); f = unit(mix(M.LOW[3:6], M.TIPPED[3:6], u)); w = unit(mix(M.LOW[6:9], M.TIPPED[6:9], u))
        return dict(yaw=(8, 20), lean=(8, 20 + 13 * k + br), roll=(0, -2), hip=(-2, -4, -5), look=(9, 34, 2), right=s0, staff=d0, top=1., grip=M.TOP, keep=0., on_belly=0., free=(14, 42 + 12 * k, 97 - 4 * u + q) + tuple(f) + tuple(w), curl=.95)
    return act(b, base, 3.4, sampled(3.4, make), fps=30, rest=M.REST)


PACE, HALT, STOP = 52., 3.0, .8                                                             # Battal'ın yürüyüşü: cm/sn, yavaşlamaya başladığı an, duruş süresi


def travel(t):
    """Yürürken aldığı yol (cm); sahneler.py dövüşçüyü aynı yolla ilerletir, ayaklar kaymaz."""
    if t < HALT: return PACE * t
    s = min(1., (t - HALT) / STOP); return PACE * (HALT + STOP * (s - s * s / 2))


def limp():
    """taraf -> [(kalkış, basış, yer)]: sol adım uzun, sağ ayak sürünür."""
    out = {"_l": [(-9., -8., travel(-.9) + 15)], "_r": [(-9., -8., travel(-.3) + 9)]}
    for k in range(-1, 4):
        for s, late, wide, far in (("_l", -.1, .46, 15.), ("_r", .48, .44, 9.)):
            up = 1.16 * k + late; down = up + wide
            if up < 3.95: last = down > 3.6; out[s].append((up, down, travel(down) + ((13. if s == "_l" else -12.) if last else far)))
    if out["_r"][-1][2] - travel(9) > 0: out["_r"].append((4.1, 4.55, travel(9) - 12.))
    return out


def b_walk(b, base, M):
    """Ok yağmurundan sonra: kılıcını yerde sürüyerek topallar, durur, sol elindeki boş dizgini kaldırıp bakar; Aşkar'ın adında gözü uzaklara gider. 9.5'ten sonra ışığa bakar."""
    steps = limp(); see = Track([(0, .45), (1.4, .7), (2.2, .1), (3.6, .1), (4.6, .95), (6.2, 1.), (6.9, .05), (7.7, -.2), (9.3, .6), (9.6, .5), (10.3, -.9), (10.8, -.95)]); hand = Track([(0, 0.), (3.5, 0.), (4.8, 1.), (7.6, 1.), (9.4, .6), (10.8, .3)]); on = lambda t: 1 - ease((t - 3.2) / .9)
    def make(t):
        k, w = float(see(t)[0]), on(t); c = math.sin(2 * math.pi * (t + .1) / 1.16); d = math.cos(4 * math.pi * (t + .1) / 1.16); br = math.sin(2 * math.pi * .42 * t); trip = pulse(t, 1.62, .16)
        return dict(yaw=(8 + 5 * w * c, 6 - 5 * w * c), lean=(7 + 3 * w, 14 + 4 * w + 9 * trip + 5 * max(0, k) * (1 - w) + 1.6 * br), roll=(3.5 * w * c, 4 * w * c - 2), hip=(-3.2 * w * c - 1.5 * (1 - w), -2, -6 - 1.6 * w * d - 5 * trip), look=(3 + 12 * max(0, k) * (1 - w), 4 + 22 * k, 3 + 3 * w * c), shrug=6 + 2. * br, right=(-39 - 1.5 * w * c, -8 + 3 * w * c, 80 + 1.2 * w * d - 4 * trip), staff=(-158 + 5 * w * c, -57 - 2 * w * d), flip=0., grip=0., keep=0., free=(24, 8, 88, 0, .2, -.97, -1, 0, 0), curl=.9)
    clip = act(b, base, 10.8, sampled(10.8, make, 20), fps=30, rest=M.REST)
    def fix(p, t):
        u, w = float(hand(t)[0]), on(t); C = p.place()[p.i("spine_05")]; c = math.sin(2 * math.pi * (t + .1) / 1.16); q = .3 * math.sin(2 * math.pi * 5.1 * t); a = np.array([26., C[1] + 2 - 7 * w * c, 90.]); z = np.array([7., C[1] + 31, C[2] - 9 + q]); p.free("_l", a + (z - a) * u + np.array([4., 6., 0]) * math.sin(math.pi * u), unit(mix((.05, .18, -.98), (-.70, .60, .35), u)), unit(mix((-.98, .1, .05), (-.25, -.45, .85), u)), pole_of("_l", 6), .9); plan = {}
        for s, w1 in (("_l", 1), ("_r", -1)):
            row = [r for r in steps[s] if r[0] <= t]; now = row[-1]; before = row[-2][2] if len(row) > 1 else now[2]; k = min(1., max(0., (t - now[0]) / (now[1] - now[0]))); y = before + (now[2] - before) * ease(k) - travel(t); high = (7. if s == "_l" else 2.5) * math.sin(math.pi * k) if k < 1 else 0.; A, foot, ball, pole = planted(p, s, w1 * 12., y, w1 * 9., max(0., -y - 9) * 1.5 if k >= 1 else 14 * math.sin(math.pi * k)); plan[s] = (A + [0, 0, high], foot, ball, pole)
        legs(p, plan)
    return finish(clip, fix)


# ---------- bakışma: savaşmazlar. Silahlar yere dayalı, omuzlar düşük; birbirlerine bakıp iç çekerler. Saat plan.py'de. + bakış sağa.
HANG = (25., 7., 87., .05, .22, -.97, -.97, .12, .05)                                      # gövdenin yanında sarkan sol el


def stare(b, base, M, who, gaze, still, dur=20.6):
    """gaze: (an, yön, eğim) başın baktığı yer. still: değişmeyen kanallar."""
    see = Track([(t, (y, p)) for t, y, p in gaze]); yaw, lean = still.pop("yaw"), still.pop("lean"); hip = still.pop("hip"); shake = still.pop("shake", None)
    def make(t):
        full, empty = plan.breath(who, t); y, p = see(t); calm = math.sin(2 * math.pi * .24 * t + len(who)); no = 5. * math.sin(2 * math.pi * .62 * (t - shake)) * pulse(t, shake + .8, .9) if shake else 0.; sob = .9 * math.sin(2 * math.pi * 5.2 * t) * full * (1 - full) * 4 if who == "keloglan" else 0.
        return dict(yaw=(yaw[0] + .08 * y, yaw[1] + .22 * y), lean=(lean[0], lean[1] + .9 * calm - 6.5 * full + 7. * empty + sob), roll=(0, 1.1 * math.sin(.41 * t + len(who))), hip=(hip[0] + .7 * math.sin(.5 * t), hip[1], hip[2] + .6 * full - 1.6 * empty), look=(y + no, p - 5. * full + 11. * empty, 2.5 * math.sin(.33 * t + 1) + 3 * empty), shrug=1.0 * calm + 9. * full - 6. * empty + 1.5 * sob, **still)
    return act(b, base, dur, sampled(dur, make, 15), fps=30, rest=getattr(M, "REST", None))


K_REST, B_REST = dict(yaw=(20, 12), lean=(2, 11), hip=(-2, -2, -2)), dict(yaw=(18, 10), lean=(2, 10), hip=(-1, -2, -2))


def k_stand(M): spot, way, grip = M.planted((-31, 30), 82, 186, 116); return dict(right=spot, staff=way, grip=grip, keep=0., free=HANG, curl=.45)
def b_stand(M): return dict(right=(-25, 17, 92.), staff=(0, -86), flip=1., grip=0., keep=0., free=M.shield(33, 5, 88, 78, -6), curl=1.)
def k_stare(b, base, M): return stare(b, base, M, "keloglan", ((0, -6, 26), (.9, -8, 22), (1.9, -29, 1), (5., -29, 1), (6.2, -10, 8), (7.2, 24, 2), (11., 24, 1), (11.6, 12, 2), (12.8, -20, 0), (13.6, -26, 2), (15., -28, 2), (16.2, 22, 3), (17.6, 10, 8), (19.2, -4, 17), (20.6, -4, 18)), dict(K_REST, **k_stand(M)))
def b_stare(b, base, M): return stare(b, base, M, "battal", ((0, 34, 6), (3., 36, 2), (4.1, 33, 1), (5.3, 6, 5), (6.3, -33, 1), (9., -34, 1), (10.5, 34, 2), (14.6, 34, 1), (15.6, -30, 1), (17., -12, 8), (18.8, 2, 17), (20.6, 2, 18)), dict(B_REST, **b_stand(M)))


def h_stare(b, base, M):
    s0, d0 = M.plant((-30, 27), (-32, 36)); return stare(b, base, M, "hoca", ((0, 26, 4), (4., 28, 1), (7.4, 27, 1), (8.3, 4, 2), (9.2, -22, 2), (10.6, -20, 5), (12., -24, 2), (14.8, 28, 1), (16.4, 20, 4), (17.6, -14, 8), (19.2, 0, 17), (20.6, 0, 18)), dict(yaw=(6, 9), lean=(3, 10), hip=(-2, -2, -2), shake=9.0, right=s0, staff=d0, top=1., grip=M.TOP, keep=0., on_belly=1., free=M.SASH, curl=.3))


def k_up(b, base, M):
    """k_rise gibi doğrulur ama dövüş duruşuna geçmez: değneğine yaslanır."""
    end = k_stand(M)
    def prop(k): a = M.planted((-30 - k, 40 - 10 * k), 80 + 2 * k, 186, 88 + 28 * k); return dict(right=a[0], staff=a[1], grip=a[2], keep=0., free=mix((21, 30, 50, -.2, .7, -.7, -.4, -.4, -.8), end["free"], ease(k * 1.1)), curl=.4)
    return rise(b, base, M, prop, K_REST, seat=46.)


def b_up(b, base, M):
    end = b_stand(M)
    def prop(k): return dict(right=mix((-24, 40, 91.5), end["right"], k), staff=(0, -86), flip=1., grip=0., keep=0., free=mix(M.shield(27, 33, 55, 24, -8), end["free"], ease(k)), curl=1.)
    return rise(b, base, M, prop, B_REST, seat=50., rest=M.REST, stand=1.7, up=3.6)


# ---------- kazan: üçü kaybından kalanı Hoca'nın kazanına bırakır. Herkes ortaya döner, kazan 66 cm önündedir.
def offer(b, base, M, still, dur, hand, gaze, lean, curl):
    """hand: an -> sol elin yeri, parmak yönü, avuç yönü. gaze: (an, yön, eğim). lean, curl: (an, değer)."""
    see, bend, grip, free = Track([(t, (y, p)) for t, y, p in gaze]), Track(lean), Track(curl), Track([(t, tuple(v)) for t, v in hand]); still = dict(still); [still.pop(k, None) for k in ("yaw", "lean", "hip", "free", "curl")]
    def make(t):
        br = math.sin(2 * math.pi * .28 * t); q = .25 * math.sin(2 * math.pi * 5.4 * t); y, p = see(t); k = float(bend(t)[0]); f = np.array(free(t), float); return dict(yaw=(9, 7 + .15 * y), lean=(3 + .25 * k, k + br), roll=(0, 1.2 * math.sin(.5 * t)), hip=(-1.5, -2 - .1 * k, -2 - .08 * k), look=(y, p, 2.), shrug=3 + 1.3 * br, free=tuple(f[:3] + [0, 0, q]) + tuple(unit(f[3:6])) + tuple(unit(f[6:9])), curl=float(grip(t)[0]), **still)
    return act(b, base, dur, sampled(dur, make, 15), fps=30, rest=getattr(M, "REST", None))


def h_still(M): s0, d0 = M.plant((-30, 29), (-33, 40)); return dict(right=s0, staff=d0, top=1., grip=M.TOP, keep=0., on_belly=0.)


def b_give(b, base, M):
    """Dizgini göğsünde tutar, kazanın üstüne uzatır, parmakları açılır."""
    near, far = (6, 33, 128, -.55, .80, .25, -.83, -.35, -.40), (3, 56, 118, -.30, .95, -.05, -.80, -.10, -.60); return offer(b, base, M, b_stand(M), 3.2, ((0, near), (.35, near), (1.0, far), (1.9, far), (2.8, (14, 44, 104, -.2, .9, -.4, -.9, 0, -.4))), ((0, 4, 24), (.5, 4, 25), (1.1, 3, 27), (1.6, 2, 36), (3.2, 2, 37)), ((0, 13), (1., 18), (3.2, 19)), ((0, .95), (1.02, .95), (1.28, .18), (3.2, .22)))


def k_give(b, base, M):
    """Yumruğunu açar: avucunda kalan ışık kazana süzülür."""
    shut, open_, tilt = (8, 31, 122, -.70, .62, .35, -.30, -.35, .88), (5, 43, 121, -.42, .90, .08, -.02, -.10, .99), (4, 48, 118, -.35, .88, -.32, -.05, .42, .90); return offer(b, base, M, k_stand(M), 3.6, ((0, shut), (.3, shut), (.95, open_), (1.3, open_), (1.8, tilt), (3.6, tilt)), ((0, 5, 24), (1.2, 5, 23), (1.8, 3, 28), (2.4, 2, 36), (3.6, 2, 37)), ((0, 12), (1.2, 14), (2.2, 18), (3.6, 19)), ((0, .92), (.35, .92), (.95, .14), (3.6, .10)))


def h_hope(b, base, M):
    """Kepçeyi kazana devirir, sonra başını kaldırır: 'Ya... tutarsa?'"""
    low_, tip = (13, 50, 97) + tuple(M.LOW[3:]), (13, 55, 95) + tuple(M.TIPPED[3:]); return offer(b, base, M, h_still(M), 4.8, ((0, low_), (.35, (13, 55, 97) + tuple(M.LOW[3:])), (.95, tip), (1.5, tip), (2.2, (19, 40, 92) + tuple(M.LOW[3:])), (4.8, (20, 36, 90) + tuple(M.LOW[3:]))), ((0, 6, 33), (1.3, 6, 35), (2.0, 10, 6), (2.5, 12, 1), (3.3, 8, 3), (4.2, 3, 22), (4.8, 3, 28)), ((0, 19), (1.3, 21), (2.1, 11), (4.8, 13)), ((0, .95), (4.8, .95)))


def over(still, side, free, curl):
    """Kazanın içine eğilir (0-1,3), ışık vurunca geri çekilir, 3. saniyeden sonra ışığın peşinden göğe bakar."""
    return lambda b, base, M: offer(b, base, M, still(M), 7.4, ((0, free(M)), (7.4, free(M))), ((0, side, 42), (1.25, 0, 44), (1.6, 0, 39), (2.9, 0, 37), (3.3, 0, 26), (4.3, 0, -24), (7.4, 0, -31)), ((0, 25), (1.25, 27), (1.6, 21), (3., 20), (4.2, 3), (7.4, 0)), ((0, curl), (7.4, curl)))


CLIPS = dict(keloglan=dict(Yas=k_mourn, Birak=k_release, Kalk=k_rise, Dogrul=k_up, Ic=k_stare, Ver=k_give, Kazan=over(k_stand, 3, lambda M: HANG, .45)), hoca=dict(Yas=h_mourn, Maya=h_pour, Kalk=h_rise, Su=h_stand, Dok=h_pour_up, Ic=h_stare, Ver=h_hope, Kazan=over(h_still, -4, lambda M: (22, 20, 88, .02, .30, -.95, -.98, .05, .12), .92)), battal=dict(Yas=b_mourn, Kalk=b_rise, Yuru=b_walk, Dogrul=b_up, Ic=b_stare, Ver=b_give, Kazan=over(b_stand, 2, lambda M: HANG, .4)))
ONLY = [n for n in os.environ.get("FILM_DURUS", "").split(",") if n]                       # yalnız bu duruşlar: ötekiler yeniden çözülmez


def build(who, out):
    import importlib
    rig, src, clips = moves.load(os.path.join(ART, FOLDER[who]), os.path.join(ART, "ara")); M = importlib.import_module("moves_" + who); body = moves.Body(rig, src); base = body.carry(*clips["MM_Idle" if who == "hoca" else "MF_Rifle_Idle_ADS"].at(0)); first = base.copy(); first.legs(); body.home = first.place()[rig.at["spine_05"]]; made = {name: moves.pack(name, make(body, base, M)) for name, make in CLIPS[who].items() if not ONLY or name in ONLY}; json.dump(dict(bones=rig.names, clips=made), open("%s/%s_film.json" % (out, who), "w"))


if __name__ == "__main__":
    sys.modules.setdefault("moves", moves); os.makedirs(sys.argv[1], exist_ok=True)
    if len(sys.argv) > 2: build(sys.argv[2], sys.argv[1])
    else:
        import subprocess
        for job in [subprocess.Popen([sys.executable, os.path.abspath(__file__), sys.argv[1], who]) for who in CLIPS]: job.wait()          # ELBOW ve NECK dövüşçüye göre değişir: her biri ayrı süreçte
