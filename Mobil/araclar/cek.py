"""Turk Arena Mobil - 3B karakterlerden yandan saga bakan sprite kareleri + Galata arka plani ceker.
Calistirma: dene.ps1 -Betik cek.py
Istege bagli ortam degiskenleri:
  KIM=0,1,2,3   (varsayilan: tum kahramanlar; tek kahraman icin orn. KIM=2)
  BG=1          (varsayilan: 1, arka plan cek; 0 ise atla)
  ANAHTAR=macenta  (veya yesil; varsayilan: macenta - kiyafetlerle cakismaz)
Cikti: Saved/Deneme/oyun_N.png ve Saved/Deneme/cekim.json"""
import json
import math
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

HEROES = {
    0: "keloglan",
    1: "hoca",
    2: "battal",
    3: "attila",
}

WANTED_HEROES = [
    int(k.strip())
    for k in os.environ.get("KIM", "0,1,2,3").split(",")
    if k.strip().isdigit() and int(k.strip()) in HEROES
]
CAPTURE_BG = os.environ.get("BG", "1").strip() != "0"
CHROMA_MODE = os.environ.get("ANAHTAR", "macenta").strip().lower()

# Unlit orta parlaklikta anahtar renk (ACES tonemapper'da beyaza patlamaz)
if CHROMA_MODE in ("yesil", "green"):
    CHROMA_LINEAR = (0.0, 0.72, 0.0, 1.0)
    CHROMA_NAME = "green"
else:
    CHROMA_LINEAR = (0.72, 0.0, 0.72, 1.0)
    CHROMA_NAME = "magenta"

# Kamera ayarlari: yandan tam boy + silah/atak payi
CAM_DIST = 430.0
CAM_HEIGHT = 102.0
CAM_TARGET_Z = 96.0

# Gorevdeki kesin kare sayilari
ANIM_COUNTS = {
    "idle": 6,
    "walk": 8,
    "light1": 5,
    "light2": 5,
    "light3": 5,
    "heavy": 7,
    "block": 1,
    "dodge": 5,
    "hit": 4,
    "s1": 6,
    "s2": 6,
    "special": 6,
    "fall": 6,
    "win": 6,
}

CEKIM_JSON = os.path.join(OUT, "cekim.json")


def alive(thing):
    try:
        return thing is not None and unreal.SystemLibrary.is_valid(thing)
    except Exception:
        return False


def clock():
    w, _ = world()
    return unreal.GameplayStatics.get_time_seconds(w) if w else 0.0


def after(seconds):
    """Oyun ici saatle bekler (slomo altinda da dogru sure)."""
    begin = clock()
    real_begin = time.time()
    max_real = max(4.0, seconds * 25.0 + 3.0)
    while clock() - begin < seconds and (time.time() - real_begin) < max_real:
        yield 0


def wait_shaders(max_wait=40.0):
    quiet, begin = 0, time.time()
    while quiet < 2 and time.time() - begin < max_wait:
        quiet = quiet + 1 if workers() == 0 else 0
        yield 0.7


def list_pngs():
    try:
        return set(f for f in os.listdir(OUT) if f.lower().endswith(".png"))
    except Exception:
        return set()


def parse_shot_num(name):
    m = re.search(r"(\d+)", name)
    return int(m.group(1)) if m else -1


def get_fighters(where):
    men = [
        a
        for a in unreal.ObjectIterator(unreal.ArenaFighter)
        if a.get_world() == where
        and alive(a)
        and any(
            c.get_name() == "Weapon"
            for c in a.get_components_by_class(unreal.StaticMeshComponent)
        )
    ]
    if len(men) < 2:
        men = [
            a
            for a in unreal.ObjectIterator(unreal.ArenaFighter)
            if a.get_world() == where and alive(a)
        ]
    if len(men) < 2:
        return None, None
    pc0 = unreal.GameplayStatics.get_player_controller(where, 0)
    pawn0 = pc0.get_controlled_pawn() if pc0 else None
    if pawn0 and pawn0 in men:
        hero = pawn0
        opp = [m for m in men if m != pawn0][0]
    else:
        hero, opp = men[0], men[1]
    return hero, opp


def collect_attached(actor):
    keep = set()
    stack = [actor]
    while stack:
        cur = stack.pop()
        if cur is None or cur in keep:
            continue
        keep.add(cur)
        try:
            for child in cur.get_attached_actors():
                if child and child not in keep:
                    stack.append(child)
        except Exception:
            pass
    return keep


def set_hud_visible(where, visible):
    run("ShowHUD %d" % (1 if visible else 0))
    vis = (
        unreal.SlateVisibility.SELF_HIT_TEST_INVISIBLE
        if visible
        else unreal.SlateVisibility.COLLAPSED
    )
    try:
        for wdg in unreal.ObjectIterator(unreal.UserWidget):
            try:
                if wdg.get_world() == where and alive(wdg):
                    wdg.set_visibility(vis)
            except Exception:
                pass
    except Exception:
        pass


def disable_post_effects():
    """Anahtar renkte tasima/parlama/bulaniklik yapabilecek efektleri kapatir."""
    cmds = [
        "r.MotionBlurQuality 0",
        "r.BloomQuality 0",
        "r.DepthOfFieldQuality 0",
        "r.LensFlareQuality 0",
        "r.SceneColorFringeQuality 0",
        "r.AmbientOcclusionLevels 0",
        "r.ContactShadows 0",
        "r.ScreenSpaceReflection.Quality 0",
        "r.Lumen.DiffuseIndirect.Allow 0",
        "r.Tonemapper.GrainQuantization 0",
    ]
    for c in cmds:
        run(c)


def is_keep_actor(actor, keep_set):
    if actor in keep_set:
        return True
    # Isiklar, kameralar ve oyun yonetimi kalsin; sis/gokyuzu/dekor gizlensin
    keep_types = (
        unreal.Light,
        unreal.SkyLight,
        unreal.PostProcessVolume,
        unreal.CameraActor,
        unreal.PlayerCameraManager,
        unreal.Controller,
        unreal.GameModeBase,
        unreal.GameStateBase,
        unreal.WorldSettings,
        unreal.HUD,
    )
    for cls in keep_types:
        try:
            if isinstance(actor, cls):
                return True
        except Exception:
            pass
    return False


def hide_scene_except_hero(where, hero, backdrop=None):
    keep = collect_attached(hero)
    if backdrop is not None:
        keep.add(backdrop)
    try:
        all_actors = unreal.GameplayStatics.get_all_actors_of_class(where, unreal.Actor)
    except Exception:
        all_actors = []
    hidden_count = 0
    for a in all_actors:
        if not alive(a):
            continue
        if is_keep_actor(a, keep):
            continue
        try:
            a.set_actor_hidden_in_game(True)
            hidden_count += 1
        except Exception:
            pass
    # Rakip ve ekli parcalari kesin gizli
    return hidden_count


def hide_actor_tree(actor, hidden):
    for a in collect_attached(actor):
        try:
            a.set_actor_hidden_in_game(hidden)
        except Exception:
            pass


def hide_decals(where):
    try:
        for d in unreal.ObjectIterator(unreal.DecalComponent):
            if d.get_world() == where:
                try:
                    d.set_visibility(False, True)
                except Exception:
                    pass
    except Exception:
        pass


def load_ue_object(path):
    obj = None
    try:
        obj = unreal.load_object(None, path)
    except Exception:
        obj = None
    if obj is None:
        try:
            obj = unreal.EditorAssetLibrary.load_asset(path)
        except Exception:
            obj = None
    return obj


def find_unlit_material():
    candidates = [
        "/Engine/EngineDebugMaterials/DebugMeshMaterial.DebugMeshMaterial",
        "/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial",
        "/Engine/ArtTools/RenderToTexture/Materials/Debug/M_Emissive_Color.M_Emissive_Color",
        "/Engine/EngineMaterials/Widget3DPassThrough.Widget3DPassThrough",
        "/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial",
    ]
    for path in candidates:
        mat = load_ue_object(path)
        if mat is not None:
            note("LEVHA MAT", path)
            return mat
    # Yuklu unlit malzeme tara
    try:
        for m in unreal.ObjectIterator(unreal.Material):
            try:
                if (
                    m.get_editor_property("shading_model")
                    == unreal.MaterialShadingModel.MSM_UNLIT
                    and m.get_editor_property("material_domain")
                    == unreal.MaterialDomain.MD_SURFACE
                ):
                    note("LEVHA MAT TARAMA", m.get_path_name())
                    return m
            except Exception:
                pass
    except Exception:
        pass
    return None


def spawn_backdrop(where, hero):
    """Kahramanin arkasina konacak isiksiz duz renkli buyuk levha olusturur."""
    cube = load_ue_object("/Engine/BasicShapes/Cube.Cube")
    if cube is None:
        cube = load_ue_object("/Engine/BasicShapes/Plane.Plane")
    mat = find_unlit_material()

    actor = None
    xform = unreal.Transform(
        unreal.Vector(0.0, 0.0, -5000.0),
        unreal.Rotator(0.0, 0.0, 0.0),
        unreal.Vector(0.05, 65.0, 65.0),
    )

    # 1) -game kipinde en guvenilir spawn yontemi
    try:
        actor = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(
            where, unreal.StaticMeshActor, xform
        )
        if actor is not None:
            unreal.GameplayStatics.finish_spawning_actor(actor, xform)
    except Exception as e:
        note("SPAWN1 HATA", e)
        actor = None

    # 2) Yedek: EditorLevelLibrary
    if actor is None:
        try:
            actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, -5000.0)
            )
        except Exception as e:
            note("SPAWN2 HATA", e)
            actor = None

    # 3) Yedek: sahnedeki gizli bir StaticMeshActor'u donustur
    if actor is None:
        keep = collect_attached(hero)
        for a in unreal.GameplayStatics.get_all_actors_of_class(
            where, unreal.StaticMeshActor
        ):
            if a not in keep and alive(a):
                actor = a
                note("LEVHA YEDEK AKTOR", a.get_name())
                break

    if actor is None:
        note("UYARI: Levha olusturulamadi!")
        return None

    actor.set_actor_hidden_in_game(False)
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    if comp is not None:
        try:
            comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        except Exception:
            pass
        if cube is not None:
            try:
                comp.set_static_mesh(cube)
            except Exception:
                pass
        try:
            comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        except Exception:
            pass
        for prop, val in (
            ("cast_shadow", False),
            ("affect_dynamic_indirect_lighting", False),
            ("affect_distance_field_lighting", False),
            ("receives_decals", False),
        ):
            try:
                comp.set_editor_property(prop, val)
            except Exception:
                pass
        if mat is not None:
            try:
                mid = comp.create_dynamic_material_instance(0, mat)
                if mid is not None:
                    color = unreal.LinearColor(*CHROMA_LINEAR)
                    for pname in (
                        "Color",
                        "EmissiveColor",
                        "BaseColor",
                        "TintColorAndOpacity",
                        "Tint",
                        "LinearColor",
                    ):
                        try:
                            mid.set_vector_parameter_value(pname, color)
                        except Exception:
                            pass
                    comp.set_material(0, mid)
            except Exception as e:
                note("LEVHA MID HATA", e)
        try:
            comp.set_world_scale3d(unreal.Vector(0.05, 65.0, 65.0))
        except Exception:
            pass

    return actor


def get_camera_info(where):
    pc = unreal.GameplayStatics.get_player_controller(where, 0)
    if pc is None:
        return None, None, 90.0, (1280, 720)
    pcm = pc.player_camera_manager
    cam_loc = pcm.get_camera_location() if pcm else unreal.Vector(0, 0, 100)
    cam_rot = pcm.get_camera_rotation() if pcm else unreal.Rotator(0, 0, 0)
    fov = 90.0
    try:
        fov = float(pcm.get_fov_angle()) if pcm else 90.0
    except Exception:
        fov = 90.0
    vw, vh = 1280, 720
    try:
        sz = pc.get_viewport_size()
        if sz and sz[0] > 0 and sz[1] > 0:
            vw, vh = int(sz[0]), int(sz[1])
    except Exception:
        pass
    return cam_loc, cam_rot, fov, (vw, vh)


def align_backdrop(where, hero, backdrop):
    """Levhayi kameraya dik olarak dovuscunun 340 cm arkasina yerlestirir."""
    if backdrop is None or not alive(backdrop):
        return
    cam_loc, cam_rot, _, _ = get_camera_info(where)
    if cam_loc is None:
        return
    fwd = cam_rot.get_forward_vector()
    hloc = hero.get_actor_location()
    diff = hloc - cam_loc
    dist = diff.x * fwd.x + diff.y * fwd.y + diff.z * fwd.z
    if dist < 100.0:
        dist = CAM_DIST
    bg_loc = cam_loc + fwd * (dist + 340.0)
    bg_rot = unreal.MathLibrary.make_rot_from_x(unreal.Vector(-fwd.x, -fwd.y, -fwd.z))
    backdrop.set_actor_location_and_rotation(bg_loc, bg_rot, False, False)
    backdrop.set_actor_hidden_in_game(False)


def get_foot_world(hero):
    loc = hero.get_actor_location()
    half_h = 88.0
    try:
        cap = hero.get_component_by_class(unreal.CapsuleComponent)
        if cap is not None:
            half_h = float(cap.get_scaled_capsule_half_height())
    except Exception:
        pass
    ground_z = loc.z - half_h
    # Mesh root soketi varsa zemin Z'sini dogrula
    try:
        mesh = hero.get_component_by_class(unreal.SkeletalMeshComponent)
        if mesh is not None and mesh.does_socket_exist("root"):
            rloc = mesh.get_socket_location("root")
            if abs(rloc.z - ground_z) < 25.0:
                ground_z = rloc.z
    except Exception:
        pass
    return unreal.Vector(loc.x, loc.y, ground_z)


def project_point(where, world_loc):
    """Dunya noktasini ekran pikseline (px, py) ve normalize (u, v)'ye cevirir."""
    pc = unreal.GameplayStatics.get_player_controller(where, 0)
    cam_loc, cam_rot, fov, (vw, vh) = get_camera_info(where)

    if pc is not None:
        try:
            sp = pc.project_world_location_to_screen(world_loc, False)
            if sp is not None:
                px, py = float(sp.x), float(sp.y)
                if math.isfinite(px) and math.isfinite(py):
                    return [round(px, 2), round(py, 2)], [
                        round(px / float(vw), 6),
                        round(py / float(vh), 6),
                    ], [vw, vh]
        except Exception:
            pass
        try:
            sp = unreal.GameplayStatics.project_world_to_screen(pc, world_loc, False)
            if sp is not None:
                px, py = float(sp.x), float(sp.y)
                if math.isfinite(px) and math.isfinite(py):
                    return [round(px, 2), round(py, 2)], [
                        round(px / float(vw), 6),
                        round(py / float(vh), 6),
                    ], [vw, vh]
        except Exception:
            pass

    # Yedek: kamera matrisi ile tam izdusum
    fwd = cam_rot.get_forward_vector()
    right = cam_rot.get_right_vector()
    up = cam_rot.get_up_vector()
    d = world_loc - cam_loc
    cx = max(1.0, d.x * fwd.x + d.y * fwd.y + d.z * fwd.z)
    cy = d.x * right.x + d.y * right.y + d.z * right.z
    cz = d.x * up.x + d.y * up.y + d.z * up.z
    half_w = math.tan(math.radians(fov * 0.5))
    half_h = half_w * (float(vh) / float(vw))
    u = 0.5 + 0.5 * ((cy / cx) / half_w)
    v = 0.5 - 0.5 * ((cz / cx) / half_h)
    return [round(u * vw, 2), round(v * vh, 2)], [round(u, 6), round(v, 6)], [vw, vh]


def set_side_camera_facing_right(where, hero):
    """Kahramani ekranda SAGA (+X) bakacak sekilde yandan kameraya alir."""
    angle = -90
    run("TA.Dene bak 0 %d %d %d %d" % (angle, int(CAM_DIST), int(CAM_HEIGHT), int(CAM_TARGET_Z)))
    yield 0.25
    _, cam_rot, _, _ = get_camera_info(where)
    if cam_rot is not None:
        cam_right = cam_rot.get_right_vector()
        hero_fwd = hero.get_actor_forward_vector()
        dot = cam_right.x * hero_fwd.x + cam_right.y * hero_fwd.y
        note("KAMERA YON", "aci=%d dot=%.3f" % (angle, dot))
        if dot < 0.0:
            angle = 90
            run(
                "TA.Dene bak 0 %d %d %d %d"
                % (angle, int(CAM_DIST), int(CAM_HEIGHT), int(CAM_TARGET_Z))
            )
            yield 0.25
            _, cam_rot2, _, _ = get_camera_info(where)
            if cam_rot2 is not None:
                cr2 = cam_rot2.get_right_vector()
                dot2 = cr2.x * hero_fwd.x + cr2.y * hero_fwd.y
                note("KAMERA YON DUZELTILDI", "aci=%d dot=%.3f" % (angle, dot2))
    return angle


def light_from_front(where):
    """Gunesi kameranin sag ust omzuna alir; oyundaki yeri arkadadir ve dovuscuyu karanlikta birakir."""
    _, rot, _, _ = get_camera_info(where)
    if rot is None:
        return
    f, r, u = rot.get_forward_vector(), rot.get_right_vector(), rot.get_up_vector()
    way = f * 0.72 - r * 0.42 - u * 0.48
    for sun in unreal.GameplayStatics.get_all_actors_of_class(where, unreal.DirectionalLight):
        sun.set_actor_rotation(unreal.MathLibrary.make_rot_from_x(way), False)


def far_camera(where, hero, dist):
    """Yakinlasan anlarda (dusus, zafer) kare tasmasin diye kamerayi geri alir."""
    global CAM_DIST
    CAM_DIST = dist
    yield from set_side_camera_facing_right(where, hero)
    light_from_front(where)


def position_opponent(hero, opp, dist_cm=460.0, enable_collision=False):
    """Rakibi kahramanin onunde (gizli) konumlandirir; solo hamlelerde carpisma kapali."""
    if opp is None or not alive(opp):
        return
    hloc = hero.get_actor_location()
    hfwd = hero.get_actor_forward_vector()
    # Yatay ileri vektor
    fl = math.hypot(hfwd.x, hfwd.y)
    fx, fy = (hfwd.x / fl, hfwd.y / fl) if fl > 1e-4 else (1.0, 0.0)
    target = unreal.Vector(hloc.x + fx * dist_cm, hloc.y + fy * dist_cm, hloc.z)
    face_back = unreal.MathLibrary.find_look_at_rotation(target, hloc)
    face_back.pitch = 0.0
    face_back.roll = 0.0
    try:
        opp.set_actor_enable_collision(enable_collision)
    except Exception:
        pass
    opp.set_actor_location_and_rotation(target, face_back, False, False)
    hide_actor_tree(opp, True)


class CaptureState:
    def __init__(self):
        self.shot_counter = 0
        self.data = {
            "chroma": CHROMA_NAME,
            "bg": None,
            "frames": [],
        }

    def save_json(self):
        try:
            with open(CEKIM_JSON, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            note("JSON YAZMA HATA", e)

    def take_shot(self, where, hero, opp, backdrop, hero_name, anim_name, frame_idx):
        if hero is not None:
            if opp is not None:
                hide_actor_tree(opp, True)
            hide_decals(where)
            align_backdrop(where, hero, backdrop)
            foot_w = get_foot_world(hero)
            head_w = unreal.Vector(foot_w.x, foot_w.y, foot_w.z + 180.0)
            foot_px, foot_uv, vp = project_point(where, foot_w)
            head_px, head_uv, _ = project_point(where, head_w)
        else:
            foot_px, foot_uv, head_px, head_uv = None, None, None, None
            _, _, _, vp_t = get_camera_info(where)
            vp = list(vp_t)

        before = list_pngs()
        shot_idx = self.shot_counter
        self.shot_counter += 1
        note("CEK", "%s/%s#%d (shot=%d)" % (hero_name or "bg", anim_name, frame_idx, shot_idx))
        run("Shot")

        # Shot diske yazilana kadar kisa bekleme (en cok 0.45 sn gercek zaman)
        found_file = None
        t0 = time.time()
        yield 0.08
        while time.time() - t0 < 0.45:
            diff = list_pngs() - before
            if diff:
                found_file = sorted(diff, key=parse_shot_num)[-1]
                break
            yield 0.04

        fname = found_file if found_file else ("oyun_%d.png" % shot_idx)
        if hero_name is None:
            self.data["bg"] = {
                "file": fname,
                "shot_index": shot_idx,
                "viewport": vp,
            }
        else:
            self.data["frames"].append(
                {
                    "hero": hero_name,
                    "anim": anim_name,
                    "frame": frame_idx,
                    "file": fname,
                    "shot_index": shot_idx,
                    "foot_px": foot_px,
                    "foot_uv": foot_uv,
                    "head_px": head_px,
                    "head_uv": head_uv,
                    "viewport": vp,
                }
            )


def start_match(hero_id, opp_id):
    """Menuden belirtilen kahraman ve rakiple yandan (iki 1) maca girer."""
    run("r.MotionBlurQuality 0")
    run("TA.Dene kahraman %d" % hero_id)
    yield 0.4
    run("TA.Dene rakip %d" % opp_id)
    yield 0.5
    run("TA.Dene iki 1")
    yield 0.4
    yield from tap("Enter")
    yield 1.6
    yield from tap("Enter")
    yield 2.6


def reload_level_clean(old_hero):
    """Haritayi yeniden yukleyip menuye temiz doner."""
    where, _ = world()
    map_name = where.get_name() if where else ""
    run("slomo 1")
    run("TA.Dene bak -1")
    run("RestartLevel")
    t0 = time.time()
    while time.time() - t0 < 4.0:
        if old_hero is None or not alive(old_hero):
            break
        yield 0.2
    if old_hero is not None and alive(old_hero) and map_name:
        note("RestartLevel gecikti, open_level deneniyor:", map_name)
        try:
            unreal.GameplayStatics.open_level(where, map_name)
        except Exception:
            run("open %s" % map_name)
        yield 2.5
    while world()[0] is None:
        yield 0.3
    yield 2.5


def capture_timed_sequence(cap, where, hero, opp, backdrop, hero_name, anim_name, times, cmd=None, slomo_rate=0.2):
    """Verilen oyun-zamani anlarinda kare ceker."""
    run("slomo %.2f" % slomo_rate)
    yield 0.05
    begin = clock()
    if cmd:
        run(cmd)
    for idx, t_target in enumerate(times):
        real_guard = time.time()
        while clock() - begin < t_target and (time.time() - real_guard) < 12.0:
            yield 0
        yield from cap.take_shot(where, hero, opp, backdrop, hero_name, anim_name, idx)
    run("slomo 1")


def capture_hit_sequence(cap, where, hero, opp, backdrop, hero_name, anim_name, offsets, opp_cmd, slomo_rate=0.2):
    """Rakibin vurus anini (animasyon donmasi / zamanlayici) yakalayip kareleri ceker."""
    run("slomo %.2f" % slomo_rate)
    yield 0.05
    skins = [
        c
        for c in unreal.ObjectIterator(unreal.SkeletalMeshComponent)
        if c.get_world() == where and c.get_skeletal_mesh_asset()
    ]
    begin = clock()
    run(opp_cmd)
    # Vurus anini bekle (hitstop veya en gec 0.28 sn Light / 0.52 sn Heavy)
    fallback_hit = 0.50 if "Heavy" in opp_cmd else 0.24
    real_guard = time.time()
    while (clock() - begin < fallback_hit) and (time.time() - real_guard < 8.0):
        if any(c.get_editor_property("global_anim_rate_scale") < 0.5 for c in skins):
            break
        yield 0
    hit_t = clock()
    note("VURUS ANI", anim_name, "%.3f sn" % (hit_t - begin))
    for idx, dt_off in enumerate(offsets):
        guard2 = time.time()
        while (clock() - hit_t < dt_off) and (time.time() - guard2 < 10.0):
            yield 0
        yield from cap.take_shot(where, hero, opp, backdrop, hero_name, anim_name, idx)
    run("slomo 1")


def setup_chroma_stage(where, hero, opp):
    disable_post_effects()
    set_hud_visible(where, False)
    run("TA.Dene kukla 1")
    yield 0.2
    backdrop = spawn_backdrop(where, hero)
    hide_scene_except_hero(where, hero, backdrop)
    hide_actor_tree(opp, True)
    position_opponent(hero, opp, dist_cm=460.0, enable_collision=False)
    yield from set_side_camera_facing_right(where, hero)
    light_from_front(where)
    align_backdrop(where, hero, backdrop)
    yield 0.35
    return backdrop


def capture_fall(cap, where, hero, opp, backdrop, opp_name):
    """Yere dusen hep rakiptir (TA.Dene can yalniz onu etkiler): kamera ona doner, vuran gizlenir."""
    global CAM_DIST
    CAM_DIST = 560.0
    try:
        opp.set_actor_enable_collision(True)
    except Exception:
        pass

    def close():  # yer oyunun kuralindan gelir, aktoru tasimak yetmez: yuruyerek yaklasir
        run("TA.Dene yuru 0 0 100")
        begin = time.time()
        while (hero.get_actor_location() - opp.get_actor_location()).length() > 170 and time.time() - begin < 5:
            yield 0
        run("TA.Dene yuru 0 0 0")
        yield 0.4

    yield from close()
    hide_actor_tree(opp, False)
    hide_actor_tree(hero, True)
    for angle in (-90, 90):
        run("TA.Dene bak 1 %d %d %d %d" % (angle, int(CAM_DIST), int(CAM_HEIGHT), int(CAM_TARGET_Z)))
        yield 0.3
        right, way = get_camera_info(where)[1].get_right_vector(), opp.get_actor_forward_vector()
        if right.x * way.x + right.y * way.y > 0:
            break
    light_from_front(where)
    yield from capture_hit_sequence(
        cap, where, opp, hero, backdrop, opp_name, "hit",
        [0.03, 0.10, 0.19, 0.30],
        opp_cmd="TA.Dene hamle 0 Light", slomo_rate=0.2,
    )
    yield 0.9
    yield from close()
    run("TA.Dene can 3")
    yield 0.25
    yield from capture_hit_sequence(
        cap, where, opp, hero, backdrop, opp_name, "fall",
        [0.20, 0.55, 0.75, 0.95, 1.20, 1.60],
        opp_cmd="TA.Dene hamle 0 Heavy", slomo_rate=0.2,
    )
    cap.save_json()


def capture_hero(cap, hero_id):
    hero_name = HEROES[hero_id]
    opp_id = (hero_id + 1) % 4
    note("=== KAHRAMAN BASLIYOR:", hero_id, hero_name, "===")

    yield from start_match(hero_id, opp_id)
    where, _ = world()
    hero, opp = get_fighters(where)
    if hero is None or opp is None:
        note("HATA: Dovusculer bulunamadi!", hero_name)
        return None

    backdrop = yield from setup_chroma_stage(where, hero, opp)

    if os.environ.get("YALNIZ") == "fall":
        yield from capture_fall(cap, where, hero, opp, backdrop, HEROES[opp_id])
        return hero
    # 1) idle (6)
    run("TA.Dene yuru 0 0 0")
    yield from capture_timed_sequence(
        cap, where, hero, opp, backdrop, hero_name, "idle",
        [0.05, 0.22, 0.40, 0.58, 0.76, 0.94],
        cmd=None, slomo_rate=0.25,
    )
    cap.save_json()

    # 2) walk (8)
    run("slomo 0.22")
    run("TA.Dene yuru 0 0 100")
    yield from after(0.24)
    begin = clock()
    for idx in range(ANIM_COUNTS["walk"]):
        t_target = idx * 0.10
        guard = time.time()
        while clock() - begin < t_target and (time.time() - guard) < 8.0:
            yield 0
        yield from cap.take_shot(where, hero, opp, backdrop, hero_name, "walk", idx)
    run("TA.Dene yuru 0 0 0")
    run("slomo 1")
    yield 0.55
    cap.save_json()

    # 3) light1, light2, light3 (5'er; klip.py'deki 0.40 sn kombo ritmi)
    run("slomo 0.2")
    yield 0.05
    for combo_idx, aname in enumerate(("light1", "light2", "light3")):
        t_cmd = clock()
        run("TA.Dene hamle 0 Light")
        offsets = (
            [0.05, 0.13, 0.21, 0.29, 0.37]
            if combo_idx < 2
            else [0.06, 0.15, 0.25, 0.35, 0.46]
        )
        for f_idx, off in enumerate(offsets):
            guard = time.time()
            while clock() - t_cmd < off and (time.time() - guard) < 8.0:
                yield 0
            yield from cap.take_shot(where, hero, opp, backdrop, hero_name, aname, f_idx)
        # Sonraki kombo vurusuna kadar 0.40 sn tamamla
        if combo_idx < 2:
            guard = time.time()
            while clock() - t_cmd < 0.40 and (time.time() - guard) < 5.0:
                yield 0
    run("slomo 1")
    yield 0.85
    cap.save_json()

    # 4) heavy (7)
    yield from capture_timed_sequence(
        cap, where, hero, opp, backdrop, hero_name, "heavy",
        [0.08, 0.20, 0.34, 0.47, 0.58, 0.72, 0.86],
        cmd="TA.Dene hamle 0 Heavy", slomo_rate=0.2,
    )
    yield 0.85
    cap.save_json()

    # 5) block (1)
    run("slomo 0.25")
    run("Input.+key LeftControl")
    yield from after(0.20)
    yield from cap.take_shot(where, hero, opp, backdrop, hero_name, "block", 0)
    run("Input.-key LeftControl")
    run("slomo 1")
    yield 0.55
    cap.save_json()

    # 6) dodge (5)
    yield from capture_timed_sequence(
        cap, where, hero, opp, backdrop, hero_name, "dodge",
        [0.05, 0.13, 0.22, 0.32, 0.43],
        cmd="TA.Dene hamle 0 Dodge", slomo_rate=0.2,
    )
    yield 0.75
    cap.save_json()

    # 7) s1 (6)
    run("TA.Dene guc")
    yield 0.2
    yield from capture_timed_sequence(
        cap, where, hero, opp, backdrop, hero_name, "s1",
        [0.08, 0.20, 0.34, 0.48, 0.64, 0.80],
        cmd="TA.Dene hamle 0 S1", slomo_rate=0.2,
    )
    yield 1.0
    cap.save_json()

    # 8) s2 (6)
    run("TA.Dene guc")
    yield 0.2
    yield from capture_timed_sequence(
        cap, where, hero, opp, backdrop, hero_name, "s2",
        [0.08, 0.20, 0.34, 0.48, 0.64, 0.80],
        cmd="TA.Dene hamle 0 S2", slomo_rate=0.2,
    )
    yield 1.0
    cap.save_json()

    # 9) special (6)
    run("TA.Dene guc")
    yield 0.2
    yield from capture_timed_sequence(
        cap, where, hero, opp, backdrop, hero_name, "special",
        [0.10, 0.24, 0.40, 0.58, 0.76, 0.96],
        cmd="TA.Dene hamle 0 Special", slomo_rate=0.2,
    )
    yield 1.2
    cap.save_json()

    # 10) hit (4) - Gizli rakip yaklasip kahramana hafif vurur
    position_opponent(hero, opp, dist_cm=155.0, enable_collision=True)
    yield 0.2
    yield from capture_hit_sequence(
        cap, where, hero, opp, backdrop, hero_name, "hit",
        [0.03, 0.10, 0.19, 0.30],
        opp_cmd="TA.Dene hamle 1 Light", slomo_rate=0.2,
    )
    yield 0.8
    cap.save_json()

    yield from capture_fall(cap, where, hero, opp, backdrop, HEROES[opp_id])
    return hero


def capture_background(cap):
    note("=== ARKA PLAN (BG) CEKILIYOR ===")
    yield from start_match(0, 1)
    where, _ = world()
    hero, opp = get_fighters(where)
    run("r.MotionBlurQuality 0")
    run("TA.Dene kukla 1")
    set_hud_visible(where, False)
    if hero is not None:
        hide_actor_tree(hero, True)
    if opp is not None:
        hide_actor_tree(opp, True)
    yield 0.6
    yield from cap.take_shot(where, None, None, None, None, "bg", 0)
    cap.save_json()
    return hero


def scenario():
    while world()[0] is None:
        yield 0.5
    yield 5.0
    yield from wait_shaders(40.0)

    cap = CaptureState()
    last_hero = None

    if CAPTURE_BG:
        last_hero = yield from capture_background(cap)
        if WANTED_HEROES:
            yield from reload_level_clean(last_hero)

    for i, hero_id in enumerate(WANTED_HEROES):
        last_hero = yield from capture_hero(cap, hero_id)
        if i + 1 < len(WANTED_HEROES):
            yield from reload_level_clean(last_hero)

    cap.save_json()
    note("TAMAMLANDI", "toplam kare:", len(cap.data["frames"]), "bg:", cap.data["bg"] is not None)


start(scenario, limit=1200.0)
