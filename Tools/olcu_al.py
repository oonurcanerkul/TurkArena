"""Keloğlan'ın gövdesini, iskeletini ve hazır hareket kayıtlarını açık editörden dosyaya alır; Art/tailor.py ile Art/moves.py bunları okur.
Son hali Art/ara klasöründe durur, yalnız yüz ya da beden değişince yeniden gerekir.
Editörün Python'unda: import olcu_al; olcu_al.body(klasör); olcu_al.skeleton(klasör); olcu_al.motions(klasör)
Sonra: blender -b --factory-startup -P Art/govde_oku.py -- klasör   (body.fbx ve face.fbx'ten govde.npz çıkarır)
motions() Epic mankeninin kayıtlarını ister: önce motorun Templates/TemplateResources/High/Characters/Content/Mannequins klasörü
Content/Characters altına kopyalanır, iş bitince silinir."""
import json
import os

import unreal

import keloglan

ROOT = keloglan.HOME + "/Keloglan"
MH = "/Game/Arena/Fighters/Ortak/Female/Medium/NormalWeight/Body/metahuman_base_skel"
MANNY = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
CLIPS = "/Game/Characters/Mannequins/Anims/"
FIRST = ["Unarmed/MM_Idle", "Unarmed/Attack/MM_Attack_01", "Unarmed/Attack/MM_Attack_02", "Unarmed/Attack/MM_Attack_03", "Unarmed/Attack/MM_ChargedAttack", "Unarmed/Jump/MM_Dash", "Unarmed/Jump/MM_Land", "Rifle/MF_Rifle_Idle_ADS"] + ["Rifle/Walk/MF_Rifle_Walk_" + d for d in ("Fwd", "Bwd", "Left", "Right")] + ["Unarmed/Walk/MF_Unarmed_Walk_" + d for d in ("Fwd", "Bwd", "Left", "Right")] + ["Rifle/HitReact/MM_HitReact_" + d for d in ("Front_Lgt_01", "Front_Med_01", "Front_Med_02", "Front_Hvy_01", "Back_Med_01")] + ["Death/MM_Death_" + d for d in ("Front_01", "Front_02", "Front_03", "Back_01")]
SECOND = ["Rifle/Jog/MF_Rifle_Jog_" + d for d in ("Fwd", "Bwd", "Left", "Right")] + ["Unarmed/Jog/MF_Unarmed_Jog_" + d for d in ("Fwd", "Bwd", "Left", "Right")]


def body(folder):
    """Beden ve yüz modelini FBX olarak yazar."""
    done = {}
    for kind, name in (("Body", "body"), ("Face", "face")):
        task = unreal.AssetExportTask(); task.object = unreal.load_asset(ROOT + "/%s/SKM_MHC_Keloglan_%sMesh" % (kind, kind)); task.filename = os.path.join(folder, name + ".fbx")
        task.automated = True; task.prompt = False; task.replace_identical = True; task.exporter = unreal.SkeletalMeshExporterFBX()
        option = unreal.FbxExportOption(); option.level_of_detail = False; option.collision = False; option.export_morph_targets = False; option.vertex_color = True; task.options = option
        done[name] = unreal.Exporter.run_asset_export_task(task)
    return done


def skeleton(folder):
    """Bütün kemikleri yerel ve dünya dönüşümleriyle yazar."""
    mesh = unreal.new_object(unreal.DynamicMesh); source = unreal.load_asset(ROOT + "/Body/SKM_MHC_Keloglan_BodyMesh")
    unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    got = unreal.GeometryScript_BoneWeights.get_all_bones_info(mesh); got = got[-1] if isinstance(got, tuple) else got
    flat = lambda t: [t.translation.x, t.translation.y, t.translation.z, t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w]
    with open(os.path.join(folder, "iskelet.json"), "w") as f:
        json.dump([[str(b.name), int(b.parent_index), flat(b.local_transform), flat(b.world_transform)] for b in got], f)
    return len(got)


def main(n):
    return n in ("root", "pelvis", "neck_01", "neck_02", "head") or n.startswith("spine_0") or any(n == b + s for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball") for s in ("_l", "_r")) or (n.split("_")[0] in ("thumb", "index", "middle", "ring", "pinky") and n[-2:] in ("_l", "_r") and "half" not in n and "bulge" not in n and "side" not in n and "palm" not in n and "dip" not in n and "pip" not in n and "mcp" not in n)


def flat7(t):
    p, q = t.translation, t.rotation
    return [round(v, 6) for v in (p.x, p.y, p.z, q.x, q.y, q.z, q.w)]


def motions(folder):
    """Hareket kayıtlarını saniyede 30 kare, kemik kemik yazar."""
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game/Characters"], True)
    pose_of, clip_of, space = unreal.AnimPoseExtensions, unreal.AnimationLibrary, unreal.AnimPoseSpaces; rigs, lost = {}, []
    for key, path in (("mh", MH), ("manny", MANNY)):
        pose = pose_of.get_reference_pose(unreal.load_asset(path)); names = [n for n in (str(b) for b in pose_of.get_bone_names(pose)) if main(n)]
        rigs[key] = {"names": names, "local": [flat7(pose_of.get_ref_bone_pose(pose, n, space.LOCAL)) for n in names], "world": [flat7(pose_of.get_ref_bone_pose(pose, n, space.WORLD)) for n in names]}
    calm = ["/MetaHumanCharacter/Optional/Animation/UEFNAnimPreset/Locomotion/AS_MH_Neutral_Stand_Idle_Loop"]
    for name, paths in (("hareket.json", [CLIPS + w for w in FIRST] + calm), ("hareket2.json", [CLIPS + w for w in SECOND])):
        data = dict(rigs, clips={})
        for path in paths:
            seq = unreal.load_asset(path)
            if not seq:
                lost.append(path); continue
            kind = "mh" if "MetaHuman" in path else "manny"; length = seq.get_play_length(); count = min(max(2, int(round(length * 30)) + 1), 260); bones = [unreal.Name(b) for b in rigs[kind]["names"]]
            data["clips"][path.split("/")[-1]] = {"kind": kind, "dur": length, "frames": [[v for t in clip_of.get_bone_poses_for_time(seq, bones, min(length, i / 30.0), False) for v in flat7(t)] for i in range(count)]}
        with open(os.path.join(folder, name), "w") as f:
            json.dump(data, f)
    return {"eksik": lost}
