"""klip.py'nin karelerinden video yapar: blender -b --python klip_yap.py -- <kare klasörü> <cikti.mp4>"""
import os
import re
import sys

import bpy

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
have = sorted((f for f in os.listdir(src) if re.fullmatch(r"oyun_\d+\.png", f)), key=lambda f: int(f[5:-4]))
s = bpy.context.scene; r = s.render; r.fps = 30; r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, 100; s.frame_start, s.frame_end = 1, len(have)
s.view_settings.view_transform = "Standard"; r.use_sequencer = True; r.use_compositing = False; strips = s.sequence_editor_create().strips
one = strips.new_image("klip", src + "/" + have[0], 1, 1, fit_method="ORIGINAL"); [one.elements.append(f) for f in have[1:]]; one.frame_final_duration = len(have)
if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"; v = r.ffmpeg; v.format = "MPEG4"; v.codec = "H264"; v.constant_rate_factor = "HIGH"; v.ffmpeg_preset = "GOOD"; v.gopsize = 15; v.audio_codec = "NONE"
r.filepath = out; r.use_file_extension = False; bpy.ops.render.render(animation=True); print("KLIP", out, len(have), "kare", round(os.path.getsize(out) / 1e6, 1), "MB")
