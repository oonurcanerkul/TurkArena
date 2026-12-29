"""Editörden alınan body.fbx ve face.fbx'i terzinin okuduğu govde.npz'ye çevirir (Tools/olcu_al.py body() yazar).
Kullanım: blender -b --factory-startup -P Art/govde_oku.py -- <klasör>"""
import bpy, sys, json
import numpy as np
folder = sys.argv[sys.argv.index("--") + 1]; keep = {}
for name in ("body", "face"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.wm.fbx_import(filepath=folder + "/%s.fbx" % name)
    except Exception as e:
        print("yeni aktarici olmadi", e); bpy.ops.import_scene.fbx(filepath=folder + "/%s.fbx" % name)
    bpy.context.view_layer.update()
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None); V, F, M, n = [], [], [], 0
    for ob in bpy.data.objects:
        if ob.type != "MESH": continue
        me = ob.data; me.calc_loop_triangles(); W = np.array(ob.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); mi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("material_index", mi)
        print("MESH", name, ob.name, len(co), len(mi), co.min(0).round(3), co.max(0).round(3), [m.name for m in me.materials][:12], "uv", [u.name for u in me.uv_layers], "renk", [c.name for c in me.color_attributes])
        V.append(co); F.append(t.reshape(-1, 3) + n); M.append(mi); n += len(co)
    print('MATRIS', name, np.array(arm.matrix_world).round(3).tolist(), [np.array(o.matrix_world).round(3).tolist() for o in bpy.data.objects if o.type == 'MESH'][:1])
    V = np.concatenate(V); V[:, 1] *= -1; keep[name + "_v"] = V; keep[name + "_f"] = np.concatenate(F)[:, ::-1]; keep[name + "_m"] = np.concatenate(M)
    W = np.array(arm.matrix_world); bones = {b.name: [round(float(q), 4) for q in ((W[:3, :3] @ np.array(b.head_local) + W[:3, 3]) * [1, -1, 1])] for b in arm.data.bones}; keep[name + "_b"] = json.dumps(bones)
    print("KEMIK", name, len(bones), {k: bones[k] for k in ("pelvis", "spine_01", "spine_03", "spine_05", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "thigh_l", "calf_l", "foot_l", "ball_l") if k in bones})
for name in ('body', 'face'):
    V = keep[name + '_v']; b = json.loads(keep[name + '_b']); print('KONTROL', name, 'one bakan uc', V[V[:, 1].argmax()].round(3), 'arka', V[V[:, 1].argmin()].round(3), 'sol el', b.get('hand_l'), 'en yakin', V[np.linalg.norm(V - np.array(b['hand_l' if name == 'body' else 'head']), axis=1).argmin()].round(3))
np.savez(folder + "/govde.npz", **keep)
