"""Nasreddin Hoca'nın hareketlerinin anahtar pozları (Docs/HOCA.md). Süreler ve vuruş anları dövüş çekirdeğinden (Combat/ArenaCombat.cpp) gelir.
Durağan hali: sağ el bastonun sapında, sol el kuşağın üstünde. Kanallar moves.act içinde açıklanır; burada yalnız oyunculuk kararları vardır.
<Blender>/5.3/python/bin/python.exe Art/moves.py -- Art/ara_hoca hoca Art/ara"""
import json
import math
import os
import numpy as np
import moves
from moves import act, aim, euler, frame, gait, inv, mul, pole_of, rot, slerp, turn, unit

moves.ELBOW = (.88, -.36, -.52); moves.NECK = 3.4                                          # göbekli gövde: dirsek dışarıda; bastonun boynu eksenden kaçık
SIDES_ = ("_l", "_r")
SHAFT, TOP = 89., -14.6                                                                  # bastonun ucu ve sapın tepesi, dövüş tutuşuna göre (Art/hoca_props.py)
SEAT = 16.                                                                               # Win'de kazan köke göre bu kadar geride durur (modeli öyle kurulur, hoca_props.py)


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def plant(hand, tip, grip=TOP, lift=0.):
    """Ucu yere basan baston: elin yeri ve ucun yönü (az, el). lift: uç yerden bu kadar kalkar."""
    dx, dy = tip[0] - hand[0], tip[1] - hand[1]; long = SHAFT - grip; z = math.sqrt(long * long - dx * dx - dy * dy); return (hand[0], hand[1], z + lift), (math.degrees(math.atan2(dx, dy)), -math.degrees(math.asin(z / long)))


def grasp(spot, fingers, palm):
    """Sol avucun ortası spot'ta duracak biçimde bileğin yeri + yönler."""
    f = unit(fingers); p = np.asarray(palm, float); p = unit(p - f * np.dot(p, f)); w = np.asarray(spot, float) - 7. * f - 2.9 * p; return tuple(w) + tuple(f) + tuple(p)


S0, D0 = plant((-29, 23), (-31, 31))
SASH = (21., 21.5, 104., -.88, .44, -.14, -.44, -.89, -.08)                              # kuşağın üstünde duran sol el
CHIN, BEARD = (-.84, -.10, .52), (-.16, -.96, -.20)                                      # sakalı kavrayan elin yönü
beard = lambda z: grasp((.5, 17.6 + (140 - z) * .10, z), CHIN, BEARD)
KAVUK = (15.3, 5.2, 181.6, -.85, .15, .42, -.45, -.10, -.89)                              # kavuğu tepesinden tutan el
MOUTH = np.array([0., 13.2, 150.4]); U = unit((0, -.50, .866)); _f = unit((-.97, .12, .21)); _f = unit(_f - U * np.dot(_f, U)); _p = np.cross(U, _f)
BLOW = tuple(MOUTH - 8.2 * _f - 2.6 * _p - 9. * U) + tuple(_f) + tuple(_p)                # düdüğün ağızlığı dudakta
POT = (35.3, 31., 115., 0., 1., 0., -1., 0., 0.)                                          # kazanın sol kulpu (hoca_props.SHIELD ile aynı)
REST = dict(yaw=(8, 10), lean=(0, 2), right=S0, staff=D0, left=-10.5, keep=0., free=SASH, on_belly=1., curl=.26, grip=TOP, top=1., thumb=(.90, .42, .05), palm=(.05, -.30, -.95))
FOOT = (0, 0, 0, 0, 0)
play = lambda b, base, dur, keys, fps=60: act(b, base, dur, keys, fps=fps, rest=REST)


# ---------- vuruşlar
def light1(b, base):
    """Bastonun ucu yerden kalkar, sağdan sola çarpar; sol el kuşaktan ayrılmaz."""
    return play(b, base, .46, dict(
        yaw=[(0, (8, 10)), (.075, (20, 46)), (.13, (10, 16)), (.17, (-4, -16)), (.24, (-10, -34)), (.34, (-11, -36)), (.46, (-6, -24))], lean=[(0, (0, 2)), (.075, (0, 0)), (.16, (4, 10)), (.26, (5, 12)), (.46, (2, 7))], roll=[(0, (0, 0)), (.08, (0, -4)), (.18, (0, 5)), (.46, (0, 1))],
        hip=[(0, (0, 0, 0)), (.075, (-3, -4, -4)), (.16, (1, 8, -6)), (.27, (2, 10, -6)), (.46, (1, 6, -3))], look=[(0, (0, 0, 0)), (.08, (5, 0, 0)), (.2, (-4, 4, 0)), (.46, (0, 0, 0))],
        right=[(0, S0), (.045, (-34, 14, 110)), (.085, (-39, 1, 122)), (.12, (-31, 27, 124)), (.155, (-13, 46, 122)), (.19, (5, 47, 119)), (.24, (15, 36, 117)), (.34, (17, 32, 115)), (.46, (16, 31, 112))],
        staff=[(0, D0), (.04, (-66, -34)), (.085, (-124, 18)), (.115, (-88, 9)), (.14, (-34, 3)), (.165, (4, 1)), (.195, (54, 2)), (.24, (94, 6)), (.34, (107, 10)), (.46, (102, 11))],
        top=[(0, 1), (.03, .4), (.05, 0)], grip=[(0, TOP), (.05, 0)],
        foot_l=[(0, FOOT), (.05, (0, 2, 3, 0, 0)), (.14, (1, 12, 0, 0, 0)), (.32, (1, 12, 0, 0, 0)), (.46, (1, 9, 0, 0, 0))], foot_r=[(0, FOOT), (.09, (0, 0, 0, -6, 8)), (.18, (1, 3, 0, -26, 30)), (.32, (1, 4, 0, -28, 32)), (.46, (0, 3, 0, -18, 18))]))


def light2(b, base):
    return play(b, base, .45, dict(
        yaw=[(0, (-6, -26)), (.065, (-14, -50)), (.12, (4, -4)), (.155, (18, 24)), (.23, (30, 54)), (.33, (30, 56)), (.45, (18, 32))], lean=[(0, (3, 8)), (.06, (2, 7)), (.15, (4, 11)), (.24, (3, 8)), (.45, (0, 3))], roll=[(0, (0, 0)), (.06, (0, 5)), (.17, (0, -4)), (.45, (0, 0))],
        hip=[(0, (1, 6, -4)), (.06, (4, 3, -7)), (.15, (0, 11, -7)), (.25, (-3, 9, -5)), (.45, (0, 4, -2))], look=[(0, (0, 0, 0)), (.06, (-5, 0, 0)), (.2, (6, 3, 0)), (.45, (0, 0, 0))],
        right=[(0, (17, 32, 113)), (.065, (21, 26, 122)), (.095, (17, 41, 123)), (.125, (3, 50, 122)), (.155, (-14, 47, 120)), (.195, (-32, 31, 118)), (.27, (-41, 10, 115)), (.45, (-36, 13, 108))],
        staff=[(0, (103, 11)), (.065, (140, 16)), (.095, (106, 6)), (.125, (40, 2)), (.15, (-8, 0)), (.185, (-60, 3)), (.25, (-106, 10)), (.33, (-108, 10)), (.45, (-84, -4))], top=[(0, 0)], grip=[(0, 0.)],
        foot_l=[(0, (1, 9, 0, 0, 0)), (.24, (1, 9, 0, 0, 0)), (.45, (1, 5, 0, 0, 0))], foot_r=[(0, (0, 3, 0, -18, 18)), (.05, (0, 4, 3, -14, 14)), (.14, (-3, 14, 0, 0, 0)), (.3, (-3, 14, 0, 0, 5)), (.45, (-1, 7, 0, 0, 3))]))


def light3(b, base):
    """Bastonu avucunda çevirir, kıvrık sapla göbeğe dürter."""
    return play(b, base, .72, dict(
        yaw=[(0, (18, 30)), (.10, (36, 58)), (.175, (38, 62)), (.225, (12, 4)), (.25, (2, -18)), (.30, (-2, -28)), (.39, (-2, -28)), (.56, (6, 0)), (.72, (8, 10))], lean=[(0, (1, 4)), (.15, (-2, -3)), (.24, (7, 15)), (.30, (9, 19)), (.40, (8, 17)), (.58, (0, 4)), (.72, (0, 2))], roll=[(0, (0, 0)), (.15, (0, -5)), (.27, (0, 3)), (.72, (0, 0))],
        hip=[(0, (0, 4, -2)), (.15, (-5, -5, -8)), (.24, (0, 13, -9)), (.31, (1, 18, -11)), (.40, (1, 17, -10)), (.72, (0, 0, 0))], look=[(0, (0, 0, 0)), (.15, (4, 2, 0)), (.28, (0, 6, 0)), (.72, (0, 0, 0))],
        right=[(0, (-36, 13, 108)), (.08, (-40, 10, 110)), (.175, (-37, -10, 110)), (.21, (-27, 20, 113)), (.24, (-9, 50, 117)), (.285, (-4, 57, 118)), (.39, (-5, 54, 117)), (.52, (-22, 34, 110)), (.72, (-30, 24, 99))],
        staff=[(0, (-84, -4)), (.06, (-58, 0)), (.13, (-12, 1)), (.175, (0, 1)), (.24, (0, 2)), (.39, (0, 3)), (.52, (-6, 44)), (.64, (-10, 80)), (.72, (-10, 85))], spin=[(0, 0.), (.03, -8.), (.155, -180.)], grip=[(0, 0.), (.04, 4.), (.15, 52.), (.42, 52.), (.72, -8.)], top=[(0, 0)],
        foot_l=[(0, (1, 5, 0, 0, 0)), (.14, (1, 5, 0, 0, 0)), (.19, (1, 12, 5, 0, 0)), (.25, (1, 21, 0, 0, 0)), (.44, (1, 21, 0, 0, 0)), (.56, (0, 8, 4, 0, 0)), (.68, FOOT)], foot_r=[(0, (-1, 7, 0, 0, 3)), (.14, (0, 2, 0, 0, 0)), (.26, (1, 4, 0, -22, 30)), (.42, (1, 4, 0, -22, 30)), (.70, FOOT)]))


def heavy(b, base):
    """İki eliyle tepeden indirir; bastonun ucu kavuğun üstünden dolanır."""
    return play(b, base, 1.03, dict(
        yaw=[(0, (8, 10)), (.2, (12, 20)), (.38, (6, 10)), (.5, (0, -2)), (.62, (0, -4)), (.78, (2, 0)), (1.03, (8, 10))], lean=[(0, (0, 2)), (.16, (1, 5)), (.38, (-6, -15)), (.46, (2, 2)), (.53, (12, 28)), (.61, (15, 34)), (.78, (11, 26)), (1.03, (0, 2))],
        hip=[(0, (0, 0, 0)), (.16, (0, -3, -6)), (.38, (0, -8, 2)), (.46, (0, 6, 0)), (.54, (0, 18, -14)), (.62, (0, 21, -18)), (.78, (0, 19, -15)), (1.03, (0, 0, 0))], look=[(0, (0, 0, 0)), (.38, (0, -3, 0)), (.6, (0, 10, 0)), (.8, (0, 5, 0)), (1.03, (0, 0, 0))],
        right=[(0, S0), (.12, (-26, 27, 111)), (.23, (-10, 36, 146)), (.34, (-5, 26, 175)), (.41, (-4, 21, 178)), (.46, (-4, 42, 174)), (.50, (-4, 58, 148)), (.54, (-4, 65, 114)), (.60, (-4, 63, 94)), (.74, (-4, 60, 96)), (.86, (-14, 44, 94)), (1.03, S0)],
        staff=[(0, D0), (.08, (-10, -56)), (.15, (0, 24)), (.23, (0, 84)), (.34, (0, 130)), (.41, (0, 141)), (.46, (0, 108)), (.50, (0, 52)), (.54, (0, 4)), (.57, (0, -16)), (.62, (0, -26)), (.74, (0, -23)), (.86, (-4, -44)), (1.03, D0)],
        top=[(0, 1), (.06, .35), (.10, 0), (.84, 0), (1.0, 1)], grip=[(0, TOP), (.10, 0.), (.84, 0.), (1.0, TOP)], keep=[(0, 0), (.09, .15), (.17, 1), (.78, 1), (.90, 0)], free=[(0, SASH), (.10, (4, 34, 116, -.7, .7, 0, -.4, -.4, -.8)), (.86, (6, 40, 100, -.7, .6, -.2, -.4, -.6, -.6)), (1.03, SASH)], on_belly=[(0, 1), (.08, 0), (.88, 0), (1.02, 1)],
        foot_l=[(0, FOOT), (.22, FOOT), (.36, (0, 5, 12, 0, -6)), (.49, (1, 21, 0, 0, 0)), (.80, (1, 21, 0, 0, 0)), (.92, (0, 8, 4, 0, 0)), (1.03, FOOT)], foot_r=[(0, FOOT), (.42, FOOT), (.54, (0, 3, 0, -12, 28)), (.78, (0, 3, 0, -12, 26)), (1.03, FOOT)]))


# ---------- beceriler
HANDLE = (-34., 37., 113.)                                                               # sağ el öteki kulpta, baston dik


def pot(b, base):
    """Kazan doğurdu: kazanı iki kulpundan tutup siper eder; .46'da ağır gelip yana sarkar (kural siperi iniş ortasında açar), sonunda sol eliyle omzunun üstünden arkaya savurur (FighterLook.Tossed)."""
    ready = (31, 28, 108, -.2, .95, .1, -.95, -.2, -.1); swing, toss, low = (40, 22, 140, .30, .72, .62, -.55, -.35, .75), (38, 4, 152, .62, .20, .75, -.20, -.80, .56), (38, 25, 97, .15, .87, -.42, -.95, .20, -.10)
    return play(b, base, .84, dict(
        yaw=[(0, (4, 6)), (.06, (0, 0)), (.46, (0, 0)), (.57, (4, 10)), (.75, (-4, -14)), (.84, (-6, -26))], lean=[(0, (2, 6)), (.06, (5, 13)), (.28, (5, 12)), (.46, (6, 15)), (.57, (8, 22)), (.75, (0, 0)), (.84, (-3, -9))], hip=[(0, (0, -1, -3)), (.06, (0, -4, -9)), (.46, (0, -4, -10)), (.57, (0, -2, -7)), (.84, (0, -2, -1))], look=[(0, (0, 2, 0)), (.08, (0, 3, 0)), (.3, (-4, 1, 3)), (.42, (3, 2, 0)), (.57, (6, 9, 0)), (.84, (0, 0, 0))],
        right=[(0, (-31, 30, 108)), (.045, HANDLE), (.46, HANDLE), (.57, (-34, 27, 101)), (.75, (-33, 25, 104)), (.84, (-33, 20, 102))], staff=[(0, (-10, 40)), (.045, (-10, 80)), (.46, (-10, 80)), (.57, (-22, 45)), (.75, (-26, 20)), (.84, (-26, -20))], top=[(0, 0)], grip=[(0, 0.)],
        free=[(0, ready), (.045, POT), (.46, POT), (.57, low), (.75, swing), (.84, toss)], on_belly=[(0, 0)], curl=[(0, .9)],
        foot_l=[(0, FOOT), (.06, (1, 5, 0, 0, 0)), (.48, (1, 5, 0, 0, 0)), (.84, (1, 3, 0, 0, 0))], foot_r=[(0, FOOT), (.06, (-1, -4, 0, 0, 6)), (.48, (-1, -4, 0, 0, 6)), (.84, (0, -2, 0, 0, 0))]))


def counter(b, base):
    """Vuruş kazana çarpınca kazanı ileri iter; küçük kazan içinden fırlar (ArenaGameMode), sonra kazanı arkaya savurur."""
    swing, toss = (40, 24, 140, .30, .72, .62, -.55, -.35, .75), (38, 4, 152, .62, .20, .75, -.20, -.80, .56); far = lambda q, k: tuple(np.array(q, float) + np.array([0, k, 2] + [0] * (len(q) - 3)))
    return play(b, base, .6, dict(
        yaw=[(0, (0, 0)), (.40, (0, 0)), (.52, (-4, -14)), (.6, (-6, -26))], lean=[(0, (2, 6)), (.04, (1, 3)), (.12, (9, 20)), (.24, (8, 17)), (.40, (6, 15)), (.52, (0, 0)), (.6, (-3, -9))], hip=[(0, (0, -5, -9)), (.04, (0, -7, -9)), (.13, (0, 9, -10)), (.26, (0, 8, -9)), (.6, (0, 1, -2))], look=[(0, (0, 2, 0)), (.14, (0, 6, 0)), (.3, (0, -4, 5)), (.6, (0, 0, 2))],
        right=[(0, HANDLE), (.04, far(HANDLE, -3)), (.12, far(HANDLE, 15)), (.26, far(HANDLE, 12)), (.40, far(HANDLE, 4)), (.52, (-33, 28, 104)), (.6, (-33, 22, 102))], staff=[(0, (-10, 80)), (.40, (-10, 80)), (.52, (-26, 20)), (.6, (-26, -20))], top=[(0, 0)], grip=[(0, 0.)], free=[(0, POT), (.04, far(POT, -3)), (.12, far(POT, 15)), (.26, far(POT, 12)), (.40, far(POT, 4)), (.52, swing), (.6, toss)], on_belly=[(0, 0)], curl=[(0, .9)],
        foot_l=[(0, (1, 5, 0, 0, 0)), (.05, (1, 8, 5, 0, 0)), (.12, (1, 17, 0, 0, 0)), (.6, (1, 14, 0, 0, 0))], foot_r=[(0, (-1, -4, 0, 0, 6)), (.14, (0, 0, 0, -10, 24)), (.6, (0, 0, 0, -8, 14))]))


def whistle(b, base):
    """Kuşağından düdüğü çeker, ağzına götürüp öttürür."""
    grab = (15, 25.5, 106, -.84, .50, .10, -.45, -.86, -.1)
    return play(b, base, .62, dict(
        yaw=[(0, (8, 10)), (.2, (4, 2)), (.62, (8, 10))], lean=[(0, (0, 2)), (.12, (-1, -2)), (.27, (-3, -8)), (.31, (1, 6)), (.46, (1, 5)), (.62, (0, 2))], hip=[(0, (0, 0, 0)), (.26, (0, -3, 1)), (.32, (0, 2, -3)), (.62, (0, 0, 0))], look=[(0, (0, 0, 0)), (.08, (0, 6, 0)), (.26, (0, -7, 0)), (.32, (0, 1, 0)), (.62, (0, 0, 0))],
        free=[(0, SASH), (.06, grab), (.13, (18, 31, 128, -.8, .3, .5, -.3, -.9, .1)), (.20, BLOW), (.50, BLOW), (.56, (20, 30, 126, -.8, .4, .3, -.4, -.9, 0)), (.62, SASH)], on_belly=[(0, 1), (.07, 1), (.15, 0), (.53, 0), (.61, 1)], on_head=[(0, 0), (.09, 0), (.18, 1), (.50, 1), (.57, 0)], curl=[(0, .26), (.05, .8), (.52, .8), (.62, .26)], shrug=[(0, 0.), (.27, 9.), (.33, 2.), (.62, 0.)]))


LEAN_ON = plant((-31, 43), (-36, 53)); STEP = plant((-31, 36), (-34, 46), lift=6)          # eğilirken bastona dayanır
LOW = (13, 57, 55, -.15, .17, -.97, -.98, 0, .15); TIPPED = (12, 59, 51, -.93, .10, .35, .35, .10, .93)       # kepçe önde düz; sonra avuç yukarı dönüp maya dökülür


def leaven(b, base):
    """Göle maya: bastona dayanıp eğilir, kepçedeki mayayı yere çalar. Üç dalga 0,50'den sonra yayılır."""
    return play(b, base, 1.05, dict(
        yaw=[(0, (8, 10)), (.2, (10, 22)), (.46, (12, 30)), (.66, (12, 28)), (1.05, (8, 10))], lean=[(0, (0, 2)), (.2, (5, 12)), (.46, (20, 45)), (.66, (20, 44)), (.82, (10, 24)), (1.05, (0, 2))], hip=[(0, (0, 0, 0)), (.2, (0, -3, -7)), (.46, (3, -9, -23)), (.66, (3, -9, -23)), (.84, (1, -3, -9)), (1.05, (0, 0, 0))], look=[(0, (0, 0, 0)), (.3, (0, 16, 0)), (.5, (0, 30, 0)), (.68, (0, 14, 0)), (.86, (0, -2, 3)), (1.05, (0, 0, 0))],
        right=[(0, S0), (.12, STEP[0]), (.24, LEAN_ON[0]), (.78, LEAN_ON[0]), (.9, STEP[0]), (1.05, S0)], staff=[(0, D0), (.12, STEP[1]), (.24, LEAN_ON[1]), (.78, LEAN_ON[1]), (.9, STEP[1]), (1.05, D0)],
        free=[(0, SASH), (.14, (27, 36, 110, -.2, .7, -.6, -.95, -.2, .1)), (.32, (19, 50, 84, -.15, .4, -.9, -.98, 0, .15)), (.46, LOW), (.49, LOW), (.58, TIPPED), (.70, TIPPED), (.86, (25, 42, 94, -.5, .6, -.5, -.7, -.3, .5)), (1.05, SASH)], on_belly=[(0, 1), (.12, 0), (.88, 0), (1.03, 1)], curl=[(0, .5), (.05, .95), (.92, .95), (1.05, .26)],
        foot_l=[(0, FOOT), (.1, (0, 4, 4, 0, 0)), (.24, (1, 14, 0, 0, 0)), (.80, (1, 14, 0, 0, 0)), (.92, (0, 6, 4, 0, 0)), (1.05, FOOT)], foot_r=[(0, FOOT), (.3, (0, 0, 0, 0, 14)), (.75, (0, 0, 0, 0, 14)), (1.0, FOOT)]), fps=30)


# ---------- savunma ve sarsılma
def block(b, base):
    n = 9; keys = dict(yaw=[(0, (16, 18))], lean=[], hip=[], right=[], staff=[(0, (80, 31))], look=[(0, (0, 5, 0))], left=[(0, 57.)], keep=[(0, 1)], top=[(0, 0)], grip=[(0, 0.)], on_belly=[(0, 0)], foot_l=[(0, (1, 4, 0, 0, 0))], foot_r=[(0, (-2, -3, 0, 0, 8))])
    for i in range(n): t = 1.6 * i / (n - 1); s = math.sin(2 * math.pi * i / (n - 1)); keys["lean"].append((t, (4, 11 + .7 * s))); keys["hip"].append((t, (0, -3, -8 - .5 * s))); keys["right"].append((t, (-26, 37, 109 + .7 * s)))
    return play(b, base, 1.6, keys, fps=30)


def dodge(b, base):
    """Eğilip kayar, kavuğunu tutar."""
    s, d = plant((-36, 14), (-44, -6)); low = (s[0], s[1], s[2] - 24)
    return play(b, base, .36, dict(
        yaw=[(0, (8, 10)), (.07, (16, 24)), (.24, (15, 22)), (.36, (9, 12))], lean=[(0, (0, 2)), (.07, (10, 27)), (.22, (11, 30)), (.36, (1, 6))], roll=[(0, (0, 0)), (.08, (3, 9)), (.24, (3, 8)), (.36, (0, 0))], hip=[(0, (0, 0, 0)), (.07, (0, -3, -25)), (.2, (0, -2, -30)), (.29, (0, -1, -16)), (.36, (0, 0, -5))], look=[(0, (0, 0, 0)), (.1, (0, 2, -4)), (.36, (0, 0, 0))],
        right=[(0, S0), (.08, low), (.24, low), (.36, S0)], staff=[(0, D0), (.08, (-34, -52)), (.24, (-34, -50)), (.36, D0)], free=[(0, SASH), (.045, (27, 24, 150, -.6, .3, .7, -.5, -.6, -.6)), (.09, KAVUK), (.26, KAVUK), (.32, (26, 26, 140, -.7, .3, .4, -.5, -.8, -.2)), (.36, SASH)], on_belly=[(0, 1), (.03, 0), (.32, 0), (.36, 1)], on_head=[(0, 0), (.02, 0), (.07, 1), (.27, 1), (.32, 0)],
        foot_l=[(0, FOOT), (.08, (6, 12, 0, 0, 0)), (.24, (6, 12, 0, 0, 0)), (.36, (1, 3, 0, 0, 0))], foot_r=[(0, FOOT), (.08, (-7, -14, 0, 0, 34)), (.24, (-7, -14, 0, 0, 36)), (.36, (-1, -3, 0, 0, 8))]))


def hit(b, base):
    s, d = plant((-33, 10), (-38, 30), lift=9); s2, d2 = plant((-31, 14), (-36, 26))
    return play(b, base, .45, dict(
        yaw=[(0, (8, 10)), (.05, (16, 38)), (.14, (14, 30)), (.3, (8, 8)), (.45, (8, 10))], lean=[(0, (0, 2)), (.05, (-8, -24)), (.13, (-6, -16)), (.26, (5, 14)), (.45, (0, 3))], roll=[(0, (0, 0)), (.06, (0, -8)), (.2, (0, 4)), (.45, (0, 0))], look=[(0, (0, 0, 0)), (.05, (22, -20, -10)), (.13, (12, 4, -4)), (.28, (0, 9, 0)), (.45, (0, 0, 0))],
        hip=[(0, (0, 0, 0)), (.07, (-1, -9, -4)), (.2, (0, -12, -8)), (.45, (0, 0, 0))], right=[(0, S0), (.06, s), (.17, s2), (.32, s2), (.45, S0)], staff=[(0, D0), (.06, (-20, -58)), (.17, d2), (.32, d2), (.45, D0)],
        free=[(0, SASH), (.06, (33, 27, 122, -.2, .8, .6, -.6, -.3, .5)), (.2, (15, 28, 106, -.9, .3, 0, -.3, -.95, 0)), (.32, SASH)], on_belly=[(0, 1), (.04, .2), (.18, 1)], curl=[(0, .15), (.3, .26)], foot_r=[(0, FOOT), (.05, (-1, -4, 6, 0, 8)), (.14, (-2, -15, 0, 0, 12)), (.3, (-2, -14, 0, 0, 8)), (.45, FOOT)], foot_l=[(0, FOOT), (.18, FOOT), (.24, (0, -4, 4, 0, 0)), (.32, (0, -6, 0, 0, 0)), (.45, FOOT)]))


def over_hand(spot): return grasp(np.asarray(spot, float) + [1.5, 1., 4.2], (-.55, .74, -.40), (0, -.38, -.92))   # sağ elin üstüne kapanan sol el


def stun(b, base):
    """İki eliyle bastona yığılır, başı döner."""
    n = 13; keys = dict(yaw=[], lean=[], roll=[], hip=[], right=[], staff=[], look=[], free=[], on_belly=[(0, 0)], curl=[(0, .75)], thumb=[(0, (1, .1, 0))], palm=[(0, (0, -.3, -.95))], foot_l=[(0, (3, 2, 0, 0, 0))], foot_r=[(0, (-4, 6, 0, 0, 0))])
    for i in range(n):
        t = 1.2 * i / (n - 1); a = 2 * math.pi * i / (n - 1); s, c = math.sin(a), math.cos(a); spot, way = plant((-3 + 2.5 * s, 38 + 1.5 * c), (-4, 50))
        for k, v in (("yaw", (6 + 5 * s, 4 + 9 * s)), ("lean", (9 + 3 * c, 24 + 6 * c)), ("roll", (3 * s, 9 * s)), ("hip", (4 * s, 2 + 3 * c, -11 - 2 * c)), ("right", spot), ("staff", way), ("look", (16 * s, 22 + 8 * c, 15 * math.sin(a + .7))), ("free", over_hand(spot))): keys[k].append((t, v))
    return play(b, base, 1.2, keys, fps=30)


def ko(b, base):
    """Sırtüstü yere serilir; başı kavuğunun üstünde yastıktaki gibi kalır."""
    fl, fr = base.feet["_l"], base.feet["_r"]; L = lambda x, y, z, yaw, heel: (x - fl[0], y - fl[1], z, yaw, heel); R = lambda x, y, z, yaw, heel: (x - fr[0], y - fr[1], z, yaw, heel)
    return play(b, base, 1.6, dict(
        yaw=[(0, (8, 10)), (.08, (14, 34)), (.35, (10, 16)), (.62, (6, 6)), (.8, (4, 4)), (1.6, (4, 4))], lean=[(0, (0, 2)), (.08, (-9, -28)), (.30, (-20, -30)), (.50, (-44, -40)), (.62, (-64, -50)), (.76, (-88, -84)), (.84, (-86, -79)), (.96, (-90, -87)), (1.6, (-90, -88))], roll=[(0, (0, 0)), (.3, (0, -5)), (.8, (0, 0)), (1.6, (0, 0))],
        hip=[(0, (0, 0, 0)), (.1, (-1, -9, -4)), (.30, (-1, -24, -20)), (.50, (-1, -42, -52)), (.61, (-1, -49, -66)), (.70, (-1, -51, -63.5)), (.80, (-1, -52, -66)), (1.6, (-1, -52, -66))], look=[(0, (0, 0, 0)), (.08, (20, -28, -8)), (.3, (6, -6, 0)), (.62, (0, -30, 0)), (.78, (0, -84, 0)), (.86, (3, -76, 0)), (1.0, (10, -84, 0)), (1.6, (12, -84, 0))],
        right=[(0, S0), (.12, (-32, 16, 116)), (.35, (-48, -10, 104)), (.55, (-60, -40, 72)), (.76, (-60, -78, 16)), (.84, (-60, -80, 6)), (1.6, (-60, -80, 5))], staff=[(0, D0), (.12, (30, 40)), (.35, (-20, 60)), (.6, (-50, 40)), (.76, (-58, 8)), (.84, (-60, 1)), (1.6, (-60, 0))], top=[(0, 1), (.10, 0)], grip=[(0, TOP), (.10, 0.)],
        on_belly=[(0, 1), (.08, 0)], curl=[(0, .26)], free=[(0, SASH), (.15, (38, 34, 138, .4, .6, .7, -.4, .7, -.3)), (.35, (50, 14, 126, .7, .5, .5, -.2, .6, -.7)), (.55, (58, -22, 84, .8, .3, .4, 0, .4, .9)), (.74, (60, -74, 30, .9, .2, .1, 0, 0, 1)), (.84, (60, -84, 8, .95, .2, 0, 0, 0, 1)), (1.6, (60, -84, 7, .95, .2, 0, 0, 0, 1))],
        foot_l=[(0, FOOT), (.14, FOOT), (.4, L(18, 8, 0, -8, -12)), (.62, L(17, 14, 14, -6, -36)), (.78, L(17, 6, 12, -6, -18)), (.9, L(17, -8, 0, -8, 0)), (1.6, L(17, -8, 0, -8, 0))], foot_r=[(0, FOOT), (.12, R(-12, -24, 5, 0, 10)), (.24, R(-14, -26, 0, 0, 0)), (.42, R(-15, -4, 2, 0, -14)), (.62, R(-15, 18, 18, -6, -50)), (.8, R(-15, 20, 6, -10, -62)), (.92, R(-15, 20, 1, -12, -66)), (1.6, R(-15, 20, 1, -12, -66))]), fps=30)


# ---------- sahneler
def stroke(at, long, ups=(142., 128.)):
    """Sakalı baştan sona bir kez sıvazlar: (zaman, elin yeri) dizisi, durağan duruşa göre."""
    away = np.array([4., 6., 0] + [0] * 6); a, c = np.array(beard(ups[0])), np.array(beard(ups[1])); return [(at, tuple(a + away * .5)), (at + long * .14, tuple(a)), (at + long * .72, tuple(c)), (at + long * .84, tuple(c + away))]


def win(b, base):
    """Ters duran kazanına oturur, sakalını sıvazlar, göbeği hoplayarak güler."""
    fl, fr = base.feet["_l"], base.feet["_r"]; L = lambda x, y, z, yaw, heel: (x - fl[0], y - fl[1], z, yaw, heel); R = lambda x, y, z, yaw, heel: (x - fr[0], y - fr[1], z, yaw, heel); T = (-37, 34); top, way = plant((-33, 28), T); side, up = plant((-36, 31), T, 17.); knee = (19, 20, 61, -.30, .92, -.22, -.15, -.25, -.95)
    laugh = [(5.3 + k * .11, (-1.5, -13.2, -33.5 + (.9 if k % 2 else -.3) * math.sin(math.pi * min(1, k / 3.) if k < 3 else math.pi * .5 * max(0, (13 - k) / 10)))) for k in range(14)]
    return play(b, base, 8., dict(
        yaw=[(0, (8, 10)), (.5, (2, 2)), (8, (2, 2))], lean=[(0, (0, 2)), (.3, (4, 12)), (.62, (18, 34)), (.95, (2, 12)), (1.3, (-5, 0)), (2.6, (-4, 2)), (4.6, (-5, 0)), (5.3, (-6, -4)), (6.8, (-6, -3)), (8, (-4, 1))], roll=[(0, (0, 0)), (1.2, (0, 0)), (2.4, (0, -3)), (4.8, (0, 2)), (8, (0, -2))],
        hip=[(0, (0, 0, 0)), (.3, (-1, 13, -5)), (.55, (-1.5, 5, -14)), (.92, (-1.5, -13, -34.5)), (1.05, (-1.5, -13.2, -33.)), (1.2, (-1.5, -13.2, -33.5))] + laugh + [(8, (-1.5, -13.2, -33.5))], look=[(0, (0, 0, 0)), (.6, (0, 14, 0)), (1.2, (0, 0, 0)), (1.8, (-3, 5, 4)), (2.8, (2, 2, 5)), (4.2, (0, 6, 0)), (5.2, (0, -4, 0)), (6.0, (3, -7, 4)), (7, (0, 0, 3)), (8, (0, 2, 4))],
        right=[(0, S0), (.35, top), (.85, top), (1.35, side), (8, side)], staff=[(0, D0), (.35, way), (.85, way), (1.35, up), (8, up)], top=[(0, 1), (.85, 1), (1.3, 0)], flip=[(0, 0.), (.60, 0.), (.62, 1.), (8, 1.)], grip=[(0, TOP), (.85, TOP), (1.35, 17.)],
        free=[(0, SASH), (.9, SASH)] + stroke(1.45, 1.25) + stroke(2.85, 1.35) + [(4.7, knee), (6.7, knee)] + stroke(7.2, 1.5, (141., 134.))[:3], on_belly=[(0, 1), (.95, 1), (1.4, 0)], on_head=[(0, 0), (1.0, 0), (1.42, 1), (4.0, 1), (4.6, 0), (6.75, 0), (7.15, 1)], curl=[(0, .26), (1.3, .45), (4.2, .45), (4.7, .12), (6.7, .12), (7.2, .45)],
        foot_r=[(0, FOOT), (.10, R(-13, -4, 5, 0, 0)), (.26, R(-18, 22, 0, -4, 0)), (8, R(-18, 22, 0, -4, 0))], foot_l=[(0, FOOT), (.24, FOOT), (.34, L(18, 18, 4, 0, 0)), (.46, L(19, 25, 0, -6, 0)), (8, L(19, 25, 0, -6, 0))]), fps=30)


def finisher(b, base):
    """Ya tutarsa: mayayı çalar, karıştırır, doğrulup omuz silker."""
    stir = [(.74 + k * .085, (12 + 7 * math.cos(k * 1.05), 58 + 6 * math.sin(k * 1.05), 47, -.55, .30, -.78, -.80, -.1, .5)) for k in range(8)]; shrug = (37, 25, 113, .42, .90, .10, -.05, -.10, 1.)
    return play(b, base, 3.4, dict(
        yaw=[(0, (8, 10)), (.2, (10, 22)), (.46, (12, 30)), (1.35, (12, 28)), (1.8, (4, 2)), (2.6, (2, -2)), (3.4, (8, 10))], lean=[(0, (0, 2)), (.2, (5, 12)), (.46, (20, 45)), (1.35, (20, 44)), (1.62, (8, 20)), (1.9, (-3, -5)), (2.5, (-3, -6)), (2.9, (0, 4)), (3.4, (0, 3))], roll=[(0, (0, 0)), (1.7, (0, 0)), (2.05, (0, 4)), (2.5, (0, 4)), (3.0, (0, 0))],
        hip=[(0, (0, 0, 0)), (.2, (0, -3, -7)), (.46, (3, -9, -23)), (1.35, (3, -9, -23)), (1.85, (0, 0, -1)), (2.05, (0, 0, -3)), (2.5, (0, 0, -2)), (3.4, (0, 0, 0))], look=[(0, (0, 0, 0)), (.3, (0, 16, 0)), (.5, (0, 30, 0)), (1.3, (0, 26, 0)), (1.7, (0, 4, 0)), (2.05, (0, -5, 13)), (2.5, (-3, -4, 13)), (2.85, (0, 14, 0)), (3.05, (0, 6, 2)), (3.2, (0, 13, 0)), (3.4, (0, 8, 2))],
        right=[(0, S0), (.12, STEP[0]), (.24, LEAN_ON[0]), (1.35, LEAN_ON[0]), (1.6, STEP[0]), (1.8, S0)], staff=[(0, D0), (.12, STEP[1]), (.24, LEAN_ON[1]), (1.35, LEAN_ON[1]), (1.6, STEP[1]), (1.8, D0)],
        free=[(0, SASH), (.14, (27, 36, 110, -.2, .7, -.6, -.95, -.2, .1)), (.32, (19, 50, 84, -.15, .4, -.9, -.98, 0, .15)), (.46, LOW), (.49, LOW), (.58, TIPPED), (.66, TIPPED)] + stir + [(1.62, (28, 44, 92, -.3, .8, -.4, -.8, -.2, .5)), (2.0, shrug), (2.5, shrug), (2.95, (29, 28, 106, -.3, .9, 0, -.8, -.3, .5)), (3.4, (27, 28, 106, -.4, .88, 0, -.85, -.35, .3))], on_belly=[(0, 1), (.12, 0)], curl=[(0, .5), (.05, .95)], shrug=[(0, 0.), (1.75, 0.), (2.0, 15.), (2.45, 14.), (2.75, 0.)],
        foot_l=[(0, FOOT), (.1, (0, 4, 4, 0, 0)), (.24, (1, 14, 0, 0, 0)), (1.35, (1, 14, 0, 0, 0)), (1.55, (0, 6, 4, 0, 0)), (1.75, FOOT)], foot_r=[(0, FOOT), (.3, (0, 0, 0, 0, 14)), (1.3, (0, 0, 0, 0, 14)), (1.7, FOOT)]), fps=30)


THINK, FOUND = .82, 1.92                                                                  # seçilme: el sakala değer; bastonla birlikte parmak kalkar (oyun sesi bu anlarda çalar)


def select(b, base):
    """Seçilme: kısa iki adımla gelir, sakalını sıvazlayıp yukarı bakarak düşünür; bastonunu yere vurup parmağını kaldırır, "buldum" der gibi muzipçe başını sallar."""
    dur = 3.4; fl, fr = base.feet["_l"], base.feet["_r"]; L = lambda x, y, z=0., heel=0.: (x - fl[0], y - fl[1], z, 0, heel); R = lambda x, y, z=0., heel=0.: (x - fr[0], y - fr[1], z, 0, heel)
    c0, c1, c2 = plant((-30, -16), (-32, -4)), plant((-30, 4), (-32, -4)), plant((-30, 17), (-32, 20), lift=8); tap, lifted = plant((-30, 25), (-31, 33)), plant((-31, 22), (-31, 34), lift=8)
    up = lambda y, z, tip=0.: (42., 22. + y, 148. + z, -.05, .10 + tip, 1., -.62, .78, 0.)          # parmağı yukarıda, avucu yana ve öne bakan el
    return play(b, base, dur, dict(
        yaw=[(0, (0, -4)), (.34, (12, 4)), (.70, (2, -6)), (1.0, (4, 4)), (1.5, (4, 6)), (1.78, (4, 2)), (FOUND, (0, -10)), (2.7, (0, -9)), (dur, (8, 10))],
        lean=[(0, (5, 11)), (.34, (3, 8)), (.70, (2, 6)), (1.05, (-1, -1)), (1.5, (-2, -3)), (1.78, (3, 9)), (FOUND, (-2, -5)), (2.12, (0, 1)), (2.27, (-1, -2)), (2.46, (0, 2)), (2.62, (-1, -1)), (3.0, (0, 2)), (dur, (0, 2))],
        roll=[(0, (0, 3)), (.34, (0, -3)), (.70, (0, 2)), (1.1, (-2, -4)), (1.55, (-2, -5)), (1.78, (0, -1)), (FOUND, (0, 2)), (2.27, (0, 4)), (2.62, (0, 3)), (dur, (0, 0))],
        hip=[(0, (0, -36, -3)), (.17, (-2, -27, -1)), (.34, (-2, -17, -4)), (.52, (1, -8, -1)), (.70, (1, 0, -4)), (1.05, (-2, 0, -.5)), (1.5, (-3, -1, 0)), (1.78, (-1, 0, -6)), (FOUND, (0, 1, 1)), (2.12, (0, 1, -2)), (2.27, (0, 1, 0)), (2.46, (0, 1, -2)), (2.62, (0, 1, 0)), (dur, (0, 0, 0))],
        look=[(0, (-12, 10, 0)), (.45, (-16, 6, 0)), (.80, (0, 2, -3)), (1.10, (10, -11, -7)), (1.45, (13, -13, -8)), (1.62, (8, -9, -5)), (1.78, (-12, 9, 0)), (FOUND, (-19, -6, 3)), (2.12, (-19, 9, 7)), (2.27, (-19, -1, 8)), (2.46, (-19, 10, 5)), (2.64, (-19, 1, 6)), (2.95, (-14, 2, 3)), (dur, (0, 0, 0))],
        right=[(0, c0[0]), (.30, c1[0]), (.50, c2[0]), (.68, S0), (1.55, S0), (1.78, lifted[0]), (FOUND, tap[0]), (2.75, tap[0]), (3.15, S0), (dur, S0)], staff=[(0, c0[1]), (.30, c1[1]), (.50, c2[1]), (.68, D0), (1.55, D0), (1.78, lifted[1]), (FOUND, tap[1]), (2.75, tap[1]), (3.15, D0), (dur, D0)],
        free=[(0, SASH), (.30, SASH), (.58, (18, 30, 126, -.8, .2, .4, -.3, -.95, 0))] + stroke(.70, 1.0, (142., 127.)) + [(1.72, (24, 34, 116, -.45, .45, .55, -.6, -.5, -.2)), (1.84, (32, 31, 140, -.15, .30, .95, -.65, .60, 0)), (FOUND + .02, up(0, 3)), (2.02, up(0, 0)), (2.12, up(3, -1, .16)), (2.27, up(0, 1)), (2.46, up(3, -1, .16)), (2.64, up(0, 1)), (2.76, up(0, 0)), (2.98, (30, 32, 124, -.55, .55, .45, -.55, -.35, -.2)), (3.24, SASH), (dur, SASH)],
        on_belly=[(0, 1), (.30, 1), (.60, 0), (3.0, 0), (3.22, 1)], on_head=[(0, 0), (.45, 0), (.80, 1), (1.52, 1), (1.72, 0)], curl=[(0, .26), (.55, .25), (.85, .45), (1.55, .45), (1.90, .95), (2.76, .95), (3.1, .26)], point=[(0, 0.), (1.66, 0.), (1.88, 1.), (2.76, 1.), (3.0, 0.)], shrug=[(0, 0.), (1.05, 3.), (1.5, 4.), (1.78, 0.), (FOUND, 7.), (2.15, 2.), (dur, 0.)],
        foot_r=[(0, R(-13, -62, 0, 30)), (.15, R(-12, -38, 6, 18)), (.27, (FOOT[0], FOOT[1] - 3.5, 2.5, 0, 4)), (.34, FOOT), (1.80, FOOT), (FOUND, FOOT), (dur, FOOT)],
        foot_l=[(0, L(17, -36)), (.33, L(17, -36, 0, 8)), (.40, L(17, -34, 3.5, 16)), (.53, L(18, -11, 6, 14)), (.63, (FOOT[0], FOOT[1] - 2.5, 2.5, 0, 4)), (.70, FOOT), (dur, FOOT)]), fps=30)


# ---------- giriş: eşeğe ters binmiş
ROAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ara_esek", "esek_yol.json")          # eşeğin sırtının her karedeki yeri (Art/donkey_rig.py: cikti)
ANKLE, KNEE, DROP_TOE = (37., 28.6, 38.4), (.47, .64, .61), 24.                                 # semerin dışından sarkan bacak: ayak bileği, dizin yönü, burnu aşağıda ayak
STOOL = np.array([0., 0., 75.])                                                          # kendi önüne bakan pozda oturduğu yer; eşeğin semerine taşınır


def ride(b, base):
    """Yüzü geldiği yola dönük, bastonu dizlerinde, yürüyüşle sallanır. Eşek durunca meydana döner, elini göğsüne koyup başıyla selam verir. Dirsekler açık durur, yoksa bol kol gövdenin kumaşına girer; eller ve baston, kucağa serilen kumaşın kalınlığı kadar yukarıdadır (Art/hoca_ride.py)."""
    road = json.load(open(ROAD)); back = np.array(road["saddle"]); dur = (len(back) - 1) / road["fps"]; beat = 4 * (road["steps"][1] - road["steps"][0]); calm = lambda t: 1 - ease((t - 2.0) / .9); rock = lambda t: calm(t) * math.sin(2 * math.pi * t / beat + .6); bob = lambda t: calm(t) * math.sin(4 * math.pi * t / beat + 1.1)
    slow = {k: moves.Track(v) for k, v in dict(
        yaw=[(0, (0, 4)), (1.35, (0, 6)), (2.15, (5, 30)), (3.0, (6, 33)), (4.5, (6, 33)), (5.6, (4, 26))], lean=[(0, (-9, 5)), (1.9, (-9, 4)), (2.35, (-10, -2)), (2.75, (-8, 7)), (3.1, (-9, 4)), (3.55, (-8, 12)), (4.05, (-9, 4)), (5.6, (-9, 5))]).items()}
    times = np.arange(0, dur + 1e-6, 1 / 15.); lap = (25, 15, 96, .42, .86, -.28, -.1, -.25, -.96); heart = grasp((1.5, 20.5, 118), (-.93, .08, .36), (.05, -.98, -.15)); seat = np.append(STOOL[:2], STOOL[2] + 10) - base.pelvis
    keys = dict(yaw=[(t, slow["yaw"](t)) for t in times], lean=[(t, slow["lean"](t) + [1.2 * bob(t), 1.7 * bob(t - .06)]) for t in times], roll=[(t, (1.7 * rock(t), -1.3 * rock(t - .05))) for t in times], hip=[(0, seat)], look=[(0, (6, 8, 2)), (.7, (-10, 5, 0)), (1.35, (4, 6, 2)), (1.95, (58, 2, 0)), (2.4, (70, 0, 3)), (3.1, (71, 2, 3)), (3.55, (67, 22, 2)), (4.05, (71, 0, 5)), (5.6, (70, 3, 4))],
                right=[(0, (-23, 26, 99.5)), (1.4, (-23, 26, 99.5)), (2.3, (-28, 22, 100.5)), (5.6, (-28, 22, 100.5))], staff=[(0, (90, 0)), (1.4, (90, 0)), (2.3, (78, 2)), (5.6, (78, 2))], top=[(0, 0)], grip=[(0, 18.)], free=[(0, lap), (2.55, lap), (2.85, (22, 33, 108, -.45, .62, .64, -.75, -.6, .1)), (3.15, heart), (4.25, heart), (4.65, (22, 33, 108, -.3, .8, .3, -.8, -.5, -.2)), (5.1, lap)], on_belly=[(0, 0), (2.6, 0), (3.1, 1), (4.3, 1), (4.9, 0)], curl=[(0, .3), (2.6, .3), (3.0, .12), (4.3, .12), (5., .3)])
    bend, moves.ELBOW = moves.ELBOW, (.97, -.12, -.32); clip = play(b, base, dur, keys, fps=road["fps"]); moves.ELBOW = bend; half = turn((0, 0, 1), 180.); point = np.array(road["seat"]) - road["rest"]
    for i, (p, row) in enumerate(zip(clip["poses"], back)):
        for s, w in (("_l", 1), ("_r", -1)): t = i / road["fps"]; p.feet[s] = np.array([ANKLE[0] * w, ANKLE[1] + 1.1 * bob(t - .1), ANKLE[2] + .5 * rock(t) * w]); p.spin(["foot" + s, "ball" + s], mul(turn((0, 0, 1), -14. * w), turn((1, 0, 0), -DROP_TOE + 2.5 * bob(t - .15))))
        p.legs({s: np.array(KNEE) * [w, 1, 1] for s, w in (("_l", 1), ("_r", -1))}); m = row[3:].reshape(3, 3); under = frame(m[:, 0], m[:, 1], m[:, 2]); full = mul(under, half); move = lambda v: row[:3] + rot(under, rot(half, np.asarray(v) - STOOL) + point); p.pelvis = move(p.pelvis); p.feet = {s: move(v) for s, v in p.feet.items()}; p.q[1:] = mul(full, p.q[1:])
    return clip


# ---------- bekleme, yürüyüş, koşu
def idle(b, clip):
    """Kayıttaki nefes ve ağırlık değiştirme; arada sakalını iki kez sıvazlar."""
    base = lambda t: b.carry(*clip.at(t, True)); d = clip.dur; path = stroke(3.35, 1.15) + stroke(4.62, 1.2)
    return play(b, base, d, dict(free=[(0, SASH), (2.55, SASH), (3.0, (17, 30, 128, -.8, .2, .4, -.3, -.95, 0))] + path + [(6.05, (20, 30, 122, -.8, .3, .2, -.4, -.9, 0)), (6.6, SASH), (d, SASH)], on_belly=[(0, 1), (2.6, 1), (3.1, 0), (6.0, 0), (6.55, 1)], on_head=[(0, 0), (2.75, 0), (3.3, 1), (5.7, 1), (6.15, 0)], curl=[(0, .26), (2.6, .2), (3.4, .45), (5.7, .45), (6.5, .26)], look=[(0, (0, 0, 0)), (2.9, (0, 0, 0)), (3.8, (2, 4, 5)), (5.2, (-2, 3, 4)), (6.4, (0, 0, 0)), (d, (0, 0, 0))]), fps=30)


def clear(P, room=3.5):
    """Elin göbeğe ve cübbeye girmesini önler."""
    z = P[2]; a, f = np.interp(z, [70, 100, 115, 130], [27, 27, 25, 21]) + room, np.interp(z, [70, 100, 115, 130], [21, 23.5, 16, 9]) + room; x, y = P[0], P[1] - 4; k = math.hypot(x / a, y / (f if y > 0 else 22.)); return P if k >= 1 or z > 134 or k < 1e-3 else np.array([x / k, 4 + y / k, z])


def shuffle(b, raw, stride, lift, tilt=.72):
    """Yaşlı adam koşusu: adım kısalır, ayak daha az kalkar; oyun aynı hızda daha sık bastırır, ayak yine kaymaz."""
    r = b.r
    for s in SIDES_:
        ground = min(p.feet[s][2] for p in raw); mid = np.mean([p.feet[s][1] - p.pelvis[1] for p in raw]) * .5
        for p in raw:
            f = p.feet[s]; f[1] = p.pelvis[1] + mid + (f[1] - p.pelvis[1] - mid) * stride; f[2] = ground + (f[2] - ground) * lift
            for n in ("foot", "ball"): i = r.at[n + s]; p.q[i] = slerp(r.Q[i], p.q[i], tilt)


def travel(b, src, clip, way, style):
    """Gövde ve bacaklar kayıttan. style: 'yuru' bastonu yere basar, 'kos' bastonu ortasından taşır, 'kolla' bastonu rakibe doğrultup kollar."""
    k, start, speed = gait(src, clip); speed *= b.scale; n = int(round(clip.dur * 30 / 2)) * 2; r = b.r; raw = [b.carry(*clip.at(start + i * clip.dur / n, True)) for i in range(n + 1)]; chest = np.array([p.place()[r.at["spine_05"]] for p in raw]); turns = np.array([moves.yaw_of(mul(p.q[r.at["spine_05"]], inv(r.Q[r.at["spine_05"]]))) for p in raw]); mean = float(turns.mean()); tips = []
    if style == "kos": shuffle(b, raw, .78, .62); speed *= .78
    for i, p in enumerate(raw):
        for s, w in (("_l", -1), ("_r", 1)): p.spin(p.under("upperarm" + s), turn((0, w, 0), 9))
        have = p.q[r.at["head"]].copy(); full = mul(r.Q[r.at["head"]], inv(have))
        for name, q in (("neck_01", .38), ("neck_02", .70), ("head", 1.)): p.spin([name], slerp((0, 0, 0, 1), full, q * .85))
        p.legs(); W = p.place(); move = chest[i] - b.home; swing = turns[i] - mean; u = (i / n * k) % 1.; over = None; grip = 0.
        if style == "yuru":                                                              # bastonun ucu sol ayakla birlikte basar, yerde sabit kalır
            stride, hold_, rest_ = speed * clip.dur / k, .56, .44; v = (u - .22) % 1.; y0 = 44.
            if v < hold_: y, up = y0 - stride * v, 0.
            else: x = (v - hold_) / rest_; y1 = y0 - stride * hold_; h = x * x * (3 - 2 * x); y = y1 + (y0 - y1) * h - stride * rest_ * (x * (1 - x) ** 2 - x * x * (1 - x)); up = 8. * math.sin(math.pi * x) ** 1.4
            hand = (-31., 12. + (y - y0 + stride * hold_ / 2) * .36); (spot, (az, el)) = plant(hand, (-33., y), TOP, up); d = aim(az, el); over = (1., REST["thumb"], REST["palm"]); grip = TOP
        elif style == "kos":
            w = W[r.at["hand_r"]]; spot = np.array([min(w[0], -27.) - 5., 8. + (w[1] - 8.) * .72, 101. + (w[2] - 100.) * .45]); d = aim(-5. - swing * .15, -9. + (w[1] - 8.) * .22); grip = 25.
        else: spot = np.array([-29., 33., 107.]) + move * .9; d = aim(6. - swing * .3, 15.)
        a = p.hold("_r", spot, d, pole_of("_r", mean), over=over); vv = rot(inv(p.q[r.at["hand_r"]]), d); bent = math.degrees(math.acos(float(np.clip(vv[2], -1, 1)))); tips.append(math.degrees(math.atan2(-vv[1], -vv[0])) if bent > 1 else 0.); c = 0.
        if style == "kolla":
            h = r.at["spine_02"]; R = mul(p.q[h], inv(r.Q[h])); f = np.array(SASH); p.free("_l", P_ := W[h] + rot(R, f[:3] - r.P[h]), rot(R, f[3:6]), rot(R, f[6:9]), pole_of("_l", mean), REST["curl"])
        else:
            hand = W[r.at["hand_l"]]; out = clear(hand)
            if out is not hand: keep = p.q[r.at["hand_l"]].copy(); c = 0.; p.limb("upperarm_l", "lowerarm_l", "hand_l", out, pole_of("_l", mean)); p.q[r.at["hand_l"]] = keep
        p.miss = max(a, c); p.curves = {"Grip": grip, "Spin": -bent if over else 0., "Tip": tips[-1] if over else 0.}
    return dict(dur=clip.dur, fps=n / clip.dur, poses=raw), dict(loop=True, cycles=k, speed=speed)


LONG = {"Win": 9, "Idle": 9, "Intro": 7, "Finisher": 4, "Select": 4}                                                # uzun olanlar önce başlar


def jobs(body, src, clips):
    """Hareketin adı -> hesaplayan işlev. İşlev (kayıt, ek bilgi) döner."""
    clip = clips["MM_Idle"]; base = body.carry(*clip.at(0)); first = base.copy(); first.legs(); body.home = first.place()[body.r.at["spine_05"]]; out = {"Idle": lambda: (idle(body, clip), dict(loop=True))}
    for way, name in (("F", "Fwd"), ("B", "Bwd"), ("L", "Left"), ("R", "Right")):
        for pace, kind in (("Walk", "MF_Unarmed_Walk_"), ("Run", "MF_Unarmed_Jog_")): out[pace + way] = lambda c=clips[kind + name], w=way, s="kolla" if way != "F" else "yuru" if pace == "Walk" else "kos": travel(body, src, c, w, s)
    out["Block"] = lambda: (block(body, base), dict(loop=True))
    for name, make in (("Light1", light1), ("Light2", light2), ("Light3", light3), ("Heavy", heavy), ("S1", pot), ("Counter", counter), ("S2", whistle), ("Special", leaven), ("Dodge", dodge), ("Hit", hit), ("Stun", stun), ("Ko", ko), ("Win", win), ("Intro", ride), ("Finisher", finisher), ("Select", select)): out[name] = lambda m=make: (m(body, base), {})
    return out