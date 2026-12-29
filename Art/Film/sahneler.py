"""Fragmanın setleri ve çekimleri. PLACES[ad](stage) dekoru kurar; SHOTS[ad](stage, süre) kare işlevini döndürür: shot(t, first).
t çekimin başından saniye; ses olaylarının anları muzik.py ile aynıdır. Kamera çoğunlukla +X'tedir, oyuncunun yüzüne bakar."""
import math
import plan
import random
from sahne import *

SCAN, FIGHT = "/Game/Arena/Scan/", "/Game/Arena/Fighters/"
PROP = lambda who, name: "%s%s/Kostum/SM_%s" % (FIGHT, who, name)
MOVE = lambda who, name: "%s%s/Hareket/AS_%s_%s" % (FIGHT, who, who, name)
SAD = dict(browRaiseInL=.75, browRaiseInR=.75, browLateralL=.45, browLateralR=.45, mouthCornerDepressL=.40, mouthCornerDepressR=.40, eyeBlinkL=.12, eyeBlinkR=.12, eyeSquintInnerL=.35, eyeSquintInnerR=.35, jawChinRaiseDL=.25, jawChinRaiseDR=.25)
WRATH = dict(browDownL=.85, browDownR=.85, browLateralL=.6, browLateralR=.6, eyeSquintInnerL=.45, eyeSquintInnerR=.45, noseWrinkleL=.35, noseWrinkleR=.35, mouthPressUL=.3, mouthPressUR=.3, mouthPressDL=.3, mouthPressDR=.3)
PAIN = dict(browDownL=.6, browDownR=.6, browRaiseInL=.4, browRaiseInR=.4, eyeSquintInnerL=.8, eyeSquintInnerR=.8, eyeBlinkL=.35, eyeBlinkR=.35, noseWrinkleL=.5, noseWrinkleR=.5, mouthStretchL=.5, mouthStretchR=.5, jawOpen=.22)
AWE = dict(browRaiseInL=.8, browRaiseInR=.8, browRaiseOuterL=.5, browRaiseOuterR=.5, eyeWidenL=.55, eyeWidenR=.55, jawOpen=.10)
scaled = lambda mood, k: {a: b * k for a, b in mood.items()}


def blink(t, *at):
    k = max([0.] + [max(0., 1 - abs(t - a) / .085) for a in at]); return dict(eyeBlinkL=k, eyeBlinkR=k)


def joined(*moods):
    out = {}
    for m in moods:
        for k, v in m.items(): out[k] = min(1., out.get(k, 0) + v)
    return out


# ---------- set parçaları
def scatter(s, path, n, inner, outer, size, sink=.25, seed=1, skin=None, half=None):
    """Yere saçılmış taş, ok...: çember bandında rastgele."""
    r = random.Random(seed); out = []
    while len(out) < n:
        a = r.uniform(0, 360); far = (inner ** 2 + (outer ** 2 - inner ** 2) * r.random()) ** .5; x, y = far * math.cos(math.radians(a)), far * math.sin(math.radians(a)); k = r.uniform(*size)
        if half and not half(x, y): continue
        out.append(((x, y, -sink * 40 * k), R(r.uniform(-25, 25), r.uniform(0, 360), r.uniform(-25, 25)), k))
    return s.many(path, out, skin)


ARROW = "/Game/Arena/Props/AttilaArrow"


def dart(tip, pitch, yaw):
    """Ucu tip noktasında, verilen yöne uçan ok (model +Z boyunca uzanır, ucu +Z'dedir)."""
    a, b = math.radians(pitch), math.radians(yaw); d = V(math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)); box = load(ARROW).get_bounds(); high = box.origin.z + box.box_extent.z; return unreal.Transform(location=V(*tip) - d * high, rotation=unreal.MathLibrary.make_rot_from_z(d), scale=V(1, 1, 1))


def arrows(s, n, inner, outer, seed, clear=None):
    """Toprağa saplanmış oklar."""
    r = random.Random(seed); out = []
    while len(out) < n:
        a = r.uniform(0, 6.283); far = (inner ** 2 + (outer ** 2 - inner ** 2) * r.random()) ** .5
        if clear and clear(far * math.cos(a), far * math.sin(a)): continue
        one = dart((far * math.cos(a), far * math.sin(a), -r.uniform(3, 12)), -r.uniform(46, 78), r.uniform(150, 215)); out.append((tuple(one.translation.to_tuple()), one.rotation.rotator(), 1.))
    return s.many(ARROW, out)

def cloud(s, skin, at, box, **values):
    """Kor, kül ya da ışık taneleri; box metre."""
    one = s.mesh("Tanecik", at, 0, box, HOME + "/Dunya/MI_" + skin, shadow=False); m = s.dynamic(one); one.static_mesh_component.set_bounds_scale(6.) if hasattr(one.static_mesh_component, "set_bounds_scale") else put(one.static_mesh_component, bounds_scale=6.)
    for k, v in values.items(): m.set_vector_parameter_value(k, unreal.LinearColor(*v, 1)) if isinstance(v, tuple) else m.set_scalar_parameter_value(k, v)
    m.set_vector_parameter_value("Kutu", unreal.LinearColor(*box, 1)); m.set_scalar_parameter_value("Power", m.get_scalar_parameter_value("Power") * GAIN); return one, m


def dome(s, **values):
    ball = s.many("/Engine/BasicShapes/Sphere", [((0, 0, 0), R(), 9000)], HOME + "/Dunya/M_FilmGok", False); put(ball, affect_distance_field_lighting=False); m = ball.create_dynamic_material_instance(0)   # tek kopyalık demet: dev küre, sıvı benzetimine katı cisim sayılmasın
    for k, v in values.items(): m.set_vector_parameter_value(k, unreal.LinearColor(*v, 1)) if isinstance(v, tuple) else m.set_scalar_parameter_value(k, v)
    m.set_scalar_parameter_value("Dim", GAIN * values.get("Dim", 1.)); s.dome = m; return m


class Burst:
    """Bir anda saçılan kıvılcım ya da toz."""
    def __init__(self, s, skin, at, amount=.12, **values): self.one, self.m = cloud(s, skin, at, (1, 1, 1), Amount=amount, Age=9., **values)
    def at(self, t, place=None): (place is not None) and self.one.set_actor_location(V(*place), False, True); self.m.set_scalar_parameter_value("Age", t if t >= 0 else 9.); self.one.static_mesh_component.set_visibility(0 <= t < 3)


def hands(s, who):
    body = s.parts[who]["Body"]; return body.get_socket_location("hand_l"), body.get_socket_location("hand_r")


# ---------- köy: Keloğlan'ın evreni
def koy(s):
    s.mesh("ToprakKoy"); dome(s, Ufuk=(.060, .024, .016), Tepe=(.012, .015, .024), Glow=(1., .24, .05), GlowDir=(-1., .15, .06), GlowPower=.22, Pus=(.026, .011, .007), GlowTight=4., Turn=.2); s.sky(.9, (.72, .80, 1.)); s.fog(.022, (.010, .0045, .0032), volume=1.2, tint=(1., .93, .86), scatter=.62); s.grade(-.1)
    s.sun(-38, 205, (.36, .54, 1.), 1.5, haze=.5); homes = (("KoyEv1", (-1050, -520, 0), 12), ("KoyEv2", (-1330, 560, 0), -22), ("KoyEv3", (-2150, -60, 20), 4), ("KoyEv2", (-1900, -1600, 60), 35), ("KoyEv1", (-2300, 1700, 60), -30), ("KoyEv3", (-300, 1550, 10), -80), ("KoyEv1", (-350, -1750, 10), 70))
    for name, at, yaw in homes: s.mesh(name, at, yaw)
    for name, at, yaw, k in (("KuruAgac1", (-620, 830, 0), 30, 1.), ("KuruAgac2", (-760, -1050, 0), 140, 1.1), ("KuruAgac3", (-1650, 330, 10), 200, 1.25), ("KuruAgac1", (-1500, -1150, 20), 250, 1.3), ("KuruAgac2", (120, 1050, 0), 60, .9)): s.mesh(name, at, yaw, k, HOME + "/Dunya/MI_film_komur_sonuk")
    s.mesh("KirikCit", (-430, -330, 0), 24); s.mesh("KirikCit", (-560, 420, 0), -35); s.mesh("dead_tree_trunk", (-330, 330, 8), 40, .9); s.mesh("dry_branches_medium_01", (150, -170, 0), 60); s.mesh("dry_branches_medium_01", (-160, 210, 0), 190); s.mesh("/Game/Arena/Props/wooden_crate_01", (-240, -240, -6), 33, 1., skin=HOME + "/Dunya/MI_film_komur", turn=R(12, 33, 20)); s.mesh("/Game/Arena/Props/wine_barrel_01", (-330, -190, 22), 0, 1., skin=HOME + "/Dunya/MI_film_komur", turn=R(0, 60, 88))
    for k in (1, 2, 3): scatter(s, "KirikTas%d" % k, 26, 130, 1300, (.06, .34), seed=k, skin=HOME + "/Dunya/MI_film_tas_a")
    s.fire("Grid3D_Gas_Fire", (-880, -430, 10), 1.35); s.fire("Grid3D_Gas_Fire", (-1120, 420, 20), 1.6); s.fire("Grid3D_Gas_Fire", (-1900, 60, 60), 2.2); s.fire("Grid2D_Gas_SmokeFire", (-2150, -60, 60), 4.5, 90); s.fire("Grid2D_Gas_SmokeFire", (-560, 300, 0), .8, 90); s.fire("Grid2D_Gas_SmokeFire", (-1900, -1600, 60), 3.6, 90)
    for at, power, reach in (((-960, -430, 210), 260, 3200), ((-1230, 520, 250), 340, 3600), ((-1950, -60, 330), 460, 4500), ((-540, 300, 70), 26, 1200)): s.light("point", at, (1., .33, .075), power, reach, size=60, haze=.45, flicker=.55)
    s.key = s.light("rect", (250, 215, 150), (1., .43, .14), 42, 900, (0, 0, 85), size=90, haze=0, flicker=.40); s.cool = s.light("rect", (120, -330, 260), (.40, .58, 1.), 30, 900, (0, 0, 85), size=160, haze=0); cloud(s, "kor", (-250, 0, 330), (15, 15, 7.5)); cloud(s, "kul", (0, 0, 260), (11, 11, 5.5), Amount=.6, Size=.45)
    s.actor("Keloglan"); s.show("Keloglan", "Weapon", False); s.scarf = s.mesh("Yazma"); s.scarf_skin = s.dynamic(s.scarf); s.half = [s.mesh("KirikDegnekA", (70, 52, 5), 28), s.mesh("KirikDegnekB", (96, -46, 5), -64)]
    s.motes, s.motes_skin = cloud(s, "ay", (25, 0, 170), (1.5, 1.5, 2.6), Amount=0.)


def hold_scarf(s, lift=0.):
    a, b = hands(s, "Keloglan"); s.scarf.set_actor_location((a + b) * .5 + V(3 * lift, 0, -1 + 8 * lift), False, True)


def k_genis(s, length):
    def shot(t, first): k = t / length; s.pose("Keloglan", "AS_Keloglan_Yas", t + .2); hold_scarf(s); s.face("Keloglan", mood=SAD); s.camera(mix((980, 330, 95), (700, 215, 105), ease(k * .8 + .1)), (0, -20, 118), 40, focus=None, stop=4.5, shake=1.2, t=t)
    return shot


def k_vurus(s, length):
    spark = Burst(s, "kivilcim", (60, 0, 120), .08, Size=.4); flash = s.light("point", (120, 0, 150), (1., .62, .30), 0, 1500, haze=2.)
    def shot(t, first):
        hit = t - .5; s.show("Keloglan", "Weapon", hit < 0); s.scarf.set_actor_hidden_in_game(True); slow = .5 + .55 * max(0, hit)
        if hit < 0: s.pose("Keloglan", MOVE("Keloglan", "Block"), .25 + t * .3); s.face("Keloglan", mood=WRATH)
        else: s.pose("Keloglan", MOVE("Keloglan", "Ko"), .05 + .75 * hit); s.face("Keloglan", mood=PAIN)
        for piece, d, way in zip(s.half, (1, -1), ((-40, 190, 330), (30, -230, 260))): u = max(0., hit) * .75; piece.set_actor_hidden_in_game(hit < 0); piece.set_actor_location_and_rotation(V(70 + way[0] * u, 8 * d + way[1] * u, 118 + way[2] * u - 480 * u * u), R(400 * u * d, 90 + 520 * u, 200 * u), False, True)
        spark.at(hit * .6); flash.set_intensity(1600 * math.exp(-max(0, hit) * 13) if hit >= 0 else 0); s.camera(mix((300, 160, 62), (255, 200, 52), t / length), (0, 0, 108 - 45 * ease(hit / 1.1)), 46, stop=3.2, roll=-6 + 5 * t, shake=3 + 13 * math.exp(-max(0, hit) * 4) * (hit > 0), t=t * 2)
    return shot


def k_yuz(s, length):
    for piece, at, yaw in zip(s.half, ((70, 52, 5), (96, -46, 5)), (28, -64)): piece.set_actor_hidden_in_game(False); piece.set_actor_location_and_rotation(V(*at), R(yaw=yaw), False, True)
    s.show("Keloglan", "Weapon", False); s.scarf.set_actor_hidden_in_game(False); s.expose(-.55)
    def shot(t, first):
        k = ease(t / length); s.pose("Keloglan", "AS_Keloglan_Yas", t - .25); hold_scarf(s); s.face("Keloglan", "keloglan", t - .25, joined(scaled(SAD, .9), blink(t, .6, 2.2, 3.7, 5.3)))
        head = s.parts["Keloglan"]["Body"].get_socket_location("head"); s.aim = getattr(s, "aim", None) if not first else None; s.aim = head if s.aim is None else s.aim + (head - s.aim) * .035; x, y, z = s.aim.x, s.aim.y, s.aim.z; s.camera(mix((x + 128, 46, z - 12), (x + 92, 30, z - 16), k), (x, y - 2, z - 4 + 1.5 * k), 30, focus=(V(*mix((x + 128, 46, z - 12), (x + 92, 30, z - 16), k)) - V(x + 9, y, z)).length(), stop=1.5, shake=.55, t=t)
    return shot


def k_yazma(s, length):
    s.motes_skin.set_scalar_parameter_value("Amount", 0.); glow = s.light("point", (32, 0, 80), (.50, .72, 1.), 0, 420, size=14, haze=.1); s.key_power = 42; s.expose(-.45)
    def shot(t, first):
        m = ease((t - .45) / 1.9); s.pose("Keloglan", "AS_Keloglan_Birak", t); hold_scarf(s, ease(t / .5)); s.scarf_skin.set_scalar_parameter_value("Erime", m); s.motes_skin.set_scalar_parameter_value("Amount", .20 * ease((t - .5) / .8)); glow.set_intensity(.5 * math.sin(math.pi * min(1, max(0, (t - .3) / 2.5))) ** .8); s.scarf.set_actor_hidden_in_game(m > .985); s.face("Keloglan", mood=joined(scaled(SAD, .8), scaled(AWE, .5 * m), blink(t, .4)))
        s.camera(mix((118, -62, 112), (104, -50, 92), ease(t / length)), mix((26, 0, 66), (12, 0, 104), ease((t - .7) / 1.8)), 38, stop=2.2, shake=.6, t=t)
    return shot


def lit(who, clip, where, gain=1., spot=(0, 0, 0)):
    """Işığın yüze vurduğu an: karanlıktan altın beyaza."""
    def made(s, length):
        beam = s.light("spot", (210, 60, 420), (1., .80, .50), 0, 1500, (0, 0, 100), cone=(12, 26), size=30, haze=2.5); extra = getattr(s, "scarf", None); (extra) and (extra.set_actor_hidden_in_game(True), s.motes_skin.set_scalar_parameter_value("Amount", 0.)); drop = s.light("rect", (190, -20, 190), (1., .84, .58), 0, 700, (0, 0, 105), size=60, haze=0); s.place(who, spot, 0)
        def shot(t, first):
            k = ease(t / (length * .75)); s.pose(who, clip[0], clip[1] + t); head = s.parts[who]["Body"].get_socket_location("head"); h = (head.x, head.y, head.z); beam.move((h[0] + 205, h[1] + 60, h[2] + 300), h); drop.move((h[0] + 185, h[1] - 20, h[2] + 75), h); beam.set_intensity(620 * k * k * gain); drop.set_intensity(17 * k * k * gain); s.face(who, mood=joined(scaled(SAD, .6 * (1 - k)), scaled(AWE, k))); a = (head.x + 96 - 12 * k, head.y + where, head.z - 14 - 8 * k); s.camera(a, (head.x, head.y, head.z + 2), 30, focus=(V(*a) - head).length() - 9, stop=1.8, shake=.8, t=t)
        return shot
    return made

# ---------- göl: Hoca'nın evreni. Soğuk şafak; ateş çoktan sönmüş, sis suyun üstünde, kül kar gibi yağar. Hoca ayakta, dizine kadar suda.
LAKE = (235, 0, -44)


def gol(s):
    s.mesh("ToprakGol"); s.mesh("/Engine/BasicShapes/Plane", (20000, 0, -2.6), 0, (420, 900, 1), HOME + "/Dunya/MI_film_su"); dome(s, Ufuk=(.310, .365, .410), Tepe=(.060, .088, .130), Glow=(1., .60, .42), GlowDir=(1., .22, .03), GlowPower=.42, GlowTight=6., Pus=(.270, .315, .355), Turn=.55, CloudPower=1.7); s.sky(1.0, (.80, .90, 1.)); s.fog(.34, (.165, .200, .232), falloff=1.6, volume=1.5, emit=.75, tint=(.93, .96, 1.), scatter=.45); s.grade(-.40, warm=(1.01, 1., .98), cold=(.88, .99, 1.10), saturation=.74, contrast=1.10)
    s.sun(-7, 193, (1., .70, .50), 1.5, haze=1.); s.sun(-40, 20, (.50, .68, 1.), .5, haze=.2)
    for name, at, yaw, k in (("KuruAgac1", (-420, -520, 0), 10, 1.05), ("KuruAgac3", (-560, 460, 0), 100, 1.15), ("KuruAgac2", (-900, 60, 10), 220, 1.35), ("KuruAgac1", (-1300, -1100, 40), 160, 1.5), ("KuruAgac3", (-1250, 1250, 40), 20, 1.4), ("KuruAgac2", (-1700, 500, 80), 300, 1.6), ("KuruAgac2", (-60, -640, 0), 80, .95)): s.mesh(name, at, yaw, k, HOME + "/Dunya/MI_film_komur_sonuk")
    s.mesh("KoyEv2", (-1450, -260, 40), 8); s.mesh("KoyEv1", (-1750, 1050, 70), -25); s.mesh("dead_tree_trunk_02", (40, 330, 0), 75, 1.); s.mesh("dead_quiver_trunk", (-240, -230, 0), 30, 1.); s.mesh("boulder_01", (60, -300, -14), 20, .5)
    r = random.Random(12); s.many("YanikSaz", [((r.uniform(60, 190), y + r.uniform(-30, 30), -6), R(yaw=r.uniform(0, 360)), r.uniform(.7, 1.15)) for y in list(range(-1500, -300, 62)) + list(range(260, 1500, 62))])
    for k in (1, 2, 3): scatter(s, "KirikTas%d" % k, 22, 90, 900, (.05, .26), seed=20 + k, half=lambda x, y: x < 40 or abs(y) > 240)
    s.fire("Grid2D_Gas_Smoke", (-1500, -200, 60), 3.2, 90); s.fire("Grid2D_Gas_Smoke", (-1900, 1000, 90), 4.5, 90)
    s.key = s.light("rect", (480, 190, 110), (1., .70, .52), 30, 1000, (235, 0, 105), size=160, haze=0); s.back = s.light("rect", (40, -210, 230), (.55, .74, 1.), 46, 1000, (235, 0, 95), size=140, haze=0); cloud(s, "kul", (190, 0, 220), (13, 13, 5.2), ColorA=(.42, .45, .48), ColorB=(.22, .24, .26), Amount=.7, Size=.5, Wind=(-14, 10, -46))
    s.actor("Hoca", LAKE); s.pot = s.mesh(PROP("Hoca", "HocaKazan"), (175, 128, -14), 0, turn=R(-22, 70, 38)); torn(s.pot); ladle(s)


def torn(thing):
    """Eşyanın savaştan çıkmış malzemesi."""
    c = thing.static_mesh_component if hasattr(thing, "static_mesh_component") else thing
    for i in range(c.get_num_materials()):
        m = c.get_material(i); name = m.get_name() if m else ""
        if name in TORN: c.set_material(i, load("%s/Kumas/%s" % (HOME, name)))


def ladle(s, name="HocaKasik"): off = s.parts["Hoca"]["Offhand"]; off.set_static_mesh(load(PROP("Hoca", name))); torn(off); return off


def wade(s, at=LAKE): s.place("Hoca", at, 0); s.show("Hoca", "Weapon", True); s.pot.set_actor_hidden_in_game(False); ladle(s)


def h_genis(s, length):
    """Arkadan: uçsuz sisin içinde tek başına bir adam."""
    wade(s); s.key.set_intensity(0)
    def shot(t, first): k = ease(t / length * .8 + .1); s.pose("Hoca", "AS_Hoca_Su", t * .5); s.face("Hoca", mood=SAD); s.camera(mix((-340, -122, 132), (-215, -90, 116), k), (260, 26, 82), 38, stop=5., focus=530, shake=.8, t=t)
    return shot


def h_vurus(s, length):
    wade(s, (0, 0, 0)); ladle(s, "HocaKazanEl"); s.show("Hoca", "Weapon", False); s.pot.set_actor_hidden_in_game(True); dust, spark = s.fire("Grid3D_Gas_DustExplosion", (170, 30, 5), .62, on=False), Burst(s, "kivilcim", (52, 0, 116), .08, Size=.4); went = [False]; flash = s.light("point", (190, 0, 130), (.80, .90, 1.), 0, 2200, haze=.6)
    def shot(t, first):
        hit = t - .42; s.pose("Hoca", MOVE("Hoca", "S1") if hit < .06 else MOVE("Hoca", "Ko"), .32 + t * .15 if hit < .06 else .10 + (hit - .06) * .62); s.face("Hoca", mood=PAIN if hit > 0 else WRATH); push = 1 - math.exp(-max(0, hit) * 3); s.place("Hoca", (-60 * push, 0, 0), 0); (t >= .36 and not went[0]) and (dust.activate(True), went.__setitem__(0, True)); spark.at(hit * .7); flash.set_intensity(75 * math.exp(-abs(hit) * 12)); s.camera(mix((250, -235, 72), (205, -260, 60), t / length), (-20 * push, 0, 100 - 32 * ease(hit / 1.)), 48, stop=3.5, roll=5 - 6 * t, shake=3 + 15 * math.exp(-max(0, hit) * 3.5) * (hit > 0), t=t * 2)
    return shot


def h_kasik(s, length):
    """Son maya: ayakta, bastona yüklenip kepçeyi göle devirir. Su kıpırdamaz."""
    wade(s); s.key.set_intensity(30); heap = s.mesh("/Engine/BasicShapes/Sphere", (0, 0, -500), scale=.05, skin=HOME + "/Dunya/MI_film_yogurt"); drops = [s.mesh("/Engine/BasicShapes/Sphere", (0, 0, -500), scale=.02, skin=HOME + "/Dunya/MI_film_yogurt") for k in range(3)]
    def shot(t, first):
        s.pose("Hoca", "AS_Hoca_Dok", t); s.face("Hoca", mood=SAD); tip = s.parts["Hoca"]["Body"].get_socket_transform("hand_l").transform_location(V(7, -3.6, -38)); left = 1 - ease((t - 1.15) / .75); heap.set_actor_location(tip, False, True); heap.set_actor_scale3d(V(.048 * left + .001, .048 * left + .001, .022 * left + .001))
        for d, at in zip(drops, (1.25, 1.53, 1.81)):
            u = t - at; fall = tip.z - 3 - 490 * u * u if u > 0 else tip.z - 3; sunk = fall < -2.4; k = (.019 if u > 0 else .0001) * (1 + (6. * ease((u - .17) / 1.1) if sunk else 0)); d.set_actor_location(V(tip.x + 1.5 * math.sin(at * 9), tip.y + 1.5 * math.cos(at * 7), max(-2.5, fall)), False, True); d.set_actor_scale3d(V(k, k, k * (.06 if sunk else 1.5)))
        aim = (tip.x - 6, tip.y + 4, mix(tip.z + 9, 5, ease((t - 1.12) / .55))); a = mix((420, -112, 46), (398, -92, 27), ease(t / length)); s.camera(a, aim, 34, focus=(V(*a) - tip).length(), stop=2.4, shake=.5, t=t)
    return shot


def h_yuz(s, length):
    wade(s); s.key.set_intensity(30)
    def shot(t, first):
        k = ease(t / length); s.pose("Hoca", "AS_Hoca_Su", t); s.face("Hoca", "hoca", t - .25, joined(scaled(SAD, .8), blink(t, .8, 2.6, 5.0), scaled(dict(eyeBlinkL=.9, eyeBlinkR=.9), ease((t - 5.35) / .5)))); head = s.parts["Hoca"]["Body"].get_socket_location("head"); s.aim = head if first or getattr(s, "aim", None) is None else s.aim + (head - s.aim) * .03; x, y, z = s.aim.x, s.aim.y, s.aim.z; a = mix((x + 150, 58, z - 12), (x + 112, 40, z - 12), k); s.camera(a, (x, y - 1, z), 30, focus=(V(*a) - V(x + 9, y, z)).length(), stop=1.7, shake=.5, t=t)
    return shot


# ---------- sur: Battal'ın evreni. Gündüz, toz fırtınası; güneş tozun arkasında soluk bir leke. Battal hâlâ yürür.
PACE, HALT, STOP = 52., 3.0, .8                                                             # duruslar.py ile aynı


def travel(t): s = min(1., (t - HALT) / STOP); return PACE * t if t < HALT else PACE * (HALT + STOP * (s - s * s / 2))


def sur(s):
    s.mesh("ToprakSur"); s.mesh("SurDuvar"); dome(s, Ufuk=(.200, .150, .102), Tepe=(.085, .068, .054), Glow=(1., .82, .58), GlowDir=(-.86, .30, .40), GlowPower=.75, GlowTight=26., GlowHigh=20., Pus=(.185, .138, .094), Turn=.05, CloudPower=1.3); s.sky(1.6, (1., .95, .88)); s.fog(.52, (.128, .096, .066), falloff=.5, volume=1.6, emit=.6, tint=(1., .92, .82), scatter=.62, start=60.); s.grade(0., warm=(1.03, 1., .95), cold=(1., .99, .97), saturation=.66, contrast=1.14)
    s.sun(-25, -19, (1., .82, .58), 3.6, haze=.7); s.sun(-35, 200, (.70, .80, .95), .5, haze=.2)
    for at, yaw, turn in (((-430, -390, -10), 20, R(4, 20, -9)), ((-560, 470, -5), -30, R(-7, -30, 5)), ((260, 620, -10), 60, R(3, 60, 14))): s.mesh("Sancak", at, yaw, 1., turn=turn)
    arrows(s, 190, 60, 1000, 5, lambda x, y: abs(y) < 58 or (0 < x < 420 and -60 < y < 130)); [scatter(s, "KirikTas%d" % k, 40, 120, 1000, (.08, .62), seed=30 + k, half=lambda x, y: abs(y) > 125 or x > 330) for k in (1, 2, 3)]; s.mesh("KuruAgac3", (620, -900, 0), 40, 1.1); s.mesh("/Game/Arena/Props/wooden_crate_01", (-260, 230, -8), turn=R(18, 70, 25), skin=HOME + "/Dunya/MI_film_komur")
    s.shield = s.mesh(PROP("Battal", "BattalKalkan"), (30, 96, 9), turn=R(-78, 40, 0)); torn(s.shield); cloud(s, "kul", (0, 0, 230), (13, 13, 5.5), Size=.5, ColorA=(.30, .22, .15), ColorB=(.16, .12, .085), Wind=(90, 380, -8), Amount=1.); s.key = s.light("rect", (230, 230, 150), (1., .90, .76), 22, 900, (0, 0, 130), size=170, haze=0)
    s.actor("Battal"); s.show("Battal", "Offhand", False); s.reins = s.mesh("Dizgin"); torn(s.reins)


def march(s, x0, t):
    """Kılıcını sürüyerek yürür; dizgin sol elinden sarkar. Döndürdüğü: bulunduğu x."""
    x = x0 + travel(t); s.place("Battal", (x, 0, 0), 0); s.pose("Battal", "AS_Battal_Yuru", max(0., t)); a, _ = hands(s, "Battal"); s.reins.set_actor_location_and_rotation(a + V(6, 2, -3), R(5 * math.sin(t * 5.4) * (t < 3.6) + 3 * math.sin(t * 1.9), 78, 5 * math.sin(t * 2.7 + 1)), False, True); s.key.move((x + 200, 210, 175), (x, 0, 135)); return x


def b_genis(s, length):
    """Tozun içinden ağır ağır çıkar."""
    s.show("Battal", "Offhand", False); s.reins.set_actor_hidden_in_game(False)
    def shot(t, first): x = march(s, -520, t); s.face("Battal", mood=joined(scaled(SAD, .5), scaled(PAIN, .4))); a = mix((270, 96, 58), (215, 78, 62), t / length); s.camera(a, (x, 6, 106), 36, focus=a[0] - x, stop=2.6, shake=1.4, t=t)
    return shot


def b_vurus(s, length):
    s.place("Battal", (0, 0, 0), 0); s.key.move((230, -160, 170), (0, 0, 120)); s.reins.set_actor_hidden_in_game(True); s.show("Battal", "Offhand", True); r = random.Random(3); volley = [(r.uniform(.05, 1.35), r.uniform(-150, 130), r.uniform(-230, 230), r.uniform(-60, -38), r.uniform(168, 192)) for _ in range(90)] + [(.12 + .13 * k, 52, r.uniform(-20, 20), -34, 180 + r.uniform(-8, 8)) for k in range(9)]; flight = arrows(s, len(volley), 5000, 5100, 1); falls = [(r.uniform(-1060, -820), r.uniform(260, 980), r.uniform(330, 900), r.uniform(.98, 1.35), r.uniform(.3, 1.35), [r.uniform(-1, 1) for _ in range(3)]) for _ in range(150)]; rocks = s.many("KirikTas2", [((0, 0, -900), R(), 1.) for _ in falls]); dust = [s.fire("Grid3D_Gas_DustExplosion", (-900, y, 10), 3.6, on=False) for y in (330, 700)]; went = [False]; sparks = [Burst(s, "kivilcim", (52, 0, 128), .035, Speed=420., Size=.32, Life=.6) for _ in range(3)]
    def shot(t, first):
        s.pose("Battal", MOVE("Battal", "S1"), .30 + .30 * min(t, 1.2)); s.face("Battal", mood=WRATH if t < 1. else PAIN); out = []
        for at, x, y, pitch, yaw in volley: u = min(0., t - at); a, b = math.radians(pitch), math.radians(yaw); v = 3300; z = 99 + 21 * math.sin(at * 47) if x == 52 else -6; out.append(dart((x - (14 if x == 52 else 0) + v * u * math.cos(a) * math.cos(b), y + v * u * math.cos(a) * math.sin(b), z + v * u * math.sin(a)), pitch, yaw))
        flight.batch_update_instances_transforms(0, out, True, True, False); out = []
        for x, y, z, at, k, spin in falls: u = max(0., t - at); g = 14 + 30 * k; h = max(g, z - 160 * u - 620 * u * u) if u else z; out.append(unreal.Transform(location=V(x + 230 * u, y, h if u else -900), rotation=R(200 * spin[0] * u, 200 * spin[1] * u, 200 * spin[2] * u), scale=V(k, k, k)))
        rocks.batch_update_instances_transforms(0, out, True, True, False); (t >= 1.12 and not went[0]) and ([d.activate(True) for d in dust], went.__setitem__(0, True)); [p.at((t - a) * .8, (50, y, 112 + y * .3)) for p, a, y in zip(sparks, (.12, .51, .9), (-14, 12, -4))]; s.camera(mix((330, -190, 58), (280, -150, 66), t / length), (-40, 10, 122), 50, stop=4., roll=-4 + 3 * t, shake=2.5 + 12 * math.exp(-abs(t - 1.25) * 3.2), t=t * 2)
    return shot


def b_yuz(s, length):
    """Kamera önünden geri geri çekilir; durur, dizgine bakar, adını söyler."""
    s.reins.set_actor_hidden_in_game(False); s.show("Battal", "Offhand", False)
    def shot(t, first):
        x0 = march(s, -170, t); s.face("Battal", "battal", t - .25, joined(scaled(SAD, .75), blink(t, .7, 3.5, 5.0, 6.6, 8.4))); head = s.parts["Battal"]["Body"].get_socket_location("head") - V(x0, 0, 0); s.aim = head if first or getattr(s, "aim", None) is None else s.aim + (head - s.aim) * .045; x, y, z = x0 + s.aim.x, s.aim.y, s.aim.z; walk = 1 - ease((t - 3.) / .9); down = ease((t - 3.5) / 1.2) * (1 - ease((t - 5.9) / .8)); near = ease((t - 5.9) / 1.6); far = 146 + 20 * walk + 26 * down - 40 * near; a = (x + far, 44 - 16 * near, z - 14 + 4 * walk - 4 * down); aim = (x + 4 * down, y - 5 * down, z - 1 - 21 * down); s.camera(a, aim, 31 + 5 * down, focus=(V(*a) - V(x + 9, y, z)).length(), stop=1.8 + .8 * down, shake=.5 + 1.3 * walk, t=t)
    return shot

# ---------- göğün yarılması
def gok(s):
    dome(s, Ufuk=(.040, .024, .022), Tepe=(.014, .016, .024), Glow=(1., .30, .09), GlowDir=(-1., 0., .05), GlowPower=.45, Pus=(.034, .020, .017), StarDir=(-1., 0., .62), StarSize=.17, CloudPower=3.2, Turn=.35); s.sky(.8); s.fog(.012, (.012, .008, .008), volume=1.); s.grade(.2, bloom=1.5); s.mesh("ToprakKoy"); s.mesh("SurDuvar", (-1500, -900, 0)); [s.mesh("KuruAgac%d" % k, at, 70 * k, 1.5) for k, at in ((1, (-700, -640, 0)), (2, (-900, 620, 0)), (3, (-1500, 120, 0)))]; s.beam = s.light("spot", (-3200, 0, 2600), (1., .76, .40), 0, 9000, (0, 0, 0), cone=(20, 40), size=80, haze=5.); cloud(s, "kor", (-500, 0, 500), (16, 16, 11), Wind=(-30, 0, 160), Amount=.8)


def yarik(s, length):
    def shot(t, first):
        k = ease((t - .15) / 2.2); s.dome.set_scalar_parameter_value("StarOpen", min(1., .02 + k)); s.dome.set_scalar_parameter_value("StarSize", .07 + .16 * k + .5 * ease((t - 2.2) / .8) ** 2); s.dome.set_scalar_parameter_value("StarCrack", .35); s.dome.set_scalar_parameter_value("StarPower", .22 + .30 * k + 9 * ease((t - 2.35) / .6) ** 3); s.beam.set_intensity(9000 * k); s.camera((330, 0, 70), (-1000, 0, 620 + 90 * k), 74 - 10 * k, stop=8, focus=3000, shake=2 + 12 * k, t=t * 2)
    return shot


def kesif(s, length):
    """Yalnız deneme: meydanın dört yönü."""
    def shot(t, first): a = math.radians((0, 60, 120, 152, 200, 250, 300, 330)[min(7, int(round(t * 24)) // 10)]); s.camera((-500 * math.cos(a), -500 * math.sin(a), 110), (600 * math.cos(a), 600 * math.sin(a), 330), 62, stop=16)
    return shot


def deneme_seti(s):
    """Yalnız deneme: yan yana alevler."""
    s.mesh("/Engine/BasicShapes/Plane", scale=80, skin="/Game/Arena/Scan/MI_joint_sand"); s.sky(.6); s.grade(0.); s.sun(-40, 200, (.5, .6, 1.), 1.); s.actor("Keloglan", (0, -1500, 0)); s.note(" ".join(sorted("%s=%s" % (n, "/".join(sorted({c.get_material(i).get_name() for i in range(c.get_num_materials()) if c.get_material(i)}))) for n, c in s.parts["Keloglan"].items())))
    for k, (kind, size, y) in enumerate((("Grid3D_Gas_Fire", 1., -1050), ("Grid3D_Gas_Fire", 2., -600), ("Grid3D_Gas_Fire", 3., 0), ("Grid2D_Gas_SmokeFire", 2., 500), ("Grid2D_Gas_SmokeFire", 4., 1100), ("Grid2D_Gas_MovingFire", 2., 1700))): s.fire(kind, (0, y, 0), size, 90 if "2D" in kind else 0)


def deneme(s, length):
    G, state = unreal.GameplayStatics, dict(k=0)
    named = lambda n: [a for a in G.get_all_actors_of_class(s.world, unreal.StaticMeshActor) if a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == n]
    steps = [(.6, lambda: [a.set_actor_hidden_in_game(True) for a in named("Sphere")]), (1.0, lambda: [a.destroy_actor() for a in G.get_all_actors_of_class(s.world, unreal.ExponentialHeightFog)]), (1.4, lambda: [a.set_actor_hidden_in_game(True) for a in named("Tanecik")]), (1.8, lambda: [a.destroy_actor() for a in G.get_all_actors_of_class(s.world, unreal.SkyLight)]), (2.2, lambda: [a.destroy_actor() for a in G.get_all_actors_of_class(s.world, unreal.PostProcessVolume)])]
    steps = []
    def shot(t, first):
        while state["k"] < len(steps) and t > steps[state["k"]][0]: steps[state["k"]][1](); state["k"] += 1
        s.camera((980, 330, 160), (-300, -100, 200), 60, stop=16)
    return shot


def deneme_seti(s):
    koy(s); s.all = [a for a in unreal.GameplayStatics.get_all_actors_of_class(s.world, unreal.StaticMeshActor)]; [put(a.static_mesh_component, affect_distance_field_lighting=False) for a in s.all if a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name().startswith("Toprak")]; s.fire("Grid3D_Gas_Fire", (-420, -620, 0), 1.); s.fire("Grid3D_Gas_Fire", (-150, -420, 0), 1.); s.fire("Grid3D_Gas_Fire", (-700, 60, 0), 1.6)


# ---------- Türk Arena: gece Galata
SEA = 152.                                                                                  # denize ve göğün kapısına bakan yön; kare hesapları buna göre: d ileri, r sağ


def at(d, r, z=0., yaw=SEA): a = math.radians(yaw); return (d * math.cos(a) - r * math.sin(a), d * math.sin(a) + r * math.cos(a), z)


SPOT = dict(Battal=at(165, 0), Keloglan=at(-85, -190), Hoca=at(-85, 190)); LOOK = dict(Battal=SEA + 180, Keloglan=SEA + 66, Hoca=SEA - 66)          # üçü ortaya bakar
AWAY = (0, 0, -4000)


def meydan(s):
    G = unreal.GameplayStatics; every = lambda kind: list(G.get_all_actors_of_class(s.world, kind))
    for kind in (unreal.DirectionalLight, unreal.SkyLight, unreal.ExponentialHeightFog, unreal.PostProcessVolume): [a.destroy_actor() for a in every(kind)]
    for a in every(unreal.StaticMeshActor):
        if a.actor_has_tag("Sky"): a.destroy_actor()
    for a in every(unreal.PointLight): c = a.light_component; c.set_intensity(34 * GAIN); c.set_light_color(unreal.LinearColor(1., .45, .15)); put(c, attenuation_radius=1900., volumetric_scattering_intensity=1.2, cast_shadows=True)
    dome(s, Ufuk=(.030, .034, .050), Tepe=(.008, .012, .024), Glow=(1., .55, .20), GlowDir=(-.88, .47, .02), GlowPower=.18, GlowTight=6., Pus=(.022, .024, .034), StarDir=(-.80, .42, .55), StarOpen=.9, StarSize=.10, StarCrack=.12, StarPower=.07, CloudPower=2.4, Turn=.7); s.sky(1.3, (.72, .84, 1.)); s.fog(.030, (.0050, .0058, .0088), volume=1.5, tint=(.93, .96, 1.), scatter=.6); s.grade(.1, warm=(1.05, 1., .93), cold=(.86, .97, 1.14), extra=dict(ambient_occlusion_intensity=.6))
    s.sun(-32, -28, (.42, .60, 1.), 2.6, haze=.8); s.gold = cloud(s, "altin", (0, 0, 330), (14, 14, 6.5), Amount=.30)[1]; cloud(s, "kul", (0, 0, 260), (12, 12, 5.5), Amount=.3, Size=.45); s.idle = {}
    for who in SPOT: s.actor(who, SPOT[who], LOOK[who])


def stand(s, **where):
    """Çekimdeki dövüşçüler: ad=(yer, yön); verilmeyen sahneden çıkar."""
    s.run_part = None
    for who in SPOT:
        if who in where: s.place(who, *where[who]); s.mode.settle(s.cast[who])
        else: s.place(who, AWAY, 0)
    s.show("Keloglan", "Weapon", True); s.show("Hoca", "Weapon", True); s.show("Battal", "Weapon", True); s.show("Battal", "Offhand", True); s.show("Hoca", "Offhand", False)


def hoca_holds(s, name, cane=False): ladle(s, name); s.show("Hoca", "Offhand", True); s.show("Hoca", "Weapon", cane)


def rig(s, yaw=SEA, gold=620., key=26., cool=30., at_=(0, 0)):
    """Çekimin ışığı: arkadan altın kenar, önden yumuşak ana ışık, yandan soğuk dolgu. yaw kameranın baktığı yön."""
    o = lambda d, r, z: tuple(p + q for p, q in zip(at(d, r, z, yaw), (at_[0], at_[1], 0))); aim = (at_[0], at_[1], 110); s.light("spot", o(640, 150, 620), (1., .70, .36), gold, 1700, aim, cone=(18, 34), size=30, haze=.9); s.light("rect", o(-250, -230, 235), (1., .80, .62), key, 1000, aim, size=130, haze=0); s.light("rect", o(-120, 330, 210), (.46, .64, 1.), cool, 1000, aim, size=130, haze=0)


def part(s, k):
    """Çekim içinde kesme: k değişince görüntü geçmişi sıfırlanır."""
    if getattr(s, "run_part", None) != k: s.run_part = k; s.mode.cut(); return True
    return False


class Shine:
    """Işık sütunu ya da yere yayılan halka."""
    def __init__(self, s, color=(1., .72, .36), hard=2.4): self.part = s.many("/Engine/BasicShapes/Cylinder", [((0, 0, -9000), R(), 1)], HOME + "/Dunya/M_Isin", False); self.m = self.part.create_dynamic_material_instance(0); self.m.set_vector_parameter_value("Renk", unreal.LinearColor(*color, 1)); self.m.set_scalar_parameter_value("Sert", hard)
    def at(self, place, radius, height, power): self.part.update_instance_transform(0, unreal.Transform(location=V(place[0], place[1], place[2] + height / 2), rotation=R(), scale=V(radius / 50, radius / 50, height / 100)), True, True, True); self.m.set_scalar_parameter_value("Guc", max(0., power) * GAIN)


jolt = lambda t, *hits: sum(math.exp(-(t - h) * 5) for h in hits if t >= h)                 # vuruşta kameranın sarsılması
FALL = ("Keloglan", 0.), ("Hoca", .42), ("Battal", .84)                                     # ışıkların yere değdiği anlar


def landed(s, who, t):
    """Her biri kendi gibi düşer: Keloğlan sırtüstü, Hoca kavuğunu tutarak ayakta, Battal tek diz üstünde."""
    if who == "Keloglan": s.pose(who, MOVE(who, "Ko"), 1.55)
    elif who == "Hoca": s.pose(who, MOVE(who, "Dodge"), .10 + .10 * ease(t / 1.6))
    else: s.pose(who, "AS_Battal_Kalk", min(.35, t * .2))


def m_dusus(s, length):
    stand(s, **{w: (SPOT[w], LOOK[w]) for w in SPOT}); rig(s, gold=300); beams = [Shine(s) for _ in FALL]; rings = [Shine(s, (1., .72, .36), 1.2) for _ in FALL]; blow = [s.fire("Grid3D_Gas_DustExplosion", (SPOT[w][0], SPOT[w][1], 4), .8, on=False) for w, _ in FALL]; went = set(); flash = [s.light("point", (SPOT[w][0], SPOT[w][1], 170), (1., .74, .42), 0, 2600, haze=3.) for w, _ in FALL]
    def shot(t, first):
        for k, (who, when) in enumerate(FALL):
            u = t - when - .02; on = u >= 0; s.place(who, SPOT[who] if on else AWAY, LOOK[who]); landed(s, who, max(0, u)); s.face(who, mood=PAIN); p = SPOT[who]; (on and k not in went) and (went.add(k), blow[k].activate(True)); beams[k].at(p, 95 * math.exp(-max(0, u) * 1.6) + 6, 9000, 1.5 * math.exp(-u * 1.7) if on else 0); rings[k].at((p[0], p[1], 1), 40 + 620 * (1 - math.exp(-2.6 * max(0, u))), 30, .9 * math.exp(-u * 3.) if on else 0); flash[k].set_intensity(260 * math.exp(-u * 4.5) if on else 0)
        s.dome.set_scalar_parameter_value("StarPower", .07 + .16 * jolt(t, 0, .42, .84)); s.camera(mix(at(-800, -70, 62), at(-690, -40, 74), t / length), at(120, 0, 215 - 55 * ease(t / length)), 52, stop=5.6, focus=780, shake=2 + 16 * jolt(t, .02, .44, .86), t=t * 2)
    return shot


def m_kel(s, length):
    """Yerde sırtüstü; gözünü açar, dirseğinin üstünde doğrulur."""
    stand(s, **{w: (SPOT[w], LOOK[w]) for w in SPOT}); s.dome.set_scalar_parameter_value("StarPower", .07); p, yaw = SPOT["Keloglan"], LOOK["Keloglan"]; o = lambda d, r, z: tuple(a + b for a, b in zip(at(d, r, z, yaw), p)); s.light("rect", o(-60, 130, 210), (1., .78, .52), 9, 700, o(-130, 0, 20), size=90, haze=0); s.light("spot", o(-420, -160, 330), (.50, .68, 1.), 330, 1200, o(-40, 0, 30), cone=(18, 34), size=30, haze=.6)
    def shot(t, first):
        s.pose("Keloglan", MOVE("Keloglan", "Ko"), 1.55); landed(s, "Battal", 9); landed(s, "Hoca", 9); wake = ease((t - .42) / .14); k = ease((t - .6) / .8); s.face("Keloglan", mood=joined(scaled(PAIN, .8 * (1 - k)), scaled(AWE, .9 * wake * (1 - k)), scaled(SAD, .8 * k), dict(eyeBlinkL=.95 * (1 - wake), eyeBlinkR=.95 * (1 - wake)))); h = s.parts["Keloglan"]["Body"].get_socket_location("head"); f = at(34 - 8 * t, 9, 0, yaw); a = (h.x + f[0], h.y + f[1], h.z + 104 - 13 * t); s.camera(a, (h.x + f[0] * .12, h.y + f[1] * .12, h.z), 33, focus=93 - 13 * t, stop=2.6, roll=7 - 5 * t, shake=.9, t=t)   # tepeden: gözleri açılır
    return shot


def m_yuz(who, dist, side, z, clip, start, rate, mood):
    """Meydanda tek kişilik yakın çekim."""
    def made(s, length):
        stand(s, **{w: (SPOT[w], LOOK[w]) for w in SPOT}); p, yaw = SPOT[who], LOOK[who]; o = lambda d, r, h: tuple(a + b for a, b in zip(at(d, r, h, yaw), p)); s.light("rect", o(190, 150, 190), (1., .78, .54), 24, 800, o(0, 0, 110), size=90, haze=0); s.light("spot", o(-430, -190, 380), (.50, .68, 1.), 420, 1300, o(0, 0, 110), cone=(18, 34), size=30, haze=.6); s.light("rect", o(60, -220, 150), (1., .52, .20), 9, 800, o(0, 0, 110), size=90, haze=0)
        def shot(t, first):
            k = ease((t - .3) / 1.); s.pose(who, clip, start + rate * t); [landed(s, w, 9) for w in SPOT if w != who and w != "Keloglan"]; (who != "Keloglan") and s.pose("Keloglan", MOVE("Keloglan", "Ko"), .7); s.face(who, mood=joined(scaled(PAIN, .6 * (1 - k)), scaled(mood, k))); h = s.parts[who]["Body"].get_socket_location("head"); s.aim = h if first or s.aim is None else s.aim + (h - s.aim) * .08; f = at(dist, side, 0, yaw); a = (s.aim.x + f[0], s.aim.y + f[1], s.aim.z + z); s.camera(a, (s.aim.x, s.aim.y, s.aim.z - 2), 34, focus=(V(*a) - h).length() - 9, stop=2., shake=.9, t=t)
        return shot
    return made


def m_ucu(s, length):
    """Üçü birbirine döner, ayağa kalkar; kamera çevrelerinde yükselir."""
    stand(s, **{w: (SPOT[w], LOOK[w]) for w in SPOT}); rig(s, gold=700, key=20, cool=34)
    def shot(t, first):
        s.pose("Battal", "AS_Battal_Dogrul", 1.55 + t * 1.05); s.pose("Keloglan", "AS_Keloglan_Dogrul", 1.35 + t * 1.1); s.pose("Hoca", "AS_Hoca_Ic", .2 + t * .3); [s.face(w, mood=joined(scaled(PAIN, .5 * (1 - ease(t / 2.4))), WEARY)) for w in SPOT]; k = ease(t / length); y = SEA - 17 + 34 * k; s.camera(at(-640 + 60 * k, 0, 52 + 40 * k, y), (0, 0, 122), 44, stop=4.5, focus=600, shake=1., t=t); s.dome.set_scalar_parameter_value("StarPower", .07 + .05 * math.sin(t * 2))
    return shot


WEARY = dict(browRaiseInL=.55, browRaiseInR=.55, browLateralL=.35, browLateralR=.35, mouthCornerDepressL=.30, mouthCornerDepressR=.30, eyeSquintInnerL=.25, eyeSquintInnerR=.25, eyeBlinkL=.10, eyeBlinkR=.10)
MOUTH = dict(Keloglan=(13, -5.5), Hoca=(15, -6), Battal=(14, -5.5))                         # ağzın yeri: baş kemiğinden ileri, yukarı


def sigh_face(who, t):
    """İç çekerken yüz: burun açılır, sonra ağız aralanır, göz kapakları düşer."""
    full, empty = plan.breath(who.lower(), t); blow = max([0.] + [math.sin(math.pi * min(1., max(0., (t - a - plan.IN - .15) / (plan.OUT * .85)))) for a in plan.SIGHS[who.lower()]])
    return dict(noseNostrilDilateL=.8 * full, noseNostrilDilateR=.8 * full, jawOpen=.05 * full + .17 * blow, mouthFunnelUL=.22 * blow, mouthFunnelUR=.22 * blow, mouthFunnelDL=.22 * blow, mouthFunnelDR=.22 * blow, eyeBlinkL=.32 * empty, eyeBlinkR=.32 * empty, browRaiseInL=.3 * full, browRaiseInR=.3 * full)


class Vapor:
    """Soğukta görünen nefes: verilen anlarda ağızdan çıkıp büyüyen üç buğu."""
    def __init__(self, s, who, power=1., when=()):
        self.s, self.who, self.power, self.when, self.puffs = s, who, power, when, []
        for k in range(3): one = s.mesh("/Engine/BasicShapes/Plane", (0, 0, -900), 0, .1, HOME + "/Dunya/M_Nefes", shadow=False); m = s.dynamic(one); m.set_scalar_parameter_value("Tohum", .37 * k + .11 * len(who)); self.puffs.append((one, m, .32 * k)); one.static_mesh_component.set_visibility(False)
    def at(self, t):
        head = self.s.parts[self.who]["Body"].get_socket_location("head"); far, up = MOUTH[self.who]; eye = self.s.lens.get_actor_location(); ahead = at(1, 0, 0, self.s.cast[self.who].get_actor_rotation().yaw)
        for k, (one, m, late) in enumerate(self.puffs):
            u = max([-1.] + [t - a - late for a in self.when if t >= a + late]); on = 0 <= u < 2.6; one.static_mesh_component.set_visibility(on)
            if not on: continue
            r = far + 26 * (1 - math.exp(-1.7 * u)); p = V(head.x + ahead[0] * r, head.y + ahead[1] * r, head.z + up - 1.5 * k + 5.5 * u); size = (7 + 30 * (1 - math.exp(-1.3 * u))) / 50; one.set_actor_location_and_rotation(p, unreal.MathLibrary.make_rot_from_z(eye - p), False, True); one.set_actor_scale3d(V(size, size, size)); m.set_scalar_parameter_value("Guc", self.power * GAIN * .42 * ease(u / .18) * math.exp(-1.5 * u) * (1 - .18 * k))


# ---------- kazan: savaşmazlar. Gökten Hoca'nın kazanı düşer; üçü kaybından kalanı içine bırakır ve maya bu kez tutar.
NEAR = dict(Battal=at(66, 0), Keloglan=at(-33, -57), Hoca=at(-33, 57)); INTO = dict(Battal=SEA + 180, Keloglan=SEA + 60, Hoca=SEA - 60)          # üçü kazanın başında
JOY = dict(mouthCornerPullL=.42, mouthCornerPullR=.42, eyeSquintInnerL=.25, eyeSquintInnerR=.25, eyeCheekRaiseL=.35, eyeCheekRaiseR=.35)
FIRE = (1., .68, .30)                                                                       # mayanın ışığı


def local(who): p, yaw = NEAR[who], INTO[who]; return lambda d, r, h: tuple(a + b for a, b in zip(at(d, r, h, yaw), p))


class Pot:
    """Ortadaki kazan ve içindeki ışık."""
    def __init__(self, s):
        self.s = s; self.one = s.mesh(PROP("Hoca", "HocaKazan")); torn(self.one); b = self.one.static_mesh_component.static_mesh.get_bounds(); self.high = b.box_extent.z - b.origin.z; self.lamp = s.light("point", (0, 0, self.high + 8), FIRE, 0, 1500, size=9, haze=1.2); self.core = Shine(s, FIRE, .9); self.at()
    def at(self, z=0., tilt=0., way=0., yaw=25.): self.one.set_actor_location_and_rotation(V(0, 0, z + self.high), R(tilt * math.cos(way), yaw, tilt * math.sin(way)), False, True)
    def glow(self, power, color=None): self.lamp.set_intensity(power); color and self.lamp.part.set_light_color(unreal.LinearColor(*color)); self.core.at((0, 0, self.high - 13), 15, 13, min(1.2, power * .05))


def gather(s, who=None, key=20, rim=420, fill=9, side=1, close=1.):
    """Kazanın başında dururlar; who verilirse ışık onun yüzüne kurulur."""
    stand(s, **{w: (tuple(v * close for v in NEAR[w]), INTO[w]) for w in NEAR}); s.show("Battal", "Offhand", False); hoca_holds(s, "HocaKasik", True); [s.pose(w, "AS_%s_Kazan" % w, .2) for w in NEAR]
    if who: o = local(who); s.light("rect", o(165, 150 * side, 200), (1., .77, .52), key, 800, o(0, 0, 140), size=100, haze=0); s.light("spot", o(-430, -190 * side, 380), (.50, .68, 1.), rim, 1300, o(0, 0, 120), cone=(18, 34), size=30, haze=.5); s.light("rect", o(80, -220 * side, 150), (.46, .62, 1.), fill, 800, o(0, 0, 130), size=120, haze=0)
    return Pot(s)


def n_kazan(s, length):
    """Gökten bir kazan düşer; taşta zıplar, sallanır, tam ortalarında durur."""
    stand(s, **{w: (SPOT[w], LOOK[w]) for w in SPOT}); rig(s, gold=560, key=22, cool=30); pot = Pot(s); spark = Burst(s, "kivilcim", (0, 0, 5), .07, Size=.35); flash = s.light("point", (0, 0, 40), (1., .74, .42), 0, 1200, haze=1.); s.gold.set_scalar_parameter_value("Amount", .12); HIT = .46
    def shot(t, first):
        [(s.pose(w, "AS_%s_Ic" % w, .15 + .12 * t), s.face(w, mood=joined(scaled(SAD, .7), scaled(AWE, .5 * ease((t - .5) / .3))))) for w in SPOT]; u = t - HIT
        if u < 0: pot.at(560 * (1 - (t / HIT) ** 2), 14, 1., 60 * t)
        else: hop = max(0., 11 * math.sin(math.pi * u / .24)) if u < .24 else max(0., 3.2 * math.sin(math.pi * (u - .24) / .14)) if u < .38 else 0.; k = math.exp(-2.9 * u); pot.at(hop + 5.5 * k * abs(math.cos(10 * u)) * (u > .3), 17 * k * math.cos(10 * u), 1. + 5.5 * u, 28 + 70 * (1 - math.exp(-2.2 * u)))
        spark.at(u * .7); flash.set_intensity(110 * math.exp(-u * 9) if u >= 0 else 0); s.camera(mix(at(-250, -58, 22), at(-222, -50, 26), t / length), (0, 0, 34), 44, stop=2.4, focus=236, shake=.8 + 9 * jolt(t, HIT, HIT + .24), t=t * 1.5)
    return shot


def n_dizgin(s, length):
    """Battal dizgini kazanın üstüne uzatır, parmakları açılır. Kamera düşen dizginle birlikte kazana iner."""
    pot = gather(s, "Battal", side=-1); [s.place(w, AWAY, 0) for w in ("Keloglan", "Hoca")]; reins = s.mesh("Dizgin"); torn(reins); c = reins.static_mesh_component; c.set_material(2, c.get_material(1)); o = local("Battal"); yaw = INTO["Battal"]; state = dict(drop=None); LET = 1.02
    def shot(t, first):
        s.pose("Battal", "AS_Battal_Ver", t + .12); s.face("Battal", mood=joined(SAD, blink(t, .35, 1.75), scaled(PAIN, .25 * ease((t - .9) / .3)))); hand, _ = hands(s, "Battal"); q = at(6, 1, -3, yaw); grip = V(hand.x + q[0], hand.y + q[1], hand.z + q[2]); u = t - LET
        if u >= 0 and state["drop"] is None: state["drop"] = grip
        p = grip if u < 0 else state["drop"]; fall = 0. if u < 0 else 215 * u * u; reins.set_actor_location_and_rotation(V(mix(p.x, 0, ease(u / .55)), mix(p.y, 0, ease(u / .55)), p.z - fall), R(4 * math.sin(t * 5) + 40 * max(0, u), yaw + 78 + 30 * max(0, u), 4 * math.sin(t * 2.7)), False, True); reins.set_actor_hidden_in_game(p.z - fall < pot.high * .35)
        k = ease((t - LET - .06) / .62); s.camera(mix(o(168, -56, 116), o(156, -48, 108), k), mix(o(22, -2, 139), o(62, 0, pot.high + 12), k), 48, focus=mix(138, 122, k), stop=2.2, shake=.7, t=t)
    return shot


def n_yazma(s, length):
    """Keloğlan avucunu açar: yazmanın son ışığı yüzünü aydınlatır, kazana süzülür."""
    pot = gather(s, "Keloglan", 13, side=1); [s.place(w, AWAY, 0) for w in ("Battal", "Hoca")]; o = local("Keloglan"); yaw = INTO["Keloglan"]; seed, skin = cloud(s, "ay", (0, 0, -500), (.09, .09, .08), Amount=0., Size=.16); skin.set_scalar_parameter_value("Power", skin.get_scalar_parameter_value("Power") * .4); lamp = s.light("point", (0, 0, -500), (.50, .72, 1.), 0, 420, size=4, haze=.5); GO = 1.55
    def shot(t, first):
        s.pose("Keloglan", "AS_Keloglan_Ver", t + .1); hand, _ = hands(s, "Keloglan"); q = at(8.5, 3.5, 6.5, yaw); a = (hand.x + q[0], hand.y + q[1], hand.z + q[2]); k = ease((t - GO) / .75); bend = math.sin(math.pi * k); b = (0, 0, pot.high - 4); side = at(0, 9 * bend, 7 * bend, yaw); p = tuple(mix(x, y, k) + z for x, y, z in zip(a, b, side)); shine = .18 + .82 * ease((t - .30) / .45); sink = 1 - .75 * ease((t - GO - .75) / .35)
        seed.set_actor_location(V(*p), False, True); skin.set_scalar_parameter_value("Amount", .035 * (1 + 2.2 * math.sin(math.pi * k)) * shine * sink); lamp.part.get_owner().set_actor_location(V(p[0], p[1], p[2] + 9 * (1 - k) + 2), False, True); lamp.set_intensity((1.0 + .15 * math.sin(t * 9)) * shine * sink * (1 + 1.4 * k)); s.face("Keloglan", mood=joined(scaled(SAD, .95), scaled(AWE, .25 * shine), blink(t, .2, 2.0)))
        j = ease((t - GO - .1) / .7); s.camera(mix(o(146, 44, 128), o(140, 38, 106), j), mix(o(24, -4, 139), (p[0], p[1], p[2] + 9), ease((t - GO + .05) / .40)), 41, focus=mix(116, 104, j), stop=2., shake=.6, t=t)
    return shot


def n_maya(s, length):
    """Hoca son kaşığı döker, başını kaldırır: 'Ya... tutarsa?'"""
    pot = gather(s, "Hoca", 19, side=-1); [s.place(w, AWAY, 0) for w in ("Battal", "Keloglan")]; o = local("Hoca"); heap = s.mesh("/Engine/BasicShapes/Sphere", (0, 0, -500), scale=.05, skin=HOME + "/Dunya/MI_film_yogurt"); drops = [s.mesh("/Engine/BasicShapes/Sphere", (0, 0, -500), scale=.02, skin=HOME + "/Dunya/MI_film_yogurt") for _ in range(4)]; steam = Vapor(s, "Hoca", 1.2, (1.72, 3.2))
    def shot(t, first):
        s.pose("Hoca", "AS_Hoca_Ver", t + .15); k = ease((t - 1.6) / .5); s.face("Hoca", "tutarsa", t - 1.6, joined(scaled(SAD, .7 * (1 - .4 * k)), scaled(AWE, .30 * k), scaled(JOY, .35 * ease((t - 2.9) / .6)), blink(t, .5, 1.35, 4.2))); tip = s.parts["Hoca"]["Body"].get_socket_transform("hand_l").transform_location(V(7, -3.6, -38)); left = 1 - ease((t - .5) / .6); heap.set_actor_location(tip, False, True); heap.set_actor_scale3d(V(.048 * left + .001, .048 * left + .001, .022 * left + .001))
        for d, when in zip(drops, (.55, .72, .92, 1.15)): u = t - when; fall = tip.z - 3 - 490 * u * u if u > 0 else tip.z - 3; d.set_actor_location(V(tip.x, tip.y, fall if fall > pot.high * .4 else -500), False, True); g = .019 if u > 0 else .0001; d.set_actor_scale3d(V(g, g, g * 1.5))
        j = ease((t - 1.05) / .75); s.camera(mix(o(196, -58, 92), o(128 - 10 * ease((t - 1.8) / 2.6), -40, 136), j), mix((tip.x, tip.y, (tip.z + pot.high) * .5 + 8), o(9, 0, 151), j), 44 - 12 * j, focus=mix(140, 120, j), stop=2., shake=.6, t=t); steam.at(t)
    return shot


def n_icten(s, length):
    """Kazanın içinden: üçü eğilmiş bakar. Karanlık... Sonra yüzlerine altın bir ışık vurur."""
    pot = gather(s, close=.88); s.show("Hoca", "Offhand", False); o = lambda d, r, z: at(d, r, z); [s.light("spot", o(d, r, 420), (.50, .68, 1.), 210, 1300, o(0, 0, 130), cone=(18, 34), size=30, haze=.4) for d, r in ((-330, -240), (330, 240))]; s.light("rect", o(0, 0, 420), (.46, .62, 1.), 5, 900, o(0, 0, 100), size=200, haze=0); s.gold.set_scalar_parameter_value("Amount", .10); pot.core.at((0, 0, -9000), 1, 1, 0); up = s.light("spot", (0, 0, pot.high + 6), FIRE, 0, 700, (0, 0, 300), cone=(52, 76), size=10, haze=.3); rise = Burst(s, "altin", (0, 0, pot.high), .0, Size=.5); way = SEA + 120
    def shot(t, first):
        beat = .55 * math.exp(-((t - 1.18) / .09) ** 2); k = ease((t - 1.45) / 1.1); pot.lamp.set_intensity(5 * beat + 4.5 * k * (1 + .06 * math.sin(t * 17))); up.set_intensity(14 * beat + 24 * k * (1 + .08 * math.sin(t * 17)))
        for w, late in (("Hoca", 0.), ("Keloglan", .12), ("Battal", .22)): j = ease((t - 1.55 - late) / .7); s.pose(w, "AS_%s_Kazan" % w, t + .1); s.face(w, mood=joined(scaled(SAD, .9 * (1 - j)), scaled(AWE, j), scaled(JOY, (.9 if w == "Hoca" else .5) * ease((t - 2.2 - late) / .6)), blink(t, .7 + late, 2.3 + late)))
        a = at(0, 0, pot.high * .16); b = at(7, 0, 150, way); s.camera(a, b, 77, focus=125, stop=5., shake=.35 + 1.2 * beat, t=t)
    return shot


def n_isik(s, length):
    """Işık kazandan göğe yükselir, yıldız açılır; üçü başını kaldırır."""
    pot = gather(s); rig(s, gold=420, key=10, cool=26); beam, ring = Shine(s, FIRE), Shine(s, FIRE, 1.2)
    def shot(t, first):
        k = ease((t - .15) / 1.3); g = ease((t - .5) / 2.6); pot.glow(16 + 70 * k); beam.at((0, 0, pot.high - 6), 4 + 8 * k + 20 * g * g, 9000 * ease((t + .1) / .8) + 60, .4 + .7 * k + .9 * g * g); u = t - .35; ring.at((0, 0, 1), 30 + 760 * (1 - math.exp(-1.7 * max(0, u))), 26, .8 * math.exp(-u * 1.5) if u > 0 else 0); s.gold.set_scalar_parameter_value("Amount", .15 + .75 * g); s.dome.set_scalar_parameter_value("StarPower", .07 + .42 * g * g); s.dome.set_scalar_parameter_value("StarSize", .10 + .055 * g)
        [(s.pose(w, "AS_%s_Kazan" % w, 2.95 + t), s.face(w, mood=joined(scaled(AWE, .9), scaled(JOY, .5)))) for w in NEAR]; j = ease((t - .9) / 2.3); s.camera(mix(at(-455, 34, 62), at(-520, 20, 40), t / length), mix((0, 0, 112), at(420, 0, 372), j), 46 + 18 * j, stop=4., focus=460, shake=1 + 3.5 * k, t=t * 1.4)
    return shot


def saka(s, length):
    """Hoca ters çevirdiği kazanın üstünde; ötekiler arkasında dikilir, bakışıp iç çekerler. 3.35'te kepçe kazana vurur."""
    stand(s, Hoca=(at(0, 0), SEA + 180), Keloglan=(at(120, -98), SEA + 172), Battal=(at(140, 96), SEA + 188)); rig(s, gold=520, key=24, cool=26); cane = s.parts["Hoca"]["Weapon"]; rest = cane.get_editor_property("relative_location"); pot = s.parts["Hoca"]["Ground"]; pot.set_static_mesh(load(PROP("Hoca", "HocaKazanTers"))); torn(pot); s.show("Hoca", "Ground", True); s.dome.set_scalar_parameter_value("StarPower", .07)
    def shot(t, first): s.pose("Hoca", MOVE("Hoca", "Win"), t + .95); cane.set_relative_location(rest, False, True); cane.add_world_offset(V(0, 0, 7 * ease((t - 3.05) / .2) * (t < 3.35) * (1 - ease((t - 3.28) / .07))), False, True); s.face("Hoca", "saka", t - 1.2, joined(dict(mouthCornerPullL=.35, mouthCornerPullR=.35, browRaiseOuterL=.3), blink(t, .5, 2.9))); [(s.pose(w, "AS_%s_Ic" % w, k + t), s.face(w, mood=joined(WEARY, sigh_face(w, k + t), blink(k + t, k + 1.1, k + 2.6)))) for w, k in (("Keloglan", 14.8), ("Battal", 13.2))]; s.camera(mix(at(-350, -40, 92), at(-300, -34, 98), ease(t / length)), at(0, 0, 100), 44, stop=3.2, focus=300, shake=.5, t=t)
    return shot

# ---------- fragmanın adı
def yazi(s):
    """Karanlıkta altın harfler; arkadan vuran ışık harflerin arasından huzme huzme geçer."""
    dome(s, Ufuk=(.010, .008, .008), Tepe=(.003, .003, .005), Glow=(1., .4, .1), GlowPower=.0, Pus=(.006, .005, .005), CloudPower=1.2); s.sky(1.6, (1., .86, .70)); s.fog(.10, (.0030, .0022, .0018), falloff=.2, volume=1.5, scatter=.60); s.grade(0., bloom=1.1, vignette=.7, contrast=1.16); word = load(HOME + "/Dunya/BaslikTurk").get_bounds(); star = load(HOME + "/Dunya/BaslikYildiz").get_bounds(); wide = max(word.box_extent.y, word.box_extent.x) * 2; s.note("YAZI", word.origin, word.box_extent, star.origin, star.box_extent); k = 520 / wide; j = 330 / (max(star.box_extent.y, star.box_extent.z) * 2)
    s.word = s.mesh("BaslikTurk", (word.origin.x * k, word.origin.y * k, 100 - word.origin.z * k), 180, k); s.star = s.mesh("BaslikYildiz", (-170, 0, 100), 0, j); s.back = s.light("spot", (-620, 0, 128), (1., .62, .26), 0, 2600, (0, 0, 100), cone=(16, 30), size=26, haze=1.6); s.sweep = s.light("rect", (260, -500, 230), (1., .86, .64), 0, 1500, (0, 0, 100), size=110, haze=0); s.top = s.light("rect", (-60, 0, 420), (1., .70, .36), 0, 1200, (0, 0, 100), size=240, haze=0); s.front = s.light("rect", (960, 0, 70), (1., .66, .34), 0, 2400, (0, 0, 100), size=900, haze=0); cloud(s, "kor", (0, 0, 130), (6, 9, 4.5), Wind=(20, 14, 60), Amount=.8)


def ad(s, length):
    def shot(t, first): u = ease(t / .5); s.back.set_intensity(95 * u * (1 - .35 * ease((t - 3.4) / 1.2))); s.top.set_intensity(20 * u); s.front.set_intensity(190 * u); s.sweep.move((300, -620 + 1240 * ease((t - .4) / 3.0), 220), (0, -200 + 400 * ease((t - .4) / 3.0), 100)); s.sweep.set_intensity(26 * math.sin(math.pi * min(1, max(0, (t - .3) / 3.2)))); s.star.set_actor_rotation(R(0, 0, 9 * t), True); s.camera(mix((760, 0, 84), (690, 0, 92), ease(t / length * .9 + .05)), (0, 0, 100), 50, stop=5.6, shake=.4 + 9 * math.exp(-t * 6), t=t)
    return shot


PLACES = dict(yazi=yazi, dene=deneme_seti, meydan=meydan, koy=koy, gol=gol, sur=sur, gok=gok)
SHOTS = dict(ad=ad, deneme=deneme, m_kesif=kesif, m_dusus=m_dusus, m_kel=m_kel, m_hoca=m_yuz("Hoca", 118, -50, -8, MOVE("Hoca", "Dodge"), .12, .10, SAD), m_battal=m_yuz("Battal", 124, -40, -10, "AS_Battal_Kalk", .35, .62, SAD), m_ucu=m_ucu, n_kazan=n_kazan, n_dizgin=n_dizgin, n_yazma=n_yazma, n_maya=n_maya, n_icten=n_icten, n_isik=n_isik, saka=saka, k_genis=k_genis, k_vurus=k_vurus, k_yuz=k_yuz, k_yazma=k_yazma, h_genis=h_genis, h_vurus=h_vurus, h_kasik=h_kasik, h_yuz=h_yuz, b_genis=b_genis, b_vurus=b_vurus, b_yuz=b_yuz, y_kel=lit("Keloglan", ("AS_Keloglan_Birak", 2.4), 13), y_hoca=lit("Hoca", ("AS_Hoca_Su", 7.05), 19, 1.1, LAKE), y_battal=lit("Battal", ("AS_Battal_Yuru", 9.65), 18, 1.1, (7, 0, 0)), yarik=yarik)
