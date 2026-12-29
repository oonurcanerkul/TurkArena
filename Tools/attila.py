"""Attila'nın yüz, beden, ten ve kıl ölçüleri (Docs/ATTILA.md, tasarım resmi Docs/Attila). İşi keloglan.py'nin araçları yapar, kalip.py onları Attila'nın adıyla kurar.
Editörün Python'unda: import attila; who = attila.kit.make(); attila.shape(who) ... Sol taraf +X, ölçüler santimetre."""
import importlib
import os

import kalip

importlib.reload(kalip)
MIX = {"Kelvin": .36, "Jorge": .24, "Dominic": .28, "Bo": .12}                             # bozkır yüzü: enli elmacık, basık kök, ağır çene; hiçbirine eşit değil
PAIR = {                                                                                   # (sağ nokta, sol nokta): (dışa, öne, yukarı)
    (3, 30): (.22, .05, -.05), (63, 43): (.22, .06, -.04), (1, 28): (.22, .0, .0), (2, 29): (.18, .0, .0), (68, 46): (.12, .05, -.05),          # enli çene
    (58, 41): (.24, .12, .08), (11, 17): (-.06, -.22, .0), (66, 23): (-.06, -.18, .0),      # geniş, çıkık elmacık
    (22, 18): (.04, .0, .10), (44, 20): (.0, -.05, -.17), (51, 35): (.0, -.03, .05), (52, 36): (.0, -.02, .05),           # küçük, hafif çekik göz
    (10, 26): (.0, .08, -.06), (77, 24): (.0, .08, .0), (78, 25): (.0, .08, -.04),           # düz, ağır kaş kemiği
    (47, 31): (.0, -.03, -.05), (48, 32): (.05, .0, -.06)}                                   # kapalı, ağırbaşlı ağız
SOLO = {6: (.0, -.34, .0), 59: (.0, .06, .0), 64: (.0, -.10, -.06), 45: (.20, .0, .0), 67: (-.20, .0, .0), 5: (.0, .0, -.05), 62: (.0, .16, .0), 8: (.0, .14, .10), 12: (.0, .0, .28)}          # burnun kökü basık, kanatları geniş; çene ucu ağır
BODY = {"Height": 168., "Masculine/Feminine": -1.5, "Muscularity": .85, "Fat": .34, "Chest": 119., "Waist": 101., "Hip": 105.}
GROOM = {"Hair": "Hair/WI_Hair_S_LowPonytail", "Eyebrows": "Eyebrows/WI_Eyebrows_M_FlatThick", "Beard": "Beards/WI_Goatee_L_Scraggly", "Mustache": "Mustaches/WI_Mustache_L_Scraggly", "Eyelashes": "Eyelashes/WI_Eyelashes_S_Fine", "Peachfuzz": "Peachfuzz/WI_Peachfuzz_M_Thin"}
COLOUR = {"Hair": {"Melanin": .90, "Redness": .06}, "Eyebrows": {"Melanin": .94, "Redness": .06}, "Beard": {"Melanin": .84, "Redness": .06}, "Mustache": {"Melanin": .90, "Redness": .06}, "Eyelashes": {"Melanin": .97}}
SKIN = dict(u=.54, v=.58, texture=120, freckles=.12)
EYES = dict(u=.92, v=.10, pattern="IRIS004", edge=(.98, .05), power=1.1)

STRETCH = ("attila_wool", "attila_salvar", "attila_hide")
SEWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "ara_attila").replace("\\", "/")       # Art/attila_tailor.py ve Art/attila_dress.py buraya yazar

kit = kalip.kit("Attila", MIX=MIX, PAIR=PAIR, SOLO=SOLO, BODY=BODY, GROOM=GROOM, COLOUR=COLOUR, STRETCH=STRETCH)


def shape(who):
    """Yüzü, bedeni, teni ve gözü sıfırdan kurar."""
    kit.face(who, 1.12); kit.body(who); kit.skin(who, **SKIN); kit.eyes(who, **EYES)

# ---------- kırlaşma
GREY = {"Goatee_L_Scraggly": (.78, .52, .17), "Mustache_L_Scraggly": (.84, .34, .18), "Hair_S_LowPonytail": (.84, .22, .16), "Eyebrows_M_FlatThick": (.90, .05, .2)}          # (koyuluk, beyaz tel oranı, beyazların en koyu hali)


def grey():
    """Saça ve sakala tek tek ak teller karıştırır."""
    import unreal
    lib = unreal.MaterialEditingLibrary; done = []
    for path in [p.split(".")[0] for p in unreal.EditorAssetLibrary.list_assets(kit.BUILT + "/Grooms", True, False)]:
        name = path.split("/")[-1]; key = next((k for k in GREY if name.startswith("MI_") and k in name), None)
        if not key: continue
        dark, white, low = GREY[key]; made = unreal.load_asset(path); known = {str(n) for n in lib.get_scalar_parameter_names(made)}
        for k, v in dict(hairMelanin=dark, hairRedness=.06, MelaninVariationFine=.5, MelaninVariationRough=.35, WhiteAmount=white, WhiteMelininLow=low, WhiteMelininHigh=low * .3, WhiteMelaninVariation=.5, HairRoughness=.44, RoughnessVariation=.4).items():
            if k in known: lib.set_material_instance_scalar_parameter_value(made, k, float(v))
        lib.update_material_instance(made); unreal.EditorAssetLibrary.save_loaded_asset(made); done.append(name)
    return done


# ---------- kumaş, deri, demir, kemik
def fabrics():
    """Kostümün, kılıcın, kırbacın ve kılıç taşının malzemeleri."""
    import scan_kit as sk
    dye = kit.dye; iron = dict(Tile=1.3, MetalAdd=1, CavityPower=.5)
    dye("attila_wool", "caban", (.052, .0085, .014), Tile=2.2, Fuzz=.30, FuzzPower=1.1, NormalPower=1.1, Fade=.40, CavityPower=.5, DirtColor=(.34, .24, .16), DirtPower=1.3); dye("attila_salvar", "cotton_jersey", (.175, .150, .118), Tile=2.4, Fuzz=.30, NormalPower=1.1, Fade=.30, DirtPower=1.5); dye("attila_thread", "rough_linen", (.34, .25, .14), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3)
    dye("attila_hide", "brown_leather", (.052, .027, .015), True, .5, Tile=2.2, NormalPower=1.2, RoughScale=.95, Fade=.34, DirtPower=1.2); dye("attila_edge", "brown_leather", (.074, .036, .018), True, .5, Tile=3, NormalPower=1.1, RoughScale=.88, Fade=.40, DirtPower=1.1); dye("attila_belt", "brown_leather", (.082, .038, .018), True, .55, Tile=2.6, NormalPower=1.1, RoughScale=.74, Fade=.42, DirtPower=1.1)
    dye("attila_leather", "brown_leather", (.105, .054, .027), True, .55, Tile=2.2, NormalPower=1.2, RoughScale=.86, Fade=.42, DirtPower=1.4); dye("attila_sole", "brown_leather", (.040, .024, .015), True, .4, Tile=4, NormalPower=1, RoughScale=1.); dye("attila_fur", "brown_leather", (.050, .045, .040), True, .3, Tile=3, NormalPower=.6, RoughScale=1.15, Fade=.1, DirtPower=.4)
    dye("attila_scale", "metal_plate_02", (.115, .092, .078), True, .35, RoughScale=.92, RoughAdd=.12, Fade=.42, NormalPower=.8, DirtColor=(.16, .080, .042), DirtPower=1.3, **iron); dye("attila_iron", "metal_plate_02", (.20, .19, .18), True, .3, RoughScale=.75, RoughAdd=.06, Fade=.45, DirtColor=(.36, .20, .10), DirtPower=1.1, **iron); dye("attila_rivet", "metal_plate_02", (.36, .30, .22), True, .3, RoughScale=.65, RoughAdd=.04, Fade=.35, DirtColor=(.22, .14, .07), DirtPower=1.2, **iron)
    dye("attila_bone", "brown_leather", (.43, .315, .165), True, .12, Tile=3.2, NormalPower=.45, RoughScale=.92, Fade=.30, CavityPower=.7, DirtColor=(.21, .125, .062), DirtPower=1.35); dye("attila_gold", "metal_plate_02", (.74, .47, .155), True, .3, RoughScale=.52, RoughAdd=.02, Fade=.36, DirtColor=(.22, .14, .07), DirtPower=1.2, **iron)
    dye("attila_steel", "metal_plate_02", (.40, .395, .385), True, .2, RoughScale=.58, RoughAdd=.04, Fade=.42, NormalPower=.7, DirtColor=(.20, .12, .075), DirtPower=1.1, **iron); sk.instance("attila_ruby", sk.LIB.load_asset(sk.SCAN + "/M_Plain"), Color=(.30, .004, .007), Roughness=.07, Specular=.85); dye("attila_grip", "brown_leather", (.055, .028, .016), True, .45, Tile=3.4, NormalPower=1.1, RoughScale=.82, Fade=.45, DirtPower=1.2)
    dye("attila_whip", "brown_leather", (.060, .028, .014), True, .5, Tile=5, NormalPower=1.1, RoughScale=.70, Fade=.45, DirtPower=1.1); dye("attila_stone", "rock_3", (.150, .138, .122), True, .5, Tile=1.1, NormalPower=1.3, RoughScale=1.05, Fade=.40, CavityPower=.7, DirtColor=(.12, .12, .055), DirtPower=1.2); dye("attila_wood", "rough_wood", (.17, .095, .048), True, .5, Tile=2, NormalPower=.8, RoughScale=.9, Fade=.3, DirtPower=1.1); dye("attila_feather", "rough_linen", (.46, .41, .33), Tile=5, Fuzz=.4, NormalPower=.8, DirtPower=.8)


def props(folder, names=("AttilaKilic", "AttilaKirbac", "AttilaKirbacSap", "AttilaKirbacIp", "AttilaTas", "AttilaOk")):
    """Art/attila_props.py'nin modellerini alır; eksik malzemeleri döner. İp eğri boyunca büküldüğü için Nanite değildir."""
    import scan_kit as sk
    return {n: sk.model("%s/%s.glb" % (folder, n), kit.HOME + "/Kostum", "SM_" + n, n != "AttilaKirbacIp") for n in names}


# ---------- kurt kürkü
FUR, BIND, WIDE = kit.HOME + "/Kostum/G_AttilaKurk", kit.HOME + "/Kostum/GB_AttilaKurk", (.052, .064)


def fur(folder):
    """Art/attila_fur.py'nin tellerini alır, kostüm modeline bağlar ve BP_Attila'ya Kurk bileşeni olarak takar."""
    import askar
    import esek
    import unreal
    import scan_kit as sk
    lib = unreal.EditorAssetLibrary; home, name = FUR.rsplit("/", 1); task = unreal.AssetImportTask()
    for k, v in dict(filename=folder + "/attila_kurk.abc", destination_path=home, destination_name=name, automated=True, replace_existing=True, save=True, options=unreal.GroomImportOptions(), factory=unreal.HairStrandsFactory()).items(): task.set_editor_property(k, v)
    sk.TOOLS.import_asset_tasks([task]); g = lib.load_asset(FUR); sk.instance("attila_kurk", esek.strands(False), Roughness=.60, Specular=.20, Scatter=.60, Brightness=1.30, Tint=(1.04, 1., .94))
    slot = unreal.HairGroupsMaterial(); slot.set_editor_property("material", lib.load_asset(sk.SCAN + "/MI_attila_kurk")); slot.set_editor_property("slot_name", "Tuy"); g.set_editor_property("hair_groups_materials", [slot]); draw = list(g.get_editor_property("hair_groups_rendering"))
    for one, w in zip(draw, WIDE): one.import_text('(MaterialSlotName="Tuy",GeometrySettings=(HairWidth=%f,HairWidth_Override=True,HairRootScale=1.0,HairTipScale=0.25),ShadowSettings=(HairShadowDensity=0.5,bVoxelize=True),AdvancedSettings=(bUseStableRasterization=True))' % w)
    g.set_editor_property("hair_groups_rendering", draw); askar.lods(g)
    if lib.does_asset_exist(BIND): lib.delete_asset(BIND)
    tie = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(BIND, g, lib.load_asset(kit.HOME + "/Kostum/SKM_AttilaKostum"), 100, None, 0); lib.save_loaded_asset(g); lib.save_loaded_asset(tie)
    bp = unreal.load_asset(kit.BUILT + "/BP_Attila"); sub, have = kit.parts(bp)
    if "Kurk" not in have:
        handle, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have["Kostum"][0], new_class=unreal.GroomComponent, blueprint_context=bp))
        if not why.is_empty(): raise RuntimeError(str(why))
        sub.rename_subobject(handle, unreal.Text("Kurk")); sub, have = kit.parts(bp)
    one = have["Kurk"][1]; one.set_editor_property("groom_asset", g); one.set_editor_property("binding_asset", tie); unreal.BlueprintEditorLibrary.compile_blueprint(bp); lib.save_loaded_asset(bp)
    return [[w for w in i.export_text().strip("()").split(",") if w.startswith(("NumCurves", "NumCurveV", "MaxCurve"))] for i in g.get_editor_property("hair_groups_info")]


# ---------- saç
def hair(folder):
    """Art/attila_hair.py'nin saçını alır, yüz modeline bağlar ve BP_Attila'nın hazır saçının yerine takar."""
    import askar
    import esek
    import unreal
    import scan_kit as sk
    lib = unreal.EditorAssetLibrary; home, name = kit.HOME + "/Yuz", "G_AttilaSac"; path, bind = home + "/" + name, home + "/GB_AttilaSac"; task = unreal.AssetImportTask(); bp = unreal.load_asset(kit.BUILT + "/BP_Attila"); one = kit.parts(bp)[1]["Hair"][1]
    one.set_editor_property("binding_asset", None); unreal.BlueprintEditorLibrary.compile_blueprint(bp); lib.save_loaded_asset(bp, False); unreal.SystemLibrary.collect_garbage()  # bağ saçın tel sayısına göredir: önce çözülür, sonra silinip yeniden kurulur
    disk = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + bind[6:] + ".uasset"
    if lib.does_asset_exist(bind) and not lib.delete_asset(bind): raise RuntimeError("eski bag silinemedi: " + bind)
    if os.path.exists(disk): os.remove(disk)  # penceresiz kipte silinen dosya diskte kalıyor, yenisi GB_AttilaSac1 adını alıyordu
    for k, v in dict(filename=folder + "/attila_sac.abc", destination_path=home, destination_name=name, automated=True, replace_existing=True, save=True, options=unreal.GroomImportOptions(), factory=unreal.HairStrandsFactory()).items(): task.set_editor_property(k, v)
    sk.TOOLS.import_asset_tasks([task]); g = lib.load_asset(path); sk.instance("attila_sac", esek.strands(False), Roughness=.50, Specular=.14, Scatter=.16, Brightness=.46, Tint=(.93, 1., 1.12))
    slot = unreal.HairGroupsMaterial(); slot.set_editor_property("material", lib.load_asset(sk.SCAN + "/MI_attila_sac")); slot.set_editor_property("slot_name", "Sac"); g.set_editor_property("hair_groups_materials", [slot]); draw = list(g.get_editor_property("hair_groups_rendering"))
    for one, w in zip(draw, (.0150, .0095)): one.import_text('(MaterialSlotName="Sac",GeometrySettings=(HairWidth=%f,HairWidth_Override=True,HairRootScale=1.0,HairTipScale=0.45),ShadowSettings=(HairShadowDensity=0.6,bVoxelize=True),AdvancedSettings=(bUseStableRasterization=True))' % w)
    g.set_editor_property("hair_groups_rendering", draw); askar.lods(g); tie = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(bind, g, lib.load_asset(kit.BUILT + "/Face/SKM_MHC_Attila_FaceMesh"), 100, None, 0); lib.save_loaded_asset(g); lib.save_loaded_asset(tie)
    _, have = kit.parts(bp); one = have["Hair"][1]; one.set_editor_property("groom_asset", g); one.set_editor_property("binding_asset", tie); one.set_editor_property("override_materials", []); unreal.BlueprintEditorLibrary.compile_blueprint(bp); lib.save_loaded_asset(bp); return sorted(have)


def lash():
    """Kırbacın ipi: modeli, saptan çıktığı yer ve hareketlerdeki şak anları (Art/moves_attila.py: lash, intro, select). moves.look()'tan sonra çağrılır."""
    import unreal
    made = unreal.load_asset("/Game/Arena/Fighters/DA_Attila"); skin = unreal.load_asset(kit.HOME + "/Kostum/SM_AttilaKirbacIp").get_material(0).get_base_material()
    if not unreal.MaterialEditingLibrary.has_material_usage(skin, unreal.MaterialUsage.MATUSAGE_SPLINE_MESH): unreal.MaterialEditingLibrary.set_material_usage(skin, unreal.MaterialUsage.MATUSAGE_SPLINE_MESH); unreal.MaterialEditingLibrary.recompile_material(skin); unreal.EditorAssetLibrary.save_loaded_asset(skin)
    for key, value in dict(lash=unreal.load_asset(kit.HOME + "/Kostum/SM_AttilaKirbacIp"), lash_from=unreal.Vector(7., -2.9, -17.), lash_way=unreal.Vector(0., 0., -1.), lash_length=320., lash_cracks={"S1": .24, "Intro": .95, "Select": 1.85}).items(): made.set_editor_property(key, value)
    unreal.EditorAssetLibrary.save_loaded_asset(made); return {str(k): v for k, v in made.get_editor_property("lash_cracks").items()}


# ---------- kıyamet süvarileri
SHADE = dict(Renk=(.016, .015, .017), Kenar=(1., .52, .24), KenarGucu=.34)                  # gölge atlılar: koyu, ama gün batımı kenarlarını çizer


def horde(folder):
    """Bitiricideki gölge atlılar: Art/attila_atli.py'nin binicisi ve at ile binicinin ortak malzemesi. Erime: 0 görünür, 1 yok."""
    import unreal
    import scan_kit as sk
    m, _ = sk.new_material("M_Golge", True, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, dither_opacity_mask=True); g = sk.Graph(m); melt = g.num("Erime", 0.); place = g.node("LocalPosition"); time = g.node("Time")
    smoke = lambda size, speed: g.one("Noise", g.add(g.mul(place, size), g.link(g.mul(time, speed), g.link(g.node("Constant2Vector", r=0., g=0.), g.node("AppendVector"), "A"), "B")), "", scale=1., quality=1, levels=2, output_min=0., output_max=1., turbulence=False)
    left = g.sub(smoke(.055, .5), g.sub(g.mul(melt, 1.5), .25)); rim = g.link(g.node("Constant", r=3.2), g.node("Fresnel"), "ExponentIn"); burn = g.mul(g.sat(g.sub(1, g.mul(left, 5.))), g.sat(g.mul(melt, 8.)))
    g.out(g.color("Renk", .010, .011, .014), "MP_BASE_COLOR"); g.out(g.num("Puruz", .72), "MP_ROUGHNESS"); g.out(g.node("Constant", r=.3), "MP_SPECULAR"); g.out(g.add(g.mul(left, 6.), .4), "MP_OPACITY_MASK")
    g.out(g.add(g.mul(rim, g.mul((g.color("Kenar", .34, .42, .60), ""), g.num("KenarGucu", .55))), g.mul(burn, g.mul((g.color("Kor", 1., .30, .06), ""), g.num("KorGucu", 5.)))), "MP_EMISSIVE_COLOR")
    sk.finish(m); sk.instance("golge", m, **SHADE); return sk.model(folder + "/GolgeAtli.glb", "/Game/Arena/Props", "GolgeAtli", False)


PALM = (-7.0, 2.9, 0.)                                                                     # kılıcın kabzası avucun içinde


def view(place=(-191, 0, 1), yaw=0., armed=True):
    """BP_Attila'yı açık haritaya koyar (kaydedilmez): kılıç sağ, kırbaç sol elde."""
    import unreal
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in acts.get_all_level_actors():
        if a.get_actor_label().startswith("H_") or a.get_class().get_name() == "MetaHumanDefaultEditorPipelineActor": acts.destroy_actor(a)
    man = acts.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(kit.BUILT + "/BP_Attila"), unreal.Vector(*place), unreal.Rotator(roll=0, pitch=0, yaw=yaw)); man.set_actor_label("H_Attila"); at = unreal.Vector(place[0] + 96, 150, 205); key = acts.spawn_actor_from_class(unreal.RectLight, at, unreal.MathLibrary.find_look_at_rotation(at, unreal.Vector(place[0], 0, 150))); key.set_actor_label("H_isik")
    lamp = key.light_component; lamp.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=9., source_width=160., source_height=160., attenuation_radius=700., light_color=unreal.Color(r=255, g=232, b=210), volumetric_scattering_intensity=0.).items(): lamp.set_editor_property(k, v)
    comps = {c.get_name(): c for c in man.get_components_by_class(unreal.SceneComponent)}
    if "Kostum" in comps: comps["Kostum"].set_leader_pose_component(comps["Body"], True, False)
    rule = unreal.AttachmentRule.SNAP_TO_TARGET
    for name, bone, off in (("SM_AttilaKilic", "hand_r", PALM), ("SM_AttilaKirbac", "hand_l", None)) if armed else ():
        one = acts.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); one.set_actor_label("H_" + name); c = one.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(unreal.load_asset(kit.HOME + "/Kostum/" + name)); one.attach_to_component(comps["Body"], bone, rule, rule, unreal.AttachmentRule.KEEP_WORLD, False)
        if off: one.set_actor_relative_location(unreal.Vector(*off), False, False)
    return man, comps


# ---------- hareketler ve yüz
_b = lambda name, value: {name + "L": value, name + "R": value}
_f = lambda name, value: {name + side: value for side in ("UL", "UR", "DL", "DR")}
MOODS = {                                                                                  # (geçiş hızı, bakış kayması, MetaHuman ifade değerleri): taş gibi yüz; öfkesi gözünde ve burnunda durur
    "Idle": (3., .03, dict(_b("eyeBlink", .10), **_b("browDown", .34), **_b("eyeSquintInner", .36), **_b("browLateral", .14), **_f("mouthPress", .12), **_b("mouthCornerDepress", .16))),
    "Strike": (20., .02, dict(_b("browDown", .90), **_b("browLateral", .45), **_b("eyeSquintInner", .40), **_b("noseWrinkle", .55), **_b("mouthStretch", .30), **_b("mouthLowerLipDepress", .42), **_b("mouthUpperLipRaise", .35), **_b("jawClench", .5), jawOpen=.14)),
    "Skill": (12., .02, dict(_b("browDown", .72), **_b("browLateral", .30), **_b("eyeSquintInner", .55), **_f("mouthPress", .40), **_b("jawClench", .6), **_b("noseWrinkle", .18))),
    "Block": (18., .02, dict(_b("browDown", .74), **_b("browLateral", .30), **_b("eyeSquintInner", .60), **_b("eyeCheekRaise", .28), **_f("mouthPress", .55), **_b("jawClench", .7))),
    "Dodge": (22., .03, dict(_b("browDown", .52), **_b("eyeSquintInner", .38), **_f("mouthPress", .35))),
    "Hit": (30., .0, dict(_b("eyeBlink", .65), **_b("browDown", .88), **_b("browLateral", .5), **_b("eyeCheekRaise", .55), **_b("noseWrinkle", .60), **_b("mouthStretch", .45), **_b("mouthLowerLipDepress", .45), **_b("jawClench", .6), jawOpen=.14)),
    "Stun": (5., .5, dict(_b("eyeBlink", .45), **_b("eyeRelax", .5), **_b("browRaiseIn", .40), **_b("browDown", .20), **_f("mouthFunnel", .15), jawOpen=.22)),
    "Ko": (6., .0, dict(_b("eyeBlink", 1.), **_b("eyeRelax", .6), **_b("browRaiseIn", .12), jawOpen=.12)),
    "Win": (3., .03, dict(_b("eyeBlink", .12), **_b("browDown", .18), **_b("eyeSquintInner", .42), **_b("eyeCheekRaise", .10), **_f("mouthPress", .10), mouthCornerPullL=.10)),          # ufka bakar, gülmez
    "Intro": (5., .03, dict(_b("eyeBlink", .10), **_b("browDown", .58), **_b("browLateral", .22), **_b("eyeSquintInner", .48), **_f("mouthPress", .18), **_b("jawClench", .4), **_b("mouthCornerDepress", .15))),
    "Special": (12., .0, dict(_b("browDown", .80), **_b("browLateral", .40), **_b("eyeWiden", .22), **_b("noseWrinkle", .50), **_b("mouthStretch", .35), **_b("mouthLowerLipDepress", .50), **_b("mouthUpperLipRaise", .40), jawOpen=.58)),          # göğe haykırır
    "Finisher": (6., .0, dict(_b("browDown", .66), **_b("browLateral", .25), **_b("eyeSquintInner", .30), **_b("eyeWiden", .15), **_b("noseWrinkle", .25), **_f("mouthPress", .25), **_b("jawClench", .5))),
    "Select": (4., .02, dict(_b("eyeBlink", .10), **_b("browDown", .42), **_b("browLateral", .15), **_b("eyeSquintInner", .44), **_f("mouthPress", .16), **_b("jawClench", .25), **_b("mouthCornerDepress", .12))),
}
moves = kalip.moves("Attila", kit, MOODS=MOODS, PALM=PALM, FILE=SEWN + "/attila_hareket.json", WEAPON="SM_AttilaKilic", HAT=None, OFFHAND="SM_AttilaKirbac", HANDS={"S1": "SM_AttilaKirbacSap", "Intro": "SM_AttilaKirbacSap", "Select": "SM_AttilaKirbacSap", "Win": None}, FLOOR={"Win": "SM_AttilaTas"}, SOUNDS={"Intro": "KirbacGiris", "Select": "SecAttila", "S1": "KirbacSavur", "S1Cast": "KirbacSak", "Floor": "TasKilic"}, COVERED=("clavicle_l", "clavicle_r"), ROBE=1., PANTS=4.,
                    BLEND={"Light1": (.03, .18), "Light2": (.02, .18), "Light3": (.03, .2), "Heavy": (.06, .22), "S1": (.03, .18), "S2": (.05, .2), "Special": (.05, .2), "Dodge": (.04, .14), "Hit": (.02, .18), "Stun": (.12, .2), "Ko": (.05, .3), "Win": (.3, .3), "Intro": (0, .35), "Finisher": (.2, .3), "Select": (0, .3)},
                    SHOT=dict(seconds=2.9, title=1.0, hold=.25, start=(320, 150, 70), end=(215, -58, 140), look_start=(0, 0, 100), look_end=(0, 0, 134), fill=12., lift=.55))          # alçaktan, kırbacın yanından geçip yüze gelir
