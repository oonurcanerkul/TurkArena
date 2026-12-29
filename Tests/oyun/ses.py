"""Sesin tuşa göre gecikmesi: her sesi iki kez çalar, oyunun ses çıkışını kaydeder. ses.ps1 başlatır ve kaydı ölçer.
İlk çalış diskten yüklemeyi, ikinci çalış hazır sesi gösterir."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

NAMES = ["Hit", "HitHeavy", "Ko", "Crash", "Savur", "Kazan", "Kalkan", "CrowdCheer"]


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    mixer = unreal.AudioMixerLibrary
    for one in unreal.ObjectIterator(unreal.AudioComponent):        # ortam sesi ölçümü örtmesin
        if one.get_world() == where: one.stop()
    yield 1.0
    mixer.start_recording_output(where, 40.0); begin = time.time(); yield 1.0
    for turn in (1, 2):
        for name in NAMES:
            before = time.time(); sound = unreal.load_asset("/Game/Arena/Sounds/" + name); loaded = time.time()
            unreal.GameplayStatics.play_sound2d(where, sound, 1.0, 1.0)
            note("CAL", turn, name, "%.4f" % (before - begin), "%.4f" % (loaded - before)); yield 1.1
    mixer.stop_recording_output(where, unreal.AudioRecordingExportType.WAV_FILE, "ses", ""); yield 2.0
    note("BITTI")


start(scenario, 90.0)
