"""Battal Gazi'nin yüz, beden, ten ve kıl ölçüleri (Docs/BATTAL.md). İşi keloglan.py'nin araçları yapar, kalip.py onları Battal'ın adıyla kurar.
Editörün Python'unda: import battal; who = battal.kit.make(); battal.shape(who) ... Sol taraf +X, ölçüler santimetre."""
import importlib
import os

import kalip

importlib.reload(kalip)
MIX = {"Bruce": .36, "Cameron": .28, "Victor": .20, "Lorenzo": .16}                        # ağır çene, kemerli burun, sert bakış, yıl çizgileri; hiçbirine eşit değil
PAIR = {                                                                                   # (sağ nokta, sol nokta): (dışa, öne, yukarı)
    (3, 30): (.26, .05, -.12), (63, 43): (.20, .06, -.08), (1, 28): (.20, .0, .0), (2, 29): (.16, .0, -.04), (68, 46): (.12, .05, -.04),        # köşeli, geniş çene
    (58, 41): (.12, .10, .06), (11, 17): (-.05, -.10, .0), (66, 23): (-.04, -.06, .0),       # belirgin elmacık, altı çukur
    (22, 18): (.03, .0, -.04), (44, 20): (.0, -.06, -.07), (51, 35): (.0, -.05, .02), (52, 36): (.0, -.03, .03),          # çukurda, kısık göz
    (10, 26): (-.05, .10, -.10), (77, 24): (-.05, .08, -.06), (78, 25): (.0, .08, -.10),     # alçak, düz kaş
    (47, 31): (.0, -.03, -.06), (48, 32): (.05, .0, -.04)}                                   # sıkı ağız
SOLO = {60: (.0, .0, .16), 7: (.0, .02, .05), 62: (.0, .30, .10), 8: (.0, .26, .02), 12: (.0, .06, -.12), 5: (.0, .02, -.16), 64: (.0, .10, -.20), 6: (.0, .10, -.10)}          # burun: belirgin kemer, ucu aşağıda
BODY = {"Height": 188., "Masculine/Feminine": -1.45, "Muscularity": .95, "Fat": .25, "Chest": 116., "Waist": 97., "Hip": 106.}
GROOM = {"Hair": "Hair/WI_Hair_S_BuzzCut", "Eyebrows": "Eyebrows/WI_Eyebrows_M_Thick", "Beard": "Beards/WI_Beard_M_Curly", "Mustache": "Mustaches/WI_Mustache_L_Full", "Eyelashes": "Eyelashes/WI_Eyelashes_S_Fine", "Peachfuzz": "Peachfuzz/WI_Peachfuzz_M_Thin"}
COLOUR = {"Hair": {"Melanin": .80, "Redness": .12}, "Eyebrows": {"Melanin": .90, "Redness": .10}, "Beard": {"Melanin": .78, "Redness": .12}, "Mustache": {"Melanin": .84, "Redness": .12}, "Eyelashes": {"Melanin": .95}}
SKIN = dict(u=.56, v=.52, texture=151, freckles=.06)
EYES = dict(u=.90, v=.12, pattern="IRIS004", edge=(.98, .05), power=1.3)

STRETCH = ("battal_robe", "battal_salvar", "battal_scarf", "battal_hide")
SEWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "ara_battal").replace("\\", "/")       # Art/battal_tailor.py ve Art/battal_dress.py buraya yazar

kit = kalip.kit("Battal", MIX=MIX, PAIR=PAIR, SOLO=SOLO, BODY=BODY, GROOM=GROOM, COLOUR=COLOUR, STRETCH=STRETCH)


def shape(who):
    """Yüzü, bedeni, teni ve gözü sıfırdan kurar."""
    kit.face(who, 1.12); kit.body(who); kit.skin(who, **SKIN); kit.eyes(who, **EYES)

# ---------- kırlaşma
GREY = {"Beard_M_Curly": (.74, .30, .16), "Mustache_L_Full": (.80, .16, .18), "Hair_S_BuzzCut": (.76, .34, .17), "Eyebrows_M_Thick": (.88, .05, .2)}          # (koyuluk, beyaz tel oranı, beyazların en koyu hali)


def grey():
    """Saça ve sakala tek tek ak teller karıştırır."""
    import unreal
    lib = unreal.MaterialEditingLibrary; done = []
    for path in [p.split(".")[0] for p in unreal.EditorAssetLibrary.list_assets(kit.BUILT + "/Grooms", True, False)]:
        name = path.split("/")[-1]; key = next((k for k in GREY if name.startswith("MI_") and k in name), None)
        if not key: continue
        dark, white, low = GREY[key]; made = unreal.load_asset(path); known = {str(n) for n in lib.get_scalar_parameter_names(made)}
        for k, v in dict(hairMelanin=dark, hairRedness=.10, MelaninVariationFine=.5, MelaninVariationRough=.35, WhiteAmount=white, WhiteMelininLow=low, WhiteMelininHigh=low * .3, WhiteMelaninVariation=.5, HairRoughness=.42, RoughnessVariation=.4).items():
            if k in known: lib.set_material_instance_scalar_parameter_value(made, k, float(v))
        lib.update_material_instance(made); unreal.EditorAssetLibrary.save_loaded_asset(made); done.append(name)
    return done

# ---------- kumaş, deri, demir
def fabrics():
    """Kostümün, miğferin, kılıcın ve kalkanın malzemeleri."""
    dye = kit.dye
    dye("battal_robe", "rough_linen", (.030, .052, .125), saturation=.35, Tile=2.6, Fuzz=.16, NormalPower=.9, Fade=.46, CavityPower=.5, DirtColor=(.42, .33, .22), DirtPower=1.3); dye("battal_salvar", "cotton_jersey", (.105, .078, .052), Tile=2.4, Fuzz=.25, NormalPower=1.1, Fade=.3, DirtPower=1.3)
    dye("battal_scarf", "rough_linen", (.44, .33, .19), saturation=.35, Tile=2.8, Fuzz=.24, FuzzPower=.9, NormalPower=.9, Fade=.24, CavityPower=.5, DirtColor=(.40, .30, .19), DirtPower=1.2); dye("battal_thread", "rough_linen", (.36, .26, .14), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3)
    dye("battal_hide", "brown_leather", (.070, .036, .019), True, .5, Tile=2.2, NormalPower=1.2, RoughScale=.95, Fade=.34, DirtPower=1.2); dye("battal_edge", "brown_leather", (.098, .046, .021), True, .5, Tile=3, NormalPower=1.1, RoughScale=.85, Fade=.4, DirtPower=1.1); dye("battal_belt", "brown_leather", (.110, .050, .022), True, .55, Tile=2.6, NormalPower=1.1, RoughScale=.72, Fade=.42, DirtPower=1.1)
    dye("battal_leather", "brown_leather", (.128, .064, .031), True, .55, Tile=2.2, NormalPower=1.2, RoughScale=.82, Fade=.42, DirtPower=1.3); dye("battal_sole", "brown_leather", (.045, .026, .016), True, .4, Tile=4, NormalPower=1, RoughScale=1.); dye("battal_grip", "brown_leather", (.060, .030, .017), True, .45, Tile=3.4, NormalPower=1.1, RoughScale=.80, Fade=.45, DirtPower=1.2)
    dye("battal_scale", "metal_plate_02", (.40, .39, .375), True, .3, Tile=1.4, MetalAdd=1, RoughScale=.72, RoughAdd=.05, Fade=.50, NormalPower=.7, CavityPower=.5, DirtColor=(.30, .17, .095), DirtPower=1.15); dye("battal_steel", "metal_plate_02", (.52, .515, .50), True, .2, Tile=1.2, MetalAdd=1, RoughScale=.55, RoughAdd=.03, Fade=.40, NormalPower=.55, CavityPower=.4, DirtColor=(.26, .17, .11), DirtPower=1.)
    dye("battal_iron", "metal_plate_02", (.20, .19, .18), True, .3, Tile=1.2, MetalAdd=1, RoughScale=.75, RoughAdd=.06, Fade=.45, DirtColor=(.40, .22, .115), DirtPower=1.1); dye("battal_brass", "metal_plate_02", (.66, .43, .15), True, .3, Tile=1.2, MetalAdd=1, RoughScale=.58, RoughAdd=.03, Fade=.38, DirtColor=(.22, .14, .07), DirtPower=1.25); dye("battal_rivet", "metal_plate_02", (.60, .40, .15), True, .3, Tile=1.2, MetalAdd=1, RoughScale=.6, RoughAdd=.03, Fade=.35, DirtColor=(.22, .14, .07), DirtPower=1.2)
    dye("battal_navy", "brown_leather", (.022, .038, .092), True, .25, Tile=1.6, NormalPower=1.3, RoughScale=.88, Fade=.55, DirtColor=(.24, .16, .10), DirtPower=1.3); dye("battal_ochre", "brown_leather", (.36, .205, .065), True, .4, Tile=1.6, NormalPower=1.2, RoughScale=.90, Fade=.45, DirtPower=1.3); dye("battal_board", "rough_wood", (.16, .088, .044), True, .55, Tile=1.4, NormalPower=.8, RoughScale=.90, Fade=.3, CavityPower=.7, DirtPower=1.2)


def props(folder, names=("BattalKilic", "BattalKalkan", "BattalMigfer")):
    """Art/battal_props.py ve Art/battal_helmet.py'nin modellerini alır; eksik malzemeleri döner."""
    import scan_kit as sk
    return {n: sk.model("%s/%s.glb" % (folder, n), kit.HOME + "/Kostum", "SM_" + n, True) for n in names}


def view(place=(-191, 0, 1), yaw=0., armed=True):
    """BP_Battal'ı açık haritaya koyar (kaydedilmez): miğfer başta, kılıç ve kalkan elde."""
    import unreal
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in acts.get_all_level_actors():
        if a.get_actor_label().startswith("H_") or a.get_class().get_name() == "MetaHumanDefaultEditorPipelineActor": acts.destroy_actor(a)
    man = acts.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(kit.BUILT + "/BP_Battal"), unreal.Vector(*place), unreal.Rotator(roll=0, pitch=0, yaw=yaw)); man.set_actor_label("H_Battal"); at = unreal.Vector(place[0] + 96, 150, 215); key = acts.spawn_actor_from_class(unreal.RectLight, at, unreal.MathLibrary.find_look_at_rotation(at, unreal.Vector(place[0], 0, 165))); key.set_actor_label("H_isik")
    lamp = key.light_component; lamp.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=9., source_width=160., source_height=160., attenuation_radius=700., light_color=unreal.Color(r=255, g=232, b=210), volumetric_scattering_intensity=0.).items(): lamp.set_editor_property(k, v)
    comps = {c.get_name(): c for c in man.get_components_by_class(unreal.SceneComponent)}
    if "Kostum" in comps: comps["Kostum"].set_leader_pose_component(comps["Body"], True, False)
    rule = unreal.AttachmentRule.SNAP_TO_TARGET
    for name, part, bone, off in (("SM_BattalMigfer", "Face", "head", None), ("SM_BattalKilic", "Body", "hand_r", PALM), ("SM_BattalKalkan", "Body", "hand_l", None)) if armed else ():
        one = acts.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); one.set_actor_label("H_" + name); c = one.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(unreal.load_asset(kit.HOME + "/Kostum/" + name)); one.attach_to_component(comps[part], bone, rule, rule, unreal.AttachmentRule.KEEP_WORLD, False)
        if off: one.set_actor_relative_location(unreal.Vector(*off), False, False)
    return man, comps


PALM = (-7.0, 2.9, 0.)                                                                     # kılıcın kabzası avucun içinde

# ---------- hareketler ve yüz
_b = lambda name, value: {name + "L": value, name + "R": value}
_f = lambda name, value: {name + side: value for side in ("UL", "UR", "DL", "DR")}
MOODS = {                                                                                  # (geçiş hızı, bakış kayması, MetaHuman ifade değerleri): ağırbaşlı, az oynayan yüz; öfkesi kaşında durur
    "Idle": (4., .06, dict(_b("browDown", .24), **_b("eyeSquintInner", .26), **_b("browLateral", .10), **_f("mouthPress", .10))),
    "Strike": (20., .02, dict(_b("browDown", .85), **_b("browLateral", .45), **_b("eyeSquintInner", .45), **_b("noseWrinkle", .40), **_b("mouthStretch", .28), **_b("mouthLowerLipDepress", .35), **_b("mouthUpperLipRaise", .20), **_b("jawClench", .6), jawOpen=.10)),
    "Skill": (12., .03, dict(_b("browDown", .70), **_b("browLateral", .30), **_b("eyeSquintInner", .50), **_f("mouthPress", .45), **_b("jawClench", .6))),
    "Block": (18., .03, dict(_b("browDown", .72), **_b("browLateral", .30), **_b("eyeSquintInner", .60), **_b("eyeCheekRaise", .28), **_f("mouthPress", .55), **_b("jawClench", .7))),
    "Dodge": (22., .04, dict(_b("browDown", .45), **_b("browRaiseIn", .20), **_b("eyeSquintInner", .30), **_f("mouthPress", .35))),
    "Hit": (30., .0, dict(_b("eyeBlink", .70), **_b("browDown", .85), **_b("browLateral", .5), **_b("eyeCheekRaise", .6), **_b("noseWrinkle", .55), **_b("mouthStretch", .50), **_b("mouthLowerLipDepress", .45), **_b("jawClench", .5), jawOpen=.18)),
    "Stun": (5., .5, dict(_b("eyeBlink", .45), **_b("eyeRelax", .5), **_b("browRaiseIn", .45), **_b("browDown", .20), **_f("mouthFunnel", .15), jawOpen=.22)),
    "Ko": (6., .0, dict(_b("eyeBlink", 1.), **_b("eyeRelax", .6), **_b("browRaiseIn", .15), jawOpen=.12)),
    "Win": (3., .08, dict(_b("eyeSquintInner", .20), **_b("browRaiseIn", .22), **_b("mouthCornerPull", .16), **_b("eyeCheekRaise", .12))),
    "Intro": (5., .04, dict(_b("browDown", .55), **_b("browLateral", .20), **_b("eyeSquintInner", .40), **_f("mouthPress", .20), **_b("jawClench", .4))),
    "Special": (14., .02, dict(_b("browDown", .75), **_b("browLateral", .35), **_b("eyeWiden", .15), **_b("noseWrinkle", .30), **_b("mouthStretch", .30), **_b("mouthLowerLipDepress", .40), **_b("mouthUpperLipRaise", .30), jawOpen=.52)),          # atını çağırır
    "Finisher": (8., .03, dict(_b("browDown", .72), **_b("browLateral", .30), **_b("eyeSquintInner", .50), **_f("mouthPress", .40), **_b("jawClench", .6))),
    "Select": (4., .03, dict(_b("browDown", .36), **_b("browLateral", .12), **_b("eyeSquintInner", .30), **_f("mouthPress", .16), **_b("jawClench", .25))),
}
moves = kalip.moves("Battal", kit, MOODS=MOODS, PALM=PALM, FILE=SEWN + "/battal_hareket.json", WEAPON="SM_BattalKilic", HAT="SM_BattalMigfer", OFFHAND="SM_BattalKalkan", HANDS={}, FLOOR={}, SOUNDS={"Intro": "KalkanVur", "Select": "SecBattal", "Block": "Kalkan", "S1": "KalkanKur", "Special": "Kisneme"}, COVERED=("clavicle_l", "clavicle_r"), ROBE=1.,
                    BLEND={"Light1": (.03, .18), "Light2": (.02, .18), "Light3": (.03, .2), "Heavy": (.06, .22), "S1": (.03, .18), "Counter": (.03, .2), "S2": (.05, .2), "Special": (.05, .2), "Dodge": (.04, .14), "Hit": (.02, .18), "Stun": (.12, .2), "Ko": (.05, .3), "Win": (.3, .3), "Intro": (0, .35), "Finisher": (.2, .3), "Select": (0, .3)},
                    SHOT=dict(seconds=2.9, title=1.0, hold=.25, start=(330, -120, 92), end=(228, 62, 158), look_start=(0, 0, 112), look_end=(0, 0, 150)))          # alçaktan yaklaşır: iki vuruş yandan, kılıcın doğrulması önden görünür
