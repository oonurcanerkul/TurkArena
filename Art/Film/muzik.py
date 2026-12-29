"""Fragmanın sesi: müzik, etkiler ve konuşmalar tek stereo dosyada. Müzik burada bestelenip sentezlenir, hazır parça kullanılmaz.
<Blender>/5.3/python/bin/python.exe Art/Film/muzik.py <konuşma klasörü> <çıktı.wav>
Re üzerinde hicaz: kayıp sahnelerinde kısılmış yaylı ve ney, meydanda davul ve bakır, kazan tutunca majör."""
import os
import sys
import wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import plan
import ses
import sounds as snd

SR = 48000; R = np.random.default_rng(1923); WORDS, OUT = sys.argv[1:3]; T = plan.table(); at = lambda name: T[name][0] / plan.FPS; long = lambda name: T[name][1] / plan.FPS
LENGTH = plan.total() / plan.FPS; N = int(LENGTH * SR) + SR * 2
DRY, WET, VOICE, HITS = (np.zeros((2, N)) for _ in range(4))
SCALE = dict(D=0, Eb=1, E=2, F=3, Fs=4, G=5, A=7, Bb=8, B=9, C=10, Cs=11)
def hz(name, octave=4): return 293.665 * 2 ** (SCALE[name] / 12 + octave - 4)
def tt(s): return np.arange(int(s * SR)) / SR
def curve(s, *keys): return np.interp(tt(s), *zip(*keys))


def add(bus, x, when, gain=1., pan=0., wet=0.):
    """Sesi hatta koyar; pan -1 sol, 1 sağ; wet yankıya giden pay."""
    x = np.atleast_2d(x); x = np.vstack([x, x]) if len(x) == 1 else x; i = int(round(when * SR)); a = max(0, -i); i = max(0, i); n = min(x.shape[1] - a, N - i)
    if n <= 0: return
    g = np.array([[np.cos((pan + 1) * np.pi / 4)], [np.sin((pan + 1) * np.pi / 4)]]) * 1.414 * gain; y = x[:, a:a + n] * g; bus[:, i:i + n] += y
    if wet: WET[:, i:i + n] += y * wet


def wavetable(amps):
    q = np.arange(4096) / 4096 * 2 * np.pi; x = sum(a * np.sin(k * q + (k * k * .7) % 6.28) for k, a in enumerate(amps, 1) if a); return x / np.abs(x).max()


def play(table, f, seconds=None):
    """f: sabit ya da örnek başına frekans."""
    f = np.full(int(seconds * SR), f) if np.isscalar(f) else f; p = (np.cumsum(f) / SR + R.random()) % 1. * 4096; i = p.astype(int); k = p - i; return table[i % 4096] * (1 - k) + table[(i + 1) % 4096] * k


def rich(f, dark, top=60, bumps=()):
    """Testere dizisinin yumuşatılmışı; bumps: (frekans, genişlik, güç) gövde tınısı."""
    out = []
    for k in range(1, top + 1):
        w = f * k; a = 0. if w > 15000 else 1. / k / (1 + (w / dark) ** 2); out.append(a * (1 + sum(g * np.exp(-((w - c) / b) ** 2) for c, b, g in bumps)))
    return wavetable(out)


def strings(f, seconds, attack=1.2, release=1.4, dark=1100., voices=9, width=.8, tremble=0.):
    """Yaylı topluluğu: hafif akortsuz çok ses, geç gelen titreşim."""
    t = tt(seconds); out = np.zeros((2, len(t))); tab = rich(f, dark, 50, ((280, 90, 1.2), (560, 140, .9), (1200, 300, .5)))
    for v in range(voices):
        vib = .0035 * np.sin(2 * np.pi * R.uniform(4.6, 5.8) * t + R.uniform(0, 6)) * np.clip((t - .4) / 1.2, 0, 1); x = play(tab, f * (1 + R.normal(0, .0028) + vib)); pan = (v / (voices - 1) * 2 - 1) * width; out += x * np.array([[np.cos((pan + 1) * np.pi / 4)], [np.sin((pan + 1) * np.pi / 4)]])
    e = np.minimum(1, t / attack) ** 1.5 * np.clip((seconds - t) / release, 0, 1) ** 1.3
    if tremble: e = e * (1 - .45 * (.5 + .5 * np.sin(2 * np.pi * tremble * t)))
    return out * e / voices * 1.6


def choir(f, seconds, attack=1.6, release=2., vowel=((620, 90, 6.), (1080, 110, 3.), (2600, 240, 1.2))):
    t = tt(seconds); out = np.zeros((2, len(t))); tab = rich(f, 900., 46, vowel)
    for v in range(10):
        x = play(tab, f * (1 + R.normal(0, .004) + .005 * np.sin(2 * np.pi * R.uniform(4.8, 6.1) * t + R.uniform(0, 6)))); pan = R.uniform(-.9, .9); out += x * np.array([[np.cos((pan + 1) * np.pi / 4)], [np.sin((pan + 1) * np.pi / 4)]])
    air = snd.band(R.standard_normal(len(t)), 500, 3200) * .10; return (out + air) * np.minimum(1, t / attack) ** 1.6 * np.clip((seconds - t) / release, 0, 1) ** 1.4 / 7


def braam(f, seconds, power=1.):
    """Fragman bakırı: birbirine kayan üç oktav, açılıp kapanan parlaklık."""
    t = tt(seconds); x = np.zeros(len(t)); fall = 1 - .012 * np.exp(-t / .12)
    for mult, g in ((.5, .9), (1, 1.), (1.4983, .45), (2, .5)):
        for d in (-.004, 0, .005): x += g * play(rich(f * mult, 1500, 70, ((420, 150, .8), (1100, 300, .7))), f * mult * (1 + d) * fall)
    soft, hard = snd.band(x, 25, 420), snd.band(np.tanh(x * .9) * 2.2, 60, 3600); open_ = np.minimum(1, t / .05) * np.exp(-t / (seconds * .30)); body = np.minimum(1, t / .03) * np.exp(-t / (seconds * .42)); y = soft * body + hard * open_ * .75; k = int(.4 * SR); y[-k:] *= np.linspace(1, 0, k); return np.tanh(1.3 * y / np.abs(y).max()) * power


def ney(notes, wet=1.):
    """notes: (ad, oktav, süre, güç). Perdeler arasında kayar, nefes duyulur."""
    seconds = sum(n[2] for n in notes) + .5; t = tt(seconds); f = np.zeros(len(t)); g = np.zeros(len(t)); now = 0.
    for i, (name, octave, long_, power) in enumerate(notes):
        a, b = int(now * SR), int((now + long_) * SR) if i + 1 < len(notes) else len(t); f[a:b] = hz(name, octave) if name else f[a - 1] if a else 440.; k = np.arange(b - a) / SR; g[a:b] = power * np.minimum(1, k / .11) * np.clip((long_ + (.35 if i + 1 == len(notes) else 0) - k) / .16, 0, 1) if name else 0.; now += long_
    n = int(.055 * SR); pad = np.pad(f, n, "edge"); f = np.convolve(pad, np.hanning(2 * n + 1) / n, "same")[n:-n]; m = int(.03 * SR); g = np.convolve(np.pad(g, m), np.hanning(2 * m + 1) / m, "same")[m:-m]
    grow = np.clip((t * 1.3) % 1.7 / 1.2, 0, 1); f = f * (1 + .007 * grow * np.sin(2 * np.pi * 5.1 * t)); ph = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(ph) + .42 * np.sin(2 * ph + .6) + .22 * np.sin(3 * ph) + .07 * np.sin(4 * ph); noise = R.standard_normal(len(t)); breath = snd.band(noise, 900, 5200) * .16 + snd.band(noise, 300, 1100) * .12
    return (x * .5 + breath * (1.2 - .5 * g)) * g * wet


def drum(power=1., low=46., size=1.):
    """Büyük davul: dört ayrı tokmak, birkaç milisaniye arayla."""
    out = np.zeros((2, int(2.2 * SR)))
    for i in range(4): x = snd.thud(1.5 * size, R.uniform(115, 140), low * R.uniform(.94, 1.06), .30); n = int(R.uniform(0, .010) * SR); p = R.uniform(-.6, .6); out[:, n:n + len(x)] += x * np.array([[1 - max(0, p)], [1 + min(0, p)]])
    return out * power * .42


def stick(power=1.): return snd.env(snd.unit(snd.band(snd.white(.12), 1100, 6200)), .0006, .018) * power
def boom(seconds=3.2, f=34.): t = tt(seconds); return np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f + 52 * np.exp(-t / .07)) / SR) * np.exp(-t / (seconds * .30)) * np.minimum(1, t / .002)) + .22 * snd.env(snd.unit(snd.band(snd.white(seconds), 40, 900)), .002, .22)
def riser(seconds): t = tt(seconds); u = t / seconds; x = snd.whoosh(seconds, 180, 6500, 1.12); y = play(rich(80, 1800, 50), 73.4 * 2 ** (2. * u ** 1.6)) * .30 + play(rich(80, 1800, 50), 110. * 2 ** (2. * u ** 1.6)) * .22; return (x * .8 + y) * u ** 2.2


def fire(seconds, much=1.):
    """Yangın: derin uğultu ve rastgele çıtırtı."""
    base = snd.band(R.standard_normal(int(seconds * SR)), 45, 420); sway = 1 + .5 * np.interp(tt(seconds), np.linspace(0, seconds, max(3, int(seconds * 3))), R.standard_normal(max(3, int(seconds * 3)))); x = snd.unit(base) * sway * .34
    for _ in range(int(seconds * 15 * much)): c = snd.env(snd.unit(snd.band(snd.white(.05), R.uniform(900, 2400), R.uniform(4000, 11000))), .0004, R.uniform(.002, .011)) * R.random() ** 2 * .7; i = int(R.uniform(0, seconds - .06) * SR); x[i:i + len(c)] += c
    return x


def wind(seconds, lo=160, hi=900): t = tt(seconds); a, b = snd.unit(snd.band(R.standard_normal(len(t)), lo, hi * .6)), snd.unit(snd.band(R.standard_normal(len(t)), hi * .5, hi * 1.4, .12)); return a * .5 * (1 + .4 * np.sin(2 * np.pi * .23 * t)) + b * .30 * (.5 + .5 * np.sin(2 * np.pi * .31 * t + 1)) ** 2


def soften(x, a=.5, b=.8): x = np.atleast_2d(x).copy(); n, m = int(a * SR), int(b * SR); x[:, :n] *= np.linspace(0, 1, n) ** 1.5; x[:, -m:] *= np.linspace(1, 0, m) ** 1.5; return x


# ---------- açılış
add(DRY, soften(strings(hz("D", 1), at("k_yuz") + 2., 2.8, 2.5, 420.), 1.5, 2.), 0., .55, 0, .3); add(DRY, soften(wind(at("k_vurus") + .5), 2., 1.), 0., .10, 0, .3); add(HITS, boom(), .35, .55, 0, .35); add(DRY, ney([("A", 4, .9, .5), ("Bb", 4, .35, .5), ("A", 4, 1.7, .42)]), 1.0, .16, .1, 1.1)
# ---------- Keloğlan: köyü yanıyor
a, b, c, d = at("k_genis"), at("k_vurus"), at("k_yuz"), at("k_yazma"); end = at("h_genis"); add(HITS, boom(3.6, 30), a, .8, 0, .3); add(DRY, soften(fire(end - a), .8, 1.6), a, .24, -.2, .1); add(DRY, choir(hz("D", 3), 4.6), a, .20, 0, .9)
add(HITS, soften(riser(1.1), .1, .01), b - .75, .28, 0, .3); add(HITS, snd.unit(snd.whoosh(.7, 150, 2200, .5)), b + .10, .45, -.3, .3); add(HITS, snd.thud(.9, 170, 34, .7), b + .52, .9, 0, .5); add(HITS, snd.env(snd.unit(snd.band(snd.white(.4), 700, 5200)), .0008, .05), b + .50, .30, .2, .4)          # değnek kırılır
for note, octave, when, seconds, g in (("D", 2, 0, 7.4, .60), ("A", 2, .1, 7.2, .42), ("F", 3, .3, 3.4, .40), ("Eb", 3, 3.3, 3.8, .42), ("Bb", 3, 3.5, 3.4, .22)): add(DRY, strings(hz(note, octave), seconds, 1.5, 1.8, 900), c - .2 + when, g * .62, 0, .8)
add(DRY, ney([("D", 5, .8, .6), ("Eb", 5, .28, .6), ("D", 5, .32, .6), ("C", 5, .5, .55), ("Bb", 4, .4, .5), ("A", 4, 1.5, .5)]), d - .1, .24, .15, 1.2); add(DRY, choir(hz("A", 4), 3.6, 1., 1.6), d, .09, .2, 1.4)
for i in range(16): add(DRY, snd.ring(1.4, [(hz(R.choice(["D", "A", "Eb", "G"]), 6) * R.choice([1, 2]), 1, .4)]), d + .5 + i * .13 + R.uniform(0, .05), .035, R.uniform(-.8, .8), 1.5)          # ay ışığına dönüşen yazma
# ---------- Hoca: göl karardı
a, b, c, d = (at(n) for n in ("h_genis", "h_vurus", "h_kasik", "h_yuz")); end = at("b_genis"); add(HITS, boom(3.6, 31), a, .8, 0, .35); add(DRY, soften(wind(end - a, 110, 620), .8, 1.2), a, .20, .2, .3); add(DRY, strings(hz("C", 2), end - a, 2., 2., 480), a, .52, 0, .5); add(DRY, choir(hz("G", 3), 4.4), a, .17, 0, .9)
add(HITS, soften(riser(1.), .1, .01), b - .7, .26, 0, .3); add(HITS, snd.at(snd.ring(2.2, [(212, 1, .8), (318, .8, .7), (547, .6, .5), (893, .5, .35), (1490, .3, .2)], .003), snd.thud(.6, 190, 40, .8), 0), b + .42, .85, .1, .6); add(HITS, snd.whoosh(.9, 90, 1300, .45), b + .2, .5, 0, .3)          # dalga kazana çarpar
for i, (f, g) in enumerate(((760, .5), (980, .35), (690, .42))): q = tt(.12); add(DRY, np.sin(2 * np.pi * (f * q + 2600 * q * q)) * np.exp(-q / .028), c + 1.25 + i * .28, .16 * g, .1, 1.6)          # damlalar
for note, octave, when, seconds, g in (("C", 3, 0, 6.6, .4), ("G", 2, .2, 6.4, .46), ("Eb", 3, .5, 3.2, .36), ("D", 3, 3.4, 3.4, .36)): add(DRY, strings(hz(note, octave), seconds, 1.4, 1.8, 820), d - .1 + when, g * .60, 0, .8)
add(DRY, ney([("G", 4, .9, .5), ("Fs", 4, .3, .5), ("G", 4, .3, .5), ("Eb", 4, .6, .5), ("D", 4, 1.3, .45)]), c - .2, .22, -.15, 1.2)
# ---------- Battal: surlar düştü
a, b, c = (at(n) for n in ("b_genis", "b_vurus", "b_yuz")); end = at("siyah"); add(HITS, boom(3.8, 29), a, .9, 0, .35); add(DRY, soften(fire(end - a, .6), .8, .3), a, .17, .25, .1); add(DRY, strings(hz("Bb", 1), end - a + .1, 2., .3, 520), a, .55, 0, .45); add(DRY, choir(hz("Bb", 3), 4.6), a, .19, 0, .9); add(DRY, choir(hz("F", 3), 4.6), a, .15, 0, .9)
for i in range(15): when = b + .05 + i * .085 + R.uniform(0, .03); pan = R.uniform(-.9, .9); add(HITS, snd.whoosh(.22, 900, 5200, .6), when - .12, .11, pan, .15); add(HITS, snd.at(snd.thud(.22, 380, 130, .9), .5 * snd.ring(.3, [(690, 1, .05), (1630, .6, .03)]), 0), when, R.uniform(.16, .36), pan, .35)          # ok yağmuru
add(HITS, snd.thud(1.8, 90, 28, .8), b + 1.15, .8, .2, .5)
for note, octave, when, seconds, g in (("Bb", 2, 0, 5., .46), ("F", 2, .1, 9., .46), ("D", 3, .3, 4.6, .38), ("G", 2, 4.7, 4.6, .42), ("Bb", 3, 4.9, 4.3, .20), ("Eb", 3, 6.8, 2.6, .30)): add(DRY, strings(hz(note, octave), seconds, 1.6, 1.4, 860), c - .1 + when, g * .60, 0, .8)
for i in range(8): add(DRY, snd.thud(.6, 74, 40, .02), c + .5 + i * 1.12, .30 * (1 - i * .07), 0, .15); add(DRY, snd.thud(.5, 66, 38, .02), c + .78 + i * 1.12, .19 * (1 - i * .07), 0, .15)          # yavaşlayan yürek
# ---------- sessizlik, yarık
a, b, c = at("siyah"), at("y_kel"), at("yarik"); m = at("m_dusus"); add(HITS, boom(2.4, 28), a + .05, .55, 0, .4)
for i, name in enumerate(("y_kel", "y_hoca", "y_battal")): add(HITS, braam(hz("D", 2) * 2 ** (i * 2 / 12), 1.6, .5 + .12 * i), at(name), .52, (-.3, .3, 0)[i], .5); add(HITS, boom(1.4, 40), at(name), .40, 0, .2)
add(HITS, riser(m - c + .02), c, .62, 0, .4); add(DRY, choir(hz("D", 4), m - c + .1, 1.8, .06), c, .34, 0, .6); add(DRY, choir(hz("A", 4), m - c + .1, 1.8, .06), c, .26, 0, .6); add(DRY, choir(hz("Eb", 5), m - c + .1, 2.2, .06), c, .16, 0, .6)
for i in range(22): add(HITS, snd.env(snd.unit(snd.band(snd.white(.10), 900, 8000)), .0004, .012), c + (m - c) * (i / 22) ** .6, .10 + .012 * i, R.uniform(-.9, .9), .5)          # gök çatlar
# ---------- Türk Arena
for i, d in enumerate((.0, .42, .84)): add(HITS, boom(2.8, 33 - i), m + d, 1.0, (-.4, .4, 0)[i], .4); add(HITS, snd.thud(1.4, 150, 32, .8), m + d, .8, (-.4, .4, 0)[i], .5); add(HITS, snd.env(snd.unit(snd.band(snd.white(1.4), 300, 6000)), .002, .20), m + d, .30, (-.4, .4, 0)[i], .5)
add(HITS, braam(hz("D", 2), 3.4), m + .84, .85, 0, .5); add(DRY, strings(hz("D", 2), at("n_kazan") - m, .8, 2., 700, 9, .8), m + .9, .46, 0, .4); add(DRY, strings(hz("A", 2), at("n_kazan") - m - .9, 1.4, 1.6, 900, 9, .8), m + 1.6, .34, 0, .4)
for i, name in enumerate(("m_kel", "m_hoca", "m_battal")): add(HITS, drum(.7), at(name), .7, 0, .5); add(DRY, strings(hz(("D", "Eb", "C")[i], 3), 2.2, .5, 1.2, 900), at(name), .30, 0, .7)
u = at("m_ucu"); add(HITS, boom(3.2, 32), u, .45, 0, .4); add(DRY, choir(hz("D", 3), 4.6, 1.2, 1.8), u, .16, 0, .9)
# ---------- kazan: gökten düşer; dizgin, yazmanın ışığı ve son maya içine. Sessizlik. Sonra maya tutar: karanlık hicaz ilk kez majöre açılır.
k, d, y, h, i, g, end = (at(n) for n in ("n_kazan", "n_dizgin", "n_yazma", "n_maya", "n_icten", "n_isik", "ad")); copper = [(212, 1, 1.5), (318, .8, 1.3), (547, .6, .9), (893, .5, .6), (1490, .3, .35)]
add(DRY, soften(wind(i - k + 1.1, 120, 620), .8, .6), k - .3, .13, .1, .3); add(HITS, snd.whoosh(.46, 300, 2600, .85), k, .34, 0, .3)
add(HITS, snd.at(snd.ring(3.2, copper, .003), snd.thud(1.1, 150, 34, .8), 0), k + .46, 1.0, .05, .8); add(HITS, boom(2.6, 34), k + .46, .5, 0, .4); add(HITS, snd.ring(1.4, copper, .003), k + .70, .34, .05, .7); add(HITS, snd.ring(1., copper, .003), k + .84, .18, .05, .6)
for j in range(6): add(HITS, snd.ring(.6, [(f * 1.01, a, q * .4) for f, a, q in copper], .004), k + 1.02 + j * .17 * (1 - .05 * j), .13 * .72 ** j, .1, .5)          # sallanıp durur
add(DRY, strings(hz("D", 2), i - d + 1.2, 1.4, .5, 480), d - .3, .42, 0, .5)
for note, octave, when, seconds, power in (("A", 2, d - .2, 2.7, .32), ("F", 3, d, 2.5, .24), ("Bb", 2, y - .3, 3.1, .34), ("F", 3, y - .1, 2.9, .22), ("D", 4, y + .5, 2.4, .12), ("G", 2, h - .3, 4.9, .34), ("Bb", 3, h, 4.4, .20), ("Eb", 3, h + 1.4, 3.1, .22)): add(DRY, strings(hz(note, octave), seconds, 1.1, 1.3, 840), when, power * .74, 0, .9)
add(DRY, ney([("A", 4, .7, .5), ("Bb", 4, .25, .5), ("A", 4, .3, .5), ("G", 4, .9, .44)]), d + .15, .20, -.1, 1.3); add(DRY, ney([("D", 5, .7, .5), ("Eb", 5, .25, .5), ("D", 5, .3, .5), ("C", 5, .4, .46), ("Bb", 4, .9, .44)]), y + .25, .20, .12, 1.4)
add(HITS, snd.env(snd.unit(snd.band(snd.white(.25), 700, 4200)), .002, .05), d + 1.05, .10, -.1, .4); add(HITS, snd.at(snd.ring(1.1, [(f * 1.12, a, q * .5) for f, a, q in copper], .003), snd.thud(.4, 260, 90, .7), 0), d + 1.60, .34, .05, .7)          # dizgin kazana düşer
for j in range(15): add(DRY, snd.ring(1.4, [(hz(R.choice(["D", "A", "Fs", "G"]), 6) * R.choice([1, 2]), 1, .4)]), y + .35 + j * .13 + R.uniform(0, .05), .034, R.uniform(-.7, .7), 1.5)          # avuçtaki ışık
add(DRY, snd.ring(2.4, [(hz("D", 5), 1, 1.1), (hz("A", 5), .6, .9), (hz("D", 6), .4, .6)], .01), y + 2.28, .13, 0, 1.4)
for j, f in enumerate((760, 980, 690, 860)): q = tt(.12); add(DRY, np.sin(2 * np.pi * (f * q + 2600 * q * q)) * np.exp(-q / .028), h + (.80, .97, 1.17, 1.40)[j], .07, .1, 1.6)          # maya damlaları
for j in range(3): add(DRY, snd.thud(.6, 72, 40, .02), h + 1.3 + j * 1.15, .22, 0, .15); add(DRY, snd.thud(.5, 64, 38, .02), h + 1.56 + j * 1.15, .14, 0, .15)          # yürek
add(HITS, snd.thud(.9, 78, 38, .04), i + 1.16, .75, 0, .5); add(DRY, snd.ring(2.2, [(212, 1, 1.2), (318, .6, 1.)], .03), i + 1.18, .16, 0, 1.2)          # sessizlikten sonra kazanın içinden tek atış
L = i + 1.45; add(DRY, soften(riser(g - L + .1), .3, .02), L, .22, 0, .4)
for note, octave, late, power in (("D", 3, 0, .42), ("A", 3, .15, .36), ("D", 4, .35, .30), ("Fs", 4, .6, .30), ("A", 4, .9, .22)): add(DRY, strings(hz(note, octave), end - L - late + .4, 1.5, .5, 1500, 9, .9), L + late, power * .85, 0, .8)
for note, octave, late, power in (("D", 4, .5, .30), ("Fs", 4, .8, .24), ("A", 4, 1.1, .22)): add(DRY, choir(hz(note, octave), end - L - late + .4, 1.4, .5), L + late, power, 0, .9)
add(HITS, boom(3.6, 30), g + .12, 1.0, 0, .5); add(HITS, braam(hz("D", 2), 3.6), g + .12, .62, 0, .6); add(HITS, snd.env(snd.unit(snd.band(snd.white(2.4), 400, 7000)), .01, .45), g + .12, .26, 0, .6); add(HITS, snd.ring(3., copper, .004), g + .12, .40, .05, .9)          # ışık fışkırır
for j, w in enumerate((1.05, 1.65, 2.15, 2.55, 2.85, 3.08, 3.26)): add(HITS, drum(.55 + .06 * j), g + w, .62, 0, .5)
add(DRY, ney([("D", 5, .5, .6), ("E", 5, .3, .6), ("Fs", 5, .9, .6), ("A", 5, 1.3, .55)]), g + .5, .24, .1, 1.3); add(HITS, soften(riser(2.2), .3, .01), end - 2.2, .55, 0, .4)
# ---------- ad
b = at("ad"); add(HITS, boom(4.6, 27), b + .25, 1.05, 0, .5); add(HITS, braam(hz("D", 2), 4.4), b + .25, .55, 0, .7); add(HITS, snd.env(snd.unit(snd.band(snd.white(3.2), 400, 7000)), .05, .70), b + .2, .14, 0, .7)
for name, octave, g in (("D", 3, .4), ("A", 3, .34), ("D", 4, .28), ("Fs", 4, .18), ("A", 4, .16)): add(DRY, strings(hz(name, octave), 4.4, .3, 3.2, 1500), b, g * .6, 0, .6); add(DRY, choir(hz(name, octave), 4.4, .9, 3.0), b, g * .5, 0, .8)
# ---------- şaka: müzik susar, tek kaşık vuruşu
pot = snd.ring(1.6, [(212, 1, .5), (318, .8, .45), (547, .6, .35), (893, .5, .25)], .003); b = at("saka"); add(DRY, soften(wind(long("saka"), 200, 700), .6, .8), b, .05, 0, .3); add(HITS, pot, b + 3.35, .42, .1, .9)
for i, (name, octave) in enumerate((("D", 4), ("Eb", 4), ("Fs", 4))): q = tt(.5); add(HITS, play(rich(hz(name, octave), 2200, 30), hz(name, octave), .5) * np.exp(-q / .09), b + .15 + i * .22, .16, -.2, .7)

# ---------- konuşma
SPEECH = np.zeros(N)
for name, (first, n, place, line_) in T.items():
    if not line_: continue
    with wave.open("%s/replik_%s.wav" % (WORDS, line_[0]), "rb") as f: x = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float) / 32768
    level = dict(evren=1.05, meydan=1.75, battal=1.3, tutarsa=1.05).get(line_[0], .95); when = first / plan.FPS + line_[1]; add(VOICE, x, when, level, 0, .16 if line_[0] not in ("evren", "meydan") else .30); i = int(when * SR); SPEECH[i:i + len(x)] += np.abs(x); said = np.flatnonzero(np.abs(x) > .02); SPEECH[i + said[0]:i + said[-1]] += .035          # suskunlukta da müzik alçak kalır
# ---------- iç çekişler: yalnız şakada, geride duran ikisi. Karakterin kendi sesinden kayıt (ic_<ad>.wav) varsa o, yoksa yalnız nefes
def sigh(who, when, power, pan=0., wet=.22):
    v = dict(ses.VOICE[who], shake=.25 if who == "keloglan" else .06); path = "%s/ic_%s.wav" % (WORDS, who); add(VOICE, ses.air(plan.IN, True, v, .55), when, power, pan, wet); x = ses.air(plan.OUT, False, v, 1.)
    if os.path.exists(path):
        with wave.open(path, "rb") as f: y = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float) / 32768
        x = x * .45; n = max(len(x), len(y)); x = np.pad(x, (0, n - len(x))) + np.pad(y, (0, n - len(y))) * .55
    add(VOICE, x, when + plan.IN + .15, power, pan, wet); i = int((when + plan.IN) * SR); SPEECH[i:i + len(x)] += np.abs(x) * .5


sigh("battal", at("saka") + 2.4, .85, .25); sigh("keloglan", at("saka") + 2.2, .85, -.25)

# ---------- yankı, konuşmanın altında kısılan müzik, son doyum
t = tt(3.6); tail = np.stack([R.standard_normal(len(t)), R.standard_normal(len(t))]) * np.exp(-t / .75) * np.minimum(1, t / .012); tail = np.stack([snd.band(x, 170, 5200) for x in tail]); tail /= np.sqrt((tail ** 2).sum(1, keepdims=True)); size = N + len(t); room = np.fft.irfft(np.fft.rfft(WET, size) * np.fft.rfft(tail, size), size)[:, :N]
n = int(.18 * SR); speaking = np.convolve(SPEECH, np.ones(n) / n, "same"); duck = 1 - .52 * np.clip(speaking / .05, 0, 1); duck = np.convolve(duck, np.hanning(n) / np.hanning(n).sum(), "same")
music = (DRY * 1.0 + room * .75) * duck + HITS * (1 - .55 * (1 - duck) / .52); mix = np.stack([snd.band(x, 24, 17000, .4) for x in music * .62 + VOICE * .80]); peak = np.abs(mix).max(0); n = int(.012 * SR); hold = np.max(np.stack([np.roll(peak, k) for k in range(-n, n, 24)]), 0); gain = np.minimum(1, .84 / np.maximum(hold, 1e-6)); gain = np.convolve(gain, np.hanning(2 * n) / n, "same"); mix = np.tanh(mix * gain * 1.08) / np.tanh(1.08) * .97; mix = mix[:, :int(LENGTH * SR)]; k = int(.3 * SR); mix[:, -k:] *= np.linspace(1, 0, k)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with wave.open(OUT, "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(mix.T, -1, 1) * 32767).astype("<i2").tobytes())
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print("sure %.1f sn, tepe %.2f" % (mix.shape[1] / SR, np.abs(mix).max()))
for name, (first, n, _, line_) in T.items():
    a, b = int(first / plan.FPS * SR), int((first + n) / plan.FPS * SR); talk = VOICE[:, a:b] * .80; print("%-9s %6.1f dB%s" % (name, db(mix[:, a:b]), "   konusma %.1f, muzik %.1f" % (db(talk), db(music[:, a:b] * .62)) if line_ else ""))
