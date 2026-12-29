"""Konuşmadan yüz hareketi: MetaHuman'ın ses çözücüsü dudak_*.wav dosyalarını yüz eğrilerine çevirir. Pencere açmadan çalışır:
UnrealEditor-Cmd.exe TurkArena.uproject -run=pythonscript -script=C:/dev/TurkArena/Tools/film_yuz.py -EnablePlugins=MetaHuman -AllowCommandletRendering
Girdi ve çıktı FILM_SES klasöründedir; yuz_<ad>.json: kare başına CTRL_expressions değerleri, 30 kare/sn."""
import json
import os
import traceback
import unreal

HERE = os.environ["FILM_SES"].replace("\\", "/")
MOOD = dict(keloglan=("SADNESS", 1.), hoca=("SADNESS", .75), battal=("SADNESS", .55), saka=("HAPPINESS", .5), tutarsa=("SADNESS", .35))
HOME = "/Game/Fragman/Ses"
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
LIB = unreal.EditorAssetLibrary
LOG = open(HERE + "/yuz_gunluk.txt", "w", encoding="utf-8")


def note(*words): LOG.write(" ".join(str(w) for w in words) + "\n"); LOG.flush()


def bring(name):
    task = unreal.AssetImportTask()
    for key, value in dict(filename="%s/dudak_%s.wav" % (HERE, name), destination_path=HOME, destination_name="Dudak_" + name, automated=True, replace_existing=True, save=True).items(): task.set_editor_property(key, value)
    TOOLS.import_asset_tasks([task]); return unreal.load_asset(HOME + "/Dudak_" + name)


def solve(name):
    sound = bring(name); path = HOME + "/Performans_" + name
    for one in (path, HOME + "/Yuz_" + name):                                     # eskisi durursa yenisi yazılmaz
        if LIB.does_asset_exist(one): LIB.delete_asset(one)
    show = TOOLS.create_asset("Performans_" + name, HOME, unreal.MetaHumanPerformance, unreal.MetaHumanPerformanceFactoryNew())
    show.set_editor_property("input_type", unreal.DataInputType.AUDIO); show.set_editor_property("audio", sound)
    rule = unreal.AudioDrivenAnimationSolveOverrides(); rule.mood = getattr(unreal.AudioDrivenAnimationMood, MOOD[name][0]); rule.mood_intensity = MOOD[name][1]; show.set_editor_property("audio_driven_animation_solve_overrides", rule)
    show.set_editor_property("audio_driven_animation_output_controls", unreal.AudioDrivenAnimationOutputControls.FULL_FACE); show.set_editor_property("head_movement_mode", unreal.PerformanceHeadMovementMode.DISABLED)
    show.set_blocking_processing(True); why = show.start_pipeline(); note(name, "cozum", why)
    end = show.get_editor_property("end_frame_to_process"); rows = []
    ask = unreal.MetaHumanPerformanceExportAnimationSettings(); ask.show_export_dialog = False; ask.package_path = HOME; ask.asset_name = "Yuz_" + name; ask.enable_head_movement = False; ask.export_range = unreal.PerformanceExportRange.PROCESSING_RANGE
    ask.target_skeleton_or_skeletal_mesh = unreal.load_asset("/Game/Arena/Fighters/Keloglan/Keloglan/Face/SKM_MHC_Keloglan_FaceMesh"); clip = unreal.MetaHumanPerformanceExportUtils.export_animation_sequence(show, ask); note(name, "kare", end, "klip", clip)
    lib = unreal.AnimationLibrary; curves = {}; frames = int(round(clip.get_play_length() * 30)) + 1
    for key in lib.get_animation_curve_names(clip, unreal.RawCurveTrackTypes.RCT_FLOAT):
        times, values = lib.get_float_keys(clip, key)
        if len(values) and max(abs(v) for v in values) > .004: curves[str(key)] = [[round(t, 4) for t in times], [round(v, 4) for v in values]]
    json.dump(dict(sure=clip.get_play_length(), egri=curves), open("%s/yuz_%s.json" % (HERE, name), "w")); note(name, "sure", round(clip.get_play_length(), 2), "egri", len(curves), sorted((round(max(v[1]), 2), k) for k, v in curves.items())[-14:])


for one in [n for n in os.environ.get("FILM_YUZ", "").split(",") if n] or MOOD:          # FILM_YUZ: yalnız bu replikler
    try: solve(one)
    except Exception: note(one, "HATA", traceback.format_exc())
note("BITTI")
