"""Dört arenayı menüde gezer, Galata'da dövüşür, kare hızını ölçer. dene.ps1 -Betik arenalar.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def scenario():
    while world()[0] is None:
        yield 0.5
    where, mode = world()
    note("oyun kipi:", mode.get_class().get_name(), "harita:", where.get_name())
    yield 6.0
    quiet = 0
    begin = time.time()
    while quiet < 2 and time.time() - begin < 75:          # golgelendiriciler derlenirken bekle
        count = workers()
        quiet = quiet + 1 if count == 0 else 0
        yield 2.0
    note("golgelendirici beklemesi bitti: %.0f sn, kalan isci %d" % (time.time() - begin, workers()))
    del frames[:]
    yield 4.0
    rate("menu, Galata")
    for step in shot("menu Galata"):
        yield step
    for place in ("Kapalicarsi", "Travertenler", "Kopru", "Galata (tekrar)"):
        for step in tap("R"):
            yield step
        yield 2.0
        for step in shot("menu " + place):
            yield step
    for step in tap("Enter"):
        yield step
    yield 1.6
    for step in shot("giris cekimi"):
        yield step
    yield 5.0
    del frames[:]
    run("Input.+key W")
    yield 1.2
    run("Input.-key W")
    order = ["J", "J", "K", "U", "J", "O", "SpaceBar", "J", "I", "K"]
    for turn in range(2):
        for key in order:
            for step in tap(key):
                yield step
            yield 0.45
        for step in shot("dovus %d" % (turn + 1)):
            yield step
    rate("dovus, Galata")
    for step in tap("P"):
        yield step
    look(unreal.Vector(-950, -500, 170), unreal.Vector(1900, 150, 1500))
    yield 1.5
    for step in shot("kule uzaktan"):
        yield step
    look(unreal.Vector(300, 900, 200), unreal.Vector(-700, -1900, 700))
    yield 1.5
    for step in shot("meydan binalari"):
        yield step
    note("BITTI")


start(scenario)
