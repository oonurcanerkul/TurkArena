"""Maç anlatıcısının sesi: VoxCPM2 (Apache 2.0) sesi yazılı tariften yaratır. Kimsenin kaydı ya da taklidi değildir; tarif yalnızca huyu anlatır.
C:/dev/SesModeli/python/python.exe Art/anlatici.py <çıktı klasörü> aday                     üç ses adayı, her birinden ikişer deneme
C:/dev/SesModeli/python/python.exe Art/anlatici.py <çıktı klasörü> <aday,aday> [söz,söz] [deneme]  seçilen adayın sesiyle sözler (<aday>.wav örnek alınır)
Unreal açıkken çalıştırma: ekran kartının belleği ikisine yetmez."""
import os
import sys
import time

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")

VOICES = dict(                                                                     # "bağırıyor" demek sesi çocuk gibi tizleştiriyor: tok ses, canlı iniş çıkış istenir
    muzip="A grown man in his thirties, low slightly raspy chest voice, mischievous and grinning, sarcastic storyteller, talks fast with lively ups and downs, chuckling",
    kabadayi="A man in his forties, deep husky voice, street-smart, sarcastic and theatrical, stretches the vowels, excited like a ringside commentator",
    tellal="A big jolly man in his fifties, deep booming baritone, proud and thrilled, warm laugh in the voice, announcing to a crowd")
FIRST = "Toplanın millet, meydan şenleniyor! Kolları sıvayın, toz kalkacak!"

FUN, WOW, SAD, BIG = "grinning, playful and fast, almost laughing", "amazed, shouting with surprise and delight", "sympathetic, mock-sad, a small smile in the voice", "thrilled and triumphant, loud, every syllable clear and well articulated"
# söz adı: (duygu, söz). Adın başı oyundaki durumdur (Source/TurkArena/ArenaGameMode.cpp, Shout).
LINES = dict(
    Basla1=(BIG, "Toplanın millet, meydan şenleniyor!"), Basla2=(FUN, "Kolları sıvayın, toz kalkacak!"),
    Siftah1=(FUN, "Hoppala! Siftahı erken yaptı!"), Siftah2=(FUN, "Buyur bakalım, hoş geldin hediyesi!"),
    Agir1=(WOW, "Of! Bunu ben bile hissettim!"), Agir2=(WOW, "O neydi öyle be!"),
    Seri1=(WOW, "Bir, iki, üç! Şakır şakır!"), Seri2=(WOW, "Durmak bilmiyor, makine gibi!"),
    Savus1=(WOW, "Yok artık! Onu nasıl tuttu?"), Savus2=(WOW, "Tam üstüne! Bilek sağlam!"),
    Bosa1=(FUN, "Havayı dövüyor! Sinek mi kovalıyorsun?"), Bosa2=(FUN, "Güzel sıyrıldı, helal olsun!"),
    Azcan1=(WOW, "Bir nefeslik canı kaldı!"), Azcan2=(FUN, "Üflesen devrilecek, haberin olsun!"),
    Serdi1=(BIG, "Yeeere serdi!"), Serdi4=(BIG, "Ve yere serdi!"), Serdi5=(BIG, "Ve yere serdi! Kalk kalkabilirsen!"), Serdi2=(BIG, "Bitti bu iş, serildi yere!"), Serdi3=(FUN, "Yastık getirin, uykusu gelmiş!"),
    Vakit1=(SAD, "Yetişemedin be! Saat acımadı!"), Berabere1=(WOW, "Yenişemediler! İkisi de kaya gibi!"),
    Kazandi1=(BIG, "Helal sana! Meydanın kralı sensin!"), Kazandi2=(BIG, "Aslanım benim! Meydan senindir!"),
    Kaybetti1=(SAD, "Sağlık olsun, toparlanıp yine gelirsin!"), Kaybetti2=(SAD, "Kalk bakalım, meydan seni bekler!"),
    Hazir1=(WOW, "Doldu taştı! Şimdi seyret cümbüşü!"), Hazir2=(FUN, "Kaçacak delik ara bakalım şimdi!"))

if __name__ == "__main__":
    import numpy as np, soundfile, torch
    from voxcpm import VoxCPM
    out, voice = sys.argv[1:3]; only = [n for n in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if n]; tries = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    started = time.time(); os.makedirs(out, exist_ok=True); torch.cuda.set_per_process_memory_fraction(.97)
    tts = VoxCPM("C:/dev/SesModeli/model", enable_denoiser=False, optimize=False); rate = tts.tts_model.sample_rate; print("model %.0f sn" % (time.time() - started), flush=True)
    jobs = [(name, how, FIRST, None) for name, how in VOICES.items()] if voice == "aday" else [("%s_%s" % (v, n), LINES[n][0], LINES[n][1], "%s/%s.wav" % (out, v)) for v in voice.split(",") for n in LINES if not only or n in only]
    for name, how, words, like in jobs:
        for seed in range(1, tries + 1):
            began = time.time(); torch.manual_seed(1000 + seed); np.random.seed(seed)
            x = tts.generate(text="(%s)%s" % (how, words), reference_wav_path=like, cfg_value=2.0 if seed % 2 else 2.6, inference_timesteps=16, retry_badcase=True, max_len=110)
            soundfile.write("%s/%s_%d.wav" % (out, name, seed), x, rate, subtype="PCM_16"); print(name, seed, "%.1f sn ses, %.0f sn sürdü" % (len(x) / rate, time.time() - began), flush=True)
    print("BITTI %.0f sn" % (time.time() - started))
