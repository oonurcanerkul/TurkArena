"""Askar'ı Unreal'e alır: kemikli model, dörtnal ve saha klipleri, tüy, malzemeler ve BP_Askar.
Açık editörün Python'unda: import askar; askar.all(klasör, adımlar)"""
import unreal

import esek
import keloglan
import scan_kit as kit

LIB, EDIT, TOOLS = kit.LIB, kit.EDIT, kit.TOOLS
HOME = "/Game/Arena/Fighters/Battal/Askar"
MESH, SKELETON, DORTNAL, SAHA, FUR, BIND, ACTOR = (
    HOME + "/" + n for n in
    ("SKM_Askar", "SKEL_Askar", "AS_Askar_Dortnal", "AS_Askar_Saha",
     "G_Askar", "GB_Askar", "BP_Askar")
)


def coat(force=True):
    """At derisi: iki UV fotoğrafını köşe kırmızısıyla karıştırır, yeşille kuytu gölgesi verir."""
    m, build = kit.new_material("M_HorseCoat", force, shading_model=unreal.MaterialShadingModel.MSM_CLOTH)
    if not build:
        return m
    g = kit.Graph(m)
    paint = g.node("VertexColor")
    uv0 = g.node("TextureCoordinate", coordinate_index=0)
    uv1 = g.node("TextureCoordinate", coordinate_index=1)
    tex = lambda uv: g.tex("CoatMap", kit.SCAN + "/T_Askar_D", uv, "D")
    color = g.lerp((tex(uv1), "RGB"), (tex(uv0), "RGB"), (paint, "R"))
    ao = g.lerp(1, (paint, "G"), g.num("AoPower", 1))
    color = g.mul(g.mul(color, g.num("Brightness", 1)), ao)

    where = g.one("VertexInterpolator", g.node("PreSkinnedPosition"))
    yz, xy = g.mask(where, "gb"), g.mask(where, "rg")
    noise = lambda uv: g.link(
        uv,
        g.node("TextureSampleParameter2D", parameter_name="HairNoise",
               texture=LIB.load_asset(kit.SCAN + "/T_Noise"),
               sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS,
               sampler_type=kit.NOISE_KIND()),
        "UVs")
    side = noise(g.mul(yz, g.num("HairTile", .16)))
    top = noise(g.mul(xy, g.num("HairTileB", .16)))
    normal = g.one("VertexInterpolator", g.node("PreSkinnedNormal"))
    n = g.one("Abs", g.mask(normal, "b"))
    hair = g.lerp((side, "B"), (top, "B"), g.sat(g.mul(g.sub(n, .45), 4)))
    color = g.mul(color, g.add(.62, g.mul(hair, g.num("HairAmount", .76))))

    g.out(color, "MP_BASE_COLOR")
    g.out(ao, "MP_AMBIENT_OCCLUSION")
    g.out(g.num("Roughness", .62), "MP_ROUGHNESS")
    g.out(g.num("Specular", .34), "MP_SPECULAR")
    g.out(g.mul(color, g.num("FuzzPower", .9)), "MP_SUBSURFACE_COLOR")
    g.out(g.num("Fuzz", .30), "MP_CUSTOM_DATA0")
    return kit.finish(m)


def paints(folder):
    """Askar dokularını alır, at derisi, toynak, göz, örtü ve tel malzemelerini kurar."""
    for name, setting, srgb, group in (
        ("T_Askar_D", unreal.TextureCompressionSettings.TC_BC7, True, unreal.TextureGroup.TEXTUREGROUP_CHARACTER),
        ("T_ortu_D", unreal.TextureCompressionSettings.TC_BC7, True, unreal.TextureGroup.TEXTUREGROUP_WORLD),
        ("T_ortu_N", unreal.TextureCompressionSettings.TC_NORMALMAP, False, unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP),
        ("T_ortu_A", unreal.TextureCompressionSettings.TC_MASKS, False, unreal.TextureGroup.TEXTUREGROUP_WORLD),
    ):
        kit.import_file(folder + "/" + name + ".png", kit.SCAN, name)
        texture = LIB.load_asset(kit.SCAN + "/" + name)
        if not texture:
            raise RuntimeError("Doku alınamadı: " + name)
        texture.set_editor_property("srgb", srgb)
        texture.set_editor_property("compression_settings", setting)
        texture.set_editor_property("lod_group", group)
        LIB.save_loaded_asset(texture)

    kit.instance("horse_coat", coat(), Roughness=.74, Specular=.22, Fuzz=.12, FuzzPower=.55, Brightness=.74,
                 HairTile=.047, HairTileB=.041, HairAmount=.22)
    kit.instance("horse_hoof", coat(False), Roughness=.48, Fuzz=0, HairAmount=.15, HairTile=.047, HairTileB=.041, Brightness=.42)
    kit.instance("horse_eye", esek.painted(False), Roughness=.05, Specular=.8)
    keloglan.dye("horse_steel", "metal_plate_02", (.40, .395, .38), True, .2, Tile=1.2, MetalAdd=1, RoughScale=.72, RoughAdd=.15,
                 Fade=.40, NormalPower=.55, CavityPower=.5, DirtColor=(.26, .17, .11), DirtPower=.9)
    keloglan.dye("horse_iron", "metal_plate_02", (.17, .165, .155), True, .2, Tile=1.2, MetalAdd=1, RoughScale=.85, RoughAdd=.10,
                 Fade=.40, NormalPower=.8, CavityPower=.6, DirtColor=(.20, .12, .07), DirtPower=1.)
    keloglan.dye("horse_ortu", "ortu", (.80, .76, .72),
                 saturation=.90, Tile=1, Fuzz=.34, FuzzPower=1.2,
                 NormalPower=1.1, Fade=.34, CavityPower=.6,
                 DirtColor=(.60, .48, .34), DirtPower=.25)


def body(folder):
    """Askar.glb'yi Gelen klasörüne malzemesiz, köşe renklerini yenileyerek alır."""
    pipe = unreal.InterchangeGenericAssetsPipeline()
    pipe.material_pipeline.set_editor_property("import_materials", False)
    pipe.material_pipeline.texture_pipeline.set_editor_property("import_textures", False)
    pipe.common_meshes_properties.set_editor_property(
        "vertex_color_import_option", unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE)
    pipe.mesh_pipeline.set_editor_property("create_physics_asset", False)
    pipe.mesh_pipeline.set_editor_property("import_static_meshes", False)
    pipe.common_skeletal_meshes_and_animations_properties.set_editor_property(
        "import_only_animations", False)
    pipe.animation_pipeline.set_editor_property("custom_bone_animation_sample_rate", 60)                     # dörtnal hızlı: 30 kare toynağı köşeli döndürür
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(pipe)
    inbox = HOME + "/Gelen"
    if LIB.does_directory_exist(inbox):
        for old in LIB.list_assets(inbox, True, False):
            LIB.delete_asset(old.split(".")[0])
    kit.import_file(folder + "/Askar.glb", inbox, "Askar", stack)
    assets = LIB.list_assets(inbox, True, False)
    if not assets:
        raise RuntimeError("Askar.glb içe aktarılamadı")
    return [(a.split(".")[0], LIB.load_asset(a).get_class().get_name()) for a in assets]


def place():
    """Gelen modeli ve iki klibi kalıcı adlarına taşır, yuvalara MI malzemelerini takar."""
    inbox = HOME + "/Gelen"
    if not LIB.does_directory_exist(inbox):
        raise RuntimeError("Gelen klasörü yok: " + inbox)
    found = {}
    for asset in LIB.list_assets(inbox, True, False):
        obj = LIB.load_asset(asset)
        if not obj:
            raise RuntimeError("Gelen varlığı yüklenemedi: " + asset)
        found.setdefault(obj.get_class().get_name(), []).append(asset.split(".")[0])

    meshes = found.get("SkeletalMesh", [])
    skeletons = found.get("Skeleton", [])
    clips = found.get("AnimSequence", [])
    if len(meshes) != 1 or len(skeletons) != 1 or len(clips) != 2:
        raise RuntimeError("Askar.glb beklenen varlıkları vermedi: %s" % found)

    for target in (ACTOR, BIND, DORTNAL, SAHA, MESH, SKELETON):                                           # bağlı olan önce: iskelet giderse klip yüklenemez
        if LIB.does_asset_exist(target):
            LIB.delete_asset(target)
    LIB.rename_asset(meshes[0], MESH)
    LIB.rename_asset(skeletons[0], SKELETON)

    timed = []
    for path in clips:
        clip = LIB.load_asset(path)
        timed.append((float(clip.get_play_length()), path))
    timed.sort()
    if timed[0][0] >= .7 or timed[1][0] < .7:
        raise RuntimeError("Dörtnal ve saha klip süreleri beklenen eşikte değil: %s" % [x[0] for x in timed])
    LIB.rename_asset(timed[0][1], DORTNAL)
    LIB.rename_asset(timed[1][1], SAHA)

    mesh = LIB.load_asset(MESH)
    if not mesh:
        raise RuntimeError("Skeletal mesh yüklenemedi: " + MESH)
    slots = list(mesh.get_editor_property("materials"))
    missing = []
    for slot in slots:
        key = str(slot.get_editor_property("material_slot_name"))
        path = kit.SCAN + "/MI_" + key
        if LIB.does_asset_exist(path):
            slot.set_editor_property("material_interface", LIB.load_asset(path))
        else:
            missing.append(key)
    mesh.set_editor_property("materials", slots)
    for path in (MESH, SKELETON, DORTNAL, SAHA):
        asset = LIB.load_asset(path)
        if not asset:
            raise RuntimeError("Varlık yüklenemedi: " + path)
        LIB.save_loaded_asset(asset)
    box = mesh.get_bounds()
    return dict(missing=missing, seconds={
        "Dortnal": float(LIB.load_asset(DORTNAL).get_play_length()),
        "Saha": float(LIB.load_asset(SAHA).get_play_length())},
        origin=str(box.origin), extent=str(box.box_extent),
        left={k: v for k, v in found.items() if len(v) > 1})


WIDE = (.040, .050)


def lods(g):
    """Uzaklık LOD'larını tüy gruplarına yazar."""
    far = list(g.get_editor_property("hair_groups_lod"))
    if len(far) != 2:
        raise RuntimeError("Groom iki grup bekliyor, bulunan: %d" % len(far))
    for one in far:
        one.import_text(
            "(LODs=((CurveDecimation=0.55,VertexDecimation=0.8,ThicknessScale=1.35),"
            "(CurveDecimation=0.4,VertexDecimation=0.7,AngularThreshold=2.0,ScreenSize=0.6,ThicknessScale=1.6),"
            "(CurveDecimation=0.25,VertexDecimation=0.6,AngularThreshold=4.0,ScreenSize=0.3,ThicknessScale=2.1),"
            "(CurveDecimation=0.12,VertexDecimation=0.45,AngularThreshold=8.0,ScreenSize=0.12,ThicknessScale=3.0)))")
    g.set_editor_property("hair_groups_lod", far)
    return far


def fur(folder):
    """Alembic tüyünü alır: kısa post ve uzun yele/kuyruk, Askar'a bağlı."""
    task = unreal.AssetImportTask()
    for key, value in dict(
        filename=folder + "/askar_tuy.abc", destination_path=HOME,
        destination_name="G_Askar", automated=True, replace_existing=True,
        save=True, options=unreal.GroomImportOptions(),
        factory=unreal.HairStrandsFactory()).items():
        task.set_editor_property(key, value)
    TOOLS.import_asset_tasks([task])
    g = LIB.load_asset(FUR)
    if not g:
        raise RuntimeError("Groom alınamadı: " + FUR)

    mi_path = kit.SCAN + "/MI_horse_fur"
    if not LIB.does_asset_exist(mi_path):
        kit.instance("horse_fur", esek.strands(False))
    mi = LIB.load_asset(mi_path)
    if not mi:
        raise RuntimeError("Tüy malzeme örneği yok: " + mi_path)
    slot = unreal.HairGroupsMaterial()
    slot.set_editor_property("material", mi)
    slot.set_editor_property("slot_name", "Tuy")
    g.set_editor_property("hair_groups_materials", [slot])

    draw = list(g.get_editor_property("hair_groups_rendering"))
    if len(draw) != 2:
        raise RuntimeError("Groom iki çizim grubu bekliyor, bulunan: %d" % len(draw))
    for index, (one, width) in enumerate(zip(draw, WIDE)):
        one.import_text(
            '(MaterialSlotName="Tuy",GeometrySettings=(HairWidth=%f,HairWidth_Override=True,'
            'HairRootScale=1.0,HairTipScale=0.30),ShadowSettings=(HairShadowDensity=0.5,'
            'bVoxelize=True),AdvancedSettings=(bUseStableRasterization=True))' % width)
    g.set_editor_property("hair_groups_rendering", draw)
    lods(g)

    if LIB.does_asset_exist(BIND):
        LIB.delete_asset(BIND)
    tie = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(
        BIND, g, LIB.load_asset(MESH), 100, None, 0)
    if not tie:
        raise RuntimeError("Groom binding oluşturulamadı: " + BIND)
    LIB.save_loaded_asset(g)
    LIB.save_loaded_asset(tie)
    return [[w for w in i.export_text().strip("()").split(",")
             if w.startswith(("NumCurves", "NumCurveV", "MaxCurve"))]
            for i in g.get_editor_property("hair_groups_info")]


def actor():
    """BP_Askar: At adlı kemikli model ve ona bağlı Tuy groom bileşeni."""
    if LIB.does_asset_exist(ACTOR):
        LIB.delete_asset(ACTOR)
    make = unreal.BlueprintFactory()
    make.set_editor_property("parent_class", unreal.Actor)
    bp = TOOLS.create_asset("BP_Askar", HOME, unreal.Blueprint, make)
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sub.k2_gather_subobject_data_for_blueprint(bp)[0]
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    beast, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.SkeletalMeshComponent,
        blueprint_context=bp))
    if str(why):
        raise RuntimeError("At bileşeni eklenemedi: " + str(why))
    sub.rename_subobject(beast, unreal.Text("At"))
    one = lib.get_object(sub.k2_find_subobject_data_from_handle(beast))
    one.set_skeletal_mesh_asset(LIB.load_asset(MESH))
    one.set_editor_property(
        "visibility_based_anim_tick_option",
        unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)

    hair, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=beast, new_class=unreal.GroomComponent,
        blueprint_context=bp))
    if str(why):
        raise RuntimeError("Tuy bileşeni eklenemedi: " + str(why))
    sub.rename_subobject(hair, unreal.Text("Tuy"))
    two = lib.get_object(sub.k2_find_subobject_data_from_handle(hair))
    two.set_editor_property("groom_asset", LIB.load_asset(FUR))
    two.set_editor_property("binding_asset", LIB.load_asset(BIND))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    LIB.save_loaded_asset(bp)
    return [one.get_name(), two.get_name()]


def bind(steps, names=("DA_Battal", "DA_Keloglan")):
    """Dövüşçü veri varlıklarına hücum atını ekler, diğer yoldaşları korur."""
    result = {}
    for name in names:
        path = "/Game/Arena/Fighters/" + name
        da = LIB.load_asset(path)
        if not da:
            raise RuntimeError("Dövüşçü veri varlığı yok: " + path)
        mates = da.get_editor_property("mates")
        copied = {str(k): v for k, v in mates.items()}
        one = unreal.ArenaMate()
        one.set_editor_property("actor", LIB.load_blueprint_class(ACTOR))
        one.set_editor_property("clip", LIB.load_asset(DORTNAL))
        one.set_editor_property("end", LIB.load_asset(SAHA))
        one.set_editor_property("saddle", 0.0)
        one.set_editor_property("drop", 0.0)
        one.set_editor_property("steps", [float(s) for s in steps])
        copied["Charge"] = one
        da.modify()
        da.set_editor_property("mates", copied)
        LIB.save_loaded_asset(da, False)
        result[name] = list(copied.keys())
    return result


def all(folder, steps):
    """Kurulum sırası: malzemeler, GLB, kalıcı varlıklar, groom, BP ve dövüşçü kayıtları."""
    paints(folder)
    body(folder)
    model = place()
    hair = fur(folder)
    part = actor()
    mates = bind(steps)
    return dict(model=model, tuy=hair, parca=part, mates=mates)


def show(where=(0, 0, 0), yaw=0., clip="Dortnal", time=.1):
    """Açık haritaya H_Askar koyar, istenen klipte durdurur."""
    clips = {"Dortnal": DORTNAL, "Saha": SAHA}
    if clip not in clips:
        raise ValueError("Klip Dortnal veya Saha olmalı: " + str(clip))
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in acts.get_all_level_actors():
        if a.get_actor_label().startswith("H_Askar"):
            acts.destroy_actor(a)
    beast = acts.spawn_actor_from_class(
        LIB.load_blueprint_class(ACTOR), unreal.Vector(*where),
        unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    beast.set_actor_label("H_Askar")
    component = beast.get_component_by_class(unreal.SkeletalMeshComponent)
    if time is not None:
        component.set_update_animation_in_editor(True)
        component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        component.override_animation_data(
            LIB.load_asset(clips[clip]), False, False, float(time), 0.)
    return beast
