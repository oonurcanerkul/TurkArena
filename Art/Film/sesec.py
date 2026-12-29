"""Denemeler arasından ses seçer. Kulak yerine ölçü: söz doğru mu (aynı sözün temiz okunuşuna, öteki sözlerden daha mı yakın), süre sahneye sığıyor mu, ses kalınlığı kişiye uyuyor mu, ne kadar canlı.
C:/dev/SesModeli/python/python.exe Art/Film/sesec.py <deneme klasörü> <temiz okuma klasörü> [ad=tohum ...]
Seçileni <ad>.wav olarak kopyalar; ad=tohum verilirse seçimi elle yapar."""
import glob
import os
import re
import shutil
import sys
import warnings

warnings.filterwarnings("ignore")
import librosa
import numpy as np

HERE, CLEAN = sys.argv[1:3]; HAND = dict(a.split("=") for a in sys.argv[3:]); SR = 16000
SAID = dict(keloglan=("keloglan_1", "keloglan_2"), hoca=("hoca_1", "hoca_2"), battal=("battal_1", "battal_2", "battal_3"), evren=("anlatan_1",), meydan=("anlatan_2",), saka=("hoca_3",))
#            ses kalınlığı aralığı (Hz), süre aralığı (sn; boşluklar dahil)
WANT = dict(keloglan=(95, 230, 2.2, 6.2), hoca=(70, 190, 1.6, 5.6), battal=(55, 150, 3.6, 8.6), evren=(50, 135, 1.0, 2.6), meydan=(50, 135, 1.2, 2.8), saka=(70, 190, 1.2, 3.2), ic_keloglan=(80, 330, .6, 3.2), ic_hoca=(55, 260, .6, 3.2), ic_battal=(45, 220, .6, 3.2))


def sound(path): x, _ = librosa.load(path, sr=SR); x = x / (np.abs(x).max() + 1e-9); return x


def talk(x):
    """Yalnız konuşulan yerler, arka arkaya."""
    parts = librosa.effects.split(x, top_db=32, frame_length=1024, hop_length=256); return np.concatenate([x[a:b] for a, b in parts]) if len(parts) else x


def shape(x): m = librosa.feature.mfcc(y=talk(x), sr=SR, n_mfcc=20, hop_length=160, n_mels=64)[1:]; return (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)
def far(a, b): d, w = librosa.sequence.dtw(a, b, metric="cosine"); return float(d[-1, -1] / len(w))


truth = {n: shape(np.concatenate([talk(sound("%s/%s.wav" % (CLEAN, p))) for p in parts])) for n, parts in SAID.items()}; plain = {n: [shape(sound(p)) for p in glob.glob("%s/temiz_%s_*.wav" % (HERE, n))] for n in SAID}
for name in WANT:
    rows = []
    for path in sorted(glob.glob("%s/%s_*.wav" % (HERE, name))):
        if not re.fullmatch(name + r"_\d+\.wav", os.path.basename(path)): continue
        x = sound(path); lo, hi, short, long_ = WANT[name]; f, on, _ = librosa.pyin(librosa.effects.trim(x, top_db=35)[0], fmin=45, fmax=420, sr=SR, frame_length=1024); f = f[on & ~np.isnan(f)] if on.any() else np.array([0.]); pitch = float(np.median(f)); swing = float(12 * np.std(np.log2(np.maximum(f, 1) / max(1, pitch)))); on = librosa.effects.split(x, top_db=32); sec = (on[-1][1] - on[0][0]) / SR; loud = librosa.feature.rms(y=x)[0]; breath = float((loud > .02 * loud.max()).mean() - (loud > .2 * loud.max()).mean())
        if name in truth: a = shape(x); near = {k: float(np.mean([far(a, v)] + [far(a, w) for w in plain[k]])) for k, v in truth.items()}; mine = near.pop(name); clear = min(near.values()) / mine; ok = clear > 1.02
        else: mine, clear, ok = 0., 1., True
        score = 2.2 * (clear - 1) - 1.2 * mine + .05 * min(5, swing) + .15 * breath - .9 * (not ok) - .6 * (not lo <= pitch <= hi) - .7 * (not short <= sec <= long_); rows.append((score, path, "%5.2f sn  ses %3.0f Hz  oynama %.1f  soz %.3f  ayrim %.2f %s" % (sec, pitch, swing, mine, clear, "" if ok else "SOZ SUPHELI")))
    if not rows: continue
    rows.sort(reverse=True); pick = next((r for r in rows if r[1].endswith("_%s.wav" % HAND.get(name))), rows[0]); shutil.copyfile(pick[1], "%s/%s.wav" % (HERE, name))
    for r in rows: print("%s %-14s %6.2f  %s" % ("->" if r is pick else "  ", os.path.basename(r[1])[:-4], r[0], r[2]))
