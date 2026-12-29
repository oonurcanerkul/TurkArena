"""Attila'nın kolu gövdeye giriyor mu, Hoca'nın eşekli girişi düzgün mü: iki sahne ağır çekimde, bulanıklıksız. PARCA: secim, giris, esek, hamle (virgülle). BAK: hamle kamerası, AYDIN: hamlede görüntüyü açan ışık basamağı (gölgedeki kolu görmek için). dene.ps1 -Betik kol.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

PART = os.environ.get("PARCA", "secim,giris,esek").split(",")


def snap(tag, count, gap=.12):
    """shot'un kısa beklemelisi: ağır çekimde sık kare."""
    for k in range(count):
        note("GORUNTU", "%s %d" % (tag, k)); run("Shot"); yield gap


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 5.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    run("r.MotionBlurQuality 0"); run("r.DepthOfFieldQuality 0"); run("TA.Dene rakip 1"); yield 1.5
    run("TA.Dene kahraman 3"); run("slomo .4")
    if "secim" in PART:
        for step in snap("secim", 24, .32): yield step
    run("slomo 1"); yield .3
    for step in tap("Enter"): yield step
    yield .1; run("slomo .4")
    if "giris" in PART:
        for step in snap("giris", 20, .32): yield step
    else: yield 7.5
    if "esek" in PART:
        begin, beast = time.time(), None
        while time.time() - begin < 14 and not (beast and beast.get_world_location().z > -1000):
            beast = next((c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_world() == where and c.get_owner() and c.get_skeletal_mesh_asset() and c.get_skeletal_mesh_asset().get_name() == "SKM_HocaEsek"), None); yield .02
        for step in snap("esek", 30, .42): yield step
    if "hamle" in PART:
        run("slomo 1"); yield .3
        for step in tap("Enter"): yield step
        yield 2.6; run("TA.Dene kukla 1"); run("TA.Dene bak 0 %s" % os.environ.get("BAK", "-30 300 120 100")); yield 1.0; run("slomo .3"); run("r.ExposureOffset %s" % os.environ.get("AYDIN", "0"))
        for key, count in (("Light", 4), ("Light", 4), ("Light", 7), ("Heavy", 10), ("S1", 6), ("S2", 10), ("Special", 7)):
            run("TA.Dene guc"); run("TA.Dene hamle 0 %s" % key)
            for step in snap(key, count, .34): yield step
            if (key, count) != ("Light", 4): yield 1.2
    note("BITTI")


start(scenario, 110.0)