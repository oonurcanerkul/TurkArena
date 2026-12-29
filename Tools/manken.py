"""Geçici ahşap talim mankeni: gerçek görseli henüz yapılmamış dövüşçülerin yerini tutar.

Epic'in motorla gelen ücretsiz mankeni ahşap kaplanır, Keloğlan'ın hareketleriyle dövüşür; başlığı ve adı kendi karakterinindir.
Bir karakterin gerçek görseli yapılınca DA_<ad> dosyası onunla değişir. DA_Yeniceri silinirse
eski silindir manken geri gelir; kod değişmez.

Editörün Python'unda: import manken; manken.build()
Manken dosyaları projede yoksa önce motorun Templates/TemplateResources/High/Characters/Content/Mannequins klasörü Content/Characters altına kopyalanır.
"""
import unreal

import scan_kit as kit

LIB = kit.LIB
FROM = "/Game/Characters/Mannequins"
HOME = "/Game/Arena/Fighters/Manken"
KEEP = {"/Meshes/SK_Mannequin": "SK_Manken", "/Meshes/SKM_Manny_Simple": "SKM_Manken", "/Textures/Manny/T_Manny_01_D": "T_Manken_1_D", "/Textures/Manny/T_Manny_01_BN": "T_Manken_1_N", "/Textures/Manny/T_Manny_01_MRA": "T_Manken_1_A",
        "/Textures/Manny/T_Manny_02_D": "T_Manken_2_D", "/Textures/Manny/T_Manny_02_BN": "T_Manken_2_N", "/Textures/Manny/T_Manny_02_MRA": "T_Manken_2_A"}
STAND_INS = ("Yeniceri",)                                                          # gerçek modeli yapılan listeden çıkar, yoksa üstüne yazılır


def bring():
    """Mankenin gereken dosyalarını oyunun klasörüne taşır."""
    for old, new in KEEP.items():
        if not LIB.does_asset_exist(HOME + "/" + new):
            LIB.rename_asset(FROM + old, HOME + "/" + new)
    return [n for n in KEEP.values() if not LIB.does_asset_exist(HOME + "/" + n)]


def wood(force=False):
    """Mankenin kendi kalıbı ve gölgesi, üstünde taranmış ahşap. Açık parçalar cilalı tahta, eklemler koyu meşe."""
    material, build = kit.new_material("M_Manken", force)
    if not build:
        return material
    material.set_editor_property("used_with_skeletal_mesh", True)
    g = kit.Graph(material); uv = g.node("TextureCoordinate"); fine = g.mul(uv, g.num("Tile", 2.2)); W = kit.SCAN + "/T_wood_table_worn_"
    shape, bump, mra = g.tex("Kalip", HOME + "/T_Manken_1_D", uv, "D"), g.tex("KalipN", HOME + "/T_Manken_1_N", uv, "N"), g.tex("KalipA", HOME + "/T_Manken_1_A", uv, "A")
    grain, rough, relief = g.tex("Ahsap", W + "D", fine, "D"), g.tex("AhsapA", W + "A", fine, "A"), g.tex("AhsapN", W + "N", fine, "N")
    mra.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    part = g.sat(g.mul(g.sub(g.mask(shape, "g"), g.num("Esik", .22)), 6.)); tone = g.lerp(g.color("Koyu", .085, .048, .026), g.color("Acik", .40, .245, .122), part); grain = g.lerp(1., g.mul(g.mask(grain, "g"), 34.), .85); shade = g.lerp(.45, 1., g.mask(mra, "b"))
    g.out(g.mul(g.mul(grain, tone), shade), "MP_BASE_COLOR"); g.out(g.lerp(.62, g.sat(g.mul(g.mask(rough, "g"), .72)), part), "MP_ROUGHNESS"); g.out(g.mask(mra, "b"), "MP_AMBIENT_OCCLUSION")
    both = g.node("MaterialFunctionCall", material_function=LIB.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals")); g.link(bump, both, "BaseNormal"); g.link(relief, both, "AdditionalNormal"); g.out(both, "MP_NORMAL")
    kit.EDIT.recompile_material(material); LIB.save_loaded_asset(material); return material


def look(name, body, first):
    """Bir dövüşçünün geçici görünüşü: manken, talim değneği, kendi başlığı."""
    path = "/Game/Arena/Fighters/DA_" + name
    if LIB.does_asset_exist(path):
        made = LIB.load_asset(path)
        if made.get_editor_property("mesh") != body:
            return name + ": gercek gorseli var, dokunulmadi"
    else:
        maker = unreal.DataAssetFactory(); maker.set_editor_property("data_asset_class", unreal.FighterLook); made = kit.TOOLS.create_asset("DA_" + name, "/Game/Arena/Fighters", unreal.FighterLook, maker)
    moves = {k: v for k, v in first.get_editor_property("moves").items() if str(k) not in ("Finisher", "Win")}; moves["Win"] = first.get_editor_property("moves")["Intro"]
    pose = lambda skeleton, bone: unreal.AnimPoseExtensions.get_bone_pose(unreal.AnimPoseExtensions.get_reference_pose(skeleton), bone, unreal.AnimPoseSpaces.WORLD); turn = lambda t: unreal.Transform(rotation=t.rotation.rotator())
    head = pose(body.skeleton, "head"); own = first.get_editor_property("loops")["Idle"].get_editor_property("clip").get_editor_property("skeleton"); socket = str(first.get_editor_property("weapon_socket"))
    grip = unreal.MathLibrary.make_relative_transform(unreal.MathLibrary.compose_transforms(first.get_editor_property("weapon_offset"), turn(pose(own, socket))), turn(pose(body.skeleton, socket)))      # iki iskeletin el kemiği aynı yöne bakmaz
    want = unreal.Transform(location=[0, 1.5, {"Hoca": 171., "Battal": 170., "Yeniceri": 171.}.get(name, 171.)], rotation=unreal.Rotator(roll=0, pitch=0, yaw=90), scale=[1, 1, 1])
    for key, value in dict(mesh=body, weapon=first.get_editor_property("weapon"), weapon_socket=first.get_editor_property("weapon_socket"), weapon_offset=grip, offhand_offset=unreal.Transform(scale=[.001, .001, .001]),
                           hat_offset=unreal.MathLibrary.make_relative_transform(want, head), moves=moves, loops=first.get_editor_property("loops")).items():
        made.set_editor_property(key, value)
    LIB.save_loaded_asset(made); return name


def build(force=False):
    lost = bring()
    if lost:
        return {"eksik": lost}
    body, first = LIB.load_asset(HOME + "/SKM_Manken"), LIB.load_asset("/Game/Arena/Fighters/DA_Keloglan"); bones = body.skeleton; own = first.get_editor_property("loops")["Idle"].get_editor_property("clip").get_editor_property("skeleton")
    bones.set_editor_property("compatible_skeletons", [own]); LIB.save_loaded_asset(bones); parent = wood(force); slots = list(body.materials)
    for k, slot in enumerate(slots):
        skin = kit.instance("Manken_%d" % (k + 1), parent)
        for key, tail in (("Kalip", "D"), ("KalipN", "N"), ("KalipA", "A")):
            kit.EDIT.set_material_instance_texture_parameter_value(skin, key, LIB.load_asset(HOME + "/T_Manken_%d_%s" % (k + 1, tail)))
        LIB.save_loaded_asset(skin); slot.set_editor_property("material_interface", skin)
    body.set_editor_property("materials", slots)
    for key in ("physics_asset", "post_process_anim_blueprint", "default_animating_rig"):
        body.set_editor_property(key, None)
    LIB.save_loaded_asset(body); return {"kuruldu": [look(name, body, first) for name in STAND_INS], "malzeme": [m.material_interface.get_path_name() for m in body.materials]}