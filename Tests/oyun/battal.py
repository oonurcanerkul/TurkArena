"""Battal Gazi'nin oyundaki hâli. Menüden kahraman seçilir. PARCA: menu, giris, yuruyus, hamle, ozel, bitirici, hiz. dene.ps1 -Betik battal.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

PART = os.environ.get("PARCA", "hamle")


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
    for k in range(2):
        for step in tap("D"): yield step
        yield .6
    yield 3.5
    if PART == "menu":
        for step in shot("menu"): yield step
        del frames[:]; yield 2.; rate("menu"); note("BITTI"); return
    for step in tap("Enter"): yield step
    if PART == "giris":
        del frames[:]; yield .15
        for step in series("giris", 12, .16): yield step
        rate("giris"); note("BITTI"); return
    yield 1.6
    for step in tap("Enter"): yield step
    yield 2.4; run("TA.Dene kukla 1")
    if PART == "yuruyus":
        for turn, tag in ((40, "onden"), (150, "arkadan")):
            run("TA.Dene bak 0 %d 360 115 90" % turn)
            for pace in (45, 100):
                for name, side, ahead in (("ileri", 0, 1), ("geri", 0, -1), ("sag", 1, 0)):
                    run("TA.Dene yuru 0 %d %d" % (side * pace, ahead * pace)); yield .45
                    for step in series("%s %s %d" % (tag, name, pace), 1, .08): yield step
        run("TA.Dene yuru 0 0 0")
    if PART == "hamle":
        run("TA.Dene bak 0 %s" % os.environ.get("BAK", "35 330 120 95")); yield 1.2
        for step in series("durus", 1, .2): yield step
        for key, count in (("Light", 3), ("Light", 3), ("Light", 4), ("Heavy", 6), ("Dodge", 2), ("S1", 3), ("S2", 5)):
            act(0, key); yield .05
            for step in series(key, count, .09): yield step
            yield .12 if (key, count) == ("Light", 3) else .8
    if PART == "ozel":
        yield .8; act(0, "S1"); yield .12; act(1, "Light")
        for step in series("karsilik", 5, .06): yield step
        yield 1.2; act(0, "Special"); yield .3; del frames[:]
        for step in series("ozel", 12, .08): yield step
        rate("ozel"); yield 1.2; act(1, "Heavy"); yield .4
        for step in series("vurulma", 3, .09): yield step
    if PART == "hiz":
        run("TA.Dene kukla 0"); yield 1.; del frames[:]; yield 6.; rate("dovus")
    if PART == "bitirici":
        run("TA.Dene kukla 1"); run("slomo 3"); name, begin = "", time.time()
        while time.time() - begin < 80 and not name.endswith("Finisher"):
            men = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_name() == "Body" and c.get_world() == where and c.get_owner() and "Battal" in c.get_owner().get_class().get_name()]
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