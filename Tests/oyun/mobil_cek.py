"""Telefon sürümünün karelerini çeker: dene.ps1 -Betik mobil_cek.py -En 1280 -Boy 800. Asıl betik Mobil/araclar/cek.py (KIM, BG, YALNIZ=fall)."""
import os

path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Mobil", "araclar", "cek.py")
exec(compile(open(path, encoding="utf-8").read(), path, "exec"), {"__file__": path, "__name__": "__main__"})
