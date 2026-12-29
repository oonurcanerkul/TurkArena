"""Menü müziğinin çalgıları: tek tek kaydedilmiş gerçek notalar (CC0, Docs/KAYNAKLAR.md) ölçülüp kırpılır, tek dosyada toplanır.
C:/dev/SesModeli/python/python.exe -I Art/calgi.py <indirilen klasörü> <çıktı.npz>
Her kayıt için gerçek perde ölçülür: kütüphanelerin dosya adlarında sekizli kayık."""
import glob
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile

SR = 48000; HERE, OUT = sys.argv[1:3]
NAMES = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
KINDS = {          # ad: (klasör deseni, en uzun saniye, perdeli mi)
    "saz": ("VCSL/Finger/*_vl[23]_*.wav", 2.4, True), "keman": ("VSCO/susVib/VlnEns*.wav", 3.6, True), "cello": ("VSCO/susVib/susvib_*.wav", 4.4, True), "bas": ("VSCO/Pizz/*.wav", 2.2, True), "ney": ("Freesound/580759*.mp3", 17.5, False), "baglama": ("Freesound/719281*.mp3", 2., False),
    "flut": ("VSCO/susVib/LDFlute*_[ACE][345]_*.wav", 3.6, True), "flutgen": ("VSCO/expvib/LDFlute*_[ACE][345]_*.wav", 4.4, True),
    "darbuka": ("VCSL/Darbuka/*.wav", 1., False), "cerceve": ("VCSL/Frame Drum/*.wav", 2., False), "davul": ("VCSL/Bass Drum 1/*.wav", 3., False), "def": ("VCSL/Tambourine 1/*.wav", 1.2, False), "cingirak": ("VCSL/Shaker, Large/*.wav", .8, False)}


def pitch(x, near):
    """Adı near Hz diyen kaydın gerçek perdesi: yarım, bir ve iki katı arasından öz ilintisi en yüksek olan."""
    a = x[int(.25 * SR):int(.25 * SR) + 32768]
    if len(a) < 9000: a = x[int(.05 * SR):int(.05 * SR) + 16384]
    a = a - a.mean(); n = len(a); s = np.fft.rfft(a * np.hanning(n), 4 * n); r = np.fft.irfft(np.abs(s) ** 2); w = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), 4 * n)) ** 2); r = r[:n // 2] / np.maximum(w[:n // 2], 1e-9); r /= r[0]; best = []
    for m in (2,):          # iki kütüphane de perdeyi bir sekizli aşağıda adlandırıyor
        lo, hi = int(SR / (near * m * 1.06)), int(SR / (near * m / 1.06)) + 2
        if hi >= len(r) or lo < 2: continue
        k = lo + int(np.argmax(r[lo:hi])); y0, y1, y2 = r[k - 1:k + 2]; d = (y0 - y2) / (2 * (y0 - 2 * y1 + y2) - 1e-12); best.append((r[k], SR / (k + np.clip(d, -1, 1)), m))
    top = max(b[0] for b in best); return max((b for b in best if b[0] > top - .06), key=lambda b: b[1])          # eşitlikte tiz olan: alttaki katlar da aynı ilintiyi verir


def one(job):
    kind, path, most, tuned = job; x, sr = soundfile.read(path, always_2d=True); x = x.T
    if x.shape[0] == 1: x = np.vstack([x, x])
    x = x[:2]
    if sr != SR: n = int(x.shape[1] * SR / sr); x = np.stack([np.interp(np.arange(n) * sr / SR, np.arange(x.shape[1]), c) for c in x])
    loud = np.abs(x).max(0); top = loud.max(); start = max(0, int(np.argmax(loud > top * (.05 if kind in ("saz", "bas") or not tuned else .02))) - int(.004 * SR)); x = x[:, start:start + int(most * SR)]; k = min(x.shape[1], int(.03 * SR)); x = x.copy(); x[:, -k:] *= np.linspace(1, 0, k); x[:, :48] *= np.linspace(0, 1, 48)
    base = os.path.splitext(os.path.basename(path))[0]; vel = re.search(r"_v?l?v?(\d)", base.replace("vl", "v")); note, f, sure = "", 0., 0.
    if tuned: m = re.search(r"_([A-G])(#?)(-?\d)_", base); note = m.group(1) + m.group(2) + m.group(3); sure, f, _ = pitch(x.mean(0), 440 * 2 ** ((NAMES[m.group(1)] + bool(m.group(2)) - 9) / 12 + int(m.group(3)) - 4))
    return kind, base, int(vel.group(1)) if vel else 1, f, sure, top, x


jobs = [(k, p, most, tuned) for k, (pat, most, tuned) in KINDS.items() for p in sorted(glob.glob(os.path.join(HERE, pat)))]
with ThreadPoolExecutor(8) as pool: made = list(pool.map(one, jobs))
save, rows = {}, []
for i, (kind, base, vel, f, sure, top, x) in enumerate(made):
    save["x%d" % i] = (x / np.abs(x).max() * 32000).astype(np.int16); rows.append("%s|%s|%d|%.4f|%.5f" % (kind, base, vel, f, top))
    if f and sure < .9: print("suphe: %-40s %8.2f Hz ilinti %.2f" % (base[-40:], f, sure))
    if not f and kind not in ("ney", "baglama"): m = x.mean(0)[:int(.25 * SR)]; s = np.abs(np.fft.rfft(m, SR)) ** 2; k = np.arange(len(s)); print("%-9s %-28s merkez %5d Hz, en guclu %4d Hz, %%90 sonum %.2f sn, tepe %.3f" % (kind, base[-28:], (s * k).sum() / s.sum(), s.argmax(), np.searchsorted(np.cumsum(x.mean(0) ** 2), .9 * (x.mean(0) ** 2).sum()) / SR, top))
np.savez(OUT, rows=np.array(rows), **save); print(len(rows), "kayit", round(os.path.getsize(OUT) / 1e6), "MB")
