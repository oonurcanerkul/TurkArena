"""Galata'nın gün batımı sahnesi için ağır geometri yardımcıları (numpy). Koordinatlar Unreal düzenindedir:
X ileri, Y sağ, Z yukarı, metre. Y, modele yazılırken aynalanır.
Köşe rengi: R taş taş ton farkı, G kir ve yosun, B kuytu gölgesi (1 açık, 0 kuytu)."""
import bpy, math, os
import numpy as np

UP = np.array([0., 0., 1.])


class Big:
    """Milyonlarca yüzü numpy dizilerinde toplar, tek seferde Blender modeline çevirir."""
    def __init__(self, name):
        self.name, self.v, self.f, self.uv, self.c, self.m, self.s, self.n, self.mats = name, [], [], [], [], [], [], 0, []

    def add(self, mat, V, F, UV, C=None, smooth=True):
        """V (n,3); F (m,4) ya da (m,3), dıştan bakınca saat yönünün tersine; UV (n,2); C (n,3)."""
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, np.int64)
        if not len(F): return
        if mat not in self.mats: self.mats.append(mat)
        W = V.copy(); W[:, 1] *= -1
        C = np.tile([.5, 0., 1.], (len(V), 1)) if C is None else np.broadcast_to(np.asarray(C, float), (len(V), 3))
        self.v.append(W); self.f.append(F[:, ::-1] + self.n); self.uv.append(np.asarray(UV, float).reshape(-1, 2)); self.c.append(C)
        self.m.append(np.full(len(F), self.mats.index(mat))); self.s.append(np.full(len(F), smooth)); self.n += len(V)

    def quads(self, mat, Q, size=1., C=None, uv=None):
        """Q (m,4,3): birbirinden ayrı düz dörtgenler; UV en geniş eksenden, metre / size."""
        Q = np.asarray(Q, float).reshape(-1, 4, 3); m = len(Q)
        if not m: return
        if uv is None:
            n = np.abs(np.cross(Q[:, 1] - Q[:, 0], Q[:, 3] - Q[:, 0])); k = n.argmax(1)
            along = np.where((k == 0)[:, None], Q[:, :, 1], Q[:, :, 0]); rise = np.where((k == 2)[:, None], Q[:, :, 1], Q[:, :, 2])
            uv = np.stack([along, rise], -1) / size
        self.add(mat, Q.reshape(-1, 3), np.arange(4 * m).reshape(-1, 4), np.asarray(uv).reshape(-1, 2), None if C is None else np.repeat(np.broadcast_to(C, (m, 3)), 4, 0), False)

    def object(self):
        V, UV, C = (np.concatenate(k) for k in (self.v, self.uv, self.c))
        loops = np.concatenate([f.ravel() for f in self.f]); size = np.concatenate([np.full(len(f), f.shape[1]) for f in self.f])
        me = bpy.data.meshes.new(self.name)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype(np.int32))
        me.polygons.add(len(size)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(size)[:-1]]).astype(np.int32))
        me.polygons.foreach_set("material_index", np.concatenate(self.m).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.concatenate(self.s))
        for name in self.mats: me.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        me.update(calc_edges=True)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[loops].astype(np.float32).ravel())
        layer = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="POINT")
        layer.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1), np.ones((len(C), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = layer
        ob = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(ob)
        return ob

    def export(self, folder):
        ob = self.object(); bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        os.makedirs(folder, exist_ok=True); path = os.path.join(os.path.abspath(folder), self.name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_tangents=False, export_apply=False, export_vertex_color="ACTIVE", export_image_format="NONE")
        tris = sum(len(f) * (f.shape[1] - 2) for f in self.f)
        print("CIKTI %s %d ucgen %.1f MB | %s" % (self.name, tris, os.path.getsize(path) / 1e6, ",".join(self.mats)), flush=True)
        me = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)


def block(nu, nv, edge=.16):
    """Taş yüzü şablonu: [-1,1]² ızgara ve onu çevreleyen etek. Döner: u, w, kenar (1 kenarda), etek (1 etekte), yüzler."""
    axis = lambda n: np.concatenate([[-1], np.linspace(-1 + edge, 1 - edge, n - 1), [1]])
    a, b = axis(nu), axis(nv); A, B = np.meshgrid(a, b, indexing="ij"); I = np.arange(A.size).reshape(A.shape)
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    ring = np.concatenate([I[:-1, 0], I[-1, :-1], I[:0:-1, -1], I[0, :0:-1]]); k = len(ring); low = A.size + np.arange(k); nxt = np.roll(np.arange(k), -1)
    skirt = np.stack([ring, low, low[nxt], ring[nxt]], -1)
    u, w = np.concatenate([A.ravel(), A.ravel()[ring]]), np.concatenate([B.ravel(), B.ravel()[ring]])
    rim = np.zeros(A.size); rim[ring] = 1
    return u, w, np.concatenate([rim, np.ones(k)]), np.concatenate([np.zeros(A.size), np.ones(k)]), np.concatenate([F, skirt])


def stones(big, mats, C, T1, T2, N, a, b, h, rng, shape=(4, 4), edge=.16, corner=.3, crown=.004, bevel=.006, rough=.002, deep=.05, size=1.5, tint=None, dirt=None, weights=None):
    """Tek tek taşlar. C merkez, T1/T2/N yerel eksenler (k,3); a, b yarı ölçü; h yüzey yüksekliği. mats: aralarından rastgele seçilir."""
    k = len(C)
    if not k: return
    u, w, rim, skirt, F = block(*shape, edge); a, b, h = (np.broadcast_to(np.asarray(q, float), (k,))[:, None] for q in (a, b, h))
    U, W = u * np.sqrt(1 - corner * w * w / 2), w * np.sqrt(1 - corner * u * u / 2)
    bump = np.zeros((k, len(u)))
    for wave in (1.7, 3.1, 5.3):                                                           # yontulmuş yüzeyin dalgası
        t, p = rng.uniform(0, 2 * math.pi, (2, k, 1)); bump += np.sin(wave * (U * np.cos(t) + W * np.sin(t)) + p) / wave
    tilt = rng.normal(0, 1, (2, k, 1)) * bevel * .45
    z = h - crown * (u * u + w * w) / 2 - bevel * rim * (1 + .6 * rng.uniform(-1, 1, (k, len(u)))) + rough * bump * (1 - .4 * rim) + tilt[0] * u + tilt[1] * w - deep * skirt
    x, y = U * a, W * b
    V = C[:, None] + T1[:, None] * x[..., None] + T2[:, None] * y[..., None] + N[:, None] * z[..., None]
    turn = rng.integers(0, 4, (k, 1)) * math.pi / 2 + rng.normal(0, .12, (k, 1)); off = rng.uniform(0, 1, (2, k, 1))
    uv = np.stack([(x * np.cos(turn) - y * np.sin(turn)) / size + off[0], (x * np.sin(turn) + y * np.cos(turn)) / size + off[1]], -1)
    tint = rng.beta(2.2, 2.2, k) if tint is None else tint; dirt = np.zeros(k) if dirt is None else dirt
    col = np.stack([np.broadcast_to(tint[:, None], z.shape), np.clip(dirt[:, None] + .25 * rim, 0, 1), np.broadcast_to(1 - .35 * rim - .55 * skirt, z.shape)], -1)
    pick = rng.choice(len(mats), k, p=weights)
    for i, mat in enumerate(mats):
        q = np.flatnonzero(pick == i)
        if len(q): big.add(mat, V[q].reshape(-1, 3), (F[None] + np.arange(len(q))[:, None, None] * len(u)).reshape(-1, 4), uv[q].reshape(-1, 2), col[q].reshape(-1, 3))


def sheet(big, mat, P, size=1., C=None, uv=None):
    """P (r,s,3) ızgara noktalarından yumuşak yüzey. UV yol uzunluğundan."""
    P = np.asarray(P, float); r, s = P.shape[:2]; I = np.arange(r * s).reshape(r, s)
    if uv is None:
        gap = lambda ax: np.concatenate([np.zeros((1, s) if ax == 0 else (r, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=2), ax)], ax).mean(1 - ax)
        uv = np.stack(np.meshgrid(gap(0) / size, gap(1) / size, indexing="ij"), -1)
    big.add(mat, P.reshape(-1, 3), np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4), uv.reshape(-1, 2), None if C is None else np.asarray(C).reshape(-1, 3))


def profile(big, mat, path, prof, size=1., close=False, out=None, C=None, flip=False):
    """Silme: prof [(dışa, yukarı)...] kesitini path (n,3) boyunca, köşelerde gönyeli yürütür. Kesit kenarları keskin kalır."""
    P = np.asarray(path, float); n = len(P)
    d = np.diff(np.concatenate([P, P[:1]]) if close else P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.cross(d, UP); before = np.concatenate([side[-1:] if close else side[:1], side[: n - 1] if not close else side[:-1]]); after = side if close else np.concatenate([side, side[-1:]])
    miter = before + after; miter /= np.maximum(1e-6, (miter * after).sum(1))[:, None]
    if flip: miter = -miter
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([P, P[:1]]) if close else P, axis=0), axis=1))]); q = np.asarray(prof, float); down = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    count = n if close else n - 1; Q, T = [], []
    for i in range(count):
        j = (i + 1) % n
        for e in range(len(q) - 1):
            pt = lambda k, m: P[k] + miter[k] * q[m, 0] + UP * q[m, 1]
            quad = [pt(i, e), pt(j, e), pt(j, e + 1), pt(i, e + 1)]; tex = [(run[i], down[e]), (run[i + 1], down[e]), (run[i + 1], down[e + 1]), (run[i], down[e + 1])]
            Q.append(quad[::-1] if flip else quad); T.append(tex[::-1] if flip else tex)
    big.quads(mat, Q, size, C, np.asarray(T) / size)


def tube(big, mat, pts, r, seg=8, size=1., close=False, C=None):
    P = np.asarray(pts, float); n = len(P); R = np.broadcast_to(np.asarray(r, float), (n,))
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0) if close else np.gradient(P, axis=0); t /= np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]
    up = UP if abs(t[0] @ UP) < .9 else np.array([1., 0, 0]); rings = []
    for i in range(n):
        up = up - t[i] * (up @ t[i]); up /= np.linalg.norm(up); w = np.cross(t[i], up); a = np.linspace(0, 2 * math.pi, seg + 1)
        rings.append(P[i] + R[i] * (np.cos(a)[:, None] * up + np.sin(a)[:, None] * w))
    if close: rings.append(rings[0])
    sheet(big, mat, np.asarray(rings)[:, ::-1], size, C)
    if not close:
        for ring, way in ((rings[0], 1), (rings[-1], -1)):
            big.add(mat, np.concatenate([[ring[:-1].mean(0)], ring[:-1]]), [(0, 1 + (k + 1) % seg, 1 + k)[::-way] for k in range(seg)], np.zeros((seg + 1, 2)), C, False)


def lathe(big, mat, c, prof, seg=48, size=1., start=0., sweep=360., C=None, smooth=True):
    """prof: aşağıdan yukarı (yarıçap, yükseklik)."""
    q = np.asarray(prof, float); a = np.radians(start + sweep * np.arange(seg + 1) / seg)
    P = np.stack([np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full_like(a, c[2] + z)], -1) for r, z in q])
    if smooth: sheet(big, mat, P.transpose(1, 0, 2), size, C)
    else:
        for i in range(len(q) - 1): sheet(big, mat, P[i:i + 2].transpose(1, 0, 2), size, C)


def frame(turn, at=(0, 0, 0)):
    """Yerel -> sahne dönüşümü üretir. turn derece."""
    a = math.radians(turn); M = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return lambda p: np.asarray(p, float) @ M + np.asarray(at, float)


def boxes(big, mat, centers, sizes, place=None, size=1., C=None, bevel=0.):
    """Kutular; bevel verilirse kenarlar pahlanır (ışığı yakalar)."""
    c = np.asarray(centers, float).reshape(-1, 3); s = np.broadcast_to(np.asarray(sizes, float).reshape(-1, 3), c.shape) / 2
    faces, b = [], min(bevel, s.min() * .8) if bevel else 0.
    for ax in range(3):
        p, q = (ax + 1) % 3, (ax + 2) % 3
        for way in (1, -1):
            corners = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = np.zeros_like(c); k[:, ax] = way * s[:, ax]; k[:, p] = i * (s[:, p] - b); k[:, q] = j * (s[:, q] - b); corners.append(c + k)
            faces.append(np.stack(corners if way > 0 else corners[::-1], 1))
            if b:                                                                          # komşu yüzle arasındaki pah
                for i in (1, -1):
                    e = []
                    for j, near in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                        k = np.zeros_like(c); k[:, ax] = way * (s[:, ax] - (b if near else 0)); k[:, p] = i * (s[:, p] - (0 if near else b)); k[:, q] = j * (s[:, q] - b); e.append(c + k)
                    faces.append(np.stack(e if way * i < 0 else e[::-1], 1))
    Q = np.concatenate(faces); Q = Q if place is None else place(Q)
    big.quads(mat, Q, size, C)
