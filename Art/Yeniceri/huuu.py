"""Gemini'nin seçtiği gerçek bağırışlardan "Huuuuu!" kalabalığı.
CAP=2.5 python huuu.py <bitir.py> <ham> <okunus> <çıktı.mp3> dosya.wav[:saniye] ..."""
import sys
from scipy.signal import lfilter
import os; CAP = float(os.environ.get("CAP", "3")); FINAL, PICKS = sys.argv[4], sys.argv[5:]; src = open(sys.argv[1], encoding="utf-8").read(); src = src[:src.index("hit, sr = soundfile.read(")]; sys.argv = ["x", sys.argv[2], sys.argv[3], os.path.dirname(FINAL) if "os" in globals() else FINAL.rsplit("\\", 1)[0].rsplit("/", 1)[0]]; exec(src)


def bell(x, hz, db, q):
    a = 10 ** (db / 40); w = 2 * np.pi * hz / SR; al = np.sin(w) / 2 / q; c = -2 * np.cos(w); return lfilter(np.array([1 + al * a, c, 1 - al * a]) / (1 + al / a), np.array([1 + al / a, c, 1 - al / a]) / (1 + al / a), x, axis=0)


def shape(s):
    """Sesin ağız biçimi (perdeden bağımsız zarf)."""
    c = np.fft.irfft(np.log(np.abs(s) + 1e-5), axis=0); c[110:-110] = 0; return np.fft.rfft(c, axis=0).real


def shift(x, semi, mouth=1.):
    """Perdeyi kaydırır; ağız biçimi yerinde kalır ya da mouth kadar büyür (başka biri gibi)."""
    if abs(semi) < .05 and mouth == 1: return x
    y = librosa.effects.pitch_shift(x, sr=SR, n_steps=semi)[:len(x)]; a, b = (librosa.stft(q, n_fft=2048, hop_length=512) for q in (x, y)); e = shape(a); row = np.clip(np.arange(len(e)) / mouth, 0, len(e) - 1); low = row.astype(int); part = (row - low)[:, None]; e = e[low] * (1 - part) + e[np.minimum(low + 1, len(e) - 1)] * part; return librosa.istft(b * np.exp(np.clip(e - shape(b), -2, 2)), hop_length=512, length=len(x))


pool = []
for p in PICKS:
    q, _, cut = p.replace(":\\", "|\\").replace(":/", "|/").partition(":"); q = q.replace("|", ":"); x, _ = librosa.load(q, sr=SR); x = sosfilt(butter(2, 90, "high", fs=SR, output="sos"), x); a, b = edge(x, 24); x = x[int(max(0, a - .03) * SR):int((b + .08) * SR)]; x = x[:int(float(cut) * SR)] if cut else x; low = librosa.resample(x, orig_sr=SR, target_sr=16000)
    f, v, _ = librosa.pyin(low, fmin=80, fmax=520, sr=16000, frame_length=1024); f = f[v & ~np.isnan(f)]; hz = float(np.median(f)) if len(f) else 210.; pool.append((x / np.sqrt(np.mean(x ** 2)), hz)); print(os.path.basename(q), "%.1f sn %d Hz" % (len(x) / SR, hz))
men = 3 * len(pool); LONG = 2.5; out = np.zeros((int((LONG + 1.6) * SR), 2))
for k in range(men):
    x, hz = pool[k % len(pool)]; goal = R.uniform(200, 232) if k % 4 else R.uniform(168, 195); semi = float(np.clip(12 * np.log2(goal / hz), -CAP if k < 12 else -CAP - 1.5, 3)) + (0 if k < len(pool) else R.choice((-1, 1)) * R.uniform(.2, .8)); y = shift(x, semi, 1. if k < len(pool) else R.choice((-1, 1)) * R.uniform(.035, .09) + 1); sec = len(y) / SR; long = float(np.clip(LONG * R.uniform(.84, 1) / sec, .88, 1.22)) * sec
    y = warp(y, [0, min(.25, sec * .2), sec], [0, min(.25, sec * .2), long]); tail = int(min(R.uniform(.3, .7), long * .35) * SR); y[-tail:] *= np.cos(np.linspace(0, np.pi / 2, tail)) ** 1.3; far = 0 if k < 6 else R.uniform(.2, 1); y = sosfilt(butter(1, 14000 - 5500 * far, "low", fs=SR, output="sos"), y) * (1 - .45 * far); pan = 0 if k == 0 else R.choice((-1, 1)) * R.uniform(.15, .6) if k < 8 else R.choice((-1, 1)) * R.uniform(.5, .95); i = int((R.uniform(0, .015) if k < 6 else R.uniform(.005, .04)) * SR); n = min(len(y), len(out) - i); out[i:i + n] += y[:n, None] * np.array([1 - pan, 1 + pan])
out *= np.interp(np.arange(len(out)) / SR, [0, .4, 1.2, 2.2], [1, 1.1, 1.75, 1.8])[:, None]; out = sosfilt(butter(2, 110, "high", fs=SR, output="sos"), bell(bell(bell(out, 200, 2.5, .9), 330, -2.5, 1.2), 3000, 2.5, .9), axis=0); out /= np.abs(out).max(); out = .92 * out + .08 * np.tanh(4 * out); dry = out.mean(1); wet = yard(dry, 1.1)[:len(out)] - dry[:, None]; late = int(.03 * SR); out[late:] += wet[:-late] * .22; hu = out / np.abs(out).max(); soundfile.write(RAW + "/huu/koro.wav", hu * .98, SR, subtype="PCM_16")
call = shorter(clean(RAW + "/gur_bismisah_4.wav"), 1.3, .7); call = librosa.effects.pitch_shift(call, sr=SR, n_steps=-3.4); full = np.zeros((int(8 * SR), 2)); at = .25


def put(x, when, gain): i = int(when * SR); n = min(len(x), len(full) - i); full[i:i + n] += x[:n] * gain


put(yard(call, .6), at, .85); at += len(call) / SR + .2; put(hu, at, .85 * ear(call) / ear(hu) * 1.65); y = full[:int((at + LONG + .9) * SR)]; y[-14400:] *= np.linspace(1, 0, 14400)[:, None]; top = np.percentile(np.abs(y), 99.97); y = y / top * .88; y = np.where(np.abs(y) > .8, np.sign(y) * (.8 + .09 * np.tanh((np.abs(y) - .8) / .09)), y); soundfile.write(FINAL, y, SR); print("== %d kisi, %.1f sn, Huuu %.1f. saniyede" % (men, len(y) / SR, at))
