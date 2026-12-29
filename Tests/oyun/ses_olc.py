"""ses.wav içinde her sesin kendi dalga biçimini arar (çapraz ilinti), çağrıldığı anla farkını yazar. Önceki sesin kuyruğu sonucu bozmaz."""
import re
import sys
import wave

import numpy as np


def read(path):
    with wave.open(path, "rb") as f:
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()).astype(float).mean(1), f.getframerate()


def find(part, own):
    """own dalgasının part içinde başladığı örnek ve benzerliği (0-1)."""
    n = 1 << int(np.ceil(np.log2(len(part) + len(own)))); score = np.fft.irfft(np.fft.rfft(part, n) * np.conj(np.fft.rfft(own, n)), n)[:len(part) - len(own) // 4]
    k = int(np.argmax(np.abs(score))); piece = part[k:k + len(own)]; return k, abs(score[k]) / (np.linalg.norm(piece) * np.linalg.norm(own[:len(piece)]) + 1e-9)


track, rate = read(sys.argv[1]); rows = {}
print("kayit %.1f sn, %d Hz" % (len(track) / rate, rate))
for line in open(sys.argv[2], encoding="utf-8"):
    found = re.search(r"CAL (\d) (\w+) ([\d.]+) ([\d.]+)", line)
    if not found: continue
    turn, name, when = int(found[1]), found[2], float(found[3]); own, own_rate = read("%s/%s.wav" % (sys.argv[3], name))
    if own_rate != rate: own = np.interp(np.arange(0, len(own) / own_rate, 1 / rate), np.arange(len(own)) / own_rate, own)
    start = max(0, int((when - .3) * rate)); k, same = find(track[start:int((when + 1.1) * rate)], own[:int(.8 * rate)]); rows.setdefault(name, {})[turn] = ((start + k) / rate - when) * 1000, same
print("%-12s %22s %22s" % ("ses", "ilk calis ms (benzer)", "ikinci ms (benzer)"))
for name, row in rows.items(): print("%-12s %22s %22s" % (name, *("%.0f (%.2f)" % row[turn] if turn in row else "-" for turn in (1, 2))))
