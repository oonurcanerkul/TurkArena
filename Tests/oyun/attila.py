"""Attila'nın oyundaki hâli. Menüden kahraman seçilir. PARCA: menu, giris, hamle, ozel, hiz, bitirici; virgülle birkaçı bu sırayla birlikte. dene.ps1 -Betik attila.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

PART = os.environ.get("PARCA", "hamle").split(",")


def series(tag, count, gap):
    for k in range(count):
        for step in shot("%s %d" % (tag, k)):
            yield max(gap, .03)


def act(who, key):
    run("TA.Dene guc"); run("TA.Dene hamle %d %s" % (who, key))


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 60:
        quiet = quiet + 1 if workers() == 0 else 0; yield .8
    for k in range(3):
        for step in tap("D"): yield step
        yield .6
    yield .5
    if "menu" in PART:
        for step in series("menu", 6, .3): yield step
        del frames[:]; yield 2.; rate("menu")
        if PART[-1] == "menu": note("BITTI"); return
    for step in tap("Enter"): yield step
    if "giris" in PART:
        del frames[:]; yield .15
        for step in series("giris", 12, .16): yield step
        rate("giris")
        if PART[-1] == "giris": note("BITTI"); return
    yield 1.6
    for step in tap("Enter"): yield step
    yield 2.4; run("TA.Dene kukla 1")
    if "hamle" in PART:
        run("TA.Dene bak 0 %s" % os.environ.get("BAK", "35 330 120 95")); yield 1.2
        for step in series("durus", 1, .2): yield step
        for key, count in (("Light", 3), ("Light", 3), ("Light", 4), ("Heavy", 6), ("Dodge", 2), ("S1", 3), ("S2", 5)):
            act(0, key); yield .05
            for step in series(key, count, .09): yield step
            yield .12 if (key, count) == ("Light", 3) else .8
    if "ozel" in PART:
        yield .8; run("Input.+key S"); yield .9; run("Input.-key S"); yield .7; run("slomo .35"); act(0, "S1"); yield .3
        for step in series("kirbac", 9, .06): yield step
        run("slomo 1")
        yield 1.2; act(0, "Special"); yield 1.1; run("slomo .35"); del frames[:]
        for step in series("ok", 11, .22): yield step
        run("slomo 1")
        rate("ozel")
    if "hiz" in PART:
        run("TA.Dene kukla 0"); yield 1.; del frames[:]; yield 6.; rate("dovus")
    if "bitirici" in PART:
        run("TA.Dene kukla 1"); run("slomo 3"); name, begin = "", time.time()
        while time.time() - begin < 80 and not name.endswith("Finisher"):
            men = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_name() == "Body" and c.get_world() == where and c.get_owner() and "Attila" in c.get_owner().get_class().get_name()]
            anim = men[-1].get_anim_instance() if men else None; clip = anim.get_current_active_montage() if anim else None; name = clip.get_name() if clip else ""
            if not clip: act(0, "Heavy"); run("Input.+key W"); yield .05; run("Input.-key W")
            yield .02
        run("slomo 1"); note("bitirici", name); del frames[:]
        for step in series("bitirici", 14, .26): yield step
        rate("bitirici")
        for step in series("zafer", 4, .8): yield step
        yield 1.4
        for step in series("son", 1, .5): yield step
    note("BITTI")


start(scenario, 175.0)