"""Attila'nın kırbaç ve kılıç sesleri: Art/savas.py araçlarıyla gerçek kayıtlardan kurulur. Anlar Art/moves_attila.py ile aynıdır.

C:/dev/SesModeli/python/python.exe -I Art/attila_ses.py <kayıt klasörü> <çıktı klasörü>
"""
import os, sys
import numpy as np
from scipy.signal import butter, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import savas as s

SR = s.SR


def eq(x, lo, hi, db):
    """Sıfır fazlı bant veya raf EQ (dB)."""
    if len(x) < 32: return x
    if lo and hi: sos = butter(2, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo: sos = butter(2, lo, "high", fs=SR, output="sos")
    else: sos = butter(2, hi, "low", fs=SR, output="sos")
    return x + (10 ** (db / 20) - 1) * sosfiltfilt(sos, x)


def ya(x, wet, sec, seed, hi=None):
    """Sabit tohumla meydan yankısı; hi verilirse yalnız yankı kuyruğu süzülür."""
    s.R = np.random.default_rng(seed); y = s.yard(x, wet, sec)
    if hi and len(y) > 32:
        d = np.zeros_like(y); d[:len(x)] = x
        y = d + s.cut(y - d, None, hi)
    return y


def warp(part, r0, r1):
    """Kaydı hızlandırarak okur: kırbacın tizleşen ıslığı."""
    y, k = part; n = max(64, int((len(y) - 1) / (.6 * r0 + .4 * r1)))
    idx = np.cumsum(r0 + (r1 - r0) * np.linspace(0, 1, n) ** 1.5); idx = idx[idx < len(y) - 1]
    if len(idx) < 32: return y, k
    w = np.interp(idx, np.arange(len(y)), y)
    return w / (np.abs(w).max() + 1e-12), min(len(w) - 1, int(np.searchsorted(idx, k)))


def soft_rub(name, n=0, before=.07, after=.22, spd=.90, lo=90, hi=1400):
    """Tiz ataksız yumuşak deri/ip sürtünmesi ve toplanması."""
    y, k = s.grab(name, n, before, after, spd, lo=lo, win=.025, gap=.4, hi=hi)
    f = min(max(k, int(.045 * SR)), len(y) // 2)
    if f > 1: y[:f] *= np.sin(np.linspace(0, np.pi / 2, f)) ** 2
    t = min(len(y) // 2, int(.060 * SR))
    if t > 1: y[-t:] *= np.cos(np.linspace(0, np.pi / 2, t)) ** 2
    return y / (np.abs(y).max() + 1e-12), int(s.power(y, .02).argmax())


def whip_part(spd=1.):
    """250-650 Hz gövdeli, 4 kHz üstü -5 dB kırbaç savurması; en gür anı k'da."""
    parts = (
        (warp(s.bit("Scythian Recurve Arrow Passby", 2.61, .22, .25, 1., 220), .92 * spd, 1.18 * spd), .22, 1.0),
        (s.bit("Scythian Recurve Heavy Arrow Passby", 1.35, .21, .24, .96 * spd, 200), .22, .85),
        (warp(s.swing("Dagger Swing", 0, .20, 1., 220), .94 * spd, 1.22 * spd), .223, .55),
        (soft_rub("Seax Sheath Slow", 0, .12, .16, spd, 220, 3200), .222, .30),
    )
    y = eq(eq(s.mix(.48, *parts), 250, 650, 5.0), 4000, None, -5.0)
    k = int(s.power(y, .02).argmax())
    q = np.arange(len(y)) / SR; w = np.clip((q - k / SR) / .20, 0, 1)
    y = (1 - .55 * w) * y + .55 * w * s.cut(y, None, 1200)
    return y / (np.abs(y).max() + 1e-12), int(s.power(y, .02).argmax())


def darbe(seed):
    """Şak anı için 5 ms basınç darbesi (1,5-9 kHz, tok değil)."""
    n = int(.005 * SR); k = 24; q = np.maximum(0, np.arange(n) - k) / SR; m = np.arange(n) >= k
    p = ((1 - q / .00009) * np.exp(-q / .00022) + .45 * np.random.default_rng(seed).standard_normal(n) * np.exp(-q / .0008)) * m
    p = s.cut(p, 1600, 8800); p[:12] *= np.linspace(0, 1, 12); p[-48:] *= np.linspace(1, 0, 48)
    return p / (np.abs(p).max() + 1e-12), k


def sak_govde(name, n=0):
    """Şak için gerçek kayıttan 25 ms'lik 120-250 Hz kısa gövde."""
    y, k = s.grab(name, n, .008, .060, 1.0, lo=80, win=.002, hi=500)
    y = sosfiltfilt(butter(2, [120, 250], "bandpass", fs=SR, output="sos"), y)
    y = y[:min(len(y), k + int(.025 * SR))].copy()
    y *= np.exp(-np.maximum(0, np.arange(len(y)) - k) / (.008 * SR))
    f = min(k, int(.003 * SR))
    if f > 1: y[:f] *= np.linspace(0, 1, f)
    t = min(len(y) - k, int(.006 * SR))
    if t > 1: y[-t:] *= np.linspace(1, 0, t)
    return y / (np.abs(y).max() + 1e-12), k


def sak_part(v=0):
    """Kuru, sert kırbaç şakı: 25 ms 120-250 Hz gövde, 3,5-6 kHz -4 dB yumuşatılmış."""
    if v == 0:
        parts = ((darbe(31), .012, .95),
                 (sak_govde("Crossbow Shoot", 0), .012, .65),
                 (s.grab("Crossbow Shoot", 0, .003, .040, 1.45, lo=1150, win=.002, hi=8800), .012, 1.),
                 (s.grab("Scythian Recurve Shoot", 0, .003, .045, 1.38, lo=1200, win=.002, hi=9000), .013, .85),
                 (s.grab("Seax Sheath Fast", 0, .003, .035, 1.50, lo=1400, win=.003, hi=9000), .014, .45))
    else:
        parts = ((darbe(32), .012, .95),
                 (sak_govde("English Longbow Shoot", 0), .012, .65),
                 (s.grab("Scythian Recurve Shoot", 1, .003, .042, 1.46, lo=1200, win=.002, hi=9000), .012, 1.),
                 (s.grab("English Longbow Shoot", 1, .003, .040, 1.65, lo=1100, win=.002, hi=8800), .013, .75),
                 (s.grab("Crossbow Lever Trigger", 0, .003, .030, 1.35, lo=1400, win=.002, hi=9000), .0135, .55),
                 (s.grab("Seax Sheath Fast", 1, .003, .035, 1.58, lo=1400, win=.003, hi=9000), .014, .42))
    y = eq(s.mix(.11, *parts), 3500, 6000, -4.0)
    t = int(.020 * SR); y[-t:] *= np.linspace(1, 0, t)
    return y / (np.abs(y).max() + 1e-12), int(.012 * SR)


def shimmer(name, when, sec=.42, spd=.95):
    """Vuruş başı atılmış, çok hafif çelik tınlaması."""
    y, k = s.ring(name, when, sec, 20, spd)
    skip = min(len(y) // 3, k + int(.035 * SR))
    y = s.cut(y[skip:].copy(), 1400, 4800) if len(y) - skip > 40 else y[skip:].copy()
    f = min(len(y) // 2, int(.050 * SR))
    if f > 1: y[:f] *= np.sin(np.linspace(0, np.pi / 2, f)) ** 2
    return y / (np.abs(y).max() + 1e-12), f


def celik_tail(name, when, spd, target=1.65, lift=50):
    """Gerçek çelik çınlamasını 1,6 sn'ye kadar doğal bindirmeyle uzatır."""
    y, k = s.ring(name, when, min(1.5, target * spd), lift, spd)
    m = int(target * SR)
    if len(y) < m:
        a = k + int(.12 * SR); b = int(len(y) * .58)
        if b - a > int(.10 * SR):
            seg = y[a:b].copy(); ov = min(len(seg) // 3, int(.07 * SR))
            fi = np.sin(np.linspace(0, np.pi / 2, ov)) ** 2; fo = np.cos(np.linspace(0, np.pi / 2, ov)) ** 2
            out = np.zeros(m); out[:b] = y[:b]; out[b - ov:b] *= fo
            seg[:ov] *= fi; seg[-ov:] *= fo
            pos = b - ov; step = len(seg) - ov; dec = .94
            while pos < m and step > 0:
                n = min(len(seg), m - pos); out[pos:pos + n] += seg[:n] * dec
                pos += step; dec *= .94
            y = out
    return y[:m], k


def tas_celik(sec=1.64):
    """Gerçek çelik kayıtlarının uyumsuz tınılarıyla 1,6 sn doğal sönen çınlama (tizler önce, pesler sonra)."""
    layers = (("Sabre Norse Sword Blade on Blade", 15.26, .68, 1.00),
              ("Norse Sword Katana Blade on Blade", 18.12, .83, .78),
              ("Spear Katana Blade on Blade", 2.06, .97, .65),
              ("Mace Norse Sword Blade", 1.14, .77, .62))
    m = int(sec * SR); out = np.zeros(m); k0 = int(.014 * SR)
    for name, when, spd, g in layers:
        y, k = celik_tail(name, when, spd, sec + .05, 50)
        i = k0 - k; j = max(0, -i); i = max(0, i); n = min(len(y) - j, m - i)
        if n > 0: out[i:i + n] += y[j:j + n] * g
    out = eq(out, 1000, 2200, -5.5)
    lo = s.cut(out, None, 1100); hi = s.cut(out, 2600, None); mid = out - lo - hi
    q = np.maximum(0, np.arange(m) - k0) / SR
    out = lo * np.exp(-q / .80) + mid * np.exp(-q / .46) + hi * np.exp(-q / .22)
    out *= 1 + .14 * np.exp(-q / .55) * np.sin(2 * np.pi * 13.5 * q)
    f = int(.010 * SR); out[k0:k0 + f] *= np.linspace(0, 1, f); out[:k0] = 0
    t = int(.140 * SR); out[-t:] *= np.cos(np.linspace(0, np.pi / 2, t)) ** 1.5
    return out / (np.abs(out).max() + 1e-12), k0


if __name__ == "__main__":
    os.makedirs(s.OUT, exist_ok=True)
    # 1) KirbacSavur: 250-650 Hz gövdeli, >4 kHz -5 dB, 0,42 sn, son 70 ms yumuşak, en gür an 0,20
    ks = ya(s.mix(.42, (whip_part(1.), .20, 1.)), .06, .14, 11)[:int(.42 * SR)]
    ks[:720] *= np.linspace(0, 1, 720)
    f70 = int(.070 * SR); ks[-f70:] *= np.cos(np.linspace(0, np.pi / 2, f70)) ** 1.5
    s.save("KirbacSavur", ks, -27)
    # 2) KirbacSak / KirbacSak2: 0,012'de kuru patlama + 25 ms 120-250 Hz gövde, 3,5-6 kHz -4 dB, koyu yankı
    s.many("KirbacSak", -19,
           ya(s.mix(.12, (sak_part(0), .012, 1.)), .20, .30, 12, hi=3800),
           ya(s.mix(.12, (sak_part(1), .012, 1.)), .20, .30, 13, hi=3800))
    # 3) KirbacGiris: 0,35-0,90 iki dönüş, 0,95 şak, 2,00 yumuşak ve kısık kılıç uzanışı
    s_sw, k_sw = s.swing("Sabre Swing", 1, .14, .95, 900)  # pes gövdesi havlama gibi duyuluyordu
    s_dr, k_dr = s.bit("Sabre Draw Fast", 1.72, .10, .28, .94, 1500)
    s.save("KirbacGiris", ya(s.mix(2.55,
           (whip_part(.92), .50, .19),
           (whip_part(1.18), .84, .33),
           (sak_part(0), .95, 1.),
           ((s.cut(s_sw, None, 5200), k_sw), 2.00, .09),
           ((s.cut(s_dr, None, 4800), k_dr), 2.03, .06),
           (shimmer("Sabre Norse Sword Blade on Blade", 15.26, .42, .95), 2.03, .03)), .15, .36, 14, hi=3800), -23)
    # 4) SecAttila: iki adımda zırhın deri ve pul hışırtısı (gerçek ayak sesi kaydı yok, taklidi tahta tıkırtısı gibi duyuldu), 1,70 savurma, 1,85 şak, 2,45 yumuşak deri/ip
    zirh = lambda w, spd, c, v, g: ((soft_rub("Seax Sheath Slow", 0, .07, .20, spd, 170, 3200), w, g), (s.grab(c, 0, .005, .05, v, lo=2800, win=.004, hi=6500), w + .016, .045))
    s.save("SecAttila", ya(s.mix(3.00,
           *zirh(.65, .92, "Dagger Sheath Fast", 1.15, .13),
           *zirh(1.05, 1.06, "Sabre Sheath Fast", 1.24, .15),
           (whip_part(1.08), 1.70, .26),
           (sak_part(1), 1.85, 1.),
           (soft_rub("Seax Sheath Slow", 0, .07, .24, .88, 85, 1800), 2.45, .12),
           (soft_rub("Scythian Recurve Draw", 0, .08, .25, .92, 110, 1050), 2.48, .07)), .15, .36, 15, hi=3600), -24)
    # 5) TasKilic: 0,012 taş darbesi, 1,6 sn doğal sönen uyumsuz çelik tınıları, 0,07-0,39 kırıntılar
    pes, k_pes = s.grab("Mace Spear Haft", 0, .008, .18, .30, lo=40, hi=420)
    pes = eq(pes, 70, 150, 3.5); pes /= np.abs(pes).max() + 1e-12
    kirinti = ((s.grab(f, 0, .003, .028, v, lo=900, win=.003, hi=6000), w, g) for f, v, w, g in (("Crossbow Place Bolt", 1.35, .075, .16), ("English Longbow Nock Arrow", 1.55, .130, .12), ("Crossbow Lever Trigger", 1.45, .195, .15), ("Scythian Recurve Nock Arrow", 1.65, .255, .11), ("English Longbow Set Arrow", 1.30, .320, .13), ("Crossbow Set Nut Against Sear", 1.75, .385, .10)))
    tk = ya(s.mix(1.66,
         (s.grab("Crossbow Shoot", 0, .005, .14, .76, lo=180, hi=5400), .012, .85),
         (s.grab("Crossbow Set Nut Against Sear", 0, .004, .12, .86, lo=750, hi=5200), .012, .50),
         (s.grab("Mace Norse Sword Blade", 0, .005, .22, .58, hi=5200), .012, 1.),
         ((pes, k_pes), .012, 1.05),
         (s.grab("Seax Draw Fast", 0, .004, .085, .90, lo=1500, win=.006, hi=5000), .014, .28),
         (tas_celik(1.64), .014, .42),
         *kirinti), .16, .34, 16, hi=4200)[:int(1.64 * SR)]
    f100 = int(.100 * SR); tk[-f100:] *= np.cos(np.linspace(0, np.pi / 2, f100)) ** 1.5
    s.save("TasKilic", tk, -18)
