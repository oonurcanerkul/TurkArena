"""Yeniçeri girişinin ses adayları: VoxCPM2 sesi yazılı tariften yaratır, kimsenin kaydı ya da taklidi değildir.
C:/dev/SesModeli/python/python.exe Art/Yeniceri/uret.py <çıktı klasörü>
Seçilen denemeler ham/ içinde: gur_ocak_4, gur_yatagan_7, gur_tokat_1. Unreal açıkken çalıştırma."""
import os, sys, time
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
import numpy as np, soundfile, torch
from voxcpm import VoxCPM

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
WHO = dict(
    vakur=("A battle-hardened commander in his fifties, very deep resonant chest voice, solemn, slow and heavy, absolute authority",
           "solemn and commanding, projecting over a silent parade ground, the last syllable rises and rings", "voice drops low, calm and dangerous, a faint smile"),
    gur=("A powerful warrior in his forties, deep thunderous baritone, chest voice, fierce and proud, roaring to his troops",
         "roaring war cry from the chest, fierce pride, every syllable hammered, the end soars", "growling low through clenched teeth, then a short proud laugh"),
    kulhan=("A tough swaggering soldier in his forties, deep gravelly husky voice, cocky and theatrical, stretches the vowels",
            "loud, cocky and challenging, stretching the vowels, stirring up his men", "low, teasing and sly, almost laughing, enjoying the threat"))
SAY = (("ocak", "Ocak! Kazan kalktı mı?", 1), ("yatagan", "Yatağan bilendi mi?", 1), ("tokat", "Tokat kalsın... Onu elimle vereceğim.", 2))
MEN = dict(e1="A strong young man, deep chest voice, shouting in unison with fellow soldiers", e2="A burly man in his forties, rough deep voice, shouting proudly", e3="A man in his thirties, resonant baritone, disciplined soldier answering his commander", e4="An older hoarse man, deep voice, shouting with pride")

began = time.time(); torch.cuda.set_per_process_memory_fraction(.97)
tts = VoxCPM("C:/dev/SesModeli/model", enable_denoiser=False, optimize=False); rate = tts.tts_model.sample_rate; print("model %.0f sn" % (time.time() - began), flush=True)


def speak(name, how, words, like, seed, long=110):
    torch.manual_seed(1000 + seed); np.random.seed(seed)
    x = tts.generate(text="(%s)%s" % (how, words), reference_wav_path=like, cfg_value=2.0 if seed % 2 else 2.6, inference_timesteps=16, retry_badcase=True, max_len=long)
    soundfile.write("%s/%s_%d.wav" % (OUT, name, seed), x, rate, subtype="PCM_16"); print(name, seed, "%.1f sn ses, toplam %.0f sn" % (len(x) / rate, time.time() - began), flush=True)


for who, (voice, *moods) in WHO.items():
    speak(who + "_ses", voice, "Ocak burada, yiğitler burada! Meydan bizimdir, geri dönen yoktur!", None, 1)      # sesin kimliği: üç söz de buna benzer
    for key, words, mood in SAY:
        for seed in (1, 2, 3): speak("%s_%s" % (who, key), moods[mood - 1], words, "%s/%s_ses_1.wav" % (OUT, who), seed)
for who, voice in MEN.items():
    for key, words in (("kalkti", "Kalktı!"), ("bilendi", "Bilendi!")):
        for seed in (1, 2): speak("%s_%s" % (who, key), voice, words, None, seed, 40)
# ikinci tur: ilk bağırışlar tiz çıktı, daha tok tarif
DEEP = dict(
    vakur=(("ocak", "low-pitched, deep chest voice, slow, heavy and solemn, strong but controlled, a commander before his soldiers"), ("yatagan", "low-pitched, deep chest voice, slow, heavy and solemn, strong but controlled, a commander before his soldiers")),
    gur=(("ocak", "low-pitched thunderous chest voice, fierce and proud, strong and wide, every syllable hammered"), ("yatagan", "low-pitched thunderous chest voice, fierce and proud, strong and wide, every syllable hammered"), ("tokat", "speaking quietly, very low-pitched, growling and menacing, slow")))
WORDS = {k: w for k, w, _ in SAY}
for who, parts in DEEP.items():
    for key, mood in parts:
        for seed in (4, 5, 6, 7): speak("%s_%s" % (who, key), mood, WORDS[key], "%s/%s_ses_1.wav" % (OUT, who), seed)
for who in ("e1", "e2", "e3", "e4"):
    for seed in (3, 4, 5): speak("%s_kalkti" % who, MEN[who].replace("shouting", "answering loudly, low-pitched,"), "Kalktı!", None, seed, 40)
print("BITTI %.0f sn" % (time.time() - began))
