"""Arayüz atlasını (Art/Menu/doku/T_Arayuz.png) oyuna alır. Üretim: Art/Menu/atlas.ps1. Editörde: import arayuz; arayuz.load()"""
import os

import unreal

HOME = "/Game/Arena/Ui"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path=os.path.join(ROOT, "Art", "Menu", "doku", "T_Arayuz.png")):
    task = unreal.AssetImportTask()
    for k, v in dict(filename=path, destination_path=HOME, destination_name="T_Arayuz", automated=True, replace_existing=True, save=False).items(): task.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]); t = unreal.EditorAssetLibrary.load_asset(HOME + "/T_Arayuz")
    # sıkıştırılmaz: ince harfler ve haleler bozulmasın; boyu küçültülmez: atlas 2048'den uzundur
    for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, max_texture_size=0, never_stream=True, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items(): t.set_editor_property(k, v)
    unreal.EditorAssetLibrary.save_loaded_asset(t)
    return t.blueprint_get_size_x(), t.blueprint_get_size_y()