"""Kurgu masası: kurgu.ps1 Blender'ı penceresiz açıp bunu çalıştırır. Çekim sırası ve süreler plan.py'den gelir."""
import json
import os
import sys
import time
import wave
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(os.path.dirname(HERE)); SHOT = ROOT + "/Saved/Fragman"
import plan

FPS, T = plan.FPS, plan.table(); TOTAL = plan.total(); ONLY = [int(k) for k in os.environ.get("KURGU_KARE", "").split(",") if k]; SMALL = os.environ.get("KURGU_KUCUK") == "1"
text = json.load(open(HERE + "/yazilar.json", encoding="utf-8")); s = bpy.context.scene; r = s.render; r.fps = FPS; r.resolution_x, r.resolution_y, r.resolution_percentage = (1600, 900, 100) if SMALL else (2560, 1440, 100); s.frame_start, s.frame_end = 1, TOTAL
s.view_settings.view_transform = "Standard"; r.use_sequencer = True; r.use_compositing = False; ed = s.sequence_editor_create(); strips = ed.strips
at = lambda name: T[name][0] + 1
until = lambda name: at(name) + T[name][1]


def fade(strip, keys):
    """keys: (kare, saydamlık)."""
    for frame, value in keys: strip.blend_alpha = value; strip.keyframe_insert("blend_alpha", frame=int(frame))


def picture(path, channel, first, count, up=0, keys=()):
    one = strips.new_image(os.path.basename(path)[:-4], path, channel, int(first), fit_method="ORIGINAL"); one.frame_final_duration = max(1, int(count)); one.blend_type = "ALPHA_OVER"; one.transform.offset_y = up; keys and fade(one, keys); return one


def veil(name, color, first, last, a, b):
    """Karartma ya da beyaza kesme; a'dan b'ye."""
    one = strips.new_effect(name=name, type="COLOR", channel=6, frame_start=int(first), length=int(last - first)); one.color = color; one.blend_type = "ALPHA_OVER"; fade(one, ((first, a), (last - 1, b)))


def pieces(name, count):
    """Konuşmayı en uzun suskunluklardan böler: (başlangıç, bitiş) saniye."""
    with wave.open(SHOT + "/ses/replik_%s.wav" % name, "rb") as f: rate = f.getframerate(); x = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float) / 32768
    step = int(rate * .02); loud = np.array([np.sqrt((x[i:i + step] ** 2).mean()) for i in range(0, len(x) - step, step)]); on = np.flatnonzero(loud > max(.012, loud.max() * .07)); gaps = np.diff(on); cut = sorted(np.argsort(gaps)[::-1][:count - 1]) if count > 1 else []; edges = [on[0]] + [e for c in cut for e in (on[c], on[c + 1])] + [on[-1]]
    lead = json.load(open(SHOT + "/ses/konusma.json")).get(name, {}).get("nefes", 0.); return [(edges[2 * k] * .02 + (0 if k else lead), edges[2 * k + 1] * .02) for k in range(count)]


if SMALL:
    film = strips.new_movie("film", ROOT + "/Fragman/TurkArena_Fragman.mp4", 1, 1, fit_method="FIT")
else:
    missing = []
    for name, (first, count, place, line) in T.items():
        if not place: continue
        folder = "%s/kare/%s" % (SHOT, name); have = sorted(f for f in os.listdir(folder) if f.endswith((".png", ".bmp"))) if os.path.isdir(folder) else []
        if len(have) < count: missing.append("%s %d/%d" % (name, len(have), count))
        if not have: continue
        one = strips.new_image(name, folder + "/" + have[0], 1, first + 1, fit_method="ORIGINAL"); [one.elements.append(f) for f in have[1:count]]; one.frame_final_duration = min(count, len(have))
    missing and print("KURGU eksik:", ", ".join(missing))
    a = at("acilis"); picture(SHOT + "/yazi/kart_acilis.png", 3, a + 8, 34, 0, ((a + 8, 0), (a + 18, 1), (a + 34, 1), (a + 41, 0))); picture(SHOT + "/yazi/kart_acilis2.png", 3, a + 44, 36, 0, ((a + 44, 0), (a + 52, 1), (a + 71, 1), (a + 79, 0)))
    a = at("kapanis"); picture(SHOT + "/yazi/kart_kapanis.png", 3, a + 2, 31, 0, ((a + 2, 0), (a + 8, 1), (a + 25, 1), (a + 32, 0)))
    black, white = (0, 0, 0), (1, .97, .90); veil("ac1", black, at("k_genis"), at("k_genis") + 14, 1, 0)
    for k, (end, begin) in enumerate((("k_yazma", "h_genis"), ("h_yuz", "b_genis"))): veil("kapa%d" % k, black, until(end) - 9, until(end), 0, 1); veil("ac%d" % (k + 2), black, at(begin), at(begin) + 12, 1, 0)
    veil("kapa3", black, until("b_yuz") - 10, until("b_yuz"), 0, 1); veil("beyaz1", white, until("yarik") - 6, until("yarik"), 0, 1); veil("beyaz2", white, at("m_dusus"), at("m_dusus") + 9, 1, 0); veil("beyaz3", white, until("n_isik") - 13, until("n_isik"), 0, 1); veil("beyaz4", white, at("ad"), at("ad") + 16, 1, 0); veil("kapa6", black, until("n_maya") - 8, until("n_maya"), 0, 1); veil("ac6", black, at("n_icten"), at("n_icten") + 8, 1, 0); veil("kapa4", black, until("ad") - 14, until("ad"), 0, 1); veil("ac5", black, at("saka"), at("saka") + 8, 1, 0); veil("kapa5", black, until("saka") - 6, until("saka"), 0, 1)
    for name, (first, count, place, line) in T.items():
        if not line: continue
        words = text["alt"][line[0]]; when = pieces(line[0], len(words))
        for k, (p, q) in enumerate(when): f0 = first + 1 + round((line[1] + p) * FPS) - 2; f1 = min(first + 1 + round((line[1] + q) * FPS) + 14, first + count, *([first + 1 + round((line[1] + when[k + 1][0]) * FPS) - 3] if k + 1 < len(when) else [])); picture("%s/yazi/alt_%s_%d.png" % (SHOT, line[0], k), 8 + k, f0, f1 - f0 + 1, -628, ((f0, 0), (f0 + 4, 1), (f1 - 4, 1), (f1, 0))); print("KURGU alt yazi", line[0], k, round(f0 / FPS, 2), round(f1 / FPS, 2))
    sound = strips.new_sound("ses", SHOT + "/ses/fragman.wav", 12, 1)
if SMALL: strips.new_sound("ses", SHOT + "/ses/fragman.wav", 12, 1)

began = time.time()
if ONLY:
    r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92; r.resolution_percentage = 40
    for f in ONLY: s.frame_set(f); r.filepath = "%s/kurgu/%04d.jpg" % (SHOT, f); bpy.ops.render.render(write_still=True)
else:
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"; v = r.ffmpeg; v.format = "MPEG4"; v.codec = "H264"; v.constant_rate_factor = "MEDIUM" if SMALL else "HIGH"; v.ffmpeg_preset = "GOOD"; v.gopsize = 24; v.audio_codec = "AAC"; v.audio_bitrate = 320; v.audio_channels = "STEREO"; v.audio_mixrate = 48000
    if SMALL: v.constant_rate_factor = "NONE"; v.video_bitrate, v.maxrate, v.minrate, v.buffersize, v.audio_bitrate = 2100, 5000, 0, 6000, 192          # telefona gönderim sınırı 30 MB
    r.filepath = ROOT + "/Fragman/TurkArena_Fragman%s.mp4" % ("_telefon" if SMALL else ""); r.use_file_extension = False; bpy.ops.render.render(animation=True); print("KURGU dosya", r.filepath, round(os.path.getsize(r.filepath) / 1e6), "MB")
print("KURGU bitti %d sn" % (time.time() - began))
