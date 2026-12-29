"""Seyirci sesleri: tek bir stadyumun gerçek kayıtlarından (kayitlar/8294*.mp3, CC0, liste Docs/KAYNAKLAR.md).
Kullanım: C:/dev/SesModeli/python/python.exe Art/seyirci.py <çıktı klasörü>
Her tepki kayıttan tek parça kesilir: üst üste bindirme, perde oynatma ve yankı yok. İlk sürüm yirmi katmanın karışımıydı, kullanıcı "çok kötü" dedi.
Aynı tepkinin birkaç çeşidi vardır (CrowdOoh, CrowdOoh2 ...); oyun her seferinde başkasını çalar (ArenaFx.cpp, Sound)."""
import os
import sys

import librosa
import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt

SR = 48000; K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kayitlar", "")
#     ad: kayıt, başı, süre, giriş, sönme (sn), ses gücü (dB), sonradan kısılma ((sn, güç) ...)
CUES = dict(
    CrowdStart=("829453", 52.55, 4.6, .60, 2.2, -16), CrowdStart2=("829455", 58.75, 4.8, .55, 2.0, -16),                # kabarıp patlayan coşku
    CrowdHail=("829453", 34.0, 5.2, .45, 2.8, -16), CrowdHail2=("829453", .35, 4.8, .40, 2.0, -16),                    # kahramanı karşılama
    CrowdCheer=("829455", .45, 8.0, .28, 3.5, -14), CrowdCheer2=("829455", 15.12, 8.5, .30, 4.0, -14), CrowdCheer3=("829455", 37.85, 8.0, .28, 3.5, -14),   # yere seriş
    CrowdOoh=("829453", 22.1, 3.6, .12, 1.6, -16), CrowdOoh2=("829452", 45.6, 3.5, .12, 1.5, -16), CrowdOoh3=("829452", 38.85, 4.0, .08, 1.7, -16),          # hayret
    CrowdGasp=("829453", 7.1, 3.0, .02, 1.6, -15), CrowdGasp2=("829453", .5, 2.6, .02, 1.5, -15),                      # duvara çarpma: birden yükselir
    CrowdAww=("829452", .3, 5.6, .06, 2.8, -16), CrowdAww2=("829452", 14.0, 5.8, .08, 2.6, -16),                       # hayıflanma
    CrowdWin=("829455", 15.12, 15.0, .25, 5.0, -14, ((0, 1), (1.6, 1), (2.3, .5), (3.4, .5), (4.4, 1), (15, 1))))      # davul zurnaya yer açıp yeniden coşar
BED = ("829456", 196.0, 34.0, 4.0, -27)                                                                               # dövüş boyunca alttaki uğultu: kayıt, başı, süre, ek yeri, ses gücü


def cut(name, a, sec):
    x, sr = librosa.load(K + name + ".mp3", sr=SR, mono=False, offset=max(0, a), duration=sec); return sosfilt(butter(2, 70, "high", fs=SR, output="sos"), x.T, axis=0)


def level(x, db):
    """Sesi en gür saniyesine göre ayarlar; tepeler yumuşakça yuvarlanır."""
    loud = np.sqrt(uniform_filter1d((x ** 2).mean(1), SR, mode="constant").max()); x = x * 10 ** (db / 20) / loud; return np.where(np.abs(x) < .7, x, np.sign(x) * (.7 + .28 * np.tanh((np.abs(x) - .7) / .28)))


def make(name):
    kind, a, sec, up, down, db, *shape = CUES[name]; x = level(cut(kind, a, sec), db); n = len(x); t = np.arange(n) / SR
    x *= (np.clip(t / up, 0, 1) ** .7 * np.cos(np.clip((t - (n / SR - down)) / down, 0, 1) * np.pi / 2) ** 1.5)[:, None]
    if shape: x *= np.interp(t, *zip(*shape[0]))[:, None]
    return x


def bed():
    kind, a, sec, seam, db = BED; x = cut(kind, a, sec + seam); slow = np.sqrt(uniform_filter1d((x ** 2).mean(1), 3 * SR)) + 1e-6; x = x * (np.median(slow) / slow)[:, None] ** .7      # ağır inip çıkan seviye düzlenir, döngü belli olmaz
    n, m = int(sec * SR), int(seam * SR); w = np.linspace(0, 1, m)[:, None]; y = x[:n].copy(); y[:m] = x[:m] * np.sqrt(w) + x[n:n + m] * np.sqrt(1 - w); return level(y, db)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for name in [*CUES, "AmbSeyirci"]: x = bed() if name == "AmbSeyirci" else make(name); soundfile.write("%s/%s.wav" % (sys.argv[1], name), x, SR, subtype="PCM_16"); print("%-12s %5.2f sn  tepe %.2f" % (name, len(x) / SR, np.abs(x).max()))