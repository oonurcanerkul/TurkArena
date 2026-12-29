"""Dövüş efektlerinin malzemeleri: ilerleyen su dalgası ve göl, yumuşak toz bulutu, su damlası. Editörün Python'undan: import effects; effects.build()
Sayıları oyun verir (Source/TurkArena/ArenaFx.cpp: Flow, Puff, Gust, Splash)."""
import os

import scan_kit as kit
import unreal

PROPS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Import", "Props")

# Su yüzeyinin yüksekliği, cm. Kıyı taşların altına dalar: su, taş aralarını doldurarak biter.
HEIGHT = """
struct FWater
{
	float4 A, B, C, D, Bank; float Front, Reach, Level, Crest;
	float Ring(float4 k, float2 p)
	{
		float q = length(p - k.xy), u = q - 8 - k.z * 165;
		return k.w * 1.5 * sin(u * .20 + 1.57) * exp(-u * u / (500 + 1500 * k.z)) * exp(-k.z * 1.1) * saturate(k.z * 8) * 90 / (90 + q * .5);
	}
	float Shore(float2 p)
	{
		float a = atan2(p.y, p.x), f = min(Front, Reach);
		float d = length(p) - f - min(16, f * .06) * (.55 * sin(a * 3 + 1.1) + .30 * sin(a * 5 + 4) + .15 * sin(a * 11 + 2));
		if (Bank.w > 0) // kara tarafı: Hoca gölün kıyısında durur, su iki yana doğru onun gerisine sokulur
		{
			float k = p.y * Bank.x - p.x * Bank.y, e = Bank.z - dot(p, Bank.xy) + 7 * sin(k * .023 + .6) + 3.5 * sin(k * .061 + 2) - k * k * .00035, h = max(40 - abs(d - e), 0) / 40;
			d = max(d, e) + h * h * 10;
		}
		return d;
	}
	float Height(float2 p)
	{
		float d = Shore(p), c = d + 24, r = length(p), a = atan2(p.y, p.x);
		float swell = Crest * (.74 + .20 * sin(a * 7 + Front * .013) + .16 * sin(a * 13 - Front * .021 + 2) + .10 * sin(a * 29 + Front * .03));
		float film = Level - 13 * smoothstep(-16, 12, d) - 13 * smoothstep(Reach + 5, Reach + 50, r);
		float crest = swell * exp(-c * c / (c > 0 ? 130 : 1100));
		float tail = c < 0 ? swell * .17 * sin(c * .15) * exp(c / 120) : 0;
		float rings = (Ring(A, p) + Ring(B, p) + Ring(C, p) + Ring(D, p)) * smoothstep(6, -40, d);
		return film + crest + tail + rings;
	}
};
FWater w; w.A = Ring0; w.B = Ring1; w.C = Ring2; w.D = Ring3; w.Bank = Bank; w.Front = Front; w.Reach = Reach; w.Level = Level; w.Crest = Crest;
float2 p = Where - Centre.xy;
"""
LIFT = HEIGHT + "return float3(0, 0, w.Height(p));"
# Eğim ve köpük: köpük dalgayla birlikte yürür, tepede ve kıyı çizgisinde sıklaşır, arkada dantel gibi kalır.
FACE = HEIGHT + """
float e = 1.6;
float2 slope = float2(w.Height(p + float2(e, 0)) - w.Height(p - float2(e, 0)), w.Height(p + float2(0, e)) - w.Height(p - float2(0, e))) / (2 * e);
float d = w.Shore(p), c = d + 24, turn = atan2(p.y, p.x) / 6.2831853, far = saturate((min(Front, Reach) - 120) / 480);
float3 run = lerp(Texture2DSampleLevel(Tex, TexSampler, float2(turn * 7, c / 62), 0).rgb, Texture2DSampleLevel(Tex, TexSampler, float2(turn * 29, c / 62 + .37), 0).rgb, far);
float3 fix = Texture2DSampleLevel(Tex, TexSampler, Where / 118, 0).rgb, fine = Texture2DSampleLevel(Tex, TexSampler, Where / 31 + .5, 0).rgb;
float grain = run.r * .52 + run.g * .28 + fine.b * .30, vein = pow(1 - abs(fix.g * 2 - 1), 5) * .75 + fine.r * .30;
float cover = .74 * exp(-(c + 4) * (c + 4) / (c > -4 ? 80 : 620)) + .40 * exp(-(d + 1) * (d + 1) / 40);
float foam = smoothstep(.98 - cover, 1.16 - cover, grain) + (c < 0 ? .95 * exp(c / 120) * smoothstep(.55, .90, vein) : 0);
foam = saturate(foam * Milk * 1.35);
float4 spots[4] = { Ring0, Ring1, Ring2, Ring3 }; float boil = 0;                          // batanın çevresinde kaynayan köpük
for (int i = 0; i < 4; i++) { float2 o = p - spots[i].xy; boil += spots[i].w * exp(-dot(o, o) / (700 + 2600 * spots[i].z)) * exp(-spots[i].z * 1.5) * saturate(spots[i].z * 7); }
boil = saturate(boil * .55); foam = max(foam, boil * smoothstep(1.04 - .60 * boil, 1.24 - .60 * boil, grain + vein * .3));
return float4(slope + (fine.rg - .5) * foam * 1.1, foam, saturate(.45 + fine.b * .8));
"""
# Göl kıyıdan açıldıkça derinleşir.
DEEP = HEIGHT + "return Deep * smoothstep(-6, -190, w.Shore(p));"
CARD = "return ResolvedView.ViewRight * ((UV.x - .5) * Wide) - ResolvedView.ViewUp * ((UV.y - .5) * Wide) - Offset;"
PUFF = """
float2 c = UV * 2 - 1; float r2 = dot(c, c), body = saturate(1 - r2); body *= body;
float grain = Near.r * .55 + Far.g * .45, thick = saturate((grain + body * .75 - .62) * 2.1);
return float4(normalize(ResolvedView.ViewRight * c.x - ResolvedView.ViewUp * c.y - ResolvedView.ViewForward * sqrt(max(.05, 1 - r2))), Fade * thick * saturate(body * 3));
"""


def custom(g, code, kind, name, **sources):
    """Kendi hesabımız: girişleri adlarıyla bağlar."""
    made = g.node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, kind), description=name); pins = []
    for key in sources:
        pin = unreal.CustomInput(); pin.set_editor_property("input_name", key); pins.append(pin)
    made.set_editor_property("inputs", pins)
    for key, source in sources.items():
        g.link(source, made, key)
    return made


def water(force=False):
    """Su: tek katmanlı su gölgelemesi. Altındaki taşlar görünür, üstü gökyüzünü yansıtır, köpüğü mayalı süttür."""
    material, build = kit.new_material("M_ArenaWater", force, shading_model=unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER, tangent_space_normal=False, two_sided=False)
    if not build:
        return material
    g = kit.Graph(material); where = g.mask(g.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS), "rg"); time = g.node("Time")
    ports = dict(Where=where, Centre=(g.color("Centre", 0, 0, 0), ""))
    for k in range(4):
        ports["Ring%d" % k] = (g.color("Ring%d" % k, 0, 0, 9), "RGBA")
    ports["Bank"] = (g.node("VectorParameter", parameter_name="Bank", default_value=unreal.LinearColor(1, 0, 0, 0)), "RGBA")
    for name, value in dict(Front=300, Reach=700, Level=1.4, Crest=14).items():
        ports[name] = g.num(name, value)
    g.out(custom(g, LIFT, "CMOT_FLOAT3", "Su yuksekligi", **ports), "MP_WORLD_POSITION_OFFSET")
    milk = g.num("Milk", .7)
    noise = g.node("TextureObjectParameter", parameter_name="NoiseMap", texture=kit.LIB.load_asset(kit.SCAN + "/T_Noise"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    face = custom(g, FACE, "CMOT_FLOAT4", "Su yuzu", Tex=noise, Milk=milk, **ports); foam = g.mask(face, "b"); deep = custom(g, DEEP, "CMOT_FLOAT1", "Derinlik", Deep=g.num("Deep", 0), **ports)
    tilt = []
    for size, x, y in ((1 / 160., .09, .06), (1 / 61., -.11, .13)):
        move = g.link(g.mul(time, y), g.link(g.mul(time, x), g.node("AppendVector"), "A"), "B"); tilt.append(g.mask(g.tex("Wave%d" % len(tilt), kit.SCAN + "/T_Waves_N", g.add(g.mul(where, size), move), "N"), "rg"))
    fine = g.mul(g.add(tilt[0], tilt[1]), g.lerp(g.num("Chop", .13), g.num("ChopDeep", .24), deep)); slope = g.sub(fine, g.mask(face, "rg"))
    g.out(g.one("Normalize", g.link(g.node("Constant", r=1), g.link(slope, g.node("AppendVector"), "A"), "B"), "VectorInput"), "MP_NORMAL")
    g.out(g.mul((g.color("Foam", .66, .64, .58), ""), g.mask(face, "a")), "MP_BASE_COLOR"); g.out(foam, "MP_OPACITY"); g.out(g.lerp(g.num("Roughness", .05), .55, foam), "MP_ROUGHNESS"); g.out(g.num("Specular", .30), "MP_SPECULAR"); g.out(g.num("Bend", 1.12), "MP_REFRACTION")
    body = g.node("SingleLayerWaterMaterialOutput"); pins = [str(n) for n in kit.EDIT.get_material_expression_input_names(body)]; print("su girisleri", pins)
    g.link(g.lerp(g.lerp((g.color("Haze", .0035, .0050, .0050), ""), (g.color("HazeMilk", .026, .026, .022), ""), milk), (g.color("HazeDeep", .012, .034, .036), ""), deep), body, pins[0]); g.link(g.lerp((g.color("Drink", .012, .0055, .0045), ""), (g.color("DrinkDeep", .52, .34, .30), ""), deep), body, pins[1])
    kit.EDIT.recompile_material(material); kit.LIB.save_loaded_asset(material)
    return material


def puff(force=False):
    """Toz bulutu: kameraya dönük, ışığı sahneden alan yumuşak kart. Parça verisi: 0 örtücülük, 1-3 renk, 4 tohum, 5 en (cm)."""
    material, build = kit.new_material("M_Puff", force, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT, two_sided=True, tangent_space_normal=False, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_DIRECTIONAL)
    if not build:
        return material
    g = kit.Graph(material); uv = g.node("TextureCoordinate"); time = g.node("Time")
    fade = g.node("ScalarParameter", parameter_name="Fade", default_value=.4, use_custom_primitive_data=True, primitive_data_index=0); wide = g.node("ScalarParameter", parameter_name="Wide", default_value=100, use_custom_primitive_data=True, primitive_data_index=5)
    tone = g.node("VectorParameter", parameter_name="Tone", default_value=unreal.LinearColor(.46, .39, .31, .3), use_custom_primitive_data=True, primitive_data_index=1); seed = (tone, "A")
    away = g.mask(g.sub(g.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS), g.node("ObjectPositionWS")), "rgb")
    g.out(custom(g, CARD, "CMOT_FLOAT3", "Kameraya don", UV=uv, Wide=wide, Offset=away), "MP_WORLD_POSITION_OFFSET")

    def noise(name, scale, sx, sy, speed):
        at = g.link(g.add(g.mul(seed, sy), g.mul(time, speed)), g.link(g.mul(seed, sx), g.node("AppendVector"), "A"), "B"); return (g.tex(name, kit.SCAN + "/T_Noise", g.add(g.mul(uv, scale), at), "A"), "RGB")
    face = custom(g, PUFF, "CMOT_FLOAT4", "Bulut", UV=uv, Near=noise("NearMap", .42, 7.3, 3.9, .03), Far=noise("FarMap", .85, 2.1, 9.7, -.04), Fade=fade)
    soft = g.node("DepthFade"); g.link(g.mask(face, "a"), soft, "Opacity"); g.link(g.mul(wide, .22), soft, "FadeDistance")
    g.out((tone, "RGB"), "MP_BASE_COLOR"); g.out(soft, "MP_OPACITY"); g.out(g.mask(face, "rgb"), "MP_NORMAL"); g.out(g.node("Constant", r=1), "MP_ROUGHNESS"); g.out(g.node("Constant", r=0), "MP_SPECULAR")
    kit.EDIT.recompile_material(material); kit.LIB.save_loaded_asset(material)
    return material


def build(force=False):
    """Hepsini kurar; force=True malzemeleri yeniler."""
    made = [water(force), puff(force), kit.instance("arena_drop", kit.plain(), Color=(.10, .13, .14), Roughness=.03, Specular=1.)]
    if force or not kit.LIB.does_asset_exist("/Game/Arena/Props/WaterDisc"):
        kit.model(os.path.join(PROPS, "WaterDisc.glb"), "/Game/Arena/Props", "WaterDisc", nanite=False)
        disc = kit.LIB.load_asset("/Game/Arena/Props/WaterDisc"); slots = list(disc.static_materials); [s.set_editor_property("material_interface", made[0]) for s in slots]; disc.set_editor_property("static_materials", slots); kit.LIB.save_loaded_asset(disc)
    for name in ("Kazan", "KazanYer", "Duduk", "Nal1", "Nal2", "Esek", "Kalkan", "KalkanVur", "Kisneme", "Savur", "Vurgu", "SapanDon", "SapanAt", "KazanAl", "KalkanKur", "Dortnal", "Ok", "DegnekCevir", "MenuGez", "MenuSec", "KirbacSavur", "KirbacSak", "KirbacGiris", "SecAttila", "TasKilic", "Kalkan2", "Kalkan3", "Kalkan4", "KalkanTahta", "KalkanTahta2", "KalkanTahta3", "AciKeloglan", "AciKeloglan2", "AciKeloglan3", "AciKeloglanAgir", "AciKeloglanAgir2", "AciBattal", "AciBattal2", "AciBattal3", "AciBattalAgir", "AciBattalAgir2", "AciHoca", "AciHoca2", "AciHoca3", "AciHocaAgir", "AciHocaAgir2", "AciAttila", "AciAttila2", "AciAttila3", "AciAttilaAgir", "AciAttilaAgir2"):
        if force or not kit.LIB.does_asset_exist("/Game/Arena/Sounds/" + name):
            kit.import_file(os.path.join(os.path.dirname(PROPS), "Sounds", name + ".wav"), "/Game/Arena/Sounds", name); kit.LIB.save_asset("/Game/Arena/Sounds/" + name, False)
    keep_sounds()
    return [m.get_name() for m in made]


def keep_sounds():
    """Dövüş sesleri bellekte tam durur: diskten akan ses ilk çalışında 0,1 saniye geç gelir (Tests/oyun/ses.ps1). Uzun ortam döngüleri akmaya devam eder."""
    done = 0
    for path in kit.LIB.list_assets("/Game/Arena/Sounds"):
        sound = kit.LIB.load_asset(path.split(".")[0]); short = not sound.get_name().startswith("Amb")
        want = unreal.SoundWaveLoadingBehavior.FORCE_INLINE if short else unreal.SoundWaveLoadingBehavior.RETAIN_ON_LOAD
        if sound.get_editor_property("loading_behavior") != want:
            sound.set_editor_property("loading_behavior", want); kit.LIB.save_loaded_asset(sound); done += 1
    return done
