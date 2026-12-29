"""Kısa dövüş klibi: oyun onda bir hızda oynarken saniyenin otuzda biri arayla kare alır; klip_yap.py bunlardan normal hızda, sessiz video yapar.
dene.ps1 -Betik klip.py -En 1280 -Boy 800 -Kucuk 480. KIM: soldaki ve sağdaki kahraman (0 Keloğlan, 1 Hoca, 2 Battal, 3 Attila)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

ONE, TWO = (int(k) for k in os.environ.get("KIM", "2,0").split(","))
WALK, STAND = "TA.Dene yuru 0 0 100", "TA.Dene yuru 0 0 0"
PLAN = [(.15, "TA.Dene hamle 0 Light"), (.55, "TA.Dene hamle 0 Light"), (.95, "TA.Dene hamle 0 Light"), (1.7, WALK), (2.0, STAND), (2.1, "TA.Dene hamle 1 Heavy"), (3.0, "TA.Dene can 48"),
        (3.05, WALK), (3.35, STAND), (3.45, "TA.Dene hamle 0 Heavy"), (4.5, WALK), (4.8, STAND), (4.9, "TA.Dene hamle 0 Light"), (5.3, "TA.Dene hamle 0 Light")]
LONG = 6.2                                                      # saniye
clock = lambda: unreal.GameplayStatics.get_time_seconds(world()[0])


def scenario():
    while world()[0] is None: yield .5
    yield 5.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 30: quiet = quiet + 1 if workers() == 0 else 0; yield .7
    run("TA.Dene kahraman %d" % ONE); yield .4; run("TA.Dene rakip %d" % TWO); yield .6; run("TA.Dene iki 1"); yield .4
    yield from tap("Enter"); yield 1.6; yield from tap("Enter"); yield 2.6
    where = world()[0]; men = [a for a in unreal.ObjectIterator(unreal.ArenaFighter) if a.get_world() == where and unreal.SystemLibrary.is_valid(a) and any(c.get_name() == "Weapon" for c in a.get_components_by_class(unreal.StaticMeshComponent))]
    run(WALK); begin = time.time()
    while time.time() - begin < 4 and (men[0].get_actor_location() - men[1].get_actor_location()).length() > 195: yield 0
    run(STAND); yield .4
    run("slomo .1"); begin, plan = clock(), list(PLAN)
    for number in range(int(LONG * 30)):
        while clock() - begin < number / 30.0:
            while plan and clock() - begin >= plan[0][0]: run(plan.pop(0)[1])
            yield 0
        run("Shot"); yield .04
    yield .5


start(scenario)
