"""Menü, giriş çekimi ve dövüş: görüntü alır, kare hızını ölçer. dene.ps1 -Betik mac.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def scenario():
    while world()[0] is None:
        yield 0.5
    where, mode = world()
    yield 6.0
    quiet = 0
    begin = time.time()
    while quiet < 2 and time.time() - begin < 60:
        quiet = quiet + 1 if workers() == 0 else 0
        yield 1.5
    note("golgelendirici beklemesi %.0f sn" % (time.time() - begin))
    del frames[:]
    yield 4.0
    rate("menu, Galata")
    for step in shot("menu"):
        yield step
    for step in tap("Enter"):
        yield step
    for wait in (.9, .9, .9):
        yield wait
        for step in shot("giris"):
            yield step
    yield 4.0
    del frames[:]
    for step in shot("durus"):
        yield step
    run("Input.+key D")
    yield .5
    for step in shot("yuruyus"):
        yield step
    run("Input.-key D")
    for key, wait in (("J", .12), ("J", .10), ("J", .12), ("K", .30), ("U", .30), ("O", .22), ("I", .35), ("J", .15)):
        for step in tap(key):
            yield step
        yield wait
        for step in shot("dovus " + key):
            yield step
        yield .55
    rate("dovus, Galata")
    note("BITTI")


start(scenario)
