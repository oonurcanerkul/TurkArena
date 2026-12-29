"""Hızlandırılmış maçı kazanır, bitirici ve zafer sahnesini görüntüler. dene.ps1 -Betik bitirici.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def scenario():
    """Hızlandırılmış maçı kazanana kadar oynar, bitirici ile zaferi yavaş çekimde görüntüler."""
    while world()[0] is None:
        yield 0.5
    where, mode = world()
    yield 8.0
    for step in shot("menu"):
        yield step
    for step in tap("Enter"):
        yield step
    yield 1.0; run("slomo 3"); yield 2.0
    body = None; begin = time.time(); seen = set(); order = ["J", "J", "K", "J", "U", "J", "J", "O", "I"]; n = 0
    run("Input.+key W")
    while time.time() - begin < 105:
        man = [c for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent) if c.get_name() == "Body" and c.get_world() == where and c.get_owner() and "Keloglan" in c.get_owner().get_class().get_name()]
        if man:
            anim = man[0].get_anim_instance(); clip = anim.get_current_active_montage() if anim else None; name = clip.get_name() if clip else ""
            if name and name not in seen:
                seen.add(name); note("montaj", name)
            if name.endswith("Finisher"):
                break
        for step in tap(order[n % len(order)]):
            yield step
        n += 1
        if n % 24 == 0:                                                # maç kaybedildiyse yeniden başlatır, dövüşte etkisizdir
            for step in tap("Enter"):
                yield step
        yield 0.09
    run("Input.-key W"); run("slomo 0.5"); note("bitirici", name)
    if not name.endswith("Finisher"):
        note("HATA bitirici gelmedi, maç kazanılamadı")
        return
    for k in range(12):
        for step in shot("bitirici %d" % k):
            yield step * 1.6
    for k in range(4):
        yield 0.9
        for step in shot("zafer %d" % k):
            yield step
    run("slomo 1"); note("BITTI")


start(scenario, 175.0)
