"""
CompostIOT — ilustraciones de la guía completa.

Ejecutar dentro de la GUI de FreeCAD después de check_build.py (usa los BREP de
hardware-cad/build/). Convenciones de las figuras de montaje:
  - lo que se agrega en el paso va en su color de código;
  - lo que ya estaba montado va en gris claro.

Salida en docs-typst/assets/guia/:
  paso_*.png        figuras de montaje
  pieza_*.png       catálogo (fondo transparente)
  esc_*.png         vistas ortogonales recortadas al contorno exacto; sus
                    límites en mm quedan en escala.json para acotar en Typst
"""

import json
import math
import os
import sys

import FreeCAD as App
import FreeCADGui as Gui
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    "/home/mauricio/Documents/Proyectos/CompostIOT/hardware-cad/scripts"
sys.path.insert(0, HERE)
import importlib

import render_manual as RM
import scene
import sensors as S

importlib.reload(scene)
importlib.reload(S)
importlib.reload(RM)

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "docs-typst", "assets", "guia")
V = App.Vector

# Colores de código (los mismos de la tabla "Cómo leer la guía")
CODE = {
    "E1": (0.17, 0.42, 0.30),   # base emisor · verde
    "E2": (0.80, 0.62, 0.30),   # tapas · ocre
    "E3": (0.93, 0.47, 0.15),   # TPU · naranja
    "E4": (0.24, 0.36, 0.55),   # placa de módulos · azul pizarra
    "E5": (0.50, 0.34, 0.62),   # capuchón · morado
    "E6": (0.72, 0.20, 0.18),   # tapón · rojo
    "R1": (0.12, 0.47, 0.52),   # base receptor · azul verdoso
    "R2": (0.80, 0.62, 0.30),
    "R3": (0.42, 0.45, 0.50),   # soporte · gris pizarra
    # Variantes con batería 18650
    "E7": (0.17, 0.42, 0.30),   # base emisor con batería · verde (como E1)
    "E8": (0.24, 0.36, 0.55),   # placa de módulos sin reductor · azul pizarra (como E4)
    "R4": (0.12, 0.47, 0.52),   # compartimento de baterías del receptor · azul verdoso
    "R5": (0.42, 0.45, 0.50),   # tapa-soporte del compartimento · gris pizarra
}
K = dict(scene.COL)
K["celda"] = (0.10, 0.55, 0.32)
K["portapilas"] = (0.12, 0.12, 0.12)
K["bms"] = (0.10, 0.30, 0.75)
GHOST = (0.87, 0.88, 0.88)
GHOST_LINE = (0.60, 0.61, 0.61)
STEEL = (0.62, 0.63, 0.65)

VIEWS = dict(RM.VIEWS)
VIEWS.update({
    "top": ((0.0, 0.0, 1.0), (0, 1, 0)),
    "iso_bed": ((0.55, -0.85, 0.75), (0, 0, 1)),
})

SCALE = {}


class Shot(RM.Shot):
    def add(self, shape, color, transparency=0, lw=2.0, ghost=False):
        self.n += 1
        if ghost:
            return scene.add(self.doc, "o%03d" % self.n, shape, GHOST, transparency, 1.0, GHOST_LINE)
        return scene.add(self.doc, "o%03d" % self.n, shape, color, transparency, lw)

    def save(self, path, view="frente", w=1800, h=1300, bg="White", zoom=1.0):
        d, up = VIEWS[view]
        RM.VIEWS[view] = (d, up)
        return RM.Shot.save(self, path, view, w, h, bg, zoom)


def P(name):
    return os.path.join(OUT, name + ".png")


def moved(shape, dx=0.0, dy=0.0, dz=0.0):
    return RM.moved(shape, dx, dy, dz)


def screw(d, L, x, y, z_tip, dz=0.0):
    return RM.screw(d, L, x, y, z_tip, dz)


def bbox_of(shapes):
    bb = shapes[0].BoundBox
    for s in shapes[1:]:
        bb.add(s.BoundBox)
    return bb


# ------------------------------------------------------------------------------
# Orientación de impresión (igual que en los STL exportados)
# ------------------------------------------------------------------------------
def print_oriented(name, shape):
    s = shape.copy()
    if name in ("Emisor_Tapa", "Receptor_Tapa"):
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    elif name == "Emisor_Tapon_PG9_TPU":
        s.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    bb = s.BoundBox
    s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


# ------------------------------------------------------------------------------
# EMISOR — pasos
# ------------------------------------------------------------------------------
def emisor(E, M):
    H, W, LID_T, L = M["H"], M["W"], M["LID_T"], M["L"]
    glands = [E["prensaestopas_pH"], E["prensaestopas_12V"], E["prensaestopas_T"], E["prensaestopas_H"]]
    modules = [(E["buck_pcb"], K["ph"]), (E["buck_componentes"], K["bnc"]), (E["lm393_pcb"], K["ph"]),
               (E["lm393_componentes"], K["pcb"]), (E["perf_pcb"], K["perf"]), (E["perf_borneras"], K["bornera"]),
               (E["perf_header"], K["pcb"])]
    plate = [(E["Emisor_Placa_Modulos"], CODE["E4"])] + modules
    ttgo = [(E["ttgo_pcb"], K["pcb"]), (E["ttgo_sma"], K["sma"]), (E["ttgo_oled"], K["oled"])]
    lid_screws = [(sx * (L / 2.0 - M["BOSS_OFF"]), sy * (W / 2.0 - M["BOSS_OFF"])) for sx in (-1, 1) for sy in (-1, 1)]
    fr = M["FRAME"]
    ports = {p[0]: p for p in M["PORTS"]}

    def ghost(s, items):
        for it in items:
            sh = it[0] if isinstance(it, tuple) else it
            s.add(sh, None, ghost=True)

    # 5.1 ventana en la tapa
    s = Shot("G51")
    s.add(E["Emisor_Tapa"], CODE["E2"])
    wx, wy = M["lid_window_center"]()
    s.add(moved(E["acrilico"], dz=-28.0), K["acril"], 25)
    s.arrow((wx, wy, H - 22.0), (0, 0, 1), 16.0)
    s.save(P("paso_e1_ventana"), "atras_tapa")

    # 5.2 prensaestopas
    s = Shot("G52")
    s.add(E["Emisor_Base"], None, ghost=True)
    for g, name in zip(glands, ("pH", "12V", "T", "H")):
        _, x, d, z = ports[name]
        s.add(moved(g, dy=-30.0), K["gland"])
        s.arrow((x + 13.0, -W / 2.0 - 42.0, z), (0, 1, 0), 22.0)
    s.save(P("paso_e2_prensaestopas"), "abajo")

    # 5.3 placa de módulos fuera de la caja
    s = Shot("G53")
    s.add(E["Emisor_Placa_Modulos"], CODE["E4"])
    lift = 22.0
    for sh, c in modules:
        s.add(moved(sh, dz=lift), c)
    z_scr = M["PLATE_Z0"] + M["PLATE_T"] + M["MODULE_STANDOFF_H"] + 1.6
    hx, hy = M["LM393_C"][0] + S.LM393_HOLE[0], M["LM393_C"][1] + S.LM393_HOLE[1]
    s.add(screw(3.0, 6.0, hx, hy, z_scr - 6.0, lift + 14.0), STEEL)
    for (dx, dy) in S.PERF_HOLES:
        s.add(screw(2.0, 6.0, M["PERF_C"][0] + dx, M["PERF_C"][1] + dy, z_scr - 6.0, lift + 14.0), STEEL)
    s.arrow((M["BUCK_C"][0], M["BUCK_C"][1] + 16.0, z_scr + lift + 6.0), (0, 0, -1), 18.0)
    s.arrow((M["PERF_C"][0] + 40.0, M["PERF_C"][1], z_scr + lift + 6.0), (0, 0, -1), 18.0)
    s.save(P("paso_e3_placa"), "frente_alto")

    # 5.4 placa en la base
    s = Shot("G54")
    ghost(s, [E["Emisor_Base"]] + glands)
    lift = 34.0
    for sh, c in plate:
        s.add(moved(sh, dz=lift), c)
    for (x, y) in M["PLATE_SCREWS"]:
        s.add(screw(3.0, 6.0, x, y, 1.1, lift + 22.0), STEEL)
    s.arrow((-66.0, 40.0, H + 26.0), (0, 0, -1), 22.0)
    s.save(P("paso_e4_placa_base"), "frente_alto")

    # 5.5 TTGO
    s = Shot("G55")
    ghost(s, [E["Emisor_Base"]] + glands + plate)
    lift = 30.0
    for sh, c in ttgo:
        s.add(moved(sh, dz=lift), c)
    for (xs, ys) in S.C.TTGO_HOLES_S:
        p = fr.pt(xs, ys)
        s.add(screw(2.0, 6.0, p.x, p.y, fr.zf - 5.0, lift + 18.0), STEEL)
    p = fr.pt(0, 0)
    s.arrow((p.x + 40.0, p.y, H + 30.0), (0, 0, -1), 20.0)
    s.save(P("paso_e5_ttgo"), "frente_alto")

    # 5.6 antena
    s = Shot("G56")
    ghost(s, [E["Emisor_Base"]] + glands + plate + ttgo)
    s.add(moved(E["ttgo_antena"], dy=-28.0), K["antena"])
    ap, _ = fr.sma_axis()
    s.arrow((ap.x + 12.0, -W / 2.0 - 70.0, ap.z), (0, 1, 0), 18.0)
    s.save(P("paso_e6_antena"), "abajo")

    # 5.7 cables por los prensaestopas
    s = Shot("G57")
    ghost(s, [E["Emisor_Base"]] + glands + plate + ttgo + [E["ttgo_antena"]])
    cable_col = {"pH": (0.18, 0.49, 0.20), "12V": (0.43, 0.30, 0.25), "T": (0.98, 0.66, 0.15), "H": (0.08, 0.40, 0.75)}
    for name in ("pH", "12V", "T", "H"):
        _, x, d, z = ports[name]
        cd = 6.0 if name in ("pH", "12V") else 4.5
        s.add(S.C.cyl_y(x, -W / 2.0 - 90.0, z, cd / 2.0, 120.0), cable_col[name])
        s.arrow((x + 12.0, -W / 2.0 - 60.0, z), (0, 1, 0), 18.0)
    s.save(P("paso_e7_cables"), "abajo")

    # 5.8 empaque
    s = Shot("G58")
    ghost(s, [E["Emisor_Base"]] + glands + plate + ttgo + [E["ttgo_antena"]])
    s.add(moved(E["Emisor_Empaque_TPU"], dz=22.0), CODE["E3"])
    s.arrow((L / 2.0 - 3.25, 0.0, H + 32.0), (0, 0, -1), 14.0)
    s.save(P("paso_e8_empaque"), "frente_alto")

    # 5.9 tapa
    s = Shot("G59")
    ghost(s, [E["Emisor_Base"]] + glands + plate + ttgo + [E["ttgo_antena"], E["Emisor_Empaque_TPU"]])
    lift = 40.0
    s.add(moved(E["Emisor_Tapa"], dz=lift), CODE["E2"])
    s.add(moved(E["acrilico"], dz=lift), K["acril"], 30)
    for (x, y) in lid_screws:
        s.add(screw(3.0, 12.0, x, y, H + LID_T - 2.0 - 12.0, lift + 26.0), STEEL)
    s.arrow((-L / 2.0 - 8.0, 0.0, H + lift + 26.0), (0, 0, -1), 22.0)
    s.save(P("paso_e9_tapa"), "frente")

    final = [(E["Emisor_Base"], CODE["E1"])] + [(g, K["gland"]) for g in glands] + [
        (E["ttgo_antena"], K["antena"]), (E["Emisor_Tapa"], CODE["E2"]), (E["acrilico"], K["acril"]),
        (E["ttgo_oled"], K["oled"])]
    for view, fname in (("frente", "paso_e10_frente"), ("abajo", "paso_e10_abajo")):
        s = Shot("G510")
        for sh, c in final:
            s.add(sh, c, 30 if sh is E["acrilico"] else 0)
        for (x, y) in lid_screws:
            s.add(screw(3.0, 12.0, x, y, H + LID_T - 2.0 - 12.0), STEEL)
        s.save(P(fname), view)

    # Despiece (portadilla de la parte del emisor): todo en color
    s = Shot("G500")
    s.add(E["Emisor_Base"], CODE["E1"])
    for g in glands:
        s.add(g, K["gland"])
    for sh, c in plate:
        s.add(moved(sh, dz=22.0), c)
    for sh, c in ttgo:
        s.add(moved(sh, dz=62.0), c)
    s.add(moved(E["ttgo_antena"], dy=-34.0), K["antena"])
    s.add(moved(E["Emisor_Empaque_TPU"], dz=96.0), CODE["E3"])
    s.add(moved(E["acrilico"], dz=118.0), K["acril"], 30)
    s.add(moved(E["Emisor_Tapa"], dz=134.0), CODE["E2"])
    s.save(P("despiece_emisor"), "despiece", 1800, 1500)

    # Capuchón de la horquilla (paso de electrónica)
    s = Shot("G44")
    fk = S.fork_ref()
    s.add(fk["pcb"], K["perf"])
    s.add(fk["pines"], STEEL)
    lift = 30.0
    cap = moved(E["Sonda_Humedad_Capuchon"], dy=(S.FORK_T + S.FORK_PIN_H + 1.5) / 2.0 - S.FORK_T / 2.0 - 0.4,
                dz=S.FORK_HEAD_L - S.CAP_COVER + lift)
    s.add(cap, CODE["E5"])
    s.add(moved(fk["cable"], dz=lift + 4.0), K["pcb"])
    s.arrow((20.0, 0.0, S.FORK_HEAD_L + lift + 4.0), (0, 0, -1), 22.0)
    s.save(P("paso_capuchon"), "sensor", 1300, 1700)

    # Elevación frontal a escala (portada): vista desde el frente, sin perspectiva
    shapes = [(E["Emisor_Base"], CODE["E1"]), (E["Emisor_Tapa"], CODE["E2"]), (E["acrilico"], K["acril"]),
              (E["ttgo_oled"], K["oled"]), (E["ttgo_antena"], K["antena"])] + [(g, K["gland"]) for g in glands]
    s = Shot("GEL")
    for sh, c in shapes:
        s.add(sh, c, 20 if sh is E["acrilico"] else 0, 1.6)
    for (x, y) in lid_screws:
        s.add(screw(3.0, 12.0, x, y, H + LID_T - 2.0 - 12.0), STEEL)
    bb = bbox_of([x[0] for x in shapes])
    SCALE["esc_emisor_frente"] = dict(x0=bb.XMin, x1=bb.XMax, y0=bb.YMin, y1=bb.YMax)
    s.save(P("esc_emisor_frente"), "top", 2000, 1600, "Transparent")


# ------------------------------------------------------------------------------
# RECEPTOR — pasos
# ------------------------------------------------------------------------------
def receptor(R, M):
    H, LID_T = M["H"], M["LID_T"]
    ttgo = [(R["ttgo_pcb"], K["pcb"]), (R["ttgo_sma"], K["sma"]), (R["ttgo_oled"], K["oled"])]
    fr = M["FRAME"]

    s = Shot("GR1")
    s.add(R["Receptor_Base"], CODE["R1"])
    lift = 26.0
    for sh, c in ttgo:
        s.add(moved(sh, dz=lift), c)
    for (xs, ys) in S.C.TTGO_HOLES_S:
        p = fr.pt(xs, ys)
        s.add(screw(2.0, 6.0, p.x, p.y, fr.zf - 5.0, lift + 16.0), STEEL)
    s.arrow((M["XI1"] + 10.0, 0.0, H + 26.0), (0, 0, -1), 18.0)
    s.save(P("paso_r1_ttgo"), "frente_alto")

    s = Shot("GR2")
    s.add(R["Receptor_Base"], None, ghost=True)
    for sh, c in ttgo:
        s.add(sh, None, ghost=True)
    s.add(moved(R["ttgo_antena"], dy=26.0), K["antena"])
    ap, _ = fr.sma_axis()
    s.arrow((ap.x + 12.0, M["YI1"] + 70.0, ap.z), (0, -1, 0), 18.0)
    s.save(P("paso_r2_antena"), "frente_alto")

    s = Shot("GR3")
    for sh in [R["Receptor_Base"], R["ttgo_antena"]] + [t[0] for t in ttgo]:
        s.add(sh, None, ghost=True)
    lift = 30.0
    s.add(moved(R["Receptor_Tapa"], dz=lift), CODE["R2"])
    for (bx, by, br) in M["BOSSES"]:
        s.add(screw(3.0, 10.0, bx, by, H + LID_T - 1.6 - 10.0, lift + 20.0), STEEL)
    s.arrow((M["XI0"] - 10.0, 0.0, H + 50.0), (0, 0, -1), 18.0)
    s.save(P("paso_r3_tapa"), "frente")

    box = [(R["Receptor_Base"], CODE["R1"]), (R["Receptor_Tapa"], CODE["R2"]), (R["ttgo_antena"], K["antena"]),
           (R["ttgo_oled"], K["oled"])]
    t = 2.6
    depth = H + LID_T + M["STAND_DEPTH_GAP"]
    th = math.radians(M["STAND_TILT"])
    dz = (depth + t) * math.sin(th) - 0.6

    def to_stand(sh, extra=0.0):
        x = sh.copy()
        x.translate(V(0, 0, -(H + LID_T)))
        x.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        x.translate(V(0, M["STAND_DEPTH_GAP"] / 2.0, t - M["OY0"] + extra))
        x.rotate(V(0, 0, 0), V(1, 0, 0), -M["STAND_TILT"])
        x.translate(V(0, 0, dz))
        return x

    s = Shot("GR4")
    s.add(R["Receptor_Soporte"], CODE["R3"])
    for sh, c in box:
        s.add(to_stand(sh, 35.0), None, ghost=True)
    s.arrow((M["OX1"] + 8.0, 0.0, 70.0), (0, 0, -1), 20.0)
    s.save(P("paso_r4_soporte"), "pieza_z")

    s = Shot("GR5")
    s.add(R["Receptor_Soporte"], CODE["R3"])
    for sh, c in box:
        s.add(to_stand(sh), c)
    s.save(P("paso_r5_terminado"), "pieza_z")

    s = Shot("GR0")
    s.add(R["Receptor_Base"], CODE["R1"])
    for sh, c in ttgo:
        s.add(moved(sh, dz=24.0), c)
    s.add(moved(R["ttgo_antena"], dy=24.0), K["antena"])
    s.add(moved(R["Receptor_Tapa"], dz=52.0), CODE["R2"])
    s.save(P("despiece_receptor"), "despiece", 1800, 1400)

    shapes = [(R["Receptor_Base"], CODE["R1"]), (R["Receptor_Tapa"], CODE["R2"]), (R["ttgo_oled"], K["oled"]),
              (R["ttgo_antena"], K["antena"])]
    s = Shot("GREL")
    for sh, c in shapes:
        s.add(sh, c, 0, 1.6)
    for (bx, by, br) in M["BOSSES"]:
        s.add(screw(3.0, 10.0, bx, by, H + LID_T - 1.6 - 10.0), STEEL)
    bb = bbox_of([x[0] for x in shapes])
    SCALE["esc_receptor_frente"] = dict(x0=bb.XMin, x1=bb.XMax, y0=bb.YMin, y1=bb.YMax)
    s.save(P("esc_receptor_frente"), "top", 1400, 1600, "Transparent")


# ------------------------------------------------------------------------------
# Catálogo de piezas impresas y componentes
# ------------------------------------------------------------------------------
PRINTED = {
    "E1": "Emisor_Base", "E2": "Emisor_Tapa", "E3": "Emisor_Empaque_TPU", "E4": "Emisor_Placa_Modulos",
    "E5": "Sonda_Humedad_Capuchon", "E6": "Emisor_Tapon_PG9_TPU", "R1": "Receptor_Base", "R2": "Receptor_Tapa",
    "R3": "Receptor_Soporte",
}


def catalog(E, R):
    dims = {}
    src = dict(E)
    src.update(R)
    for code, name in PRINTED.items():
        sh = src[name]
        po = print_oriented(name, sh)
        bb = po.BoundBox
        dims[code] = [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)]
        s = Shot("C_" + code)
        s.add(sh, CODE[code])
        view = "pieza_z" if code in ("E5",) else "pieza"
        s.save(P("pieza_" + code), view, 900, 700, "Transparent")
    SCALE["dims"] = dims

    comps = {
        "ttgo": [(E["ttgo_pcb"], K["pcb"]), (E["ttgo_sma"], K["sma"]), (E["ttgo_oled"], K["oled"])],
        "antena": [(E["ttgo_antena"], K["antena"])],
        "reductor": [(E["buck_pcb"], K["ph"]), (E["buck_componentes"], K["bnc"])],
        "lm393": [(E["lm393_pcb"], K["ph"]), (E["lm393_componentes"], K["pcb"])],
        "perfboard": [(E["perf_pcb"], K["perf"]), (E["perf_borneras"], K["bornera"]), (E["perf_header"], K["pcb"])],
        "pg9": [(E["prensaestopas_12V"], K["gland"])],
        "pg7": [(E["prensaestopas_T"], K["gland"])],
        "acrilico": [(E["acrilico"], K["acril"])],
    }
    fk = S.fork_ref()
    comps["horquilla"] = [(fk["pcb"], K["perf"]), (fk["pines"], STEEL)]
    ds = S.ds18b20_ref(40.0)
    comps["ds18b20"] = [(ds["tubo"], STEEL), (ds["cable"], K["pcb"])]
    for name, shapes in comps.items():
        s = Shot("K_" + name)
        for sh, c in shapes:
            s.add(sh, c, 30 if c == K["acril"] else 0)
        view = "pieza_z" if name == "ds18b20" else ("sensor" if name == "horquilla" else "pieza")
        s.save(P("comp_" + name), view, 900, 700, "Transparent")


# ------------------------------------------------------------------------------
# Placas de impresión (cama 220 × 220 vista desde arriba, a escala)
# ------------------------------------------------------------------------------
PLATES = {
    "placa_1": [("E1", 14.0, 58.3)],
    "placa_2": [("E2", 32.0, 8.0), ("E4", 46.0, 120.0), ("E5", 186.0, 148.0)],
    "placa_3": [("R3", 57.0, 10.0), ("R1", 14.0, 92.0), ("R2", 112.0, 92.0)],
    "placa_4": [("E3", 34.0, 62.0), ("E6", 99.3, 99.3)],
}


def bed_shapes():
    bed = Part.makeBox(220, 220, 0.6, V(0, 0, -0.6))
    lines = []
    for i in range(0, 221, 10):
        w = 0.5 if i % 50 else 0.9
        lines.append(Part.makeBox(w, 220, 0.1, V(i - w / 2.0, 0, 0)))
        lines.append(Part.makeBox(220, w, 0.1, V(0, i - w / 2.0, 0)))
    return bed, Part.makeCompound(lines)


def plates(E, R):
    src = dict(E)
    src.update(R)
    for pname, items in PLATES.items():
        s = Shot("P_" + pname)
        bed, grid = bed_shapes()
        s.add(bed, (0.95, 0.95, 0.93), 0, 0.6)
        s.add(grid, (0.78, 0.80, 0.80), 0, 0.2)
        for code, x, y in items:
            po = print_oriented(PRINTED[code], src[PRINTED[code]])
            po.translate(V(x, y, 0.1))
            bb = po.BoundBox
            assert bb.XMax <= 220.0 and bb.YMax <= 220.0, (pname, code, bb)
            s.add(po, CODE[code], 0, 1.2)
        SCALE["esc_" + pname] = dict(x0=0, x1=220, y0=0, y1=220)
        s.save(P("esc_" + pname), "top", 1500, 1500, "Transparent")
    # Orientación de impresión: todas las piezas del emisor en fila, vista isométrica
    s = Shot("P_orient")
    x = 0.0
    for code in ("E1", "E2", "E4", "E5", "E3", "E6"):
        po = print_oriented(PRINTED[code], src[PRINTED[code]])
        po.translate(V(x, 0, 0))
        s.add(po, CODE[code])
        x += po.BoundBox.XLength + 14.0
    s.save(P("orientacion"), "iso_bed", 2200, 1000)


# ------------------------------------------------------------------------------
# VARIANTES CON BATERÍA 18650 (emisor 2×18650 interno, receptor con respaldo)
# ------------------------------------------------------------------------------
PRINTED_BAT = {"E7": "EmisorBat_Base", "E8": "EmisorBat_Placa_Modulos",
               "R4": "Receptor_Bateria_Caja", "R5": "Receptor_Bateria_Tapa_Soporte"}


def load_emisor_bateria():
    n = "emisor_bateria"
    d = {k: RM.brep(n, k) for k in ("EmisorBat_Base", "EmisorBat_Placa_Modulos", "Emisor_Tapa",
                                    "Emisor_Empaque_TPU", "Emisor_Tapon_PG9_TPU")}
    for r in ("ttgo_pcb", "ttgo_sma", "ttgo_oled", "ttgo_antena", "lm393_pcb", "lm393_componentes", "perf_pcb",
              "perf_borneras", "perf_header", "acrilico", "prensaestopas_T", "prensaestopas_H", "portapilas_1",
              "celda_1", "portapilas_2", "celda_2", "bms"):
        d[r] = RM.brep(n, "Ref_" + r)
    return d


def load_receptor_bateria():
    n = "receptor_bateria"
    d = {k: RM.brep(n, k) for k in ("Receptor_Bateria_Caja", "Receptor_Bateria_Tapa_Soporte")}
    for r in ("portapilas_1", "celda_1", "portapilas_2", "celda_2", "bms"):
        d[r] = RM.brep(n, "Ref_" + r)
    return d


def baterias(R):
    """Figuras de montaje y catálogo de las variantes con batería. R = piezas del receptor
    de red (la caja del receptor no cambia y se apoya en la tapa-soporte con batería)."""
    MB = scene.load_module("build_emisor_bateria.py")
    MRB = scene.load_module("build_receptor_bateria.py")
    B = load_emisor_bateria()
    RB = load_receptor_bateria()
    H, W, LID_T, L = MB["H"], MB["W"], MB["LID_T"], MB["L"]
    cells = [(B["portapilas_1"], K["portapilas"]), (B["celda_1"], K["celda"]),
             (B["portapilas_2"], K["portapilas"]), (B["celda_2"], K["celda"]), (B["bms"], K["bms"])]
    modules = [(B["lm393_pcb"], K["ph"]), (B["lm393_componentes"], K["pcb"]), (B["perf_pcb"], K["perf"]),
               (B["perf_borneras"], K["bornera"]), (B["perf_header"], K["pcb"])]
    plate = [(B["EmisorBat_Placa_Modulos"], CODE["E8"])] + modules
    ttgo = [(B["ttgo_pcb"], K["pcb"]), (B["ttgo_sma"], K["sma"]), (B["ttgo_oled"], K["oled"])]
    glands = [B["prensaestopas_T"], B["prensaestopas_H"]]
    ports = {p[0]: p for p in MB["PORTS"]}
    plugs = [B["Emisor_Tapon_PG9_TPU"], moved(B["Emisor_Tapon_PG9_TPU"], dx=ports["12V"][1] - ports["pH"][1])]

    # B1: portapilas y BMS en el piso de la base
    s = Shot("GB1")
    s.add(B["EmisorBat_Base"], CODE["E7"])
    for g in glands:
        s.add(g, None, ghost=True)
    for sh, c in cells:
        s.add(moved(sh, dz=30.0), c)
    for tx in MB["TIE_X"]:
        s.arrow((tx, 12.0, 62.0), (0, 0, -1), 18.0)
    s.save(P("paso_b1_portapilas"), "frente_alto")

    # B2: placa de módulos (sin reductor) sobre las columnas
    s = Shot("GB2")
    for sh in [B["EmisorBat_Base"]] + glands + [c[0] for c in cells]:
        s.add(sh, None, ghost=True)
    lift = 34.0
    for sh, c in plate:
        s.add(moved(sh, dz=lift), c)
    for (x, y) in MB["PLATE_SCREWS"]:
        s.add(screw(3.0, 6.0, x, y, MB["PLATE_Z0"] - 4.9, lift + 22.0), STEEL)
    s.arrow((-66.0, 40.0, H + 26.0), (0, 0, -1), 22.0)
    s.save(P("paso_b2_placa"), "frente_alto")

    # B3: tapones TPU en los pasos de pH y 12 V
    s = Shot("GB3")
    s.add(B["EmisorBat_Base"], None, ghost=True)
    for g in glands:
        s.add(g, K["gland"])
    for pl, name in zip(plugs, ("pH", "12V")):
        _, x, d, z = ports[name]
        s.add(moved(pl, dy=-26.0), CODE["E6"])
        s.arrow((x + 13.0, -W / 2.0 - 40.0, z), (0, 1, 0), 20.0)
    s.save(P("paso_b3_tapones"), "abajo")

    # Despiece del emisor con batería
    s = Shot("GB0")
    s.add(B["EmisorBat_Base"], CODE["E7"])
    for g in glands:
        s.add(g, K["gland"])
    for pl in plugs:
        s.add(pl, CODE["E6"])
    for sh, c in cells:
        s.add(moved(sh, dz=14.0), c)
    for sh, c in plate:
        s.add(moved(sh, dz=40.0), c)
    for sh, c in ttgo:
        s.add(moved(sh, dz=74.0), c)
    s.add(moved(B["ttgo_antena"], dy=-34.0), K["antena"])
    s.add(moved(B["Emisor_Empaque_TPU"], dz=104.0), CODE["E3"])
    s.add(moved(B["acrilico"], dz=124.0), K["acril"], 30)
    s.add(moved(B["Emisor_Tapa"], dz=140.0), CODE["E2"])
    s.save(P("despiece_emisor_bateria"), "despiece", 1800, 1600)

    # Receptor: compartimento + portapilas
    rcells = [(RB["portapilas_1"], K["portapilas"]), (RB["celda_1"], K["celda"]),
              (RB["portapilas_2"], K["portapilas"]), (RB["celda_2"], K["celda"]), (RB["bms"], K["bms"])]
    s = Shot("GRB1")
    s.add(RB["Receptor_Bateria_Caja"], CODE["R4"])
    for sh, c in rcells:
        s.add(moved(sh, dz=30.0), c)
    s.arrow((0.0, 12.0, 40.0), (0, 0, -1), 18.0)
    s.save(P("paso_rb1_compartimento"), "frente_alto")

    # Receptor terminado sobre la tapa-soporte con batería
    MR = scene.load_module("build_receptor.py")
    Hr, LIDr = MR["H"], MR["LID_T"]
    t = 2.6
    depth = Hr + LIDr + MR["STAND_DEPTH_GAP"]
    th = math.radians(MR["STAND_TILT"])
    dz = (depth + t) * math.sin(th) - 0.6

    def to_stand(sh):
        x = sh.copy()
        x.translate(V(0, 0, -(Hr + LIDr)))
        x.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        x.translate(V(0, MR["STAND_DEPTH_GAP"] / 2.0, t - MR["OY0"]))
        x.rotate(V(0, 0, 0), V(1, 0, 0), -MR["STAND_TILT"])
        x.translate(V(0, 0, dz))
        return x

    box = [(R["Receptor_Base"], CODE["R1"]), (R["Receptor_Tapa"], CODE["R2"]), (R["ttgo_antena"], K["antena"]),
           (R["ttgo_oled"], K["oled"])]
    s = Shot("GRB2")
    s.add(RB["Receptor_Bateria_Caja"], CODE["R4"])
    s.add(RB["Receptor_Bateria_Tapa_Soporte"], CODE["R5"])
    for sh, c in box:
        s.add(to_stand(sh), c)
    s.save(P("paso_rb2_terminado"), "pieza_z")

    # Catálogo de las piezas nuevas
    src = dict(B)
    src.update(RB)
    dims = SCALE.setdefault("dims", {})
    if not dims and os.path.exists(os.path.join(OUT, "escala.json")):
        dims.update(json.load(open(os.path.join(OUT, "escala.json"))).get("dims", {}))
    for code, name in PRINTED_BAT.items():
        sh = src[name]
        bb = sh.BoundBox                       # se imprimen tal como están modeladas (fondo en la cama)
        dims[code] = [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)]
        s = Shot("C_" + code)
        s.add(sh, CODE[code])
        s.save(P("pieza_" + code), "pieza", 900, 700, "Transparent")
    comps = {"portapilas": [(B["portapilas_1"], K["portapilas"]), (B["celda_1"], K["celda"])],
             "bms": [(B["bms"], K["bms"])]}
    for name, shapes in comps.items():
        s = Shot("K_" + name)
        for sh, c in shapes:
            s.add(sh, c)
        s.save(P("comp_" + name), "pieza", 900, 700, "Transparent")


def run(which=("emisor", "receptor", "catalogo", "placas", "baterias")):
    os.makedirs(OUT, exist_ok=True)
    ME = scene.load_module("build_emisor.py")
    MR = scene.load_module("build_receptor.py")
    E = RM.load_emisor()
    R = RM.load_receptor()
    if "emisor" in which:
        emisor(E, ME)
    if "receptor" in which:
        receptor(R, MR)
    if "catalogo" in which:
        catalog(E, R)
    if "placas" in which:
        plates(E, R)
    if "baterias" in which:
        baterias(R)
    path = os.path.join(OUT, "escala.json")
    old = {}
    if os.path.exists(path):
        old = json.load(open(path))
    old.update(SCALE)
    json.dump(old, open(path, "w"), indent=1)
    return "ok"
