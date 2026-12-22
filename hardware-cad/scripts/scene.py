"""
CompostIOT — construcción de escenas (documento FreeCAD con colores) para
verificación de interferencias y renders del manual de ensamble.
Requiere la GUI de FreeCAD para colores y capturas.
"""

import os
import runpy
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# Paleta sobria: piezas impresas en colores de filamento reales
COL = {
    "base": (0.18, 0.40, 0.29),        # PETG verde
    "tapa": (0.90, 0.90, 0.87),        # PETG/ASA blanco hueso
    "tpu": (0.93, 0.45, 0.12),         # TPU naranja
    "placa": (0.80, 0.80, 0.76),       # PETG gris claro
    "pcb": (0.08, 0.09, 0.10),
    "oled": (0.10, 0.16, 0.30),
    "sma": (0.83, 0.68, 0.30),
    "antena": (0.12, 0.12, 0.12),
    "ph": (0.12, 0.32, 0.72),
    "bnc": (0.75, 0.75, 0.75),
    "perf": (0.18, 0.52, 0.28),
    "bornera": (0.10, 0.55, 0.30),
    "gland": (0.15, 0.15, 0.15),
    "acril": (0.75, 0.88, 0.95),
    "flecha": (0.85, 0.15, 0.10),
    "tornillo": (0.55, 0.56, 0.58),
}


def load_module(name):
    return runpy.run_path(os.path.join(HERE, name), run_name="scene")


def add(doc, name, shape, color, transparency=0, lw=1.2, line=(0.05, 0.05, 0.05)):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if App.GuiUp:
        v = o.ViewObject
        v.ShapeColor = color
        v.Transparency = transparency
        v.LineWidth = lw
        v.LineColor = line
    return o


def interference(doc, printed, refs, tol=0.01):
    out = []
    for p in printed:
        sp = doc.getObject(p).Shape
        for r in refs:
            sr = doc.getObject(r).Shape
            if not sp.BoundBox.intersect(sr.BoundBox):
                continue
            try:
                v = sp.common(sr).Volume
            except Exception:
                v = -1.0
            if abs(v) > tol:
                out.append((p, r, round(v, 2)))
    return out
