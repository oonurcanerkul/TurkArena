"""Vuruş rakibe gerçekten değiyor mu: çekirdek "vurdu" dediği anda silah ile rakibin gövdesi arasındaki boşluğu ölçer, o anı oyun kamerasından ve yandan çeker.
dene.ps1 -Betik vurus.py. KIM: kahramanlar (0 Keloğlan, 1 Hoca, 2 Battal, 3 Attila), GORUNTU=0 yalnız ölçer. Satır: kim hamle, başlangıç uzaklığı, vuruş anındaki uzaklık, boşluk (eksi: silah gövdenin içinde)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

WHO = [int(k) for k in os.environ.get("KIM", "2,3,0,1").split(",")]; PICTURES = os.environ.get("GORUNTU", "1") == "1"
LATE = tuple(float(x) for x in os.environ.get("SONRA", "0,.10").split(","))                      # vuruştan kaç saniye sonra çekilir
NAMES = ("Keloglan", "Hoca", "Battal", "Attila", "Yeniceri")
LIMBS = (("pelvis", "spine_02", .17), ("spine_02", "spine_04", .18), ("spine_04", "neck_01", .13), ("neck_01", "head", .10), ("upperarm_l", "lowerarm_l", .06), ("upperarm_r", "lowerarm_r", .06), ("lowerarm_l", "hand_l", .05), ("lowerarm_r", "hand_r", .05), ("thigh_l", "calf_l", .09), ("thigh_r", "calf_r", .09))
clock = lambda where: unreal.GameplayStatics.get_time_seconds(where)
trio = lambda v: (v.x / 100, v.y / 100, v.z / 100)
mixed = lambda a, b, t: tuple(p + (q - p) * t for p, q in zip(a, b))
far = lambda a, b: sum((p - q) ** 2 for p, q in zip(a, b)) ** .5


class Man:
    def __init__(self, actor):
        skins = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_world() == actor.get_world() and c.get_skeletal_mesh_asset() and c.does_socket_exist("hand_r") and c.does_socket_exist("spine_04") and c.does_socket_exist("pelvis")]          # MetaHuman gövdesi ayrı bir aktördedir
        self.actor, self.weapon = actor, next(c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == "Weapon"); self.body = min(skins, key=lambda c: (far(trio(c.get_socket_location("pelvis"))[:2], self.spot()[:2]) > .8, c.get_name() != "Body"))

    def spot(self): return trio(self.actor.get_actor_location())
    def bone(self, name): return trio(self.body.get_socket_location(name))
    def held(self): return self.body.get_editor_property("global_anim_rate_scale") < .5

    def blade(self):
        """Silahın eli ve ucu: modelin en uzun ekseninin elden uzak ucu."""
        box = self.weapon.get_editor_property("static_mesh").get_bounding_box(); low, high = box.min, box.max; size = (high.x - low.x, high.y - low.y, high.z - low.z); axis = "xyz"[size.index(max(size))]; ends = []
        for side in (low, high):
            point = unreal.Vector((low.x + high.x) / 2, (low.y + high.y) / 2, (low.z + high.z) / 2); setattr(point, axis, getattr(side, axis)); ends.append(trio(unreal.MathLibrary.transform_location(self.weapon.get_world_transform(), point)))
        hand = self.bone("hand_r"); return hand, max(ends, key=lambda e: far(e, hand))


def gap(one, other):
    hand, tip = one.blade(); steel = [mixed(hand, tip, k / 12) for k in range(13)]; best = 9.
    for a, b, thick in LIMBS:
        a, b = other.bone(a), other.bone(b); best = min(best, min(far(s, mixed(a, b, k / 4)) for s in steel for k in range(5)) - thick)
    return best


def scenario():
    while world()[0] is None: yield .5
    yield 5.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40: quiet = quiet + 1 if workers() == 0 else 0; yield .7
    run("r.MotionBlurQuality 0")
    for hero in WHO:
        run("TA.Dene kahraman %d" % hero); yield .4; run("TA.Dene rakip %d" % (3 if hero == 0 else 0)); yield 1.2
        yield from tap("Enter"); yield 1.6; yield from tap("Enter"); yield 2.6
        run("TA.Dene kukla 1"); where, _ = world(); men = [a for a in unreal.ObjectIterator(unreal.ArenaFighter) if a.get_world() == where and unreal.SystemLibrary.is_valid(a) and any(c.get_name() == "Weapon" for c in a.get_components_by_class(unreal.StaticMeshComponent))]
        note("DOVUSCU", [(a.get_name(), a.get_actor_location().to_tuple()) for a in men]); before = [trio(a.get_actor_location()) for a in men]; run("TA.Dene yuru 0 0 100"); yield .4; run("TA.Dene yuru 0 0 0"); moved = [far(trio(a.get_actor_location()), b) for a, b in zip(men, before)]; me = Man(men[moved.index(max(moved))]); foe = Man(next(a for a in men if a != me.actor))          # yürüyen oyuncudur
        plans = [(d, moves, False) for d in (1.5, 2.1) for moves in (("Light", "Light", "Light"), ("Heavy",))] + ([(1.9, ("Light",), True), (1.9, ("Heavy",), True)] if PICTURES else [])
        for start_far, moves, aside in plans:
            run("TA.Dene can 150"); run("slomo 1"); run("TA.Dene bak %s" % ("0 90 430 120 105" if aside else "-1")); yield .5
            for way in (-100, 100):          # önce uzaklaş, sonra istenen uzaklığa gir
                run("TA.Dene yuru 0 0 %d" % way); begin = time.time()
                while time.time() - begin < 3 and (far(me.spot(), foe.spot()) < start_far + .5 if way < 0 else far(me.spot(), foe.spot()) > start_far): yield 0
            run("TA.Dene yuru 0 0 0"); yield .35; run("slomo .2")
            for number, move in enumerate(moves):
                run("TA.Dene hamle 0 %s" % move); began, first, least, hit = clock(where), far(me.spot(), foe.spot()), 9., None; tag = "%s %s%s" % (NAMES[hero], move, number + 1 if len(moves) > 1 else "")
                while clock(where) - began < (.95 if move == "Heavy" else .5 if number < 2 and len(moves) > 1 else .7):
                    if clock(where) - began > .08: least = min(least, gap(me, foe))
                    if hit is None and me.held():
                        hit = clock(where); note("OLCUM %-18s bas %.2f vurus %.3f sn uzaklik %.2f bosluk %+.2f" % (tag, first, hit - began, far(me.spot(), foe.spot()), gap(me, foe)))
                        if PICTURES and (aside or start_far == 2.1) and number in (0, 2):
                            for late in LATE:
                                while clock(where) - hit < late: yield 0
                                note("GORUNTU", tag, "yandan" if aside else "oyun", late); run("Shot"); yield .12
                    if number + 1 < len(moves) and clock(where) - began > .36: break
                    yield 0
                note("OLCUM %-18s en az bosluk %+.2f%s" % (tag, least, "" if hit else ", VURMADI"))
            yield .5
        run("TA.Dene bak -1"); run("slomo 1"); yield .3; yield from tap("P"); yield .8; yield from tap("Up"); yield .3; yield from tap("Enter"); yield 1.5
    note("BITTI")


start(scenario, 170.0)
