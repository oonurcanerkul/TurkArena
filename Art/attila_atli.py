# Attila golge atlisi binici ureticisi (Blender 5.3, numpy + bpy)

import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector


# --- Genel geometri yardimcilari ---

def _norm(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-8 else np.array([0.0, 0.0, 1.0], dtype=np.float64)


def _parallel_frames(pts):
    """Egri boyunca burkulmasiz yerel cerceve (n, b, t) uretir."""
    pts = np.asarray(pts, dtype=np.float64)
    m = len(pts)
    tangents = np.zeros((m, 3), dtype=np.float64)
    tangents[0] = _norm(pts[1] - pts[0])
    tangents[-1] = _norm(pts[-1] - pts[-2])
    for i in range(1, m - 1):
        tangents[i] = _norm(pts[i + 1] - pts[i - 1])

    normals = np.zeros((m, 3), dtype=np.float64)
    binormals = np.zeros((m, 3), dtype=np.float64)
    ref = np.array([0.0, 0.0, 1.0]) if abs(tangents[0, 2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    normals[0] = _norm(np.cross(tangents[0], ref))
    binormals[0] = np.cross(tangents[0], normals[0])

    for i in range(1, m):
        ti = tangents[i]
        proj = normals[i - 1] - np.dot(normals[i - 1], ti) * ti
        if np.linalg.norm(proj) < 1e-6:
            r = np.array([0.0, 0.0, 1.0]) if abs(ti[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
            normals[i] = _norm(np.cross(ti, r))
        else:
            normals[i] = _norm(proj)
        binormals[i] = np.cross(ti, normals[i])
    return normals, binormals, tangents


def add_loft_tube(bm, pts, rx, ry=None, segs=14, cap_start=True, cap_end=True, bump_fn=None):
    """Verilen 3B egri boyunca kapali boru agi ekler."""
    pts = np.asarray(pts, dtype=np.float64)
    m = len(pts)
    rx = np.broadcast_to(np.asarray(rx, dtype=np.float64), (m,))
    ry = rx if ry is None else np.broadcast_to(np.asarray(ry, dtype=np.float64), (m,))
    normals, binormals, _ = _parallel_frames(pts)

    angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    rings = []
    for i in range(m):
        ring = []
        a_x = max(float(rx[i]), 0.0015)
        a_y = max(float(ry[i]), 0.0015)
        for j, ang in enumerate(angles):
            scale = 1.0 if bump_fn is None else float(bump_fn(i, m, ang))
            ca, sa = math.cos(ang), math.sin(ang)
            pos = pts[i] + (a_x * scale * ca) * normals[i] + (a_y * scale * sa) * binormals[i]
            ring.append(bm.verts.new((float(pos[0]), float(pos[1]), float(pos[2]))))
        rings.append(ring)

    for i in range(m - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if cap_start:
        c0 = bm.verts.new((float(pts[0, 0]), float(pts[0, 1]), float(pts[0, 2])))
        r0 = rings[0]
        for j in range(segs):
            bm.faces.new((c0, r0[(j + 1) % segs], r0[j]))

    if cap_end:
        c1 = bm.verts.new((float(pts[-1, 0]), float(pts[-1, 1]), float(pts[-1, 2])))
        r1 = rings[-1]
        for j in range(segs):
            bm.faces.new((c1, r1[j], r1[(j + 1) % segs]))


def add_ellipsoid(bm, center, radii, rot_euler=(0.0, 0.0, 0.0), u_seg=14, v_seg=10, deform_fn=None):
    """Kapali elipsoit ekler; istege bagli yerel bicimlendirme uygular."""
    cx, cy, cz = center
    rx, ry, rz = radii
    rot = Euler(rot_euler, "XYZ").to_matrix()

    def make_v(px, py, pz):
        if deform_fn is not None:
            px, py, pz = deform_fn(px, py, pz)
        w = rot @ Vector((px * rx, py * ry, pz * rz)) + Vector((cx, cy, cz))
        return bm.verts.new(w)

    south = make_v(0.0, 0.0, -1.0)
    north = make_v(0.0, 0.0, 1.0)
    rings = []
    for iv in range(1, v_seg):
        phi = -0.5 * math.pi + math.pi * (iv / v_seg)
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for iu in range(u_seg):
            th = 2.0 * math.pi * (iu / u_seg)
            ring.append(make_v(cp * math.cos(th), cp * math.sin(th), sp))
        rings.append(ring)

    for iu in range(u_seg):
        inext = (iu + 1) % u_seg
        bm.faces.new((south, rings[0][inext], rings[0][iu]))
    for iv in range(len(rings) - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(u_seg):
            inext = (iu + 1) % u_seg
            bm.faces.new((r0[iu], r0[inext], r1[inext], r1[iu]))
    top = rings[-1]
    for iu in range(u_seg):
        inext = (iu + 1) % u_seg
        bm.faces.new((north, top[iu], top[inext]))


def add_ribbon(bm, pts, width, thickness, segs=6):
    """Egri boyunca kapali yassi kayis ekler."""
    pts = np.asarray(pts, dtype=np.float64)
    m = len(pts)
    normals, binormals, _ = _parallel_frames(pts)
    angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    rings = []
    hw, ht = 0.5 * width, 0.5 * thickness
    for i in range(m):
        ring = []
        for ang in angles:
            pos = pts[i] + (hw * math.cos(ang)) * normals[i] + (ht * math.sin(ang)) * binormals[i]
            ring.append(bm.verts.new((float(pos[0]), float(pos[1]), float(pos[2]))))
        rings.append(ring)

    for i in range(m - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    c0 = bm.verts.new(tuple(float(v) for v in pts[0]))
    c1 = bm.verts.new(tuple(float(v) for v in pts[-1]))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c0, rings[0][jn], rings[0][j]))
        bm.faces.new((c1, rings[-1][j], rings[-1][jn]))


def add_closed_shell_grid(bm, grid_pts, thickness):
    """(nu+1, nv+1, 3) yuzeyini kalinlikli iki yuzlu kapali kabuga cevirir."""
    nu1, nv1, _ = grid_pts.shape
    nu, nv = nu1 - 1, nv1 - 1
    normals = np.zeros_like(grid_pts)
    for i in range(nu1):
        i0, i1 = max(0, i - 1), min(nu, i + 1)
        for j in range(nv1):
            j0, j1 = max(0, j - 1), min(nv, j + 1)
            du = grid_pts[i1, j] - grid_pts[i0, j]
            dv = grid_pts[i, j1] - grid_pts[i, j0]
            normals[i, j] = _norm(np.cross(du, dv))

    ht = 0.5 * thickness
    top_p = grid_pts + ht * normals
    bot_p = grid_pts - ht * normals

    vt = [[bm.verts.new(tuple(float(c) for c in top_p[i, j])) for j in range(nv1)] for i in range(nu1)]
    vb = [[bm.verts.new(tuple(float(c) for c in bot_p[i, j])) for j in range(nv1)] for i in range(nu1)]

    # Ust ve alt yuzeyler
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((vt[i][j], vt[i + 1][j], vt[i + 1][j + 1], vt[i][j + 1]))
            bm.faces.new((vb[i][j], vb[i][j + 1], vb[i + 1][j + 1], vb[i + 1][j]))

    # Dort kenar dikisi
    for j in range(nv):
        bm.faces.new((vt[0][j], vt[0][j + 1], vb[0][j + 1], vb[0][j]))
        bm.faces.new((vt[nu][j + 1], vt[nu][j], vb[nu][j], vb[nu][j + 1]))
    for i in range(nu):
        bm.faces.new((vt[i + 1][0], vt[i][0], vb[i][0], vb[i + 1][0]))
        bm.faces.new((vt[i][nv], vt[i + 1][nv], vb[i + 1][nv], vb[i][nv]))


def add_closed_ring_tube(bm, pts, r_x, r_y=None, segs=8):
    """Kapali halka boyunca boru ekler (uzengi ve dizgin halkalari)."""
    pts = np.asarray(pts, dtype=np.float64)
    m = len(pts)
    r_x = np.broadcast_to(np.asarray(r_x, dtype=np.float64), (m,))
    r_y = r_x if r_y is None else np.broadcast_to(np.asarray(r_y, dtype=np.float64), (m,))

    tangents = np.zeros((m, 3), dtype=np.float64)
    for i in range(m):
        tangents[i] = _norm(pts[(i + 1) % m] - pts[(i - 1) % m])

    center = pts.mean(axis=0)
    angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    rings = []
    for i in range(m):
        ti = tangents[i]
        out = pts[i] - center
        out = out - np.dot(out, ti) * ti
        ni = _norm(out)
        bi = np.cross(ti, ni)
        ring = []
        for ang in angles:
            pos = pts[i] + (r_x[i] * math.cos(ang)) * ni + (r_y[i] * math.sin(ang)) * bi
            ring.append(bm.verts.new((float(pos[0]), float(pos[1]), float(pos[2]))))
        rings.append(ring)

    for i in range(m):
        r0, r1 = rings[i], rings[(i + 1) % m]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))


def _sample_bezier(p0, p1, p2, n):
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2 = np.asarray(p0), np.asarray(p1), np.asarray(p2)
    return ((1.0 - t) ** 2) * p0 + 2.0 * (1.0 - t) * t * p1 + (t ** 2) * p2


def _sample_cubic(p0, p1, p2, p3, n):
    t = np.linspace(0.0, 1.0, n)[:, None]
    u = 1.0 - t
    return (
        (u ** 3) * np.asarray(p0)
        + 3.0 * (u ** 2) * t * np.asarray(p1)
        + 3.0 * u * (t ** 2) * np.asarray(p2)
        + (t ** 3) * np.asarray(p3)
    )


# --- At govdesi ve pelerin referans fonksiyonlari ---

def horse_barrel_point(y, theta, offset=0.0):
    """Atin elips kesitli govde yuzeyindeki noktayi dondurur."""
    # Y=0'da genislik 0.62 (rx=0.31), yukseklik 0.72 (rz=0.36), eksen z=1.26; sirt y=0'da 1.60'a iner
    taper = 1.0 - 0.05 * min(1.0, (y / 0.55) ** 2)
    rx = 0.31 * taper + offset
    rz = 0.36 * taper + offset
    dip = 0.02 * math.exp(-((y / 0.24) ** 2)) * max(0.0, math.cos(theta))
    x = rx * math.sin(theta)
    z = 1.26 + rz * math.cos(theta) - dip
    return np.array([x, y, z], dtype=np.float64)


def build_cloak_grid(rng, nu=24, nv=22):
    """Ruzgarda y=-0.95'e kadar ucan, dalgali ve yirtik kenarli pelerin yuzeyini uretir."""
    v_vals = np.linspace(-1.0, 1.0, nv + 1)
    # Yirtik arka kenar profili (en uzun parcalar y=-0.95'e iner)
    shred_noise = rng.uniform(-0.025, 0.025, size=nv + 1)
    y_end = np.zeros(nv + 1, dtype=np.float64)
    for j, v in enumerate(v_vals):
        # 5-6 belirgin yirtik dil ve derin kertikler
        jagged = (
            0.085 * abs(math.sin(3.1 * math.pi * v + 0.35))
            + 0.055 * math.sin(5.5 * math.pi * v - 0.6)
            + 0.035 * math.cos(8.0 * math.pi * v + 0.4)
        )
        # Dis yan kenarlar biraz daha kisa, orta-alt diller en uzun
        edge_trim = 0.10 * (v ** 4)
        y_end[j] = -0.82 - jagged + edge_trim + shred_noise[j]
    # En uc nokta tam -0.95 dolayinda olsun
    y_min = float(np.min(y_end))
    y_end += (-0.955 - y_min)

    u_vals = np.linspace(0.0, 1.0, nu + 1)
    grid = np.zeros((nu + 1, nv + 1, 3), dtype=np.float64)
    for i, u in enumerate(u_vals):
        # Omuzdan geriye genisleyen ve ruzgarda hafif sallanan genislik
        half_w = 0.28 + 0.11 * math.sin(0.75 * math.pi * u) + 0.03 * u
        sway_x = 0.032 * (u ** 1.6)
        z_base = 2.12 - 0.25 * u - 0.045 * math.sin(math.pi * u)
        for j, v in enumerate(v_vals):
            y0 = 0.04 - 0.05 * (v ** 2)
            y = y0 + u * (y_end[j] - y0)
            # Dalga ve kumas kivrimlari
            wave_main = 0.042 * (u ** 1.15) * math.sin(2.5 * math.pi * u - 1.1 * (v ** 2) + 0.3 * v)
            pleat = 0.030 * (u ** 0.95) * math.cos(3.5 * math.pi * v + 0.9 * u)
            flutter = 0.018 * (u ** 1.8) * math.sin(6.5 * math.pi * v - 2.2 * u)
            arch = -(0.13 + 0.05 * u) * (v ** 2)

            x = v * half_w + sway_x + 0.016 * (u ** 1.1) * math.sin(3.5 * math.pi * v + 0.9 * u)
            z = z_base + arch + wave_main + pleat + flutter
            grid[i, j] = (x, y, z)
    return grid


# --- Bolum A: Voxel Remesh ile kaynasan organik govde ---

def build_body_bmesh(rng):
    """Govde, bas, kulah, kurk omuzluk, kollar, bacaklar, cizme ve eyeri kurar."""
    bm = bmesh.new()

    # 1. Kalca ve kaftan etegi (eyer ustunde z~1.68)
    pelvis_pts = np.array([
        [0.0, -0.04, 1.63],
        [0.0, -0.02, 1.69],
        [0.0, 0.02, 1.77],
        [0.0, 0.06, 1.84],
    ])
    add_loft_tube(
        bm,
        pelvis_pts,
        rx=[0.19, 0.22, 0.20, 0.17],
        ry=[0.14, 0.16, 0.14, 0.13],
        segs=16,
    )
    # Kaftan yan etekleri (ust uyluklara dogru dokulur)
    for s in (-1.0, 1.0):
        add_ellipsoid(
            bm,
            center=(s * 0.24, 0.05, 1.68),
            radii=(0.095, 0.15, 0.11),
            rot_euler=(0.30, s * 0.30, 0.0),
            u_seg=12,
            v_seg=8,
        )

    # Bel kemeri (siluette bel hattini ayirir)
    belt_pts = np.array([
        [0.0, 0.04, 1.80],
        [0.0, 0.06, 1.84],
        [0.0, 0.08, 1.88],
    ])
    add_loft_tube(
        bm,
        belt_pts,
        rx=[0.195, 0.205, 0.190],
        ry=[0.145, 0.155, 0.142],
        segs=16,
    )

    # 2. One ~25 derece egilmis, hafif kambur govde
    torso_pts = np.array([
        [0.0, 0.05, 1.82],
        [0.0, 0.10, 1.93],
        [0.0, 0.14, 2.04],
        [0.0, 0.20, 2.13],
        [0.0, 0.23, 2.19],
    ])
    add_loft_tube(
        bm,
        torso_pts,
        rx=[0.175, 0.205, 0.225, 0.220, 0.145],
        ry=[0.130, 0.148, 0.162, 0.145, 0.110],
        segs=16,
    )
    # Sirtin ust kambur kutlesi
    add_ellipsoid(
        bm,
        center=(0.0, 0.07, 2.05),
        radii=(0.18, 0.13, 0.14),
        rot_euler=(-0.35, 0.0, 0.0),
        u_seg=14,
        v_seg=10,
    )

    # 3. Omuzda kabarik kurk pelerin (shaggy omuz kutlesi)
    mantle_arc = _sample_cubic(
        [-0.34, 0.13, 2.07],
        [-0.24, 0.06, 2.22],
        [0.24, 0.06, 2.22],
        [0.34, 0.13, 2.07],
        11,
    )
    add_loft_tube(
        bm,
        mantle_arc,
        rx=[0.095, 0.125, 0.135, 0.140, 0.135, 0.130, 0.135, 0.140, 0.135, 0.125, 0.095],
        ry=[0.090, 0.115, 0.125, 0.125, 0.120, 0.118, 0.120, 0.125, 0.125, 0.115, 0.090],
        segs=14,
    )
    # Omuz ve gogus ustunde kabarik kurk tutamlari
    fur_centers = [
        (-0.29, 0.18, 2.16, 0.115, 0.120, 0.095),
        (0.29, 0.18, 2.16, 0.115, 0.120, 0.095),
        (-0.22, 0.06, 2.19, 0.120, 0.125, 0.095),
        (0.22, 0.06, 2.19, 0.120, 0.125, 0.095),
        (0.0, 0.04, 2.17, 0.165, 0.115, 0.100),
        (-0.14, 0.25, 2.15, 0.105, 0.095, 0.085),
        (0.14, 0.25, 2.15, 0.105, 0.095, 0.085),
        (0.0, 0.29, 2.12, 0.125, 0.080, 0.080),
        (-0.33, 0.10, 2.09, 0.090, 0.110, 0.095),
        (0.33, 0.10, 2.09, 0.090, 0.110, 0.095),
    ]
    for fx, fy, fz, frx, fry, frz in fur_centers:
        j = rng.uniform(-0.012, 0.012, size=3)
        add_ellipsoid(
            bm,
            center=(fx + j[0], fy + j[1], fz + j[2]),
            radii=(frx, fry, frz),
            rot_euler=tuple(rng.uniform(-0.25, 0.25, size=3)),
            u_seg=10,
            v_seg=8,
        )

    # 4. Boyun ve karanlik kaba yuzlu bas
    neck_pts = np.array([
        [0.0, 0.22, 2.16],
        [0.0, 0.26, 2.23],
        [0.0, 0.29, 2.29],
    ])
    add_loft_tube(bm, neck_pts, rx=[0.072, 0.066, 0.064], ry=[0.074, 0.068, 0.066], segs=12)

    # Kaba yuz kutlesi: belirgin kas cikintisi, kaba burun, golgeli cene (goz/agiz yok)
    def face_deform(px, py, pz):
        # One bakan (+Y) kisimda kas kemeri ve kaba yuz hatlari
        if py > 0.2:
            # Kas kemeri cikintisi
            if 0.15 < pz < 0.45:
                py += 0.12 * math.exp(-((pz - 0.30) / 0.12) ** 2)
            # Karanlik goz cukuru golgesi (kaba iceri cokme)
            if -0.05 < pz < 0.20 and abs(px) > 0.12:
                py -= 0.10 * math.exp(-((pz - 0.08) / 0.10) ** 2)
            # Kaba burun sirti
            if -0.22 < pz < 0.22 and abs(px) < 0.22:
                py += 0.16 * (1.0 - abs(px) / 0.22) * math.exp(-((pz - 0.0) / 0.18) ** 2)
        return px, py, pz

    add_ellipsoid(
        bm,
        center=(0.0, 0.30, 2.34),
        radii=(0.086, 0.106, 0.112),
        rot_euler=(0.08, 0.0, 0.0),
        u_seg=14,
        v_seg=12,
        deform_fn=face_deform,
    )
    # Kaba sakal/cene kutlesi
    add_ellipsoid(
        bm,
        center=(0.0, 0.35, 2.25),
        radii=(0.065, 0.065, 0.058),
        rot_euler=(0.15, 0.0, 0.0),
        u_seg=10,
        v_seg=8,
    )

    # 5. Sivri kece ve demir kulah (alt kurk serit + sivri tepe + ense siperi)
    # Kurk serit halkasi
    brim_n = 18
    brim_angles = np.linspace(0.0, 2.0 * math.pi, brim_n, endpoint=False)
    brim_pts = np.zeros((brim_n, 3), dtype=np.float64)
    for k, ang in enumerate(brim_angles):
        # Hafif geriye egik kenar
        bx = 0.112 * math.cos(ang)
        by = 0.295 + 0.128 * math.sin(ang)
        bz = 2.395 + 0.015 * math.sin(ang) + rng.uniform(-0.005, 0.005)
        brim_pts[k] = (bx, by, bz)
    brim_rx = 0.028 + rng.uniform(-0.004, 0.005, size=brim_n)
    brim_ry = 0.032 + rng.uniform(-0.004, 0.005, size=brim_n)
    add_closed_ring_tube(bm, brim_pts, brim_rx, brim_ry, segs=8)

    # Sivri kulah govdesi (hafif geriye egik konik-sivri profil)
    kulah_pts = np.array([
        [0.0, 0.295, 2.38],
        [0.0, 0.290, 2.45],
        [0.0, 0.280, 2.53],
        [0.0, 0.267, 2.61],
        [0.0, 0.254, 2.68],
        [0.0, 0.244, 2.73],
    ])
    def kulah_rib(i, m, ang):
        # 4 ince demir serit kabartisi
        return 1.0 + 0.055 * (abs(math.cos(2.0 * ang)) ** 3)

    add_loft_tube(
        bm,
        kulah_pts,
        rx=[0.108, 0.095, 0.072, 0.048, 0.027, 0.014],
        ry=[0.122, 0.106, 0.080, 0.052, 0.029, 0.015],
        segs=16,
        bump_fn=kulah_rib,
    )

    # Enseye inen kucuk siper (arka 150 derece yay)
    guard_nu, guard_nv = 6, 10
    guard_grid = np.zeros((guard_nu + 1, guard_nv + 1, 3), dtype=np.float64)
    for i in range(guard_nu + 1):
        u = i / guard_nu
        z = 2.38 - 0.17 * u
        flare = 0.022 * (u ** 1.3)
        for j in range(guard_nv + 1):
            ang = math.radians(-165.0 + 150.0 * (j / guard_nv))
            gx = (0.112 + flare) * math.cos(ang)
            gy = 0.295 + (0.125 + 1.5 * flare) * math.sin(ang)
            guard_grid[i, j] = (gx, gy, z)
    add_closed_shell_grid(bm, guard_grid, thickness=0.024)

    # 6. Sag kol (dirsekten bukuk, yukari kalkmis kilic kolu)
    r_sh = np.array([0.21, 0.20, 2.13])
    r_el = np.array([0.46, 0.28, 2.03])
    r_wr = np.array([0.48, 0.38, 2.29])
    r_fi = np.array([0.48, 0.40, 2.34])

    add_ellipsoid(bm, r_sh, (0.095, 0.095, 0.095), u_seg=10, v_seg=8)
    r_upper = _sample_bezier(r_sh, [0.34, 0.24, 2.09], r_el, 6)
    add_loft_tube(bm, r_upper, rx=[0.078, 0.074, 0.070, 0.066, 0.063, 0.060], segs=12)
    add_ellipsoid(bm, r_el, (0.062, 0.062, 0.062), u_seg=10, v_seg=8)
    r_fore = _sample_bezier(r_el, [0.47, 0.33, 2.16], r_wr, 6)
    add_loft_tube(bm, r_fore, rx=[0.060, 0.058, 0.054, 0.050, 0.046, 0.042], segs=12)
    # Sag yumruk (kilic kabzasini kavrar)
    add_ellipsoid(bm, r_fi, (0.046, 0.055, 0.050), rot_euler=(0.65, 0.0, 0.0), u_seg=10, v_seg=8)

    # 7. Sol kol (one uzanip dizginleri tutar)
    l_sh = np.array([-0.21, 0.20, 2.13])
    l_el = np.array([-0.34, 0.34, 1.92])
    l_wr = np.array([-0.18, 0.56, 1.88])
    l_fi = np.array([-0.14, 0.60, 1.88])

    add_ellipsoid(bm, l_sh, (0.095, 0.095, 0.095), u_seg=10, v_seg=8)
    l_upper = _sample_bezier(l_sh, [-0.29, 0.26, 2.03], l_el, 6)
    add_loft_tube(bm, l_upper, rx=[0.078, 0.074, 0.069, 0.065, 0.062, 0.059], segs=12)
    add_ellipsoid(bm, l_el, (0.060, 0.060, 0.060), u_seg=10, v_seg=8)
    l_fore = _sample_bezier(l_el, [-0.26, 0.46, 1.89], l_wr, 6)
    add_loft_tube(bm, l_fore, rx=[0.058, 0.055, 0.051, 0.048, 0.044, 0.040], segs=12)
    # Sol yumruk (dizginleri kavrar)
    add_ellipsoid(bm, l_fi, (0.046, 0.052, 0.048), rot_euler=(0.0, 0.2, 0.3), u_seg=10, v_seg=8)

    # 8. Bacaklar, bukulu dizler ve yumusak binici cizmeleri (bilekler x=+-0.40, y=+0.05, z=0.98)
    for s in (-1.0, 1.0):
        hip = np.array([s * 0.14, -0.01, 1.67])
        mid_th = np.array([s * 0.32, 0.13, 1.52])
        knee = np.array([s * 0.375, 0.23, 1.36])
        calf = np.array([s * 0.395, 0.14, 1.17])
        ankle = np.array([s * 0.40, 0.05, 0.98])

        # Uyluk (salvari bozkir pantolonu)
        thigh_pts = _sample_bezier(hip, mid_th, knee, 7)
        add_loft_tube(
            bm,
            thigh_pts,
            rx=[0.095, 0.096, 0.092, 0.088, 0.082, 0.075, 0.068],
            ry=[0.105, 0.102, 0.096, 0.090, 0.084, 0.076, 0.070],
            segs=14,
        )
        add_ellipsoid(bm, knee, (0.068, 0.074, 0.070), u_seg=10, v_seg=8)

        # Yumusak cizme koncu (kivrimli yumusak deri)
        shin_pts = _sample_bezier(knee, calf, ankle, 8)
        shin_r = [0.066, 0.072, 0.078, 0.070, 0.066, 0.058, 0.052, 0.048]
        add_loft_tube(bm, shin_pts, rx=shin_r, ry=[r * 1.06 for r in shin_r], segs=14)
        # Cizme ust kivrigi (slouch halka)
        add_ellipsoid(
            bm,
            center=(s * 0.392, 0.16, 1.22),
            radii=(0.076, 0.082, 0.032),
            rot_euler=(0.45, 0.0, 0.0),
            u_seg=12,
            v_seg=8,
        )

        # Cizme ayagi (hafif kalkik bozkir burnu)
        foot_pts = np.array([
            [s * 0.400, -0.015, 0.915],
            [s * 0.400, 0.045, 0.915],
            [s * 0.405, 0.115, 0.908],
            [s * 0.410, 0.175, 0.918],
            [s * 0.415, 0.230, 0.945],
        ])
        add_loft_tube(
            bm,
            foot_pts,
            rx=[0.045, 0.048, 0.050, 0.044, 0.022],
            ry=[0.042, 0.052, 0.044, 0.036, 0.018],
            segs=12,
        )

    # 9. Alcak kasli eyer (at sirtinin 2 cm ustunde, pelvisle butunlesir)
    # Eyer oturagi
    sad_nu, sad_nv = 8, 10
    sad_grid = np.zeros((sad_nu + 1, sad_nv + 1, 3), dtype=np.float64)
    for i in range(sad_nu + 1):
        u = i / sad_nu
        y = 0.22 - 0.44 * u
        for j in range(sad_nv + 1):
            v = -1.0 + 2.0 * (j / sad_nv)
            th = math.radians(62.0 * v)
            p = horse_barrel_point(y, th, offset=0.042)
            # On ve arka kasin hafif yukselisi
            kas = 0.065 * ((2.0 * u - 1.0) ** 4) * math.cos(th)
            p[2] += kas
            sad_grid[i, j] = p
    add_closed_shell_grid(bm, sad_grid, thickness=0.030)

    # On kas (alcak kemer) ve arka kas (alcak kemer)
    for y_kas, z_peak, w_kas in ((0.22, 1.74, 0.17), (-0.22, 1.75, 0.18)):
        arch_pts = []
        for k in range(9):
            v = -1.0 + 2.0 * (k / 8.0)
            ax = w_kas * v
            az = z_peak - 0.12 * (v ** 2)
            arch_pts.append([ax, y_kas, az])
        add_loft_tube(bm, arch_pts, rx=0.028, ry=0.034, segs=10)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def remesh_and_decimate_body(bm_body, target_tris):
    """Govde agini Voxel Remesh + Smooth + Decimate ile tek kutleye donusturur."""
    me = bpy.data.meshes.new("GovdeGecici")
    bm_body.to_mesh(me)
    bm_body.free()
    obj = bpy.data.objects.new("GovdeGecici", me)
    bpy.context.scene.collection.objects.link(obj)

    # Voxel Remesh ile parcalari kaynastir
    mod_r = obj.modifiers.new(name="Remesh", type="REMESH")
    mod_r.mode = "VOXEL"
    mod_r.voxel_size = 0.014
    mod_r.use_smooth_shade = True

    # Voxel basamaklarini hafif yumusat
    mod_s = obj.modifiers.new(name="Smooth", type="SMOOTH")
    mod_s.factor = 0.5
    mod_s.iterations = 3

    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    me_remeshed = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
    obj.modifiers.clear()
    old, obj.data = obj.data, me_remeshed
    bpy.data.meshes.remove(old)

    # Ucgen sayisini hesapla ve Decimate oranini belirle
    me_remeshed.calc_loop_triangles()
    raw_tris = len(me_remeshed.loop_triangles)
    if raw_tris > target_tris:
        mod_d = obj.modifiers.new(name="Decimate", type="DECIMATE")
        mod_d.decimate_type = "COLLAPSE"
        mod_d.ratio = max(0.02, float(target_tris) / float(raw_tris))
        mod_d.use_collapse_triangulate = True

        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        me_dec = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
        obj.modifiers.clear()
        old, obj.data = obj.data, me_dec
        bpy.data.meshes.remove(old)

    final_mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return final_mesh


# --- Bolum B: Keskin ve dinamik detay kabuklari ---

def add_cloak_shell(bm, cloak_grid):
    """Pelerin etegini 1 cm kalinlikli iki yuzlu kapali kabuk olarak ekler."""
    add_closed_shell_grid(bm, cloak_grid, thickness=0.010)


def add_saddle_blanket_and_fringe(bm, rng):
    """Atin sagrisina y=-0.45'e kadar inen, govdeden 2 cm yuksek puskullu ortuyu ekler."""
    nu, nv = 12, 16
    grid = np.zeros((nu + 1, nv + 1, 3), dtype=np.float64)
    for i in range(nu + 1):
        u = i / nu
        y = 0.26 - 0.71 * u  # +0.26'dan -0.45'e
        for j in range(nv + 1):
            v = -1.0 + 2.0 * (j / nv)
            # On kisim hafif yuvarlatilmis, arka sagri genis ortulur
            max_deg = 88.0 - 10.0 * ((1.0 - u) ** 2)
            th = math.radians(max_deg * v)
            # At govdesinin 2 cm ustu (+0.007 yari kalinlikla ic yuz tam +0.020'de)
            p = horse_barrel_point(y, th, offset=0.027)
            # Alt kenarda hafif dalga
            p[2] += 0.008 * math.sin(4.0 * math.pi * u) * (abs(v) ** 2)
            grid[i, j] = p
    add_closed_shell_grid(bm, grid, thickness=0.014)

    # Alt yan kenarlarda ve arka sagri kenarinda ruzgara ucusan puskuller
    def add_tassel(base_p, out_dir):
        t_len = 0.075 + float(rng.uniform(-0.010, 0.015))
        p0 = base_p
        p1 = base_p + np.array([out_dir[0] * 0.015, -0.025, -0.5 * t_len])
        p2 = base_p + np.array([out_dir[0] * 0.028, -0.055, -t_len])
        add_loft_tube(bm, [p0, p1, p2], rx=[0.009, 0.011, 0.005], segs=5)

    # Sol ve sag alt kenar puskulleri
    for side_j, sx in ((0, -1.0), (nv, 1.0)):
        for i in range(1, nu + 1, 2):
            add_tassel(grid[i, side_j], (sx, 0.0, 0.0))
    # Arka kenar (y=-0.45) puskulleri
    for j in range(1, nv, 2):
        sx = math.sin(math.radians(88.0 * (-1.0 + 2.0 * j / nv)))
        add_tassel(grid[nu, j], (sx, -0.3, 0.0))


def add_curved_saber(bm):
    """Sag elde yukari kalkmis 0.85 m kavisli kilici ekler."""
    fist = np.array([0.48, 0.40, 2.34], dtype=np.float64)
    # Kilic ekseni: ucu one (+Y) ve yukari (+Z), hafif disa (+X) bakar
    u_dir = _norm(np.array([0.11, 0.76, 0.64]))
    # Kavis yonu: keskin yuz one-asagi, kilic sirti yukari-geriye kavislidir
    v_raw = np.array([-0.04, -0.64, 0.76])
    v_dir = _norm(v_raw - np.dot(v_raw, u_dir) * u_dir)
    w_dir = np.cross(u_dir, v_dir)

    # Yay uzunlugu tam 0.85 m olacak sekilde merkez egri ornekle
    s_raw = np.linspace(-0.09, 0.76, 22)
    pts_raw = []
    for s in s_raw:
        t = max(0.0, (s - 0.09) / 0.67)
        bend = 0.092 * (t ** 1.85)
        # Kabza kismi hafif ters acili (bozkir kilici ergonomisi)
        if s < 0.0:
            bend = -0.014 * (-s / 0.09)
        pts_raw.append(fist + s * u_dir + bend * v_dir)
    pts_raw = np.array(pts_raw)
    seg_lens = np.linalg.norm(np.diff(pts_raw, axis=0), axis=1)
    total_len = float(np.sum(seg_lens))
    scale = 0.85 / total_len
    # Kabza merkezi sabit kalsin diye fist etrafinda olcekle
    pts = fist + (pts_raw - fist) * scale

    # Kilic govdesi kesitleri (kabza elips, namlu keskin baklava/kama)
    rings = []
    for idx, s in enumerate(s_raw):
        p = pts[idx]
        if idx < len(pts) - 1:
            t_vec = _norm(pts[idx + 1] - pts[idx])
        else:
            t_vec = _norm(pts[-1] - pts[-2])
        vn = _norm(v_dir - np.dot(v_dir, t_vec) * t_vec)
        wn = np.cross(t_vec, vn)

        if s < 0.08:
            # Topuz ve kabza
            rw = 0.020 if s < -0.06 else 0.015
            rt = 0.016 if s < -0.06 else 0.012
            prof = [
                (rw, 0.0), (0.7 * rw, 0.7 * rt), (0.0, rt), (-0.7 * rw, 0.7 * rt),
                (-rw, 0.0), (-0.7 * rw, -0.7 * rt), (0.0, -rt), (0.7 * rw, -0.7 * rt),
            ]
        else:
            # Namlu: +vn sirt (kalin), -vn keskin agiz (ince), yelman genislemesi
            u = min(1.0, (s - 0.08) / 0.68)
            if u < 0.74:
                bw = 0.036 + 0.007 * (u / 0.74)
            else:
                k = (u - 0.74) / 0.26
                bw = 0.043 * (1.0 - 0.90 * (k ** 1.25))
            bt = 0.0055 * (1.0 - 0.55 * u)
            sp = 0.52 * bw
            ed = -0.48 * bw
            # 8 nokta (kabza ile ayni halka sayisi)
            prof = [
                (sp, 0.0), (sp * 0.85, bt), (0.05 * bw, bt * 0.85), (ed * 0.65, bt * 0.35),
                (ed, 0.0), (ed * 0.65, -bt * 0.35), (0.05 * bw, -bt * 0.85), (sp * 0.85, -bt),
            ]
        ring = []
        for pv, pw in prof:
            pos = p + pv * vn + pw * wn
            ring.append(bm.verts.new((float(pos[0]), float(pos[1]), float(pos[2]))))
        rings.append(ring)

    segs = 8
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    c0 = bm.verts.new(tuple(float(c) for c in pts[0]))
    tip_dir = _norm(pts[-1] - pts[-2])
    c1 = bm.verts.new(tuple(float(c) for c in pts[-1] + 0.008 * tip_dir))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c0, rings[0][jn], rings[0][j]))
        bm.faces.new((c1, rings[-1][j], rings[-1][jn]))

    # Balcak (hafif egik bozkir kilic koruyucusu)
    g_center = fist + (0.08 * scale) * u_dir
    g_pts = np.array([
        g_center - 0.072 * v_dir - 0.012 * u_dir,
        g_center - 0.036 * v_dir,
        g_center,
        g_center + 0.036 * v_dir,
        g_center + 0.072 * v_dir - 0.012 * u_dir,
    ])
    add_loft_tube(bm, g_pts, rx=[0.009, 0.013, 0.016, 0.013, 0.009], ry=0.013, segs=8)


def add_reins(bm):
    """Sol elden atin agzina (x=+-0.07, y=1.38, z=1.86) giden iki dizgini ekler."""
    # Sol kayis (boynun solundan gecer)
    l_rein = _sample_cubic(
        [-0.145, 0.60, 1.88],
        [-0.19, 0.85, 1.82],
        [-0.15, 1.15, 1.82],
        [-0.07, 1.38, 1.86],
        14,
    )
    add_ribbon(bm, l_rein, width=0.015, thickness=0.008, segs=6)

    # Sag kayis (boynun sagina acilarak gecer, boyna carpmaz)
    r_rein = _sample_cubic(
        [-0.125, 0.60, 1.88],
        [0.06, 0.78, 1.87],
        [0.16, 1.12, 1.82],
        [0.07, 1.38, 1.86],
        14,
    )
    add_ribbon(bm, r_rein, width=0.015, thickness=0.008, segs=6)

    # Sol elden asagi sarkan kisa dizgin ucu
    tail = _sample_bezier(
        [-0.14, 0.59, 1.85],
        [-0.15, 0.55, 1.74],
        [-0.16, 0.48, 1.65],
        7,
    )
    add_ribbon(bm, tail, width=0.014, thickness=0.007, segs=6)

    # Gem halkalari (agiz ucunda)
    for sx in (-1.0, 1.0):
        ang = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
        ring_pts = np.column_stack([
            np.full_like(ang, sx * 0.072),
            1.38 + 0.020 * np.cos(ang),
            1.86 + 0.020 * np.sin(ang),
        ])
        add_closed_ring_tube(bm, ring_pts, r_x=0.005, segs=6)


def add_quiver_and_arrows(bm, rng):
    """Sirtta ok kuburu ve icinden cikan 5 tuylu oku ekler."""
    q_bot = np.array([-0.12, -0.28, 2.03], dtype=np.float64)
    q_top = np.array([0.16, -0.05, 2.27], dtype=np.float64)
    q_axis = _norm(q_top - q_bot)

    # Kubur govdesi (hafif genisleyen bozkir ok kuburu)
    q_pts = np.linspace(q_bot, q_top, 7)
    add_loft_tube(
        bm,
        q_pts,
        rx=[0.036, 0.042, 0.047, 0.051, 0.055, 0.059, 0.063],
        ry=[0.030, 0.034, 0.038, 0.041, 0.044, 0.047, 0.050],
        segs=12,
    )
    # Kubur agiz bilezigi
    rim_pts = np.array([q_top - 0.025 * q_axis, q_top + 0.006 * q_axis])
    add_loft_tube(bm, rim_pts, rx=[0.068, 0.068], ry=[0.054, 0.054], segs=12)

    # 5 okun govdesi ve ucer adet tuy kanadi
    n_q, b_q, _ = _parallel_frames([q_bot, q_top])
    u_q, v_q = n_q[0], b_q[0]
    offsets = [
        (0.0, 0.0, 0.0, 0.0, 0.23),
        (0.024, 0.012, 0.14, 0.06, 0.21),
        (-0.024, 0.012, -0.14, 0.06, 0.22),
        (0.016, -0.020, 0.10, -0.11, 0.19),
        (-0.018, -0.018, -0.11, -0.10, 0.20),
    ]
    for ox, oy, sx, sy, stick_out in offsets:
        base = q_top - 0.05 * q_axis + ox * u_q + oy * v_q
        adir = _norm(q_axis + (sx + float(rng.uniform(-0.03, 0.03))) * u_q + (sy + float(rng.uniform(-0.03, 0.03))) * v_q)
        tip = base + (0.05 + stick_out) * adir
        add_loft_tube(bm, [base, tip], rx=0.0055, segs=6)

        # Her okta 3 adet kalinlikli tuy kanadi (kapali prizma)
        an, ab, _ = _parallel_frames([base, tip])
        f_start = tip - 0.095 * adir
        f_end = tip - 0.012 * adir
        for k in range(3):
            ang = 2.0 * math.pi * k / 3.0 + float(rng.uniform(-0.15, 0.15))
            r_dir = math.cos(ang) * an[0] + math.sin(ang) * ab[0]
            t_dir = -math.sin(ang) * an[0] + math.cos(ang) * ab[0]
            ht = 0.0022
            h_f = 0.020
            # 4 kose x 2 yuz = 8 koseli kapali tuy kamasi
            p0 = f_start + 0.004 * r_dir
            p1 = f_start + 0.022 * adir + h_f * r_dir
            p2 = f_end - 0.008 * adir + (h_f * 0.85) * r_dir
            p3 = f_end + 0.004 * r_dir
            front = [bm.verts.new(tuple(float(c) for c in (pt + ht * t_dir))) for pt in (p0, p1, p2, p3)]
            back = [bm.verts.new(tuple(float(c) for c in (pt - ht * t_dir))) for pt in (p0, p1, p2, p3)]
            bm.faces.new((front[0], front[1], front[2], front[3]))
            bm.faces.new((back[3], back[2], back[1], back[0]))
            for m_i in range(4):
                mn = (m_i + 1) % 4
                bm.faces.new((front[m_i], back[m_i], back[mn], front[mn]))


def add_bow_and_case(bm):
    """Sol kalcada kilifi icinde kisa bilesik yayi ekler."""
    # Yay kilifi (sol kalca disinda x~-0.43, uyluga ve pelerine carpmaz)
    case_pts = _sample_bezier(
        [-0.44, 0.12, 1.32],
        [-0.44, -0.02, 1.54],
        [-0.42, -0.18, 1.73],
        9,
    )
    add_loft_tube(
        bm,
        case_pts,
        rx=[0.022, 0.044, 0.056, 0.062, 0.065, 0.066, 0.066, 0.064, 0.062],
        ry=[0.018, 0.028, 0.032, 0.034, 0.034, 0.034, 0.033, 0.032, 0.031],
        segs=10,
    )
    # Kiliftan bel kemerine iki aski kayisi
    add_ribbon(bm, [[-0.41, -0.14, 1.71], [-0.30, -0.07, 1.78], [-0.20, -0.01, 1.83]], 0.020, 0.008, 6)
    add_ribbon(bm, [[-0.43, 0.02, 1.56], [-0.32, 0.05, 1.70], [-0.20, 0.06, 1.82]], 0.018, 0.008, 6)

    # Kilif agzindan disari cikan kisa bilesik yayin ust kanadi ve kavisli siyah ucu
    limb_pts = _sample_cubic(
        [-0.42, -0.16, 1.70],
        [-0.43, -0.29, 1.86],
        [-0.44, -0.37, 1.98],
        [-0.43, -0.27, 2.08],
        11,
    )
    add_loft_tube(
        bm,
        limb_pts,
        rx=[0.020, 0.020, 0.019, 0.018, 0.017, 0.016, 0.015, 0.014, 0.013, 0.011, 0.008],
        ry=[0.012, 0.012, 0.011, 0.011, 0.010, 0.010, 0.009, 0.009, 0.008, 0.007, 0.006],
        segs=8,
    )
    # Gergin yay kirisi (siyah ucundan kilif icine)
    add_loft_tube(
        bm,
        [[-0.43, -0.28, 2.07], [-0.42, -0.15, 1.72]],
        rx=0.004,
        segs=5,
    )


def add_stirrups(bm):
    """Her iki tarafta uzengi kayisi ve demir uzengiyi ekler."""
    for s in (-1.0, 1.0):
        # Uzengi kayisi (eyerin altindan uzengi tepesine)
        strap = _sample_bezier(
            [s * 0.335, 0.06, 1.54],
            [s * 0.390, 0.09, 1.29],
            [s * 0.405, 0.11, 1.045],
            8,
        )
        add_ribbon(bm, strap, width=0.024, thickness=0.008, segs=6)

        # D bicimli demir uzengi halkasi (cizme tabaninin altinda z=0.865)
        cx, cy = s * 0.405, 0.115
        loop_pts = []
        n_loop = 16
        for k in range(n_loop):
            t = k / n_loop
            if t < 0.25:
                # Alt duz taban (-x'ten +x'e)
                u = t / 0.25
                lx = cx + (-0.062 + 0.124 * u)
                lz = 0.865
            else:
                # Ust kemer (+x'ten tepeye ve -x'e)
                u = (t - 0.25) / 0.75
                ang = math.pi * u
                lx = cx + 0.062 * math.cos(ang)
                lz = 0.865 + 0.178 * (math.sin(ang) ** 0.85)
            loop_pts.append([lx, cy, lz])
        r_x = [0.008 if k >= 4 else 0.010 for k in range(n_loop)]
        r_y = [0.009 if k >= 4 else 0.020 for k in range(n_loop)]
        add_closed_ring_tube(bm, loop_pts, r_x=r_x, r_y=r_y, segs=6)


def add_helmet_finial(bm):
    """Kulahin tepesine keskin sivri demir alem ekler."""
    pts = np.array([
        [0.0, 0.254, 2.68],
        [0.0, 0.244, 2.74],
        [0.0, 0.236, 2.79],
    ])
    add_loft_tube(bm, pts, rx=[0.022, 0.011, 0.0025], segs=8)


def build_details_bmesh(rng, cloak_grid):
    """Pelerin etegi, ortu, kilic, dizgin, kubur, oklar, yay ve uzengileri kurar."""
    bm = bmesh.new()
    add_cloak_shell(bm, cloak_grid)
    add_saddle_blanket_and_fringe(bm, rng)
    add_curved_saber(bm)
    add_reins(bm)
    add_quiver_and_arrows(bm, rng)
    add_bow_and_case(bm)
    add_stirrups(bm)
    add_helmet_finial(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# --- UV, malzeme ve birlestirme ---

def apply_box_uv(mesh):
    """Uc eksenli basit kutu izdusumuyle UV katmani olusturur."""
    mesh.update()
    n_verts = len(mesh.vertices)
    n_loops = len(mesh.loops)
    n_polys = len(mesh.polygons)

    co = np.empty(n_verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)

    loop_vi = np.empty(n_loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_vi)

    poly_n = np.empty(n_polys * 3, dtype=np.float32)
    mesh.polygons.foreach_get("normal", poly_n)
    poly_n = np.abs(poly_n.reshape(-1, 3))

    loop_total = np.empty(n_polys, dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", loop_total)

    dom_loop = np.repeat(np.argmax(poly_n, axis=1), loop_total)
    p = co[loop_vi]
    uv = np.empty((n_loops, 2), dtype=np.float32)

    m0 = dom_loop == 0
    m1 = dom_loop == 1
    m2 = dom_loop == 2
    uv[m0, 0], uv[m0, 1] = p[m0, 1], p[m0, 2]
    uv[m1, 0], uv[m1, 1] = p[m1, 0], p[m1, 2]
    uv[m2, 0], uv[m2, 1] = p[m2, 0], p[m2, 1]
    uv = uv * 0.35 + 0.5

    uv_layer = mesh.uv_layers.active if mesh.uv_layers else mesh.uv_layers.new(name="UVMap")
    uv_layer.data.foreach_set("uv", uv.ravel())


def create_shadow_material():
    """Koyu duman grisi tek malzeme ('golge') olusturur."""
    mat = bpy.data.materials.new(name="golge")
    if hasattr(mat, "use_nodes"):
        try:
            mat.use_nodes = True
        except Exception:
            pass
    mat.diffuse_color = (0.14, 0.15, 0.17, 1.0)
    if getattr(mat, "node_tree", None):
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.056, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.78
            bsdf.inputs["Metallic"].default_value = 0.08
    return mat


def build_rider_object(rng):
    """Tek ag, tek malzeme ve en cok 14.000 ucgenli GolgeAtli nesnesini uretir."""
    cloak_grid = build_cloak_grid(rng, nu=22, nv=20)

    # Once detay kabuklarini kur ve ucgen sayisini olc
    bm_det = build_details_bmesh(rng, cloak_grid)
    bmesh.ops.triangulate(bm_det, faces=bm_det.faces)
    det_tris = len(bm_det.faces)

    # Kalan butceye gore organik govdeyi sadeleştir (14.000 ust siniri)
    target_body_tris = max(3500, min(7800, 13400 - det_tris))
    bm_body = build_body_bmesh(rng)
    me_body = remesh_and_decimate_body(bm_body, target_tris=target_body_tris)

    # Iki kismi tek bmesh icinde birlestir
    bm_all = bmesh.new()
    bm_all.from_mesh(me_body)
    bpy.data.meshes.remove(me_body)

    me_det = bpy.data.meshes.new("DetayGecici")
    bm_det.to_mesh(me_det)
    bm_det.free()
    bm_all.from_mesh(me_det)
    bpy.data.meshes.remove(me_det)

    bmesh.ops.recalc_face_normals(bm_all, faces=bm_all.faces)
    bmesh.ops.triangulate(bm_all, faces=bm_all.faces)

    mesh = bpy.data.meshes.new("GolgeAtli")
    bm_all.to_mesh(mesh)
    bm_all.free()

    obj = bpy.data.objects.new("GolgeAtli", mesh)
    bpy.context.scene.collection.objects.link(obj)

    # Guvenlik: 14.000 ucgeni asarsa hafifce sadeleştir
    mesh.calc_loop_triangles()
    if len(mesh.loop_triangles) > 14000:
        mod_d = obj.modifiers.new(name="CapDecimate", type="DECIMATE")
        mod_d.decimate_type = "COLLAPSE"
        mod_d.ratio = 13800.0 / float(len(mesh.loop_triangles))
        mod_d.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        me_cap = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
        obj.modifiers.clear()
        old, obj.data = obj.data, me_cap
        bpy.data.meshes.remove(old)
        mesh = me_cap
        mesh.name = "GolgeAtli"

    # Puruzsuz golgeleme, UV ve tek malzeme
    smooth = np.ones(len(mesh.polygons), dtype=bool)
    mesh.polygons.foreach_set("use_smooth", smooth)
    apply_box_uv(mesh)

    mat = create_shadow_material()
    mesh.materials.clear()
    mesh.materials.append(mat)
    mesh.update()
    return obj


# --- Onizleme (Workbench + basit elips at govdesi) ---

def create_horse_proxy():
    """Onizleme icin atin sirtini gosteren basit elips govdeyi olusturur."""
    bm = bmesh.new()
    nu, nv = 16, 20
    rings = []
    y_vals = np.linspace(-0.62, 0.60, nu + 1)
    for y in y_vals:
        # Uclarda elipsoit seklinde daralan at govdesi
        u_end = abs((y + 0.01) / 0.63)
        end_scale = math.sqrt(max(0.08, 1.0 - (u_end ** 2.4)))
        ring = []
        for j in range(nv):
            th = -math.pi + 2.0 * math.pi * (j / nv)
            p = horse_barrel_point(y, th, offset=0.0)
            p[0] *= end_scale
            p[2] = 1.26 + (p[2] - 1.26) * end_scale
            ring.append(bm.verts.new((float(p[0]), float(p[1]), float(p[2]))))
        rings.append(ring)

    for i in range(nu):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(nv):
            jn = (j + 1) % nv
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    c0 = bm.verts.new((0.0, -0.64, 1.26))
    c1 = bm.verts.new((0.0, 0.62, 1.26))
    for j in range(nv):
        jn = (j + 1) % nv
        bm.faces.new((c0, rings[0][jn], rings[0][j]))
        bm.faces.new((c1, rings[-1][j], rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("AtOnizleme")
    bm.to_mesh(mesh)
    bm.free()

    smooth = np.ones(len(mesh.polygons), dtype=bool)
    mesh.polygons.foreach_set("use_smooth", smooth)

    mat = bpy.data.materials.new(name="at_onizleme")
    mat.diffuse_color = (0.52, 0.50, 0.47, 1.0)
    mesh.materials.append(mat)

    obj = bpy.data.objects.new("AtOnizleme", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def render_previews(preview_dir):
    """Workbench ile yandan, onden ve arka caprazdan 900x900 uc PNG kaydeder."""
    preview_dir.mkdir(parents=True, exist_ok=True)
    create_horse_proxy()

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.80, 0.82, 0.85)

    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    if hasattr(shading, "background_type"):
        shading.background_type = "VIEWPORT"
    if hasattr(shading, "background_color"):
        shading.background_color = (0.80, 0.82, 0.85)
    if hasattr(shading, "show_cavity"):
        shading.show_cavity = True
    if hasattr(shading, "show_shadows"):
        shading.show_shadows = True

    cam_data = bpy.data.cameras.new("OnizlemeKamera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("OnizlemeKamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("atli_yan.png", (5.0, 0.16, 1.56), (0.0, 0.16, 1.82)),
        ("atli_on.png", (0.0, 4.35, 1.84), (0.0, 0.08, 1.84)),
        ("atli_capraz.png", (-3.35, -3.35, 2.28), (0.0, -0.05, 1.82)),
    ]
    for fname, pos, tgt in views:
        cam_obj.location = Vector(pos)
        direction = Vector(tgt) - Vector(pos)
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(preview_dir / fname)
        bpy.ops.render.render(write_still=True)


# --- Ana giris ---

def clear_scene():
    """Baslangic sahnesindeki varsayilan nesneleri temizler."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def parse_args():
    """Komut satiri argumanlarindan cikti ve onizleme klasorlerini alir."""
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
    else:
        args = []
    out_dir = Path(args[0]) if len(args) >= 1 and args[0] else Path(".")
    preview_dir = Path(args[1]) if len(args) >= 2 and args[1] else None
    return out_dir, preview_dir


def main():
    t0 = time.perf_counter()
    out_dir, preview_dir = parse_args()
    out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    rng = np.random.default_rng(6)
    rider = build_rider_object(rng)

    # Yalniz GolgeAtli seciliyken GLB disa aktar
    for o in bpy.data.objects:
        o.select_set(False)
    rider.select_set(True)
    bpy.context.view_layer.objects.active = rider

    rider.data.transform(Matrix.Rotation(math.pi, 4, "Z"))          # Unreal y'yi ters cevirir: binici orada atla ayni yone, +Y'ye baksin
    glb_path = out_dir / "GolgeAtli.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        export_yup=True,
        use_selection=True,
    )

    rider.data.transform(Matrix.Rotation(math.pi, 4, "Z"))

    # Metrikleri hesapla (onizleme at govdesi eklenmeden once)
    mesh = rider.data
    mesh.calc_loop_triangles()
    tri_count = len(mesh.loop_triangles)
    co = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    bmin = co.min(axis=0)
    bmax = co.max(axis=0)
    bsize = bmax - bmin

    if preview_dir is not None:
        render_previews(preview_dir)

    elapsed = time.perf_counter() - t0
    print(f"Ucgen sayisi: {tri_count}")
    print(
        f"Sinir kutusu: X[{bmin[0]:.3f}, {bmax[0]:.3f}] "
        f"Y[{bmin[1]:.3f}, {bmax[1]:.3f}] "
        f"Z[{bmin[2]:.3f}, {bmax[2]:.3f}] "
        f"(boyut: {bsize[0]:.3f} x {bsize[1]:.3f} x {bsize[2]:.3f} m)"
    )
    print(f"Sure: {elapsed:.2f} s")


if __name__ == "__main__":
    main()
