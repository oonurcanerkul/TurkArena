"""Menü müziği. Beste bizim; her nota gerçek çalgı kaydından çalınır (Art/calgi.py, hepsi CC0).
<Blender>/5.3/python/bin/python.exe Art/menu_muzik.py <calgi.npz> <çıktı.wav> [hat klasörü]
Kırk ölçü, dakikada 77 vuruş, La minör (N küçük çarpanlı seçildi: evrişim on kat hızlı). Karışım halka gibi sarılır: sonu başına dikişsiz bağlanır.
Hatları yapay kurmak denendi, "yapay" duyuldu: çalgı sesi hesapla üretilmez."""
import os
import sys
import wave

import numpy as np

BANK, OUT = sys.argv[1:3]; STEMS = sys.argv[3] if len(sys.argv) > 3 else None
SR = 48000; R = np.random.default_rng(1071); BARS = 40; N = 2 ** 13 * 3 ** 6; BEAT = N / SR / (BARS * 4); STEP = BEAT / 4; BAR = BEAT * 4; LINES = {}
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(name): return 12 * (int(name[-1]) + 1) + NOTE[name[0]] + (1 if "#" in name else 0)
def band(x, lo, hi, order=4):
    n = 1 << int(np.ceil(np.log2(x.shape[-1] + 2000))); f = np.fft.rfft(x, n); k = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); return np.fft.irfft(f / np.sqrt(1 + (lo / k) ** order) / np.sqrt(1 + (k / hi) ** order), n)[..., :x.shape[-1]]


# ---------- çalgı kayıtları: her çalgı için (perde, güç katı, ses) listesi
KIT = {}
with np.load(BANK) as box:
    for i, row in enumerate(box["rows"]):
        kind, base, vel, f, top = str(row).split("|"); KIT.setdefault(kind, []).append((69 + 12 * np.log2(float(f) / 440) if float(f) else 0., int(vel), base, box["x%d" % i].astype(np.float32) / 32000))
KIT["bas"] = [k for k in KIT["bas"] if k[1] == 3 or k[2].split("_")[2] in ("A1", "D1", "C1")]          # öteki hafif çekişler hırıltılı
TURN = {}


def pick(kind, pitch, vel):
    """En yakın perdenin kaydı. Aynı nota art arda gelince komşu kayda geçer: makine gibi yinelenmez."""
    near = sorted((abs(p - pitch) + (0 if v == vel else 2.5 if kind == "saz" else .6), i) for i, (p, v, _, _) in enumerate(KIT[kind])); key = (kind, round(pitch)); TURN[key] = TURN.get(key, -1) + 1; first = near[0]; other = [n for n in near[1:3] if n[0] < 2.2]
    return KIT[kind][(other[0] if other and TURN[key] % 2 else first)[1]]


def play(kind, pitch, long_, vel=3, skip=0., slide=0., fade=.06, rise=.004, shift=0.):
    """slide: nota, önceki notaya doğru bu kadar yarım sesten başlayıp yerine kayar. skip: kaydın başındaki yavaş giriş atlanır."""
    base, _, _, x = pick(kind, pitch, vel); n = int((long_ + fade) * SR); q = np.arange(n) / SR; rate = 2 ** ((pitch + shift - base + slide * np.exp(-q / .045)) / 12); at = skip * SR + np.cumsum(rate) - rate[0]; ok = at < x.shape[1] - 3; at = at[ok]; q = q[ok]; i = np.maximum(at.astype(np.int32), 1); u = (at - i).astype(np.float32); s = i[0] - 1; x = x[:, s:i[-1] + 3]; i -= s
    a, b, c, d = x[:, i - 1], x[:, i], x[:, i + 1], x[:, i + 2]; y = b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a))); return y * (np.minimum(1, q / rise) * np.clip((q[-1] - q) / fade, 0, 1)).astype(np.float32)


def put(line, x, when, gain=1., pan=0., wet=0.):
    dry, room = LINES.setdefault(line, (np.zeros((2, N)), np.zeros((2, N)))); x = np.atleast_2d(x); i = int(round(when * SR)) % N; y = x * (np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]]) * gain); n = min(x.shape[1], N - i)
    for bus, share in ((dry, 1.), (room, wet)):
        if share: bus[:, i:i + n] += y[:, :n] * share; bus[:, :y.shape[1] - n] += y[:, n:] * share


def bar(i): return i * BAR
def smooth(x, n): c = np.cumsum(np.pad(x, (n // 2 + 1, n - n // 2), "edge")); return (c[n:] - c[:-n])[:len(x)] / n
SWAY = np.cumsum(R.normal(0, 1, BARS * 4 + 1)); SWAY = np.convolve(np.r_[SWAY, SWAY[:3]] - np.linspace(SWAY[0], SWAY[-1], len(SWAY) + 3), np.ones(4) / 4, "valid"); SWAY *= .016 / np.abs(SWAY).max()
def free(when, much=1.):
    """İnsan eli: tempo cümle içinde yavaşça ileri geri salınır, her nota ayrıca birkaç milisaniye oynar."""
    return when + much * np.interp((when / BEAT) % (BARS * 4), np.arange(len(SWAY)), SWAY) + R.normal(0, .009 * much)
def human(power, much=.09): return float(np.clip(power * R.uniform(1 - much, 1 + much), 0, 1.1))


# ---------- saz: çift tel (ikinci tel biraz geç ve hafif akortsuz)
def pluck(note, when, power, long_, line="saz", pan=-.10, wet=.22, before=None):
    p = midi(note) if isinstance(note, str) else note; when = free(when); power = human(power, .22); vel = 3 if power > .50 + R.uniform(-.08, .08) else 2
    if before: put(line, play("saz", midi(before), .09, vel, fade=.03), when - .075, power * .34, pan, wet)          # çarpma
    put(line, play("saz", p, long_, vel, fade=.12), when, power * .46, pan - .10, wet); put(line, play("saz", p + .055, long_, vel, fade=.12), when + R.uniform(.007, .014), power * .27, pan + .22, wet)


def strum(notes, when, power, long_, down=True):
    for k, note in enumerate(notes if down else notes[::-1]): pluck(note, when + k * .013, power * (1. - .06 * k), long_, "saz", (-.25, 0., .25)[k % 3], .25)


# ---------- ezgiler: (perde ya da None, vuruş)
THEME = [("E5", 1.5), ("D5", .25), ("E5", .25), ("C5", 1), ("A4", 1), ("C5", .5), ("D5", .5), ("C5", .5), ("B4", .5), ("A4", 2),
         ("D5", 1.5), ("C5", .25), ("D5", .25), ("F5", 1), ("D5", 1), ("E5", 3), (None, 1),
         ("E5", 1.5), ("D5", .25), ("E5", .25), ("C5", 1), ("A4", 1), ("C5", .5), ("D5", .5), ("E5", .5), ("F5", .5), ("E5", 1), ("D5", 1),
         ("B4", 1.5), ("D5", .25), ("C5", .25), ("B4", 1), ("G#4", 1), ("A4", 3), (None, 1)]
CHORUS = [("E5", 1), ("A5", 2), ("G5", .5), ("A5", .5), ("G5", 1.5), ("F5", .5), ("D5", 1), ("B4", 1), ("C5", 1), ("F5", 2), ("E5", .5), ("F5", .5), ("E5", 2), ("D5", .5), ("C5", .5), ("B4", 1),
          ("C5", .5), ("E5", .5), ("A5", 2), ("B5", .5), ("C6", .5), ("B5", 1.5), ("A5", .5), ("G5", 1), ("D5", 1), ("A5", 1), ("G5", .5), ("F5", .5), ("E5", 1), ("C5", 1), ("B4", 1), ("E5", 1), ("D5", .5), ("C5", .5), ("B4", 1)]
VERSE = "Am F Dm E Am F E Am".split(); HIGH = "Am G F E Am G F E".split()
PLAN = "Am Am F E".split() + VERSE + VERSE + HIGH + "Am E Dm E".split() + VERSE
ARP = {"Am": "A3 E4 A4 C5 B4", "F": "F3 C4 F4 A4 G4", "Dm": "D3 A3 D4 F4 E4", "E": "E3 B3 E4 G#4 F4", "G": "G3 D4 G4 B4 A4"}
ROOT = {"Am": ("A1", "E2"), "F": ("F1", "C2"), "Dm": ("D2", "A1"), "E": ("E1", "B1"), "G": ("G1", "D2")}
PAD = {"Am": "A2 E3 C4", "F": "F2 C3 A3", "Dm": "D3 A3 F4", "E": "E2 B2 G#3", "G": "G2 D3 B3"}
def part(i): return "giris" if i < 4 else "dize" if i < 12 else "kaval" if i < 20 else "nakarat" if i < 28 else "ara" if i < 32 else "son"


def sing(tune, first, how):
    now, last = bar(first), None
    for k, (note, beats) in enumerate(tune):
        if note: how(midi(note), now, beats * BEAT, last, tune[(k + 1) % len(tune)][0])
        last = midi(note) if note else None; now += beats * BEAT


def saz_lead(power, up=0):
    def how(p, when, long_, last, after):
        pluck(p + up, when, power * (1. if long_ > BEAT * .8 else .82), long_ + .55, "ezgi", .06, .30, {69: "B4", 76: "F5"}.get(p) if long_ > BEAT * 1.2 and R.random() < .8 else None)
        if long_ > BEAT * 2.5: pluck(p + up - 12, when + BEAT * 1.5, power * .42, 1.8, "ezgi", .06, .35); pluck(p + up, when + BEAT * 2, power * .5, 1.4, "ezgi", .06, .35, "F5" if p == 76 else "B4")          # uzun nota: pes telden cevap, sonra çarpmalı tek çekiş
    return how


def kaval(power):
    """Nefesli: perdeler birbirine bağlı üflenir, uzun nota sonradan titrer, nefesi duyulur."""
    def how(p, when, long_, last, after):
        tail = .10 if after else .30; kind = "flutgen" if long_ > BEAT * 1.3 else "flut"; x = play(kind, p, long_ + (.09 if after else .05), 1, .34 if last else .02, float(np.clip((last - p) * .45, -1.4, 1.4)) if last else -.5, tail, .085 if last else .11); e = smooth(np.abs(x).mean(0), 960); air = band(R.standard_normal(x.shape[1]), 900, 4200); air *= e / (air.std() + 1e-9)
        put("kaval", x + air * .075, free(when, .6) - (.07 if last else .03), human(power, .12) * (1. if p < 81 else .8), .06, .60)
    return how


def bowed(kind, power, up=0, pan=0., wet=.5, soft=None):
    def how(p, when, long_, last, after):
        quick = long_ < BEAT * .8; x = play(kind, p + up, long_ + (.14 if after else .25), 3, .42 if last else .03, float(np.clip((last - p) * .30, -1., 1.)) if last else 0., .20 if after else .6, .09 if quick else .13); q = np.arange(x.shape[1]) / SR; x = x * (.80 + .28 * np.sin(np.pi * np.clip(q / (long_ + .1), 0, 1))); put("yayli", band(x, 60, soft) if soft else x, free(when, .5) - (.05 if quick else .08), power * (.90 if quick else 1.) * min(1., .45 + .55 * min((when - bar(b)) for b in (20, 32) if when >= bar(b) - .01) / 2.4), pan, wet)          # bölüm başında iki saniyede açılır
    return how


# ---------- çalış
sing(THEME, 4, saz_lead(.74)); sing([n for note in THEME for n in (([("A4", 1.4), (None, .6)] if note == ("A4", 2) else [("F5", .5), ("E5", .75), (None, .25)] if note == ("F5", .5) else [] if note == ("E5", 1) else [note]))], 12, kaval(.60)); sing(CHORUS, 20, bowed("cello", .30, -12, .05, .70, 2500)); sing(CHORUS, 20, bowed("keman", .10, 0, -.15, 1.1, 2400)); sing(CHORUS, 20, saz_lead(.60))
sing(THEME, 32, bowed("cello", .24, -12, .05, .70, 2500)); sing(THEME, 32, bowed("keman", .085, 0, -.15, 1.1, 2400)); sing(THEME, 32, saz_lead(.72))

ney = KIT["ney"][0][3]          # gerçek ney: dört kısa sesleniş, tempoya serbest oturur
for a, b, when, power in ((3.05, 7.2, bar(0) + BEAT * 2, .72), (7.45, 11.6, bar(2) + BEAT, .70), (3.05, 7.2, bar(28) + BEAT, .74), (11.8, 15.9, bar(29) + BEAT * 1.5, .76), (7.45, 11.6, bar(30) + BEAT * 2.5, .70)):
    x = ney[:, int(a * SR):int(b * SR)].copy(); k = int(.05 * SR); x[:, :k] *= np.linspace(0, 1, k); e = smooth(np.abs(x).mean(0), 4800); last = np.flatnonzero(e > .10 * e.max())[-1]; x *= 1 + 2.2 * np.clip((np.arange(x.shape[1]) - last * .55) / (last * .45), 0, 1); x[:, -k * 20:] *= np.linspace(1, 0, k * 20) ** 1.5; put("ney", x, when, power, .12, 1.1)          # nefes sonunda ses biraz tutulur, birden kesilmez

for i in range(BARS):
    what, chord = part(i), PLAN[i]; low, fifth, root, third, second = ARP[chord].split()
    # eşlik: bağlama döner, nakaratta tele vurur
    if what in ("nakarat", "son") and i != BARS - 1:
        for step, power, down in ((0, 1., True), (3, .62, False), (4, .74, True), (6, .66, False), (8, .92, True), (11, .60, False), (12, .78, True), (14, .66, False)): strum((low, fifth, root) if step in (0, 8) else (fifth, root, third), bar(i) + step * STEP, .40 * power, .55 if step % 4 else .8, down)
    else:
        soft = {"giris": .60, "dize": .40, "kaval": .46, "ara": .46, "son": .55}[what]; shapes = ([(0, low, 1.), (2, fifth, .7), (4, root, .82), (6, third, .92), (8, second, .72), (10, root, .78), (12, fifth, .7), (14, root, .74)], [(0, low, 1.), (2, fifth, .7), (3, root, .62), (4, third, .92), (7, root, .66), (8, low, .82), (10, fifth, .7), (12, root, .8), (14, second, .74), (15, root, .56)],
                  [(0, low, 1.), (3, fifth, .74), (4, root, .8), (6, second, .7), (8, third, .92), (10, root, .74), (12, fifth, .72), (13, root, .6), (14, third, .8)])
        for step, note, power in shapes[(i * 2 + i // 4) % 3]: 
            swell = .80 + .30 * np.sin(np.pi * ((i % 4) * 16 + step) / 64)
            if step in (0, 4, 8) or R.random() > .10: pluck(note, bar(i) + step * STEP, soft * power * swell, 1.9 if step in (0, 8) else 1.3, before={"C5": "D5", "A4": "B4"}.get(note) if R.random() < .10 else None)
    # yaylı zemin
    level = {"giris": .05, "dize": .075, "kaval": .10, "nakarat": .15, "ara": .13, "son": .15}[what] * (.6 if i == 4 else 1.)
    for k, note in enumerate(PAD[chord].split()): x = play("cello", midi(note), BAR + .05, 3, .02, 0., .5, .45); put("yayli", band(x, 70, 1500 if what in ("giris", "dize", "kaval", "ara") else 2600), bar(i) - .12, level * (1.05, .85, .8)[k], (-.35, .3, -.05)[k], .5)
    # kontrbas: çekilen tel, altında aynı perdeden sessiz bir dip
    one, five = (midi(n) for n in ROOT[chord])
    beats = ([(0, one, 1., 5.6), (6, one, .74, 3.8), (10, five, .80, 5.6)] if i % 2 == 0 else [(0, one, 1., 7.4), (8, one, .70, 1.8), (10, five, .82, 3.6), (14, five, .62, 1.9)]) if what in ("dize", "kaval", "nakarat", "son") else [(0, one, .7, 8.)] if what == "ara" else []
    if i == BARS - 1: beats = [(0, one, 1., 10.)]
    for step, p, power, long_ in beats:
        when = free(bar(i) + step * STEP, .5); q = np.arange(int((long_ * STEP + .1) * SR)) / SR; f = 440 * 2 ** ((p - 69) / 12); dip = np.sin(2 * np.pi * f * q) * np.minimum(1, q / .012) * np.exp(-q / 1.5) * np.clip((q[-1] - q) / .08, 0, 1); put("bas", play("bas", p, long_ * STEP, 3, 0., 0., .10), when, .62 * power, 0, .06); put("bas", np.stack([dip, dip]) + .22 * np.stack([dip, dip]) ** 3, when, .46 * power)


# ---------- vurmalılar: kayıtlar, çeşitleri sırayla
def named(kind, word): return [x[:, :int(.9 * SR)] * np.clip((x[:, :int(.9 * SR)].shape[1] - np.arange(x[:, :int(.9 * SR)].shape[1])) / 4800, 0, 1) for _, _, base, x in KIT[kind] if word in base]
BIG, FRAME, MUTED, SLAP = named("davul", "_v7") + named("davul", "_v5"), named("cerceve", "HDrumL_Hit_v3"), named("cerceve", "HDrumL_HitMuted_v3"), named("cerceve", "HDrumS_HitMuted_v3") + named("cerceve", "HDrumS_Hit_v3")
DUM, TEK, KA, OPEN = named("darbuka", "_1_hit_vl2"), named("darbuka", "_2_hit_vl2"), named("darbuka", "_3_hit"), named("darbuka", "_4_hit"); JINGLE, SHAKE, DOWN, UP = named("def", "Hit"), named("def", "Shake"), named("cingirak", "D_"), named("cingirak", "U_")
def hit(pool, when, power, pan=0., wet=.12, tune=0.):
    x = pool[int(R.integers(len(pool)))]; r = 2 ** ((tune + R.normal(0, .12)) / 12); at = np.arange(int((x.shape[1] - 2) / r)) * r; i = at.astype(int); u = at - i; put("vurma", x[:, i] * (1 - u) + x[:, i + 1] * u, when + R.normal(0, .0035), human(power, .18), pan, wet)


def kick(when, power, wet=.16):
    """Davulun tokmağı: büyük davul, altında pes akortlu çerçeve davulun uzun gövdesi."""
    when = free(when, .5); hit(BIG[:2] if power > .7 else BIG, when, .72 * power, 0, wet, -6); hit(FRAME, when + .002, .62 * power, 0, wet, -8); q = np.arange(int(.7 * SR)) / SR; low = np.sin(2 * np.pi * (47 * q + .55 * (1 - np.exp(-q / .03)))) * np.exp(-q / .20) * np.minimum(1, q / .004); put("vurma", np.stack([low, low]), when, .34 * power)


for i in range(BARS):
    what = part(i); full = what in ("nakarat", "son"); turn = i % 4 == 3; enter = {4: .50, 5: .74, 6: .90}.get(i, 1.)          # davul birden girmez
    if what in ("giris", "ara"):
        if i % 2 == 0: kick(bar(i), .52, .5)
        if what == "ara": kick(bar(i) + 2 * STEP, .30, .4)          # yürek atışı
        if i in (3, 31):          # girişe hazırlık: çerçeve davul kabarır
            for k in range(8): hit(FRAME if k % 2 == 0 else MUTED, bar(i) + (8 + k) * STEP, .16 + .055 * k, .1, .3, -2)
        continue
    if i == BARS - 1: kick(bar(i), 1., .5); hit(JINGLE, bar(i), .16, .2, .4); continue
    for step, power in ((0, 1.), (10, .80)) if i % 2 == 0 else ((0, 1.), (7, .52), (10, .84)): kick(bar(i) + step * STEP, power * enter * (1. if full else .84))
    for step in (4, 12): when = bar(i) + step * STEP; when = free(when, .6); loud = (1. if full else .78) * (1. if step == 12 else .82); loud *= enter; hit(SLAP, when, .42 * loud, .08, .38, -3); hit(MUTED, when, .30 * loud, -.05, .38, -1)
    if full: hit(JINGLE, bar(i) + 12 * STEP, .10, -.2, .40)
    if i >= 8:          # darbuka ikinci dizede girer
        line = [[(3, TEK, .15), (6, DUM, .24), (7, KA, .10), (11, TEK, .17), (14, DUM, .22)], [(2, KA, .10), (3, TEK, .14), (8, DUM, .24), (11, TEK, .18), (15, KA, .12)], [(3, TEK, .16), (6, DUM, .24), (9, KA, .10), (14, DUM, .24), (15, TEK, .14)]][int(R.integers(3))]
        if turn: line = line[:2] + [(11, TEK, .18), (13, DUM, .30), (14, TEK, .24), (14.5, KA, .16), (15, DUM, .34)]
        for step, pool, power in line: hit(pool, free(bar(i) + step * STEP + (.018 if step % 2 == 1 else 0), .8), power * (.88 if full else .75), .30, .28)
    if full:
        for step in range(2, 16, 4): hit(UP, free(bar(i) + step * STEP), .055, -.35, .2)
for i in (20, 32): hit(BIG[:2], bar(i), .80, 0, .8, -7); hit(FRAME, bar(i), .5, .1, .8, -5)

# ---------- yankı (halka evrişim: kuyruk başa sarılır), karışım, son doyum
q = np.arange(int(2.6 * SR)) / SR; tail = R.standard_normal((2, len(q))) * np.exp(-q / .52) * np.minimum(1, q / .018); tail = band(tail, 220, 5200); tail /= np.sqrt((tail ** 2).sum(1, keepdims=True)); early = np.zeros((2, len(q)))
for late, g in ((.013, .42), (.021, .36), (.033, .30), (.047, .22), (.066, .16)): early[0, int(late * SR)] += g; early[1, int(late * 1.17 * SR)] += g
# LEVEL: her çalgı kendi bölümünde (ilk ölçü, son ölçü) bu güce getirilir (dB); içindeki iniş çıkış kalır
SPACE = np.fft.rfft(tail * .8 + early * .5, N); LEVEL = dict(ezgi=(4, 12, -23.), kaval=(12, 20, -23.), ney=(0, 4, -22.5), saz=(4, 12, -28.), yayli=(20, 28, -29.), bas=(20, 28, -22.5), vurma=(20, 28, -22.)); mix = np.zeros((2, N)); report = []
for name, (dry, wet) in LINES.items(): x = dry + np.fft.irfft(np.fft.rfft(wet) * SPACE, N); a, b, want = LEVEL[name]; x *= 10 ** (want / 20) / np.sqrt((x[:, int(bar(a) * SR):int(bar(b) * SR)] ** 2).mean()); report.append((name, x)); mix += x
k = np.fft.rfftfreq(N, 1 / SR); mix = np.fft.irfft(np.fft.rfft(mix) * (k > 26) * (1 + .30 * np.exp(-((k - 72) / 28) ** 2) - .20 * np.exp(-((k - 225) / 60) ** 2) - .16 * np.exp(-((k - 2900) / 900) ** 2)), N); scale = .125 / np.sqrt((mix ** 2).mean()); mix *= scale
peak = np.abs(mix).max(0); m = int(.004 * SR); hold = np.max(np.stack([np.roll(peak, j) for j in range(-m, m + 1, 24)]), 0); gain = np.minimum(1, .80 / np.maximum(hold, 1e-6)); w = np.hanning(2 * m + 1); w /= w.sum(); gain = np.fft.irfft(np.fft.rfft(gain) * np.fft.rfft(np.roll(np.pad(w, (0, N - len(w))), -m)), N); mix = np.tanh(mix * gain * 1.1) / np.tanh(1.1) * .90
def write(path, x):
    with wave.open(path, "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())
write(OUT, mix); db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print("sure %.2f sn, tepe %.2f, rms %.3f, en cok kisma %.1f dB, dikis farki %.4f" % (N / SR, np.abs(mix).max(), np.sqrt((mix ** 2).mean()), 20 * np.log10(gain.min()), np.abs(mix[:, 0] - mix[:, -1]).max())); print("bolum      " + "  ".join("%-7s" % n for n, _ in report) + "  toplam")
for name, a, b in (("giris", 0, 4), ("dize", 4, 12), ("kaval", 12, 20), ("nakarat", 20, 28), ("ara", 28, 32), ("son", 32, 40)): s = slice(int(bar(a) * SR), int(bar(b) * SR)); print("%-10s " % name + "  ".join("%-7.1f" % db(x[:, s] * scale) for _, x in report) + "  %.1f" % db(mix[:, s]))
if STEMS:
    os.makedirs(STEMS, exist_ok=True)
    for name, a, b in (("ney", 0, 3), ("ezgi", 4, 8), ("kaval", 12, 17), ("yayli", 20, 24), ("bas", 4, 7), ("vurma", 8, 12), ("saz", 0, 4)): x = dict(report)[name][:, int(bar(a) * SR):int(bar(b) * SR)].copy(); x *= .8 / np.abs(x).max(); x[:, -2400:] *= np.linspace(1, 0, 2400); write("%s/%s.wav" % (STEMS, name), x)
