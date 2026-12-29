"""Yeniçeri girişine ek: uzun "Bismişaah!" (gür ses). Seçilen deneme ham/gur_bismisah_4. Ocağın "Allah! Allah!" karşılığı Art/nida.py ile kurulur.
C:/dev/SesModeli/python/python.exe Art/Yeniceri/uret_bismisah.py <ham klasörü>    (gur_ses_1.wav orada olmalı)"""
import os, sys, time
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
import numpy as np, soundfile, torch
from voxcpm import VoxCPM

OUT = sys.argv[1]; began = time.time(); torch.cuda.set_per_process_memory_fraction(.97)
tts = VoxCPM("C:/dev/SesModeli/model", enable_denoiser=False, optimize=False); rate = tts.tts_model.sample_rate


def speak(name, how, words, like, seed, long):
    torch.manual_seed(1000 + seed); np.random.seed(seed)
    x = tts.generate(text="(%s)%s" % (how, words), reference_wav_path=like, cfg_value=2.0 if seed % 2 else 2.6, inference_timesteps=16, retry_badcase=True, max_len=long)
    soundfile.write("%s/%s_%d.wav" % (OUT, name, seed), x, rate, subtype="PCM_16"); print(name, seed, "%.1f sn, toplam %.0f" % (len(x) / rate, time.time() - began), flush=True)


for seed, words in ((1, "Bismişaaah!"), (2, "Bismişaaah!"), (3, "Bismişaaaaah!"), (4, "Bismişaaaaah!"), (5, "Bismişah!"), (6, "Bismişah!")):
    speak("gur_bismisah", "low-pitched thunderous chest voice, a long solemn battle call, the last vowel is held and stretched, wide and powerful", words, OUT + "/gur_ses_1.wav", seed, 70)
print("BITTI %.0f sn" % (time.time() - began))
