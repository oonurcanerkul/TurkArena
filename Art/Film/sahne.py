"""Çekim setinin araçları: dekor, ışık, oyuncu, mercek. sahneler.py bunları kullanır, cekim.py kare kare yürütür. Unreal -game içinde çalışır.
Ölçü santimetre, X ileri, Y sağ, Z yukarı. Dövüşçü yaw=0 iken +X'e bakar; solu -Y."""
import json
import math
import os
import random
import unreal

ROOT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Fragman").replace("\\", "/")
HOME = "/Game/Fragman"
V, R = unreal.Vector, lambda pitch=0., yaw=0., roll=0.: unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
ease = lambda x: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., x)))
mix = lambda a, b, k: tuple(p + (q - p) * k for p, q in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * k
load = unreal.load_asset
TORN = {f[:-7] for f in os.listdir(os.path.join(ROOT, "..", "..", "Content", "Fragman", "Kumas")) if f.startswith("MI_")}


def put(target, **values):
    for key, value in values.items():
        try: target.set_editor_property(key, value)
        except Exception as e: Stage.note("AYAR %s.%s: %s" % (type(target).__name__, key, str(e)[:90]))
    return target


def kelvin(r, g, b): return unreal.Color(r=int(r), g=int(g), b=int(b))


GAIN = 10.                                                                                 # bütün setin ışığı bu kadar yükselir, pozlama aynı oranda kısılır: benzetim alevleri patlamaz, turuncu kalır


class Lamp:
    def __init__(self, part): self.part = part
    def set_intensity(self, power): self.part.set_intensity(power * GAIN)
    def get_owner(self): return self.part.get_owner()
    def move(self, at, target): self.get_owner().set_actor_location_and_rotation(V(*at), unreal.MathLibrary.find_look_at_rotation(V(*at), V(*target)), False, True)


class Stage:
    note = staticmethod(print)

    def __init__(self, world, mode):
        self.world, self.mode, self.lens, self.cast, self.faces, self.clips, self.t, self.lights = world, mode, mode.get_editor_property("lens"), {}, {}, {}, 0., []; self.eye = self.lens.camera_component; self.shake = 0.; self.rng = random.Random(4); self.temp = None

    def run(self, command): unreal.SystemLibrary.execute_console_command(self.world, command)

    # ---------- dekor
    def add(self, kind, at=(0, 0, 0), turn=None, scale=1.):
        one = self.mode.add(kind, unreal.Transform(location=V(*at), rotation=turn or R(), scale=V(scale, scale, scale) if isinstance(scale, (int, float)) else V(*scale))); one.root_component.set_mobility(unreal.ComponentMobility.MOVABLE) if one.root_component else None; one.set_actor_rotation(turn or R(), True); (self.temp is not None) and self.temp.append(one); return one                 # ışıkların kendi eğimi vardır, açı yeniden verilir

    def mesh(self, path, at=(0, 0, 0), yaw=0., scale=1., skin=None, shadow=True, turn=None):
        """path: tam yol ya da /Game/Fragman/Dunya içindeki ad."""
        shape = load(path if path.startswith("/") else HOME + "/Dunya/" + path)
        if not shape: Stage.note("MODEL YOK", path); return None
        one = self.add(unreal.StaticMeshActor, at, turn or R(yaw=yaw), scale); part = one.static_mesh_component; part.set_mobility(unreal.ComponentMobility.MOVABLE); part.set_static_mesh(shape); part.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); part.set_cast_shadow(shadow)
        if skin:
            for i in range(part.get_num_materials()): part.set_material(i, load(skin) if isinstance(skin, str) else skin)
        return one

    def clean(self):
        """Önceki çekimin geçici eşyası kalkar; bundan sonra eklenenler bir sonraki çekimde silinir."""
        gone = self.temp or []; self.temp = []; self.lights = [l for l in self.lights if l[0].get_owner() not in gone]; self.aim = None
        for one in gone: one.destroy_component(one) if isinstance(one, unreal.ActorComponent) else one.destroy_actor()

    def many(self, path, places, skin=None, shadow=True):
        made = self.mode.add_many(load(path if path.startswith("/") else HOME + "/Dunya/" + path), load(skin) if isinstance(skin, str) else skin, [unreal.Transform(location=V(*at), rotation=turn, scale=V(*size) if isinstance(size, (tuple, list)) else V(size, size, size)) for at, turn, size in places], shadow); (self.temp is not None) and self.temp.append(made.get_owner()); return made

    def dynamic(self, actor, index=0): return actor.static_mesh_component.create_dynamic_material_instance(index)

    def fire(self, kind, at, scale=1., yaw=0., on=True):
        """Motorun sıvı benzetimi: alev, duman, patlama."""
        s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3; system = load("/NiagaraFluids/Templates/Gas/%s/Systems/%s" % ("3D" if "3D" in kind else "2D", kind))
        if not system: Stage.note("BENZETIM YOK", kind); return None
        made = unreal.NiagaraFunctionLibrary.spawn_system_at_location(self.world, system, V(*at), R(yaw=yaw), V(*s), False, on, unreal.NCPoolMethod.NONE, False); (self.temp is not None) and self.temp.append(made); return made

    # ---------- ışık
    def light(self, kind, at, color, power, reach=2000., target=None, cone=(20, 38), size=10., shadow=True, haze=1., flicker=0.):
        """power kandela; flicker: alev titremesi (0-1)."""
        types = dict(point=unreal.PointLight, spot=unreal.SpotLight, rect=unreal.RectLight); one = self.add(types[kind], at, unreal.MathLibrary.find_look_at_rotation(V(*at), V(*target)) if target else R()); part = one.light_component if kind != "rect" else one.rect_light_component if hasattr(one, "rect_light_component") else one.light_component; part.set_mobility(unreal.ComponentMobility.MOVABLE)
        put(part, intensity_units=unreal.LightUnits.CANDELAS, attenuation_radius=reach, cast_shadows=shadow, volumetric_scattering_intensity=haze); part.set_intensity(power * GAIN); part.set_light_color(unreal.LinearColor(*color))
        if kind == "spot": put(part, inner_cone_angle=cone[0], outer_cone_angle=cone[1], source_radius=size)
        elif kind == "rect": put(part, source_width=size, source_height=size)
        else: put(part, source_radius=size)
        lamp = Lamp(part); self.lights.append([lamp, power, flicker, self.rng.uniform(0, 50)]); return lamp

    def sun(self, pitch, yaw, color, power, haze=1., angle=.6):
        one = self.add(unreal.DirectionalLight, (0, 0, 3000), R(pitch, yaw)).light_component; one.set_mobility(unreal.ComponentMobility.MOVABLE); put(one, light_source_angle=angle, volumetric_scattering_intensity=haze, atmosphere_sun_light=False, dynamic_shadow_distance_movable_light=20000.); one.set_intensity(power * GAIN); one.set_light_color(unreal.LinearColor(*color)); return one

    def sky(self, power, color=(1, 1, 1), dome=None):
        """Çevre ışığı; dome verilirse gökyüzü küresi de kurulur."""
        if dome: ball = self.mesh("/Engine/BasicShapes/Sphere", scale=9000, skin=dome, shadow=False); put(ball.static_mesh_component, affect_distance_field_lighting=False)
        one = self.add(unreal.SkyLight, (0, 0, 2000)).light_component; one.set_mobility(unreal.ComponentMobility.MOVABLE); put(one, real_time_capture=True, lower_hemisphere_is_black=False); one.set_intensity(power); one.set_light_color(unreal.LinearColor(*color)); return one

    def fog(self, thick, color, falloff=.08, high=-100, top=.96, start=100., volume=1.5, tint=(1, 1, 1), scatter=.55, reach=9000., emit=0.):
        """emit: sisin gölgede de görünen kendi rengi (toz, şafak sisi); yoksa yalnız ışık vuran yer parlar."""
        one = self.add(unreal.ExponentialHeightFog, (0, 0, high)).component; put(one, fog_density=thick, fog_height_falloff=falloff, fog_inscattering_luminance=unreal.LinearColor(*(c * GAIN for c in color)), start_distance=start, fog_max_opacity=top, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=scatter, volumetric_fog_albedo=kelvin(*(255 * c for c in tint)), volumetric_fog_extinction_scale=volume, volumetric_fog_distance=reach, volumetric_fog_emissive=unreal.LinearColor(*(c * GAIN * emit * thick * volume * 5 for c in color))); return one

    def grade(self, exposure=0., warm=(1.04, 1., .95), cold=(.90, .98, 1.10), contrast=1.12, saturation=.92, bloom=.9, vignette=.55, grain=.22, extra=None):
        """Karanlık film rengi: gölgeler soğuk, parlaklar sıcak."""
        one = self.add(unreal.PostProcessVolume); one.set_editor_property("unbound", True); s = one.get_editor_property("settings"); w = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=exposure - math.log2(GAIN), bloom_intensity=bloom, vignette_intensity=vignette, film_grain_intensity=grain, lens_flare_intensity=0., scene_fringe_intensity=.18, color_saturation=unreal.Vector4(saturation, saturation, saturation, 1), color_contrast=unreal.Vector4(contrast, contrast, contrast, 1), color_gain_shadows=unreal.Vector4(*cold, 1), color_gain_highlights=unreal.Vector4(*warm, 1), lumen_final_gather_quality=2., lumen_scene_lighting_quality=1.5, lumen_reflection_quality=2., motion_blur_amount=.5, motion_blur_max=4., motion_blur_target_fps=24); w.update(extra or {})
        for key, value in w.items(): put(s, **{"override_" + key: True, key: value})
        one.set_editor_property("settings", s); self.volume = one; self.exposure = exposure; return one

    def expose(self, more=0.):
        """Tek çekimin ışığı: mekânın ayarına göre kaç durak açık ya da koyu."""
        if getattr(self, "volume", None) is None: return
        s = self.volume.get_editor_property("settings"); put(s, auto_exposure_bias=self.exposure + more - math.log2(GAIN)); self.volume.set_editor_property("settings", s)

    # ---------- oyuncu
    def actor(self, who, at=(0, 0, 0), yaw=0., hurt=True):
        """who: Keloglan, Hoca, Battal. hurt: yaralı yüz, yırtık ve kanlı giysi."""
        one = self.mode.add_fighter(who); one.set_actor_location_and_rotation(V(*at), R(yaw=yaw), False, True); self.cast[who] = one; parts = {}
        for piece in [one] + list(one.get_attached_actors()):
            for c in piece.get_components_by_class(unreal.MeshComponent):
                parts[c.get_name()] = c; c.set_bounds_scale(5.) if hasattr(c, "set_bounds_scale") else put(c, bounds_scale=5.)          # yatan gövde kadraj dışı sayılmasın
                for i in range(c.get_num_materials()):
                    m = c.get_material(i); name = m.get_name() if m else ""
                    if not hurt or not m: continue
                    if "Face_Skin_Baked" in name: c.set_material(i, load("%s/Yuz/MI_Yara_%s" % (HOME, who)))
                    elif name in TORN: c.set_material(i, load("%s/Kumas/%s" % (HOME, name)))
        one.tags = [who]; self.parts = getattr(self, "parts", {}); self.parts[who] = parts; return one

    def show(self, who, part, on): self.parts[who][part].set_visibility(on, True)

    def place(self, who, at, yaw): self.cast[who].set_actor_location_and_rotation(V(*at), R(yaw=yaw), False, True)

    def pose(self, who, clip, time):
        """clip: /Game/Fragman/Durus içindeki ad (A_Keloglan_Yas) ya da tam yol."""
        if clip not in self.clips: self.clips[clip] = load(clip if clip.startswith("/") else HOME + "/Durus/" + clip); (self.clips[clip] is None) and Stage.note("DURUS YOK", clip)
        if self.clips[clip]: self.mode.pose(self.cast[who], self.clips[clip], max(0., time))

    def face(self, who, voice=None, time=0., mood=None, power=1.):
        """voice: konuşma kaydının yüz çözümü; mood: üstüne eklenen ifade {eğri: değer}."""
        out = {}
        if voice:
            if voice not in self.faces: data = json.load(open("%s/ses/yuz_%s.json" % (ROOT, voice))); self.faces[voice] = {k: v for k, v in data["egri"].items() if k.startswith("CTRL_expressions")}
            for key, (ts, vs) in self.faces[voice].items():
                if time <= ts[0]: out[key] = vs[0]
                elif time >= ts[-1]: out[key] = vs[-1]
                else: k = min(len(ts) - 2, int((time - ts[0]) / (ts[-1] - ts[0]) * (len(ts) - 1))); k = k - 1 if ts[k] > time else k; k = max(0, k); out[key] = vs[k] + (vs[k + 1] - vs[k]) * min(1., max(0., (time - ts[k]) / max(1e-6, ts[k + 1] - ts[k])))
            out = {k: v * power for k, v in out.items()}
        for key, value in (mood or {}).items(): name = key if key.startswith("CTRL") else "CTRL_expressions_" + key; out[name] = max(0., min(1., out.get(name, 0.) + value))
        self.mode.face(self.cast[who], {unreal.Name(k): float(v) for k, v in out.items()})

    # ---------- mercek
    def camera(self, at, target, fov=35., focus=None, stop=2.8, roll=0., shake=0., t=0.):
        """stop küçüldükçe arka plan erir. shake: elde tutulan kamera (cm)."""
        n = lambda s, k: math.sin(t * 1.9 * k + s) * .5 + math.sin(t * 4.3 * k + s * 2.3) * .3 + math.sin(t * 9.1 * k + s * 3.1) * .2; a = V(*(p + shake * n(i * 1.7, 1.) for i, p in enumerate(at))); b = V(*(p + shake * .6 * n(5 + i * 2.1, .8) for i, p in enumerate(target))); turn = unreal.MathLibrary.find_look_at_rotation(a, b); turn.roll = roll + shake * .25 * n(9, .6); self.lens.set_actor_location_and_rotation(a, turn, False, True); self.eye.set_field_of_view(fov); s = self.eye.get_editor_property("post_process_settings"); far = focus if focus else (b - a).length()
        for key, value in dict(depth_of_field_fstop=stop, depth_of_field_focal_distance=far, depth_of_field_sensor_width=36., depth_of_field_min_fstop=0., depth_of_field_blade_count=9).items(): put(s, **{"override_" + key: True, key: value})
        self.eye.set_editor_property("post_process_settings", s)

    def flick(self, t):
        for part, power, k, seed in self.lights:
            if k: n = .5 * math.sin(t * 11.3 + seed) + .3 * math.sin(t * 23.7 + seed * 2) + .35 * math.sin(t * 5.1 + seed * 3) + .2 * math.sin(t * 41. + seed); part.set_intensity(power * (1 + k * .55 * n))
