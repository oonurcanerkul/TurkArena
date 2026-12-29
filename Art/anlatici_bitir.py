"""Anlatıcının denemelerinden en canlısını seçer, meydana oturtur ve oyuna yazar.
C:/dev/SesModeli/python/python.exe Art/anlatici_bitir.py <deneme klasörü> <aday> <çıktı klasörü> [söz=deneme ...]     Anlat<söz>.wav dosyaları
C:/dev/SesModeli/python/python.exe Art/anlatici_bitir.py <deneme klasörü> <aday> <klasör> ilk [söz,söz]                 her sözün en iyi iki denemesi, dinletip seçmek için
C:/dev/SesModeli/python/python.exe Art/anlatici_bitir.py <deneme klasörü> <aday> <dosya.wav> ornek söz,söz              dinleme örneği: seyirci altında arka arkaya"""
import glob
import os
import sys
import warnings

warnings.filterwarnings("ignore")
import librosa
import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

SR = 48000; HERE, VOICE, OUT = sys.argv[1:4]; SPOKEN = os.path.join(HERE, "okunus"); CROWD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Import", "Sounds", "")


def life(path):
    """Canlılık: ses ne kadar inip çıkıyor. Çok uzun ya da kopuk okunan deneme puan kaybeder."""
    x, _ = librosa.load(path, sr=16000); on = librosa.effects.split(x, top_db=32); sec = (on[-1][1] - on[0][0]) / 16000; f, v, _ = librosa.pyin(x, fmin=70, fmax=520, sr=16000, frame_length=1024); f = f[v & ~np.isnan(f)]
    if len(f) < 8: return -9., sec
    still = 1 - sum(b - a for a, b in on) / 16000 / sec; return 12 * np.std(np.log2(f / np.median(f))) - max(0, sec - 3.2) * 2 - max(0, still - .2) * 8 - max(0, np.median(f) - 330) / 40, sec


def shape(x):
    """Perdeden arınmış tını: bağırışta harmonikler ünlüyü örtmesin diye geniş süzgeçli."""
    parts = librosa.effects.split(x, top_db=32, frame_length=1024, hop_length=256); x = librosa.effects.preemphasis(np.concatenate([x[a:b] for a, b in parts])); m = librosa.feature.mfcc(y=x, sr=16000, n_mfcc=14, n_fft=1024, win_length=640, hop_length=160, n_mels=32, fmin=120, fmax=6500)[1:]; return (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)


def right(path, name):
    """Söz doğru mu okunmuş: Türkçe sesin doğru okunuşuna, ünlüleri bozuk okunuşlarından ne kadar yakın (okunus.ps1). Kullanıcının "yür sirdi" duyduğu deneme -0,03, düzgünleri +0,1 ve üstü."""
    x = shape(librosa.load(path, sr=16000)[0]); far = {}
    for kind in ("dogru", "ust", "art"): d, w = librosa.sequence.dtw(x, shape(librosa.load("%s/%s_%s.wav" % (SPOKEN, name, kind), sr=16000)[0]), metric="cosine"); far[kind] = float(d[-1, -1] / len(w))
    return min(far["ust"], far["art"]) - far["dogru"], far["dogru"]

def field(path):
    """Meydan sesi: dip gürültüsü alınır, seviye toplanır, karşı duvardan hafif yankı döner."""
    x, _ = librosa.load(path, sr=SR); on = librosa.effects.split(x, top_db=36); x = x[max(0, on[0][0] - 960):on[-1][1] + 4800]; x = sosfilt(butter(2, 95, "high", fs=SR, output="sos"), x)
    level = np.sqrt(np.convolve(x ** 2, np.ones(1920) / 1920, "same")) + 1e-4; x = x * np.clip(level / level.max(), .08, 1) ** -.35; x = np.tanh(x / np.percentile(np.abs(x), 99.7) * 1.1); x[:480] *= np.linspace(0, 1, 480); x[-2400:] *= np.linspace(1, 0, 2400)
    out = np.zeros((len(x) + int(.42 * SR), 2)); out[:len(x)] += x[:, None]; soft = sosfilt(butter(1, 2600, "low", fs=SR, output="sos"), x)
    for wait, gain, pan in ((.071, .13, -.6), (.113, .1, .7), (.187, .07, -.3), (.29, .045, .4)): i = int(wait * SR); out[i:i + len(x)] += np.stack([soft * (1 - pan), soft * (1 + pan)], 1) * gain
    return out / np.abs(out).max() * .92


def ranked(name):
    tries = glob.glob("%s/%s_%s_*.wav" % (HERE, VOICE, name)); marks = {p: (8 * min(right(p, name)[0], .2) - 4 * right(p, name)[1] + .12 * min(life(p)[0], 5)) for p in tries}; return sorted(tries, key=lambda p: -marks[p])


def best(name, hand=None):
    tries = sorted(glob.glob("%s/%s_%s_*.wav" % (HERE, VOICE, name))); marks = {}
    for p in tries: alive, sec = life(p); gap, off = right(p, name); marks[p] = (8 * min(gap, .2) - 4 * off + .12 * min(alive, 5), gap, off, alive, sec)
    pick = next((p for p in tries if hand and p.endswith("_%s.wav" % hand)), max(tries, key=lambda p: marks[p][0])); print("%-10s %s %s" % (name, "SUPHELI" if marks[pick][1] < .03 else "       ", "  ".join("%s%s okunus %+.2f/%.2f canli %.1f" % (">" if p == pick else " ", p[-5], *marks[p][1:4]) for p in tries)), flush=True); return field(pick)

if len(sys.argv) > 4 and sys.argv[4] == "ornek":
    names = sys.argv[5].split(","); parts = [best(n) for n in names]; total = sum(len(p) for p in parts) + int(.55 * SR) * len(parts); out = np.zeros((total + SR, 2)); at = int(.4 * SR)
    for name, part in zip(names, parts):
        under = {"Siftah1": "CrowdHail", "Savus1": "CrowdOoh", "Serdi1": "CrowdCheer"}.get(name)
        if under: c, _ = soundfile.read(CROWD + under + ".wav"); c = c[:len(out) - at]; out[at:at + len(c)] += c * .16
        out[at:at + len(part)] += part * .85; at += len(part) + int(.55 * SR)
    soundfile.write(OUT, np.clip(out, -1, 1), SR, subtype="PCM_16")
elif len(sys.argv) > 4 and sys.argv[4] == "ilk":                                  # dinletmek için her sözün en iyi iki denemesi, adı söylenmeden: 01.wav, 02.wav ...
    os.makedirs(OUT, exist_ok=True); names = [n for n in sorted({os.path.basename(p).split("_")[1] for p in glob.glob("%s/%s_*_*.wav" % (HERE, VOICE))}) if len(sys.argv) < 6 or n in sys.argv[5].split(",")]; picks = [(n, p) for n in names for p in ranked(n)[:2]]
    for i, (n, p) in enumerate(picks, 1): soundfile.write("%s/%02d.wav" % (OUT, i), field(p), SR, subtype="PCM_16")
    open(OUT + "/anahtar.txt", "w", encoding="utf-8").write("\n".join("%02d %s %s" % (i, n, p[-5]) for i, (n, p) in enumerate(picks, 1)))
else:
    os.makedirs(OUT, exist_ok=True); hand = dict(a.split("=") for a in sys.argv[4:])
    for name in sorted({os.path.basename(p).split("_")[1] for p in glob.glob("%s/%s_*_*.wav" % (HERE, VOICE))}): soundfile.write("%s/Anlat%s.wav" % (OUT, name), best(name, hand.get(name)), SR, subtype="PCM_16")