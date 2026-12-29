"""Fragman setlerinin malzemeleri, dokuları ve modelleri: hepsi /Game/Fragman/Dunya altında. film_al.py çağırır (FILM_IS=dunya, model, doku).
Modeller Art/Film/dunya.py çıktısıdır (Saved/Fragman/dunya); taramalar FILM_TARAMA klasöründen gelir (Poly Haven, CC0)."""
import glob
import json
import os
import unreal
import scan_kit as kit

LIB, EDIT, TOOLS, SCAN = kit.LIB, kit.EDIT, kit.TOOLS, kit.SCAN
HOME = "/Game/Fragman/Dunya"
HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, "..", "Saved", "Fragman", "dunya")
AVERAGE = json.load(open(os.path.join(HERE, "..", "Art", "scan_colors.json")))
F1, F3, F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT4


# ---------- dokular
def texture(path, name, kind):
    """kind: D renk, N normal, A kuytu/pürüz/metal, H gökyüzü."""
    kit.import_file(path, HOME, name); t = LIB.load_asset(HOME + "/" + name); C = unreal.TextureCompressionSettings; t.set_editor_property("srgb", kind == "D"); t.set_editor_property("compression_settings", dict(D=C.TC_BC7, N=C.TC_NORMALMAP, A=C.TC_MASKS, H=C.TC_HDR_COMPRESSED)[kind])
    if kind == "H": t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    LIB.save_loaded_asset(t); return t


def dokular(note):
    source = os.environ["FILM_TARAMA"]
    for name in ("burned_ground_01", "brown_mud_02", "brown_mud_rocks_01"):
        for kind, file in (("D", "Diffuse"), ("N", "nor_dx"), ("A", "arm")): texture("%s/%s/%s.jpg" % (source, name, file), "T_%s_%s" % (name, kind), kind)
    for name in ("approaching_storm", "aarfontein_dusk"): texture("%s/%s.exr" % (source, name), "T_" + name, "H")
    for name in ("dead_tree_trunk", "dead_tree_trunk_02", "dead_quiver_trunk", "dry_branches_medium_01", "boulder_01"):
        data = json.load(open("%s/%s/%s.gltf" % (source, name, name), encoding="utf-8")); uri = lambda slot: data["images"][data["textures"][slot["index"]]["source"]]["uri"] if slot else None
        for m in data["materials"]:
            pbr = m.get("pbrMetallicRoughness", {}); have = {}
            for kind, file in (("D", uri(pbr.get("baseColorTexture"))), ("N", uri(m.get("normalTexture"))), ("A", uri(pbr.get("metallicRoughnessTexture")))):
                if file: texture("%s/%s/%s" % (source, name, file), "T_%s_%s" % (m["name"], kind), kind); have[kind] = "%s/T_%s_%s" % (HOME, m["name"], kind)
            maps = dict(BaseMap=have.get("D"), NormalMap=have.get("N"), ArmMap=have.get("A")); own(m["name"], LIB.load_asset(SCAN + "/M_Scan"), Tint=(.34, .31, .30), TintB=(.34, .31, .30), Saturation=.35, TintSpread=0, MacroPower=0, DirtPower=0, AoPower=0, MetalScale=0, **{k: v for k, v in maps.items() if v})
        model("%s/%s/%s.gltf" % (source, name, name), name); note("model", name)


# ---------- malzeme araçları
def own(name, parent, scan=None, folder=SCAN, **values):
    path = "%s/MI_%s" % (HOME, name); made = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset("MI_" + name, HOME, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); EDIT.set_material_instance_parent(made, parent)
    if scan: values = dict(dict(BaseMap="%s/T_%s_D" % (folder, scan), NormalMap="%s/T_%s_N" % (folder, scan), ArmMap="%s/T_%s_A" % (folder, scan)), **values)
    for key, value in values.items():
        if isinstance(value, (tuple, list)): EDIT.set_material_instance_vector_parameter_value(made, key, unreal.LinearColor(*value, 1))
        elif isinstance(value, str): EDIT.set_material_instance_texture_parameter_value(made, key, LIB.load_asset(value))
        else: EDIT.set_material_instance_scalar_parameter_value(made, key, float(value))
    EDIT.update_material_instance(made); LIB.save_loaded_asset(made); return made


def tuned(name, scan, color, saturation=.35, **values):
    """Taramayı istenen ortalama renge getirir."""
    r, g, b, _ = AVERAGE[scan]; grey = .3 * r + .59 * g + .11 * b; base = [grey + (c - grey) * saturation for c in (r, g, b)]; tint = [t / max(.004, c) for t, c in zip(color, base)]; return own(name, LIB.load_asset(SCAN + "/M_Scan"), scan, **dict(dict(Tint=tint, TintB=[tint[0] * 1.12, tint[1], tint[2] * .9], Saturation=saturation, MacroMid=g, TintSpread=.38, MacroPower=.35, DirtPower=1.1, DirtColor=(.30, .27, .25)), **values))


def fresh(name, **props):
    path = HOME + "/" + name; m = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name, HOME, unreal.Material, unreal.MaterialFactoryNew()); EDIT.delete_all_material_expressions(m)
    for key, value in props.items(): m.set_editor_property(key, value)
    return m, kit.Graph(m)


def code(g, text, out, **inputs):
    """HLSL düğümü; girdiler sayı (parametre adıyla), renk ya da düğüm."""
    node = g.node("Custom", code=text, output_type=out, description="Film"); pins = []
    for name in inputs: pin = unreal.CustomInput(); pin.set_editor_property("input_name", name); pins.append(pin)
    node.set_editor_property("inputs", pins)
    for name, value in inputs.items():
        if isinstance(value, (int, float)): value = g.num(name, value)
        elif isinstance(value, tuple) and isinstance(value[0], (int, float)): value = (g.color(name, *value), "")
        g.link(value, node, name)
    return node


def noise(g, uv, name="NoiseMap"): return g.link(uv, g.node("TextureSampleParameter2D", parameter_name=name, texture=LIB.load_asset(SCAN + "/T_Noise"), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, sampler_type=kit.NOISE_KIND()), "UVs")
def done(m, nanite=True):
    for usage in (("NANITE",) if nanite else ()) + ("INSTANCED_STATIC_MESHES",): EDIT.set_material_usage(m, getattr(unreal.MaterialUsage, "MATUSAGE_" + usage))
    EDIT.recompile_material(m); LIB.save_loaded_asset(m); return m


def bend(g, bump, power): both = g.link(power, g.link(power, g.node("AppendVector"), "A"), "B"); return g.one("Normalize", g.mul((bump, "RGB"), g.link(g.node("Constant", r=1), g.link(both, g.node("AppendVector"), "A"), "B")), "VectorInput")


# ---------- malzemeler
def toprak():
    """Savaş alanı toprağı: yanık zemin ile ıslak çamur karışır, çukurlarda su birikir, köyde altında kor yanar."""
    m, g = fresh("M_Toprak"); uv = g.node("TextureCoordinate"); t = HOME + "/T_"; a = [g.tex("Yanik" + k, t + "burned_ground_01_" + k, uv, k) for k in "DNA"]; b = [g.tex("Camur" + k, t + "brown_mud_02_" + k, g.mul(uv, .83), k) for k in "DNA"]; paint = g.node("VertexColor"); far = noise(g, g.mul(uv, .11)); near = noise(g, g.mul(uv, .9), "NoiseB")
    mud = g.sat(g.mul(g.sub(g.add((paint, "G"), g.mul(g.sub((far, "R"), .5), 1.1)), g.num("Kuru", .5)), 3.)); color = g.lerp(g.mul((a[0], "RGB"), (g.color("YanikTon", .62, .56, .54), "")), g.mul((b[0], "RGB"), (g.color("CamurTon", .60, .52, .48), "")), mud); water = g.sat(g.mul(g.sub(g.add((paint, "G"), g.mul(g.sub((far, "G"), .5), .7)), g.num("Su", .80)), 7.)); shade = g.mul((paint, "B"), g.lerp(g.mask(a[2], "r"), g.mask(b[2], "r"), mud)); color = g.mul(g.mul(color, g.lerp(1, .42, water)), g.mul(shade, g.add(.65, g.mul((paint, "R"), .7)))); g.out(g.mul(color, g.num("Koyuluk", 1.)), "MP_BASE_COLOR"); g.out(shade, "MP_AMBIENT_OCCLUSION")
    rough = g.lerp(g.add(g.mul(g.mask(a[2], "g"), .9), .05), g.mul(g.mask(b[2], "g"), g.num("CamurParlak", .72)), mud); g.out(g.lerp(rough, .05, water), "MP_ROUGHNESS"); g.out(g.lerp(.35, .9, water), "MP_SPECULAR"); flat = g.lerp((a[1], "RGB"), (b[1], "RGB"), mud); g.out(g.one("Normalize", g.lerp(flat, g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)), g.mul(water, .92)), "VectorInput"), "MP_NORMAL")
    beat = g.add(.7, g.mul(g.one("Sine", g.add(g.mul(g.node("Time"), .55), g.mul((far, "B"), 9.))), .3)); coal = g.mul(g.mul(g.sat(g.mul(g.sub((near, "R"), .60), 7.)), g.sat(g.mul(g.sub((far, "B"), g.num("KorEsik", .56)), 6.))), g.sub(1, mud)); g.out(g.mul(g.mul(g.mul(coal, beat), (g.color("KorRengi", 1., .16, .018), "")), g.num("Kor", 0.)), "MP_EMISSIVE_COLOR"); return done(m)


def komur():
    """Yanmış tahta: siyah, çatlaklarında kor."""
    m, g = fresh("M_Komur"); uv = g.mul(g.node("TextureCoordinate"), g.num("Tile", 1.)); t = SCAN + "/T_weathered_peeling_timber_"; base, bump, arm = (g.tex(n, t + k, uv, k) for n, k in (("BaseMap", "D"), ("NormalMap", "N"), ("ArmMap", "A"))); paint = g.node("VertexColor"); big = noise(g, g.mul(uv, .55)); grey = g.node("Desaturation"); g.link((base, "RGB"), grey, ""); g.link(g.node("Constant", r=.85), grey, "Fraction"); ash = g.sat(g.mul(g.sub((big, "G"), .55), 4.)); g.out(g.mul(g.mul(grey, g.lerp((g.color("Komur", .085, .078, .075), ""), (g.color("Kul", .55, .53, .52), ""), g.mul(ash, .5))), (paint, "B")), "MP_BASE_COLOR"); g.out(g.lerp(.62, .95, ash), "MP_ROUGHNESS"); g.out(bend(g, bump, g.num("NormalPower", 1.6)), "MP_NORMAL"); g.out(g.mask(arm, "r"), "MP_AMBIENT_OCCLUSION"); g.out(g.node("Constant", r=.35), "MP_SPECULAR")
    crack = g.sat(g.mul(g.sub(.62, g.mask(arm, "r")), 5.)); patch = g.sat(g.mul(g.sub((big, "R"), .47), 5.)); beat = g.add(.65, g.mul(g.one("Sine", g.add(g.mul(g.node("Time"), 1.1), g.add(g.mul((big, "B"), 12.), g.mul((paint, "R"), 20.)))), .35)); g.out(g.mul(g.mul(g.mul(g.add(crack, .07), patch), beat), g.mul((g.color("KorRengi", 1., .17, .02), ""), g.num("Kor", 5.))), "MP_EMISSIVE_COLOR"); return done(m)


GOK = """
float3 d = normalize(Look); float h = saturate(d.z), L = dot(Photo, float3(.30, .59, .11)); L = L / (1 + L * Press);
float g = saturate(dot(d, normalize(GlowDir))); float near = pow(g, GlowTight);
float3 c = lerp(Ufuk, Tepe, pow(h, .45)); c *= .25 + CloudPower * pow(saturate(L), CloudHard);
c += Glow * GlowPower * near * (.25 + 1.5 * L) * saturate(1 - h * GlowHigh); c = lerp(c, Pus + Glow * GlowPower * .55 * near, pow(1 - h, HazeTight) * HazePower);
float3 S = normalize(StarDir), Rt = normalize(cross(float3(0, 0, 1), S)), U = cross(S, Rt); float f = dot(d, S);
if (StarOpen > 0 && f > .1) {
  float2 p = float2(dot(d, Rt), dot(d, U)) / f / max(.001, StarSize); float r = length(p), a = atan2(p.y, p.x) / 6.2831853;
  float2 q = float2(p.x + p.y, p.y - p.x) * .70711; float sd = min(max(abs(p.x), abs(p.y)), max(abs(q.x), abs(q.y))) - 1;
  float n1 = Texture2DSampleLevel(N, NSampler, float2(a * 3 + .1, r * .10), 0).r, n2 = Texture2DSampleLevel(N, NSampler, p * .11 + .3, 0).g, n3 = Texture2DSampleLevel(N, NSampler, p * .31 + .7, 0).r, n4 = Texture2DSampleLevel(N, NSampler, float2(a * 2, T * .035), 0).b;
  float ridge = pow(1 - abs(n2 * 2 - 1), 26) + .6 * pow(1 - abs(n3 * 2 - 1), 38); float reach = 1 + StarOpen * 5.5; float crack = ridge * smoothstep(reach, reach * .25, r) * step(0, sd + .05) * StarCrack;
  float edge = exp(-abs(sd) * lerp(46, 16, StarOpen)) * smoothstep(0, .25, StarOpen); float fill = smoothstep(.02, -.10 - .6 * (1 - StarOpen), sd + (1 - StarOpen) * 1.1 + (n3 - .5) * .22 * (1 - StarOpen));
  float rays = pow(saturate(n4 * 1.55 - .25), 3) * exp(-max(0, r - .8) * .42) * StarOpen * 2.2; float halo = exp(-max(0, sd) * 1.25) * StarOpen;
  c *= 1 - .6 * StarOpen * exp(-r * .16); c += (StarColor * (edge * 9 + crack * 7 + rays + halo * .75) + float3(1, .95, .86) * fill * 26) * StarPower;
}
return c * Dim;
"""


def gok():
    """Fırtına göğü: bulutun biçimi fotoğraftan, rengi sahneden. İstenirse sekiz köşeli yıldızla yarılır."""
    m, g = fresh("M_FilmGok", two_sided=True, is_sky=True, used_with_instanced_static_meshes=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); look = g.mul(g.node("CameraVectorWS"), -1); turn = g.node("Arctangent2Fast"); g.link(g.mask(look, "g"), turn, "Y"); g.link(g.mask(look, "r"), turn, "X"); u = g.add(g.add(g.mul(turn, 1 / 6.2831853), g.num("Turn", 0.)), g.mul(g.node("Time"), g.num("Akis", .0006))); v = g.sub(.5, g.mul(g.one("ArcsineFast", g.mask(look, "b")), 1 / 3.14159265)); uv = g.link(v, g.link(u, g.node("AppendVector"), "A"), "B"); photo = g.node("TextureSampleParameter2D", parameter_name="Sky", texture=LIB.load_asset(HOME + "/T_approaching_storm"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=0); g.link(uv, photo, "UVs"); grain = g.node("TextureObjectParameter", parameter_name="Tanecik", texture=LIB.load_asset(SCAN + "/T_Noise"), sampler_type=kit.NOISE_KIND())
    g.out(code(g, GOK, F3, Look=look, Photo=(photo, "RGB"), N=grain, T=g.node("Time"), Ufuk=(.030, .022, .024), Tepe=(.010, .013, .020), Glow=(1., .28, .07), Pus=(.018, .013, .014), GlowDir=(-1., 0., .05), StarDir=(-1., 0., .5), StarColor=(1., .74, .36), Press=.55, CloudPower=2.2, CloudHard=1.3, GlowPower=.0, GlowTight=5., GlowHigh=2.2, HazeTight=7., HazePower=.85, StarOpen=0., StarSize=.12, StarCrack=1., StarPower=1., Dim=1.), "MP_EMISSIVE_COLOR"); EDIT.recompile_material(m); LIB.save_loaded_asset(m); return m


YER = """
float3 b = Box * 100, l = L / 100, p = (L - float3(UV.x * 2 - 1, 0, 1 - UV.y * 2) * .4) / 100, s = C.rgb; float t = T;
if (Burst > .5) { float a = s.r * 6.2831853, z = lerp(-Down, 1, s.g); float3 v = float3(cos(a) * sqrt(max(0, 1 - z * z)), sin(a) * sqrt(max(0, 1 - z * z)), z) * Speed * (.25 + s.b * s.b); return v * (1 - exp(-Drag * Age)) / Drag + float3(0, 0, -.5 * Fall * Age * Age) - l * b + Wind * Age * .3; }
float3 go = Wind * t * (.55 + .9 * s.b) + Swirl * float3(sin(t * (.7 + s.r) + s.g * 40), sin(t * (.6 + s.g) + s.b * 50 + 2), .6 * sin(t * (.9 + s.b) + s.r * 60));
return (frac(p + .5 + go / b) - .5 - l) * b;
"""
BOY = """
float3 s = C.rgb; float k = 1;
if (Burst > .5) k = saturate(1 - Age / (Life * (.4 + .8 * s.g))); else { float3 b = Box * 100, l = (L - float3(UV.x * 2 - 1, 0, 1 - UV.y * 2) * .4) / 100; float3 go = Wind * T * (.55 + .9 * s.b); float3 e = 1 - abs(frac(l + .5 + go / b) * 2 - 1); k = smoothstep(0, .16, min(e.x, min(e.y, e.z))) * (.55 + .45 * sin(T * (5 + 9 * s.r) + s.g * 40)); }
k *= step(s.r, Amount); return (UV.x * 2 - 1) * k * Size * (.35 + s.b * s.b * 1.5) * ResolvedView.ViewRight + (1 - UV.y * 2) * k * Size * (.35 + s.b * s.b * 1.5) * ResolvedView.ViewUp;
"""


def tanecik():
    """Kor, kül, ay ışığı, kıvılcım: yeri ekran kartında hesaplanır. Box: kutunun ölçeği (m)."""
    m, g = fresh("M_Tanecik", two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); local = g.node("LocalPosition"); paint = g.node("VertexColor"); uv = g.node("TextureCoordinate"); time = g.node("Time"); size, wind, burst, age = g.node("ObjectScale") if hasattr(unreal, "MaterialExpressionObjectScale") else g.color("Kutu", 1, 1, 1), g.color("Wind", 20, 8, 45), g.num("Burst", 0), g.num("Age", 0)
    move = code(g, YER, F3, L=local, C=paint, UV=uv, T=time, Box=(size, ""), Wind=(wind, ""), Burst=burst, Age=age, Speed=700., Drag=2.4, Fall=700., Down=.2, Swirl=14.); card = code(g, BOY, F3, L=local, C=paint, UV=uv, T=time, Box=(size, ""), Wind=(wind, ""), Burst=burst, Age=age, Life=1., Size=1., Amount=1.); g.out(g.add(move, card), "MP_WORLD_POSITION_OFFSET")
    g.out(code(g, "return 1 - length(UV * 2 - 1);", F1, UV=uv), "MP_OPACITY_MASK"); g.out(code(g, "float k = .25 + 1.5 * C.b * C.b; float f = Burst > .5 ? exp(-Age * 2.2) : .7 + .3 * sin(T * 13 * (.3 + C.g) + C.r * 50); return lerp(ColorB, ColorA, saturate(C.g * 1.3 - .15)) * Power * k * f;", F3, UV=uv, C=paint, T=time, Burst=burst, Age=age, ColorA=(1., .30, .05), ColorB=(1., .10, .01), Power=22.), "MP_EMISSIVE_COLOR"); m.set_editor_property("opacity_mask_clip_value", .12); done(m, False)
    own("kor", m, Wind=(26, 10, 62), Swirl=16., Size=.62, Power=30.); own("kul", m, Wind=(18, -9, -22), Swirl=20., Size=1.0, Power=.05, ColorA=(1., .92, .88), ColorB=(.5, .45, .45)); own("ay", m, Wind=(4, 0, 34), Swirl=9., Size=.42, Power=16., ColorA=(.62, .80, 1.), ColorB=(.95, .93, .82)); own("kivilcim", m, Burst=1, Size=.7, Power=60., ColorA=(1., .52, .16), ColorB=(1., .30, .06)); own("toz", m, Burst=1, Size=1.6, Power=.25, Speed=420., Fall=420., ColorA=(.5, .42, .34), ColorB=(.3, .26, .22), Life=1.6); own("altin", m, Wind=(-14, 6, 20), Swirl=18., Size=.7, Power=18., ColorA=(1., .70, .30), ColorB=(1., .45, .12))


KUMAS_DESEN = """
float2 p = UV * 14; float2 id = floor(p), f = frac(p) - .5; float o = frac(sin(dot(id, float2(12.9, 78.2))) * 43758.5); float a = atan2(f.y, f.x) + o * 6, r = length(f);
float petal = smoothstep(.02, -.02, r - (.17 + .06 * cos(a * 5))), eye = smoothstep(.01, -.01, r - .055); float leaf = smoothstep(.02, -.02, length((f - float2(.24 * cos(o * 40), .24 * sin(o * 40))) * float2(1, 2.4)) - .10);
float3 c = lerp(Zemin, Yaprak, leaf); c = lerp(c, lerp(Cicek, Cicek2, step(.5, o)), petal); c = lerp(c, Goz, eye);
float2 e = min(UV, 1 - UV); float b = min(e.x, e.y), run = e.x < e.y ? UV.y : UV.x; float zig = abs(frac(run * 22) - .5) * .05; c = lerp(c, Kenar, step(b, .085)); c = lerp(c, Goz, step(abs(b - .045 - zig + .012), .006)); c = lerp(c, Goz, step(abs(b - .085), .003)); return c;
"""


def yazma():
    """Aykız'ın yazması: baskılı ince kumaş; Erime büyüdükçe ay ışığına dağılır."""
    m, g = fresh("M_Yazma", two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); uv = g.node("TextureCoordinate"); paint = g.node("VertexColor"); time = g.node("Time"); melt = g.num("Erime", 0.); n = noise(g, g.mul(uv, 1.1)); fine = noise(g, g.mul(uv, 6.), "NoiseB"); weave = g.tex("NormalMap", SCAN + "/T_caban_N", g.mul(uv, 9), "N"); color = code(g, KUMAS_DESEN, F3, UV=uv, Zemin=(.30, .012, .018), Yaprak=(.035, .11, .045), Cicek=(.62, .42, .10), Cicek2=(.62, .50, .42), Goz=(.72, .62, .46), Kenar=(.045, .010, .035)); dust = g.sat(g.mul(g.sub((n, "G"), .42), 2.6)); color = g.lerp(color, (g.color("Toz", .13, .105, .085), ""), g.mul(dust, .55)); blood = g.sat(g.mul(g.sub((n, "R"), .66), 12.)); color = g.lerp(color, (g.color("Kan", .045, .004, .004), ""), g.mul(blood, .85))
    line = g.add(g.mul((n, "B"), .72), g.mul((fine, "R"), .28)); left = g.sub(line, g.sub(g.mul(melt, 1.25), .12)); g.out(color, "MP_BASE_COLOR"); g.out(g.mul(color, .55), "MP_SUBSURFACE_COLOR"); g.out(g.node("Constant", r=.82), "MP_ROUGHNESS"); g.out(g.node("Constant", r=.25), "MP_SPECULAR"); g.out((weave, "RGB"), "MP_NORMAL"); g.out(g.add(g.mul(left, 12.), .5), "MP_OPACITY_MASK"); g.out(g.mul(g.mul(g.sat(g.sub(1, g.mul(left, 15.))), g.sat(g.mul(melt, 9.))), g.mul((g.color("Isik", .55, .76, 1.), ""), g.num("IsikGucu", 26.))), "MP_EMISSIVE_COLOR")
    sway = code(g, "float w = C.r * Ruzgar * (1 + 2.2 * M); return float3(sin(T * 2.3 + UV.x * 9 + UV.y * 4), .8 * sin(T * 1.7 + UV.y * 8 + 1), .5 * sin(T * 2.9 + UV.x * 7)) * w + float3(0, 0, 1) * M * M * 14 * C.r;", F3, UV=uv, C=paint, T=time, M=melt, Ruzgar=.8); g.out(sway, "MP_WORLD_POSITION_OFFSET"); done(m, False); own("film_yazma", m)


def sancak():
    m, g = fresh("M_Sancak", two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); uv = g.node("TextureCoordinate"); paint = g.node("VertexColor"); n = noise(g, g.mul(uv, .62)); fine = noise(g, g.mul(uv, 3.1), "NoiseB"); weave = g.tex("NormalMap", SCAN + "/T_rough_linen_N", g.mul(uv, 6), "N")
    color = code(g, "float2 p = (UV - float2(.42, .5)) * float2(1.95, 1.35) / .34; float2 q = float2(p.x + p.y, p.y - p.x) * .70711; float s = min(max(abs(p.x), abs(p.y)), max(abs(q.x), abs(q.y))); float ring = step(s, 1) - step(s, .86) + step(s, .42) - step(s, .30); return lerp(Zemin, Altin, saturate(ring));", F3, UV=uv, Zemin=(.20, .012, .014), Altin=(.46, .30, .08)); color = g.mul(color, g.add(.35, g.mul((fine, "G"), .9)))
    rag = code(g, "float e = min(min(UV.y, 1 - UV.y) * 1.4, (1 - UV.x) * 1.1) + .02; float tear = N.g * .8 + F * .25; return min(e * 3.2 - tear * .8 + .28, .74 - N.r + .05) ;", F1, UV=uv, N=(n, "RGB"), F=(fine, "R")); g.out(g.mul(color, g.sat(g.add(.15, g.mul(rag, 5.)))), "MP_BASE_COLOR"); g.out(g.mul(color, .5), "MP_SUBSURFACE_COLOR"); g.out(g.node("Constant", r=.9), "MP_ROUGHNESS"); g.out((weave, "RGB"), "MP_NORMAL"); g.out(g.add(g.mul(rag, 14.), .4), "MP_OPACITY_MASK")
    g.out(code(g, "float w = C.r; return float3(sin(T * 4.6 - UV.x * 9 + UV.y * 2) * 13 + sin(T * 7.7 - UV.x * 17) * 4, 0, sin(T * 3.9 - UV.x * 7) * 6) * w;", F3, UV=uv, C=paint, T=g.node("Time")), "MP_WORLD_POSITION_OFFSET"); done(m, False); own("film_sancak", m)


def isin():
    """Gökten inen ışık sütunu: kenarı erir, içinde toz akar."""
    m, g = fresh("M_Isin", used_with_instanced_static_meshes=True, two_sided=True, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); uv = g.node("TextureCoordinate"); time = g.node("Time"); face = g.node("DotProduct"); g.link(g.node("PixelNormalWS"), face, "A"); g.link(g.node("CameraVectorWS"), face, "B"); at = g.link(g.add(g.mul(g.mask(uv, "g"), 1.4), g.mul(time, 1.1)), g.link(g.mul(g.mask(uv, "r"), 2.), g.node("AppendVector"), "A"), "B"); n = noise(g, at); soft = g.node("DepthFade", fade_distance_default=60.)
    g.out(g.mul(g.mul(code(g, "float e = pow(saturate(abs(F)), Sert); return e * (.55 + .9 * N) * smoothstep(0, .06, V) * Guc;", F1, F=face, N=(n, "R"), V=g.mask(uv, "g"), Sert=2.4, Guc=6.), soft), (g.color("Renk", 1., .72, .36), "")), "MP_EMISSIVE_COLOR"); EDIT.recompile_material(m); LIB.save_loaded_asset(m); return m


def nefes():
    """Soğukta ağızdan çıkan buğu: kenarı dağınık, içi kıvrılan tek kart."""
    m, g = fresh("M_Nefes", two_sided=True, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); uv = g.node("TextureCoordinate"); time = g.node("Time"); drift = g.mul(time, .045); seed = g.num("Tohum", 0.); n = noise(g, g.add(g.add(g.mul(uv, .30), drift), seed)); fine = noise(g, g.add(g.sub(g.mul(uv, .5), drift), seed), "NoiseB"); soft = g.node("DepthFade", fade_distance_default=6.)
    g.out(g.mul(g.mul(code(g, "float2 p = UV * 2 - 1; float n = N * .65 + K * .35; float r = length(p) + (n - .5) * .9; float a = saturate(1 - r * 1.15); return a * a * smoothstep(.12, .85, n) * smoothstep(1, .75, length(p)) * Guc;", F1, UV=uv, N=(n, "R"), K=(fine, "G"), Guc=0.), soft), (g.color("Renk", .62, .74, 1.), "")), "MP_EMISSIVE_COLOR"); EDIT.recompile_material(m); LIB.save_loaded_asset(m); return m


def malzemeler(note):
    ground = toprak(); own("toprak", ground); own("toprak_koy", ground, Kor=4.5, Su=.93, Kuru=.72); own("toprak_gol", ground, Kuru=.36, Su=.74, CamurParlak=.55, CamurTon=(.40, .36, .35)); own("toprak_sur", ground, Kuru=.58, Su=.86, YanikTon=(.60, .52, .46)); note("toprak")
    wood = komur(); own("film_komur", wood); own("film_komur_sonuk", wood, Kor=0.); note("komur"); gok(); note("gok"); tanecik(); own("film_kor", LIB.load_asset(HOME + "/M_Tanecik")); note("tanecik"); yazma(); sancak(); isin(); note("kumas, isik")
    tuned("film_tas_a", "rock_08", (.105, .092, .082)); tuned("film_tas_b", "rock_3", (.070, .062, .058)); tuned("film_sur_a", "rock_08", (.200, .172, .145), .5, NormalPower=1.2); tuned("film_sur_b", "rock_3", (.150, .130, .112), .5, NormalPower=1.2); tuned("film_sur_c", "rock_2", (.235, .205, .170), .5, NormalPower=1.2); tuned("film_dolgu", "grey_plaster_03", (.115, .098, .082), .5, NormalPower=1.4, RoughAdd=.2)
    tuned("film_saz", "rough_wood", (.060, .048, .036), .5, MacroPower=0) if "rough_wood" in AVERAGE else own("film_saz", LIB.load_asset(SCAN + "/M_Plain"), Color=(.05, .04, .03), Roughness=.9); own("film_degnek", LIB.load_asset(SCAN + "/M_Scan"), "weathered_peeling_timber", Tint=(.62, .42, .26), TintB=(.62, .42, .26), Saturation=.5, MacroPower=0, Tile=1.5)
    plain = LIB.load_asset(SCAN + "/M_Plain"); own("film_yildiz", plain, Color=(1., .62, .22), Metallic=1, Roughness=.2, Glow=(1., .56, .18), GlowPower=2.2); own("film_yogurt", plain, Color=(.78, .74, .66), Roughness=.35, Specular=.5); own("film_siyah", plain, Color=(0, 0, 0), Roughness=1, Specular=0)
    own("film_altin", LIB.load_asset(SCAN + "/M_Scan"), "metal_plate_02", Tint=(2.6, 1.75, .72), TintB=(2.6, 1.75, .72), Saturation=0, TintSpread=0, MacroPower=0, DirtPower=0, MetalScale=0, MetalAdd=1, RoughScale=.45, RoughAdd=.02, NormalPower=.5, CavityPower=.6, Tile=1.4); own("film_su", LIB.load_asset(SCAN + "/M_Sea"), Chop=.045, Deep=(.004, .005, .006), Roughness=.045, Specular=.6); note("taslar")


# ---------- modeller
SLOT = {"ToprakKoy": {"toprak": "toprak_koy"}, "ToprakGol": {"toprak": "toprak_gol"}, "ToprakSur": {"toprak": "toprak_sur"}}


def model(path, name, nanite=True):
    pipe = unreal.InterchangeGenericAssetsPipeline(); pipe.material_pipeline.set_editor_property("import_materials", False); pipe.material_pipeline.texture_pipeline.set_editor_property("import_textures", False); pipe.mesh_pipeline.set_editor_property("combine_static_meshes_behavior", unreal.InterchangeCombineStaticMeshesBehavior.ALL); pipe.common_meshes_properties.set_editor_property("vertex_color_import_option", unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE); pipe.mesh_pipeline.set_editor_property("build_nanite", nanite); pipe.mesh_pipeline.set_editor_property("collision", False); stack = unreal.InterchangePipelineStackOverride(); stack.add_pipeline(pipe); target = HOME + "/" + name
    if LIB.does_asset_exist(target): LIB.delete_asset(target)
    before = set(LIB.list_assets(HOME, True, False)); kit.import_file(path, HOME, name, stack); new = [a for a in LIB.list_assets(HOME, True, False) if a not in before and isinstance(LIB.load_asset(a), unreal.StaticMesh)]
    if not LIB.does_asset_exist(target):
        if len(new) != 1: raise RuntimeError("%s: %d model" % (name, len(new)))
        LIB.rename_asset(new[0].split(".")[0], target)
    mesh = LIB.load_asset(target); slots = list(mesh.static_materials); missing = []
    for s in slots:
        key = str(s.material_slot_name); key = SLOT.get(name, {}).get(key, key); path = next((p for p in (HOME + "/MI_" + key, SCAN + "/MI_" + key) if LIB.does_asset_exist(p)), None)
        if path: s.set_editor_property("material_interface", LIB.load_asset(path))
        else: missing.append(key)
    mesh.set_editor_property("static_materials", slots); LIB.save_loaded_asset(mesh); return missing


def modeller(note):
    only = [n for n in os.environ.get("FILM_MODEL", "").split(",") if n]
    for path in sorted(glob.glob(GLB + "/*.glb")):
        name = os.path.splitext(os.path.basename(path))[0]
        if not only or name in only: note("model", name, model(path, name, name not in ("Yazma", "Sancak", "Tanecik", "BaslikTurk", "BaslikYildiz", "Dizgin")) or "")
