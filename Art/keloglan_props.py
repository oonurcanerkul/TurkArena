"""Keloğlan'ın sol elinde görünen eşyalar: elma (zafer) ve sapan (sapan taşı). Merkez hand_l kemiğidir, +X parmak ucuna bakar.
Kullanım: blender -b -P Art/keloglan_props.py -- <çıktı klasörü>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import *


def apple(out):
    g = Big("KeloglanApple"); at = np.array([.086, -.050, .0])
    prof = [(.0015, -.0265), (.007, -.0305), (.014, -.0335), (.022, -.0325), (.030, -.0265), (.0355, -.016), (.0385, -.003), (.0392, .008), (.0372, .019), (.0318, .0285), (.024, .0342), (.016, .0350), (.009, .0315), (.004, .0262), (.0015, .0235)]
    fine = []
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        fine += [(r0 + (r1 - r0) * t, z0 + (z1 - z0) * t) for t in (0, .5)]
    lathe(g, "apple_skin", at, fine + [prof[-1]], 40, .08, C=(.5, .1, 1)); tube(g, "wood_brown", [at + (0, 0, .023), at + (.0015, .001, .034), at + (.005, .003, .047)], .0013, 8)
    t = np.linspace(0, 1, 7); w = .009 * np.sin(np.pi * t ** .8); P = np.stack([np.stack([at[0] + .004 + .030 * t, at[1] + .002 + k * w, at[2] + .040 + .008 * np.sin(np.pi * t) - .004 * np.abs(k)], -1) for k in (-1, 0, 1)]); sheet(g, "leaf", P, .05, np.tile([.3, 0, 1], (21, 1))); g.export(out)


def sling(out):
    """İki kaytan, deri yuva, içinde taş; elden dışarı savrulmuş hâlde."""
    g = Big("KeloglanSling"); hand = np.array([.075, -.026, .0]); cup = np.array([.44, -.16, -.05]); t = np.linspace(0, 1, 26); along = (cup - hand) / np.linalg.norm(cup - hand); side = np.cross(along, UP); side /= np.linalg.norm(side); high = np.cross(side, along)
    for k in (-1, 1):
        end = cup + side * k * .036; P = hand + (end - hand) * t[:, None] + high * (.018 * np.sin(np.pi * t) * k)[:, None] + side * (.012 * np.sin(np.pi * t) * k)[:, None]
        for turn in (0, np.pi):                                                             # bükümlü kaytan
            a = t * 60 + turn; tube(g, "leather", P + (side * np.cos(a)[:, None] + high * np.sin(a)[:, None]) * .0011, .0013, 7)
    tube(g, "leather", [hand + UP * .05, hand + UP * .02, hand, hand - UP * .03, hand - UP * .055 + along * .01, hand - UP * .085 + along * .035], .0021, 8)
    u, v = np.linspace(-1, 1, 17), np.linspace(-1, 1, 11); U, W = np.meshgrid(u, v, indexing="ij"); wide = .021 * np.sqrt(np.clip(1 - U ** 2 * .82, 0, 1)); P = cup + side * (U * .040)[..., None] + high * (W * wide)[..., None] - along * (.016 * (U ** 2 + (W * .8) ** 2) - .014)[..., None]
    C = np.tile([.5, .5, .9], (P.shape[0] * P.shape[1], 1)); sheet(g, "leather", P, .1, C); sheet(g, "leather", P[::-1] - along * .0016, .1, C)
    lathe(g, "sett_b", cup - along * .006, [(.001, -.0155), (.009, -.0135), (.0155, -.006), (.0172, .002), (.0145, .010), (.008, .0145), (.001, .016)], 18, .1, C=(.4, .3, 1)); g.export(out)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); folder = sys.argv[sys.argv.index("--") + 1]; apple(folder); sling(folder)