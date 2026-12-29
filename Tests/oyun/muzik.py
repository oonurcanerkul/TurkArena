"""Menü müziği: menüde çalar, kahraman konuşurken kısılır, ayarda kapanır ve açılır, dövüşte susar, menüye dönünce yeniden girer.
mac_ses.ps1 -Betik muzik.py; kayıt Saved/Deneme/mac.wav, anlar sonuc.txt içinde."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

MORE = 1          # menü 0. satırda (kahraman) açılır, bir yukarısı üst çubuk


def scenario():
    while world()[0] is None:
        yield .5
    where, mode = world(); yield 6.0
    mixer = unreal.AudioMixerLibrary; mixer.start_recording_output(where, 90.0); begin = time.time(); mark = lambda what: note("AN %.1f %s" % (time.time() - begin, what))
    song = [one for one in unreal.ObjectIterator(unreal.AudioComponent) if one.get_world() == where and one.get_name() == "Music"]; state = lambda: note("DURUM", [one.is_playing() for one in song])
    mark("menu"); state(); yield 8.0
    yield from tap("D"); yield 3.5; mark("ayarlar")          # kahraman değişir, selam verir
    for key in ("W",) * MORE + ("D", "Enter"): yield from tap(key); yield .25          # üst çubuk: Ayarlar
    yield 1.0; shot("ayarlar"); yield 1.0
    for key in ("Down",) * 3: yield from tap(key); yield .2          # Müzik satırı
    mark("muzik kis")
    for _ in range(10): yield from tap("Left"); yield .12
    yield .6; mark("muzik kapali"); state(); yield 3.0; shot("muzik_kapali"); yield .5
    for _ in range(8): yield from tap("Right"); yield .12          # varsayılan basamağa döner
    mark("muzik acik"); state(); yield 4.0
    yield from tap("Escape"); yield .5
    mark("dovuse basla"); yield from tap("Enter"); yield 3.0; yield from tap("Enter"); yield 5.0; mark("dovus"); state(); yield 4.0
    yield from tap("P"); yield .8; yield from tap("Up"); yield .3; yield from tap("Enter");          # çay molasının son satırı: Ana menü
    yield .5; mark("menuye donus"); state(); yield 7.0; shot("menu_sonra"); yield .5
    mark("son"); mixer.stop_recording_output(where, unreal.AudioRecordingExportType.WAV_FILE, "mac", ""); yield 2.0
    note("BITTI")


start(scenario, 110.0)