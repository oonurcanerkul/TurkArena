"""Menü tasarımı için yazısız kareler: menüdeki kahramanlar oyunun kendi ışığında, arayüz kapalı. dene.ps1 -Betik zemin.py -En 2560 -Boy 1600
Kamera kahramanın önünde durur; (ileri, sağa, yukarı) cm cinsinden göz ve bakılan nokta aşağıdaki listededir."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

# ad, kahraman sırası, göz, bakılan nokta (dövüşçünün ayağından)
VIEWS = [("battal menu", 2, None, None),
         ("battal yakin", 2, (300, 10, 104), (0, 34, 112)),
         ("battal orta", 2, (330, -40, 96), (0, 10, 108)),
         ("hoca menu", 1, None, None),
         ("keloglan menu", 0, None, None)]


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    for h in unreal.ObjectIterator(unreal.HUD):
        if h.get_world() == where: h.set_editor_property("show_hud", False)
    now = 0
    for name, hero, eye, aim in VIEWS:
        mode.set_actor_tick_enabled(True)
        while now != hero:
            for step in tap("D" if hero > now else "A"): yield step
            now += 1 if hero > now else -1
        yield 2.6
        if eye:
            body = next(c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_name() == "Body" and c.get_world() == where and c.get_owner() and not c.get_editor_property("hidden_in_game") and c.get_world_location().z > -500)
            one = body.get_owner().get_attach_parent_actor() or body.get_owner(); foot, ahead, right = one.get_actor_location(), one.get_actor_forward_vector(), one.get_actor_right_vector()
            spot = lambda v: unreal.Vector(foot.x, foot.y, 0) + ahead * v[0] + right * v[1] + unreal.Vector(0, 0, v[2])
            mode.set_actor_tick_enabled(False); look(spot(eye), spot(aim)); yield 1.6
        for step in shot(name): yield step
    note("BITTI")


start(scenario, 90.0)
