"""
CompostIOT — renders del manual de ensamble (estilo instructivo por pasos).

Ejecutar DENTRO de la GUI de FreeCAD, después de check_build.py (que deja las
piezas como BREP en hardware-cad/build/<nodo>/). Aquí no hay operaciones
booleanas pesadas: solo se cargan formas, se colocan, se colorean y se fotografían.

Salida: docs-typst/assets/pasos/*.png y docs-typst/assets/piezas/*.png
"""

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

import scene
import sensors as S

importlib.reload(scene)
importlib.reload(S)

ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.path.join(ROOT, "hardware-cad", "build")
OUT_STEPS = os.path.join(ROOT, "docs-typst", "assets", "pasos")
OUT_PARTS = os.path.join(ROOT, "docs-typst", "assets", "piezas")
K = scene.COL
V = App.Vector


def brep(node, name):
    s = Part.Shape()
    s.read(os.path.join(BUILD, node, name + ".brep"))
    return s


def moved(shape, dx=0.0, dy=0.0, dz=0.0, rot=None):
    s = shape.copy()
    if rot is not None:
        center, axis, ang = rot
        s.rotate(center, axis, ang)
    s.translate(V(dx, dy, dz))
    return s


def cam_rotation(d, up=(0, 1, 0)):
    z = V(*d)
    z.normalize()
    u = V(*up)
    x = u.cross(z)
    x.normalize()
    y = z.cross(x)
    m = App.Matrix(x.x, y.x, z.x, 0, x.y, y.y, z.y, 0, x.z, y.z, z.z, 0, 0, 0, 0, 1)
    return App.Placement(m).Rotation


VIEWS = {
    "frente": ((0.55, 0.42, 1.0), (0, 1, 0)),
    "despiece": ((1.0, 0.5, 0.62), (0, 1, 0)),
    "frente_alto": ((0.45, 0.9, 1.0), (0, 1, 0)),
    "abajo": ((0.45, -0.85, 0.75), (0, 1, 0)),
    "atras_tapa": ((0.45, 0.5, -1.0), (0, 1, 0)),
    "pieza": ((0.6, 0.45, 1.0), (0, 1, 0)),
    "pieza_z": ((0.7, -0.55, 0.9), (0, 0, 1)),
    "sensor": ((0.45, -1.0, 0.35), (0, 0, 1)),
}


class Shot:
    def __init__(self, name):
        if name in App.listDocuments():
            App.closeDocument(name)
        self.doc = App.newDocument(name)
        self.n = 0

    def add(self, shape, color, transparency=0, lw=2.0):
        self.n += 1
        return scene.add(self.doc, "o%03d" % self.n, shape, color, transparency, lw)

    def arrow(self, p, d, length, r=1.3):
        return self.add(S.C.arrow(V(*p), V(*d), length, r), K["flecha"], 0, 1.0)

    def save(self, path, view="frente", w=1800, h=1300, bg="White", zoom=1.0):
        self.doc.recompute()
        Gui.Selection.clearSelection()
        gd = Gui.getDocument(self.doc.Name)
        Gui.setActiveDocument(self.doc.Name)
        v = gd.ActiveView
        try:
            v.setCameraType("Orthographic")
        except Exception:
            pass
        d, up = VIEWS[view]
        v.setCameraOrientation(cam_rotation(d, up))
        v.fitAll()
        if zoom != 1.0:
            cam = v.getCameraNode()
            try:
                cam.height.setValue(cam.height.getValue() / zoom)
            except Exception:
                pass
        os.makedirs(os.path.dirname(path), exist_ok=True)
        v.saveImage(path, w, h, bg)
        App.closeDocument(self.doc.Name)


# ------------------------------------------------------------------------------
# Carga de piezas
# ------------------------------------------------------------------------------
def load_emisor():
    n = "emisor"
    d = {k: brep(n, k) for k in ("Emisor_Base", "Emisor_Tapa", "Emisor_Empaque_TPU", "Emisor_Tapon_PG9_TPU",
                                 "Emisor_Placa_Modulos", "Sonda_Humedad_Capuchon")}
    for r in ("ttgo_pcb", "ttgo_sma", "ttgo_oled", "ttgo_antena", "buck_pcb", "buck_componentes", "lm393_pcb",
              "lm393_componentes", "perf_pcb", "perf_borneras", "perf_header", "acrilico", "prensaestopas_pH",
              "prensaestopas_12V", "prensaestopas_T", "prensaestopas_H"):
        d[r] = brep(n, "Ref_" + r)
    return d


def load_receptor():
    n = "receptor"
    d = {k: brep(n, k) for k in ("Receptor_Base", "Receptor_Tapa", "Receptor_Soporte")}
    for r in ("ttgo_pcb", "ttgo_sma", "ttgo_oled", "ttgo_antena"):
        d[r] = brep(n, "Ref_" + r)
    return d


def screw(d, length, x, y, z_tip, dz=0.0):
    return moved(S.screw_ref(d, length), x, y, z_tip + dz)


# ------------------------------------------------------------------------------
# EMISOR
# ------------------------------------------------------------------------------
def emisor_steps(E, M):
    """E: piezas cargadas; M: módulo build_emisor (parámetros)."""
    H, W, LID_T = M["H"], M["W"], M["LID_T"]
    base_glands = [(E["prensaestopas_pH"], K["gland"]), (E["prensaestopas_12V"], K["gland"]),
                   (E["prensaestopas_T"], K["gland"]), (E["prensaestopas_H"], K["gland"])]
    ttgo = [(E["ttgo_pcb"], K["pcb"]), (E["ttgo_sma"], K["sma"]), (E["ttgo_oled"], K["oled"])]
    module_plate = [(E["Emisor_Placa_Modulos"], K["placa"]), (E["buck_pcb"], K["ph"]), (E["buck_componentes"], K["bnc"]),
                    (E["lm393_pcb"], K["ph"]), (E["lm393_componentes"], K["pcb"]),
                    (E["perf_pcb"], K["perf"]), (E["perf_borneras"], K["bornera"]), (E["perf_header"], K["pcb"])]
    lid_screws = [(sx * (M["L"] / 2.0 - M["BOSS_OFF"]), sy * (W / 2.0 - M["BOSS_OFF"])) for sx in (-1, 1) for sy in (-1, 1)]

    def base(shot, glands=True):
        shot.add(E["Emisor_Base"], K["base"])
        if glands:
            for s, c in base_glands:
                shot.add(s, c)

    # 1 — ventana de acrílico en la tapa (vista desde atrás de la tapa)
    s = Shot("E01")
    s.add(E["Emisor_Tapa"], K["tapa"])
    wx, wy = M["lid_window_center"]()
    s.add(moved(E["acrilico"], dz=-28.0), K["acril"], 35)
    s.arrow((wx, wy, H - 22.0), (0, 0, 1), 16.0)
    s.save(os.path.join(OUT_STEPS, "e01_acrilico.png"), "atras_tapa")

    # 2 — prensaestopas
    s = Shot("E02")
    s.add(E["Emisor_Base"], K["base"])
    for (g, c), (name, x, d, z) in zip(base_glands, [p for p in M["PORTS"] if p[0] in ("pH", "12V", "T", "H")]):
        s.add(moved(g, dy=-30.0), c)
        s.arrow((x + 12.0, -W / 2.0 - 40.0, z), (0, 1, 0), 22.0)
    s.save(os.path.join(OUT_STEPS, "e02_prensaestopas.png"), "abajo")

    # 3 — subconjunto placa de módulos (fuera de la caja)
    s = Shot("E03")
    s.add(E["Emisor_Placa_Modulos"], K["placa"])
    lift = 22.0
    for k, c in (("buck_pcb", K["ph"]), ("buck_componentes", K["bnc"]), ("lm393_pcb", K["ph"]),
                 ("lm393_componentes", K["pcb"]), ("perf_pcb", K["perf"]), ("perf_borneras", K["bornera"]),
                 ("perf_header", K["pcb"])):
        s.add(moved(E[k], dz=lift), c)
    z_scr = M["PLATE_Z0"] + M["PLATE_T"] + M["MODULE_STANDOFF_H"] + 1.6
    hx, hy = M["LM393_C"][0] + S.LM393_HOLE[0], M["LM393_C"][1] + S.LM393_HOLE[1]
    s.add(screw(3.0, 6.0, hx, hy, z_scr - 6.0, lift + 14.0), K["tornillo"])
    for (dx, dy) in S.PERF_HOLES:
        x, y = M["PERF_C"][0] + dx, M["PERF_C"][1] + dy
        s.add(screw(2.0, 6.0, x, y, z_scr - 6.0, lift + 14.0), K["tornillo"])
    s.arrow((M["BUCK_C"][0], M["BUCK_C"][1] + 16.0, z_scr + lift + 6.0), (0, 0, -1), 18.0)
    s.arrow((M["PERF_C"][0] + 40.0, M["PERF_C"][1], z_scr + lift + 6.0), (0, 0, -1), 18.0)
    s.save(os.path.join(OUT_STEPS, "e03_placa_modulos.png"), "frente_alto")

    # 4 — placa de módulos dentro de la base
    s = Shot("E04")
    base(s)
    lift = 34.0
    for sh, c in module_plate:
        s.add(moved(sh, dz=lift), c)
    for (x, y) in M["PLATE_SCREWS"]:
        s.add(screw(3.0, 6.0, x, y, 1.1, lift + 22.0), K["tornillo"])
    s.arrow((-66.0, 40.0, H + 26.0), (0, 0, -1), 22.0)
    s.arrow((54.0, -4.0, H + 26.0), (0, 0, -1), 22.0)
    s.save(os.path.join(OUT_STEPS, "e04_placa_en_base.png"), "frente_alto")

    # 5 — TTGO en sus postes
    s = Shot("E05")
    base(s)
    for sh, c in module_plate:
        s.add(sh, c)
    lift = 30.0
    for sh, c in ttgo:
        s.add(moved(sh, dz=lift), c)
    fr = M["FRAME"]
    for (xs, ys) in S.C.TTGO_HOLES_S:
        p = fr.pt(xs, ys)
        s.add(screw(2.0, 6.0, p.x, p.y, fr.zf - 5.0, lift + 18.0), K["tornillo"])
    p = fr.pt(0, 0)
    s.arrow((p.x + 40.0, p.y, H + 30.0), (0, 0, -1), 20.0)
    s.save(os.path.join(OUT_STEPS, "e05_ttgo.png"), "frente_alto")

    # 6 — antena por debajo
    s = Shot("E06")
    base(s)
    for sh, c in module_plate + ttgo:
        s.add(sh, c)
    s.add(moved(E["ttgo_antena"], dy=-28.0), K["antena"])
    ap, _ = fr.sma_axis()
    s.arrow((ap.x + 12.0, -W / 2.0 - 70.0, ap.z), (0, 1, 0), 18.0)
    s.save(os.path.join(OUT_STEPS, "e06_antena.png"), "abajo")

    # 7 — cables de sonda entrando por los prensaestopas (vista inferior)
    s = Shot("E07")
    base(s)
    for sh, c in module_plate + ttgo + [(E["ttgo_antena"], K["antena"])]:
        s.add(sh, c)
    for name, x, d, z in M["PORTS"]:
        if name in ("pH", "12V", "T", "H"):
            cd = 6.0 if name in ("pH", "12V") else 4.5
            s.add(S.C.cyl_y(x, -W / 2.0 - 90.0, z, cd / 2.0, 120.0), K["pcb"])
            s.arrow((x + 12.0, -W / 2.0 - 60.0, z), (0, 1, 0), 18.0)
    s.save(os.path.join(OUT_STEPS, "e07_cables.png"), "abajo")

    # 8 — empaque TPU
    s = Shot("E08")
    base(s)
    for sh, c in module_plate + ttgo + [(E["ttgo_antena"], K["antena"])]:
        s.add(sh, c)
    s.add(moved(E["Emisor_Empaque_TPU"], dz=22.0), K["tpu"])
    s.arrow((M["L"] / 2.0 - 3.25, 0.0, H + 32.0), (0, 0, -1), 14.0)
    s.save(os.path.join(OUT_STEPS, "e08_empaque.png"), "frente_alto")

    # 9 — cerrar tapa
    s = Shot("E09")
    base(s)
    for sh, c in module_plate + ttgo + [(E["ttgo_antena"], K["antena"]),
                                        (E["Emisor_Empaque_TPU"], K["tpu"])]:
        s.add(sh, c)
    lift = 40.0
    s.add(moved(E["Emisor_Tapa"], dz=lift), K["tapa"])
    s.add(moved(E["acrilico"], dz=lift), K["acril"], 35)
    for (x, y) in lid_screws:
        s.add(screw(3.0, 12.0, x, y, H + LID_T - 2.0 - 12.0, lift + 26.0), K["tornillo"])
    s.arrow((-M["L"] / 2.0 - 8.0, 0.0, H + lift + 26.0), (0, 0, -1), 22.0)
    s.save(os.path.join(OUT_STEPS, "e09_tapa.png"), "frente")

    # 10 — terminado (frente y abajo)
    for view, fname in (("frente", "e10_terminado_frente.png"), ("abajo", "e10_terminado_abajo.png")):
        s = Shot("E10")
        base(s)
        for sh, c in [(E["ttgo_antena"], K["antena"]),
                      (E["Emisor_Tapa"], K["tapa"]), (E["acrilico"], K["acril"]), (E["ttgo_oled"], K["oled"])]:
            s.add(sh, c, 30 if sh is E["acrilico"] else 0)
        for (x, y) in lid_screws:
            s.add(screw(3.0, 12.0, x, y, H + LID_T - 2.0 - 12.0), K["tornillo"])
        s.save(os.path.join(OUT_STEPS, fname), view)

    # 11 — capuchón de la horquilla del higrómetro: el cable pasa primero por la boquilla,
    # se suelda a los dos pines y el capuchón baja hasta cubrir la cabeza.
    s = Shot("E11")
    fk = S.fork_ref()
    s.add(fk["pcb"], K["perf"])
    s.add(fk["pines"], K["tornillo"])
    lift = 30.0
    cap = moved(E["Sonda_Humedad_Capuchon"], dy=(S.FORK_T + S.FORK_PIN_H + 1.5) / 2.0 - S.FORK_T / 2.0 - 0.4,
                dz=S.FORK_HEAD_L - S.CAP_COVER + lift)
    s.add(cap, K["placa"])
    s.add(moved(fk["cable"], dz=lift + 4.0), K["pcb"])
    s.arrow((20.0, 0.0, S.FORK_HEAD_L + lift + 4.0), (0, 0, -1), 22.0)
    s.save(os.path.join(OUT_STEPS, "e11_capuchon.png"), "sensor", 1300, 1700)

    # Despiece general
    s = Shot("E00")
    base(s)
    for sh, c in module_plate:
        s.add(moved(sh, dz=22.0), c)
    for sh, c in ttgo:
        s.add(moved(sh, dz=62.0), c)
    s.add(moved(E["ttgo_antena"], dy=-34.0), K["antena"])
    s.add(moved(E["Emisor_Empaque_TPU"], dz=96.0), K["tpu"])
    s.add(moved(E["acrilico"], dz=118.0), K["acril"], 30)
    s.add(moved(E["Emisor_Tapa"], dz=134.0), K["tapa"])
    s.save(os.path.join(OUT_STEPS, "e00_despiece.png"), "despiece", 1800, 1500)


# ------------------------------------------------------------------------------
# RECEPTOR
# ------------------------------------------------------------------------------
def receptor_steps(R, M):
    H, LID_T = M["H"], M["LID_T"]
    ttgo = [(R["ttgo_pcb"], K["pcb"]), (R["ttgo_sma"], K["sma"]), (R["ttgo_oled"], K["oled"])]
    fr = M["FRAME"]

    s = Shot("R01")
    s.add(R["Receptor_Base"], K["base"])
    lift = 26.0
    for sh, c in ttgo:
        s.add(moved(sh, dz=lift), c)
    for (xs, ys) in S.C.TTGO_HOLES_S:
        p = fr.pt(xs, ys)
        s.add(screw(2.0, 6.0, p.x, p.y, fr.zf - 5.0, lift + 16.0), K["tornillo"])
    s.arrow((M["XI1"] + 10.0, 0.0, H + 26.0), (0, 0, -1), 18.0)
    s.save(os.path.join(OUT_STEPS, "r01_ttgo.png"), "frente_alto")

    s = Shot("R02")
    s.add(R["Receptor_Base"], K["base"])
    for sh, c in ttgo:
        s.add(sh, c)
    s.add(moved(R["ttgo_antena"], dy=26.0), K["antena"])
    ap, _ = fr.sma_axis()
    s.arrow((ap.x + 12.0, M["YI1"] + 70.0, ap.z), (0, -1, 0), 18.0)
    s.save(os.path.join(OUT_STEPS, "r02_antena.png"), "frente_alto")

    s = Shot("R03")
    s.add(R["Receptor_Base"], K["base"])
    for sh, c in ttgo + [(R["ttgo_antena"], K["antena"])]:
        s.add(sh, c)
    lift = 30.0
    s.add(moved(R["Receptor_Tapa"], dz=lift), K["tapa"])
    for (bx, by, br) in M["BOSSES"]:
        s.add(screw(3.0, 10.0, bx, by, H + LID_T - 1.6 - 10.0, lift + 20.0), K["tornillo"])
    s.arrow((M["XI0"] - 10.0, 0.0, H + 50.0), (0, 0, -1), 18.0)
    s.save(os.path.join(OUT_STEPS, "r03_tapa.png"), "frente")

    # Caja cerrada sobre el soporte
    box = [(R["Receptor_Base"], K["base"]), (R["Receptor_Tapa"], K["tapa"]), (R["ttgo_antena"], K["antena"]),
           (R["ttgo_oled"], K["oled"])]
    t = 2.6
    depth = H + LID_T + M["STAND_DEPTH_GAP"]
    th = math.radians(M["STAND_TILT"])
    dz = (depth + t) * math.sin(th) - 0.6

    def to_stand(sh, extra=0.0):
        x = sh.copy()
        x.translate(V(0, 0, -(H + LID_T)))                 # cara frontal en z = 0
        x.rotate(V(0, 0, 0), V(1, 0, 0), 90)               # (x, y, z) -> (x, -z, y)
        x.translate(V(0, M["STAND_DEPTH_GAP"] / 2.0, t - M["OY0"] + extra))
        x.rotate(V(0, 0, 0), V(1, 0, 0), -M["STAND_TILT"])
        x.translate(V(0, 0, dz))
        return x

    for view, fname, lift in (("pieza_z", "r04_soporte.png", 35.0), ("pieza_z", "r05_terminado.png", 0.0)):
        s = Shot("R04")
        s.add(R["Receptor_Soporte"], K["placa"])
        for sh, c in box:
            s.add(to_stand(sh, lift), c)
        if lift:
            s.arrow((M["OX1"] + 8.0, 0.0, 70.0), (0, 0, -1), 20.0)
        s.save(os.path.join(OUT_STEPS, fname), view)


# ------------------------------------------------------------------------------
# Miniaturas de piezas (para los recuadros de cada paso)
# ------------------------------------------------------------------------------
def thumbnails(E, R, ME):
    items = {
        "emisor_base": [(E["Emisor_Base"], K["base"])],
        "emisor_tapa": [(E["Emisor_Tapa"], K["tapa"])],
        "emisor_empaque": [(E["Emisor_Empaque_TPU"], K["tpu"])],
        "emisor_tapon": [(E["Emisor_Tapon_PG9_TPU"], K["tpu"])],
        "emisor_placa": [(E["Emisor_Placa_Modulos"], K["placa"])],
        "capuchon": [(E["Sonda_Humedad_Capuchon"], K["placa"])],
        "receptor_base": [(R["Receptor_Base"], K["base"])],
        "receptor_tapa": [(R["Receptor_Tapa"], K["tapa"])],
        "receptor_soporte": [(R["Receptor_Soporte"], K["placa"])],
        "ttgo": [(E["ttgo_pcb"], K["pcb"]), (E["ttgo_sma"], K["sma"]), (E["ttgo_oled"], K["oled"])],
        "antena": [(E["ttgo_antena"], K["antena"])],
        "reductor": [(E["buck_pcb"], K["ph"]), (E["buck_componentes"], K["bnc"])],
        "lm393": [(E["lm393_pcb"], K["ph"]), (E["lm393_componentes"], K["pcb"])],
        "perfboard": [(E["perf_pcb"], K["perf"]), (E["perf_borneras"], K["bornera"]), (E["perf_header"], K["pcb"])],
        "pg9": [(E["prensaestopas_12V"], K["gland"])],
        "pg7": [(E["prensaestopas_T"], K["gland"])],
        "acrilico": [(E["acrilico"], K["acril"])],
        "m3x12": [(S.screw_ref(3.0, 12.0), K["tornillo"])],
        "m3x10": [(S.screw_ref(3.0, 10.0), K["tornillo"])],
        "m3x6": [(S.screw_ref(3.0, 6.0), K["tornillo"])],
        "m2x6": [(S.screw_ref(2.0, 6.0), K["tornillo"])],
    }
    fk = S.fork_ref()
    items["sensor_humedad"] = [(fk["pcb"], K["perf"]), (fk["pines"], K["tornillo"])]
    ds = S.ds18b20_ref(40.0)
    items["ds18b20"] = [(ds["tubo"], K["tornillo"]), (ds["cable"], K["pcb"])]
    for name, shapes in items.items():
        s = Shot("T_" + name)
        for sh, c in shapes:
            s.add(sh, c, 30 if c == K["acril"] else 0)
        view = "pieza_z" if name in ("m3x12", "m3x10", "m3x6", "m2x6", "ds18b20", "capuchon") else "pieza"
        if name == "sensor_humedad":
            view = "sensor"
        s.save(os.path.join(OUT_PARTS, name + ".png"), view, 700, 560, "Transparent")


def run(which=("emisor", "receptor", "piezas")):
    ME = scene.load_module("build_emisor.py")
    MR = scene.load_module("build_receptor.py")
    E = load_emisor()
    R = load_receptor()
    if "emisor" in which:
        emisor_steps(E, ME)
    if "receptor" in which:
        receptor_steps(R, MR)
    if "piezas" in which:
        thumbnails(E, R, ME)
    return "ok"
