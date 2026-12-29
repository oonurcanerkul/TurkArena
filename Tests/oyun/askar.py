"""Battal’in Aşkar hücumunu Galata’da kare kare yakalar ya da dövüş hızını ölçer.
PARCA=goruntu, hiz, karsi ya da yan (son ikisinde Battal rakip: at karşıdan, yandan); dene.ps1 -Betik askar.py ile çalışır."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

PART = os.environ.get("PARCA", "goruntu")
ANLAR = (.40, .50, .60, .70, .80, .95, 1.15, 1.40, 1.70, 2.0)


def act(who, key):
    run("TA.Dene guc")
    run("TA.Dene hamle %d %s" % (who, key))


def capture_charge(who=0, moments=ANLAR, label="askar"):
    # Ağır çekimde de oyun saati ilerler. Aralıkları oyun saniyesinden gerçek
    # saniyeye çevir; screenshot komutları oyunu durdurmadan çalışır.
    run("slomo 0.1")
    act(who, "Special")
    began = time.time()
    for index, moment in enumerate(moments):
        wait = moment / 0.1 - (time.time() - began)
        if wait > 0:
            yield wait
        for _ in shot("%s %.2f" % (label, moment)):
            pass
    yield 1.0  # son görüntü diske yazılsın
    run("slomo 1")


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world()
    yield 6.0

    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 60:
        quiet = quiet + 1 if workers() == 0 else 0
        yield .8

    for key in ("E",) if PART in ("karsi", "yan") else ("D", "D"):  # E rakibi, D oyuncuyu değiştirir
        for step in tap(key):
            yield step
        yield .6
    yield 3.5
    for step in tap("Enter"):
        yield step
    yield 1.6
    for step in tap("Enter"):
        yield step

    yield 2.4
    run("TA.Dene kukla 1")  # Keloğlan sabit kalır; Battal oyuncudadır.

    if PART == "hiz":
        del frames[:]
        yield 1.0
        rate("Special oncesi 1 sn")
        act(0, "Special")
        del frames[:]
        yield 2.5
        rate("Special sonrasi 2.5 sn")
    elif PART == "karsi":
        yield 1.2
        for step in capture_charge(1, (.55, .72, .85, 1.0, 1.5), "karsidan"):
            yield step
    elif PART == "yan":
        run("TA.Dene bak 0 90 700 150 105")
        yield 1.2
        for step in capture_charge(1, (.78, .84, .90, .96, 1.35), "yandan"):
            yield step
    else:
        yield 1.2
        for step in capture_charge():
            yield step

    note("BITTI")


start(scenario, 175.0)
