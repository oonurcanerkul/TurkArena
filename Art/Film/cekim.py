"""Fragmanı kare kare çeker. cek.ps1 başlatır; Unreal -game içinde, sabit saatle çalışır (saniyede FPS*ALT adım, her ALT adımda bir film karesi).
Ortam: FILM_CEKIM (çekim adları), FILM_KARE (yalnız bu kareler; boşsa hepsi), FILM_ALT, FILM_ISIN (çekim başında ısınma adımı), FILM_CIKTI (klasör)."""
import json
import os
import subprocess
import sys
import time
import traceback
import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan
import sahne
import sahneler

E = os.environ.get; SHOTS = [s for s in E("FILM_CEKIM", "").split(",") if s]; ONLY = [int(k) for k in E("FILM_KARE", "").split(",") if k]; SUB = int(E("FILM_ALT", "3")); WARM = int(E("FILM_ISIN", "60")); OUT = E("FILM_CIKTI", sahne.ROOT + "/deneme").replace("\\", "/"); os.makedirs(OUT, exist_ok=True)
LOG = open(OUT + "/cekim.txt", "a", encoding="utf-8"); T0 = time.time(); LIMIT = float(E("FILM_SURE", "100")); WAIT = float(E("FILM_BEKLE", "45")); STATE = dict(handle=None)
QUALITY = ("sg.ViewDistanceQuality 4", "sg.AntiAliasingQuality 4", "sg.ShadowQuality 4", "sg.GlobalIlluminationQuality 4", "sg.ReflectionQuality 4", "sg.PostProcessQuality 4", "sg.TextureQuality 4", "sg.EffectsQuality 4", "sg.FoliageQuality 4", "sg.ShadingQuality 4", "r.ScreenPercentage 100", "r.MotionBlurQuality 4", "r.DepthOfFieldQuality 4", "r.VolumetricFog.GridPixelSize 6", "r.VolumetricFog.GridSizeZ 160", "r.Tonemapper.Quality 5", "r.SkinCache.SceneMemoryLimitInMB 512", "r.Streaming.PoolSize 2000", "r.TSR.History.ScreenPercentage 100", "r.Lumen.Reflections.DownsampleFactor 1", "t.MaxFPS 0", "r.VSync 0", "DisableAllScreenMessages") + tuple(q for q in E("FILM_EK", "").split(";") if q)          # FILM_EK: çekime özel ek ayarlar


def note(*words): LOG.write("%6.1f  %s\n" % (time.time() - T0, " ".join(str(w) for w in words))); LOG.flush()


sahne.Stage.note = staticmethod(note)


def workers():
    text = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ShaderCompileWorker.exe", "/NH"], capture_output=True, text=True, creationflags=0x08000000).stdout; return text.count("ShaderCompileWorker")


def find():
    for mode in unreal.ObjectIterator(unreal.ArenaFilmMode):
        if not mode.get_name().startswith("Default__") and mode.get_world() and mode.get_editor_property("lens"): return mode.get_world(), mode
    return None, None


def direct():
    """Her yield motorun bir adımıdır."""
    for _ in range(4): yield
    world, mode = find()
    while not world: yield; world, mode = find()
    stage = sahne.Stage(world, mode); table = plan.table(); table["deneme"] = (0, 240, "dene", None); table["m_kesif"] = (0, 240, "meydan", None); now = None
    for q in QUALITY: stage.run(q)
    for name in SHOTS:
        begin, count, where, line = table[name]
        if where != now:
            stage.temp = None; sahneler.PLACES[where](stage); now = where; note("SAHNE", where)
            for _ in range(24): yield
            quiet = 0; patience = time.time()
            while quiet < 3 and time.time() - patience < WAIT:                              # malzeme ve benzetim derlemesi bitsin
                quiet = 0 if workers() else quiet + 1; pause = time.time()
                while time.time() - pause < .6: yield
            note("DERLEME BITTI", round(time.time() - patience, 1))
        stage.clean(); stage.expose(); shot = sahneler.SHOTS[name](stage, count / plan.FPS); mode.cut(); shot(0., first=True); began = time.time()
        for w in range(WARM): stage.t += 1 / (plan.FPS * SUB); stage.flick(stage.t); shot(min(0., (w - WARM) / (plan.FPS * SUB)), first=False); yield
        folder = "%s/%s" % (OUT, name); os.makedirs(folder, exist_ok=True); wanted = ONLY or range(count); last = -1
        for k in wanted:
            if k >= count: continue
            hold = SUB if k == last + 1 else (18 if ONLY else SUB)                          # atlanan karelerde görüntü otursun
            for u in range(hold): stage.t += 1 / (plan.FPS * SUB); stage.flick(stage.t); at = (k + (min(u, SUB - 1) - SUB + 1) / SUB) / plan.FPS if hold == SUB else k / plan.FPS; shot(max(0., at), first=False); (u == hold - 1) and mode.snap("%s/%04d.%s" % (folder, k, E("FILM_UZANTI", "png"))); yield
            last = k
        yield; yield; note("CEKIM", name, len(list(wanted)), "kare", round(time.time() - began, 1), "sn")
    note("BITTI")


def begin():
    play = direct()

    def close(): unreal.unregister_slate_post_tick_callback(STATE["handle"]); STATE["handle"] = None; world, _ = find(); unreal.SystemLibrary.execute_console_command(world, "quit")

    def tick(delta):
        if STATE["handle"] is None: return
        try:
            if time.time() - T0 > LIMIT: note("SURE DOLDU"); return close()
            next(play)
        except StopIteration: close()
        except Exception: note("HATA", traceback.format_exc()); close()
    STATE["handle"] = unreal.register_slate_post_tick_callback(tick)


begin()
