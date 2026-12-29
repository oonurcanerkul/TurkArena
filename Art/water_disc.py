"""Su yüzeyinin ağı: yarıçapı 1 m olan yuvarlak levha. Dalganın yüksekliğini malzemesi hesaplar (Tools/effects.py), oyun yalnız boyunu ayarlar.
Kullanım: blender -b --factory-startup -P Art/water_disc.py -- Import/Props"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from stonekit import Big

RINGS, SIDES = 200, 160                                                                     # 7 metrelik dalgada halkalar 4 cm aralıklı

bpy.ops.wm.read_factory_settings(use_empty=True)
r = np.linspace(0, 1, RINGS + 1)[1:]; a = np.arange(SIDES) * 2 * np.pi / SIDES
V = np.concatenate([[[0, 0, 0]], np.stack([np.outer(r, np.cos(a)), np.outer(r, np.sin(a)), np.zeros((RINGS, SIDES))], -1).reshape(-1, 3)])
I = 1 + np.arange(RINGS * SIDES).reshape(RINGS, SIDES); J = np.roll(I, -1, 1)
big = Big("WaterDisc"); uv = V[:, :2] * .5 + .5
big.add("arena_water", V, np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4), uv)
big.add("arena_water", V[:SIDES + 1], np.stack([np.zeros(SIDES, int), I[0], J[0]], -1), uv[:SIDES + 1])
big.export(sys.argv[sys.argv.index("--") + 1])
