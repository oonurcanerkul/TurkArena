"""Yeniçeri nidası: ağa "Bismişah!" diye haykırır, ocak "Allah! Allah!" diye karşılık verir.
Öfke gerçek insan naralarından (kayitlar/, kaynakları Docs/KAYNAKLAR.md), yalnızca heceler yapay sesten (kayitlar/hece/).
Kullanım: python nida.py <çıktı klasörü>   (pip: numpy scipy librosa soundfile pyworld "setuptools<81")
Tokat bu dosyada yoktur; oyun onu TOKAT saniyesinde ayrıca çalar (ArenaGameMode.cpp, SlapMoment)."""
import os, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, soundfile as sf, librosa, pyworld as pw
from scipy.signal import resample, butter, sosfilt
SR = 48000; K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kayitlar", "")
#        kayıt, başı, sonu (sn)
NARA = dict(sah=("323079", .03, 1.10), yaa=("323083", .11, 1.52), aaa=("323084", .04, 1.30), cig=("323080", .02, 1.50), yar=("402645", 1.10, 2.58), arr=("144337", .20, 1.76), elv=("157018", .10, 1.72), kalin=("249807", .50, 1.64), hirs=("169628", .16, 2.30))


def load(p, a=0, b=None): x, _ = librosa.load(K + p + ".wav", sr=SR, offset=a, duration=None if b is None else b - a); return x.astype(np.float64)
def res(x, r): return resample(x, int(len(x) / r))                          # r < 1: kalınlaşır ve uzar, dokusu bozulmaz
def nrm(x, p=1.): return x / (np.abs(x).max() + 1e-9) * p
def fade(x, a=.01, b=.06): x = x.copy(); n, m = int(a * SR), int(b * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m) ** 1.5; return x
def filt(x, lo=None, hi=None):
    if lo: x = sosfilt(butter(2, lo, "high", fs=SR, output="sos"), x)
    return sosfilt(butter(2, hi, "low", fs=SR, output="sos"), x) if hi else x
def trim(x, k=.03): q = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same")); i = np.flatnonzero(q > k * q.max()); return x[i[0]:i[-1]]
def pitch(x): f, v, _ = librosa.pyin(x.astype(np.float32), fmin=60, fmax=500, sr=SR, hop_length=1024, frame_length=4096); return np.median(f[v]) if v.any() else 120.
def put(o, x, at, g=1., pan=0.):
    i = max(0, int(at * SR)); n = min(len(x), len(o) - i)
    if n > 0: o[i:i + n] += np.stack([x[:n] * np.sqrt((1 - pan) / 2), x[:n] * np.sqrt((1 + pan) / 2)], 1) * g * 1.414
def nara(k, r, sec=None): x = res(load(*NARA[k]), r); return nrm(fade(x if sec is None else x[:int(sec * SR)], .012, .14))


def hoarse(x, sr, up, formant=.94, slow=.9, rough=.25, drive=2.6, tilt=8.):     # yapay heceyi naranın perdesine ve sertliğine yaklaştırır
    f0, t = pw.harvest(x, sr, f0_floor=70, f0_ceil=500); sp = pw.cheaptrick(x, f0, t, sr); ap = np.clip(pw.d4c(x, f0, t, sr), 0, 1); n = len(f0); v = f0 > 0; m = np.median(f0[v]) if v.any() else 120.
    f0 = np.where(v, m * np.clip(np.where(f0 > m * 1.7, f0 / 2, f0) / m, .7, 1.45) ** 1.3 * up, 0); B = sp.shape[1]; i = np.arange(B); k = i / (B - 1) * sr / 2
    sp = np.stack([np.interp(i / formant, i, r) for r in sp]) * 10 ** (tilt * np.clip(np.log2(np.maximum(k, 400) / 400) / 3, 0, 1) / 10)
    j = np.clip(np.round(np.arange(0, n, 1 / slow)).astype(int), 0, n - 1); f0, sp, ap = f0[j].copy(), sp[j].copy(order="C"), ap[j].copy(order="C"); w = np.random.default_rng(3).standard_normal(len(f0) + 8)
    f0 *= 1 + .02 * np.convolve(w, np.ones(5) / 5, "same")[:len(f0)]; y = pw.synthesize(f0, sp, ap, sr); q = np.arange(len(y)) / sr
    y *= 1 - rough * .5 + rough * .5 * np.sin(2 * np.pi * np.cumsum(np.interp(q, np.arange(len(f0)) * .005, np.maximum(f0, 60)) / 2) / sr); e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, "same")) + .04 * np.abs(y).max(); y = y / e ** .45
    return np.tanh(y / np.abs(y).max() * drive) / np.tanh(drive)


def aga(r=.8):                                                              # "Bismi" yapay, "şaaah" gerçek nara
    x = trim(load("hece/bismi")[:int(.6 * SR)]); y = resample(hoarse(resample(x, len(x) // 2), 24000, 300 / pitch(x)), int(len(x) * .9)); z = nara("sah", r); c = int(.03 * SR)
    o = np.zeros(len(y) + len(z) - c); o[:len(y)] += fade(y, .004, .03) * .5; o[len(y) - c:] += z; return o
def sozler(o, at, sec, r, front, back, n):                                  # ilk dört ses önde ve net, gerisi kalabalık
    for i in range(n):
        p = r.uniform(.86, 1.) if i < 4 else r.uniform(.78, 1.05); x = filt(nrm(fade(res(nrm(trim(load(f"hece/allah{i % 5 + 1}"), .04)), p), .004, .05)), 130, 7500); x = librosa.effects.time_stretch(x, rate=len(x) / SR / (sec * r.uniform(.97, 1.04)))
        put(o, x, at + (0 if i == 0 else abs(r.normal(0, .025))), (front if i < 4 else back) * r.uniform(.8, 1.1), 0 if i == 0 else r.uniform(-.9, .9))
def ocak(o, at, r, n, sec, g):                                              # ocağın gerçek naraları
    ks = ("yaa", "aaa", "cig", "yar", "arr", "elv", "kalin", "hirs")
    for i in range(n): put(o, filt(nara(ks[i % 8], r.uniform(.66, .92), sec * r.uniform(.8, 1.1)), 110, r.uniform(2500, 7000)), at + r.uniform(0, .16), g * r.uniform(.5, 1), r.uniform(-1, 1))
def ugultu(n, at, a, b):                                                    # gerçek kalabalık, kabarıp söner
    x = np.zeros((n, 2)); t = np.arange(n) / SR; e = np.clip((t - at) / a, 0, 1) ** 1.5 * np.exp(-np.clip(t - at - b, 0, None) / .35)
    for i, (c, s) in enumerate((("316640", .3), ("113698", .1), ("316640", 6.), ("113698", 1.9))): y = res(load(c, s, s + 4.5), .85); y = np.pad(y, (0, max(0, n - len(y))))[:n]; put(x, y / np.sqrt((y ** 2).mean()) * e, 0, .16, (-.8, .8, .4, -.4)[i])
    return x
def avlu(x, wet=.13, sec=1.3):                                              # taş avlu yankısı
    r = np.random.default_rng(4); n = int(sec * SR); o = np.zeros((len(x) + n, 2)); o[:len(x)] += x; m = len(o)
    for c in (0, 1): ir = filt(r.standard_normal(n) * np.exp(-np.arange(n) / SR / (sec / 5.5)), 150, 4200); ir[:int(.022 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum()); o[:, c] += wet * np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir, m), m)
    return o
def kos(g): q = np.arange(int(1.3 * SR)) / SR; return g * np.tanh(2.2 * (np.sin(2 * np.pi * (44 * q + 3 * (1 - np.exp(-q / .05)))) * np.exp(-q / .34) + .35 * filt(np.random.default_rng(1).standard_normal(len(q)), 80, 900) * np.exp(-q / .03)))


if __name__ == "__main__":
    r = np.random.default_rng(5); A = aga(); b = .1 + len(A) / SR - .12     # ocağın girdiği an
    o = ugultu(int((b + 2.6) * SR), b, .25, 1.3) * .8; put(o, A, .1, 1.); sozler(o, b, 1.35, r, 1.1, .3, 24); ocak(o, b + .05, r, 6, .45, .24); ocak(o, b + .62, r, 10, 1.15, .3)
    w = avlu(o); m = np.abs(o).max()
    for q in (0, b - .02, b + .6): put(w, kos(.42 * m), q)
    tokat = b + 1.95; w = np.concatenate([w, np.zeros((SR, 2))]); i = int(tokat * SR); f = np.ones(len(w)); f[i:] = np.maximum(.18, np.exp(-np.arange(len(w) - i) / SR / .2)); w *= f[:, None]     # tokat inerken herkes susar
    w = np.tanh(w / np.percentile(np.abs(w), 99.7) * 1.25 * .7); w = w / np.abs(w).max() * .96; w = w[:np.flatnonzero(np.abs(w).max(1) > .004)[-1]]; w[-4800:] *= np.linspace(1, 0, 4800)[:, None]
    sf.write(os.path.join(sys.argv[1], "VoEndYeniceri.wav"), w, SR, subtype="PCM_16"); print(f"VoEndYeniceri {len(w) / SR:.2f} sn; kös {b - .02:.2f} ve {b + .6:.2f}; TOKAT {tokat:.2f}")
