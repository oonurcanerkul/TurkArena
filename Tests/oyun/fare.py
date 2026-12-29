"""Dövüşte fareyi dener: görüş döner mi, kahraman baktığı yöne yürür mü, vurunca rakibine döner mi. dene.ps1 -Betik fare.py ile çalışır.
Fare elle oynatılmaz; "TA.Dene fare <sağa> <yukarı>" aynı kapıdan derece verir."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *


def scenario():
    while world()[0] is None:
        yield .5
    yield 6.0
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < 40:
        quiet = quiet + 1 if workers() == 0 else 0; yield .7
    for step in tap("Enter"): yield step
    yield 2.6
    for step in tap("Enter"): yield step
    yield 2.4; run("TA.Dene kukla 1"); run("Input.+key W"); yield .5; run("Input.-key W"); yield .6
    for step in shot("rakibe bakiyor"): yield step
    for _ in range(12):
        run("TA.Dene fare 5 0"); yield .02
    yield .25
    for step in shot("60 derece saga"): yield step
    run("Input.+key W"); yield .45
    for step in shot("60 derece, W ile yuruyor"): yield step
    run("Input.-key W"); yield .3
    for _ in range(18):
        run("TA.Dene fare 5 1"); yield .02
    yield .3
    for step in shot("150 derece, yukari"): yield step
    for step in tap("J"): yield step
    yield .7
    for step in shot("vurunca rakibine dondu"): yield step
    for _ in range(10):
        run("TA.Dene fare -6 -3"); yield .02
    yield .3
    for step in shot("60 derece sola, asagi"): yield step
    run("TA.Dene kukla 0"); run("TA.Dene guc"); del frames[:]
    for turn in range(60):
        run("TA.Dene fare 4 0"); yield .05
    rate("fareyle donerken dovus")
    for step in shot("dovus"): yield step
    for step in tap("P"): yield step
    yield .3
    for step in tap("S"): yield step
    for step in tap("S"): yield step
    for step in tap("Enter"): yield step
    yield .3
    for step in shot("duraklat"): yield step
    note("BITTI")


start(scenario, 100.0)
