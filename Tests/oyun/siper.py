"""Siperler inince gerçekten açık mı görünüyor: Hoca'nın kazanı ve Battal'ın kalkanı, ağır çekimde kare kare.
PARCA=kazan (rakip Hoca) ya da kalkan (oyuncu Battal); dene.ps1 -Betik siper.py ile çalışır. Karelerin adındaki sayı hamlenin başından beri geçen oyun saniyesidir."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

PART = os.environ.get("PARCA", "kazan")
ANLAR = (.20, .45, .58, .66, .76, .90)  # kapalı, kapalı, iniyor, açık, açık, bitiş


def scenario():
    while world()[0] is None:
        yield .5
    yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 60:
        quiet = quiet + 1 if workers() == 0 else 0
        yield .8
    for key in ("D", "D") if PART == "kalkan" else ():  # Keloğlan > Hoca > Battal
        for step in tap(key):
            yield step
        yield .6
    if PART == "kalkan":
        yield 3.5
    for step in tap("Enter"):
        yield step
    yield 1.6
    for step in tap("Enter"):
        yield step
    yield 2.4
    run("TA.Dene kukla 1")
    who = 0 if PART == "kalkan" else 1
    run("TA.Dene bak %d 35 330 120 95" % who)
    yield 1.4
    run("slomo 0.1"); run("TA.Dene guc"); run("TA.Dene hamle %d S1" % who)
    began = time.time()
    for moment in ANLAR:
        wait = moment / .1 - (time.time() - began)
        if wait > 0:
            yield wait
        for _ in shot("%s %.2f" % (PART, moment)):
            pass
    yield 1.0  # son görüntü diske yazılsın
    run("slomo 1")
    note("BITTI")


start(scenario, 120.0)
