"""İki kişilik oyun: menüde "Arkadaşın" seçilir, sağdaki sahte kolla (TA.Dene kol) oynar. Yandan kamera, iki yanlı gösterge, vuruş anları ve yaralı yüz çekilir.
dene.ps1 -Betik iki.py. KIM: soldaki ve sağdaki kahraman (0 Keloğlan, 1 Hoca, 2 Battal, 3 Attila)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

ONE, TWO = (int(k) for k in os.environ.get("KIM", "2,0").split(","))
LIGHT = 0x4000                                                  # koldaki X
clock = lambda: unreal.GameplayStatics.get_time_seconds(world()[0])


def after(seconds):
    """Oyunun kendi saatiyle bekler: slomo açıkken de doğru anı tutar."""
    begin = clock()
    while clock() - begin < seconds: yield 0


def snap(what):
    note("GORUNTU", what); run("Shot"); yield .15


def scenario():
    while world()[0] is None: yield .5
    yield 5.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40: quiet = quiet + 1 if workers() == 0 else 0; yield .7
    run("r.MotionBlurQuality 0"); run("TA.Dene kahraman %d" % ONE); yield .4; run("TA.Dene rakip %d" % TWO); yield .6; run("TA.Dene iki 1"); yield .4
    yield from tap("Enter"); yield 1.6; yield from tap("Enter"); yield 2.6
    where = world()[0]; men = [a for a in unreal.ObjectIterator(unreal.ArenaFighter) if a.get_world() == where and unreal.SystemLibrary.is_valid(a) and any(c.get_name() == "Weapon" for c in a.get_components_by_class(unreal.StaticMeshComponent))]
    far = lambda: ((men[0].get_actor_location().x - men[1].get_actor_location().x) ** 2 + (men[0].get_actor_location().y - men[1].get_actor_location().y) ** 2) ** .5 / 100
    def close():
        run("TA.Dene yuru 0 0 100"); begin = time.time()
        while far() > 1.75 and time.time() - begin < 4: yield 0
        run("TA.Dene yuru 0 0 0"); yield .35

    def struck(what, moments):
        """Soldaki ağır vurur; vuruş anından (gövdenin donduğu an) sonraki anlar çekilir."""
        skins = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_world() == where and c.get_skeletal_mesh_asset() and c.does_socket_exist("hand_r")]
        run("slomo .2"); run("TA.Dene hamle 0 Heavy"); begin = clock(); yield from after(.485); yield from snap("%s savurma" % what)
        while clock() - begin < 1.0 and not any(c.get_editor_property("global_anim_rate_scale") < .5 for c in skins): yield 0
        hit = clock(); note("VURUS %s %.3f sn" % (what, hit - begin))
        for late in moments:
            while clock() - hit < late: yield 0
            cards = [c for c in unreal.ObjectIterator(unreal.StaticMeshComponent) if c.get_world() == where and c.is_visible() and c.get_material(0) and c.get_material(0).get_name() in ("M_KanSicrama", "M_Iz", "M_Kan")]
            note("PARCA", {n: sum(c.get_material(0).get_name() == n for c in cards) for n in ("M_KanSicrama", "M_Iz", "M_Kan")}, [(tuple(round(v) for v in c.get_world_location().to_tuple()), round(c.get_world_scale().x, 3)) for c in cards if c.get_material(0).get_name() == "M_KanSicrama"])
            yield from snap("%s +%.2f sn" % (what, late))
        yield from after(.5); run("slomo 1")

    run("TA.Dene kol 0 0 0 0 0"); yield .5; note("UZAKLIK bas %.2f" % far()); yield from snap("baslangic, sagda kol")
    run("TA.Dene kol 0 0 -100 0 0"); yield .6; note("UZAKLIK kol sola itti %.2f" % far()); run("TA.Dene kol 0 0 0 0 0"); yield from close(); run("slomo .25")
    run("TA.Dene kol 0 %d 0 0 0" % LIGHT); yield from after(.21); yield from snap("sagdaki kolla vurdu"); run("TA.Dene kol 0 0 0 0 0"); yield from after(.6); run("slomo 1")
    yield from close(); yield from struck("yandan", (.02, .09, .18, .34)); run("TA.Dene can 60"); yield from close()
    run("TA.Dene bak 0 180 330 185 125"); yield .3; yield from struck("omuzdan", (.05, .14)); run("TA.Dene can 40"); yield from close(); run("TA.Dene hamle 0 Light"); yield .9
    marks = [d for d in unreal.ObjectIterator(unreal.DecalComponent) if d.get_world() == where and d.is_visible()]
    note("LEKE %d" % len(marks), [tuple(round(v) for v in d.get_world_location().to_tuple() + d.get_world_scale().to_tuple()) for d in marks[:6]], "dovusculer", [tuple(round(v) for v in m.get_actor_location().to_tuple()) for m in men])
    run("TA.Dene bak 1 8 105 166 163"); yield .5; yield from snap("yarali yuz"); run("TA.Dene bak 1 130 240 230 0"); yield .4; yield from snap("yerdeki lekeler"); run("TA.Dene bak -1"); yield .2
    run("TA.Dene kol 0 0 100 0 0"); yield 1.2; note("UZAKLIK kol saga itti %.2f" % far()); run("TA.Dene kol 0"); yield .3; yield from snap("kol cikti, klavye tuslari")


start(scenario)
