"""Menüden Nasreddin Hoca'yı kahraman seçer ve onunla klavyeden dövüşür: seçim, giriş, vuruşlar, beceriler. dene.ps1 -Betik kahraman.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def who(where):
    """Sahnedeki gerçek modeller."""
    return sorted({c.get_owner().get_class().get_name() for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_name() == "Body" and c.get_world() == where and c.get_owner()})


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    for step in shot("menu ilk"): yield step
    for step in tap("D"): yield step
    yield 2.5; note("sahnede", who(where))
    for step in shot("menu Hoca secili"): yield step
    del frames[:]; yield 1.5; rate("menu")
    for step in tap("Enter"): yield step
    yield 2.6
    for step in shot("giris"): yield step
    for step in tap("Enter"): yield step
    yield 2.4; run("TA.Dene kukla 1"); run("Input.+key W"); yield .7; run("Input.-key W")
    for step in shot("dovus basladi"): yield step
    for key, name in (("J", "hafif"), ("K", "agir"), ("U", "kazan"), ("O", "duduk"), ("I", "gole maya")):
        run("TA.Dene guc"); yield .1
        for step in tap(key): yield step
        yield .30
        for step in shot(name): yield step
        yield .7
    run("TA.Dene kukla 0"); run("TA.Dene guc"); del frames[:]; yield 4.0; rate("dovus")
    for step in shot("dovus"): yield step
    for step in tap("P"): yield step
    yield .3
    for step in shot("duraklat"): yield step
    note("BITTI")


start(scenario, 100.0)