"""Nasreddin Hoca'nın yüz, beden, ten ve kıl ölçüleri (Docs/HOCA.md). İşi keloglan.py'nin araçları yapar, kalip.py onları Hoca'nın adıyla kurar.
Editörün Python'unda: import hoca; who = hoca.kit.make(); hoca.kit.face(who) ... Sol taraf +X, ölçüler santimetre."""
import importlib
import os

import kalip

importlib.reload(kalip)
MIX = {"Walter": .54, "Jorge": .20, "Bruce": .18, "Mikel": .08}                             # yaşlı ten yapısı, geniş yüz, iri burun; hiçbirine eşit değil
PAIR = {                                                                                   # (sağ nokta, sol nokta): (dışa, öne, yukarı)
    (3, 30): (.22, .05, -.10), (63, 43): (.26, .0, -.08), (1, 28): (.22, .05, .0), (2, 29): (.18, .0, -.05),        # geniş, yumuşak çene
    (58, 41): (.16, .14, .10), (11, 17): (.10, .16, .05),                                    # dolgun elmacık
    (54, 38): (.10, .05, .0), (56, 39): (.16, .05, -.10),                                    # yaşla uzamış kulak
    (22, 18): (.04, .0, -.10), (44, 20): (.0, .0, -.06), (51, 35): (.0, .0, .04), (52, 36): (.0, .0, .03),          # dış köşesi aşağıda, kısık göz
    (66, 23): (.06, .06, -.04), (48, 32): (.10, .0, .07)}                                    # gülen ağız köşesi
SOLO = {64: (.0, .32, -.14), 6: (.0, .22, -.05), 65: (.04, .05, -.02), 45: (-.02, .05, -.02), 67: (.17, .08, .0), 59: (-.17, .08, .0),              # iri, ucu yuvarlak burun
        60: (.0, .0, .05), 5: (.0, .02, -.08)}
BODY = {"Height": 170., "Masculine/Feminine": -.9, "Muscularity": .05, "Fat": 1.55, "Chest": 107., "Waist": 117., "Hip": 105.}
GROOM = {"Hair": "Hair/WI_Hair_S_BuzzCut", "Eyebrows": "Eyebrows/WI_Eyebrows_L_Scraggly", "Beard": "Beards/WI_Beard_L_Full", "Mustache": "Mustaches/WI_Mustache_L_Full", "Eyelashes": "Eyelashes/WI_Eyelashes_S_Fine", "Peachfuzz": "Peachfuzz/WI_Peachfuzz_M_Thin"}
COLOUR = {"Hair": {"Melanin": .10, "Redness": .05}, "Eyebrows": {"Melanin": .16, "Redness": .08}, "Beard": {"Melanin": .06, "Redness": .05}, "Mustache": {"Melanin": .07, "Redness": .05}, "Eyelashes": {"Melanin": .55}}
SKIN = dict(u=.45, v=.50, texture=121, freckles=.10)
EYES = dict(u=.90, v=.56, pattern="IRIS009", edge=(.98, .40), power=1.5)

STRETCH = ("hoca_entari", "hoca_coat", "hoca_lining", "hoca_salvar", "hoca_sash")
SEWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "ara_hoca").replace("\\", "/")         # Art/hoca_tailor.py ve Art/hoca_dress.py buraya yazar

kit = kalip.kit("Hoca", MIX=MIX, PAIR=PAIR, SOLO=SOLO, BODY=BODY, GROOM=GROOM, COLOUR=COLOUR, STRETCH=STRETCH)


def shape(who):
    """Yüzü, bedeni, teni ve gözü sıfırdan kurar."""
    kit.face(who, 1.12); kit.body(who); kit.skin(who, **SKIN); kit.eyes(who, **EYES)


# ---------- kıllar: Epic'in kısa kılları + Art/hoca_beard.py'nin uzun telleri
KIL = kit.HOME + "/Kil"
GREY = {                                                                                   # (koyuluk, beyaz tel oranı, beyazların en koyu hali)
    "Beard_L_Full": (.52, .58, .11), "Mustache_L_Full": (.46, .66, .10), "Hair_S_BuzzCut": (.52, .52, .13), "Eyebrows_L_Scraggly": (.55, .42, .13), "HocaSakal": (.50, .64, .10), "HocaKas": (.52, .50, .13)}
OWN = {"HocaSakal": "Sakal", "HocaKas": "GurKas"}


def grey():
    """Kırlaşma: her tel ayrı ayrı ya koyu gri ya ak olur."""
    import unreal
    lib = unreal.MaterialEditingLibrary; done = []
    for path in [p.split(".")[0] for folder in (kit.BUILT + "/Grooms", KIL) for p in unreal.EditorAssetLibrary.list_assets(folder, True, False)]:
        name = path.split("/")[-1]; key = next((k for k in GREY if name.startswith("MI_") and k in name), None)
        if not key: continue
        dark, white, low = GREY[key]; made = unreal.load_asset(path); known = {str(n) for n in lib.get_scalar_parameter_names(made)}
        for k, v in dict(hairMelanin=dark, hairRedness=.03, MelaninVariationFine=.8, MelaninVariationRough=.5, WhiteAmount=white, WhiteMelininLow=low, WhiteMelininHigh=low * .3, WhiteMelaninVariation=.5, Desat=1., HairRoughness=.42, RoughnessVariation=.4).items():
            if k in known: lib.set_material_instance_scalar_parameter_value(made, k, float(v))
        lib.set_material_instance_vector_parameter_value(made, "hairDye", unreal.LinearColor(.86, .94, 1., 1.))          # ak tel gün batımında sarıya kaçmasın
        lib.update_material_instance(made); unreal.EditorAssetLibrary.save_loaded_asset(made); done.append(name)
    return done


def hair_in(folder):
    """hoca_sakal.abc ve hoca_kas.abc'yi alır, yüze bağlar, BP_Hoca'ya bileşen olarak ekler. AlembicHairImporter eklentisi açık olmalı."""
    import unreal
    lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); face = unreal.load_asset(kit.FACE + "/SKM_MHC_Hoca_FaceMesh"); out = {}
    for name, file, width in (("HocaSakal", "hoca_sakal", .0105), ("HocaKas", "hoca_kas", .0100)):
        task = unreal.AssetImportTask()
        for k, v in dict(filename="%s/%s.abc" % (folder, file), destination_path=KIL, destination_name="G_" + name, automated=True, replace_existing=True, save=True, options=unreal.GroomImportOptions(), factory=unreal.HairStrandsFactory()).items(): task.set_editor_property(k, v)
        tools.import_asset_tasks([task]); g = unreal.load_asset(KIL + "/G_" + name); mi = KIL + "/MI_" + name
        if not lib.does_asset_exist(mi): lib.duplicate_asset(kit.BUILT + "/Grooms/MI_WI_Beard_L_Full_Hair", mi)
        slot = unreal.HairGroupsMaterial(); slot.set_editor_property("material", unreal.load_asset(mi)); slot.set_editor_property("slot_name", "MI_Hair"); g.set_editor_property("hair_groups_materials", [slot])
        draw = list(g.get_editor_property("hair_groups_rendering")); draw[0].import_text('(MaterialSlotName="MI_Hair",GeometrySettings=(HairWidth=%f,HairWidth_Override=True,HairRootScale=1.0,HairTipScale=0.45),ShadowSettings=(HairShadowDensity=0.65,bVoxelize=True),AdvancedSettings=(bUseStableRasterization=True))' % width); g.set_editor_property("hair_groups_rendering", draw)
        far = list(g.get_editor_property("hair_groups_lod")); far[0].import_text("(LODs=((),(CurveDecimation=0.7,VertexDecimation=0.8,AngularThreshold=2.0,ScreenSize=0.5,ThicknessScale=1.15),(CurveDecimation=0.45,VertexDecimation=0.6,AngularThreshold=4.0,ScreenSize=0.25,ThicknessScale=1.4),(CurveDecimation=0.25,VertexDecimation=0.45,AngularThreshold=8.0,ScreenSize=0.12,ThicknessScale=1.9),(CurveDecimation=0.12,VertexDecimation=0.35,AngularThreshold=12.0,ScreenSize=0.06,ThicknessScale=2.6)))"); g.set_editor_property("hair_groups_lod", far)
        path = KIL + "/GB_" + name
        if lib.does_asset_exist(path): lib.delete_asset(path)
        tie = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(path, g, face, 100, None, 0); lib.save_loaded_asset(g); lib.save_loaded_asset(tie); info = g.get_editor_property("hair_groups_info")[0]; out[name] = [w for w in info.export_text().strip("()").split(",") if w.startswith(("NumCurves", "NumCurveV", "MaxCurve"))]
    bp = unreal.load_asset(kit.BUILT + "/BP_Hoca"); sub, have = kit.parts(bp)
    for name, part in OWN.items():
        if part not in have:
            handle, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have["Face"][0], new_class=unreal.GroomComponent, blueprint_context=bp)); sub.rename_subobject(handle, unreal.Text(part)); sub, have = kit.parts(bp)
        have[part][1].set_editor_property("groom_asset", unreal.load_asset(KIL + "/G_" + name)); have[part][1].set_editor_property("binding_asset", unreal.load_asset(KIL + "/GB_" + name))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); lib.save_loaded_asset(bp); return out


def view(place=(-191, 0, 1), yaw=0.):
    """BP_Hoca'yı açık haritaya koyar (kaydedilmez), yüzüne yumuşak bir ışık verir."""
    import unreal
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in acts.get_all_level_actors():
        if a.get_actor_label().startswith("H_") or a.get_class().get_name() == "MetaHumanDefaultEditorPipelineActor": acts.destroy_actor(a)
    man = acts.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(kit.BUILT + "/BP_Hoca"), unreal.Vector(*place), unreal.Rotator(roll=0, pitch=0, yaw=yaw)); man.set_actor_label("H_Hoca"); at = unreal.Vector(place[0] + 96, 150, 200); key = acts.spawn_actor_from_class(unreal.RectLight, at, unreal.MathLibrary.find_look_at_rotation(at, unreal.Vector(place[0], 0, 145))); key.set_actor_label("H_isik")
    lamp = key.light_component; lamp.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=9., source_width=160., source_height=160., attenuation_radius=700., light_color=unreal.Color(r=255, g=232, b=210), volumetric_scattering_intensity=0.).items(): lamp.set_editor_property(k, v)
    comps = {c.get_name(): c for c in man.get_components_by_class(unreal.SceneComponent)}
    if "Kostum" in comps: comps["Kostum"].set_leader_pose_component(comps["Body"], True, False)
    return man, comps


# ---------- hareketler ve yüz ifadeleri
_b = lambda name, value: {name + "L": value, name + "R": value}
_f = lambda name, value: {name + side: value for side in ("UL", "UR", "DL", "DR")}
MOODS = {                                                                                  # (geçiş hızı, bakış kayması, MetaHuman ifade değerleri): kızmaz, gözleri güler
    "Idle": (5., .10, dict(_b("eyeSquintInner", .30), **_b("eyeCheekRaise", .24), **_b("mouthCornerPull", .26), **_b("mouthDimple", .18), browRaiseOuterL=.16, browRaiseOuterR=.10, browRaiseInL=.08)),
    "Strike": (20., .02, dict(_b("browDown", .50), **_b("eyeSquintInner", .42), **_b("eyeCheekRaise", .25), **_b("noseWrinkle", .18), **_f("mouthPress", .40), **_b("jawClench", .4))),
    "Skill": (10., .05, dict(_b("browRaiseOuter", .42), **_b("browRaiseIn", .22), **_b("eyeSquintInner", .18), **_b("mouthCornerPull", .40), **_b("eyeCheekRaise", .2))),
    "Block": (18., .04, dict(_b("browDown", .45), **_b("eyeSquintInner", .60), **_b("eyeCheekRaise", .42), **_f("mouthPress", .45), **_b("jawClench", .4))),
    "Dodge": (22., .05, dict(_b("browRaiseIn", .55), **_b("browRaiseOuter", .50), **_b("eyeSquintInner", .35), **_f("mouthPress", .30), **_b("mouthStretch", .2))),
    "Hit": (30., .0, dict(_b("eyeBlink", .85), **_b("browDown", .55), **_b("browLateral", .4), **_b("eyeCheekRaise", .7), **_b("noseWrinkle", .45), **_b("mouthStretch", .45), **_b("mouthLowerLipDepress", .4), jawOpen=.30)),
    "Stun": (5., .6, dict(_b("eyeBlink", .45), **_b("eyeRelax", .5), **_b("browRaiseIn", .65), **_f("mouthFunnel", .20), jawOpen=.22)),
    "Ko": (6., .0, dict(_b("eyeBlink", 1.), **_b("eyeRelax", .6), **_b("browRaiseIn", .25), jawOpen=.12)),
    "Win": (6., .15, dict(_b("mouthCornerPull", .85), **_b("mouthUpperLipRaise", .30), **_b("eyeCheekRaise", .80), **_b("eyeSquintInner", .50), **_b("eyeBlink", .18), **_b("browRaiseOuter", .30), jawOpen=.20)),
    "Intro": (5., .10, dict(_b("mouthCornerPull", .62), **_b("eyeCheekRaise", .52), **_b("eyeSquintInner", .36), **_b("browRaiseOuter", .42), **_b("browRaiseIn", .20), jawOpen=.05)),
    "S2": (16., .02, dict(_b("mouthCheekBlow", .95), **_f("mouthLipsPurse", .60), **_b("browRaiseIn", .45), **_b("browRaiseOuter", .55), **_b("eyeWiden", .15))),
    "Counter": (16., .05, dict(_b("mouthCornerPull", .75), **_b("mouthUpperLipRaise", .2), **_b("browRaiseOuter", .65), **_b("browRaiseIn", .35), **_b("eyeCheekRaise", .4), jawOpen=.22)),
    "Special": (8., .03, dict(_b("browRaiseIn", .35), **_b("browRaiseOuter", .30), **_f("mouthPress", .35), **_b("eyeLookDown", .35), **_b("mouthCornerPull", .22))),
    "Finisher": (6., .06, dict(_b("browRaiseIn", .62), **_b("browRaiseOuter", .72), **_b("mouthCornerDepress", .45), **_b("jawChinRaiseD", .45), **_b("jawChinRaiseU", .30), **_b("eyeCheekRaise", .15))),
    "Select": (4., .05, dict(_b("browRaiseOuter", .62), **_b("browRaiseIn", .34), **_b("mouthCornerPull", .60), **_b("mouthDimple", .22), **_b("eyeCheekRaise", .42), **_b("eyeSquintInner", .24), jawOpen=.05)),
}
moves = kalip.moves("Hoca", kit, MOODS=MOODS, PALM=(-7.0, 2.9, 0.), FILE=SEWN + "/hoca_hareket.json", WEAPON="SM_HocaCane", HAT="SM_HocaKavuk",          # baston modelinin başlangıcı elin tuttuğu yerdir
                    HANDS={"S1": "SM_HocaKazanEl", "Counter": "SM_HocaKazanEl", "S2": "SM_HocaDuduk", "Special": "SM_HocaKasik", "Finisher": "SM_HocaKasik"}, FLOOR={"Win": "SM_HocaKazanTers"},
                    THROWN={"Counter": "SM_HocaYavru"}, SOUNDS={"S1": "KazanAl", "S2Pulse": "Duduk", "Floor": "KazanYer", "Intro": "Esek", "Select": "SecHoca"}, TOSSED={"S1": (-330, -70, 250), "Counter": (-330, -70, 250)}, COVERED=("clavicle_l", "clavicle_r"),
                    BLEND={"Light1": (.03, .18), "Light2": (.02, .18), "Light3": (.03, .2), "Heavy": (.06, .22), "S1": (.04, .20, 0.), "Counter": (.03, .22, 0.), "S2": (.05, .2), "Special": (.06, .2), "Dodge": (.04, .14), "Hit": (.02, .18), "Stun": (.12, .2), "Ko": (.05, .3), "Win": (.3, .3), "Intro": (0, .3), "Finisher": (.25, .3), "Select": (0, .3)},
                    MATES={"Intro": ("/Game/Arena/Fighters/Hoca/Esek/BP_HocaEsek", "/Game/Arena/Fighters/Hoca/Esek/AS_HocaEsek_Giris", 31., 36., (.255, .51, .765, 1.02, 1.275, 1.53, 1.785, 2.04, 2.295, 2.55, 2.805, 3.06), "/Game/Arena/Fighters/Hoca/Kostum/SKM_HocaKostumEsek")},          # sırtın ölçüsü ve ayak sesleri: Art/ara_esek/esek_yol.json
                    SHOT=dict(seconds=5.0, title=1.95, hold=.5, start=(-60, -560, 125), end=(-95, -255, 168), look_start=(-95, 0, 112), look_end=(36, 0, 162)))          # yandan: eşek baştan sona kadrajdadır, durunca ikisi birden kameraya döner, isim o an gelir


# ---------- kumaş, deri, ahşap, metal
def woven(folder, names=("cizgi", "kiremit")):
    """Art/patterns.py'nin ürettiği dokumaları alır."""
    import unreal
    import scan_kit as sk
    for name in names:
        for kind, setting in (("D", unreal.TextureCompressionSettings.TC_BC7), ("N", unreal.TextureCompressionSettings.TC_NORMALMAP), ("A", unreal.TextureCompressionSettings.TC_MASKS)):
            sk.import_file("%s/T_%s_%s.png" % (folder, name, kind), sk.SCAN, "T_%s_%s" % (name, kind)); t = sk.LIB.load_asset(sk.SCAN + "/T_%s_%s" % (name, kind)); t.set_editor_property("srgb", kind == "D"); t.set_editor_property("compression_settings", setting); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD); sk.LIB.save_loaded_asset(t)


def fabrics():
    dye = kit.dye
    dye("hoca_muslin", "rough_linen", (.55, .53, .48), saturation=.10, Tile=3.2, Fuzz=.22, FuzzPower=.8, NormalPower=.60, Fade=.12, CavityPower=.45, AoPower=1.25, DirtColor=(.62, .52, .38), DirtPower=1.1); dye("hoca_felt", "caban", (.026, .105, .048), Tile=2.6, Fuzz=.55, FuzzPower=1.1, NormalPower=.8, Fade=.22, DirtPower=.7); dye("hoca_thread", "rough_linen", (.055, .16, .075), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3)
    dye("hoca_coat", "caban", (.082, .098, .034), Tile=2.0, Fuzz=.40, FuzzPower=1.1, NormalPower=1.2, Fade=.34, DirtPower=1.2); dye("hoca_lining", "cotton_jersey", (.075, .040, .020), Tile=2.4, Fuzz=.25, NormalPower=.9, Fade=.25); dye("hoca_cord", "rough_linen", (.050, .034, .016), Tile=5, Fuzz=.45, AoPower=.25, CavityPower=.3, DirtPower=.3); dye("hoca_gold", "rough_linen", (.44, .27, .070), Tile=5, Fuzz=.45, AoPower=.25, CavityPower=.3, DirtPower=.3); dye("hoca_thread_red", "rough_linen", (.26, .045, .025), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3)
    dye("hoca_entari", "cizgi", (.92, .90, .86), saturation=1., Tile=3.125, Fuzz=.14, NormalPower=.9, Fade=.16, CavityPower=.5, DirtColor=(.62, .50, .36), DirtPower=1.2); dye("hoca_sash", "kiremit", (.80, .74, .70), saturation=.88, Tile=1, Fuzz=.30, NormalPower=1.1, Fade=.32, CavityPower=.6, DirtPower=1.4)
    dye("hoca_salvar", "cotton_jersey", (.090, .052, .028), Tile=2.4, Fuzz=.28, NormalPower=1.1, Fade=.32, DirtPower=1.3); dye("hoca_sock", "cotton_jersey", (.33, .27, .19), Tile=1.3, Fuzz=.5, FuzzPower=.9, NormalPower=1.6, AoPower=.6, CavityPower=.5, Fade=.25, DirtPower=1.3); dye("hoca_leather", "brown_leather", (.115, .045, .020), True, .55, Tile=2.4, NormalPower=1.1, RoughScale=.82, Fade=.36, DirtPower=1.2); dye("hoca_sole", "brown_leather", (.050, .028, .016), True, .4, Tile=4, NormalPower=1, RoughScale=1.)


def solids():
    """Baston, kazan, düdük ve kaşığın malzemeleri."""
    dye = kit.dye
    dye("hoca_walnut", "rough_wood", (.098, .046, .021), True, .55, Tile=1.4, NormalPower=.55, RoughScale=.50, Fade=.30, CavityPower=.6, DirtPower=1.); dye("hoca_iron", "metal_plate_02", (.17, .16, .15), True, .4, Tile=1, MetalAdd=1, RoughScale=.75, RoughAdd=.05, Fade=.45, DirtColor=(.50, .27, .13), DirtPower=1.1); dye("hoca_brass", "metal_plate_02", (.66, .43, .15), True, .3, Tile=1, MetalAdd=1, RoughScale=.55, RoughAdd=.02, Fade=.35, DirtColor=(.30, .20, .10), DirtPower=1.2)
    dye("hoca_copper", "metal_plate_02", (.74, .30, .155), True, .25, Tile=1.6, MetalAdd=1, RoughScale=.62, RoughAdd=.04, Fade=.40, NormalPower=.6, CavityPower=.35, AoPower=1.1, DirtColor=(.075, .055, .045), DirtPower=1.25); dye("hoca_tin", "metal_plate_02", (.55, .54, .51), True, .15, Tile=1.6, MetalAdd=1, RoughScale=.85, RoughAdd=.10, Fade=.35, NormalPower=.5, DirtColor=(.30, .24, .18), DirtPower=1.)
    dye("hoca_cherry", "rough_wood", (.17, .055, .024), True, .55, Tile=2.4, NormalPower=.4, RoughScale=.42, Fade=.2, CavityPower=.4); dye("hoca_boxwood", "rough_wood", (.42, .27, .125), True, .5, Tile=2.0, NormalPower=.5, RoughScale=.70, Fade=.2, CavityPower=.5)
    import scan_kit as sk
    sk.instance("hoca_yogurt", sk.LIB.load_asset(sk.SCAN + "/M_Plain"), Color=(.80, .775, .70), Roughness=.34, Specular=.5)


def props(folder, names=("HocaCane", "HocaKazan", "HocaKazanTers", "HocaYavru", "HocaKazanEl", "HocaDuduk", "HocaKasik")):
    """Art/hoca_props.py'nin modellerini alır; eksik malzemeleri döner."""
    import scan_kit as sk
    return {n: sk.model("%s/%s.glb" % (folder, n), kit.HOME + "/Kostum", "SM_" + n, n in ("HocaKazanTers", "HocaYavru")) for n in names}


def kavuk_in(folder):
    import scan_kit as sk
    return sk.model(folder + "/HocaKavuk.glb", kit.HOME + "/Kostum", "SM_HocaKavuk", True)


def crown(comps):
    """Kavuğu açık haritadaki Hoca'nın başına takar (kaydedilmez)."""
    import unreal
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); hat = acts.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); hat.set_actor_label("H_Kavuk"); c = hat.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(unreal.load_asset(kit.HOME + "/Kostum/SM_HocaKavuk")); rule = unreal.AttachmentRule.SNAP_TO_TARGET; hat.attach_to_component(comps["Face"], "head", rule, rule, unreal.AttachmentRule.KEEP_WORLD, False); return hat