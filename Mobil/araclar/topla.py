"""Çekim klasörlerini telefon sürümüne çevirir.
  python topla.py ayir <kare klasörü> <ayrılmış klasör>     her kahramanın karelerini (düşüşleri rakibin çekiminden) bir araya getirir
  python topla.py birlestir <paket klasörü> <Mobil klasörü>  paketle.py'nin çıktılarını tek sprites.js ve img klasörüne koyar"""
import json
import os
import re
import shutil
import sys

HEROES = ("keloglan", "hoca", "battal", "attila")


def split(src, out):
    frames = {h: [] for h in HEROES}
    for session in sorted(os.listdir(src)):
        path = os.path.join(src, session, "cekim.json")
        if not os.path.isfile(path): continue
        data = json.load(open(path, encoding="utf-8")); shots = sorted((f for f in os.listdir(os.path.join(src, session)) if re.fullmatch(r"oyun_\d+\.png", f)), key=lambda f: int(f[5:-4]))
        for e in data["frames"]:
            if e["anim"] == "win" or (e["anim"] in ("hit", "fall")) != session.endswith("_dusus") or e["shot_index"] >= len(shots): continue
            frames[e["hero"]].append((os.path.join(src, session, shots[e["shot_index"]]), session, e))
    for hero, items in frames.items():
        to = os.path.join(out, hero); os.makedirs(to, exist_ok=True); entries = []
        for path, session, e in items:
            name = "%s_%03d.png" % (session, e["shot_index"]); link = os.path.join(to, name)
            if os.path.exists(link): os.remove(link)
            os.link(path, link); entries.append({**{k: v for k, v in e.items() if k != "shot_index"}, "file": name})
        json.dump({"chroma": "magenta", "bg": None, "frames": entries}, open(os.path.join(to, "cekim.json"), "w", encoding="utf-8"))
        print(hero, {a: sum(e["anim"] == a for e in entries) for a in dict.fromkeys(e["anim"] for e in entries)})


def join(src, out):
    sprites, img = {}, os.path.join(out, "img")
    for hero in HEROES:
        text = open(os.path.join(src, hero, "sprites.js"), encoding="utf-8").read(); text = re.sub(r"(\w+):", r'"\1":', text[text.index("{"):text.rindex("}") + 1]).replace("'", '"'); one = json.loads(re.sub(r",(\s*[}\]])", r"\1", text))[hero]
        one["anims"]["win"] = [one["anims"]["idle"][0], one["anims"]["heavy"][1], one["anims"]["heavy"][2]]  # silah havada
        if hero == "battal": one["anims"]["special"] = [one["anims"]["special"][i] for i in (0, 1, 2, 3, 3, 0)]  # sonraki karelerde Aşkar ekrandan taşıyor
        sprites[hero] = one; shutil.copy(os.path.join(src, hero, "img", hero + ".webp"), img)
    shutil.copy(os.path.join(src, "bg", "img", "bg.webp"), img)
    open(os.path.join(out, "sprites.js"), "w", encoding="utf-8").write("export const SPRITES = " + json.dumps(sprites, separators=(",", ":")) + ";\n")
    print("toplam %.2f MB" % (sum(os.path.getsize(os.path.join(img, f)) for f in os.listdir(img)) / 1e6), {h: {a: len(v) for a, v in s["anims"].items()} for h, s in sprites.items()})


{"ayir": split, "birlestir": join}[sys.argv[1]](sys.argv[2], sys.argv[3])
