"""Fragmanın çekim listesi: tek kaynak. Çekim (cekim.py), müzik (muzik.py) ve kurgu (kurgu.py) süreleri buradan okur.
Her satır: ad, sahne, süre (sn), varsa konuşma (dosya, çekimin başından kaçıncı saniyede). Sahnesi None olan siyah ekran ya da yazıdır."""
FPS = 24
SHOTS = [
    ("acilis", None, 3.4, None),                       # siyah, tek cümle
    ("k_genis", "koy", 3.6, None),                     # yanan köy, uzakta diz çökmüş biri
    ("k_vurus", "koy", 1.7, None),                     # kaybettiği an: savrulur
    ("k_yuz", "koy", 6.6, ("keloglan", .25)),          # "Ölme... Aykızım. Ölme..."
    ("k_yazma", "koy", 3.0, None),                     # yazma ay ışığına karışır
    ("h_genis", "gol", 3.2, None),                     # kararmış göl
    ("h_vurus", "gol", 1.6, None),                     # kazanıyla siperde, dalga onu yıkar
    ("h_kasik", "gol", 2.7, None),                     # son maya suya dökülür, su kıpırdamaz
    ("h_yuz", "gol", 6.4, ("hoca", .25)),              # "Bu sefer... tutmadı."
    ("b_genis", "sur", 3.2, None),                     # yıkılan surun altı
    ("b_vurus", "sur", 1.8, None),                     # ok yağmuru altında kalkan
    ("b_yuz", "sur", 9.2, ("battal", .25)),            # "Kalkanım, herkese yetti. Bir sana yetmedi... Aşkarım."
    ("siyah", None, 2.3, ("evren", .3)),               # "Üç evren düştü."
    ("y_kel", "koy", 1.0, None),                       # ışık yüzlerine vurur
    ("y_hoca", "gol", .9, None),
    ("y_battal", "sur", .9, None),
    ("yarik", "gok", 3.0, None),                       # sekiz köşeli yıldız göğü yarar, beyaza keser
    ("m_dusus", "meydan", 3.2, None),                  # üç ışık Galata'ya iner
    ("m_kel", "meydan", 1.6, None),                    # başını kaldırır
    ("m_hoca", "meydan", 1.5, None),
    ("m_battal", "meydan", 1.6, None),
    ("m_ucu", "meydan", 3.6, ("meydan", .7)),          # üçü ayağa kalkar, silahları yerde: "Geriye tek meydan kaldı."
    ("n_kazan", "meydan", 2.2, None),                  # gökten Hoca'nın kazanı düşer, ortalarında durur
    ("n_dizgin", "meydan", 2.2, None),                 # Battal, Aşkar'ın dizginini kazana bırakır
    ("n_yazma", "meydan", 2.6, None),                  # Keloğlan avucunu açar: yazmanın son ışığı kazana süzülür
    ("n_maya", "meydan", 4.5, ("tutarsa", 1.6)) ,      # Hoca son mayayı döker: "Ya... tutarsa?"
    ("n_icten", "meydan", 3.0, None),                  # kazanın içinden üç yüz; önce karanlık, sonra ışık
    ("n_isik", "meydan", 3.6, None),                   # ışık göğe yükselir, yıldız açılır, beyaza keser
    ("ad", "yazi", 4.6, None),                         # TÜRK ARENA
    ("saka", "meydan", 5.4, ("saka", 1.2)),            # Hoca ters kazanın üstünde, ötekiler başında: "Kazanan, kazanı alır."
    ("kapanis", None, 1.4, None)]


def table():
    """Ad -> (başlangıç karesi, kare sayısı, sahne, konuşma)."""
    now, out = 0, {}
    for name, place, seconds, line in SHOTS: n = int(round(seconds * FPS)); out[name] = (now, n, place, line); now += n
    return out


# İç çekişler: üçünün ortak saati (şimdi yalnız m_ucu ve saka kullanır). Beden (duruslar.py), yüz ve buğu (sahneler.py), ses (muzik.py) aynı anları okur.
SIGHS = dict(keloglan=(11.6, 17.0), hoca=(7.9, 16.3), battal=(4.3, 15.6))
IN, OUT = 1.15, 1.9                                                                         # nefes alış ve veriş süresi


def smooth(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def breath(who, t):
    """(dolan göğüs, boşalan göğüs) 0-1. Boşalınca omuzlar bir süre düşük kalır."""
    full = empty = 0.
    for at in SIGHS[who]: u = t - at; full = max(full, smooth(u / IN) * (1 - smooth((u - IN - .15) / (OUT * .6)))); empty = max(empty, smooth((u - IN - .25) / (OUT * .7)) * (1 - .65 * smooth((u - IN - OUT - .3) / 1.5)))
    return full, empty


def start(name): return table()[name][0] / FPS
def total(): return sum(int(round(s[2] * FPS)) for s in SHOTS)


if __name__ == "__main__" and __import__("sys").argv[1:] == ["liste"]:                       # hepsi.ps1 için
    for name, (a, n, place, line) in table().items(): place and print(name, n, place)
elif __name__ == "__main__":
    for name, (a, n, place, line) in table().items(): print("%-9s %6.2f  %5.2f sn  %s %s" % (name, a / FPS, n / FPS, place, line or ""))
    print("toplam %.1f sn, %d kare" % (total() / FPS, total()))
