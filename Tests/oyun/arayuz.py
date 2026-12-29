"""Arayüzün bütün sayfaları: menü (kahramanlar, tuş üstünde fare), ayarlar, hareketler, tanıtım, dövüş, çay molası. dene.ps1 -Betik arayuz.py -En 2560 -Boy 1600
PARCA=son: maç sonu ekranı da görülür (can azaltılır, beklenir)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7

    def press(*keys):
        for key in keys:
            for step in tap(key): yield step

    def snap(name, wait=.9):
        yield wait
        for step in shot(name): yield step
    for step in snap("menu Keloglan"): yield step
    for step in press("D"): yield step
    for step in snap("menu Hoca", 1.6): yield step
    for step in press("D"): yield step
    for step in snap("menu Battal", 1.6): yield step
    for step in press("Down", "Down"): yield step
    for step in snap("klavye ustalikta"): yield step
    for step in press("Down", "Down", "Down", "Right"): yield step       # Baslat, sonra ust cubuk: Ayarlar
    for step in press("Enter"): yield step
    for step in snap("ayarlar"): yield step
    for step in press("Escape", "Up"): yield step                        # acilista 0. satir: yukari -> ust cubuk
    for step in press("Enter"): yield step
    for step in snap("hareketler"): yield step
    for step in press("Escape"): yield step
    yield .4
    for step in press("Enter"): yield step
    for step in snap("tanitim", 2.4): yield step
    for step in press("Enter"): yield step
    yield .6
    for step in press("Enter"): yield step
    for step in snap("baslangic yazisi", .7): yield step
    run("TA.Dene kukla 1"); yield 2.4
    for step in snap("dovus"): yield step
    run("TA.Dene guc"); yield .3; run("TA.Dene hamle 0 S2")
    for step in snap("dovus, takat dolu", .35): yield step
    run("TA.Dene guc"); yield .8
    for step in press("Escape"): yield step
    for step in snap("cay molasi"): yield step
    if os.environ.get("PARCA") == "son":
        for step in press("Enter"): yield step
        run("TA.Dene kukla 1"); run("slomo 3")
        for turn in range(2):
            for k in range(60):
                run("TA.Dene can 1"); run("TA.Dene hamle 0 Heavy"); yield .12
            for step in snap("guresin sonu %d" % turn, .2): yield step
            yield 2.0
        run("slomo 1"); yield 7.0
        for step in snap("mac sonu", 2.5): yield step
    note("BITTI")


start(scenario, 120.0)
