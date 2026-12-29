"""Hangi grafik ayarı kaç kare kazandırıyor: dövüş sahnesinde ayarları tek tek değiştirip ölçer. Kendi ekranında: dene.ps1 -Betik hiz.py -En 2560 -Boy 1600
AYAR ortam değişkeni kendi listeni verir: "ad=komut;komut|ad=komut". Komutların eski değeri her denemeden sonra geri gelir. İşlemci ve ekran kartı süreleri: motorun Python'uyla dokum.py (kayıt adı vermeden)."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

LIST = "cozunurluk 50=r.ScreenPercentage 50|golge 2=sg.ShadowQuality 2|isik 2=sg.GlobalIlluminationQuality 2|yansima 2=sg.ReflectionQuality 2|son islem 2=sg.PostProcessQuality 2|kenar 2=sg.AntiAliasingQuality 2|kenar gecmisi 100=r.TSR.History.ScreenPercentage 100|sis yok=r.VolumetricFog 0|tel sac yok=r.HairStrands.Strands 0|odak yok=r.DepthOfFieldQuality 0|golge cozunurlugu -1=r.Shadow.Virtual.ResolutionLodBiasDirectional 0.5|lumen yok=r.DynamicGlobalIlluminationMethod 0;r.ReflectionMethod 2"
HOME = os.path.join(OUT, "..", "Profiling", "CSV"); frames_seen = [0]
value = unreal.SystemLibrary.get_console_variable_string_value


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    for key, wait in (("Enter", .9), ("Enter", 2.6)):
        for step in tap(key): yield step
        yield wait
    run("TA.Dene kukla 1"); yield 1.0
    note("DEGER ScreenPercentage", value("r.ScreenPercentage"), "varsayilan kip", value("r.ScreenPercentage.Default.Desktop.Mode"), "en az", value("r.ScreenPercentage.MinResolution"), "en cok", value("r.ScreenPercentage.MaxResolution"))
    if os.environ.get("ONCE"):
        for line in os.environ["ONCE"].split(";"): run(line)
        yield 1.0
    old_files = set(glob.glob(HOME + "/*.csv")); parts = []; run("csvprofile start"); yield .3; frames_seen[0] = 0; del frames[:]
    for part in ["temel="] + os.environ.get("AYAR", LIST).split("|") + ["temel yeniden="]:
        tag, lines = part.split("=", 1); lines = [l for l in lines.split(";") if l]; old = [(l.split(" ")[0], value(l.split(" ")[0])) for l in lines]
        for line in lines: run(line)
        yield .8; frames_seen[0] += len(frames); del frames[:]; first = frames_seen[0]; yield 1.3; count = len(frames); rate(tag); frames_seen[0] += count; parts.append((tag, first, first + count))
        if os.environ.get("CEK"):
            for step in shot(tag): yield step
        for name, was in old: run("%s %s" % (name, was))
        yield .3
    run("csvprofile stop"); begin, size = time.time(), -1
    while time.time() - begin < 30:
        yield 1.5; new = [p for p in glob.glob(HOME + "/*.csv") if p not in old_files]; now = os.path.getsize(new[0]) if new else 0
        if now > 0 and now == size: break
        size = now
    json.dump(dict(file=os.path.abspath(new[0]), parts=parts), open(os.path.join(OUT, "dilimler.json"), "w", encoding="utf-8")); note("BITTI")

start(scenario, 120.0)