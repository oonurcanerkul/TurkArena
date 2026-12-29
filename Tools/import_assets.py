"""Import klasöründeki modelleri ve sesleri /Game/Arena altına aktarır. Unreal editörünün Python'uyla çalışır.
Daha önce aktarılanlar atlanır; hepsini yenilemek için TURKARENA_YENILE=1 ortam değişkenini ver."""
import os
import unreal

ROOT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Import")
FORCE = os.environ.get("TURKARENA_YENILE") == "1"
LIB = getattr(unreal, "EditorAssetLibrary", None) or unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)   # ikisinin yöntem adları aynı
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
failed, done, kept = [], 0, 0


def bring(path, folder, name):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", folder)
    if name:
        task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    TOOLS.import_asset_tasks([task])


for group in ("Props", "Places", "Sounds"):
    source = os.path.join(ROOT, group)
    for file in sorted(os.listdir(source)):
        name, kind = os.path.splitext(file)
        if kind not in (".glb", ".wav"):
            continue
        target = "/Game/Arena/%s/%s" % (group, name)      # oyunun aradığı yol
        if LIB.does_asset_exist(target) and not FORCE:
            kept += 1
            continue
        try:
            path = os.path.join(source, file)
            if kind == ".wav":
                bring(path, "/Game/Arena/Sounds", name)
                if name.startswith(("Amb", "MenuMuzik")) and LIB.does_asset_exist(target):
                    sound = LIB.load_asset(target)
                    sound.set_editor_property("looping", True)
                    LIB.save_loaded_asset(sound)
            else:                                          # doku ve malzemeler kendi klasöründe kalır, model beklenen ada taşınır
                parts = "/Game/Arena/Source/%s" % name
                bring(path, parts, "")
                meshes = [a for a in LIB.list_assets(parts, True, False) if isinstance(LIB.load_asset(a), unreal.StaticMesh)]
                if len(meshes) != 1:
                    raise RuntimeError("%d model bulundu, 1 bekleniyordu" % len(meshes))
                if LIB.does_asset_exist(target):
                    LIB.delete_asset(target)
                if not LIB.rename_asset(meshes[0].split(".")[0], target):
                    raise RuntimeError("model tasinamadi")
            if not LIB.does_asset_exist(target):
                raise RuntimeError("aktarim sonuc vermedi")
            done += 1
            unreal.log("TURKARENA aktarildi: " + target)
        except Exception as error:                         # biri bozulursa diğerleri yine gelsin
            failed.append(name)
            unreal.log_error("TURKARENA HATA %s: %s" % (name, error))

# Aktarılan malzemelerde Nanite ve çoklu kopya izni kapalı gelir. Unreal oyun sırasında bu izni kendisi vermez;
# modeli kaba yedeğiyle (Galata'da 58 bin yerine 1750 üçgen), çoğaltılan eşyayı da varsayılan malzemeyle çizer.
try:
    EDIT = unreal.MaterialEditingLibrary
    for path in LIB.list_assets("/Game/Arena/Source", True, False):
        if str(LIB.find_asset_data(path).asset_class_path.asset_name) != "MaterialInstanceConstant":
            continue
        material = LIB.load_asset(path)
        for usage in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):
            if not EDIT.has_material_usage(material, usage):
                EDIT.set_material_usage_override(material, usage)
            if not EDIT.has_material_usage(material, usage):
                raise RuntimeError("%s icin %s verilemedi" % (material.get_name(), usage))
except Exception as error:
    failed.append("malzeme izinleri")
    unreal.log_error("TURKARENA HATA malzeme izinleri: %s" % error)

LIB.save_directory("/Game/Arena", False, True)
unreal.log("TURKARENA SONUC: %d yeni, %d zaten var, %d hatali %s" % (done, kept, len(failed), failed))
