"""Art/moves.py'nin hesapladığı hareketleri Unreal animasyonu ve montajı yapar, DA_Keloglan'a bağlar. Açık editörde modül olarak çağrılır.
Büyük harfli ölçüler dövüşçüye göre değişir; öbür dövüşçüler kalip.moves ile kendi değerlerini verir (hoca.py)."""
import json
import math
import os
import unreal
import keloglan
import scan_kit as kit

LIB = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
HOME = keloglan.HOME + "/Hareket"
SKELETON = "/Game/Arena/Fighters/Ortak/Female/Medium/NormalWeight/Body/metahuman_base_skel"
SKIN = keloglan.HOME + "/Kostum/SKM_KeloglanTen"
HOLD = ("Ko", "Win", "Finisher")                                                          # bitince duruşa dönmez, son pozda kalır
BLEND = {"Light1": (.03, .16), "Light2": (.02, .16), "Light3": (.03, .2), "Heavy": (.05, .2), "S1": (.05, .16), "S2": (.05, .2), "Special": (.06, .2), "Dodge": (.04, .14), "Hit": (.02, .18), "Stun": (.12, .2), "Ko": (.05, .3), "Win": (.3, .3), "Intro": (0, .35), "Finisher": (.25, .3), "Select": (0, .3)}
PALM = (-7.0, 2.9, 22.0)                                                                  # değneğin ortasının sağ eldeki yeri
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "ara", "keloglan_hareket.json")
WEAPON, HAT, OFFHAND = "SM_KeloglanStaff", None, None                                      # sağ eldeki eşya, başlık, sol elden hiç düşmeyen eşya (yoksa None)
HANDS, FLOOR = {"Win": "SM_KeloglanApple", "S1": "SM_KeloglanSling"}, {}                    # hareket boyunca sol elde ve yerde duran eşyalar; None eli boşaltır
THROWN, SOUNDS = {}, {"Intro": "DegnekCevir", "Select": "SecKeloglan", "S1": "SapanDon", "S1Cast": "SapanAt"}                                                                   # hareketle rakibe fırlayan eşya; olay -> /Game/Arena/Sounds içindeki ses
TOSSED, COVERED = {}, ()                                                                  # hareket bitince elden atılan eşyanın hızı (ileri, sağa, yukarı cm/sn); kumaş altında kalan yüz modeli kemikleri
PANTS = 0.                                                                                # şalvarın alışılmıştan kalınlığı, cm
ROBE = 0.                                                                                 # dıştaki eteğin ağırlığı: 0 kumaş, 1 demir pullu zırh
MATES, SHOT = {}, None                                                                    # hareket -> (Blueprint yolu, animasyon, sırt yarıçapı, kalçadan aşağısı, ayak sesleri); tanıtım çekimi: ArenaShot alanları


def rig():
    """Kumaşın altı silinmiş gövdeye, asıl gövdenin düzeltme animasyonunu ve fizik varlığını verir."""
    src, skin = unreal.load_asset(keloglan.BUILT + "/Body/SKM_MHC_Keloglan_BodyMesh"), unreal.load_asset(SKIN)
    for key in ("post_process_anim_blueprint", "physics_asset"):
        skin.set_editor_property(key, src.get_editor_property(key))
    LIB.save_loaded_asset(skin); return [str(skin.get_editor_property(k)) for k in ("post_process_anim_blueprint", "physics_asset")]


def sequence(name, bones, clip):
    path = HOME + "/AS_Keloglan_" + name; skel = unreal.load_asset(SKELETON)
    if LIB.does_asset_exist(path): LIB.delete_asset(path)
    factory = unreal.AnimSequenceFactory(); factory.set_editor_property("target_skeleton", skel); seq = TOOLS.create_asset("AS_Keloglan_" + name, HOME, unreal.AnimSequence, factory); c = seq.controller; n = clip["frames"]; fps = 30                               # Unreal 30 karede sıkıştırır; 60 karelik kısa vuruşlar iki kat uzun yazılır, oyun süreye sığdırırken hızlandırır
    c.open_bracket(unreal.Text("Hareket"), False); c.set_frame_rate(unreal.FrameRate(fps, 1), False); c.set_number_of_frames(unreal.FrameNumber(n - 1), False); one = [unreal.Vector(1, 1, 1)] * n
    for i, bone in enumerate(bones):
        c.add_bone_curve(bone, False); c.set_bone_track_keys(bone, [unreal.Vector(*f[i]) for f in clip["t"]], [unreal.Quat(*f[i]) for f in clip["q"]], one, False)
    c.close_bracket(False); lib = unreal.AnimationLibrary; times = [i / float(fps) for i in range(n)]
    for key, values in clip["curves"].items():
        if max(map(abs, values)) > .001:
            lib.add_curve(seq, key, unreal.RawCurveTrackTypes.RCT_FLOAT, False); lib.add_float_curve_keys(seq, key, times, values)
    seq.set_retarget_source_asset(unreal.load_asset(SKIN)); seq.update_retarget_source_asset_data(); LIB.save_loaded_asset(seq); return seq


def montage(name, seq):
    path = HOME + "/AM_Keloglan_" + name
    if LIB.does_asset_exist(path): LIB.delete_asset(path)
    factory = unreal.AnimMontageFactory(); factory.set_editor_property("target_skeleton", unreal.load_asset(SKELETON)); factory.set_editor_property("source_animation", seq); made = TOOLS.create_asset("AM_Keloglan_" + name, HOME, unreal.AnimMontage, factory); fade = BLEND[name]
    for key, value in (("blend_in", fade[0]), ("blend_out", fade[1])):
        blend = made.get_editor_property(key); blend.set_editor_property("blend_time", value); made.set_editor_property(key, blend)
    if len(fade) > 2: made.set_editor_property("blend_out_trigger_time", fade[2])         # 0: hareket sonuna kadar oynar, son pozdan duruşa geçer
    made.set_editor_property("enable_auto_blend_out", name not in HOLD); LIB.save_loaded_asset(made); return made


def load(only=None):
    data = json.load(open(FILE)); done = {}
    for name, clip in data["clips"].items():
        if only and name not in only: continue
        seq = sequence(name, data["bones"], clip); done[name] = round(seq.get_play_length(), 3)
        if name in BLEND: montage(name, seq)
    return done


both = lambda name, value: {name + "L": value, name + "R": value}
four = lambda name, value: {name + side: value for side in ("UL", "UR", "DL", "DR")}
MOODS = {                                                                                   # yüz: (geçiş hızı, bakış kayması, MetaHuman ifade değerleri)
    "Idle": (6., .12, dict(mouthCornerPullL=.42, mouthCornerPullR=.12, mouthDimpleL=.30, eyeSquintInnerL=.22, eyeSquintInnerR=.20, browRaiseOuterL=.38, browRaiseInL=.10, browDownR=.22, eyeCheekRaiseL=.14)),
    "Strike": (22., .02, dict(both("browDown", .8), **both("browLateral", .4), **both("eyeSquintInner", .45), **both("noseWrinkle", .35), **both("mouthStretch", .30), **both("mouthLowerLipDepress", .35), **both("mouthUpperLipRaise", .22), **both("jawClench", .5), jawOpen=.15)),
    "Skill": (12., .05, dict(both("browDown", .4), **both("eyeWiden", .12), mouthCornerPullL=.45, mouthCornerPullR=.15, mouthDimpleL=.3, jawOpen=.08)),
    "Block": (18., .04, dict(both("browDown", .75), **both("browLateral", .3), **both("eyeSquintInner", .55), **both("eyeCheekRaise", .3), **four("mouthPress", .5), **both("jawClench", .6))),
    "Dodge": (22., .05, dict(both("browRaiseIn", .45), **both("browRaiseOuter", .5), **both("eyeWiden", .5), **four("mouthFunnel", .22), jawOpen=.14)),
    "Hit": (30., .0, dict(both("eyeBlink", .8), **both("browDown", .8), **both("browLateral", .5), **both("eyeCheekRaise", .7), **both("noseWrinkle", .6), **both("mouthStretch", .55), **both("mouthLowerLipDepress", .5), **both("mouthUpperLipRaise", .4), jawOpen=.32)),
    "Stun": (5., .6, dict(both("eyeBlink", .45), **both("eyeRelax", .5), **both("browRaiseIn", .6), **four("mouthFunnel", .15), jawOpen=.26)),
    "Ko": (6., .0, dict(both("eyeBlink", 1.), **both("eyeRelax", .6), **both("browRaiseIn", .2), jawOpen=.14)),
    "Win": (6., .15, dict(both("mouthCornerPull", .75), **both("mouthUpperLipRaise", .2), **both("eyeCheekRaise", .5), **both("eyeSquintInner", .35), **both("browRaiseOuter", .3), jawOpen=.16)),
    "Intro": (5., .10, dict(mouthCornerPullL=.75, mouthCornerPullR=.35, mouthDimpleL=.4, browRaiseOuterL=.75, browRaiseInL=.3, browDownR=.25, eyeSquintInnerR=.38, eyeSquintInnerL=.15, eyeCheekRaiseL=.3)),
    "Special": (8., .05, dict(both("mouthCheekBlow", .8), **both("browRaiseIn", .5), **both("browRaiseOuter", .6), **four("mouthPress", .35))),
    "Finisher": (6., .10, dict(both("eyeLookUp", .30), mouthCornerPullL=.6, mouthCornerPullR=.35, mouthDimpleL=.3, browRaiseOuterL=.5, browRaiseOuterR=.2)),
    "Select": (3., .04, dict(mouthCornerPullL=.85, mouthCornerPullR=.50, mouthDimpleL=.45, mouthUpperLipRaiseL=.15, browRaiseOuterL=.80, browRaiseInL=.35, browDownR=.35, eyeSquintInnerR=.60, eyeCheekRaiseR=.55, eyeBlinkR=.30, eyeCheekRaiseL=.25, jawOpen=.06)),          # sağ gözü kısık, göz kırpar gibi
}


def props(folder):
    """Sol eldeki elma ve sapan (Art/keloglan_props.py)."""
    kit.instance("apple_skin", kit.LIB.load_asset(kit.SCAN + "/M_Plain"), Color=(.40, .028, .016), Roughness=.27, Specular=.5)
    return {name: kit.model(folder + "/" + name + ".glb", keloglan.HOME + "/Kostum", "SM_" + name, False) for name in ("KeloglanApple", "KeloglanSling")}


def look():
    """Oyunun okuduğu görünüm dosyası: karakter, değnek, döngüler ve montajlar."""
    path = "/Game/Arena/Fighters/DA_Keloglan"; data = json.load(open(FILE))["clips"]; thing = lambda n: n and unreal.load_asset(keloglan.HOME + "/Kostum/" + n)
    if LIB.does_asset_exist(path): made = unreal.load_asset(path)
    else:
        factory = unreal.DataAssetFactory(); factory.set_editor_property("data_asset_class", unreal.FighterLook); made = TOOLS.create_asset("DA_Keloglan", "/Game/Arena/Fighters", unreal.FighterLook, factory)
    made.set_editor_property("visual_class", LIB.load_blueprint_class(keloglan.BUILT + "/BP_Keloglan")); made.set_editor_property("weapon", thing(WEAPON)); made.set_editor_property("weapon_offset", unreal.Transform(location=unreal.Vector(*PALM), rotation=unreal.Rotator(0, 0, 0))); made.set_editor_property("hide_hat", HAT is None); made.set_editor_property("hat_offset", unreal.Transform()); made.set_editor_property("offhand_offset", unreal.Transform()); made.set_editor_property("hat", thing(HAT) if HAT else None); made.set_editor_property("offhand", thing(OFFHAND) if OFFHAND else None); loops = {}
    for name, clip in data.items():
        if clip.get("loop"):
            one = unreal.ArenaLoop(); one.set_editor_property("clip", unreal.load_asset(HOME + "/AS_Keloglan_" + name)); one.set_editor_property("speed", float(clip.get("speed", 0.))); one.set_editor_property("cycles", int(clip.get("cycles", 1))); loops[name] = one
    made.set_editor_property("loops", loops); made.set_editor_property("moods", {name: mood(*plan) for name, plan in MOODS.items()}); made.set_editor_property("move_props", {k: thing(n) for k, n in HANDS.items()}); made.set_editor_property("floor_props", {k: thing(n) for k, n in FLOOR.items()}); made.set_editor_property("moves", {n: unreal.load_asset(HOME + "/AM_Keloglan_" + n) for n in BLEND}); made.set_editor_property("thrown", {k: thing(n) for k, n in THROWN.items()}); made.set_editor_property("sounds", {k: unreal.load_asset("/Game/Arena/Sounds/" + n) for k, n in SOUNDS.items()}); made.set_editor_property("tossed", {k: unreal.Vector(*v) for k, v in TOSSED.items()}); made.set_editor_property("covered_bones", list(COVERED)); made.set_editor_property("robe_armour", float(ROBE)); made.set_editor_property("robe_pants", float(PANTS)); made.set_editor_property("mates", {k: mate(*v) for k, v in MATES.items()}); made.set_editor_property("intro_shot", shot(SHOT)); LIB.save_loaded_asset(made); return {n: (round(l.get_editor_property("speed")), l.get_editor_property("cycles")) for n, l in loops.items()}


def mood(speed, wander, curves):
    one = unreal.ArenaMood(); one.set_editor_property("curves", {"CTRL_expressions_" + k: v for k, v in curves.items()}); one.set_editor_property("speed", speed); one.set_editor_property("wander", wander); return one


def add(*names):
    """Yalnız verilen hareketleri üretip DA_Keloglan'a ekler; öbür hareketler, ifadeler ve alanlar olduğu gibi kalır."""
    done = load(names); made = unreal.load_asset("/Game/Arena/Fighters/DA_Keloglan"); moves, moods = ({str(k): v for k, v in made.get_editor_property(key).items()} for key in ("moves", "moods"))
    moves.update({n: unreal.load_asset(HOME + "/AM_Keloglan_" + n) for n in names}); moods.update({n: mood(*MOODS[n]) for n in names if n in MOODS}); made.set_editor_property("moves", moves); made.set_editor_property("moods", moods); LIB.save_loaded_asset(made); return done, sorted(moves), sorted(moods)


def mate(blueprint, clip, saddle, drop, steps, wear=None):
    one = unreal.ArenaMate(); one.set_editor_property("actor", LIB.load_blueprint_class(blueprint)); one.set_editor_property("clip", unreal.load_asset(clip)); one.set_editor_property("saddle", float(saddle)); one.set_editor_property("drop", float(drop)); one.set_editor_property("steps", [float(s) for s in steps])
    if wear: one.set_editor_property("wear", unreal.load_asset(wear))
    return one


def shot(plan):
    """Tanıtım çekimi: seconds, hold; start, end kameranın, look_start, look_end baktığı yerin (ileri, sağa, yukarı) ölçüsü."""
    one = unreal.ArenaShot(); names = dict(start="from_", end="to", look_start="look_from", look_end="look_to")
    for key, value in (plan or {}).items(): one.set_editor_property("From" if key == "start" else names.get(key, key), unreal.Vector(*value) if isinstance(value, (tuple, list)) else float(value))
    return one


def held(grip=0., spin=0., tip=0.):
    """Değneğin sağ ele göre yeri: grip değnek boyunca kayma (cm), spin avucun içinde dönüş, tip başparmak ekseninde yatma (derece). ArenaAnimInstance.cpp ile aynı hesap."""
    a, b = math.radians(spin) / 2, math.radians(tip) / 2; z = PALM[2] - grip; sa, ca, sb, cb = math.sin(a), math.cos(a), math.sin(b), math.cos(b); turn = unreal.Quat(-sb * sa, cb * sa, sb * ca, cb * ca); arm = unreal.MathLibrary.quat_rotate_vector(turn, unreal.Vector(0, 0, z)); return unreal.Transform(location=unreal.Vector(PALM[0], PALM[1], 0) + arm, rotation=turn.rotator())


def strip(name, times, start=(-260, -250, 0), step=(0, 125, 0), yaw=-90.):
    """Bir hareketin seçilen anlarını yan yana dizer (kaydedilmez)."""
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); clear(); seq = unreal.load_asset(HOME + "/AS_Keloglan_" + name); face = unreal.load_asset(keloglan.BUILT + "/Face/SKM_MHC_Keloglan_FaceMesh")
    stretch = seq.get_play_length() / span(name)
    for i, t in enumerate(times):
        place = unreal.Vector(*(a + b * i for a, b in zip(start, step))); turn = unreal.Rotator(roll=0, pitch=0, yaw=yaw); men = []
        for mesh in (unreal.load_asset(SKIN), unreal.load_asset(keloglan.HOME + "/Kostum/SKM_KeloglanKostum"), face):
            man = acts.spawn_actor_from_class(unreal.SkeletalMeshActor, place, turn); man.set_actor_label("Serit_%d" % i); comp = man.skeletal_mesh_component; comp.set_skeletal_mesh_asset(mesh); comp.set_update_animation_in_editor(True); men.append(comp)
        body = men[0]; body.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE); body.override_animation_data(seq, False, False, float(t) * stretch, 0.); refresh(body)
        for comp in men[1:]: comp.set_leader_pose_component(body, True, False); refresh(comp)
        hang(i, body, WEAPON, "hand_r").set_relative_transform(held(*(curve(name, k, t) for k in ("Grip", "Spin", "Tip"))), False, False)
        if HAT: hang(i, body, HAT, "head")
        if HANDS.get(name, OFFHAND): hang(i, body, HANDS.get(name, OFFHAND), "hand_l")
        if name in FLOOR: seat = acts.spawn_actor_from_class(unreal.StaticMeshActor, place, unreal.Rotator(roll=0, pitch=0, yaw=yaw + 90)); seat.set_actor_label("Serit_%d" % i); seat.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); seat.static_mesh_component.set_static_mesh(unreal.load_asset(keloglan.HOME + "/Kostum/" + FLOOR[name]))


def refresh(comp): comp.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)          # özellik değişince parça yeniden kaydolur; editör penceresi arkadayken poz ancak böyle hesaplanır


def hang(i, body, name, bone):
    acts =unreal.get_editor_subsystem(unreal.EditorActorSubsystem); a = acts.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); a.set_actor_label("Serit_%d" % i); c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(unreal.load_asset(keloglan.HOME + "/Kostum/" + name)); rule = unreal.AttachmentRule.SNAP_TO_TARGET; a.attach_to_component(body, bone, rule, rule, unreal.AttachmentRule.KEEP_WORLD, False); return c


CURVES = {}


def span(name):
    curve(name, "Grip", 0); return CURVES[name][0]


def curve(name, key, t):
    if not CURVES:
        data = json.load(open(FILE)); CURVES.update({n: (c["dur"], c["curves"]) for n, c in data["clips"].items()})
    dur, all_ = CURVES[name]; row = all_.get(key, [0.]); return row[min(len(row) - 1, int(round(t / dur * (len(row) - 1))))]


def clear():
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for old in acts.get_all_level_actors():
        if old.get_actor_label().startswith(("Serit_", "Keloglan_De", "MHC_Keloglan")): acts.destroy_actor(old)
