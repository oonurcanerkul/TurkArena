"""Karakter kartlarının yüzlerini (Art/Ui/T_Yuz_*.png) arayüz dokusu olarak alır. Çekim: Tests/oyun/portre.py, kesim: Tools/yuzler.ps1. Editörde: import yuzler; yuzler.load()"""
import glob
import os

import unreal

HOME = "/Game/Arena/Ui"


def load(folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "Ui")):
    tools, lib, done = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, []
    for path in sorted(glob.glob(os.path.join(folder, "T_Yuz_*.png"))):
        name = os.path.splitext(os.path.basename(path))[0]; task = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.abspath(path), destination_path=HOME, destination_name=name, automated=True, replace_existing=True, save=False).items(): task.set_editor_property(k, v)
        tools.import_asset_tasks([task]); t = lib.load_asset(HOME + "/" + name)
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, never_stream=True).items(): t.set_editor_property(k, v)
        lib.save_loaded_asset(t); done.append((name, t.blueprint_get_size_x()))
    return done