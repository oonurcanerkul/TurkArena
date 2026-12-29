"""csvprofile kaydını özetler (islemci.py'nin yanında çalışır). python dokum.py <kayıt.csv>. Kayıt verilmezse hiz.py'nin son denemesini ayar ayar listeler."""
import csv
import json
import os
import sys

plan = None if len(sys.argv) > 1 else json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Saved", "Deneme", "dilimler.json"), encoding="utf-8"))
rows = [r for r in csv.reader(open(plan["file"] if plan else sys.argv[1], encoding="utf-8", errors="replace")) if len(r) > 5]; head = rows[0]; body = []
for r in rows[1:]:
    try: body.append([float(x or 0) for x in r[:len(head)]])
    except ValueError: pass
if plan:
    at = {h: i for i, h in enumerate(head)}; print("%-30s %7s %7s %7s %7s  (ms)" % ("ayar", "kare", "oyun", "cizim", "kart"))
    for tag, a, b in plan["parts"]:
        some = body[a + 4:b - 2]; print("%-30s" % tag, *("%7.2f" % (sum(r[at[h]] for r in some) / max(1, len(some))) for h in ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime")))
    sys.exit()
main = {h: sum(b[i] for b in body if i < len(b)) / max(1, len(body)) for i, h in enumerate(head)}; order = sorted(main.items(), key=lambda x: -x[1])
print(len(body), "kare,", len(head), "sutun")
for h in ("FrameTime", "GameThreadTime", "GameThreadTime_CriticalPath", "RenderThreadTime", "RenderThreadTime_CriticalPath", "RHIThreadTime", "GPUTime", "RHI/DrawCalls", "RHI/PrimitivesDrawn"): print("  ANA %-34s %s" % (h, "%.2f" % main[h] if h in main else "yok"))
for key, count in (("Exclusive/GameThread", 16), ("Exclusive/RenderThread", 16), ("GPU", 26), ("Ticks/", 8)):
    print(key)
    for h, v in [x for x in order if x[0].startswith(key) and x[1] > .05][:count]: print("  %-56s %.2f" % (h, v))