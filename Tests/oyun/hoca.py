"""Nasreddin Hoca'nın oyundaki hâli. PARCA ortam değişkeni bölümü seçer: giris, girishiz (görüntü almadan hız), girisyakin (sahneyi durdurup dört yandan), yuruyus, yonler (Hoca ile Keloğlan dört yöne iki hızda, sonra uzaktan yüz), hamle, kazan (açık kazana üç beceri), ozel, bitirici, hiz (görüntü almadan dövüş hızı ve ekran kartının işi; tüysüz karşılaştırmalı). dene.ps1 -Betik hoca.py ile çalışır.
Oyuncu Keloğlan, rakip Hoca'dır; hamleleri TA.Dene komutu başlatır (Source/TurkArena/ArenaGameMode.cpp: Try)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

PART = os.environ.get("PARCA", "hamle")


def series(tag, count, gap):
    """Aynı hareketin art arda kareleri."""
    for k in range(count):
        for step in shot("%s %d" % (tag, k)):
            yield max(gap, .03)


def act(who, key):
    run("TA.Dene guc"); run("TA.Dene hamle %d %s" % (who, key))


def arrival(where):
    """Hoca'nın girişi başlayana kadar bekler: eşek o ana kadar zeminin altında durur. Sabit süre beklemek bazen erken başlatıyordu."""
    begin, up = time.time(), False
    while time.time() - begin < 12 and not up:
        yield .02
        beast = next((c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_world() == where and c.get_owner() and c.get_skeletal_mesh_asset() and c.get_skeletal_mesh_asset().get_name() == "SKM_HocaEsek"), None); up = bool(beast) and beast.get_world_location().z > -1000
    note("esek %.1f sn sonra geldi" % (time.time() - begin))


def scenario():
    while world()[0] is None:
        yield 0.5
    where, mode = world()
    yield 7.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 60:
        quiet = quiet + 1 if workers() == 0 else 0
        yield 1.0
    note("golgelendirici beklemesi %.0f sn" % (time.time() - begin))
    for step in tap("Enter"):
        yield step
    if PART in ("giris", "girishiz"):
        for step in arrival(where):
            yield step
        del frames[:]
        if PART == "girishiz":
            if os.environ.get("KOMUT"): run(os.environ["KOMUT"])
            yield 4.6
        for k in range(15 if PART == "giris" else 0):
            for step in shot("giris %d" % k):
                yield .30
        rate("giris"); note("BITTI"); return
    if PART == "girisyakin":
        for step in arrival(where):
            yield step
        parts = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_world() == where and c.get_owner()]; beast = next(c for c in parts if c.get_skeletal_mesh_asset() and c.get_skeletal_mesh_asset().get_name() == "SKM_HocaEsek")
        yield .3; mode.set_actor_tick_enabled(False); run("r.DepthOfFieldQuality 0"); run("r.MotionBlurQuality 0")
        body = next(c for c in parts if c.get_name() == "Body" and "Hoca" in c.get_owner().get_class().get_name())
        anim, clip, one = body.get_anim_instance(), unreal.load_asset("/Game/Arena/Fighters/Hoca/Hareket/AM_Hoca_Intro"), body.get_owner().get_attach_parent_actor(); ahead, right = one.get_actor_forward_vector(), one.get_actor_right_vector()
        for h in unreal.ObjectIterator(unreal.HUD):
            if h.get_world() == where: h.set_editor_property("show_hud", False)
        for t in [float(x) for x in os.environ.get("ANLAR", "1.0,3.7").split(",")]:
            anim.montage_play(clip, 1.0, unreal.MontagePlayReturnType.MONTAGE_LENGTH, 0.0, True); anim.montage_set_position(clip, t); yield 0.0; anim.montage_pause(clip); beast.set_position(t, False); beast.stop(); yield 1.6
            hip = body.get_socket_location("pelvis"); spot = lambda v: hip + ahead * v[0] + right * v[1] + unreal.Vector(0, 0, v[2])          # (ileri, saga, yukari): kalcadan
            for name, eye, aim in (("yan", (20, -190, 25), (0, 0, 0)), ("arkadan", (150, -150, 60), (0, 0, -5)), ("onden", (-150, -140, 55), (0, 0, 0)), ("obur", (20, 200, 40), (0, 0, 0)), ("dirsek", (15, -95, 35), (-10, -15, 25))):
                look(spot(eye), spot(aim)); yield .5
                for step in shot("%s %.1f" % (name, t)):
                    yield step
        note("BITTI"); return
    yield .8
    for step in tap("Enter"):
        yield step
    yield 2.2
    run("TA.Dene kukla 1")
    if PART == "yuruyus":                                              # rakip kendiliğinden yürür: kukla kapalı, Hoca izlenir
        run("TA.Dene kukla 0"); run("TA.Dene bak 1 35 330 105 88")
        del frames[:]
        for step in series("yuruyus", 14, .28):
            yield step
        rate("Hoca yakindan")
    if PART == "hiz":                                                  # rakip kendi oynar, oyuncu durur; ekran görüntüsü alınmaz, çünkü kareyi durdurur
        run("TA.Dene kukla 0"); yield 1.0
        for tag, line in (("dovus", ""), ("dovus, tel tel sac kapali", "r.HairStrands.Strands 0"), ("dovus, yeniden", "r.HairStrands.Strands 1")):
            if line: run(line); yield 1.0
            del frames[:]; yield 6.0
            rate(tag)
        run("TA.Dene bak 1 20 170 160 150"); yield 1.0; del frames[:]; yield 4.0; rate("Hoca'nin yuzune yakin")
        run("TA.Dene bak -1"); yield .6; run("r.ProfileGPU.ShowUI 0"); run("ProfileGPU"); yield 1.5
    if PART == "yonler":
        for who in (1, 0):
            run("TA.Dene bak %d 40 360 110 88" % who)
            for pace in (45, 100):
                for name, side, ahead in (("ileri", 0, 1), ("geri", 0, -1), ("sag", 1, 0), ("sol", -1, 0)):
                    run("TA.Dene yuru %d %d %d" % (who, side * pace, ahead * pace)); yield .40
                    for step in series("%s %s %d" % ("Hoca" if who else "Kel", name, pace), 2, .06):
                        yield step
            run("TA.Dene yuru %d 0 0" % who)
        for who in (1, 0):
            for far in (500, 800, 1200):
                run("TA.Dene bak %d 15 %d 165 140" % (who, far)); yield .8
                for step in shot("%s uzak %d" % ("Hoca" if who else "Kel", far)):
                    yield step
    if PART == "hamle":
        run("TA.Dene bak 1 40 330 115 92"); yield 1.2
        for step in series("durus", 1, .2):
            yield step
        for key, count in (("Light", 3), ("Light", 3), ("Light", 4), ("Heavy", 6), ("Dodge", 3), ("S1", 5)):
            act(1, key); yield .05
            for step in series(key, count, .1):
                yield step
            yield .12 if (key, count) == ("Light", 3) else .7
    if PART == "kazan":                                                # kazan açıkken Keloğlan sırayla üç becerisine basar: her birinin karşılığını yemeli
        run("TA.Dene bak 1 75 470 120 105"); yield 1.0
        for key, wait, count in (("S1", .12, 8), ("S2", .05, 5), ("Special", .12, 8)):
            act(1, "S1"); yield wait; act(0, key); yield .16
            for step in series("kazan " + key, count, .06):
                yield step
            yield 1.6
    if PART == "ozel":
        yield 1.0
        act(1, "S1"); yield .12; act(0, "Light")                      # kazan doğurur
        for step in series("karsilik", 7, .05):
            yield step
        yield 1.2; act(1, "S2"); yield .22
        for step in series("duduk", 5, .09):
            yield step
        yield 1.0; act(1, "Special"); yield .42; del frames[:]
        for step in series("ozel", 11, .16):
            yield step
        rate("dalgalar")
        yield .8
    if PART == "bitirici":                                             # Hoca oyuncu olmadan da kazanır: Keloğlan durur, Hoca vurur
        run("TA.Dene kukla 0"); run("slomo 3"); name, begin = "", time.time()
        while time.time() - begin < 100 and not name.endswith("Finisher"):
            men = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_name() == "Body" and c.get_world() == where and c.get_owner() and "Hoca" in c.get_owner().get_class().get_name()]
            anim = men[-1].get_anim_instance() if men else None; clip = anim.get_current_active_montage() if anim else None; name = clip.get_name() if clip else ""
            yield .02
        run("slomo 1"); note("bitirici", name); del frames[:]
        for step in series("bitirici", 16, .38):
            yield step
        rate("bitirici")
        for step in series("zafer", 4, .8):
            yield step
        yield 1.6
        for step in series("son", 2, 1.2):                                # sonuç ekranı
            yield step
    note("BITTI")


start(scenario, 175.0)
