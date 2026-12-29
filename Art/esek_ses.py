"""Eşeğin anırması: Joseph Sardin'in gerçek eşek kaydı (BigSoundBank 1551, "Donkey, Braying #3", CC0). Dört "aii-aa" alınır, tiz "ii"ler kalın "aa"ların yanında kaybolmasın diye toplanır, dip gürültüsü süzülür, meydanın yankısı eklenir.
"ii" ve "aa" anları (sahne başından, sn) eşeğin çenesiyle aynıdır: Art/donkey_rig.py BRAY.

C:/dev/SesModeli/python/python.exe -I Art/esek_ses.py <1551.wav> <çıktı klasörü>"""
import os
import sys
import wave
import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import savas as s

SR = s.SR
FROM, LONG = 3.50, 4.45                                                                  # kayıttaki yer: dört anırma, sonuncusunun kuyruğuyla


def read(path):
    with wave.open(path, "rb") as f: n, ch, wide, sr = f.getnframes(), f.getnchannels(), f.getsampwidth(), f.getframerate(); raw = np.frombuffer(f.readframes(n), np.uint8).reshape(-1, wide)
    x = np.zeros(len(raw), np.int64)
    for k in range(wide): x |= raw[:, k].astype(np.int64) << (8 * k)
    x = np.where(x >= 1 << (8 * wide - 1), x - (1 << (8 * wide)), x) / float(1 << (8 * wide - 1)); return x.reshape(-1, ch).mean(1), sr


def main(source, out):
    x, sr = read(source); x = x[int((FROM - .05) * sr):int((FROM + LONG) * sr)]
    if sr != SR: x = resample_poly(x, SR, sr)
    x = sosfiltfilt(butter(2, 85, "high", fs=SR, output="sos"), x); n = int(.03 * SR); level = np.sqrt(np.convolve(x * x, np.ones(n) / n, "same")) + 1e-6; ref = np.percentile(level, 95)
    lift = np.clip((level / ref) ** -.50, 1., 3.2) * np.clip((level / ref) / .035, 0, 1) ** 1.2; k = np.hanning(int(.05 * SR)); lift = np.convolve(lift, k / k.sum(), "same"); x = x * lift
    x = x[int(.05 * SR):]; edge = int(.02 * SR); x[:edge] *= np.linspace(0, 1, edge); tail = int(.30 * SR); x[-tail:] *= np.cos(np.linspace(0, np.pi / 2, tail)) ** 2
    s.R = np.random.default_rng(7); y = s.yard(x / np.abs(x).max(), .10, .8); y = np.tanh(1.25 * y / np.abs(y).max()); y = y / np.abs(y).max() * .72
    path = os.path.join(out, "Esek.wav")
    with wave.open(path, "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((y * 32767).astype("<i2").tobytes())
    w = SR // 10; m = len(y) // w; print(path, "%.2f sn" % (len(y) / SR), " ".join("%.1f:%d" % (i / 10, 20 * np.log10(np.sqrt((y[i * w:(i + 1) * w] ** 2).mean()) + 1e-6)) for i in range(m)))


if __name__ == "__main__": main(*sys.argv[1:3])
