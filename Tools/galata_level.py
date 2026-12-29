"""Galata gün batımı arenasını açık editörde kurar: dokular, malzemeler, modeller, seviye.
Editör Python'undan: import galata_level; galata_level.materials(); galata_level.meshes(klasör, [...]); galata_level.level()"""
import json
import math
import os
import unreal
import scan_kit as kit

HERE = os.path.dirname(os.path.abspath(__file__))
MESH = "/Game/Arena/Places/Sunset"
MAP = "/Game/Arena/Maps/Galata"
SUN, ELEV = 152., 8.5                                                                       # güneşin yönü ve yüksekliği (derece)
SKY = dict(sun_u=.6128, sun_elev=4.75)                                                      # fotoğraftaki güneş
AVERAGE = json.load(open(os.path.join(HERE, "..", "Art", "scan_colors.json")))              # taramaların ölçülmüş ortalama rengi

SWAP = {"GalataGround": {"rock_08": "sett_a", "rock_3": "sett_b", "rock_2": "sett_c"}, "GalataTower": {"rock_08": "tower_a", "rock_3": "tower_b", "rock_2": "tower_c"}}


def tuned(name, scan, color, warm=0., saturation=.45, **values):
    """Taramayı istenen ortalama renge getirir; warm, taşlar arası renk farkı."""
    r, g, b, _ = AVERAGE[scan]; grey = .3 * r + .59 * g + .11 * b
    base = [grey + (c - grey) * saturation for c in (r, g, b)]
    tint = [t / max(.004, c) for t, c in zip(color, base)]
    other = [tint[0] * (1 + warm), tint[1] * (1 + warm * .25), tint[2] * (1 - warm)]
    return kit.instance(name, kit.LIB.load_asset(kit.SCAN + "/M_Scan"), scan, Tint=tint, TintB=other, Saturation=saturation, MacroMid=g, **values)


def materials():
    plain = kit.LIB.load_asset(kit.SCAN + "/M_Plain")
    stone = dict(Tile=1, NormalPower=1.0, CavityPower=.7)
    tuned("sett_a", "rock_08", (.200, .190, .178), .10, .35, TintSpread=.34, MacroPower=.30, RoughScale=.85, RoughAdd=-.02, DirtPower=.8, MacroFlat=1, MacroScale=.0016, **stone)
    tuned("sett_b", "rock_3", (.140, .137, .136), .10, .30, TintSpread=.34, MacroPower=.30, RoughScale=.85, RoughAdd=-.02, DirtPower=.8, MacroFlat=1, MacroScale=.0016, **stone)
    tuned("sett_c", "rock_2", (.245, .225, .200), .12, .40, TintSpread=.34, MacroPower=.30, RoughScale=.85, RoughAdd=-.02, DirtPower=.8, MacroFlat=1, MacroScale=.0016, **stone)
    tuned("granite_slab", "rock_08", (.265, .250, .230), .06, .35, TintSpread=.18, MacroPower=.32, RoughScale=.85, DirtPower=.9, MacroFlat=1, MacroScale=.0013, Tile=1, NormalPower=.55, CavityPower=.5)
    tuned("joint_sand", "grey_plaster_03", (.120, .098, .078), 0, .5, TintSpread=.1, MacroPower=.4, RoughAdd=.25, MacroFlat=1, MacroScale=.004, Tile=2)
    tuned("tower_a", "rock_08", (.400, .345, .275), .12, .55, TintSpread=.38, MacroPower=.26, DirtPower=.75, MacroScale=.0009, **stone)
    tuned("tower_b", "rock_3", (.315, .275, .225), .14, .50, TintSpread=.38, MacroPower=.26, DirtPower=.75, MacroScale=.0009, **stone)
    tuned("tower_c", "rock_2", (.450, .395, .315), .12, .55, TintSpread=.34, MacroPower=.26, DirtPower=.75, MacroScale=.0009, **stone)
    tuned("mortar", "grey_plaster_03", (.400, .350, .285), 0, .5, TintSpread=.05, MacroPower=.3, RoughAdd=.1, Tile=1.6, DirtPower=1)
    tuned("trim_stone", "rock_08", (.480, .425, .345), .05, .45, TintSpread=.16, MacroPower=.28, DirtPower=.9, NormalPower=.5, CavityPower=.45, MacroScale=.0014)
    tuned("marble", "marble_01", (.600, .560, .490), .03, .45, TintSpread=.1, MacroPower=.2, RoughScale=.75, NormalPower=.6)
    tuned("lead", "grey_plaster_03", (.185, .195, .205), 0, .15, TintSpread=.25, MacroPower=.3, RoughScale=.62, MetalAdd=.35, NormalPower=.5)
    tuned("iron", "green_metal_rust", (.045, .042, .040), .1, .3, TintSpread=.15, MetalAdd=.4, RoughScale=.8)
    tuned("door_wood", "wood_table_worn", (.120, .062, .030), .08, .9, TintSpread=.3, MacroPower=.25)
    kit.instance("gold", plain, Color=(1., .70, .28), Metallic=1, Roughness=.24)
    kit.instance("brass", plain, Color=(.80, .55, .25), Metallic=1, Roughness=.32)
    kit.instance("void", plain, Color=(.006, .005, .004), Roughness=1, Specular=0)
    kit.instance("glass", plain, Color=(.012, .014, .018), Roughness=.05, Specular=1)
    kit.instance("glass_lit", plain, Color=(.02, .015, .01), Roughness=.08, Specular=1, Glow=(1., .52, .20), GlowPower=1.1)


SCANS = ("yellow_plaster", "red_plaster_weathered", "stone_tile_wall", "white_plaster_02", "blue_plaster_weathered", "plastered_wall_03", "damaged_plaster", "wood_peeling_paint_weathered", "weathered_peeling_timber", "caban", "rough_linen", "clay_roof_tiles_02", "rough_block_wall", "rusty_metal_04", "metal_plate_02", "oak_veneer_01")


def houses():
    """Bina malzemeleri."""
    plain = kit.LIB.load_asset(kit.SCAN + "/M_Plain"); cloth = kit.LIB.load_asset(kit.SCAN + "/M_ScanCloth"); skin = dict(TintSpread=.12, MacroPower=.30, MacroScale=.0021, DirtPower=1., NormalPower=1.1, Tile=1)
    for name, scan, color, much in (("wall_ochre", "yellow_plaster", (.52, .335, .125), .85), ("wall_rose", "red_plaster_weathered", (.42, .175, .105), .95), ("wall_stone", "stone_tile_wall", (.50, .44, .355), .6), ("wall_cream", "white_plaster_02", (.60, .53, .41), .8),
                                    ("wall_blue", "blue_plaster_weathered", (.235, .345, .345), .85), ("wall_grey", "plastered_wall_03", (.43, .385, .325), .8), ("wall_bare", "damaged_plaster", (.43, .335, .245), .9)):
        tuned(name, scan, color, .04, much, **skin)
    paint = dict(TintSpread=.25, MacroPower=.2, DirtPower=.8, Tile=1.2, RoughScale=.9)
    for name, color in (("shutter_green", (.065, .125, .085)), ("shutter_blue", (.085, .150, .185)), ("shutter_brown", (.150, .072, .036)), ("wood_brown", (.145, .070, .034)), ("wood_green", (.045, .095, .068))):
        tuned(name, "wood_peeling_paint_weathered", color, .1, .5, **paint)
    tuned("wood_white", "white_plaster_02", (.50, .455, .37), .03, .5, TintSpread=.10, MacroPower=.22, DirtPower=1., Tile=.8, NormalPower=.35, CavityPower=.4, RoughScale=.75); tuned("wood_panel", "oak_veneer_01", (.27, .140, .068), .12, .8, TintSpread=.25, MacroPower=.25, DirtPower=1., Tile=1.6, RoughScale=.9)
    tuned("roof_tile", "clay_roof_tiles_02", (.40, .150, .068), .22, .75, TintSpread=.42, MacroPower=.3, DirtPower=1., Tile=2.2, NormalPower=.5, CavityPower=.3); kit.both("roof_tile"); tuned("terracotta", "clay_roof_tiles_02", (.43, .175, .085), .1, .7, TintSpread=.25, Tile=2.6, NormalPower=.35, CavityPower=.2); tuned("brick", "rough_block_wall", (.32, .145, .085), .1, .4, TintSpread=.2, Tile=2)
    tuned("cable", "green_metal_rust", (.02, .02, .02), 0, .1, MetalScale=0)
    kit.instance("sign_gold", plain, Color=(.92, .66, .27), Metallic=.9, Roughness=.35); kit.instance("bulb", plain, Color=(1, .8, .5), Roughness=.3, Glow=(1., .55, .22), GlowPower=22)
    r, g, b, _ = AVERAGE["caban"]; weave = dict(Saturation=0., MacroMid=.13, MacroPower=.12, NormalPower=.6, CavityPower=.4, RoughAdd=.1)
    grey = .3 * r + .59 * g + .11 * b
    for name, color, tile in (("awning_red", (.36, .045, .032), 3), ("awning_cream", (.66, .58, .44), 3), ("awning_green", (.045, .16, .095), 3), ("awning_ochre", (.52, .29, .07), 3), ("awning_blue", (.06, .14, .23), 3)):
        kit.instance(name, cloth, "caban", Tint=[c / grey for c in color], TintB=[c / grey for c in color], Tile=tile, TintSpread=.05, DirtPower=.7, ThroughPower=.9, Through=(1., .82, .6), **weave)
    for name, color, other in (("leaf", (.075, .135, .030), (.145, .165, .035)), ("flower_red", (.55, .035, .03), (.62, .06, .05)), ("flower_pink", (.62, .13, .24), (.70, .30, .38))):
        kit.instance(name, cloth, "caban", Tint=[c / grey for c in color], TintB=[c / grey for c in other], Tile=4, TintSpread=.45, ThroughPower=1.3, Through=(1., 1., .55), **weave)
    kit.instance("window", kit.LIB.load_asset(kit.SCAN + "/M_Window"), LampPower=1)


def extras():
    """Uzak manzara, deniz, duman, martı."""
    cloth, r, g, b = kit.LIB.load_asset(kit.SCAN + "/M_ScanCloth"), *AVERAGE["caban"][:3]; grey = .3 * r + .59 * g + .11 * b
    tuned("hill", "grey_plaster_03", (.075, .078, .040), 0, .5, TintSpread=0, MacroPower=.4, RoughAdd=.2)
    kit.instance("cypress", cloth, "caban", Tint=[c / grey for c in (.022, .040, .014)], TintB=[c / grey for c in (.045, .066, .020)], Tile=4, Saturation=0, TintSpread=.5, MacroPower=.1, DirtPower=0, NormalPower=.4, CavityPower=.3, ThroughPower=.7, Through=(1., .95, .5))
    kit.instance("dry_leaf", cloth, "caban", Tint=[c / grey for c in (.26, .11, .025)], TintB=[c / grey for c in (.33, .21, .05)], Tile=1, Saturation=0, TintSpread=.45, MacroPower=.1, DirtPower=0, NormalPower=.3, CavityPower=.2, ThroughPower=.8, Through=(1., .8, .4))
    kit.instance("sea", kit.LIB.load_asset(kit.SCAN + "/M_Sea")); kit.instance("smoke", kit.LIB.load_asset(kit.SCAN + "/M_Smoke")); kit.instance("bird", kit.LIB.load_asset(kit.SCAN + "/M_Bird"))


def meshes(folder, names):
    return {name: kit.model(os.path.join(folder, name + ".glb"), MESH, name, True, SWAP.get(name)) for name in names}


def direction():
    a, e = math.radians(SUN), math.radians(ELEV)
    return unreal.Rotator(roll=0, pitch=-ELEV, yaw=SUN - 180.)


WIDTH = [8.6, 7.2, 6.4, 7.4, 7.6, 6.2, 8.4, 7.0, 6.6, 7.8, 6.6, 8.4, 8.2, 8.0, 8.4]                              # Art/galata_houses.py ile aynı sıra
CORE = ["GalataGround", "GalataSlabs", "GalataWalk", "GalataTower", "GalataTowerTrim", "GalataStreet", "GalataTown", "GalataTownFar", "GalataFar", "GalataSea", "GalataLights", "GalataLitter", "GalataBack"]
WIDE = ("GalataTown", "GalataTownFar", "GalataFar", "GalataSea", "GalataLights", "GalataLitter")
SHUT = (0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 14)


def facing():
    """Her binanın meydan çevresindeki açısı."""
    span = lambda w: 2 * math.degrees(math.atan(w / 2 / 20.6)); made = []
    for group, start in ((WIDTH[:4], 50.), (WIDTH[4:11], SUN + 19.)):
        for w in group:
            made.append(start + span(w) / 2); start += span(w)
    return made + [0.] * 4


def level():
    """Seviyeyi baştan kurar. Yerleşim, ışık ve sis ayarlarının tek kaynağı burasıdır."""
    editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if kit.LIB.does_asset_exist(MAP):
        editor.load_level(MAP)
        actors.destroy_actors([a for a in actors.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush)) or isinstance(a, unreal.Volume)])
    else:
        editor.new_level(MAP)

    def spawn(kind, label, at=(0, 0, 0), turn=None):
        made = actors.spawn_actor_from_class(kind, unreal.Vector(*at), turn or unreal.Rotator()); made.set_actor_label(label); return made

    def put(path, label, at=(0, 0, 0), yaw=0., scale=1., folder="Meydan", tag=None, shadow=True):
        made = spawn(unreal.StaticMeshActor, label, at, unreal.Rotator(roll=0, pitch=0, yaw=yaw)); part = made.static_mesh_component; part.set_static_mesh(kit.LIB.load_asset(path)); part.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        made.set_folder_path(folder); made.set_actor_scale3d(unreal.Vector(scale, scale, scale) if isinstance(scale, (int, float)) else unreal.Vector(*scale)); part.set_editor_property("cast_shadow", shadow)
        if tag:
            part.set_mobility(unreal.ComponentMobility.MOVABLE); made.set_editor_property("tags", [tag])
        return made

    ring = lambda r, a, z=0.: (r * 100 * math.cos(math.radians(a)), r * 100 * math.sin(math.radians(a)), z)
    for name in CORE + ["GalataHouse%02d" % k for k in range(11)]:
        part = put(MESH + "/" + name, name).static_mesh_component
        if name in WIDE:                                                                    # tek parça dev modeller dolaylı ışığı karartır
            part.set_editor_property("affect_distance_field_lighting", False); part.set_editor_property("affect_dynamic_indirect_lighting", False)
    for k in SHUT:
        put(MESH + "/GalataShutters%02d" % k, "GalataShutters%02d" % k, tag="Loose")
    angles = facing()
    for source, target, far in ((11, 29.3, 35.), (13, 43.0, 35.2), (12, -29.3, 35.), (14, -43.2, 35.3), (5, 8., 47.), (10, -8., 47.), (2, 20.5, 46.5), (8, -20.5, 46.5), (1, 57., 40.), (7, -57., 40.)):   # arka sokak
        put(MESH + "/GalataHouse%02d" % source, "Arka%02d" % source, ring(far - 20.6, target), target - angles[source], folder="Arka")
        if source in SHUT:
            put(MESH + "/GalataShutters%02d" % source, "ArkaPanjur%02d" % source, ring(far - 20.6, target), target - angles[source], folder="Arka")

    prop = lambda name, at, yaw=0., scale=1., label=None: put("/Game/Arena/Props/" + name, label or name, at, yaw, scale, "Esya")
    for k, a in enumerate((130.5, 173.5, 98., 62., 206., 240., 274., 306.)):                 # sokak lambaları; ilk ikisi manzarayı çerçeveler
        prop("street_lamp_01", ring(17.1, a), a + 90); glow = put("/Engine/BasicShapes/Sphere", "Ampul%d" % k, ring(17.1, a, 352.), 0, .13, "Esya", shadow=False); glow.static_mesh_component.set_material(0, kit.LIB.load_asset(kit.SCAN + "/MI_bulb"))
        light = spawn(unreal.PointLight, "Lamba%d" % k, ring(17.1, a, 335.)).light_component; light.set_mobility(unreal.ComponentMobility.MOVABLE)
        for key, value in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=5., attenuation_radius=750., light_color=unreal.Color(r=255, g=168, b=84), cast_shadows=False, source_radius=6.).items():
            light.set_editor_property(key, value)
    for a, r, yaw in ((58, 15.6, 20), (66.5, 16.2, 80), (75, 15.5, 140), (262, 15.7, 40), (270, 16.3, 100), (279, 15.6, 10)):   # kafe
        prop("outdoor_table_chair_set_01", ring(r, a), a + yaw)
    for a, r in ((62.4, 15.8), (71, 16.0), (266, 15.9), (275, 15.9)):
        put(MESH + "/GalataParasol", "Semsiye", ring(r, a), a * 3, 1., "Esya")
    for a, r, name in ((52.5, 15.2, "potted_plant_01"), (81, 15.3, "potted_plant_01"), (256.5, 15.3, "potted_plant_01"), (285, 15.2, "potted_plant_02"), (88, 18.6, "potted_plant_02"), (178, 18.7, "potted_plant_01"), (126.5, 18.8, "potted_plant_01"), (215, 18.7, "potted_plant_02"), (300, 18.8, "potted_plant_01"), (232, 19., "potted_plant_02")):
        lift = 10. if r > 17.7 else 0.; prop("planter_pot_clay", ring(r, a, lift), a, 2.6); prop(name, ring(r, a, lift + 30), a * 7, 1.)
    for a, r, name, yaw in ((85.5, 18.9, "wooden_crate_01", 12), (86.8, 18.95, "wooden_crate_01", 40), (104, 19., "wine_barrel_01", 0), (106.4, 19.1, "wine_barrel_01", 50), (191, 18.6, "standing_chalkboard_01", 100), (69, 17.0, "standing_chalkboard_01", 200), (236, 19., "wooden_crate_01", 70)):
        prop(name, ring(r, a, 10.), a + yaw)
    prop("wicker_basket_01", ring(18.9, 85.5, 44.), 30)
    for a, r, size in ((113, 15.9, 1.0), (196, 15.8, 1.12), (322, 16.6, .95)):               # ağaçlar
        prop("tree_small_02", ring(r, a), a * 5, size)
    ax, ay = math.cos(math.radians(SUN)), math.sin(math.radians(SUN))
    for x, y, z, size in json.load(open(os.path.join(HERE, "..", "Art", "galata_smoke.json"))):      # tüten bacalar; yerlerini galata_view.py yazar
        put(MESH + "/GalataSmoke", "Duman", (x * 100, y * 100, z * 100), SUN, size, "Hava", shadow=False)
    put(MESH + "/GalataGulls", "Martilar", (2350, 0, 5200), 0, 1., "Hava"); put(MESH + "/GalataGulls", "MartilarUzak", (120 * 100 * ax, 120 * 100 * ay, 1500), 40, (1.3, 1.3, 1.1), "Hava")

    dome = put("/Engine/BasicShapes/Sphere", "Gokyuzu", scale=9000, folder="Isik", tag="Sky", shadow=False); part = dome.static_mesh_component
    part.set_material(0, kit.LIB.load_asset(kit.SCAN + "/M_Sky")); part.set_editor_property("affect_distance_field_lighting", False)

    def apply(target, values):
        for key, value in values.items():
            try:
                target.set_editor_property(key, value)
            except Exception as e:
                unreal.log_warning("TURKARENA ayar %s: %s" % (key, str(e)[:120]))
    sun = spawn(unreal.DirectionalLight, "Gunes", (0, 0, 3000), direction()).light_component; sun.set_mobility(unreal.ComponentMobility.MOVABLE)
    apply(sun, dict(intensity=10., light_color=unreal.Color(r=255, g=147, b=68), light_source_angle=1., volumetric_scattering_intensity=1.5, atmosphere_sun_light=False, dynamic_shadow_distance_movable_light=30000., cast_volumetric_shadow=True))
    sky = spawn(unreal.SkyLight, "GokIsigi", (0, 0, 2000)).light_component; sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    apply(sky, dict(real_time_capture=True, intensity=5., lower_hemisphere_is_black=False, light_color=unreal.Color(r=207, g=233, b=255)))
    fog = spawn(unreal.ExponentialHeightFog, "Pus", (0, 0, -200)).component
    apply(fog, dict(fog_density=.0036, fog_height_falloff=.05, fog_inscattering_luminance=unreal.LinearColor(.16, .066, .042), directional_inscattering_exponent=9., directional_inscattering_start_distance=1500., directional_inscattering_luminance=unreal.LinearColor(.36, .102, .027), start_distance=300., fog_max_opacity=.74,
                    enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.72, volumetric_fog_albedo=unreal.Color(r=255, g=238, b=218), volumetric_fog_extinction_scale=1.6, volumetric_fog_distance=9000.))
    grade(spawn(unreal.PostProcessVolume, "Renk"))
    editor.save_current_level()

def grade(volume):
    volume.set_editor_property("unbound", True); s = volume.get_editor_property("settings")
    for key, value in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=.10, bloom_intensity=.75, vignette_intensity=.35, film_grain_intensity=.08, lens_flare_intensity=0.,
                           color_saturation=unreal.Vector4(1.07, 1.05, 1.05, 1.), color_contrast=unreal.Vector4(1.09, 1.09, 1.09, 1.), color_gain_shadows=unreal.Vector4(.93, 1., 1.06, 1.), color_gain_highlights=unreal.Vector4(1.05, .97, .94, 1.),
                           ambient_occlusion_intensity=.5, lumen_final_gather_quality=1., lumen_scene_lighting_quality=1.).items():
        try:
            s.set_editor_property("override_" + key, True); s.set_editor_property(key, value)
        except Exception as e:
            unreal.log_warning("TURKARENA renk %s: %s" % (key, e))
    volume.set_editor_property("settings", s)
