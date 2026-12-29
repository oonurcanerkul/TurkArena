"""Bir maçın bütün sesini kaydeder: menüde seçim, giriş, tur başı, vuruşlar, yere seriliş. mac_ses.ps1 başlatır."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 8.0
    mixer = unreal.AudioMixerLibrary; mixer.start_recording_output(where, 75.0); begin = time.time(); mark = lambda what: note("AN %.1f %s" % (time.time() - begin, what))
    for hero in ("Hoca", "Battal"):
        mark("secim " + hero); yield from tap("D"); yield 3.2
    mark("dovuse basla"); yield from tap("Enter"); yield 1.2; yield from tap("Enter"); yield 5.0
    mark("dovus"); run("Input.+key W"); yield 1.2; run("Input.-key W")
    for turn in range(4):
        for key, wait in (("J", .30), ("J", .28), ("J", .5), ("K", .9), ("U", .8), ("L", .3), ("K", .9)):
            yield from tap(key); yield wait
    mark("rakip az canli"); run("TA.Dene can 1 4"); yield .4
    for turn in range(5):
        for key, wait in (("J", .30), ("J", .4), ("K", .9)):
            yield from tap(key); yield wait
    yield 3.0; mark("son"); mixer.stop_recording_output(where, unreal.AudioRecordingExportType.WAV_FILE, "mac", ""); yield 2.0
    note("BITTI")


start(scenario, 100.0)
