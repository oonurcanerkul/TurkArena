"""Kan damlası, kan lekesi çıkartması ve kılıç kıvılcımı malzemeleri.
Editörün Python'undan: import blood; blood.load()"""
import scan_kit as kit
import unreal
from effects import custom


def _sampler_type(texture):
    """Dokunun sıkıştırma ve sRGB ayarına uygun örnekleyici türünü döner."""
    if not texture:
        return unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    kind = texture.get_editor_property("compression_settings")
    if kind == unreal.TextureCompressionSettings.TC_MASKS:
        return unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    return unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if texture.get_editor_property("srgb") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR


def kan(force=False):
    """Uçan kan damlası: opak, ıslak koyu kırmızı, arkadan gelen ışıkta ince kırmızı kenar parıltısı."""
    material, build = kit.new_material(
        "M_Kan",
        force,
        blend_mode=unreal.BlendMode.BLEND_OPAQUE,
        shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT,
    )
    if not build:
        return material
    g = kit.Graph(material)
    g.out(g.color("Color", 0.11, 0.003, 0.003), "MP_BASE_COLOR")
    g.out(g.num("Roughness", 0.34), "MP_ROUGHNESS")
    g.out(g.num("Specular", 0.3), "MP_SPECULAR")
    g.out(g.node("Constant", r=0.0), "MP_METALLIC")

    fresnel = g.node("Fresnel", exponent=3.5, base_reflect_fraction=0.0)
    rim = g.mul(g.mul((g.color("RimColor", 0.32, 0.012, 0.008), ""), g.num("RimStrength", 0.25)), fresnel)
    g.out(rim, "MP_EMISSIVE_COLOR")
    return kit.finish(material)


def kan_leke(force=False):
    """Kan lekesi çıkartması (4x4 atlas): Cell (0-15), Age (0 taze - 1 kuru), Alpha (0-1)."""
    material, build = kit.new_material(
        "M_KanLeke",
        force,
        blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,
        material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL,
    )
    if not build:
        return material
    g = kit.Graph(material)
    uv = g.node("TextureCoordinate")

    # 4x4 atlas hücresi: Cell [0..15] -> (col, row)
    cell_clamped = g.mul(g.sat(g.mul(g.num("Cell", 0.0), 1.0 / 15.0)), 15.0)
    cell = g.one("Floor", g.add(cell_clamped, 0.001))
    row = g.one("Floor", g.add(g.mul(cell, 0.25), 0.001))
    col = g.sub(cell, g.mul(row, 4.0))

    u = g.mul(g.add(g.sat(g.mask(uv, "r")), col), 0.25)
    v = g.mul(g.add(g.sat(g.mask(uv, "g")), row), 0.25)
    atlas_uv = g.link(v, g.link(u, g.node("AppendVector"), "A"), "B")

    tex_path = kit.SCAN + "/T_KanLeke"
    tex_asset = kit.LIB.load_asset(tex_path) if kit.LIB.does_asset_exist(tex_path) else None
    tex_props = dict(
        parameter_name="StainMap",
        sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS,
        sampler_type=_sampler_type(tex_asset),
    )
    if tex_asset:
        tex_props["texture"] = tex_asset
    stain = g.link(atlas_uv, g.node("TextureSampleParameter2D", **tex_props), "UVs")

    thick = (stain, "R")
    ring = (stain, "G")
    mask = (stain, "A")

    age = g.sat(g.num("Age", 0.0))
    alpha = g.sat(g.num("Alpha", 1.0))

    # Kenar halkası kurudukça merkezden biraz daha erken kahverengileşir ve matlaşır
    local_age = g.sat(g.add(age, g.mul(ring, g.mul(age, 0.35))))

    # Kalınlık (R) arttıkça renk koyulaşır; Age=0 taze koyu kırmızı, Age=1 kuru kahverengi
    fresh = g.lerp((g.color("FreshThin", 0.20, 0.008, 0.006), ""), (g.color("FreshThick", 0.045, 0.0015, 0.0015), ""), thick)
    dry = g.lerp((g.color("DryThin", 0.095, 0.028, 0.014), ""), (g.color("DryThick", 0.025, 0.008, 0.005), ""), thick)
    color = g.mul(g.lerp(fresh, dry, local_age), g.lerp(1.0, 0.55, ring))

    g.out(color, "MP_BASE_COLOR")
    g.out(g.lerp(0.12, 0.55, local_age), "MP_ROUGHNESS")
    density = g.lerp(0.78, 1.0, g.sat(g.add(thick, ring)))
    g.out(g.mul(g.mul(mask, density), alpha), "MP_OPACITY")

    kit.EDIT.recompile_material(material)
    kit.LIB.save_loaded_asset(material)
    return material


def kivilcim(force=False):
    """Kılıç kıvılcımı: unlit, additive, parlaklık 18, turuncu-sarı; parçacık ömründen bağımsız."""
    material, build = kit.new_material(
        "M_Kivilcim",
        force,
        blend_mode=unreal.BlendMode.BLEND_ADDITIVE,
        shading_model=unreal.MaterialShadingModel.MSM_UNLIT,
        two_sided=True,
    )
    if not build:
        return material
    g = kit.Graph(material)
    g.out(g.mul((g.color("Color", 1.0, 0.55, 0.12), ""), g.num("Power", 18.0)), "MP_EMISSIVE_COLOR")
    kit.EDIT.set_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    kit.EDIT.recompile_material(material)
    kit.LIB.save_loaded_asset(material)
    return material


# Kameraya dönük kart eksenleri: X = Way'in ekrana izdüşümü, Y = ona dik ve dünyada aşağı (+V).
_BASIS = """
float3 V = ResolvedView.ViewForward;
float wl = length(Way);
float3 W = wl > 1e-4 ? Way / wl : ResolvedView.ViewRight;
float3 P = W - dot(W, V) * V;
float L = saturate(length(P));
float3 Xdir = L > 1e-4 ? P / L : ResolvedView.ViewRight;
float3 Xraw = lerp(ResolvedView.ViewRight, Xdir, smoothstep(0.0, 0.2, L));
Xraw -= dot(Xraw, V) * V;
float xl = length(Xraw);
float3 X = xl > 1e-4 ? Xraw / xl : ResolvedView.ViewRight;
float3 Y = normalize(cross(X, V));
if (Y.z > 1e-4 || (abs(Y.z) <= 1e-4 && dot(Y, ResolvedView.ViewUp) > 0)) Y = -Y;
"""

_WPO = _BASIS + """
float Size = Wide * lerp(0.6, 1.0, L);
return X * ((UV.x - 0.16) * Size) + Y * ((UV.y - 0.5) * Size) - V * 16.0 - Offset; // gövdenin önünde durur
"""

_ATLAS = """
float row = min(floor(saturate(Seed) * 4.0), 3.0);
float c = clamp(0.7 + Age * 2.9, 0.0, 3.0);
float c0 = floor(c);
float c1 = min(c0 + 1.0, 3.0);
float2 u = saturate(UV);
return float4((u + float2(c0, row)) * 0.25, (u + float2(c1, row)) * 0.25);
"""

_BLEND = """
float c = clamp(0.7 + Age * 2.9, 0.0, 3.0);
float f = frac(c);
float3 rgb = lerp(S0, S1, f);
float a = lerp(A0, A1, f);
float dissolve = saturate((Age - 0.66) / 0.34);
float mask = saturate(a - dissolve * (1.45 - 0.70 * rgb.r));
return float4(rgb.r, (rgb.g - 0.5) * 2.0, (rgb.b - 0.5) * 2.0, mask);
"""

_NORMAL = _BASIS + """
return normalize(-V - X * (Slope.x * 0.6) - Y * (Slope.y * 0.6));
"""


def sicrama(force=False):
    """Kılıç vuruşunda havada görünen kan sıçraması: 4x4 atlas, yönlü kamera kartı, kalınlıktan dünya normali."""
    material, build = kit.new_material(
        "M_KanSicrama",
        force,
        blend_mode=unreal.BlendMode.BLEND_MASKED,
        shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT,
        two_sided=True,
        tangent_space_normal=False,
    )
    if not build:
        return material

    g = kit.Graph(material)
    uv = g.node("TextureCoordinate")

    # Parça verisi: 0 Age, 1-3 Way (RGB), 4 Seed (A), 5 Wide
    age = g.node("ScalarParameter", parameter_name="Age", default_value=0.35, use_custom_primitive_data=True, primitive_data_index=0)
    way_seed = g.node("VectorParameter", parameter_name="Way", default_value=unreal.LinearColor(1.0, 0.0, 0.0, 0.0), use_custom_primitive_data=True, primitive_data_index=1)
    way = (way_seed, "")
    seed = (way_seed, "A")
    wide = g.node("ScalarParameter", parameter_name="Wide", default_value=110.0, use_custom_primitive_data=True, primitive_data_index=5)

    # Dünya konumu kayması: (0.16, 0.5) noktası parçanın merkezinde, U ekseni Way'in ekrana izdüşümü
    away = g.mask(
        g.sub(
            g.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),
            g.node("ObjectPositionWS"),
        ),
        "rgb",
    )
    g.out(custom(g, _WPO, "CMOT_FLOAT3", "Sicrama karti", UV=uv, Way=way, Wide=wide, Offset=away), "MP_WORLD_POSITION_OFFSET")

    # 4x4 atlas: satır Seed'den, sütun c0 ve c1 Age'den (ilk sütunun köşeli tabakası atlanır); iki ayrı TextureSampleParameter2D örneği
    uvs = custom(g, _ATLAS, "CMOT_FLOAT4", "Atlas UV", UV=uv, Seed=seed, Age=age)
    uv0, uv1 = g.mask(uvs, "rg"), g.mask(uvs, "ba")

    tex_path = kit.SCAN + "/T_KanSicrama"
    tex_asset = kit.LIB.load_asset(tex_path) if kit.LIB.does_asset_exist(tex_path) else None
    if tex_asset:
        changed = False
        if tex_asset.get_editor_property("srgb"):
            tex_asset.set_editor_property("srgb", False)
            changed = True
        if tex_asset.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_MASKS:
            tex_asset.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            changed = True
        if not tex_asset.get_editor_property("never_stream"):  # kartın kendisi minicik, motor yoksa en bulanık katı yükler
            tex_asset.set_editor_property("never_stream", True)
            changed = True
        if changed:
            kit.LIB.save_loaded_asset(tex_asset)

    tex_props = dict(
        parameter_name="SplashMap",
        sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS,
        sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS,
    )
    if tex_asset:
        tex_props["texture"] = tex_asset

    s0 = g.link(uv0, g.node("TextureSampleParameter2D", **tex_props), "UVs")
    s1 = g.link(uv1, g.node("TextureSampleParameter2D", **tex_props), "UVs")

    # İki sütunu kesirle karıştır; Age > 0.66 iken ince yerlerden başlayarak erit
    blend = custom(g, _BLEND, "CMOT_FLOAT4", "Kare karistir", Age=age, S0=(s0, "RGB"), A0=(s0, "A"), S1=(s1, "RGB"), A1=(s1, "A"))
    thick = g.mask(blend, "r")
    slope = g.mask(blend, "gb")
    mask = g.mask(blend, "a")

    normal = custom(g, _NORMAL, "CMOT_FLOAT3", "Dunya normali", Way=way, Slope=slope)
    color = g.lerp((g.color("ThinColor", 0.112, 0.003, 0.003), ""), (g.color("ThickColor", 0.03, 0.001, 0.001), ""), thick)

    g.out(color, "MP_BASE_COLOR")
    g.out(g.mul(color, g.num("EmissiveScale", 0.015)), "MP_EMISSIVE_COLOR")
    g.out(g.num("Roughness", 0.36), "MP_ROUGHNESS")
    g.out(g.num("Specular", 0.25), "MP_SPECULAR")
    g.out(normal, "MP_NORMAL")
    g.out(mask, "MP_OPACITY_MASK")

    kit.EDIT.recompile_material(material)
    kit.LIB.save_loaded_asset(material)
    return material


# Minik kartı (UV 0-1) dünya konumu kaymasıyla dört köşeye gerer.
# U = 0 eski kenar, U = 1 yeni kenar; V = 0 kabza, V = 1 sivri uç.
_IZ_WPO = """
return lerp(lerp(EskiKabza, EskiUc, UV.y), lerp(YeniKabza, YeniUc, UV.y), UV.x) - Offset;
"""

# Şerit yüzünün dünya normali (RGB) ve saydamlığı (A).
# Çizgi dokusu yalnız V'ye bağlıdır: ardışık kare parçalarının sınırında dikiş oluşmaz.
_IZ_FACE = """
float u = saturate(UV.x);
float v = saturate(UV.y);

float yas = lerp(Age + Step, Age, u);
float omur = saturate(1.0 - yas);
float sonme = omur > 0.0 ? pow(omur, 1.6) : 0.0;

float3 blade = lerp(EskiUc - EskiKabza, YeniUc - YeniKabza, u);
float bladeLen = max(length(blade), 1.0);
float tipSpan = clamp(1.8 / bladeLen, 0.01, 0.12);
float hs = smoothstep(0.30, 0.96, v);
float hilt = hs > 0.0 ? pow(hs, 2.4) : 0.0;
float tip = 1.0 - smoothstep(1.0 - tipSpan, 1.0, v);
float en = hilt * lerp(1.0, 0.82, smoothstep(0.92, 1.0, v)) * tip;

float v1 = v * 26.0;
float i1 = floor(v1), f1 = frac(v1);
f1 = f1 * f1 * (3.0 - 2.0 * f1);
float n1 = lerp(frac(sin(i1 * 127.1 + 31.7) * 43758.5453), frac(sin((i1 + 1.0) * 127.1 + 31.7) * 43758.5453), f1);

float v2 = v * 63.0 + 13.7;
float i2 = floor(v2), f2 = frac(v2);
f2 = f2 * f2 * (3.0 - 2.0 * f2);
float n2 = lerp(frac(sin(i2 * 269.5 + 17.3) * 43758.5453), frac(sin((i2 + 1.0) * 269.5 + 17.3) * 43758.5453), f2);

float v3 = v * 131.0 + 5.1;
float i3 = floor(v3), f3 = frac(v3);
f3 = f3 * f3 * (3.0 - 2.0 * f3);
float n3 = lerp(frac(sin(i3 * 419.2 + 73.1) * 43758.5453), frac(sin((i3 + 1.0) * 419.2 + 73.1) * 43758.5453), f3);

float grain = n1 * 0.45 + n2 * 0.35 + n3 * 0.20;
float gs = saturate(n2 * 0.6 + n3 * 0.4);
float glint = gs > 0.0 ? pow(gs, 2.4) : 0.0;
float streak = lerp(0.76, 1.18, grain) + glint * 0.24;

float alpha = saturate(saturate(Power) * sonme * en * streak * Density);

float3 dU = lerp(YeniKabza - EskiKabza, YeniUc - EskiUc, v);
float3 rawN = cross(dU, blade);
float nLen = length(rawN);
float3 viewBack = -ResolvedView.ViewForward;
float3 n = nLen > 1e-4 ? rawN / nLen : viewBack;
if (dot(n, viewBack) < 0.0) n = -n;
n = normalize(lerp(n, viewBack, 0.20));

return float4(n, alpha);
"""


def iz(force=False):
    """Silah savurma izi: yarı saydam, iki yüzlü, sahne ışığını alan WPO şerit parçası."""
    material, build = kit.new_material(
        "M_Iz",
        force,
        blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,
        shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT,
        two_sided=True,
        tangent_space_normal=False,
        translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_DIRECTIONAL,
    )
    if not build:
        return material

    g = kit.Graph(material)
    uv = g.node("TextureCoordinate")

    # Parça verisi: 0 Age, 1 Step, 2 Power, 3-5 EskiKabza, 7-9 EskiUc, 11-13 YeniKabza, 15-17 YeniUc
    age = g.node("ScalarParameter", parameter_name="Age", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    step = g.node("ScalarParameter", parameter_name="Step", default_value=0.25, use_custom_primitive_data=True, primitive_data_index=1)
    power = g.node("ScalarParameter", parameter_name="Power", default_value=1.0, use_custom_primitive_data=True, primitive_data_index=2)
    eski_kabza = g.node("VectorParameter", parameter_name="EskiKabza", default_value=unreal.LinearColor(0.0, -30.0, 0.0, 0.0), use_custom_primitive_data=True, primitive_data_index=3)
    eski_uc = g.node("VectorParameter", parameter_name="EskiUc", default_value=unreal.LinearColor(0.0, -30.0, 100.0, 0.0), use_custom_primitive_data=True, primitive_data_index=7)
    yeni_kabza = g.node("VectorParameter", parameter_name="YeniKabza", default_value=unreal.LinearColor(0.0, 30.0, 0.0, 0.0), use_custom_primitive_data=True, primitive_data_index=11)
    yeni_uc = g.node("VectorParameter", parameter_name="YeniUc", default_value=unreal.LinearColor(0.0, 30.0, 100.0, 0.0), use_custom_primitive_data=True, primitive_data_index=15)

    away = g.mask(
        g.sub(
            g.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),
            g.node("ObjectPositionWS"),
        ),
        "rgb",
    )

    g.out(
        custom(
            g,
            _IZ_WPO,
            "CMOT_FLOAT3",
            "Iz karti",
            UV=uv,
            EskiKabza=(eski_kabza, ""),
            EskiUc=(eski_uc, ""),
            YeniKabza=(yeni_kabza, ""),
            YeniUc=(yeni_uc, ""),
            Offset=away,
        ),
        "MP_WORLD_POSITION_OFFSET",
    )

    face = custom(
        g,
        _IZ_FACE,
        "CMOT_FLOAT4",
        "Iz yuzu",
        UV=uv,
        Age=age,
        Step=step,
        Power=power,
        Density=g.num("Density", 0.22),
        EskiKabza=(eski_kabza, ""),
        EskiUc=(eski_uc, ""),
        YeniKabza=(yeni_kabza, ""),
        YeniUc=(yeni_uc, ""),
    )

    g.out(g.color("Color", 0.72, 0.76, 0.82), "MP_BASE_COLOR")
    g.out(g.mask(face, "a"), "MP_OPACITY")
    g.out(g.mask(face, "rgb"), "MP_NORMAL")
    g.out(g.node("Constant", r=0.35), "MP_ROUGHNESS")
    g.out(g.node("Constant", r=0.5), "MP_SPECULAR")

    kit.EDIT.recompile_material(material)
    kit.LIB.save_loaded_asset(material)
    return material


def load(force=False):
    """M_Kan, M_KanLeke, M_KanSicrama, M_Kivilcim ve M_Iz malzemelerini kurar; force=True olanları yeniler."""
    return [kan(force), kan_leke(force), sicrama(force), kivilcim(force), iz(force)]
