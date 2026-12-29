"""Keloğlan'ın yakın çekimleri. Kamera, ışık, ifade ve poz yakin.json planından gelir (PLAN ortam değişkeni başka plan verir). dene.ps1 -Betik yakin.py ile çalışır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


PLAN = __import__("json").load(open(os.path.join(HERE, os.environ.get("PLAN", "yakin.json")), encoding="utf-8"))


def scenario():
    """Yakin plan: oyunun kendi isiklari ve kamerasi, karakterin cevresinde elle yerlestirilir."""
    import math
    while world()[0] is None:
        yield 0.5
    where, mode = world()
    yield 7.0
    body = man = None
    for comp in unreal.ObjectIterator(unreal.SkeletalMeshComponent):
        if comp.get_name() == "Body" and comp.get_world() == where and comp.get_owner() and "Keloglan" in comp.get_owner().get_class().get_name():
            body, man = comp, comp.get_owner(); break
    owner = man.get_attach_parent_actor() or man
    mode.set_actor_tick_enabled(False)
    huds = [h for h in unreal.ObjectIterator(unreal.HUD) if h.get_world() == where]
    for h in huds:
        h.set_editor_property("show_hud", False)
    rects = [r for r in unreal.ObjectIterator(unreal.RectLightComponent) if r.get_world() == where]
    camera = [k for k in unreal.ObjectIterator(unreal.CameraActor) if not k.get_name().startswith("Default__") and k.get_world() == where][0]
    lens = camera.camera_component
    base = owner.get_actor_location()
    data = unreal.load_asset("/Game/Arena/Fighters/DA_Keloglan")
    note("isik", [r.get_name() for r in rects], "yer", base)
    for case in PLAN["cekim"]:
        yaw = case.get("yon", 0.0); owner.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False); a = math.radians(yaw)
        def spot(v):                                                   # (sol, on, yukari) -> dunya
            fx, fy, lx, ly = math.cos(a), math.sin(a), math.sin(a), -math.cos(a)
            return unreal.Vector(base.x + fx * v[1] + lx * v[0], base.y + fy * v[1] + ly * v[0], base.z + v[2])
        for r, spec in zip(rects, case["isik"]):
            at, to, power, color, size = spec; p, q = spot(at), spot(to)
            r.set_world_location_and_rotation(p, unreal.MathLibrary.find_look_at_rotation(p, q), False, False); r.set_intensity(power); r.set_light_color(unreal.LinearColor(*color)); r.set_source_width(size); r.set_source_height(size); r.set_attenuation_radius(700.0)
        eye, aim, focus = spot(case["goz"]), spot(case["hedef"]), spot(case.get("odak", case["hedef"]))
        camera.set_actor_location_and_rotation(eye, unreal.MathLibrary.find_look_at_rotation(eye, aim), False, False); lens.set_field_of_view(case.get("aci", 24.0))
        post = lens.get_editor_property("post_process_settings"); gap = (focus - eye).length()
        for key, value in dict(depth_of_field_fstop=case.get("diyafram", 2.0), depth_of_field_focal_distance=gap, vignette_intensity=0.5, motion_blur_amount=0.0).items():
            post.set_editor_property("override_" + key, True); post.set_editor_property(key, value)
        lens.set_editor_property("post_process_settings", post)
        if "yuz" in case:
            moods = data.get_editor_property("moods"); moods["Idle"] = moods[case["yuz"]].copy(); data.set_editor_property("moods", moods)
        anim = body.get_anim_instance()
        if "hareket" in case:
            clip = unreal.load_asset("/Game/Arena/Fighters/Keloglan/Hareket/AM_Keloglan_" + case["hareket"][0]); anim.montage_play(clip, 1.0, unreal.MontagePlayReturnType.MONTAGE_LENGTH, 0.0, True); anim.montage_set_position(clip, case["hareket"][1]); yield 0.0; anim.montage_pause(clip)
        for line in case.get("komut", []):
            run(line)
        yield case.get("bekle", 1.6)
        for step in shot(case["ad"]):
            yield step
        if "hareket" in case:
            anim.montage_stop(0.0, clip)
    note("BITTI")


start(scenario)
