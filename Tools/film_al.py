"""Fragmanın varlıkları: hepsi /Game/Fragman altındadır, oyuna ve pakete girmez. Oyunun kendi varlıklarına dokunulmaz.
UnrealEditor-Cmd.exe TurkArena.uproject -run=pythonscript -script=C:/dev/TurkArena/Tools/film_al.py -AllowCommandletRendering     (Art/Film/cek.ps1 -Al çağırır)
FILM_IS ortam değişkeni işleri sırayla sayar: cikar (yüz dokuları dışarı), yara (yaralı yüzler), kumas (yırtık, kanlı giysiler), durus (animasyonlar), doku, malzeme, model (setler: film_dunya.py)."""
import json
import os
import sys
import time
import traceback
import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan_kit as kit

LIB, EDIT, TOOLS = kit.LIB, kit.EDIT, kit.TOOLS
ROOT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Fragman").replace("\\", "/")
HOME = "/Game/Fragman"
WHO = tuple(os.environ.get("FILM_KIM", "Keloglan,Hoca,Battal").split(","))
LOG = open(ROOT + "/al_gunluk.txt", "w", encoding="utf-8")
FACE = lambda who: "/Game/Arena/Fighters/%s/%s/Face/SKM_MHC_%s_FaceMesh" % (who, who, who)
PINS = (("BC", "Basecolor Baked", unreal.TextureCompressionSettings.TC_BC7), ("N", "Normal Baked", unreal.TextureCompressionSettings.TC_NORMALMAP), ("SRMF", "SRMF Baked", unreal.TextureCompressionSettings.TC_MASKS))


def note(*words): LOG.write(" ".join(str(w) for w in words) + "\n"); LOG.flush()


def face_skin(who):
    """Yüz modelinde tenin yuvası ve malzemesi."""
    for i, slot in enumerate(unreal.load_asset(FACE(who)).materials):
        m = slot.material_interface
        if m and "Face_Skin_Baked_LOD1" in m.get_name(): return i, m
    for i, slot in enumerate(unreal.load_asset(FACE(who)).materials): note(who, i, slot.material_slot_name, slot.material_interface.get_name() if slot.material_interface else None)
    raise RuntimeError(who + " yüz malzemesi bulunamadı")


def cikar():
    import kalip
    for who in WHO:
        folder = "%s/yuz_%s" % (ROOT, who.lower()); os.makedirs(folder, exist_ok=True); slot, skin = face_skin(who); note(who, "yuva", slot, skin.get_path_name())
        for kind, pin, _ in PINS:
            t = EDIT.get_material_instance_texture_parameter_value(skin, pin); task = unreal.AssetExportTask()
            for key, value in dict(object=t, filename="%s/%s.png" % (folder, kind), automated=True, prompt=False, replace_identical=True, exporter=unreal.TextureExporterPNG()).items(): task.set_editor_property(key, value)
            note(who, kind, t.get_path_name(), t.blueprint_get_size_x(), unreal.Exporter.run_asset_export_task(task))
        import array
        mesh = unreal.new_object(unreal.DynamicMesh); lod = unreal.GeometryScriptMeshReadLOD(); lod.set_editor_property("lod_type", unreal.GeometryScriptLODType.SOURCE_MODEL if hasattr(unreal.GeometryScriptLODType, "SOURCE_MODEL") else unreal.GeometryScriptLODType.RENDER_DATA); lod.set_editor_property("lod_index", 0)
        unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(unreal.load_asset(FACE(who)), mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), lod); Q, M = unreal.GeometryScript_MeshQueries, unreal.GeometryScript_Materials; P, T = array.array("f"), array.array("f"); count = 0
        ids = Q.get_num_triangle_i_ds(mesh) if hasattr(Q, "get_num_triangle_i_ds") else Q.get_num_triangle_ids(mesh); uvs = Q.get_triangle_u_vs if hasattr(Q, "get_triangle_u_vs") else Q.get_triangle_uvs; groups = {}
        for t in range(ids): m = M.get_triangle_material_id(mesh, t); groups.setdefault(m[0] if isinstance(m, tuple) else m, []).append(t)
        for t in max(groups.values(), key=len):
            for k in [k for k in Q.get_triangle_positions(mesh, t) if isinstance(k, unreal.Vector)][:3]: P.extend((k.x, k.y, k.z))
            for k in [k for k in uvs(mesh, 0, t) if isinstance(k, unreal.Vector2D)][:3]: T.extend((k.x, k.y))
            count += 1
        open(folder + "/yuz.bin", "wb").write(count.to_bytes(4, "little") + P.tobytes() + T.tobytes()); note(who, "ucgen", count)


def copy_instance(path, source, parent=None):
    """Malzeme örneğinin kopyası; ebeveyni değişse de sayıları, renkleri ve dokuları taşır."""
    name = path.split("/")[-1]; made = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name, path.rsplit("/", 1)[0], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); EDIT.set_material_instance_parent(made, parent or source); base = source
    if parent:
        for n in EDIT.get_scalar_parameter_names(base): EDIT.set_material_instance_scalar_parameter_value(made, n, EDIT.get_material_instance_scalar_parameter_value(base, n))
        for n in EDIT.get_vector_parameter_names(base): EDIT.set_material_instance_vector_parameter_value(made, n, EDIT.get_material_instance_vector_parameter_value(base, n))
        for n in EDIT.get_texture_parameter_names(base): EDIT.set_material_instance_texture_parameter_value(made, n, EDIT.get_material_instance_texture_parameter_value(base, n))
    EDIT.update_material_instance(made); return made


def yara():
    """Art/Film/yara.py'nin boyadığı yüzleri alır; oyundaki ten malzemesinin çocuğuna takar."""
    for who in WHO:
        folder = "%s/yuz_%s" % (ROOT, who.lower()); slot, skin = face_skin(who); made = copy_instance("%s/Yuz/MI_Yara_%s" % (HOME, who), skin)
        for kind, pin, setting in PINS:
            name = "T_Yara_%s_%s" % (who, kind); kit.import_file("%s/yara_%s.png" % (folder, kind), HOME + "/Yuz", name); t = LIB.load_asset(HOME + "/Yuz/" + name); t.set_editor_property("srgb", kind == "BC"); t.set_editor_property("compression_settings", setting); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_CHARACTER); LIB.save_loaded_asset(t); note(who, pin, EDIT.set_material_instance_texture_parameter_value(made, pin, t))
        EDIT.update_material_instance(made); LIB.save_loaded_asset(made)


def torn(cloth):
    """Giysi malzemesinin savaştan çıkmışı: is, kan ve yırtık. Desen giysinin kendi UV'sindedir, gövdeyle birlikte gider."""
    name = "M_YirtikKumas" if cloth else "M_YirtikSert"; path = HOME + "/Kumas/" + name; material = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name, HOME + "/Kumas", unreal.Material, unreal.MaterialFactoryNew()); EDIT.delete_all_material_expressions(material); material.set_editor_property("two_sided", True); material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLOTH if cloth else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    g = kit.Graph(material); t = kit.SCAN + "/T_rough_linen"; flat = g.node("TextureCoordinate"); uv = g.mul(flat, g.num("Tile", 1)); base, arm, bump = g.tex("BaseMap", t + "_D", uv, "D"), g.tex("ArmMap", t + "_A", uv, "A"), g.tex("NormalMap", t + "_N", uv, "N"); paint = g.node("VertexColor")
    def noise(tile, name="NoiseMap"): return g.link(g.mul(flat, tile), g.node("TextureSampleParameter2D", parameter_name=name, texture=LIB.load_asset(kit.SCAN + "/T_Noise"), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, sampler_type=kit.NOISE_KIND()), "UVs")
    n1 = noise(g.num("NoiseTile", 1.3)); grey = g.node("Desaturation"); g.link((base, "RGB"), grey, ""); g.link(g.sub(1, g.num("Saturation", 1)), grey, "Fraction"); color = g.mul(grey, (g.color("Tint", 1, 1, 1), "")); color = g.mul(color, g.add(.6, g.mul((paint, "R"), .8)))
    fade = g.num("Fade", .22); color = g.mul(color, g.add(g.sub(1, fade), g.mul(g.mul((n1, "R"), 2), fade))); dirt = g.sat(g.mul(g.mul((paint, "G"), g.num("DirtPower", 1)), g.add(.35, g.mul((n1, "G"), 1.3)))); color = g.lerp(color, g.mul(color, (g.color("DirtColor", .45, .36, .27), "")), dirt)
    hole = g.mul(g.lerp(1, g.mask(arm, "r"), g.num("CavityPower", .7)), g.lerp(1, (paint, "B"), g.num("AoPower", 1))); color = g.mul(color, hole)
    size = g.num("LekeBoyu", 1.); big, fine = noise(g.mul(size, .42)), noise(g.mul(size, 3.7)); part = lambda n, c, amount, sharp: g.sat(g.mul(g.sub((n, c), g.sub(1, amount)), sharp)); rag = g.add(.55, g.mul((fine, "R"), .9))
    soot = g.sat(g.mul(part(big, "B", g.num("Is", .60), 3.), rag)); dust = g.sat(g.mul(part(big, "R", g.num("Toz", .60), 2.2), g.mul(rag, .75))); color = g.lerp(color, (g.color("TozRengi", .19, .155, .12), ""), dust); color = g.mul(color, g.lerp(1, .13, soot))
    blood = g.sat(g.mul(part(big, "G", g.num("Kan", .33 if cloth else .17), 5.), g.add(.35, g.mul((fine, "G"), 1.2)))); color = g.lerp(color, g.lerp((g.color("KanRengi", .062, .0045, .004), ""), .012, g.mul((fine, "B"), .55)), blood)
    cut_uv = g.node("AppendVector"); g.link(g.mul(g.mask(flat, "r"), g.mul(size, 4.6)), cut_uv, "A"); g.link(g.mul(g.add(g.mask(flat, "g"), g.mul(g.mask(flat, "r"), .35)), g.mul(size, .9)), cut_uv, "B")
    cut = g.link(cut_uv, g.node("TextureSampleParameter2D", parameter_name="NoiseMap", texture=LIB.load_asset(kit.SCAN + "/T_Noise"), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, sampler_type=kit.NOISE_KIND()), "UVs"); amount = g.num("Yirtik", .24); rip = g.sat(g.mul(g.sub((cut, "R"), g.sub(1, amount)), 16.)); fray = g.sub(g.sat(g.mul(g.sub((cut, "R"), g.sub(.965, amount)), 9.)), rip); color = g.lerp(g.lerp(color, g.mul(color, 1.7), g.sat(fray)), (g.color("YirtikRengi", .010, .004, .003), ""), rip)
    g.out(color, "MP_BASE_COLOR"); g.out(g.mul(hole, g.lerp(1, .25, rip)), "MP_AMBIENT_OCCLUSION"); rough = g.sat(g.add(g.add(g.mul(g.mask(arm, "g"), g.num("RoughScale", 1)), g.num("RoughAdd", 0)), g.mul(g.sub((n1, "B"), .5), g.num("RoughSpread", .2)))); rough = g.lerp(rough, .92, g.sat(g.add(soot, dust))); g.out(g.lerp(rough, .30, g.mul(blood, .85)), "MP_ROUGHNESS")
    g.out(g.mul(g.sat(g.add(g.mul(g.mask(arm, "b"), g.num("MetalScale", 1)), g.num("MetalAdd", 0))), g.sub(1, g.sat(g.add(g.add(soot, dust), blood)))), "MP_METALLIC"); g.out(g.num("Specular", .4), "MP_SPECULAR")
    power = g.num("NormalPower", 1); both = g.link(power, g.link(power, g.node("AppendVector"), "A"), "B"); g.out(g.one("Normalize", g.mul((bump, "RGB"), g.link(g.node("Constant", r=1), g.link(both, g.node("AppendVector"), "A"), "B")), "VectorInput"), "MP_NORMAL")
    if cloth: g.out(g.mul(g.mul(g.mul(color, (g.color("FuzzTint", 1, 1, 1), "")), g.num("FuzzPower", 1.6)), g.sub(1, blood)), "MP_SUBSURFACE_COLOR"); g.out(g.mul(g.num("Fuzz", .6), g.sub(1, g.sat(g.add(blood, rip)))), "MP_CUSTOM_DATA0")
    return kit.finish(material)


def kumas():
    """Kostüm, başlık ve silahların her malzemesinin savaştan çıkmış kopyası: /Game/Fragman/Kumas/MI_<ad>."""
    parents = {"M_WearCloth": torn(True), "M_WearHard": torn(False)}; done = []; seen = set()
    for who in WHO:
        folder = "/Game/Arena/Fighters/%s/Kostum" % who
        for path in LIB.list_assets(folder, False, False):
            mesh = LIB.load_asset(path); slots = [m.material_interface for m in mesh.materials] if isinstance(mesh, unreal.SkeletalMesh) else [m.material_interface for m in mesh.static_materials] if isinstance(mesh, unreal.StaticMesh) else []
            for m in slots:
                if not isinstance(m, unreal.MaterialInstanceConstant) or m.get_name() in seen: continue
                seen.add(m.get_name()); parent = m.get_editor_property("parent"); key = parent.get_name() if parent else ""
                if key in parents: LIB.save_loaded_asset(copy_instance(HOME + "/Kumas/" + m.get_name(), m, parents[key])); done.append(m.get_name())
    note("kumas", len(done), " ".join(done))


def durus():
    """Art/Film/duruslar.py'nin çözdüğü oyunculuk."""
    import kalip
    import keloglan
    for who in WHO:
        tools = keloglan if who == "Keloglan" else kalip._load(who, "keloglan"); mover = kalip._load(who, "keloglan_moves", keloglan=tools); mover.HOME = HOME + "/Durus"; data = json.load(open("%s/durus/%s_film.json" % (ROOT, who.lower())))
        for name, clip in data["clips"].items(): seq = mover.sequence(name, data["bones"], clip); note(who, name, round(seq.get_play_length(), 2))


def doku():
    import film_dunya
    film_dunya.dokular(note)


def malzeme():
    import film_dunya
    film_dunya.malzemeler(note)


def tane():
    import film_dunya
    film_dunya.tanecik()


def gok():
    import film_dunya
    film_dunya.gok()


def isin():
    import film_dunya
    film_dunya.isin()


def nefes():
    import film_dunya
    film_dunya.nefes()


def model():
    import film_dunya
    film_dunya.modeller(note)


started = time.time()
for job in os.environ.get("FILM_IS", "").split(","):
    try:
        if job: globals()[job](); note("TAMAM", job, round(time.time() - started, 1), "sn")
    except Exception: note("HATA", job, traceback.format_exc())
note("BITTI")
