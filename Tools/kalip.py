"""Keloğlan için yazılan editör araçlarını başka bir dövüşçünün adı ve ölçüleriyle yeniden kurar.
Kaynak tek yerdedir (keloglan.py, keloglan_moves.py); burada yalnız ad değişir, ölçüler dövüşçünün kendi dosyasından gelir (hoca.py gibi).
Varlık adları da aynı düzendedir: /Game/Arena/Fighters/<Ad>/MHC_<Ad>, BP_<Ad>, SKM_<Ad>Kostum, AM_<Ad>_Light1."""
import os
import types

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, file, **given):
    text = open(os.path.join(HERE, file + ".py"), encoding="utf-8").read().replace("Keloglan", name)
    made = types.ModuleType("%s_%s" % (name.lower(), file)); made.__file__ = os.path.join(HERE, file + ".py"); made.__dict__.update(given)
    if given:
        text = text.replace("import keloglan\n", "")                                         # hareket araçları bu dövüşçünün araçlarını kullanır
    exec(compile(text, made.__file__, "exec"), made.__dict__)
    return made


def kit(name, **values):
    """Yüz, beden, ten, kostüm ve toplama araçları. values: MIX, PAIR, SOLO, BODY, GROOM, COLOUR gibi ölçüler."""
    made = _load(name, "keloglan"); made.__dict__.update(values); return made


def moves(name, tools, **values):
    """Hareketleri animasyon ve montaja çevirip DA_<Ad>'a bağlayan araçlar."""
    made = _load(name, "keloglan_moves", keloglan=tools); made.__dict__.update(values); return made


def measure(name, tools):
    """Gövdeyi, iskeleti ve hareket kayıtlarını dosyaya alan araçlar (olcu_al.py)."""
    return _load(name, "olcu_al", keloglan=tools)


def build(name, tools):
    """MetaHuman'ı oyun kalitesinde derler: /Game/Arena/Fighters/<Ad>/<Ad>/BP_<Ad>. Önce yüz iskeleti ve 4K dokular istenmiş olmalı."""
    import unreal
    who = unreal.load_asset(tools.ASSET); sub = tools.hold(who); b = unreal.MetaHumanCharacterEditorBuildParameters()
    b.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED; b.pipeline_quality = unreal.MetaHumanQualityLevel.HIGH
    b.absolute_build_path = tools.HOME; b.common_folder_path = "/Game/Arena/Fighters/Ortak"; b.name_override = name; b.enable_wardrobe_item_validation = False
    sub.build_meta_human(character=who, params=b)
