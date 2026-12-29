"""Taranmış dokuları, ortak malzemeyi ve ağır modelleri açık editörde /Game/Arena altına kurar.
Editörün Python'undan modül olarak çağrılır: import scan_kit. Var olanı yeniden oluşturmaz; force=True yeniler."""
import glob
import json
import os
import math
import unreal

LIB = unreal.EditorAssetLibrary
EDIT = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
SCAN = "/Game/Arena/Scan"
KINDS = (("D", ("_diff_", "_albedo_", "_col_")), ("N", ("_nor_dx_",)), ("A", ("_arm_",)))


def import_file(path, folder, name, options=None):
    task = unreal.AssetImportTask()
    for key, value in dict(filename=path, destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=False).items():
        task.set_editor_property(key, value)
    if options:
        task.set_editor_property("options", options)
    TOOLS.import_asset_tasks([task])
    return list(task.get_editor_property("imported_object_paths"))


def scan(source, name, force=False):
    """Bir taramanın renk, normal ve kuytu/pürüz/metal haritalarını alır."""
    made = []
    for kind, marks in KINDS:
        target = "%s/T_%s_%s" % (SCAN, name, kind)
        if LIB.does_asset_exist(target) and not force and LIB.load_asset(target).get_editor_property("srgb") == (kind == "D") and LIB.load_asset(target).get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_DEFAULT:  # yarım kalmış aktarım yeniden yapılır
            continue
        found = [f for f in glob.glob(os.path.join(source, name, "*.jpg")) if any(m in os.path.basename(f) for m in marks)]
        if not found:
            unreal.log_warning("TURKARENA tarama eksik: %s %s" % (name, kind))
            continue
        import_file(found[0], SCAN, "T_%s_%s" % (name, kind))
        texture = LIB.load_asset(target)
        texture.set_editor_property("srgb", kind == "D")
        texture.set_editor_property("compression_settings", {"D": unreal.TextureCompressionSettings.TC_BC7, "N": unreal.TextureCompressionSettings.TC_NORMALMAP, "A": unreal.TextureCompressionSettings.TC_MASKS}[kind])
        if kind == "N":
            texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
        LIB.save_loaded_asset(texture)
        made.append(target)
    return made


class Graph:
    """Malzeme düğümlerini kısa yazmak için."""
    def __init__(self, material):
        self.m, self.y = material, 0

    def node(self, kind, **props):
        self.y += 90
        made = EDIT.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + kind), -900 + (self.y % 5) * 60, self.y - 1200)
        for key, value in props.items():
            made.set_editor_property(key, value)
        return made

    def link(self, a, b, pin, out=""):
        if isinstance(a, tuple):
            a, out = a
        if not EDIT.connect_material_expressions(a, out, b, pin):
            raise RuntimeError("baglanamadi: %s.%s -> %s.%s" % (a.get_class().get_name(), out, b.get_class().get_name(), pin))
        return b

    def op(self, kind, a, b, **props):
        made = self.node(kind, **props)
        for pin, value in (("A", a), ("B", b)):
            if isinstance(value, (int, float)):
                made.set_editor_property("const_" + pin.lower(), float(value))
            else:
                self.link(value, made, pin)
        return made

    def mul(self, a, b): return self.op("Multiply", a, b)
    def add(self, a, b): return self.op("Add", a, b)
    def sub(self, a, b): return self.op("Subtract", a, b)

    def lerp(self, a, b, t):
        made = self.node("LinearInterpolate")
        for pin, value in (("A", a), ("B", b), ("Alpha", t)):
            if isinstance(value, (int, float)):
                made.set_editor_property("const_" + pin.lower(), float(value))
            else:
                self.link(value, made, pin)
        return made

    def one(self, kind, a, /, pin="", **props): return self.link(a, self.node(kind, **props), pin)
    def sat(self, a): return self.one("Saturate", a)
    def num(self, name, value): return self.node("ScalarParameter", parameter_name=name, default_value=value)
    def color(self, name, r, g, b): return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(r, g, b, 1))
    def mask(self, a, channels): return self.one("ComponentMask", a, r="r" in channels, g="g" in channels, b="b" in channels, a="a" in channels)

    def tex(self, name, path, uv, kind):
        made = self.node("TextureSampleParameter2D", parameter_name=name, texture=LIB.load_asset(path), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS,
                         sampler_type={"D": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "N": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "A": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}[kind])
        return self.link(uv, made, "UVs")

    def out(self, a, prop, pin=""):
        if isinstance(a, tuple):
            a, pin = a
        if not EDIT.connect_material_property(a, pin, getattr(unreal.MaterialProperty, prop)):
            raise RuntimeError("cikisa baglanamadi: " + prop)


def new_material(name, force, **props):
    path = SCAN + "/" + name
    if LIB.does_asset_exist(path):
        if not force:
            return LIB.load_asset(path), False
        material = LIB.load_asset(path)
        EDIT.delete_all_material_expressions(material)
    else:
        material = TOOLS.create_asset(name, SCAN, unreal.Material, unreal.MaterialFactoryNew())
    for key, value in props.items():
        material.set_editor_property(key, value)
    return material, True


def finish(material):
    for usage in ("NANITE", "INSTANCED_STATIC_MESHES", "SKELETAL_MESH"):
        EDIT.set_material_usage(material, getattr(unreal.MaterialUsage, "MATUSAGE_" + usage))
    EDIT.recompile_material(material)
    LIB.save_loaded_asset(material)
    return material


def master(force=False, first="rock_08", cloth=False):
    """Tarama malzemesi. Köşe rengi: R ton farkı, G kir, B kuytu. Büyük ölçekli leke tekrarları gizler."""
    name = "M_ScanCloth" if cloth else "M_Scan"
    props = dict(two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE) if cloth else {}
    material, build = new_material(name, force, **props)
    if not build:
        return material
    g = Graph(material); t = SCAN + "/T_" + first
    uv = g.mul(g.node("TextureCoordinate"), g.num("Tile", 1))
    base, arm, bump = g.tex("BaseMap", t + "_D", uv, "D"), g.tex("ArmMap", t + "_A", uv, "A"), g.tex("NormalMap", t + "_N", uv, "N")
    paint = g.node("VertexColor"); world = g.node("WorldPosition")
    flat = g.mask(world, "rg"); wall = g.link(g.mask(world, "b"), g.link(g.add(g.mask(world, "r"), g.mask(world, "g")), g.node("AppendVector"), "A"), "B")
    where = g.mul(g.lerp(wall, flat, g.num("MacroFlat", 0)), g.num("MacroScale", .0011))
    macro = g.mask(g.tex("MacroMap", t + "_D", where, "D"), "g"); macro = g.sat(g.add(g.mul(g.sub(macro, g.num("MacroMid", .3)), g.num("MacroGain", 2.4)), .5))
    grey = g.node("Desaturation"); g.link((base, "RGB"), grey, ""); g.link(g.sub(1, g.num("Saturation", 1)), grey, "Fraction")
    tone = g.one("Frac", g.mul((paint, "R"), 7.31)); color = g.mul(g.mul(grey, g.lerp((g.color("Tint", 1, 1, 1), ""), (g.color("TintB", 1, 1, 1), ""), tone)), g.num("Brightness", 1))
    spread = g.num("TintSpread", .28); color = g.mul(color, g.add(g.sub(1, spread), g.mul((paint, "R"), g.mul(spread, 2))))
    stain = g.num("MacroPower", .22); color = g.mul(color, g.add(g.sub(1, stain), g.mul(macro, g.mul(stain, 2))))
    dirt = g.sat(g.mul(g.mul((paint, "G"), g.num("DirtPower", 1)), g.lerp(.45, 1.35, macro)))
    color = g.lerp(color, g.mul(color, (g.color("DirtColor", .42, .37, .3), "")), dirt)
    hole = g.mul(g.lerp(1, g.mask(arm, "r"), g.num("CavityPower", .6)), g.lerp(1, (paint, "B"), g.num("AoPower", 1)))
    g.out(g.mul(color, hole), "MP_BASE_COLOR"); g.out(hole, "MP_AMBIENT_OCCLUSION")
    g.out(g.sat(g.add(g.add(g.mul(g.mask(arm, "g"), g.num("RoughScale", 1)), g.num("RoughAdd", 0)), g.mul(dirt, .15))), "MP_ROUGHNESS")
    g.out(g.sat(g.add(g.mul(g.mask(arm, "b"), g.num("MetalScale", 1)), g.num("MetalAdd", 0))), "MP_METALLIC"); g.out(g.num("Specular", .5), "MP_SPECULAR")
    power = g.num("NormalPower", 1); both = g.link(power, g.link(power, g.node("AppendVector"), "A"), "B"); g.out(g.one("Normalize", g.mul((bump, "RGB"), g.link(g.node("Constant", r=1), g.link(both, g.node("AppendVector"), "A"), "B")), "VectorInput"), "MP_NORMAL")
    if cloth:
        g.out(g.mul(g.mul(color, (g.color("Through", 1, .8, .55), "")), g.num("ThroughPower", .8)), "MP_SUBSURFACE_COLOR")
    return finish(material)


def plain(force=False):
    """Dokusuz: metal, cam, ışıklı yüzey."""
    material, build = new_material("M_Plain", force)
    if not build:
        return material
    g = Graph(material)
    g.out(g.color("Color", .5, .5, .5), "MP_BASE_COLOR"); g.out(g.num("Roughness", .5), "MP_ROUGHNESS"); g.out(g.num("Metallic", 0), "MP_METALLIC"); g.out(g.num("Specular", .5), "MP_SPECULAR")
    g.out(g.mul((g.color("Glow", 1, 1, 1), ""), g.num("GlowPower", 0)), "MP_EMISSIVE_COLOR")
    return finish(material)


def wear(cloth=True, force=False, first="rough_linen"):
    """Giysi malzemesi: karakterle birlikte hareket eder, dünya konumuna bakmaz. Kumaşta tüy parıltısı vardır."""
    model = unreal.MaterialShadingModel.MSM_CLOTH if cloth else unreal.MaterialShadingModel.MSM_DEFAULT_LIT
    material, build = new_material("M_WearCloth" if cloth else "M_WearHard", force, two_sided=True, shading_model=model)
    if not build:
        return material
    g = Graph(material); t = SCAN + "/T_" + first; flat = g.node("TextureCoordinate"); uv = g.mul(flat, g.num("Tile", 1))
    base, arm, bump = g.tex("BaseMap", t + "_D", uv, "D"), g.tex("ArmMap", t + "_A", uv, "A"), g.tex("NormalMap", t + "_N", uv, "N")
    noise = g.link(g.mul(flat, g.num("NoiseTile", 1.3)), g.node("TextureSampleParameter2D", parameter_name="NoiseMap", texture=LIB.load_asset(SCAN + "/T_Noise"), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, sampler_type=NOISE_KIND()), "UVs"); paint = g.node("VertexColor")
    grey = g.node("Desaturation"); g.link((base, "RGB"), grey, ""); g.link(g.sub(1, g.num("Saturation", 1)), grey, "Fraction"); color = g.mul(grey, (g.color("Tint", 1, 1, 1), "")); color = g.mul(color, g.add(.6, g.mul((paint, "R"), .8)))
    fade = g.num("Fade", .22); color = g.mul(color, g.add(g.sub(1, fade), g.mul(g.mul((noise, "R"), 2), fade))); dirt = g.sat(g.mul(g.mul((paint, "G"), g.num("DirtPower", 1)), g.add(.35, g.mul((noise, "G"), 1.3)))); color = g.lerp(color, g.mul(color, (g.color("DirtColor", .45, .36, .27), "")), dirt)
    hole = g.mul(g.lerp(1, g.mask(arm, "r"), g.num("CavityPower", .7)), g.lerp(1, (paint, "B"), g.num("AoPower", 1))); color = g.mul(color, hole)
    g.out(color, "MP_BASE_COLOR"); g.out(hole, "MP_AMBIENT_OCCLUSION"); g.out(g.sat(g.add(g.add(g.mul(g.mask(arm, "g"), g.num("RoughScale", 1)), g.num("RoughAdd", 0)), g.mul(g.sub((noise, "B"), .5), g.num("RoughSpread", .2)))), "MP_ROUGHNESS"); g.out(g.sat(g.add(g.mul(g.mask(arm, "b"), g.num("MetalScale", 1)), g.num("MetalAdd", 0))), "MP_METALLIC"); g.out(g.num("Specular", .4), "MP_SPECULAR")
    power = g.num("NormalPower", 1); both = g.link(power, g.link(power, g.node("AppendVector"), "A"), "B"); g.out(g.one("Normalize", g.mul((bump, "RGB"), g.link(g.node("Constant", r=1), g.link(both, g.node("AppendVector"), "A"), "B")), "VectorInput"), "MP_NORMAL")
    if cloth:
        g.out(g.mul(g.mul(color, (g.color("FuzzTint", 1, 1, 1), "")), g.num("FuzzPower", 1.6)), "MP_SUBSURFACE_COLOR"); g.out(g.num("Fuzz", .6), "MP_CUSTOM_DATA0")
    return finish(material)


def NOISE_KIND():
    """Gürültü dokusunun örnekleyici türü, sıkıştırmasına göre."""
    texture = LIB.load_asset(SCAN + "/T_Noise"); kind = texture.get_editor_property("compression_settings")
    if kind == unreal.TextureCompressionSettings.TC_MASKS:
        return unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    return unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if texture.get_editor_property("srgb") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR

def instance(name, parent, scan_name=None, force=True, **values):
    """Malzeme örneği: sayı, (r, g, b) ya da doku yolu verir."""
    path = SCAN + "/MI_" + name
    made = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset("MI_" + name, SCAN, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    EDIT.set_material_instance_parent(made, parent)
    if scan_name:
        for slot, kind in (("BaseMap", "D"), ("NormalMap", "N"), ("ArmMap", "A")):
            EDIT.set_material_instance_texture_parameter_value(made, slot, LIB.load_asset("%s/T_%s_%s" % (SCAN, scan_name, kind)))
    for key, value in values.items():
        if isinstance(value, (tuple, list)):
            EDIT.set_material_instance_vector_parameter_value(made, key, unreal.LinearColor(*value, 1))
        elif isinstance(value, str):
            EDIT.set_material_instance_texture_parameter_value(made, key, LIB.load_asset(value))
        else:
            EDIT.set_material_instance_scalar_parameter_value(made, key, float(value))
    EDIT.update_material_instance(made)
    LIB.save_loaded_asset(made)
    return made


def both(name):
    """Malzeme örneğini iki yüzlü yapar: kiremidin altı görünür."""
    made = LIB.load_asset(SCAN + "/MI_" + name); change = made.get_editor_property("base_property_overrides"); change.set_editor_property("override_two_sided", True); change.set_editor_property("two_sided", True); made.set_editor_property("base_property_overrides", change); EDIT.update_material_instance(made); LIB.save_loaded_asset(made)


def model(path, folder, name, nanite=True, swap=None):
    """GLB modelini malzemesiz alır, yuvalara MI_<yuva adı> malzemesini takar. Eksik malzemeleri döner."""
    pipe = unreal.InterchangeGenericAssetsPipeline()
    pipe.material_pipeline.set_editor_property("import_materials", False)
    pipe.material_pipeline.texture_pipeline.set_editor_property("import_textures", False)
    pipe.mesh_pipeline.set_editor_property("combine_static_meshes_behavior", unreal.InterchangeCombineStaticMeshesBehavior.ALL)
    pipe.common_meshes_properties.set_editor_property("vertex_color_import_option", unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE)
    pipe.mesh_pipeline.set_editor_property("build_nanite", nanite)
    pipe.mesh_pipeline.set_editor_property("collision", False)
    stack = unreal.InterchangePipelineStackOverride()
    stack.add_pipeline(pipe)
    target = folder + "/" + name
    if LIB.does_asset_exist(target):
        LIB.delete_asset(target)
    before = set(LIB.list_assets(folder, True, False)) if LIB.does_directory_exist(folder) else set()
    import_file(path, folder, name, stack)
    new = [a for a in LIB.list_assets(folder, True, False) if a not in before and isinstance(LIB.load_asset(a), unreal.StaticMesh)]
    if not LIB.does_asset_exist(target):
        if len(new) != 1:
            raise RuntimeError("%s: %d model geldi" % (name, len(new)))
        LIB.rename_asset(new[0].split(".")[0], target)
    return dress(target, swap)


def dress(target, swap=None):
    """Yuvalara malzemeleri tek seferde takar; tek tek takmak modeli her defasında baştan kurdurur."""
    mesh = LIB.load_asset(target); missing = []; slots = list(mesh.static_materials)
    for slot in slots:
        key = str(slot.material_slot_name); key = (swap or {}).get(key, key)
        path = SCAN + "/MI_" + key
        if LIB.does_asset_exist(path):
            slot.set_editor_property("material_interface", LIB.load_asset(path))
        else:
            missing.append(key)
    mesh.set_editor_property("static_materials", slots)
    LIB.save_loaded_asset(mesh)
    return missing


SKY = """
float3 d = normalize(Look); float a = acos(clamp(dot(d, normalize(Sun)), -1, 1)), h = saturate(d.z);
float L = dot(Photo, float3(.30, .59, .11)), soft = L / (1 + L * Press);
float3 glow = lerp(Gold, Rose, smoothstep(.04, .45, a)); glow = lerp(glow, Dusk, smoothstep(.40, 1.25, a));
float3 own = Photo / max(L, .001) * soft * glow.g * 1.15;
float3 c = lerp(glow * (Base + soft * Cloud), own * (Base + Cloud), Own);
c += Peach * smoothstep(CloudLow, CloudHigh, L) * smoothstep(.25, 1.1, a);
c += Gold * (exp(-a * 7) * Halo + exp(-a * 26) * Halo * 2.2);
c += float3(1, .74, .36) * Disc * (1 - smoothstep(.006, .022, a));
float haze = pow(saturate(1 - d.z / HazeHeight), 2) * HazePower;
return lerp(c, lerp(Haze, Dusk * .8, smoothstep(.35, 2.0, a)), haze) * Dim;
"""


def sky(texture, sun_u, sun_elev, yaw, elev, force=False):
    """Gökyüzü fotoğrafı: bulutlar fotoğraftan, renkler güneşe olan açıdan gelir (altın, gülkurusu, alacakaranlık). Ufukta sıcak pus."""
    material, build = new_material("M_Sky", force, two_sided=True, is_sky=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    if not build:
        return material
    g = Graph(material)
    look = g.mul(g.node("CameraVectorWS"), -1); height = g.mask(look, "b")
    turn = g.node("Arctangent2Fast"); g.link(g.mask(look, "g"), turn, "Y"); g.link(g.mask(look, "r"), turn, "X")
    u = g.add(g.mul(turn, 1 / 6.2831853), g.num("Turn", sun_u - yaw / 360.))
    high = g.mul(g.one("ArcsineFast", height), 2 / 3.14159265)                                # 0 ufuk, 1 tepe
    near = g.num("Lower", sun_elev / elev); up = g.mul(high, g.lerp(near, 1, g.sat(g.mul(g.sat(high), 1.6))))
    v = g.sub(.5, g.mul(up, .5)); uv = g.link(v, g.link(u, g.node("AppendVector"), "A"), "B")
    photo = g.node("TextureSampleParameter2D", parameter_name="Sky", texture=LIB.load_asset(texture), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=0)
    g.link(uv, photo, "UVs"); a, e = math.radians(yaw), math.radians(elev)
    colors = dict(Sun=(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)), Gold=(.87, .268, .074), Rose=(.35, .205, .158), Dusk=(.19, .30, .34), Haze=(.46, .134, .043), Peach=(.42, .19, .11))
    numbers = dict(Press=.45, Base=.10, Cloud=.95, Own=.25, Halo=.62, Disc=6., CloudLow=.5, CloudHigh=1.5, HazeHeight=.13, HazePower=.75, Dim=1.)
    paint = g.node("Custom", code=SKY, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="Gokyuzu"); pins = []
    for name in ["Look", "Photo"] + list(colors) + list(numbers):
        pin = unreal.CustomInput(); pin.set_editor_property("input_name", name); pins.append(pin)
    paint.set_editor_property("inputs", pins); g.link(look, paint, "Look"); g.link((photo, "RGB"), paint, "Photo")
    for name, value in colors.items():
        g.link((g.color(name, *value), ""), paint, name)
    for name, value in numbers.items():
        g.link(g.num(name, value), paint, name)
    g.out(paint, "MP_EMISSIVE_COLOR"); EDIT.recompile_material(material); LIB.save_loaded_asset(material)
    return material

ROOM = """
float w = max(.4, Size * 4.), h = w > 1.5 ? 2.95 : 2.05, shop = w > 1.5 ? 1. : 0.;
float3 p = float3((UV.x - .5) * w, -UV.y * h, 0), d = normalize(float3(-View.x, View.y, max(.05, View.z)));
float4 r = frac(sin(Seed * float4(127.1, 311.7, 74.7, 269.5) + float4(1, 2, 3, 4)) * 43758.5453);
float edge = w * (shop > 0 ? 0 : lerp(.10, .40, r.x));
float3 near = p + d * (.10 / d.z);
float side = w * .5 - abs(near.x);
float hung = (shop > 0 || r.y < .25) ? 0 : 1 - smoothstep(edge - .03, edge, side + .02 * sin(near.y * 5 + Seed * 40));
float fold = .72 + .28 * sin(near.x * 70 + 2.5 * sin(near.x * 21 + Seed * 9));
float3 lo = float3(-w * .5 - .7, -h - .5, 0), hi = float3(w * .5 + .7, .4, shop > 0 ? 4.2 : 3.);
float3 t3 = (lerp(lo, hi, step(0, d)) - p) / select(abs(d) < 1e-4, 1e-4, d);
float t = min(t3.x, min(t3.y, t3.z)); float3 q = p + d * t;
float3 wall = lerp(float3(.52, .42, .30), float3(.30, .36, .30), r.z), c = wall;
if (t == t3.y) c = d.y > 0 ? float3(.62, .56, .47) : float3(.20, .11, .06);
else {
  float along = t == t3.z ? q.x : q.z; float2 cell = float2(along / .17, (q.y - lo.y) / .43); float2 id = floor(cell), f = frac(cell);
  float3 k = frac(sin(dot(id, float2(12.9898, 78.233)) + Seed * 91 + float3(0, 1.7, 3.1)) * 43758.5453);
  float shelf = (shop > 0 || r.w > .55) && q.y < lo.y + 2.4 ? 1 : 0;
  float thing = step(abs(f.x - .5), .22 + .2 * k.x) * step(f.y, .25 + .6 * k.y);
  float3 goods = lerp(float3(.45, .16, .07), float3(.55, .45, .22), k.z) * (.4 + k.x);
  c = lerp(wall, lerp(float3(.10, .05, .025), goods, thing) * (f.y > .93 ? 2.2 : 1), shelf);
  float2 art = abs(float2(along - (r.x - .5) * .8, q.y + h * .42)) - float2(.34, .25);
  if (shelf < .5 && max(art.x, art.y) < 0) c = max(art.x, art.y) > -.04 ? float3(.35, .22, .07) : lerp(float3(.12, .2, .25), float3(.5, .3, .15), frac(q.y * 3 + r.y));
}
float3 lamp = float3((r.w - .5) * w * .6, .1, 1.5); float far = dot(q - lamp, q - lamp);
float3 lit = c * float3(1, .60, .30) * (Lit * 2.6 / (.5 + far)) + c * (.012 + .05 * exp(-q.z * 1.1)) * float3(1, .8, .62);
float2 bulb = float2(q.x, q.y) - float2(0, 0);
float3 b = p + d * ((lamp.z) / d.z) - lamp; lit += Lit * float3(1, .62, .30) * 9 * smoothstep(.11, .05, length(b.xy)) * step(lamp.z / d.z, t);
float3 linen = float3(.62, .58, .50) * fold;
return float4(lerp(lit, linen * float3(1, .62, .32) * Lit * .55, hung), hung * fold);
"""


def window(force=False):
    """Pencere camı: arkasında derinliği olan oda, önünde yansıma. Köşe rengi: R oda, G lamba, B en / 4 m."""
    material, build = new_material("M_Window", force)
    if not build:
        return material
    g = Graph(material); paint = g.node("VertexColor")
    view = g.node("Transform", transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT); g.link(g.node("CameraVectorWS"), view, "")
    room = g.node("Custom", code=ROOM, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4, description="Oda"); pins = []
    for name in ("UV", "View", "Seed", "Lit", "Size"):
        pin = unreal.CustomInput(); pin.set_editor_property("input_name", name); pins.append(pin)
    room.set_editor_property("inputs", pins)
    for name, source in (("UV", g.node("TextureCoordinate")), ("View", view), ("Seed", (paint, "R")), ("Lit", g.mul((paint, "G"), g.num("LampPower", 1))), ("Size", (paint, "B"))):
        g.link(source, room, name)
    cloth = g.mask(room, "a"); g.out(g.mask(room, "rgb"), "MP_EMISSIVE_COLOR")
    g.out(g.lerp((g.color("Glass", .32, .34, .36), ""), (g.color("Linen", .42, .39, .33), ""), cloth), "MP_BASE_COLOR"); g.out(g.lerp(g.num("Mirror", .30), 0, cloth), "MP_METALLIC"); g.out(g.num("Roughness", .045), "MP_ROUGHNESS"); g.out(g.num("Specular", 1), "MP_SPECULAR")
    return finish(material)

def pattern(path, name, normal=False):
    """Kendi ürettiğimiz döşenebilir doku (dalga, gürültü)."""
    import_file(path, SCAN, name); texture = LIB.load_asset(SCAN + "/" + name); texture.set_editor_property("srgb", False)
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if normal else unreal.TextureCompressionSettings.TC_MASKS); LIB.save_loaded_asset(texture)
    return texture


def sea(force=False):
    """Boğaz: iki yönde akan dalga, alçak güneşte pırıltı yolu."""
    material, build = new_material("M_Sea", force)
    if not build:
        return material
    g = Graph(material); flat = g.mask(g.node("WorldPosition"), "rg"); time = g.node("Time"); waves = []
    for size, x, y in ((1 / 1900., .011, .017), (1 / 6100., -.006, .009), (1 / 640., .03, -.021)):
        move = g.link(g.mul(time, y), g.link(g.mul(time, x), g.node("AppendVector"), "A"), "B"); waves.append(g.mask(g.tex("Wave%d" % len(waves), SCAN + "/T_Waves_N", g.add(g.mul(flat, size), move), "N"), "rg"))
    tilt = g.mul(g.add(g.add(waves[0], waves[1]), g.mul(waves[2], .7)), g.num("Chop", .34)); g.out(g.one("Normalize", g.link(g.node("Constant", r=1), g.link(tilt, g.node("AppendVector"), "A"), "B"), "VectorInput"), "MP_NORMAL")
    g.out(g.color("Deep", .010, .034, .044), "MP_BASE_COLOR"); g.out(g.num("Roughness", .13), "MP_ROUGHNESS"); g.out(g.num("Specular", .45), "MP_SPECULAR")
    return finish(material)


def smoke(force=False):
    """Baca dumanı kartı: yükselen, dağılan, güneşle ısınan."""
    material, build = new_material("M_Smoke", force, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    if not build:
        return material
    g = Graph(material); uv = g.node("TextureCoordinate"); time = g.node("Time"); seed = g.mask(g.node("ObjectPositionWS"), "r"); u, v = g.mask(uv, "r"), g.mask(uv, "g"); rise = g.sub(1, v)
    def noise(name, scale, speed, channel):
        at = g.link(g.add(g.add(g.mul(v, scale * 1.3), g.mul(time, speed)), g.mul(seed, .0007)), g.link(g.add(g.mul(u, scale * .5), g.mul(seed, .0013)), g.node("AppendVector"), "A"), "B"); return g.mask(g.tex(name, SCAN + "/T_Noise", at, "A"), channel)
    sway = g.mul(g.sub(noise("NoiseA", .35, .035, "b"), .5), g.mul(rise, 1.5)); across = g.one("Abs", g.sub(g.add(u, sway), .5)); wide = g.add(.15, g.mul(rise, .33))
    body = g.sat(g.sub(1, g.op("Divide", across, wide))); body = g.mul(body, body); thick = g.sat(g.add(.25, g.mul(g.sub(noise("NoiseB", .55, .05, "r"), .30), 1.5))); fade = g.mul(g.mul(g.sat(g.mul(v, 1.25)), g.sat(g.mul(v, 1.25))), g.sat(g.mul(rise, 9)))
    g.out(g.mul(g.mul(g.mul(body, thick), fade), g.num("Density", .50)), "MP_OPACITY"); g.out(g.mul((g.color("Color", 1., .66, .42), ""), g.num("Power", .75)), "MP_EMISSIVE_COLOR")
    EDIT.recompile_material(material); LIB.save_loaded_asset(material); return material


def bird(force=False):
    """Martı: sürü kendi merkezinde döner, kanatlar tepe noktasında çırpar. Köşe rengi: R evre, G kanat ağırlığı."""
    material, build = new_material("M_Bird", force, two_sided=True)
    if not build:
        return material
    g = Graph(material); paint = g.node("VertexColor"); time = g.node("Time"); where = g.node("WorldPosition")
    beat = g.one("Sine", g.add(g.mul(time, g.num("Flap", 1.1)), (paint, "R"))); glide = g.sat(g.add(.45, g.mul(g.one("Sine", g.add(g.mul(time, .11), g.mul((paint, "R"), 3))), 1.3)))
    lift = g.mul(g.mul(beat, glide), g.mul(g.mul((paint, "G"), (paint, "G")), g.num("Reach", 34))); up = g.link(lift, g.link(g.node("Constant2Vector"), g.node("AppendVector"), "A"), "B")
    turn = g.node("RotateAboutAxis"); g.link(g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)), turn, "NormalizedRotationAxis"); g.link(g.mul(time, g.num("Speed", .02)), turn, "RotationAngle"); g.link(g.node("ObjectPositionWS"), turn, "PivotPoint"); g.link(where, turn, "Position")
    g.out(g.add(turn, up), "MP_WORLD_POSITION_OFFSET"); g.out(g.color("Color", .62, .60, .57), "MP_BASE_COLOR"); g.out(g.num("Roughness", .8), "MP_ROUGHNESS")
    return finish(material)


def prop(source, name, **values):
    """Poly Haven modeli: dokularını kendi ana malzememize bağlar. Malzeme adları modeldeki adlardır."""
    path = glob.glob(os.path.join(source, name, "*.gltf"))[0]; data = json.load(open(path, encoding="utf-8")); folder = os.path.dirname(path)
    uri = lambda slot: data["images"][data["textures"][slot["index"]]["source"]]["uri"] if slot else None
    for m in data["materials"]:
        key, pbr = m["name"], m.get("pbrMetallicRoughness", {}); maps = (("D", uri(pbr.get("baseColorTexture"))), ("N", uri(m.get("normalTexture"))), ("A", uri(pbr.get("metallicRoughnessTexture"))))
        for kind, file in maps:
            target = "%s/T_%s_%s" % (SCAN, key, kind)
            if not file or LIB.does_asset_exist(target):
                continue
            import_file(os.path.join(folder, file), SCAN, "T_%s_%s" % (key, kind)); texture = LIB.load_asset(target); texture.set_editor_property("srgb", kind == "D")
            texture.set_editor_property("compression_settings", {"D": unreal.TextureCompressionSettings.TC_BC7, "N": unreal.TextureCompressionSettings.TC_NORMALMAP, "A": unreal.TextureCompressionSettings.TC_MASKS}[kind])
            if kind == "N":
                texture.set_editor_property("flip_green_channel", True)
            LIB.save_loaded_asset(texture)
        soft = "lea" in key.lower() or "plant" in key.lower() or "branch" in key.lower()
        instance(key, LIB.load_asset(SCAN + ("/M_ScanCloth" if soft else "/M_Scan")), key if maps[0][1] and maps[1][1] and maps[2][1] else None, **dict(dict(TintSpread=0, DirtPower=0, MacroPower=.10), **values))
    missing = model(path, "/Game/Arena/Props", name); box = LIB.load_asset("/Game/Arena/Props/" + name).get_bounds()
    return missing, [round(v) for v in (box.origin.x, box.origin.y, box.origin.z, box.box_extent.x, box.box_extent.y, box.box_extent.z)]