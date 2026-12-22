"""
Utilidades de grabado en bajo relieve (deboss) para carcasas CompostIOT:
- Texto con tildes a partir de una fuente TTF
- Leyenda: "Maestría en Educación Sostenible y Gestión Ambiental Territorial"
"""

import os

import FreeCAD as App
import Part

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + os.sep
FONT_FILE = "NotoSans-Bold.ttf"


def make_text_cutout(text, cx, cy, z_top, font_size=3.6, depth=0.65, align="center", max_width=None):
    """
    Convierte una cadena UTF-8 (con tildes) en sólidos 3D listos para vaciado en bajo relieve.
    Usa FaceMakerBullseye para preservar huecos internos de letras (o, a, e, ó, í).
    Si max_width está definido y el texto excede ese ancho, escala proporcionalmente en XY para que siempre encaje.
    """
    char_wire_lists = Part.makeWireString(text, FONT_DIR, FONT_FILE, float(font_size), 0.0)
    faces = []

    for wires in char_wire_lists:
        if not wires:
            continue
        try:
            faces.append(Part.makeFace(wires, "Part::FaceMakerBullseye"))
        except Exception:
            for w in wires:
                try:
                    faces.append(Part.Face(w))
                except Exception:
                    pass

    if not faces:
        return None

    comp_2d = Part.makeCompound(faces)
    bb = comp_2d.BoundBox
    if max_width and bb.XLength > max_width:
        scale = float(max_width) / bb.XLength
        m = App.Matrix()
        m.scale(scale, scale, 1.0)
        comp_2d = comp_2d.transformGeometry(m)
        bb = comp_2d.BoundBox

    z0 = z_top - depth
    h = depth + 0.35

    if align == "left":
        dx = cx - bb.XMin
    elif align == "right":
        dx = cx - bb.XMax
    else:
        dx = cx - (bb.XMin + bb.XMax) / 2.0

    dy = cy - (bb.YMin + bb.YMax) / 2.0
    dz = z0 - bb.ZMin
    comp_2d.translate(App.Vector(dx, dy, dz))
    return comp_2d.extrude(App.Vector(0, 0, h))


def make_institutional_mark(
    cx_text,
    cy_text,
    z_top,
    text_font=3.5,
    line_gap=4.9,
    text_align="left",
    max_text_width=None,
    depth=0.65,
):
    """Leyenda en dos líneas: 'Maestría en Educación Sostenible' / 'y Gestión Ambiental Territorial'."""
    parts = []
    # Ambas líneas usan la misma escala (la de la línea más larga) para uniformidad tipográfica
    ref_len_1 = len("Maestría en Educación Sostenible")
    ref_len_2 = len("y Gestión Ambiental Territorial")
    w1 = max_text_width
    w2 = max_text_width * (float(ref_len_2) / float(ref_len_1)) if max_text_width else None
    for txt, dy, w in (("Maestría en Educación Sostenible", line_gap / 2.0, w1),
                       ("y Gestión Ambiental Territorial", -line_gap / 2.0, w2)):
        t = make_text_cutout(txt, cx_text, cy_text + dy, z_top, font_size=text_font, depth=depth,
                             align=text_align, max_width=w)
        if t:
            parts.append(t)
    return Part.makeCompound(parts)
