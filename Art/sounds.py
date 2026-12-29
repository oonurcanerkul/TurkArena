"""Bütün sesler sıfırdan sentezlenir, kayıt ya da hazır örnek kullanılmaz.
Kullanım: python sounds.py <çıktı klasörü>
ONLY=Kazan,Duduk ortam değişkeni yalnız o dosyaları yazar."""
import sys, os, wave
import numpy as np
SR = 48000; OUT = sys.argv[1]; R = np.random.default_rng(1453); ONLY = [n for n in os.environ.get("ONLY", "").split(",") if n]


def band(x, lo, hi, soft=.25):
    f = np.fft.rfft(x); k = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)
    g = 1 / (1 + (lo / k) ** (2 / soft)) / (1 + (k / hi) ** (2 / soft)); return np.fft.irfft(f * g, len(x))


def t(s): return np.arange(int(s * SR)) / SR
def white(s): return R.standard_normal(int(s * SR))
def env(x, a, d): n = len(x) / SR; q = t(n)[:len(x)]; return x * np.minimum(1, q / a) * np.exp(-np.maximum(0, q - a) / d)
def at(base, x, s):
    i = int(s * SR); n = min(len(x), len(base) - i); base[i:i + n] += x[:n]; return base
def unit(x): return x / (np.abs(x).max() + 1e-9)


def ring(s, modes, detune=.0):
    q = t(s); return unit(sum(a * np.sin(2 * np.pi * f * (1 + detune * R.uniform(-1, 1)) * q + R.uniform(0, 6)) * np.exp(-q / d) for f, a, d in modes))


def sweep(s, f0, f1, d): q = t(s); f = f1 + (f0 - f1) * np.exp(-q / d); return np.sin(2 * np.pi * np.cumsum(f) / SR)


def whoosh(s, lo, hi, peak):
    n = white(s); q = t(s) / s; out = np.zeros_like(n); g = np.exp(-((q - peak) / .17) ** 2)
    for i in range(8):                                 # hızla yükselip alçalan bant
        c = lo * (hi / lo) ** (i / 7); out += band(n, c * .7, c * 1.4) * np.exp(-((g - i / 7) / .22) ** 2)
    return unit(out * g)


def thud(s, f0, f1, click):
    x = env(sweep(s, f0, f1, .03), .001, s * .28) + .55 * env(unit(band(white(s), 60, 900)), .001, .035) + click * env(unit(band(white(s), 1500, 6500)), .0005, .010); return unit(np.tanh(1.8 * x))


def save(name, x, peak=.8, loop=False):
    if ONLY and name not in ONLY: return
    x = np.atleast_2d(x) if x.ndim == 2 else x[None]
    x = x - x.mean(1, keepdims=True); x = x / np.abs(x).max() * peak
    if loop:                                            # sonu başına yedirilir, döngü çıtlamaz
        n = SR; w = np.sqrt(np.linspace(0, 1, n)); h = x[:, :n] * w + x[:, -n:] * w[::-1]; x = np.concatenate([h, x[:, n:-n]], 1)
    else: k = 480; x[:, -k:] *= np.linspace(1, 0, k)
    with wave.open(f"{OUT}/{name}.wav", "wb") as f:
        f.setnchannels(x.shape[0]); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x.T * 32767).astype("<i2").tobytes())
    print(f"{name:18s} {x.shape[1] / SR:5.2f} sn  tepe {np.abs(x).max():.2f}  rms {np.sqrt((x ** 2).mean()):.3f}")


STEEL = [(1180, 1, .55), (1873, .8, .42), (2741, .7, .33), (3920, .5, .22), (5230, .35, .15), (7110, .2, .08)]
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save("Light", whoosh(.26, 500, 3200, .45), .5); save("Heavy", whoosh(.48, 220, 1900, .55), .65); save("Dodge", whoosh(.30, 350, 1500, .35), .4)
    save("Hit", thud(.32, 210, 62, .5), .85)
    save("HitHeavy", thud(.6, 170, 38, .7) + .25 * env(unit(band(white(.6), 200, 2500)), .002, .12), .95)
    save("Block", at(thud(.35, 320, 120, .8), .35 * ring(.3, [(410, 1, .05), (987, .7, .035), (1630, .4, .02)]), 0), .75)
    save("Parry", at(ring(1.1, STEEL, .004), env(unit(band(white(.08), 2500, 9000)), .0005, .012), 0), .7)
    save("Skill", at(whoosh(.9, 140, 1400, .4) * .8, ring(.7, [(196, 1, .3), (294, .7, .25), (392, .5, .2)]) * .5, .18), .7)
    drum = thud(1.4, 130, 46, .35); save("Special", at(at(drum.copy(), drum[:SR] * .8, .28), whoosh(.9, 90, 900, .6) * .5, .1), .95)
    save("Ko", at(thud(1.6, 120, 30, .4), env(unit(band(white(1.3), 90, 700)), .01, .3) * .4, .05), .95)
    crash = at(thud(1.8, 90, 28, .8), env(unit(band(white(1.6), 150, 4200)), .003, .28) * .7, .01)
    for _ in range(26): crash = at(crash, thud(.12, R.uniform(300, 900), 180, 1) * R.uniform(.05, .22), R.uniform(.08, 1.3))
    save("Crash", crash, .95)
    for i in range(4): save(f"Step{i + 1}", env(unit(band(white(.16), 180, 2600)), .002, .022) * .8 + env(sweep(.16, 150, 80, .02), .001, .03) * .5, .35)
    for i in range(2):
        x = env(unit(band(white(.5), 600, 5200)), .006, .07)
        for _ in range(9): q = t(.05); f = R.uniform(700, 1700); x = at(x, np.sin(2 * np.pi * (f * q + 4000 * q * q)) * np.exp(-q / .012) * R.uniform(.08, .3), R.uniform(.03, .4))
        save(f"Splash{i + 1}", x, .5)
    shut = np.zeros(int(.9 * SR))                       # kepenk şakırtısı
    for i in range(15): shut = at(shut, ring(.2, [(R.uniform(380, 620), 1, .035), (R.uniform(1100, 1500), .6, .025), (R.uniform(2300, 3100), .4, .015)]) * np.exp(-i / 5), i * .042 + R.uniform(0, .012))
    save("Shutter", shut, .6)
    def gull(f, s):
        q = t(s); p = f * (1 + .35 * np.sin(np.pi * np.minimum(1, q / s * 1.15)) - .2 * q / s) * (1 + .012 * np.sin(2 * np.pi * 38 * q)); ph = 2 * np.pi * np.cumsum(p) / SR
        return unit(sum(np.sin(k * ph) / k ** .8 for k in range(1, 7))) * np.sin(np.pi * q / s) ** .6
    g = np.zeros(int(2.6 * SR))
    for a, f, s, v in ((0, 780, .42, 1), (.36, 820, .30, .9), (.68, 800, .26, .8), (.98, 760, .24, .7), (.5, 690, .5, .35), (1.4, 720, .45, .4)): g = at(g, gull(f, s) * v, a)
    save("Gulls", band(g, 500, 6000), .4)
    save("Thunder", np.tanh(2 * unit(env(band(white(6), 22, 170), .08, 1.7) * (1 + .7 * band(white(6), .5, 5) / .02 * .02))), .9)
    # davul ve zurna: kısa, özgün ezgiler
    def dum(v=1.): return at(thud(.9, 118, 52, .25) * v, env(unit(band(white(.3), 90, 500)), .002, .05) * .3 * v, 0)
    def tek(v=1.): return env(unit(band(white(.09), 900, 5200)), .0006, .016) * .55 * v + 0 * t(.09)
    def davul(total, beat, pattern, bars):
        o = np.zeros(int(total * SR))
        for b in range(bars):
            for i, c in enumerate(pattern):
                if c != ".": at(o, dum() if c == "D" else dum(.55) if c == "d" else tek() if c == "T" else tek(.55), (b * len(pattern) + i) * beat)
        return o
    def zurna(notes, beat, base=440.):
        o, p, ph0 = np.zeros(int((sum(d for _, d in notes) * beat + .5) * SR)), 0., 0.
        prev = None
        for cents, d in notes:
            L = d * beat; q = t(L); f = base * 2 ** (cents / 1200)
            if prev is None: prev = f
            g = f + (prev - f) * np.exp(-q / .022); g = g * (1 + .010 * np.sin(2 * np.pi * 5.8 * q) * np.minimum(1, q / .22)); ph = ph0 + 2 * np.pi * np.cumsum(g) / SR; ph0 = ph[-1]; prev = f
            y = sum(a * np.sin(k * ph) for k, a in ((1, .45), (2, .8), (3, 1), (4, .75), (5, .6), (6, .35), (7, .25), (8, .15), (9, .1)))
            at(o, y * (.82 + .18 * np.exp(-q / .05)) * np.minimum(1, np.minimum(q / .008, (L - q) / .018 + .02)), p); p += L
        return unit(band(o, 420, 7000)) + .05 * unit(band(R.standard_normal(len(o)) * (np.abs(o) > 0), 2000, 7000))
    HICAZ = [0, 100, 390, 498, 702, 800, 996, 1200]
    mel = lambda *a: [(HICAZ[i], d) for i, d in a]
    b = .17
    x = davul(3.6, b, "D.tkD.T.".replace("k", "t"), 2); save("Davul", at(x, zurna(mel((4, 2), (3, 1), (4, 1), (5, 1), (4, 1), (3, 1), (2, 1), (1, 2), (2, 1), (1, 1), (0, 4)), b) * .42, 0), .85)
    x = davul(4.6, .15, "D.TtD.T.", 3); save("Zafer", at(x, zurna(mel((4, 1), (5, 1), (6, 1), (7, 3), (6, 1), (5, 1), (4, 2), (5, 1), (4, 1), (3, 1), (2, 1), (3, 2), (2, 1), (1, 1), (0, 5)), .15, 466.) * .42, 0), .85)
    save("DavulTek", davul(1.4, .16, "D.tD", 1), .85)
    mehter = davul(5.4, .33, "D..tD.T.", 2); save("Mehter", at(mehter, zurna(mel((0, 2), (3, 2), (4, 3), (3, 1), (2, 2), (1, 2), (0, 3)), .33, 392.) * .36, 0), .9)
    # Osmanlı tokadı: ıslak şaklama, ardından derin yankı
    slap = env(unit(band(white(1.6), 700, 7500)), .0004, .016) + .7 * env(unit(band(white(1.6), 250, 1500)), .0008, .05); slap = at(slap, thud(1.2, 190, 34, .3) * .8, .002)
    for d, v in ((.11, .30), (.23, .18), (.37, .11), (.55, .06)): at(slap, env(unit(band(white(.4), 400, 3000)), .003, .05) * v, d)
    save("Slap", np.tanh(1.8 * slap), .98)
    save("Musket", np.tanh(2.2 * at(env(unit(band(white(1.8), 60, 5000)), .0004, .06) + .35 * env(unit(band(white(1.8), 60, 700)), .01, .4), thud(.5, 150, 40, 1), 0)), .95)
    save("Bell", ring(3, [(523, 1, 1.1), (1318, .6, .7), (2210, .35, .4), (3390, .2, .25)], .002), .45)
    L = 13.                                             # döngüler: 12 sn
    def air(lo, hi, depth):
        o = []
        for c in range(2):
            m = band(white(L), .05, .5); m = 1 + depth * m / np.abs(m).max(); o.append(band(white(L), lo, hi) * m)
        return np.stack(o) / np.std(o)
    def drops(rate, lo, hi):
        o = np.zeros((2, int(L * SR)))
        for _ in range(int(rate * L)):
            q = t(.09); f = R.uniform(lo, hi); d = np.sin(2 * np.pi * (f * q + f * 5 * q * q)) * np.exp(-q / .014); p = R.uniform(.2, .8); a = R.uniform(0, L - .1); v = R.uniform(.2, 1)
            at(o[0], d * v * p, a); at(o[1], d * v * (1 - p), a)
        return o
    save("AmbGalata", air(70, 420, .6) * .5 + air(900, 2600, .5) * .06 + drops(2.2, 700, 1900) * 1.2, .35, True)
    save("AmbBazaar", air(55, 240, .3) * .5 + air(300, 900, .8) * .10 + drops(.4, 1500, 2600) * .5, .28, True)
    save("AmbTravertines", air(400, 5200, .25) * .4 + air(90, 300, .6) * .3 + drops(16, 500, 1700) * .7, .38, True)
    save("AmbBridge", air(45, 260, .9) * .8 + air(600, 1900, .95) * .3 + air(2500, 9000, .3) * .16, .5, True)
    # --- Nasreddin Hoca: bakır kazan, düdük, nal (eşeğin anırması gerçek kayıt: Art/esek_ses.py)
    copper = [(318, 1, .52), (512, .8, .42), (861, .9, .34), (1290, .7, .27), (1874, .55, .19), (2650, .4, .13), (3720, .3, .08)]
    save("Kazan", at(ring(1.4, copper, .004), env(unit(band(white(.06), 1800, 8000)), .0004, .008) * .8, 0), .75)
    low = [(f * .56, a, d * .8) for f, a, d in copper]; save("KazanYer", at(at(ring(1.3, low, .004) * .7, thud(.5, 150, 55, .6), 0), ring(.5, low, .01) * .3, .085), .7)
    q = t(.62); trill = .5 + .5 * np.tanh(4 * np.sin(2 * np.pi * 19 * q)); f = 1560 * (1 + .13 * trill) * (1 - .06 * np.exp(-q / .03)); ph = 2 * np.pi * np.cumsum(f) / SR; blow = np.minimum(1, q / .018) * np.minimum(1, (.62 - q) / .09)
    save("Duduk", at((np.sin(ph) + .28 * np.sin(2 * ph) + .10 * np.sin(3 * ph)) * blow * .8 + unit(band(white(.62), 1300, 6500)) * blow * .16, whoosh(.55, 120, 1100, .3) * .55, .04), .6)
    for i in range(2): save(f"Nal{i + 1}", at(ring(.14, [(610 + 90 * i, 1, .020), (1180 + 130 * i, .8, .013), (2150, .45, .008)], .02) * .8 + env(unit(band(white(.14), 700, 4200)), .0004, .009) * .7 + env(sweep(.14, 160, 90, .02), .001, .03) * .5, env(unit(band(white(.05), 900, 5000)), .0004, .006) * .25, .022), .45)
    # --- Battal Gazi: kalkan ve at
    plank = [(188, 1, .075), (311, .8, .060), (524, .55, .042), (846, .35, .028)]; boss = [(742, 1, .16), (1386, .6, .12), (2210, .4, .08), (3470, .22, .05)]
    def knock(v=1., iron=.3): return (at(at(thud(.5, 230, 92, .7), ring(.5, plank, .01) * .7, 0), ring(.5, boss, .006) * iron, .002) + env(unit(band(white(.5), 1600, 7000)), .0004, .007) * .35) * v
    save("Kalkan", knock(1., .42), .8)
    save("KalkanVur", at(at(np.zeros(int(1.9 * SR)), knock(.85), .78), knock(1., .38), 1.20), .75)                     # iki vuruşun anı Art/moves_battal.py: KNOCK
    s = 1.45; q = t(s); w = band(white(s), .5, 9); w = w / np.abs(w).max(); fall = np.interp(q / s, [0, .10, .32, .70, 1], [620, 1180, 1020, 640, 380]); beat = 11.5 - 3 * q / s; shake = np.sin(2 * np.pi * np.cumsum(beat) / SR); f = fall * (1 + .085 * shake * np.minimum(1, q / .18) + .03 * w); ph = 2 * np.pi * np.cumsum(f) / SR          # kişneme: tizden pese titreyerek iner
    y = sum(np.sin(k * ph) * sum(g * np.exp(-((k * f - c) / b) ** 2) for c, b, g in ((1050, 520, 1), (2300, 700, .7), (3600, 800, .35))) for k in range(1, 12)); y = unit(y) * (.72 + .28 * shake) * (1 + .35 * np.sin(2 * np.pi * 71 * q) * np.interp(q / s, [0, .5, 1], [.2, .6, 1])) + .22 * unit(band(white(s), 900, 5200)) * np.interp(q / s, [0, .3, 1], [.5, .6, 1]); neigh = y * np.minimum(1, q / .05) * np.minimum(1, (s - q) / .35) ** 1.3
    save("Kisneme", at(at(np.zeros(int(2.1 * SR)), drum * .8, 0), np.tanh(1.4 * unit(neigh)) * .75, .30), .85)
    # --- vuruş anına oturan kısa sesler: en gür anları ArenaGameMode.cpp içindeki SavurPeak ve HeavyPeak ile aynı olmalı
    save("Savur", whoosh(.30, 420, 2900, .40), .55)                                            # en gür anı .14 sn
    save("Vurgu", drum, .8)
    whirr = np.zeros(int(.30 * SR))
    for a, v in ((.00, .55), (.10, 1.)): at(whirr, whoosh(.16, 700, 2600, .5) * v, a)          # sapan iki kez döner, .26'da bırakılır
    save("SapanDon", whirr, .38)
    save("SapanAt", at(env(unit(band(white(.26), 1500, 8500)), .0004, .011) + .5 * env(unit(band(white(.26), 500, 1800)), .0006, .022), whoosh(.24, 900, 4200, .2) * .45, .01), .6)
    save("KazanAl", at(np.zeros(int(.9 * SR)), at(ring(.8, copper, .006) * .5, env(unit(band(white(.05), 900, 4500)), .0006, .010) * .6, 0), .035), .42)          # iki kulp avuca oturur
    save("KalkanKur", at(at(np.zeros(int(.6 * SR)), whoosh(.18, 200, 1200, .5) * .3, 0), knock(.9, .22), .105), .6)                                       # Art/moves_battal.py: wall, .11'de yere kurulur
    hoof = lambda v: (thud(.22, 175, 62, .35) * .8 + env(unit(band(white(.22), 500, 3600)), .0005, .012) * .5) * v; gait = np.zeros(int(.40 * SR))
    for a, v in ((0, 1.), (.062, .7), (.128, .85)): at(gait, hoof(v), a)                       # dörtnalın üç vuruşu, taşta
    save("Dortnal", gait, .7)
    save("Ok", at(thud(.3, 420, 150, .9) * .8, ring(.28, [(236, 1, .055), (471, .5, .035)], .02) * .35 * (1 + .6 * np.sin(2 * np.pi * 38 * t(.28))), .004), .5)
    staff = np.zeros(int(1.75 * SR))
    for a, v in ((.375, .7), (.575, 1.), (.775, .8)): at(staff, whoosh(.24, 380, 2300, .5) * v, a - .12)          # Art/moves_keloglan.py: intro, değneğin yarım turları
    save("DegnekCevir", at(staff, thud(.22, 260, 130, .5) * .55, 1.31), .5)                    # omzuna oturur
    # --- menü: ahşap tıkırtısı ve altın çınlaması
    save("MenuGez", env(unit(band(white(.09), 900, 3800)), .0004, .009) + .7 * thud(.09, 620, 380, .3), .32)
    save("MenuSec", at(at(np.zeros(int(.7 * SR)), thud(.16, 300, 130, .4) * .8, 0), ring(.6, [(1318, 1, .16), (1976, .55, .12), (2637, .35, .08), (3951, .18, .05)], .002) * .30, .012), .5)
