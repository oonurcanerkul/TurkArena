"""Hoca'nın eşeğini Unreal'e alır: kemikli model, yürüyüş klibi, tel tel tüy, malzemeler ve BP_HocaEsek.
Çizim ve hesap: Art/donkey.py, Art/donkey_tack.py, Art/donkey_rig.py. Açık editörün Python'unda: import esek; esek.all(klasör)"""
import unreal

import keloglan
import scan_kit as kit

LIB, EDIT, TOOLS = kit.LIB, kit.EDIT, kit.TOOLS
HOME = "/Game/Arena/Fighters/Hoca/Esek"
MESH, CLIP, FUR, BIND, ACTOR = (HOME + "/" + n for n in ("SKM_HocaEsek", "AS_HocaEsek_Giris", "G_HocaEsek", "GB_HocaEsek", "BP_HocaEsek"))


# ---------- malzeme
def coat(force=True):
    """Tüyün altındaki deri: rengi köşede (karekökü yazılı), ince tüy yönsüz gürültüyle kırılır, kenarda tüy parıltısı."""
    m, build = kit.new_material("M_Coat", force, shading_model=unreal.MaterialShadingModel.MSM_CLOTH)
    if not build: return m
    g = kit.Graph(m); paint = g.mask(g.node("VertexColor"), "rgb"); color = g.mul(g.mul(paint, paint), g.num("Brightness", 1.)); where = g.one("VertexInterpolator", g.node("PreSkinnedPosition")); tex = lambda uv: g.link(uv, g.node("TextureSampleParameter2D", parameter_name="NoiseMap", texture=LIB.load_asset(kit.SCAN + "/T_Noise"), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, sampler_type=kit.NOISE_KIND()), "UVs")
    yz, xy = g.mask(where, "gb"), g.mask(where, "rg"); side = tex(g.mul(yz, g.num("HairTile", .16))); top = tex(g.mul(xy, g.num("HairTileB", .16))); n = g.one("Abs", g.mask(g.one("VertexInterpolator", g.node("PreSkinnedNormal")), "b")); hair = g.lerp((side, "B"), (top, "B"), g.sat(g.mul(g.sub(n, .45), 4.)))
    color = g.mul(color, g.add(.62, g.mul(hair, .76))); g.out(color, "MP_BASE_COLOR"); g.out(g.num("Roughness", .78), "MP_ROUGHNESS"); g.out(g.num("Specular", .28), "MP_SPECULAR"); g.out(g.mul(color, g.num("FuzzPower", 1.5)), "MP_SUBSURFACE_COLOR"); g.out(g.num("Fuzz", .5), "MP_CUSTOM_DATA0"); return kit.finish(m)


def painted(force=True):
    """Köşe renginden boyalı sert yüzey: göz, tırnak, diş, cam boncuk."""
    m, build = kit.new_material("M_Painted", force)
    if not build: return m
    g = kit.Graph(m); paint = g.mask(g.node("VertexColor"), "rgb"); g.out(g.mul(g.mul(paint, paint), g.num("Brightness", 1.)), "MP_BASE_COLOR"); g.out(g.num("Roughness", .3), "MP_ROUGHNESS"); g.out(g.num("Specular", .5), "MP_SPECULAR"); return kit.finish(m)


def strands(force=True):
    """Tel malzemesi: her telin rengi Alembic'teki groom_color'dan gelir (Unreal karekökünü saklar, burada karesi alınır)."""
    m, build = kit.new_material("M_FurStrands", force, shading_model=unreal.MaterialShadingModel.MSM_HAIR, two_sided=True)
    if not build: return m
    g = kit.Graph(m); a = g.node("HairAttributes"); g.out(g.mul(g.mul(g.mul((a, "BaseColor"), (a, "BaseColor")), (g.color("Tint", 1, 1, 1), "")), g.num("Brightness", 1.)), "MP_BASE_COLOR"); g.out(g.num("Roughness", .55), "MP_ROUGHNESS"); g.out(g.num("Specular", .22), "MP_SPECULAR"); g.out(g.num("Scatter", .5), "MP_METALLIC")
    EDIT.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_HAIR_STRANDS); EDIT.recompile_material(m); LIB.save_loaded_asset(m); return m


def paints(folder):
    """Dokumalar, ahşap, çuval, cam. Kilim desenleri Art/patterns.py'den (esek işi)."""
    dye = keloglan.dye; types = unreal.TextureCompressionSettings
    for name in ("heybe", "cul", "kolan"):
        for kind, setting in (("D", types.TC_BC7), ("N", types.TC_NORMALMAP), ("A", types.TC_MASKS)): kit.import_file("%s/T_%s_%s.png" % (folder, name, kind), kit.SCAN, "T_%s_%s" % (name, kind)); t = LIB.load_asset(kit.SCAN + "/T_%s_%s" % (name, kind)); t.set_editor_property("srgb", kind == "D"); t.set_editor_property("compression_settings", setting); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD); LIB.save_loaded_asset(t)
    for name in ("heybe", "cul", "kolan"): dye("donkey_" + name, name, (.80, .76, .72), saturation=.90, Tile=1, Fuzz=.34, FuzzPower=1.2, NormalPower=1.1, Fade=.34, CavityPower=.6, DirtColor=(.60, .48, .34), DirtPower=1.3)
    dye("donkey_felt", "caban", (.30, .245, .175), Tile=2.0, Fuzz=.55, FuzzPower=1.0, NormalPower=1.0, Fade=.30, DirtPower=1.5); dye("donkey_piping", "caban", (.23, .030, .022), Tile=3.0, Fuzz=.45, NormalPower=.8, Fade=.25, DirtPower=1.); dye("donkey_sack", "rough_linen", (.36, .275, .165), Tile=1.5, Fuzz=.22, NormalPower=1.4, Fade=.34, CavityPower=.7, DirtColor=(.45, .34, .22), DirtPower=1.6); dye("donkey_rope", "rough_linen", (.40, .30, .17), Tile=4, Fuzz=.35, NormalPower=1., Fade=.25, DirtPower=1.2)
    for name, color in (("red", (.33, .030, .022)), ("blue", (.022, .050, .15)), ("gold", (.46, .245, .045))): dye("donkey_yarn_" + name, "rough_linen", color, Tile=8, Fuzz=.5, FuzzPower=1.2, NormalPower=.9, Fade=.2, DirtPower=.8)
    dye("donkey_wood", "rough_wood", (.150, .078, .036), True, .55, Tile=1.2, NormalPower=.9, RoughScale=.72, Fade=.34, CavityPower=.7, DirtPower=1.3); paint = painted(); kit.instance("donkey_eye", paint, Roughness=.055, Specular=.75); kit.instance("donkey_hoof", paint, Roughness=.52, Specular=.45); kit.instance("donkey_bead", paint, Roughness=.07, Specular=.65); kit.instance("donkey_skin", coat(), Brightness=.72, FuzzPower=1.0, Fuzz=.35); return strands()


# ---------- model ve klip
def body(folder):
    """GLB'yi kemikli model ve klip olarak alır."""
    pipe = unreal.InterchangeGenericAssetsPipeline(); pipe.material_pipeline.set_editor_property("import_materials", False); pipe.material_pipeline.texture_pipeline.set_editor_property("import_textures", False); pipe.common_meshes_properties.set_editor_property("vertex_color_import_option", unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE); pipe.mesh_pipeline.set_editor_property("create_physics_asset", False)
    pipe.mesh_pipeline.set_editor_property("import_static_meshes", False); pipe.common_skeletal_meshes_and_animations_properties.set_editor_property("import_only_animations", False); stack = unreal.InterchangePipelineStackOverride(); stack.add_pipeline(pipe); inbox = HOME + "/Gelen"
    for old in (LIB.list_assets(inbox, True, False) if LIB.does_directory_exist(inbox) else []): LIB.delete_asset(old.split(".")[0])
    kit.import_file(folder + "/HocaEsek.glb", inbox, "HocaEsek", stack); return [(a.split(".")[0], LIB.load_asset(a).get_class().get_name()) for a in LIB.list_assets(inbox, True, False)]


def place():
    """Gelenleri kalıcı adlarına taşır, malzemeleri takar."""
    inbox = HOME + "/Gelen"; found = {}
    for a in LIB.list_assets(inbox, True, False): found.setdefault(LIB.load_asset(a).get_class().get_name(), []).append(a.split(".")[0])
    for kind, target in (("SkeletalMesh", MESH), ("Skeleton", HOME + "/SKEL_HocaEsek"), ("AnimSequence", CLIP)):
        if LIB.does_asset_exist(target): LIB.delete_asset(target)
        LIB.rename_asset(found[kind][0], target)
    mesh = LIB.load_asset(MESH); slots = list(mesh.materials); missing = []
    for s in slots:
        key = str(s.get_editor_property("material_slot_name")); path = kit.SCAN + "/MI_" + key
        if LIB.does_asset_exist(path): s.set_editor_property("material_interface", LIB.load_asset(path))
        else: missing.append(key)
    mesh.set_editor_property("materials", slots); LIB.save_loaded_asset(mesh); clip = LIB.load_asset(CLIP); LIB.save_loaded_asset(clip); LIB.save_loaded_asset(LIB.load_asset(HOME + "/SKEL_HocaEsek")); box = mesh.get_bounds(); return dict(missing=missing, seconds=clip.get_play_length(), origin=str(box.origin), extent=str(box.box_extent), left={k: v for k, v in found.items() if len(v) > 1})


# ---------- tüy
WIDE = (.044, .030)                                                                        # kısa tüyün ve uzun kılın eni (cm)
NEAR = (.55, 1.35)                                                                         # yakında çizilen tel payı ve kalınlık çarpanı: tüy girişin en pahalı parçası


def lods(g, near=NEAR):
    """Uzaklığa göre tel sayısı. Azalan tel kalınlaşır, post aynı sıklıkta görünür."""
    far = list(g.get_editor_property("hair_groups_lod"))
    for one in far: one.import_text("(LODs=((CurveDecimation=%f,VertexDecimation=0.8,ThicknessScale=%f),(CurveDecimation=0.4,VertexDecimation=0.7,AngularThreshold=2.0,ScreenSize=0.6,ThicknessScale=1.6),(CurveDecimation=0.25,VertexDecimation=0.6,AngularThreshold=4.0,ScreenSize=0.3,ThicknessScale=2.1),(CurveDecimation=0.12,VertexDecimation=0.45,AngularThreshold=8.0,ScreenSize=0.12,ThicknessScale=3.0)))" % near)
    g.set_editor_property("hair_groups_lod", far); return far


def fur(folder, wide=WIDE):
    task = unreal.AssetImportTask()
    for k, v in dict(filename=folder + "/esek_tuy.abc", destination_path=HOME, destination_name="G_HocaEsek", automated=True, replace_existing=True, save=True, options=unreal.GroomImportOptions(), factory=unreal.HairStrandsFactory()).items(): task.set_editor_property(k, v)
    TOOLS.import_asset_tasks([task]); g = LIB.load_asset(FUR); mi = kit.SCAN + "/MI_donkey_fur"
    if not LIB.does_asset_exist(mi): kit.instance("donkey_fur", LIB.load_asset(kit.SCAN + "/M_FurStrands"))
    slot = unreal.HairGroupsMaterial(); slot.set_editor_property("material", LIB.load_asset(mi)); slot.set_editor_property("slot_name", "Tuy"); g.set_editor_property("hair_groups_materials", [slot]); draw = list(g.get_editor_property("hair_groups_rendering"))
    for one, w in zip(draw, wide): one.import_text('(MaterialSlotName="Tuy",GeometrySettings=(HairWidth=%f,HairWidth_Override=True,HairRootScale=1.0,HairTipScale=0.35),ShadowSettings=(HairShadowDensity=0.5,bVoxelize=True),AdvancedSettings=(bUseStableRasterization=True))' % w)
    g.set_editor_property("hair_groups_rendering", draw); lods(g)
    LIB.save_loaded_asset(g); bind(g); return [[w for w in i.export_text().strip("()").split(",") if w.startswith(("NumCurves", "NumCurveV", "MaxCurve"))] for i in g.get_editor_property("hair_groups_info")]


def bind(g):
    """Tüyü modele bağlar; model yenilenince yeniden çağrılır."""
    if LIB.does_asset_exist(BIND): LIB.delete_asset(BIND)
    tie = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(BIND, g, LIB.load_asset(MESH), 100, None, 0); LIB.save_loaded_asset(tie); return tie


def renew(folder):
    """Yalnız model ve klip değişince: dokular ve tüy dosyası yeniden alınmaz."""
    for old in (ACTOR, BIND):                                                                # eski modeli tutarlar: kalırlarsa model silinmez, yenisi yerine geçemez
        if LIB.does_asset_exist(old): LIB.delete_asset(old)
    body(folder); out = place(); bind(LIB.load_asset(FUR)); return dict(model=out, parca=actor())


def actor():
    """BP_HocaEsek: kemikli model + ona bağlı tüy."""
    if LIB.does_asset_exist(ACTOR): LIB.delete_asset(ACTOR)
    make = unreal.BlueprintFactory(); make.set_editor_property("parent_class", unreal.Actor); bp = TOOLS.create_asset("BP_HocaEsek", HOME, unreal.Blueprint, make); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); root = sub.k2_gather_subobject_data_for_blueprint(bp)[0]; lib = unreal.SubobjectDataBlueprintFunctionLibrary
    beast, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.SkeletalMeshComponent, blueprint_context=bp)); sub.rename_subobject(beast, unreal.Text("Esek")); one = lib.get_object(sub.k2_find_subobject_data_from_handle(beast)); one.set_skeletal_mesh_asset(LIB.load_asset(MESH)); one.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    hair, why = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=beast, new_class=unreal.GroomComponent, blueprint_context=bp)); sub.rename_subobject(hair, unreal.Text("Tuy")); two = lib.get_object(sub.k2_find_subobject_data_from_handle(hair)); two.set_editor_property("groom_asset", LIB.load_asset(FUR)); two.set_editor_property("binding_asset", LIB.load_asset(BIND)); unreal.BlueprintEditorLibrary.compile_blueprint(bp); LIB.save_loaded_asset(bp); return [one.get_name(), two.get_name()]


def all(folder):
    """Bütün iş, sırayla. klasör: Art/donkey_rig.py çıktısı (HocaEsek.glb, esek_tuy.abc) ve Art/patterns.py desenleri."""
    paints(folder); body(folder); return dict(model=place(), tuy=fur(folder), parca=actor())


def show(where=(-191, 0, 1), yaw=0., time=1.0):
    """Açık haritaya koyar (kaydedilmez), klibin bir anında durdurur."""
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in acts.get_all_level_actors():
        if a.get_actor_label().startswith("H_Esek"): acts.destroy_actor(a)
    beast = acts.spawn_actor_from_class(LIB.load_blueprint_class(ACTOR), unreal.Vector(*where), unreal.Rotator(roll=0, pitch=0, yaw=yaw)); beast.set_actor_label("H_Esek"); c = beast.get_component_by_class(unreal.SkeletalMeshComponent)
    if time is not None: c.set_update_animation_in_editor(True); c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE); c.override_animation_data(LIB.load_asset(CLIP), False, False, float(time), 0.)
    return beast
