"""Silah sesleri: gerçek kılıç, balta, mızrak ve yay kayıtlarından kesilir, üretilmiş ses yok.

C:/dev/SesModeli/python/python.exe -I Art/savas.py <kayıt klasörü> <çıktı klasörü> [ses,ses]

Kayıtlar: OpenGameArt, "Medieval SFX Weapon on Weapon" ve "Medieval SFX Textures" (CC0, Docs/KAYNAKLAR.md).
Kayıt klasörünün altındaki bütün .wav dosyaları adıyla bulunur.
Savurmaların en gür anı ArenaGameMode.cpp içindeki SavurPeak (.14) ve HeavyPeak (.26) ile aynı olmalı.
"""
import glob, os, sys
import numpy as np, soundfile as sf
from scipy.ndimage import gaussian_filter, maximum_filter1d, minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, istft, resample_poly, sosfiltfilt, stft

SRC, OUT = sys.argv[1:3]; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None
SR = 48000; R = np.random.default_rng(7); CACHE = {}
FILES = {os.path.basename(p)[:-4]: p for p in glob.glob(SRC + "/**/*.wav", recursive=True)}


def cut(x, lo=None, hi=None):
    if lo: x = sosfiltfilt(butter(4, lo, "high", fs=SR, output="sos"), x)
    return sosfiltfilt(butter(4, hi, "low", fs=SR, output="sos"), x) if hi else x


def load(name, lo):
    if (name, lo) not in CACHE:
        x, r = sf.read(FILES[name], always_2d=True); CACHE[name, lo] = cut(resample_poly(x.mean(1), SR, r), lo)
    return CACHE[name, lo]


def quiet(name, lo):
    """Kaydın dip hışırtısı: sessiz anlardan ölçülür, her perdeden ayrı ayrı düşülür. Savurma ile ok geçişi o kadar hafiftir ki hışırtı yanlarında duyulur."""
    if (name, lo, "q") not in CACHE:
        x = load(name, lo); f, q, Z = stft(x, SR, nperseg=1024, noverlap=768); S = np.abs(Z); base = np.percentile(S, 20, axis=1, keepdims=True); g = np.clip(1 - (2.6 * base / (S + 1e-12)) ** 2, 0, 1); g = np.maximum(gaussian_filter(g, (2.5, 1.2)), .02)
        y = istft(Z * g, SR, nperseg=1024, noverlap=768)[1]; CACHE[name, lo, "q"] = cut(y[:len(x)], None, 9500)
    return CACHE[name, lo, "q"]


def power(x, win): return np.sqrt(uniform_filter1d(x ** 2, int(win * SR)) + 1e-14)


def takes(name, lo, win, gap):
    """Dosyadaki ayrı vuruşların en gür anları, en gürü önde."""
    e = power(load(name, lo), win); out = []; left = e.copy(); g = int(gap * SR)
    while left.max() > e.max() * .25 and len(out) < 12:
        p = int(left.argmax()); out.append(p); left[max(0, p - g):p + g] = 0
    return out, e


def grab(name, n, before, after, speed=1., lo=60, win=.004, gap=.3, hi=None):
    """n. gür vuruş; (ses, en gür anın yeri). speed < 1 daha ağır ve pes bir cisim gibi duyulur."""
    x = load(name, lo); ps, e = takes(name, lo, win, gap); p = ps[n]
    nxt = min([q for q in ps if q > p], default=len(x)); prv = max([q for q in ps if q < p], default=0)
    a = max(0, p - int(before * speed * SR), (prv + p) // 2); b = min(len(x), p + int(after * SR), max(p + int(.08 * SR), nxt - int(.06 * SR)))
    y = x[a:b].copy(); k = p - a; f = min(k, int(.004 * SR)) or 1; y[:f] *= np.linspace(0, 1, f); m = max(1, int((b - p) * .5)); y[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    if speed != 1: y = resample_poly(y, 100, int(round(100 * speed))); k = int(k / speed)
    y = cut(y, None, hi) if hi else y
    return y / np.abs(y).max(), k


def swing(name, n, half, speed=1., lo=170):
    """Havayı yaran savurma: rüzgâr uğultusu süzülür, iki yanı yumuşakça söner ki kayıt hışırtısı kalmasın."""
    x = quiet(name, lo); ps, _ = takes(name, lo, .03, .45); p = ps[n]; h = int(half * SR); a, b = max(0, p - h), min(len(x), p + int(1.25 * h)); y = x[a:b].copy(); k = p - a
    y[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 1.6; y[k:] *= np.cos(np.linspace(0, np.pi / 2, len(y) - k)) ** 1.6
    if speed != 1: y = resample_poly(y, 100, int(round(100 * speed))); k = int(k / speed)
    return y / np.abs(y).max(), k


def bit(name, when, before, after, speed=1., lo=250):
    """Belli bir andaki ses, iki yanı yumuşak: okların kulağın dibinden geçişi gibi uzun kayıtların içinden kesilir."""
    x = quiet(name, lo); i = int(when * SR); w = int(.04 * SR); p = i - w + int(power(x, .012)[i - w:i + w].argmax()); a, b = max(0, p - int(before * speed * SR)), min(len(x), p + int(after * speed * SR)); y = x[a:b].copy(); k = p - a
    y[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2; y[k:] *= np.cos(np.linspace(0, np.pi / 2, len(y) - k)) ** 1.4
    if speed != 1: y = resample_poly(y, 100, int(round(100 * speed))); k = int(k / speed)
    return y / np.abs(y).max(), k


def ring(name, when, sec=.95, lift=48, speed=1.):
    """Çeliğin çınladığı vuruş. Kayıt odası kupkuru olduğu için çınlama çabuk kaybolur; kuyruk saniyede lift dB kaldırılır, çeliğin kendi sesi duyulur."""
    x = load(name, 260); i = int(when * SR); p = i + int(np.abs(x[i:i + int(.09 * SR)]).argmax()); y = x[max(0, p - 240):p + int(sec * SR)].copy(); k = min(p, 240)
    e = power(y, .01); after = e[k + int(.12 * SR):]; again = np.flatnonzero(after > .3 * e.max())
    if len(again): y = y[:k + int(.12 * SR) + again[0] - int(.012 * SR)]                    # sıradaki vuruş karışmasın
    q = np.maximum(0, np.arange(len(y)) - k) / SR; y *= 10 ** (np.minimum(q, .55) * lift / 20); y[:k] *= np.linspace(0, 1, k); y *= np.minimum(1, (len(y) - np.arange(len(y))) / (.45 * len(y))) ** 1.5
    if speed != 1: y = resample_poly(y, 100, int(round(100 * speed))); k = int(k / speed)
    return y / np.abs(y).max(), k


def mix(sec, *parts):
    out = np.zeros(int(sec * SR))
    for (y, k), when, gain in parts:
        i = int(when * SR) - k; j = max(0, -i); i = max(0, i); n = min(len(y) - j, len(out) - i)
        if n > 0: out[i:i + n] += y[j:j + n] * gain
    return out


def meat(name, at, sec, speed=1., lo=60, hi=None, before=.012):
    """et klasöründeki kayıttan bir an: kavuna saplanan bıçak, ezilen biber ve greyfurt, kereviz kemiği, acı sesi. (ses, en gür anın yeri)"""
    if name not in CACHE: x, r = sf.read(glob.glob(os.path.join(SRC, "et", name + ".*"))[0], always_2d=True); CACHE[name] = resample_poly(x.mean(1), SR, r)
    x = cut(CACHE[name], lo * speed, None); i = int(at * SR); p = i + int(np.abs(x[i:i + int(.14 * SR)]).argmax()); a, b = max(0, p - int(before * SR)), min(len(x), p + int(sec * SR)); y = x[a:b].copy(); k = p - a; f = max(1, min(k, int(.004 * SR))); y[:f] *= np.linspace(0, 1, f); m = max(1, int((b - p) * .6)); y[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    if speed != 1: y = resample_poly(y, 100, int(round(100 * speed))); k = int(k / speed)
    y = cut(y, None, hi) if hi else y
    return y / np.abs(y).max(), k


def yard(x, wet=.16, sec=.42):
    """Açık meydanın taşlarından dönen kısa yankı; kayıtlar kupkuru odada alınmış."""
    q = np.arange(int(sec * SR)) / SR; ir = cut(R.standard_normal(len(q)), 260, 5200) * np.exp(-q / .085) * np.minimum(1, q / .012); ir /= np.sqrt((ir ** 2).sum())
    for when, g in ((.019, .55), (.034, .4), (.058, .28)): ir[int(when * SR)] += g
    y = np.concatenate([x, np.zeros(len(ir) - 1)]); return y + wet * fftconvolve(x, ir)


def soft(x, top=.92):
    """Vuruşun sivri ucunu bozmadan indirir: dalga ezilmez, yalnız o birkaç milisaniyenin sesi kısılır."""
    w = int(.004 * SR); g = np.minimum(1, top / (maximum_filter1d(np.abs(x), w) + 1e-9)); return x * uniform_filter1d(minimum_filter1d(g, w), w)


def save(name, x, db):
    """db: en gür bir saniyenin ortalama gürlüğü."""
    if ONLY and name not in ONLY: return
    x = x - x.mean(); pad = np.concatenate([x, np.zeros(max(0, SR - len(x)))]); loud = np.sqrt(uniform_filter1d(pad ** 2, SR, mode="constant").max()); x = x * 10 ** (db / 20) / loud; raw = np.abs(x).max(); x = soft(x * min(1, 2.4 / raw)); x[:72] *= np.linspace(0, 1, 72)
    e = power(x, .01); last = np.flatnonzero(e > e.max() * 10 ** (-54 / 20))[-1]; x = x[:min(len(x), last + 960)]; x[-720:] *= np.linspace(1, 0, 720)
    sf.write("%s/%s.wav" % (OUT, name), x, SR, subtype="PCM_16"); F = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR)
    print("%-13s %.2f sn, en gür an %.3f, ham tepe %.2f, parlaklık %d Hz" % (name, len(x) / SR, power(x, .02).argmax() / SR, raw, (F * f).sum() / F.sum()))


def many(name, db, *sounds):
    for i, x in enumerate(sounds, 1): save(name + (str(i) if i > 1 else ""), x, db)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    # --- havayı yaran silahlar
    many("Light", -28, *(yard(mix(.42, (swing(f, n, .11, v), .117, 1)), .08) for f, n, v in (("Sabre Swing", 0, 1.), ("Katana Swing", 0, 1.), ("Sabre Swing", 2, .94), ("Seax Swing", 0, 1.05))))
    many("Heavy", -24, *(yard(mix(.75, (swing(f, n, .24, v), .26, 1), (swing(g, 1, .16, .8), .25, .45)), .10) for f, n, v, g in (("Axe Swing", 0, .82, "Sabre Swing"), ("Axe Swing", 1, .78, "Katana Swing"), ("Axe Swing", 2, .85, "Seax Swing"))))
    many("Savur", -26, *(yard(mix(.5, (swing(f, n, .13, v), .14, 1)), .08) for f, n, v in (("Seax Swing", 1, .9), ("Katana Swing", 1, .92), ("Sabre Swing", 1, .88))))
    many("LightTahta", -28, *(yard(mix(.42, (swing("Spear Swing", n, .11, v), .117, 1)), .08) for n, v in ((0, 1.), (1, .95), (2, 1.05))))
    many("HeavyTahta", -24, *(yard(mix(.75, (swing("Spear Swing", n, .22, .72), .26, 1), (swing("Axe Swing", m, .18, .9), .25, .4)), .10) for n, m in ((3, 0), (0, 1), (1, 2))))
    many("SavurTahta", -26, *(yard(mix(.5, (swing("Spear Swing", n, .13, v), .14, 1)), .08) for n, v in ((2, .86), (3, .9), (0, .82))))
    save("Dodge", mix(.45, (swing("Spear Swing", 4, .12, .8), .105, 1)), -32)
    # --- çelik çeliğe: karşılama temiz ve çınlayan, blok kısa ve tok
    many("Parry", -18, *(yard(cut(mix(1.1, (ring(f, a, speed=v), .012, 1), (ring(g, b, speed=.84), .019, .55), (grab("Axe Norse Sword Haft on Blade", 0, .008, .3, .5, hi=1300), .013, .6)), None, 7000), .2) for f, a, v, g, b in (("Spear Katana Blade on Blade", 2.06, .80, "Norse Sword Katana Blade on Blade", 18.12), ("Spear Sabre Blade on Blade", .30, .76, "Sabre Norse Sword Blade on Blade", 15.26), ("Mace Seax Blade", .94, .78, "Axe Spear Blade on Blade", 1.23), ("Spear Spear Blade on Blade", 12.72, .80, "Mace Norse Sword Blade", 1.14))))
    many("Block", -20, *(yard(mix(.8, (grab(f, 0, .01, .4, .86), .012, 1), (grab(g, 0, .01, .3, .6, hi=2200), .014, .7)), .16) for f, g in (("Axe Sabre Blade on Hilt", "Axe Spear Haft on Haft"), ("Axe Norse Sword Haft on Blade", "Mace Spear Haft"), ("Spear Sabre Blade on Hilt", "Spear Spear Haft on Haft"), ("Axe Katana Haft on Blade", "Axe Spear Blade on haft"))))
    # --- değnek ve baston: tahta sesi
    many("ParryTahta", -18, *(yard(mix(.9, (grab(f, 0, .01, .5), .012, 1), (grab(g, n, .01, .4, .8), .016, .6)), .18) for f, g, n in (("Axe Spear Haft on Haft", "Spear Norse Sword Haft on Blade", 0), ("Spear Spear Haft on Haft", "Mace Spear Haft", 1), ("Mace Spear Haft", "Spear Sabre Haft on Hilt", 0))))
    many("BlockTahta", -20, *(yard(mix(.7, (grab(f, n, .01, .35, .72, hi=5200), .012, 1)), .15) for f, n in (("Axe Spear Haft on Haft", 1), ("Spear Spear Haft on Haft", 1), ("Spear Spear Blade on Haft", 0))))
    # --- gövdeye inen darbe: kalın tahtanın ağırlaştırılmış vuruşu gövdenin tok sesini, kın sürtmesi kumaş ile deriyi verir
    blow = lambda f, n, v, c, m: ((grab(f, n, .008, .3, v, lo=45, hi=620), .012, 1), (grab(f, n, .008, .2, v * 1.7, hi=1500), .012, .55), (grab(c, m, .012, .06, .8, lo=350, hi=5200), .016, .5))
    # Darbe: kavuna saplanan bıçak etin direncini, aynı kaydın ağırı göğsün tokluğunu, kereviz kemiği verir. Silahın kendi sesi altta kalır.
    flesh = lambda n, t, v, g=1.: (meat(n, t, .13, v, lo=110, hi=4200), .012, g)
    chest = lambda n, t, v, g, sec=.11: (meat(n, t, sec, v, lo=42, hi=190), .013, g)
    many("Hit", -16.5, *(yard(mix(.55, flesh(n, t, .80), chest(n, t, .40, .85), *((x, at, g * .42) for x, at, g in blow(*a))), .09) for n, t, a in (("kavun_539537", 7.29, ("Axe Spear Blade on haft", 1, .40, "Seax Sheath Fast", 0)), ("kavun_539537", 9.24, ("Spear Spear Haft on Haft", 0, .33, "Seax Sheath Fast", 1)), ("kavun_539537", 12.69, ("Mace Spear Haft", 1, .38, "Seax Sheath Fast", 2)))))
    many("HitHeavy", -12, *(yard(mix(.9, flesh(n, t, .62), chest(n, t, .32, 1.05, .15), (meat("bsb_0596", b, .12, .85, lo=700, hi=7000), .020, .42), *((x, at, g * .45) for x, at, g in blow(*a))), .13) for n, t, b, a in (("kavun_539539", 15.50, 8.92, ("Mace Spear Haft", 0, .30, "Seax Sheath Fast", 1)), ("kavun_539537", 13.92, 18.94, ("Axe Spear Haft on Haft", 1, .29, "Seax Sheath Fast", 0)), ("kavun_539537", 15.62, 36.81, ("Spear Spear Haft on Haft", 0, .27, "Seax Sheath Fast", 2)))))
    many("Kesik", -16.5, *(mix(.42, (meat(w, t, .20, v, lo=900, hi=9000), .030, 1), (grab(f, n, .05, .10, d, lo=1200, win=.012), .040, .30)) for w, t, v, f, n, d in (("bsb_2593", .19, .92, "Dagger Draw Fast", 0, .82), ("bsb_2587", .18, .90, "Sabre Draw Fast", 0, .85), ("bsb_2594", .15, .84, "Dagger Draw Slow", 0, .88))))
    # Vurulanın acı sesi: iki ayrı kişinin kaydı, her kahramanda kendi perdesinde. Hafif darbede kısa bir "ıh", ağırda uzunu (Agir). Oda sesi verir ki darbenin üstüne yapışmasın.
    for who, v, light, hard in (("Keloglan", 1.05, ("aci1_547198", "aci1_547199", "aci1_547201"), ("aci1_547204", "aci1_547205")), ("Battal", .86, ("aci1_547202", "aci1_547203", "aci1_547206"), ("aci1_547208", "aci1_547207")), ("Hoca", .94, ("aci2_413182", "aci2_413178", "aci2_413176"), ("aci2_413183", "aci2_413176")), ("Attila", .82, ("aci2_413178", "aci2_413182", "aci2_413176"), ("aci2_413176", "aci2_413183"))):
        for key, files, sec, db in (("Aci" + who, light, .15, -23), ("Aci" + who + "Agir", hard, .42, -21)): many(key, db, *(yard(mix(.62, (meat(f, .02, sec, v, lo=110, hi=8000, before=.05), .004 + .05 / v, 1)), .26) for f in files))
    # --- kalkan: tahta gövde, demir göbek. Vuruş anları Art/moves_battal.py ile aynı (KNOCK .78 ve 1.20, wall .11)
    knock = lambda when, g, n=0, iron=.4: ((grab("Axe Spear Blade on haft", n, .008, .4, .52, hi=2600), when, g), (grab("Mace Axe Blade and Haft", n, .008, .4, .7), when + .002, g * iron))
    # rakibin silahı kalkana iner. Yalnız tahta vuruşu "kapıya vurma" gibi duyuldu: çeliğin demire değişi, tahtanın çatırtısı, gövdenin ağırlığı ve göbeğin kısa çınlaması ayrı katmanlar; her vuruş başka kayıttan
    mass = lambda f, n, v, g=.62: (grab(f, n, .010, .10, v, lo=45, hi=320), .016, g)          # kalın gövde ve onu tutan kol
    strap = lambda n, when: (grab("Seax Sheath Fast", n, .012, .09, .72, lo=250, hi=3000), when, .16)          # kayışın gıcırtısı
    boss = lambda f, when, v, g: ((lambda y, k: (cut(y, 620, 6000), k))(*ring(f, when, .46, 16, v)), .017, g)          # demir göbek
    dip = lambda x, lo, hi, db: x - (1 - 10 ** (db / 20)) * cut(x, lo, hi)          # kutu gibi öten perdeyi kısar
    many("Kalkan", -16, *(dip(yard(mix(.62, (grab(s, i, .004, .055, sv, lo=2300), .012, .85), (grab(c, j, .006, .10, cv, lo=900, hi=7500), .013, 1.05), (grab(c, j, .008, .20, .55, hi=1500), .014, .50), mass(m, k, mv, mg), boss(b, w, bv, .20), strap(z, .050)), .20), 420, 850, -4) for s, i, sv, c, j, cv, m, k, mv, mg, b, w, bv, z in (
        ("Mace Norse Sword Blade", 0, 1.00, "Axe Spear Blade on haft", 0, .92, "Mace Spear Haft", 0, .30, .95, "Mace Seax Blade", .94, .58, 0),
        ("Mace Sabre Blade", 0, .74, "Spear Spear Blade on Haft", 0, .80, "Axe Spear Haft on Haft", 1, .29, .80, "Mace Norse Sword Blade", 1.14, .30, 1),
        ("Mace Katana Blade", 0, 1.06, "Seax Spear Blade on Haft", 0, .80, "Spear Spear Haft on Haft", 0, .28, .62, "Mace Seax Blade", .94, .64, 2),
        ("Mace Sabre Blade", 1, 1.04, "Spear Spear Blade on Haft", 1, .80, "Mace Spear Haft", 1, .30, .75, "Mace Norse Sword Blade", 1.14, .50, 1))))
    many("KalkanTahta", -17, *(dip(yard(mix(.55, (grab(f, n, .008, .20, v, lo=160, hi=5200), .012, .90), (grab(c, j, .006, .06, 1.0, lo=1300, hi=5500), .012, .60), mass(m, k, mv, .85), (grab("Mace Axe Blade and Haft", 0, .006, .10, .62, lo=500, hi=4500), .016, .20), strap(z, .046)), .18), 260, 900, -3.5) for f, n, v, c, j, m, k, mv, z in (
        ("Axe Spear Haft on Haft", 0, .66, "Axe Spear Haft on Haft", 0, "Mace Spear Haft", 0, .31, 0),
        ("Spear Spear Haft on Haft", 1, .60, "Spear Katana Haft on Blade", 0, "Axe Spear Haft on Haft", 1, .30, 1),
        ("Axe Spear Haft on Haft", 2, .58, "Spear Spear Haft on Haft", 2, "Mace Spear Haft", 1, .30, 2))))
    save("KalkanVur", yard(mix(1.8, *knock(.78, .85, 1), *knock(1.20, 1.)), .15), -19)
    save("KalkanKur", yard(mix(.75, (swing("Axe Swing", 1, .09, 1.), .05, .15), *knock(.105, 1., 0, .25)), .12), -21)
    save("DegnekCevir", yard(mix(1.75, *((swing("Spear Swing", n, .10, .95), w, g) for w, g, n in ((.375, .6, 1), (.575, .9, 0), (.775, .7, 2))), (grab("Spear Spear Haft on Haft", 1, .008, .3, .6, hi=2400), 1.31, .55)), .1), -25)
    # --- yay ve ok (Attila'nın ok yağmuru): kirişler sırayla boşalır, oklar kulağın dibinden geçer, yere ve tahtaya saplanır
    many("YayAt", -21, *(yard(mix(.6, *((grab(f, n, .01, .16, v), w, g) for f, n, v, w, g in volley)), .22) for volley in (
        (("Scythian Recurve Shoot", 0, 1., .012, 1.), ("English Longbow Shoot", 0, .95, .038, .8), ("Scythian Recurve Shoot", 1, 1.04, .061, .75), ("Scythian Recurve Shoot", 2, .94, .098, .85), ("English Longbow Shoot", 1, 1., .127, .6)),
        (("English Longbow Shoot", 0, .92, .012, 1.), ("Scythian Recurve Shoot", 3, 1., .029, .8), ("Scythian Recurve Shoot", 1, .96, .071, .9), ("English Longbow Shoot", 2, 1.03, .104, .7), ("Scythian Recurve Shoot", 4, 1.05, .139, .6)))))
    many("OkGec", -25, *(yard(mix(.45, (bit(f, w, .125, .17, v), .13, 1)), .06) for f, w, v in (("Scythian Recurve Heavy Arrow Passby", 1.35, 1.), ("Scythian Recurve Arrow Passby", 2.61, 1.), ("Crossbow Bolt Passby", 2.0, .92))))
    many("Ok", -20, *(yard(mix(.5, (bit(g, w, .05, .03), .034, .22), (grab(f, n, .008, .22, .78, hi=2600), .042, 1), (grab("Scythian Recurve Shoot", m, .006, .09, 1.1, lo=900), .042, .4)), .12) for f, n, g, w, m in (("Spear Spear Haft on Haft", 0, "Scythian Recurve Arrow Passby", 3.14, 1), ("Axe Spear Haft on Haft", 2, "Scythian Recurve Heavy Arrow Passby", 2.35, 2), ("Spear Spear Blade on Haft", 0, "Crossbow Bolt Passby", 1.16, 3))))
    # --- seçim ekranındaki kısa gösteriler: anlar Art/moves_keloglan.py, moves_hoca.py ve moves_battal.py içindeki select ile aynı
    foot = lambda when, g=.3, n=0: (grab("Mace Spear Haft", n, .006, .12, .42, lo=50, hi=900), when, g)
    save("SecKeloglan", yard(mix(2.5, foot(.27), foot(.56, .3, 1), *((swing("Spear Swing", n, .10, .95), w, g) for w, g, n in ((.22, .5, 1), (.48, .7, 0), (.74, .8, 2), (.98, .5, 3))), (swing("Spear Swing", 3, .16, .85), 1.34, .55), (grab("Spear Spear Haft on Haft", 1, .006, .16, .7, hi=2600), 1.94, .8)), .1), -26)
    save("SecHoca", yard(mix(2.5, foot(.34), foot(.70, .3, 1), (grab("Spear Spear Haft on Haft", 0, .006, .25, .66, hi=3000), .68, .7), (grab("Axe Spear Haft on Haft", 0, .006, .25, .62, hi=3000), 1.92, 1.)), .14), -26)
    save("SecBattal", yard(mix(3.2, foot(.35, .35), foot(.71, .35, 1), (bit("Sabre Draw Fast", 1.72, .22, .30, .95, 700), .95, .35), *knock(1.98, .85, 1), *knock(2.28, 1.), foot(2.72, .6)), .15), -21)
    # --- menü: tahtaya hafif dokunuş, onayda kısa bir kın sesi
    save("MenuGez", mix(.12, (grab("Spear Spear Haft on Haft", 3, .004, .06, .9, hi=4200), .008, 1)), -40)
    save("MenuSec", yard(mix(.35, (grab("Spear Spear Haft on Haft", 2, .004, .1, .7, hi=3200), .008, 1), (bit("Dagger Sheath Fast", .40, .05, .12, .85, 700), .06, .35)), .08), -34)