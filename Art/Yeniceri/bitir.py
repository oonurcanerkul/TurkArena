"""Denemelerden okunuşu en doğru ve en canlı olanı seçer, ocağın cevabı ve davulla sahneye dizer.
C:/dev/SesModeli/python/python.exe Art/Yeniceri/bitir.py Art/Yeniceri/ham Art/Yeniceri/okunus <çıktı klasörü> [ad=deneme ...]"""
import glob, os, sys, types, warnings
warnings.filterwarnings("ignore")
import librosa, numpy as np, soundfile
from scipy.signal import butter, sosfilt

SR = 48000; RAW, SPOKEN, OUT = sys.argv[1:4]; HAND = dict(a.split("=") for a in sys.argv[4:]); SOUNDS = "C:/dev/TurkArena/Import/Sounds/"; R = np.random.default_rng(3); os.makedirs(OUT, exist_ok=True)


def shape(x):
    parts = librosa.effects.split(x, top_db=32, frame_length=1024, hop_length=256); x = librosa.effects.preemphasis(np.concatenate([x[a:b] for a, b in parts])); m = librosa.feature.mfcc(y=x, sr=16000, n_mfcc=14, n_fft=1024, win_length=640, hop_length=160, n_mels=32, fmin=120, fmax=6500)[1:]; return (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)


def marks(path, word):
    x, _ = librosa.load(path, sr=16000); s = shape(x); far = {}
    for kind in ("dogru", "ust", "art"): d, w = librosa.sequence.dtw(s, shape(librosa.load("%s/%s_%s.wav" % (SPOKEN, word, kind), sr=16000)[0]), metric="cosine"); far[kind] = float(d[-1, -1] / len(w))
    on = librosa.effects.split(x, top_db=32); sec = (on[-1][1] - on[0][0]) / 16000; f, v, _ = librosa.pyin(x, fmin=60, fmax=480, sr=16000, frame_length=1024); f = f[v & ~np.isnan(f)]
    if len(f) < 5: return dict(gap=-1, off=9, sec=sec, hz=0, top=0, live=0)
    return dict(gap=min(far["ust"], far["art"]) - far["dogru"], off=far["dogru"], sec=sec, hz=float(np.median(f)), top=float(np.percentile(f, 95)), live=float(12 * np.std(np.log2(f / np.median(f)))))


def best(name, word, longest):
    tries = sorted(glob.glob("%s/%s_%s_*.wav" % (RAW, name, word))); m = {p: marks(p, word) for p in tries}
    score = lambda q: 8 * min(q["gap"], .2) - 4 * q["off"] + .1 * min(q["live"], 5) - 1.5 * max(0, q["sec"] - longest) - max(0, q["hz"] - 340) / 50
    pick = next((p for p in tries if p.endswith("_%s.wav" % HAND.get(name + "_" + word))), max(tries, key=lambda p: score(m[p])))
    print("%-7s %-8s %s %s" % (name, word, "SUPHELI" if m[pick]["gap"] < .02 else "       ", "  ".join("%s%s okunus %+.2f/%.2f %.1fsn %d>%dHz" % (">" if p == pick else " ", p[-5], q["gap"], q["off"], q["sec"], q["hz"], q["top"]) for p, q in m.items())), flush=True); return pick


def clean(path, tight=36):
    x, _ = librosa.load(path, sr=SR); on = librosa.effects.split(x, top_db=tight); x = x[max(0, on[0][0] - 960):on[-1][1] + 3600]; x = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), x)
    level = np.sqrt(np.convolve(x ** 2, np.ones(1920) / 1920, "same")) + 1e-4; x = x * np.clip(level / level.max(), .08, 1) ** -.25; x = np.tanh(x / np.percentile(np.abs(x), 99.7) * 1.05); x[:480] *= np.linspace(0, 1, 480); x[-2400:] *= np.linspace(1, 0, 2400); return x


def yard(x, wet=1.):
    """Taş avlu: birkaç duvar yankısı ve kısa kuyruk."""
    out = np.zeros((len(x) + int(1.1 * SR), 2)); out[:len(x)] += x[:, None]; soft = sosfilt(butter(1, 2800, "low", fs=SR, output="sos"), x)
    for wait, gain, pan in ((.061, .16, -.6), (.097, .13, .7), (.151, .1, -.3), (.233, .08, .4), (.34, .06, -.5), (.47, .04, .5), (.63, .026, 0)): i = int(wait * SR); out[i:i + len(x)] += np.stack([soft * (1 - pan), soft * (1 + pan)], 1) * gain * wet
    return out


def edge(x, down=22):
    """Sesin başladığı ve bittiği an (sn): en gür yerinden down dB aşağısı."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same")); k = np.flatnonzero(e > e.max() * 10 ** (-down / 20)); return k[0] / SR, k[-1] / SR


def warp(x, src, dst):
    """Sesi perdesini bozmadan yeni zamana oturtur: src anları (sn) dst anlarına gelir."""
    D = librosa.stft(np.pad(x, (0, 4096)).astype(np.float32), n_fft=2048, hop_length=512); step = np.clip(np.interp(np.arange(int(dst[-1] * SR / 512) + 1) * 512 / SR, dst, src) * SR / 512, 0, D.shape[1] - 2); go = np.pi * 512 * np.linspace(0, 1, D.shape[0]); ph = np.angle(D[:, 0]); out = np.zeros((D.shape[0], len(step)), complex); mag, ang = np.abs(D), np.angle(D)
    for n, s in enumerate(step): k = int(s); a = s - k; out[:, n] = ((1 - a) * mag[:, k] + a * mag[:, k + 1]) * np.exp(1j * ph); q = ang[:, k + 1] - ang[:, k] - go; ph = ph + go + q - 2 * np.pi * np.round(q / 2 / np.pi)
    return librosa.istft(out, hop_length=512, length=int(dst[-1] * SR)).astype(np.float64)


def follow(x, lead):
    """x'in hecelerini lead ile aynı âna getirir."""
    m = [librosa.feature.mfcc(y=librosa.effects.preemphasis(librosa.resample(v, orig_sr=SR, target_sr=16000)), sr=16000, n_mfcc=13, n_fft=512, hop_length=160, n_mels=32, fmin=100, fmax=6500) for v in (lead, x)]; m = [(q - q.mean(1, keepdims=True)) / (q.std(1, keepdims=True) + 1e-6) for q in m]
    path = librosa.sequence.dtw(m[0], m[1], metric="cosine")[1][::-1] * .01; end = len(lead) / SR; dst = np.arange(0, end + .001, max(.07, end / 14)); dst[-1] = end; src = np.array([np.median(path[np.abs(path[:, 0] - q) < .025, 1]) for q in dst]); src[0], src[-1] = 0, len(x) / SR; return warp(x, np.maximum.accumulate(src + np.arange(len(src)) * 1e-5), dst)


def slip(x, lead):
    """x'in heceleri lead'den kaç ms kayıyor: üç ayrı bölgede ölçülür, en kötüsü alınır."""
    e = lambda q: (lambda r: np.log(r + r.max() * .03))(np.sqrt(np.convolve(q ** 2, np.ones(960) / 960, "same"))[::96]); a, b = e(lead), e(x); n = min(len(a), len(b)); a, b = (np.convolve(np.diff(q[:n]), np.ones(15), "same") for q in (a, b)); worst = 0
    for lo, hi in ((0, n), (0, n // 2), (n // 2, n)): lo, hi = max(lo, 40), min(hi, n - 41); worst = max(worst, 2 * abs(max(range(-40, 41), key=lambda k: float(np.dot(a[lo:hi], b[lo + k:hi + k])))))
    return worst

def unison(voices, lead, men, name):
    """Tam hep bir ağızdan: her ses lead'in hecelerine oturur, kişiler yalnız perde, tını ve yerce ayrılır; en çok 8 ms oynar."""
    end = len(lead) / SR; out = np.zeros((int((end + 1.1) * SR), 2)); hits = []; dropped = 0; slips = []
    for k in range(4 * men):
        if len(hits) == men: break
        x = voices[k % len(voices)]; x = librosa.resample(x, orig_sr=SR, target_sr=int(SR / R.uniform(.84, 1.03))); x = x / np.abs(x).max(); x = min((warp(x, [0, len(x) / SR], [0, end]), follow(x, lead)), key=lambda y: slip(y, lead)); off = slip(x, lead); a, b = edge(x); x = np.pad(x, (0, max(0, len(lead) - len(x))))[:len(lead)]
        if off > 12: dropped += 1; continue
        gate = np.sqrt(np.convolve(lead ** 2, np.ones(960) / 960, "same")); x = x * np.clip(gate / gate.max() * 9, 0, 1); far = 0 if len(hits) < 5 else R.uniform(.2, 1); x = sosfilt(butter(1, 7500 - 4000 * far, "low", fs=SR, output="sos"), x) * (1 - .55 * far); pan = 0 if not hits else R.uniform(-.85, .85); i = int(R.uniform(0, .008) * SR); out[i:i + len(x)] += x[:, None] * np.array([1 - pan, 1 + pan]); hits.append((a, b)); slips.append(off)
    a, b = np.array(hits).T; print("%s: %d kisi, hece kaymasi ortalama %.0f, en cok %d ms, baslangic farki %d ms, elenen %d" % (name, len(hits), np.mean(slips), max(slips), 1000 * np.ptp(a), dropped), flush=True); return out / np.abs(out).max()


def answer(word):
    """Ocağın tek sözlü cevabı ("Kalktı!", "Bilendi!")."""
    v = [clean(best(m, word, 1.3), 30) for m in ("e1", "e2", "e3", "e4")]; v = [x[int(max(0, edge(x)[0] - .015) * SR):int((edge(x)[1] + .05) * SR)] for x in v]; out = unison(v, sorted(v, key=len)[1], 24, word); return near(out)


def near(out): echo = yard(out.mean(1), .7)[:len(out)]; echo[:, :] -= out.mean(1)[:, None]; out = out + echo * .6; return out / np.abs(out).max()


def shorter(x, a, cut):
    """Uzayan ünlünün ortasından cut saniye çıkarır; dalganın en uyduğu yerden ekler, dikiş duyulmaz."""
    i, w = int(a * SR), int(.07 * SR); base = i + int(cut * SR); at = max(range(base - 700, base + 700, 2), key=lambda k: float(np.dot(x[i:i + w], x[k:k + w]))); mix = np.linspace(0, 1, w); return np.concatenate([x[:i], x[i:i + w] * np.sqrt(1 - mix) + x[at:at + w] * np.sqrt(mix), x[at + w:]])

def ear(x):
    """Küçük hoparlörden kulağa gelen güç: 300 Hz altı verilmez, kulak da pesi az duyar (A eğrisi)."""
    x = np.asarray(x); x = x.mean(1) if x.ndim > 1 else x; f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1.); a = 12194 ** 2 * f ** 4 / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2)); y = np.fft.irfft(np.fft.rfft(x) * a / np.sqrt(1 + (300 / f) ** 4), len(x)); r = np.sqrt(np.convolve(y ** 2, np.ones(4800) / 4800, "same"))[::2400]; return float(np.sort(r)[-max(4, len(r) // 3):].mean())


hit, sr = soundfile.read(SOUNDS + "DavulTek.wav"); hit = hit if hit.ndim > 1 else np.stack([hit, hit], 1); hit = np.stack([librosa.resample(hit[:, c], orig_sr=sr, target_sr=SR) for c in (0, 1)], 1); hit /= np.abs(hit).max(); one = hit[:int(.42 * SR)].copy(); one[-4800:] *= np.linspace(1, 0, 4800)[:, None]
crowd = {w: answer(w) for w in ("kalkti", "bilendi")}; cry = soundfile.read(RAW + "/huu/koro.wav")[0] if glob.glob(RAW + "/huu/koro.wav") else None          # ocağın "Huuuuu!"su, huuu.py kurar
for order, who in enumerate(("vakur", "gur", "kulhan"), 1):
    if not glob.glob("%s/%s_ocak_*.wav" % (RAW, who)): continue                       # yalnız seçilen ses saklandı
    # gür sesin son cümlesi ilk örnekteki alaycı okunuştur (kullanıcı istedi)
    lines = [clean(best("vakur" if who == "gur" and w == "tokat" else who, w, s)) for w, s in (("ocak", 3.2), ("yatagan", 2.6), ("tokat", 4.6))]; lines = [librosa.effects.pitch_shift(x, sr=SR, n_steps=n) if n else x for x, n in zip(lines, dict(vakur=(-3.2, -.8, 0), gur=(-3., -3., 0), kulhan=(0, 0, 0))[who])]; out = np.zeros((int(34 * SR), 2)); at = 0.

    def put(x, when, gain):
        i = int(when * SR); n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * gain
    put(one, .15, .75); at = 1.55
    if cry is not None:                                                                 # önce uzun çağrı, ocak hep bir ağızdan "Huuuuu!" diye karşılık verir
        call = shorter(clean(best(who, "bismisah", 3.)), 1.3, .7); f, v, _ = librosa.pyin(librosa.resample(call, orig_sr=SR, target_sr=16000), fmin=60, fmax=480, sr=16000, frame_length=1024); f = f[v & ~np.isnan(f)]; hz = float(np.median(f)) if len(f) else 330.
        call = librosa.effects.pitch_shift(call, sr=SR, n_steps=float(np.clip(12 * np.log2(330 / hz), -4.5, 0))); long = len(call) / SR
        if long < 1.9: tail = int(len(call) * .45); call = np.concatenate([call[:tail], librosa.effects.time_stretch(call[tail:], rate=max(.5, (len(call) - tail) / SR / (1.9 - tail / SR)))])
        print("bismisah %.1f > %.1f sn, %d Hz" % (long, len(call) / SR, hz)); put(yard(call, .6), at, .85); at += len(call) / SR + .2; loud = .85 * ear(call) / ear(cry) * 1.65; print("huuu kazanci %.2f, basladigi an %.1f sn" % (loud, at)); put(cry, at, loud); at += 2.95
    for line, word in zip(lines[:2], ("kalkti", "bilendi")):
        put(yard(line), at, 1.08); at += len(line) / SR + .12; put(crowd[word], at, .84); put(one, at, .5); at += 1.95
    at += .35; low = lines[2]; level = np.sqrt(np.convolve(low ** 2, np.ones(3840) / 3840, "same")) + 1e-4; lines[2] = low * np.clip(level / level.max(), .1, 1) ** -.45; soft = .8 * ear(lines[0]) / ear(lines[2]) * .95; print("tokat kazanci %.2f" % soft); put(yard(lines[2], .15), at, soft * 1.35); at += len(lines[2]) / SR + .25; put(one, at, .8); out = out[:int((at + 1.2) * SR)]; out[-9600:] *= np.linspace(1, 0, 9600)[:, None]
    out = out / np.percentile(np.abs(out), 99.97) * .88; out = np.where(np.abs(out) > .8, np.sign(out) * (.8 + .09 * np.tanh((np.abs(out) - .8) / .09)), out); soundfile.write("%s/yeniceri_%d_%s.mp3" % (OUT, order, who), out, SR); print("== %d %s %.1f sn" % (order, who, len(out) / SR), flush=True)
