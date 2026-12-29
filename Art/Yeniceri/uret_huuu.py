"""İkinci tur "Huuuu!": Gemini'nin beğendiği yazım ("Who-oooooo!"), daha göğüsten sesler; sonra perdesi uygun olanlar ayrılır.
python uret6.py <ham klasörü> <Gemini klasörü>"""
import glob, os, sys, time
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
import librosa, numpy as np, soundfile, torch
from voxcpm import VoxCPM

OUT, EAR = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); os.makedirs(EAR, exist_ok=True); began = time.time(); torch.cuda.set_per_process_memory_fraction(.97)
tts = VoxCPM("C:/dev/SesModeli/model", enable_denoiser=False, optimize=False); rate = tts.tts_model.sample_rate
MEN = dict(e1="A strong man with a low pitched chest voice, shouting one long battle call, holding the vowel", e2="A burly man in his forties, very deep rough voice, shouting one long battle call, holding the vowel",
           e3="A man in his thirties, low baritone, soldier shouting one long battle call, holding the vowel", e4="A powerful warrior, deep bass chest voice, shouting one long battle call, holding the vowel")
for who, voice in MEN.items():
    for seed in range(11, 20):
        torch.manual_seed(1000 + seed); np.random.seed(seed)
        x = tts.generate(text="(%s)%s" % (voice, "Who-oooooo!" if seed < 18 else "Whoooooo!"), reference_wav_path=None, cfg_value=2.0, inference_timesteps=16, retry_badcase=False, max_len=20)
        soundfile.write("%s/%s_%d.wav" % (OUT, who, seed), x, rate, subtype="PCM_16")
print("URETIM %.0f sn" % (time.time() - began), flush=True)
rows = []
for q in sorted(glob.glob(OUT + "/e?_??.wav")):
    x, sr = librosa.load(q, sr=16000); f, v, _ = librosa.pyin(x, fmin=80, fmax=520, sr=sr, frame_length=1024); ok = v & ~np.isnan(f)
    if ok.sum() * .016 < .6: continue
    hz = float(np.median(f[ok])); wob = float(12 * np.std(np.log2(f[ok] / hz))); rows.append((abs(12 * np.log2(210 / hz)) + .5 * wob, os.path.basename(q)[:-4], hz, ok.sum() * .016, wob, q))
rows.sort()
for k, (score, name, hz, sec, wob, q) in enumerate(rows):
    print("%s %3dHz sesli %.1fsn oynama %.1f puan %.1f%s" % (name, hz, sec, wob, score, " *" if k < 16 else ""))
    if k < 16: x, sr = soundfile.read(q); soundfile.write("%s/%s.mp3" % (EAR, name), x, sr)
print("BITTI %.0f sn" % (time.time() - began))
