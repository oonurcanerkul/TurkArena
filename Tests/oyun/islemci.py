"""Karenin süresi nereye gidiyor: oyun, çizim ve ekran kartı işlerinin dökümü (Saved/Profiling/CSV). dene.ps1 -Betik islemci.py -En 2560 -Boy 1600; ardından motorun Python'uyla dokum.py <kayıt.csv>"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

HOME = os.path.join(OUT, "..", "Profiling", "CSV")


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    run("r.GPUCsvStatsEnabled 1")
    for key, wait in (("Enter", .9), ("Enter", 2.6)):
        for step in tap(key): yield step
        yield wait
    run("TA.Dene kukla 1")
    if os.environ.get("ONCE"):
        for line in os.environ["ONCE"].split(";"): run(line)
    yield 1.5; old = set(glob.glob(HOME + "/*.csv")); run("csvprofile frames=150"); begin, size = time.time(), -1
    while time.time() - begin < 40:                                     # dosya kare kare yazılır; büyümesi durunca tamamdır
        yield 2.0; new = [p for p in glob.glob(HOME + "/*.csv") if p not in old]; now = os.path.getsize(new[0]) if new else 0
        if now > 0 and now == size: break
        size = now
    note("KAYIT", os.path.abspath(new[0]) if new else "yok", size)
    note("BITTI")


start(scenario, 100.0)