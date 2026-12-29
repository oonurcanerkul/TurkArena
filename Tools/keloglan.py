"""Keloğlan'ın yüzünü, bedenini, tenini ve kıllarını Docs/KELOGLAN.md tarifine göre biçimlendirir (MetaHuman Creator, editör Python'u).
Sol taraf +X. Ölçüler santimetre."""
import unreal

ASSET = "/Game/Arena/Fighters/Keloglan/MHC_Keloglan"
MIX = {"Mateo": .40, "Orlando": .26, "Victor": .18, "Kelvin": .16}                         # temel yüz: dört hazır yüzün karışımı, hiçbirine eşit değil
PAIR = {                                                                                   # (sağ nokta, sol nokta): (dışa, öne, yukarı)
    (3, 30): (-.36, .08, -.30), (63, 43): (-.52, .0, -.12), (1, 28): (-.56, .05, .0), (55, 21): (-.34, .0, .0), (2, 29): (-.34, .0, .0), (68, 46): (-.20, .0, .0),   # dar, net çene
    (54, 38): (.28, .08, .0), (56, 39): (.52, .10, .05),                                    # hafif açık kulak
    (22, 18): (.05, .0, .17), (33, 19): (.0, .0, -.06), (44, 20): (.0, .0, -.05), (51, 35): (.0, .0, -.02), (52, 36): (.0, .0, -.07),     # hafif çekik göz
    (58, 41): (.14, .05, .06), (11, 17): (-.03, -.20, .0), (66, 23): (-.08, -.10, .0),      # elmacık kemiği, gergin yanak
    (47, 31): (.0, -.05, -.13), (49, 34): (.0, -.02, -.02), (48, 32): (.08, .0, .05),       # ince üst dudak, kenarı hafif yukarıda
    (78, 25): (.0, .05, -.05), (10, 26): (.0, .06, -.10), (77, 24): (-.05, .05, -.05)}      # düz kaş
SOLO = {60: (.0, .0, .55), 7: (.0, .0, .22), 62: (.0, .16, -.36), 8: (.0, .10, -.30), 12: (.0, .0, -.1), 5: (.0, -.06, -.16),
        64: (-.15, .12, -.04), 6: (-.11, .13, .0), 65: (-.10, .0, .0), 45: (-.09, .0, .0), 67: (-.11, .0, .0), 59: (-.03, .04, .0),                                 # burun: hafif kemerli, sağa kaçık
        26: (.0, .0, .30), 24: (.0, .0, .12), 25: (.0, .0, .16), 27: (.0, .0, .12)}         # sol kaş yukarıda
BODY = {"Height": 174., "Masculine/Feminine": -1.15, "Muscularity": .55, "Fat": -.75, "Chest": 95., "Waist": 76., "Hip": 92.}
WARDROBE = "/MetaHumanCharacter/Optional/Grooms/Bindings/%s/%s"
GROOM = {"Hair": "Hair/WI_Hair_S_BaldingStubble", "Eyebrows": "Eyebrows/WI_Eyebrows_M_Thick", "Beard": "Beards/WI_Beard_S_Stubble", "Mustache": "Mustaches/WI_Mustache_S_Stubble", "Eyelashes": "Eyelashes/WI_Eyelashes_S_Fine", "Peachfuzz": "Peachfuzz/WI_Peachfuzz_M_Thin"}

COLOUR = {"Hair": {"Melanin": .82, "Redness": .22}, "Eyebrows": {"Melanin": .86, "Redness": .18}, "Beard": {"Melanin": .80, "Redness": .25}, "Mustache": {"Melanin": .80, "Redness": .25}, "Eyelashes": {"Melanin": .95}}


def subsystem():
    return unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)


def hold(who):
    sub = subsystem()
    if not (sub.is_object_added_for_editing(who) or sub.try_add_object_to_edit(who)):
        raise RuntimeError("karakter duzenlemeye acilamadi")
    return sub


def make():
    """Karakter varlığını bulur ya da oluşturur."""
    if unreal.EditorAssetLibrary.does_asset_exist(ASSET):
        return unreal.load_asset(ASSET)
    folder, name = ASSET.rsplit("/", 1)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.MetaHumanCharacter, unreal.new_object(unreal.MetaHumanCharacterFactoryNew))


def face(who, power=1.12):
    """Katsayı dizisi boyut bilgisi de taşır: bütün yüzlerde aynı olan değerlere dokunulmaz."""
    sub = hold(who); rows = {}
    for name in list(MIX) + ["Lorenzo", "Bruce", "Trey"]:
        other = unreal.load_asset("/MetaHumanCharacter/Optional/Presets/" + name); sub.try_add_object_to_edit(other); rows[name] = list(sub.get_face_model_coefficients(other)); sub.remove_object_to_edit(other)
    size = min(len(r) for r in rows.values()); made = []
    for k in range(size):
        column = [r[k] for r in rows.values()]
        if max(column) - min(column) < 1e-6:
            made.append(column[0]); continue
        mean = sum(column) / len(column); mixed = sum(rows[n][k] * w for n, w in MIX.items()); made.append(mean + (mixed - mean) * power)
    sub.set_face_model_coefficients(who, made); sub.commit_face_state(who)
    move = {}
    for (right, left), (x, y, z) in PAIR.items():
        move[right] = [-x, y, z]; move[left] = [x, y, z]
    for index, delta in SOLO.items():
        move[index] = [a + b for a, b in zip(move.get(index, (0, 0, 0)), delta)]
    sub.translate_face_landmarks(who, list(move), [unreal.Vector(*d) for d in move.values()]); sub.commit_face_state(who)


def body(who):
    sub = hold(who); made = []
    for item in sub.get_body_constraints(who):
        name = str(item.name)
        if name in BODY:
            item.set_editor_property("is_active", True); item.set_editor_property("target_measurement", BODY[name])
        made.append(item)
    sub.set_body_constraints(who, made); sub.commit_body_state(who)


def skin(who, u=.47, v=.52, texture=85, freckles=.22):
    sub = hold(who); s = who.skin_settings; p = s.skin
    p.set_editor_property("u", u); p.set_editor_property("v", v); p.set_editor_property("face_texture_index", texture); p.set_editor_property("roughness", 1.03); p.set_editor_property("show_top_underwear", False); s.set_editor_property("skin", p)
    f = s.freckles; f.set_editor_property("density", freckles); f.set_editor_property("strength", .18); f.set_editor_property("mask", unreal.MetaHumanCharacterFrecklesMask.TYPE2); s.set_editor_property("freckles", f)
    who.set_editor_property("preview_material_type", unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE); sub.commit_skin_settings(who, s)


def eyes(who, u=.64, v=.44, pattern="IRIS001", edge=(.82, .36), power=.85):
    sub = hold(who); s = who.eyes_settings
    for side in ("eye_left", "eye_right"):
        e = s.get_editor_property(side); i = e.iris; i.set_editor_property("pattern", getattr(unreal.MetaHumanCharacterEyesIrisPattern, pattern)); i.set_editor_property("primary_color_u", u); i.set_editor_property("primary_color_v", v); i.set_editor_property("secondary_color_u", edge[0]); i.set_editor_property("secondary_color_v", edge[1]); i.set_editor_property("global_saturation", power); e.set_editor_property("iris", i); s.set_editor_property(side, e)
    sub.commit_eyes_settings(who, s)


def grooms(who):
    """Kılları takar, rengini verir. Renk ayarları yalnız önizleme kurulduktan hemen sonra açıktır."""
    sub = hold(who); box = who.internal_collection; inst = box.default_instance; keys = {}; seen = {}
    for slot, path in GROOM.items():
        old = [k for k in box.get_item_keys_for_slot(slot)] if hasattr(box, "get_item_keys_for_slot") else []
        folder, name = path.split("/"); key = next((k for k in old if name in k.export_text()), None)
        if not key:
            key = box.try_add_item_from_wardrobe_item(slot, unreal.load_asset(WARDROBE % (folder, name))); key = key[-1] if isinstance(key, tuple) else key
        inst.set_single_slot_selection(slot, key); keys[slot] = key
    sub.assemble_for_preview(character=who)
    for slot, key in keys.items():
        where = unreal.MetaHumanPaletteItemPath(item_key=key); seen[slot] = []
        for p in inst.get_instance_parameters(item_path=where):
            name = str(p.name); seen[slot].append(name)
            if name in COLOUR.get(slot, {}):
                p.set_float(COLOUR[slot][name])
    return seen

def show(who, place=None, yaw=-90.):
    """Karakteri açık sahnede gösterir (editör önizlemesi, sahneye kaydedilmez)."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); sub = subsystem()
    for a in actors.get_all_level_actors():
        if a.get_class().get_name() == "MetaHumanDefaultEditorPipelineActor":
            a.destroy_actor()
    if sub.is_object_added_for_editing(who) and who.preview_material_type != unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE:
        sub.remove_object_to_edit(who)
    who.set_editor_property("preview_material_type", unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE); hold(who); grooms(who)
    man = sub.spawn_meta_human_actor(who); man.set_actor_location_and_rotation(place or unreal.Vector(-260, 0, 1), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, False)
    return man


# ---------- kostüm
HOME = "/Game/Arena/Fighters/Keloglan"
BUILT = HOME + "/Keloglan"
STRETCH = ("linen", "salvar")                                                              # hareket ederken esneyen kumaşlar: ışık yönü her karede yeniden hesaplanır


def dye(name, scan, color, hard=False, saturation=.3, **values):
    """Taranmış kumaşı istenen ortalama renge boyar."""
    import scan_kit as kit
    import json
    import os
    r, g, b, _ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "scan_colors.json"))).get(scan, (1, 1, 1, 1)); grey = .3 * r + .59 * g + .11 * b
    tint = [c / max(.004, grey + (k - grey) * saturation) for c, k in zip(color, (r, g, b))]
    return kit.instance(name, kit.LIB.load_asset(kit.SCAN + ("/M_WearHard" if hard else "/M_WearCloth")), scan, Tint=tint, Saturation=saturation, **values)


def fabrics(source, woven):
    import scan_kit as kit
    for scan in ("rough_linen", "caban", "hessian_380", "cotton_jersey", "wool_boucle", "brown_leather", "fabric_leather_02", "rough_wood"):
        for turn in range(3):                                                              # başka bir varlığın günlüğe yazdığı hata çağrıyı kesebiliyor; kalanı tamamlanır
            try:
                kit.scan(source, scan)
                break
            except RuntimeError as problem:
                unreal.log_warning("TURKARENA " + str(problem)[:200])
    for kind, setting in (("D", unreal.TextureCompressionSettings.TC_BC7), ("N", unreal.TextureCompressionSettings.TC_NORMALMAP), ("A", unreal.TextureCompressionSettings.TC_MASKS)):
        kit.import_file(woven + "/T_kusak_%s.png" % kind, kit.SCAN, "T_kusak_" + kind); t = kit.LIB.load_asset(kit.SCAN + "/T_kusak_" + kind); t.set_editor_property("srgb", kind == "D"); t.set_editor_property("compression_settings", setting); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_WORLD); kit.LIB.save_loaded_asset(t)
    kit.wear(True, True); kit.wear(False, True)
    dye("linen", "rough_linen", (.46, .385, .275), Tile=2.2, Fuzz=.12, NormalPower=.8, Fade=.34, DirtPower=1.5); dye("wrap", "hessian_380", (.36, .29, .20), Tile=2.6, Fuzz=.12, NormalPower=1.0, Fade=.38, DirtPower=1.7)
    dye("wool", "caban", (.014, .098, .108), Tile=2.0, Fuzz=.42, FuzzPower=1.2, NormalPower=1.2, Fade=.42, DirtPower=1.3); dye("salvar", "cotton_jersey", (.098, .011, .017), Tile=2.4, Fuzz=.30, NormalPower=1.1, Fade=.42, DirtPower=1.6)
    dye("patch_mustard", "hessian_380", (.46, .26, .040), Tile=2.4, Fuzz=.4, NormalPower=1.2); dye("patch_claret", "wool_boucle", (.16, .018, .028), Tile=2.4, Fuzz=.6, NormalPower=1.1)
    dye("cord_mustard", "rough_linen", (.50, .29, .055), Tile=5, Fuzz=.5, AoPower=.25, CavityPower=.3, DirtPower=.3); dye("cord_linen", "rough_linen", (.44, .36, .25), Tile=5, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3); dye("cord_turq", "rough_linen", (.015, .20, .21), Tile=5, Fuzz=.5, AoPower=.25, CavityPower=.3, DirtPower=.3)
    dye("thread_claret", "rough_linen", (.26, .022, .035), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3); dye("thread_cream", "rough_linen", (.62, .54, .38), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3); dye("thread_mustard", "rough_linen", (.52, .30, .05), Tile=6, Fuzz=.4, AoPower=.25, CavityPower=.3, DirtPower=.3)
    dye("sash", "kusak", (.80, .76, .70), saturation=.9, Tile=1, Fuzz=.2, NormalPower=1, Fade=.40, CavityPower=.6, DirtPower=1.4)
    dye("leather", "brown_leather", (.155, .078, .036), True, .55, Tile=2, NormalPower=1.2, RoughScale=.9, Fade=.38, DirtPower=1.2); dye("leather_dark", "brown_leather", (.050, .026, .014), True, .5, Tile=4, NormalPower=1, RoughScale=.85)
    dye("staff_wood", "rough_wood", (.175, .078, .034), True, .5, Tile=1.4, NormalPower=.6, RoughScale=.62, Fade=.30, CavityPower=.6); dye("staff_leather", "fabric_leather_02", (.075, .036, .018), True, .5, Tile=1.6, RoughScale=.75, Fade=.4); dye("staff_cord", "rough_linen", (.17, .115, .060), Tile=3)
    dye("staff_iron", "metal_plate_02", (.20, .185, .17), True, .4, Tile=1, MetalAdd=1, RoughScale=.8, RoughAdd=.05, Fade=.45, DirtColor=(.55, .28, .13), DirtPower=1.2)


def read_lod():
    lod = unreal.GeometryScriptMeshReadLOD(); lod.set_editor_property("lod_type", unreal.GeometryScriptLODType.SOURCE_MODEL); lod.set_editor_property("lod_index", 0); return lod


def rows(items):
    import array
    a = array.array("f"); a.frombytes(items); return a


def skeleton(skin, body, chains):
    """Uzun etekli kostüm için gövde iskeletinin kopyası + etek zincirleri. Ortak MetaHuman iskeletine dokunulmaz. chains: (ad, üst kemik, yer cm)."""
    lib = unreal.EditorAssetLibrary; path, sample = HOME + "/Kostum/SKEL_KeloglanKostum", HOME + "/Kostum/SKM_KeloglanIskelet"
    for old in (HOME + "/Kostum/SKM_KeloglanKostum", sample, path):
        if lib.does_asset_exist(old): lib.delete_asset(old)
    bones = lib.duplicate_asset(body.skeleton.get_path_name().split(".")[0], path); o = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); o.set_editor_property("use_mesh_bone_proportions", True)
    made = unreal.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(skin, bones, sample, o); made = made[0] if isinstance(made, tuple) else made
    tool = unreal.SkeletonModifier(); tool.set_skeletal_mesh(made); place = {}; names, parents, turns = [], [], []
    for name, parent, at in chains:
        here = unreal.Transform(unreal.Vector(*at), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1)); above = place[parent] if parent in place else tool.get_bone_transform(parent, True)
        place[name] = here; names.append(name); parents.append(parent); turns.append(unreal.MathLibrary.make_relative_transform(here, above))
    if not (tool.add_bones(names, parents, turns) and tool.commit_skeleton_to_skeletal_mesh()):
        raise RuntimeError("etek kemikleri eklenemedi")
    lib.save_loaded_asset(made); lib.save_loaded_asset(bones); return bones, made


def costume(folder, name="KeloglanKostum", bones="kostum_kemik", hang=True):
    """GLB'yi alır, Blender'da hesaplanan kemik ağırlıklarını nokta nokta takar, gövde iskeletiyle iskelet modeli yapar. hang=False: etek kemikleri takılmaz, kumaş yalnız gövdenin kemiklerine bağlıdır (Hoca'nın eşekteki kostümü)."""
    import array
    import json
    import scan_kit as kit
    G, B, N = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_BoneWeights, unreal.GeometryScript_NewAssetUtils
    missing = kit.model("%s/%s.glb" % (folder, name), HOME + "/Kostum", "SM_" + name, False); still = unreal.load_asset(HOME + "/Kostum/SM_" + name); body = unreal.load_asset(BUILT + "/Body/SKM_MHC_Keloglan_BodyMesh")
    raw = open("%s/%s.bin" % (folder, bones), "rb").read(); n = int.from_bytes(raw[:4], "little"); P = rows(raw[4:4 + 12 * n]); I = array.array("H"); I.frombytes(raw[4 + 12 * n:4 + 28 * n]); W = rows(raw[4 + 28 * n:4 + 60 * n]); names = json.load(open("%s/%s.json" % (folder, bones))); chains = names["chains"] if hang and isinstance(names, dict) else []; names = names["bones"] if isinstance(names, dict) else names
    skin, cloth = unreal.new_object(unreal.DynamicMesh), unreal.new_object(unreal.DynamicMesh); opt = unreal.GeometryScriptCopyMeshFromAssetOptions(); G.copy_mesh_from_skeletal_mesh(body, skin, opt, read_lod()); G.copy_mesh_from_static_mesh_v2(still, cloth, opt, read_lod()); frame = body.skeleton
    if chains:
        frame, sample = skeleton(skin, body, chains); skin = unreal.new_object(unreal.DynamicMesh); G.copy_mesh_from_skeletal_mesh(sample, skin, opt, read_lod())
    B.copy_bones_from_mesh(skin, cloth)
    index = {}
    got = B.get_all_bones_info(cloth); got = got[-1] if isinstance(got, tuple) else got
    for k, info in enumerate(got): index[str(info.name).lower()] = int(info.index)
    remap = [index.get(b.lower(), 0) for b in names]; lost = [b for b in names if b.lower() not in index]; table = {}
    for v in range(n): table.setdefault((round(P[3 * v] * 20), round(P[3 * v + 1] * 20), round(P[3 * v + 2] * 20)), v)
    got = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(cloth, False); lst = next(q for q in (got if isinstance(got, tuple) else (got,)) if isinstance(q, unreal.GeometryScriptVectorList)); pts = unreal.GeometryScript_List.convert_vector_list_to_array(lst); pts = pts[-1] if isinstance(pts, tuple) else pts
    miss = 0; made = {}; B.mesh_create_bone_weights(cloth) if hasattr(B, "mesh_create_bone_weights") else None
    for v, p in enumerate(pts):
        key = (round(p.x * 20), round(p.y * 20), round(p.z * 20)); hit = table.get(key)
        if hit is None:
            hit = next((table[k] for k in ((key[0] + a, key[1] + b, key[2] + c) for a in (0, 1, -1) for b in (0, 1, -1) for c in (0, 1, -1)) if k in table), None)
        if hit is None:
            miss += 1; hit = 0
        if hit not in made:
            made[hit] = [unreal.GeometryScriptBoneWeight(remap[I[8 * hit + j]], W[8 * hit + j]) for j in range(8) if W[8 * hit + j] > .004]
        B.set_vertex_bone_weights(cloth, v, made[hit])
    o = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); o.set_editor_property("use_mesh_bone_proportions", True); o.set_editor_property("materials", {str(s.material_slot_name): s.material_interface for s in still.static_materials}); path = HOME + "/Kostum/SKM_" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path): unreal.EditorAssetLibrary.delete_asset(path)
    asset = N.create_new_skeletal_mesh_asset_from_mesh(cloth, frame, path, o); asset = asset[0] if isinstance(asset, tuple) else asset
    tool = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); slots = [str(m.material_slot_name) for m in asset.materials]
    live = [slots[tool.get_lod_material_slot(asset, 0, k)] for k in range(tool.get_num_sections(asset, 0)) if slots[tool.get_lod_material_slot(asset, 0, k)] in STRETCH and tool.set_section_recompute_tangent(asset, 0, k, True)]      # esneyen kumaşta ışık yönü her karede yeniden hesaplanır
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
    return {"eksik_malzeme": missing, "nokta": len(pts), "bulunamayan": miss, "kayip_kemik": lost[:6], "etek_kemigi": len(chains), "canli_isik": live, "model": asset.get_path_name()}


def trim(folder):
    """Kumaşın altında kalan teni siler: hareket ederken ten kumaştan çıkmasın."""
    raw = open(folder + "/ten.bin", "rb").read(); n = int.from_bytes(raw[:4], "little"); P = rows(raw[4:4 + 12 * n]); gone = {(round(P[3 * k] * 20), round(P[3 * k + 1] * 20), round(P[3 * k + 2] * 20)) for k in range(n)}
    G, Q = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries; body = unreal.load_asset(BUILT + "/Body/SKM_MHC_Keloglan_BodyMesh"); mesh = unreal.new_object(unreal.DynamicMesh); G.copy_mesh_from_skeletal_mesh(body, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), read_lod()); kill = []; count = Q.get_num_triangle_i_ds(mesh) if hasattr(Q, "get_num_triangle_i_ds") else Q.get_num_triangle_ids(mesh)
    for t in range(count):
        c = Q.get_triangle_face_centroid(mesh, t) if hasattr(Q, "get_triangle_face_centroid") else None; got = Q.get_triangle_positions(mesh, t); v = [k for k in got if isinstance(k, unreal.Vector)]; x, y, z = (sum(getattr(k, a) for k in v[:3]) / 3 for a in "xyz"); key = (round(x * 20), round(y * 20), round(z * 20))
        if key in gone or any((key[0] + a, key[1] + b, key[2] + d) in gone for a in (0, 1, -1) for b in (0, 1, -1) for d in (0, 1, -1)): kill.append(t)
    lst = unreal.GeometryScript_List.convert_array_to_index_list(kill, unreal.GeometryScriptIndexType.TRIANGLE); lst = lst[-1] if isinstance(lst, tuple) else lst; unreal.GeometryScript_MeshEdits.delete_triangles_from_mesh(mesh, lst); o = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); o.set_editor_property("use_mesh_bone_proportions", True); o.set_editor_property("materials", {str(m.material_slot_name): m.material_interface for m in body.materials}); path = HOME + "/Kostum/SKM_KeloglanTen"
    if unreal.EditorAssetLibrary.does_asset_exist(path): unreal.EditorAssetLibrary.delete_asset(path)
    asset = unreal.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(mesh, body.skeleton, path, o); asset = asset[0] if isinstance(asset, tuple) else asset; unreal.EditorAssetLibrary.save_loaded_asset(asset); return {"silinen": len(kill), "istenen": n, "toplam": count}


# ---------- yüzdeki izler
FACE = BUILT + "/Face"


def skin_out(folder):
    """Pişmiş yüz dokularını ve kafa üçgenlerini dışarı yazar; Art/keloglan_skin.py bunlara kızarıklık, çil ve yara işler."""
    import array
    done = {}
    for name in ("T_Head_LOD1_BC", "T_Head_LOD1_N", "T_Head_LOD1_SRMF"):
        task = unreal.AssetExportTask()
        for key, value in dict(object=unreal.load_asset(FACE + "/Baked/" + name), filename="%s/%s.png" % (folder, name), automated=True, prompt=False, replace_identical=True, exporter=unreal.TextureExporterPNG()).items():
            task.set_editor_property(key, value)
        done[name] = unreal.Exporter.run_asset_export_task(task)
    mesh = unreal.new_object(unreal.DynamicMesh); unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(unreal.load_asset(FACE + "/SKM_MHC_Keloglan_FaceMesh"), mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), read_lod())
    Q, M = unreal.GeometryScript_MeshQueries, unreal.GeometryScript_Materials; groups = {}
    for t in range(Q.get_num_triangle_i_ds(mesh) if hasattr(Q, "get_num_triangle_i_ds") else Q.get_num_triangle_ids(mesh)):
        m = M.get_triangle_material_id(mesh, t); groups.setdefault(m[0] if isinstance(m, tuple) else m, []).append(t)
    head = max(groups.values(), key=len); P, T = array.array("f"), array.array("f")                                        # en kalabalık bölüm kafa derisidir
    for t in head:
        for k in [k for k in Q.get_triangle_positions(mesh, t) if isinstance(k, unreal.Vector)][:3]: P.extend((k.x, k.y, k.z))
        for k in [k for k in (Q.get_triangle_u_vs(mesh, 0, t) if hasattr(Q, "get_triangle_u_vs") else Q.get_triangle_uvs(mesh, 0, t)) if isinstance(k, unreal.Vector2D)][:3]: T.extend((k.x, k.y))
    open(folder + "/yuz.bin", "wb").write(len(head).to_bytes(4, "little") + P.tobytes() + T.tobytes()); return done, len(head)


def skin_in(folder):
    """İşlenmiş dokuları ayrı varlık olarak alır ve yüz malzemesine bağlar; MetaHuman'ın kendi dokularına dokunulmaz."""
    import scan_kit as kit
    skin = unreal.load_asset(FACE + "/Materials/MI_Face_Skin_Baked_LOD1") or next(m.material_interface for m in unreal.load_asset(FACE + "/SKM_MHC_Keloglan_FaceMesh").materials if m.material_interface and m.material_interface.get_name() == "MI_Face_Skin_Baked_LOD1")
    for kind, pin, setting in (("BC", "Basecolor Baked", unreal.TextureCompressionSettings.TC_BC7), ("N", "Normal Baked", unreal.TextureCompressionSettings.TC_NORMALMAP), ("SRMF", "SRMF Baked", unreal.TextureCompressionSettings.TC_MASKS)):
        kit.import_file("%s/T_Keloglan_Face_%s.png" % (folder, kind), HOME + "/Yuz", "T_Keloglan_Face_" + kind); t = unreal.load_asset(HOME + "/Yuz/T_Keloglan_Face_" + kind)
        t.set_editor_property("srgb", kind == "BC"); t.set_editor_property("compression_settings", setting); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_CHARACTER); unreal.EditorAssetLibrary.save_loaded_asset(t)
        if not unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(skin, pin, t):
            unreal.log_warning("TURKARENA yuz malzemesinde yok: " + pin)
    unreal.MaterialEditingLibrary.update_material_instance(skin); unreal.EditorAssetLibrary.save_loaded_asset(skin); return skin.get_path_name()


# ---------- toplama
def parts(bp):
    """Blueprint'in bileşen şablonları: ad -> (tutamak, nesne)."""
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); found = {}
    for handle in sub.k2_gather_subobject_data_for_blueprint(bp):
        thing = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(handle))
        if thing:
            found.setdefault(thing.get_name().replace("_GEN_VARIABLE", ""), (handle, thing))
    return sub, found


def gather():
    """BP_Keloglan: gövdeye kumaşın altı silinmiş ten, üstüne kostüm. Kostümü gövdenin duruşuna oyun kodu bağlar (ArenaFighter)."""
    bp = unreal.load_asset(BUILT + "/BP_Keloglan"); sub, have = parts(bp)
    if "Kostum" not in have:
        ask = unreal.AddNewSubobjectParams(parent_handle=have["Body"][0], new_class=unreal.SkeletalMeshComponent, blueprint_context=bp); handle, why = sub.add_new_subobject(ask)
        if not why.is_empty():
            raise RuntimeError(str(why))
        sub.rename_subobject(handle, unreal.Text("Kostum")); sub, have = parts(bp)
    body, wear = have["Body"][1], have["Kostum"][1]
    body.set_skeletal_mesh_asset(unreal.load_asset(HOME + "/Kostum/SKM_KeloglanTen")); wear.set_skeletal_mesh_asset(unreal.load_asset(HOME + "/Kostum/SKM_KeloglanKostum")); wear.set_editor_property("relative_location", unreal.Vector(0, 0, 0)); wear.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    for thing in (body, wear):
        thing.set_editor_property("cast_dynamic_shadow", True)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); unreal.EditorAssetLibrary.save_loaded_asset(bp); return sorted(have)


def tint(name, **values):
    """Yerleştirilmiş kılların malzemesine renk ve parlaklık verir."""
    path = BUILT + "/Grooms/" + name; made = unreal.load_asset(path); lib = unreal.MaterialEditingLibrary; known = {str(n) for n in lib.get_scalar_parameter_names(made)} | {str(n) for n in lib.get_vector_parameter_names(made)}
    for key, value in values.items():
        if key not in known:
            raise RuntimeError("%s yok: %s" % (key, sorted(known)[:40]))
        lib.set_material_instance_vector_parameter_value(made, key, unreal.LinearColor(*value, 1)) if isinstance(value, tuple) else lib.set_material_instance_scalar_parameter_value(made, key, float(value))
    lib.update_material_instance(made); unreal.EditorAssetLibrary.save_loaded_asset(made)


def stand(place=(-260, 0, 0), yaw=-90., staff=True):
    """Açık haritaya oyundaki haliyle koyar (kaydedilmez): kostüm gövdeyi izler, değnek elde."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for old in actors.get_all_level_actors():
        if old.get_actor_label() in ("Keloglan_Deneme", "Keloglan_Degnek", "MHC_Keloglan_PreviewActor"):
            actors.destroy_actor(old)
    man = actors.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(BUILT + "/BP_Keloglan"), unreal.Vector(*place), unreal.Rotator(roll=0, pitch=0, yaw=yaw)); man.set_actor_label("Keloglan_Deneme"); comps = {c.get_name(): c for c in man.get_components_by_class(unreal.SceneComponent)}; body = comps["Body"]
    comps["Kostum"].set_leader_pose_component(body, True, False)
    if staff:
        stick = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); stick.set_actor_label("Keloglan_Degnek"); stick.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); stick.static_mesh_component.set_static_mesh(unreal.load_asset(HOME + "/Kostum/SM_KeloglanStaff")); rule = unreal.AttachmentRule.SNAP_TO_TARGET; stick.attach_to_component(body, "hand_r", rule, rule, unreal.AttachmentRule.KEEP_WORLD, False)
    return man, comps