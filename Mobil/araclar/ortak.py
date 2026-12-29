"""Oyunu gerçek Unreal'da denemek için ortak parçalar. -game kipinde, penceresiz ve sessiz çalışır; projeye dokunmaz.
mac.py, bitirici.py, arenalar.py ve yakin.py bunu içe alır, hepsini dene.ps1 başlatır. Sonuç Saved/Deneme klasörüne yazılır."""
import os
import subprocess
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Deneme")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "sonuc.txt"), "w", encoding="utf-8")
T0 = time.time()


def note(*parts):
    LOG.write("%6.1f  %s\n" % (time.time() - T0, " ".join(str(p) for p in parts)))
    LOG.flush()


def world():
    for mode in unreal.ObjectIterator(unreal.GameModeBase):
        if not mode.get_name().startswith("Default__"):
            found = mode.get_world()
            if found:
                return found, mode
    return None, None


def run(command):
    where, _ = world()
    unreal.SystemLibrary.execute_console_command(where, command)


def workers():
    try:
        text = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ShaderCompileWorker.exe", "/NH"], capture_output=True, text=True, creationflags=0x08000000).stdout
        return text.count("ShaderCompileWorker")
    except Exception:
        return -1


frames = []              # (gercek sure) kare basina


def rate(tag):
    if frames:
        ordered = sorted(frames)
        mean = sum(frames) / len(frames)
        slow = ordered[int(len(ordered) * 0.99) - 1] if len(ordered) > 100 else ordered[-1]
        note("HIZ %s: ortalama %.0f kare/sn, en yavas %%1: %.0f kare/sn (%d kare)" % (tag, 1.0 / mean, 1.0 / slow, len(frames)))
    del frames[:]


def tap(key):
    run("Input.+key %s" % key)
    yield 0.0
    run("Input.-key %s" % key)
    yield 0.0


def shot(tag):
    note("GORUNTU", tag)
    run("Shot")
    yield 0.4


def look(where, target):
    for camera in unreal.ObjectIterator(unreal.CameraActor):
        if not camera.get_name().startswith("Default__") and camera.get_world():
            camera.set_actor_location_and_rotation(where, unreal.MathLibrary.find_look_at_rotation(where, target), False, False)


def start(scenario, limit=135.0):
    """Senaryoyu kare kare oynatır. limit saniyede ne olursa olsun oyunu kapatır."""
    play = scenario()
    wake = [0.0]
    handle = [None]

    def close():
        if handle[0] is not None:
            unreal.unregister_slate_post_tick_callback(handle[0])
            handle[0] = None
            run("quit")

    def tick(delta):
        now = time.time()
        if delta > 0:
            frames.append(delta)
        if now - T0 > limit:
            note("SURE DOLDU")
            close()
            return
        if now < wake[0]:
            return
        try:
            wake[0] = now + next(play)
        except StopIteration:
            close()
        except Exception:
            note("BETIK HATASI", traceback.format_exc())
            close()

    handle[0] = unreal.register_slate_post_tick_callback(tick)
    note("betik basladi, motor", unreal.SystemLibrary.get_engine_version())
