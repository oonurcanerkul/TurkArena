"""Menüdeki karakter kartlarının yüzlerini oyunun içinden çeker: beş karakter, aynı kamera ve ışık. dene.ps1 -Betik portre.py -En 1920 -Boy 1080
Ardından Tools/yuzler.ps1 ortadaki kareyi keser, Tools/yuzler.py editörde Content/Arena/Ui içine alır. Karakterin modeli değişince yenilenir."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

# (açı, uzaklık, kamera yüksekliği, bakılan yükseklik): Arena::Roster() sırası
VIEW = [(20, 118, 160, 159), (20, 138, 160, 161), (20, 138, 172, 170), (20, 122, 158, 146), (20, 142, 176, 176)]


ONLY = os.environ.get("KIM", "")                                                           # yalnız bu sıradakiler: KIM=3 Attila; sonra Tools/yuzler.ps1 -Ad Attila


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    for h in unreal.ObjectIterator(unreal.HUD):
        if h.get_world() == where: h.set_editor_property("show_hud", False)
    for index, view in enumerate(VIEW):
        if index:
            for step in tap("D"): yield step
        if ONLY and str(index) not in ONLY: continue
        run("TA.Dene bak 0 %d %d %d %d" % view); yield 3.2
        for c in unreal.ObjectIterator(unreal.StaticMeshComponent):          # silah yüzün önüne geçmesin
            if c.get_world() == where and c.get_name() == "Weapon": c.set_visibility(False)
        yield .4
        for step in shot("yuz %d" % index): yield step
    note("BITTI")


start(scenario, 90.0)