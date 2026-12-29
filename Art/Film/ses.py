"""Fragmanın konuşmaları: konus.ps1'in ham okuduğu repliklere nefes, titreme ve kısıklık katar, sahne sırasına dizer.
<Blender>/5.3/python/bin/python.exe Art/Film/ses.py <ham klasör> <çıktı klasörü>
Her sahne için iki dosya yazar: replik_<ad>.wav duyulan ses, dudak_<ad>.wav aynı saatte duran temiz ses (yüz hareketi bundan çıkarılır).
Kullanıcı kendi sesini verirse ham klasördeki aynı adlı dosyayı değiştirmek yeter."""
import json
import os
import sys
import wave
import numpy as np

SR = 48000
R = np.random.default_rng(1071)
#          ses yolu tınısı (<1 kalın, iri), kısıklık, titreme (perde, genlik), hız (Hz), hırıltı
VOICE = dict(keloglan=dict(body=1.05, hush=.42, wave=.022, shake=.34, rate=6.3, gravel=.0),
             hoca=dict(body=.95, hush=.36, wave=.015, shake=.22, rate=4.6, gravel=.10),
             battal=dict(body=.88, hush=.30, wave=.008, shake=.12, rate=4.0, gravel=.30),
             anlatan=dict(body=.80, hush=.16, wave=.0, shake=.0, rate=4., gravel=.34))
# sahne: (başlangıç, tür, ad, güç) sırayla; sayı = önceki parçadan sonraki boşluk (sn)
SCENES = dict(
    keloglan=("keloglan", [(.10, "hic", 3, .55), (.12, "soz", "keloglan_1", 1.), (.30, "hic", 2, .7), (.10, "soz", "keloglan_2", .82), (.10, "ver", 1.1, .6)]),
    hoca=("hoca", [(.15, "al", .8, .4), (.10, "soz", "hoca_1", .95), (.85, "ver", .5, .35), (.25, "soz", "hoca_2", .85), (.15, "ver", 1.3, .55)]),
    battal=("battal", [(.10, "al", .7, .6), (.05, "soz", "battal_1", 1.), (.55, "al", .55, .45), (.05, "soz", "battal_2", .92), (.45, "soz", "battal_3", .85), (.10, "ver", 1.2, .6)]),
    evren=("anlatan", [(.05, "soz", "anlatan_1", 1.)]), meydan=("anlatan", [(.05, "soz", "anlatan_2", 1.)]), saka=("hoca", [(.05, "soz", "hoca_3", 1.)]), tutarsa=("hoca", []))


def load(path):
    with wave.open(path, "rb") as f:
        sr, ch, n = f.getframerate(), f.getnchannels(), f.getnframes(); x = np.frombuffer(f.readframes(n), "<i2").reshape(-1, ch).mean(1) / 32768.
    m = int(round(len(x) * SR / sr)); X = np.fft.rfft(x); Y = np.zeros(m // 2 + 1, complex); k = min(len(X), len(Y)); Y[:k] = X[:k]; return np.fft.irfft(Y, m) * m / len(x)


def save(path, x):
    x = np.atleast_2d(x)
    with wave.open(path, "wb") as f: f.setnchannels(x.shape[0]); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())


def band(x, lo, hi, soft=.3):
    k = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1); return np.fft.irfft(np.fft.rfft(x) / (1 + (lo / k) ** (2 / soft)) / (1 + (k / hi) ** (2 / soft)), len(x))


def level(x, ms=20): n = int(SR * ms / 1000); return np.sqrt(np.convolve(x * x, np.ones(n) / n, "same") + 1e-12)
def trim(x, k=.02): e = level(x); i = np.flatnonzero(e > k * e.max()); return x[max(0, i[0] - 600):i[-1] + 2400]
def warp(x, where): return np.interp(where, np.arange(len(x)), x, 0, 0)


def split(x, order=54, size=1920, hop=480):
    """Doğrusal öngörü: ses yolunun biçimi (kutuplar) ve gırtlaktan çıkan ham ses."""
    w = np.hanning(size); n = (len(x) + size) // hop + 1; pad = np.concatenate([np.zeros(size // 2), x, np.zeros(2 * size + hop)]); F = np.stack([pad[i * hop:i * hop + size] for i in range(n)]) * w
    S = np.abs(np.fft.rfft(F, 2 * size)) ** 2; r = np.fft.irfft(S)[:, :order + 1]; r[:, 0] = r[:, 0] * 1.0002 + 1e-7; idx = np.abs(np.subtract.outer(np.arange(order), np.arange(order))); a = np.linalg.solve(r[:, idx], r[:, 1:, None])[..., 0]; return F, a, n


def husky(x, hush, gravel):
    """Kısık ses: titreşimin bir kısmı yerini havaya bırakır, seslinin biçimi aynı kalır. Cümle sonuna doğru artar."""
    size, hop = 1920, 480; F, a, n = split(x); K = 4096; P = np.fft.rfft(np.concatenate([np.ones((n, 1)), -a], 1), K); X = np.fft.rfft(F, K); E = X * P; e = np.sqrt((np.abs(E) ** 2).mean(1, keepdims=True)); N = R.standard_normal((n, K // 2 + 1)) + 1j * R.standard_normal((n, K // 2 + 1)); N *= e / np.sqrt(2)
    tilt = np.clip(np.fft.rfftfreq(K, 1 / SR) / 2200, .12, 1.) ** .7; h = np.clip(hush * (.75 + .6 * np.linspace(0, 1, n) ** 2), 0, .92)[:, None]; mix = np.sqrt(1 - h) * E + np.sqrt(h) * N * tilt * 1.15; Y = np.fft.irfft(mix / P, K)[:, :size] * np.hanning(size); out = np.zeros(n * hop + size); norm = np.zeros_like(out)
    for i in range(n): out[i * hop:i * hop + size] += Y[i]; norm[i * hop:i * hop + size] += np.hanning(size) ** 2
    y = (out / np.maximum(norm, .2))[size // 2:size // 2 + len(x)]
    if gravel: q = np.arange(len(y)) / SR; y = y * (1 - gravel * .5 + gravel * .5 * np.sin(2 * np.pi * np.cumsum(38 + 9 * np.interp(q, np.linspace(0, q[-1], 60), R.standard_normal(60))) / SR)); y = np.tanh(y / (np.abs(y).max() + 1e-9) * (1 + 2 * gravel)) * np.abs(y).max()
    return y


def speak(raw, v, power):
    """Dönen: işlenmiş ses ve aynı uzunlukta temiz ses."""
    x = trim(raw); x = x / np.abs(x).max(); body = v["body"]; n = int(len(x) / 1.); t = np.arange(n) / SR; clean = x.copy()
    drift = np.cumsum(np.interp(t, np.linspace(0, t[-1], max(4, int(t[-1] * 7))), R.standard_normal(max(4, int(t[-1] * 7))))) / SR
    move = v["wave"] * (np.sin(2 * np.pi * v["rate"] * t + 1.2 * drift) + .5 * np.sin(2 * np.pi * v["rate"] * 1.7 * t)) * np.linspace(.5, 1.3, n); where = np.cumsum(1 + move); where *= (n - 1) / where[-1]; x = warp(x, where)
    if body != 1.:                                                                       # ses yolunu büyüt: kalın ya da genç tını, süre değişmez
        size, hop = 1920, 480; F, a, m = split(x); K = 4096; A = 1 / np.abs(np.fft.rfft(np.concatenate([np.ones((m, 1)), -a], 1), K)); f = np.arange(K // 2 + 1); B = np.stack([np.interp(f / body, f, k) for k in A]); X = np.fft.rfft(F, K) * np.clip(B / A, .05, 12); Y = np.fft.irfft(X, K)[:, :size] * np.hanning(size); out = np.zeros(m * hop + size); norm = np.zeros_like(out)
        for i in range(m): out[i * hop:i * hop + size] += Y[i]; norm[i * hop:i * hop + size] += np.hanning(size) ** 2
        x = (out / np.maximum(norm, .2))[size // 2:size // 2 + n]
    x = husky(x, v["hush"], v["gravel"]); x *= 1 - v["shake"] * (.5 + .5 * np.sin(2 * np.pi * v["rate"] * .93 * t + 2 * drift)) * np.linspace(.4, 1., n)
    x = band(x, 85, 9500); x = x / (np.percentile(np.abs(x), 99.7) + 1e-9); x = np.tanh(1.15 * x) * power; k = 480; x[:k] *= np.linspace(0, 1, k); x[-2400:] *= np.linspace(1, 0, 2400); return x, clean * power


def air(sec, inward, v, power):
    """Nefes: ağız biçimli hava. Alış ince ve hızlanır, veriş kalın ve söner."""
    n = int(sec * SR); t = np.arange(n) / n; x = R.standard_normal(n + 4800)[:n]; k = v["body"]; peaks = ((1250, 1.), (2700, .7), (4600, .35)) if inward else ((620, 1.), (1500, .7), (2800, .25)); y = sum(g * band(x, f * k * .72, f * k * 1.35) for f, g in peaks)
    e = np.minimum(1, t / .55) ** 1.4 * np.minimum(1, (1 - t) / .10) if inward else np.minimum(1, t / .10) * (1 - t) ** 1.6; e = e * (1 - .35 * v["shake"] * (1 + np.sin(2 * np.pi * 7.5 * t * sec + .6))); y = y * e; return y / np.abs(y).max() * power * .34


def sob(count, v, power):
    """Hıçkırarak alınan nefes: birbirini kesen kısa alışlar."""
    parts = []
    for i in range(count): parts += [air(.17 + .05 * R.random(), True, v, power * (.65 + .35 * i / max(1, count - 1))), np.zeros(int(SR * (.035 + .03 * R.random())))]
    return np.concatenate(parts)


def scene(name, raw):
    who, plan = SCENES[name]; v = VOICE[who]; heard, clean, marks = [], [], []; now = 0
    for gap, kind, what, power in plan:
        g = np.zeros(int(gap * SR)); heard.append(g); clean.append(g); now += len(g)
        if kind == "soz": a, b = speak(load("%s/%s.wav" % (raw, what)), v, power); marks.append((what, round(now / SR, 2), round((now + len(a)) / SR, 2)))
        else: a = sob(what, v, power) if kind == "hic" else air(what, kind == "al", v, power); b = np.zeros(len(a)); marks.append((kind, round(now / SR, 2), round((now + len(a)) / SR, 2)))
        heard.append(a); clean.append(b); now += len(a)
    return np.concatenate(heard), np.concatenate(clean), marks


# ---------- duygulu kayıt (seslendir.py ya da gerçek kişi): ses olduğu gibi kalır, yalnız sözler sahnedeki yerine oturur
# sahne: (sahnenin en uzun süresi, [her parçanın başlaması istenen an], başta alınan nefes: tür, ne zaman, ne kadar, güç)
PLACE = dict(keloglan=(6.3, [.05, 2.45, 4.25], []), hoca=(6.1, [1.05, 3.5], [("al", .15, .8, .35)]), battal=(8.9, [.85, 4.5, 6.6], [("al", .10, .7, .45), ("al", 3.85, .55, .35)]),
             evren=(2.0, [.05], []), meydan=(2.7, [.05], []), saka=(2.6, [.05], []), tutarsa=(2.9, [.05], []))


LEAD = dict(keloglan=.93)          # kaydın başındaki nefes: alt yazı bundan sonra çıkar


def phrases(x, count):
    """Kaydı en uzun suskunluklardan böler; uçlara nefes payı bırakır."""
    e = level(x, 30); on = np.flatnonzero(e > .035 * e.max()); jump = np.flatnonzero(np.diff(on) > SR * .10); cut = sorted(jump[np.argsort(np.diff(on)[jump])[::-1][:count - 1]]) if count > 1 else []; edges = [on[0]] + [q for c in cut for q in (on[c], on[c + 1])] + [on[-1]]; out = []
    for k in range(len(edges) // 2):
        a, b = max(0, edges[2 * k] - int(.05 * SR)), min(len(x), edges[2 * k + 1] + int(.16 * SR)); y = x[a:b].copy(); n = int(.02 * SR); m = int(.09 * SR); y[:n] *= np.linspace(0, 1, n); y[-m:] *= np.linspace(1, 0, m) ** 1.5; out.append(y)
    return out


def natural(name, path):
    who = SCENES[name][0]; v = VOICE[who]; far, starts, breaths = PLACE[name]; x = band(load(path), 62, 15000); x = x / (np.percentile(np.abs(x), 99.8) + 1e-9); parts = phrases(x, len(starts)); clean = np.zeros(int(far * SR)); marks = []; free = -.12; need = sum(len(p) for p in parts) / SR
    for k, p in enumerate(parts):
        rest = sum(len(q) for q in parts[k:]) / SR + .12 * (len(parts) - k - 1); a = min(max(starts[k] if k < len(starts) else 0., free + .12), max(free, far - rest)); i = int(a * SR); n = min(len(p), len(clean) - i); clean[i:i + n] += p[:n]; free = a + n / SR; marks.append(("soz", round(a, 2), round(free, 2)))
    heard = np.tanh(1.1 * clean) / np.tanh(1.1)
    for kind, a, long_, power in breaths:
        y = sob(long_, v, power) if kind == "hic" else air(long_, True, v, power); i = int(a * SR); n = min(len(y), int(next((m[1] for m in marks if m[1] > a), far) * SR) - i)
        if n > 0: y = y[:n].copy(); m = min(n, 960); y[-m:] *= np.linspace(1, 0, m); heard[i:i + n] += y * .7
    print(name, "dogal: soz %.2f sn, son %.2f / %.2f" % (need, free, far)); return heard, clean, marks


if __name__ == "__main__":
    raw, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); every = {}; rich = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(raw)), "ham_duygu")
    for who in ("keloglan", "hoca", "battal"):                                         # iç çekişler
        if os.path.exists("%s/ic_%s.wav" % (rich, who)): x = trim(band(load("%s/ic_%s.wav" % (rich, who)), 60, 14000)); x = x / np.abs(x).max(); n = int(.05 * SR); m = int(.25 * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); save("%s/ic_%s.wav" % (out, who), x * .9)
    for name in SCENES:
        a, b, marks = natural(name, "%s/%s.wav" % (rich, name)) if os.path.exists("%s/%s.wav" % (rich, name)) else scene(name, raw); save("%s/replik_%s.wav" % (out, name), a / np.abs(a).max() * .9); save("%s/dudak_%s.wav" % (out, name), np.concatenate([b, np.zeros(SR // 4)])); every[name] = dict(sure=round(len(a) / SR, 2), an=marks, nefes=LEAD.get(name, 0.)); print(name, every[name], flush=True)
    json.dump(every, open(out + "/konusma.json", "w"), indent=1)
