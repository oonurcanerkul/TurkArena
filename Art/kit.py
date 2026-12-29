"""Blender yardımcıları. Koordinatlar Unreal düzenindedir (X ileri, Y sağ, Z yukarı, metre); Y dışa aktarırken aynalanır."""
import bpy, os, math
from math import sin, cos, pi, radians

TEX = os.environ.get("ARENA_TEX", "Textures")
TILE = dict(cobble=6, ashlar=6, plaster_ochre=4, plaster_rose=4, plaster_grey=4, wood=2, trim=2, iron=1, lead=1, bark=.5, leather=.3, linen=.2, steel=1, copper=1, brass=1, kilim=1.6, iznik=1, seljuk=1, hewn=1)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color=None, rough=.5, metal=0., glow=0.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; b = t.nodes["Principled BSDF"]
    if color:
        b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if glow: b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = glow
        return m
    def image(kind, space):
        n = t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.abspath(f"{TEX}/{name}_{kind}.jpg"), check_existing=True); n.image.colorspace_settings.name = space; return n
    t.links.new(image("color", "sRGB").outputs[0], b.inputs["Base Color"])
    n = t.nodes.new("ShaderNodeNormalMap"); t.links.new(image("normal", "Non-Color").outputs[0], n.inputs["Color"]); t.links.new(n.outputs[0], b.inputs["Normal"])
    s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(image("orm", "Non-Color").outputs[0], s.inputs[0])
    t.links.new(s.outputs["Green"], b.inputs["Roughness"]); t.links.new(s.outputs["Blue"], b.inputs["Metallic"])
    return m


class Mesh:
    """Tek parça modele yüz biriktirir. Dönüş: `turn` derece, `at` taşıma; iç içe kullanım için `frame`."""
    def __init__(self): self.v, self.f, self.uv, self.mat, self.names = [], [], [], [], []; self.frame = (0., (0., 0., 0.))

    def move(self, turn=0., at=(0, 0, 0)): self.frame = (radians(turn), at); return self

    def place(self, p):
        a, o = self.frame; x, y, z = p
        return (o[0] + x * cos(a) - y * sin(a), o[1] + x * sin(a) + y * cos(a), o[2] + z)

    def face(self, mat, pts, uv=None):
        """Köşeler dıştan bakınca saat yönünün tersine (sağ el, aynalanmadan önceki düzen)."""
        if mat not in self.names: self.names.append(mat)
        if uv is None:
            a, b, c = pts[0], pts[1], pts[2]
            u = [b[i] - a[i] for i in range(3)]; w = [c[i] - b[i] for i in range(3)]
            n = [abs(u[1] * w[2] - u[2] * w[1]), abs(u[2] * w[0] - u[0] * w[2]), abs(u[0] * w[1] - u[1] * w[0])]
            k = n.index(max(n)); s = TILE.get(mat, 1)
            o = self.frame[1]; shift = (o[0] * .37 + o[1] * .53)
            uv = [((p[1] + shift) / s, p[2] / s) if k == 0 else ((p[0] + shift) / s, p[2] / s) if k == 1 else (p[0] / s, p[1] / s) for p in pts]
        q = [self.place(p) for p in pts]
        i = len(self.v); self.v += [(x, -y, z) for x, y, z in q]
        self.f.append(tuple(range(i + len(q) - 1, i - 1, -1))); self.uv += list(reversed(uv)); self.mat.append(self.names.index(mat))

    def box(self, mat, c, s):
        (x, y, z), (a, b, h) = c, (s[0] / 2, s[1] / 2, s[2] / 2)
        P = lambda i, j, k: (x + i * a, y + j * b, z + k * h)
        for q in ([(1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)], [(-1,1,-1),(-1,-1,-1),(-1,-1,1),(-1,1,1)], [(1,1,-1),(-1,1,-1),(-1,1,1),(1,1,1)],
                  [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)], [(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)], [(-1,1,-1),(1,1,-1),(1,-1,-1),(-1,-1,-1)]):
            self.face(mat, [P(*k) for k in q])

    def lathe(self, mat, c, prof, seg=24, start=0., sweep=360.):
        """prof: aşağıdan yukarı (yarıçap, yükseklik)."""
        s = TILE.get(mat, 1); R = max(r for r, _ in prof); wrap = max(1, round(2 * pi * R / s)) if sweep == 360 else 2 * pi * R / s * sweep / 360
        d = [0.]
        for (a, b), (e, g) in zip(prof, prof[1:]): d.append(d[-1] + math.hypot(e - a, g - b))
        for i in range(seg):
            t0, t1 = [radians(start + sweep * k / seg) for k in (i, i + 1)]
            for j in range(len(prof) - 1):
                (r0, z0), (r1, z1) = prof[j], prof[j + 1]
                P = lambda r, z, t: (c[0] + r * cos(t), c[1] + r * sin(t), c[2] + z)
                q = [(P(r0, z0, t0), (i / seg * wrap, d[j] / s)), (P(r0, z0, t1), ((i + 1) / seg * wrap, d[j] / s)), (P(r1, z1, t1), ((i + 1) / seg * wrap, d[j + 1] / s)), (P(r1, z1, t0), (i / seg * wrap, d[j + 1] / s))]
                if r0 < 1e-5: q.pop(1)
                elif r1 < 1e-5: q.pop(2)
                self.face(mat, [a for a, _ in q], [b for _, b in q])

    def tube(self, mat, pts, r, seg=8, close=False):
        """Noktalar boyunca boru; r sayı ya da nokta başına liste."""
        from mathutils import Vector as V
        P = [V(p) for p in pts]; n = len(P); R = r if isinstance(r, (list, tuple)) else [r] * n; s = TILE.get(mat, 1)
        rings, up, dist = [], None, [0.]
        for i in range(n):
            t = ((P[(i + 1) % n] - P[i - 1]) if close else (P[min(i + 1, n - 1)] - P[max(i - 1, 0)])).normalized()
            up = (V((0, 0, 1)) if abs(t.z) < .9 else V((1, 0, 0))) if up is None else up
            up = (up - t * up.dot(t)).normalized(); w = t.cross(up)
            rings.append([P[i] + (up * cos(2 * pi * k / seg) + w * sin(2 * pi * k / seg)) * R[i] for k in range(seg)])
            if i: dist.append(dist[-1] + (P[i] - P[i - 1]).length)
        for i in range(n if close else n - 1):
            a, b = rings[i], rings[(i + 1) % n]; da, db = dist[i] / s, (dist[i + 1] if i + 1 < n else dist[i] + .1) / s
            for k in range(seg):
                m = (k + 1) % seg; ua, ub = k / seg * 2 * pi * R[i] / s, (k + 1) / seg * 2 * pi * R[i] / s
                self.face(mat, [tuple(a[k]), tuple(a[m]), tuple(b[m]), tuple(b[k])], [(ua, da), (ub, da), (ub, db), (ua, db)])
        if not close:
            self.face(mat, [tuple(p) for p in reversed(rings[0])], [(0, 0)] * seg); self.face(mat, [tuple(p) for p in rings[-1]], [(0, 0)] * seg)

    def object(self, name, smooth=32):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f)
        for n in self.names: me.materials.append(bpy.data.materials[n] if n in bpy.data.materials else material(n))
        me.polygons.foreach_set("material_index", self.mat)
        layer = me.uv_layers.new(name="UVMap"); layer.data.foreach_set("uv", [k for p in self.uv for k in p])
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        import bmesh
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(me); b.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=radians(smooth)); me.validate(); return ob


def export(ob, path):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), export_format="GLB", use_selection=True, export_image_format="JPEG", export_image_quality=80, export_tangents=False, export_apply=True)
    print(path, len(ob.data.polygons), "yüz", round(os.path.getsize(path) / 1e6, 1), "MB", flush=True)


def lamp(at, color, watt, size=.12):
    d = bpy.data.lights.new("L", "POINT"); d.energy = watt; d.color = color; d.shadow_soft_size = size
    o = bpy.data.objects.new("L", d); o.location = (at[0], -at[1], at[2]); bpy.context.collection.objects.link(o)


def shoot(path, eye, look, lens=24, size=(1280, 720), samples=40, exposure=0., world=(.01, .014, .03), power=1.):
    from mathutils import Vector as V
    s = bpy.context.scene
    if not s.world: s.world = bpy.data.worlds.new("W")
    s.world.use_nodes = True; bg = s.world.node_tree.nodes.get("Background") or s.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*world, 1); bg.inputs[1].default_value = power
    c = bpy.data.cameras.new("C"); c.lens = lens; o = bpy.data.objects.new("C", c); s.collection.objects.link(o)
    a, b = V((eye[0], -eye[1], eye[2])), V((look[0], -look[1], look[2])); o.location = a; o.rotation_euler = (b - a).to_track_quat("-Z", "Y").to_euler(); s.camera = o
    s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.cycles.sample_clamp_indirect = 3
    s.render.resolution_x, s.render.resolution_y = size; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"; s.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)
