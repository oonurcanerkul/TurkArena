"""Fragmanın duygulu sesleri: VoxCPM2 (Apache 2.0) sesi yazılı tariften yaratır, kimsenin kaydını kullanmaz.
C:/dev/SesModeli/python/python.exe Art/Film/seslendir.py <çıktı klasörü> [ad,ad] [deneme sayısı] [ilk tohum]
Her replik için birkaç deneme yazar: <ad>_<tohum>.wav. Seçme işi sesec.py'de. Çekim ya da oyun açıkken çalıştırma: ekran kartının belleği ikisine yetmez."""
import os
import sys
import time

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
import numpy as np
import soundfile
import torch
from voxcpm import VoxCPM

OUT = sys.argv[1]; ONLY = [n for n in (sys.argv[2] if len(sys.argv) > 2 else "").split(",") if n]; TRIES = int(sys.argv[3]) if len(sys.argv) > 3 else 5; FIRST = int(sys.argv[4]) if len(sys.argv) > 4 else 1; MODEL = "C:/dev/SesModeli/model"
# ad: (tarif, söz, örnek alınacak ses). Örnek: aynı kişinin seçilmiş repliği; ses değişmesin diye.
CAST = dict(
    keloglan=("A young man in his early twenties, soft warm voice, heartbroken, his voice trembles, holding back tears, pleading softly, slow, long pauses", "Ölme... Aykızım... Ölme...", None),
    hoca=("An old man in his seventies, warm gravelly voice, exhausted and heartbroken, close to tears, speaks softly and slowly, long pause", "Bu sefer... tutmadı.", None),
    battal=("A strong middle-aged warrior, very deep hoarse voice, grieving, holding back tears, low and slow, his voice cracks at the end, long pauses", "Kalkanım, herkese yetti. Bir sana yetmedi... Aşkarım.", None),
    evren=("A deep grave old male narrator, dark epic movie trailer, low and slow, intimate, close to the microphone", "Üç evren düştü.", None),
    meydan=("deep, grave, slow, solemn", "Geriye tek meydan kaldı.", "evren"),
    saka=("tired but wry, a small smile in the voice, slow", "Kazanan, kazanı alır.", "hoca"),
    tutarsa=("whispering softly, trembling with hope, holding his breath, slow, a long pause in the middle", "Ya... tutarsa?", "hoca"),
    temiz_tutarsa=("An old man, calm clear voice", "Ya tutarsa?", None),
    temiz_keloglan=("A young man, calm clear voice", "Ölme. Aykızım. Ölme.", None), temiz_hoca=("An old man, calm clear voice", "Bu sefer tutmadı.", None), temiz_evren=("A deep male voice, calm and clear", "Üç evren düştü.", None), temiz_meydan=("A deep male voice, calm and clear", "Geriye tek meydan kaldı.", None), temiz_saka=("An old man, calm clear voice", "Kazanan, kazanı alır.", None),          # ölçü için düz okuma
    ic_keloglan=("exhausted, a long breathy trembling sigh, almost no voice", "Ah...", "keloglan"),
    ic_hoca=("exhausted, a long breathy tired sigh, almost no voice", "Ah...", "hoca"),
    ic_battal=("exhausted, a long breathy heavy sigh, deep, almost no voice", "Of...", "battal"))

started = time.time(); os.makedirs(OUT, exist_ok=True); torch.cuda.set_per_process_memory_fraction(.97)
tts = VoxCPM(MODEL, enable_denoiser=False, optimize=False); rate = tts.tts_model.sample_rate; print("model %.0f sn, %d Hz, bellek %.1f GB" % (time.time() - started, rate, torch.cuda.memory_allocated() / 1e9), flush=True)
for name, (how, words, like) in CAST.items():
    if ONLY and name not in ONLY: continue
    source = "%s/%s.wav" % (OUT, like) if like else None
    if source and not os.path.exists(source): print("ATLANDI", name, "- önce seç:", like, flush=True); continue
    for seed in range(FIRST, FIRST + (2 if name.startswith("temiz") else TRIES)):
        began = time.time(); torch.manual_seed(1000 + seed); np.random.seed(seed); x = tts.generate(text="(%s)%s" % (how, words), reference_wav_path=source, cfg_value=2.0 if seed % 2 else 2.6, inference_timesteps=16, retry_badcase=True, max_len=24 if name.startswith("ic_") else 90); soundfile.write("%s/%s_%d.wav" % (OUT, name, seed), x, rate, subtype="PCM_16"); print(name, seed, "%.1f sn ses, %.0f sn sürdü, tepe %.2f" % (len(x) / rate, time.time() - began, np.abs(x).max()), "bellek %.1f" % (torch.cuda.max_memory_allocated() / 1e9), flush=True)
print("BITTI %.0f sn" % (time.time() - started))
