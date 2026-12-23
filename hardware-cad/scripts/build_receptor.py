"""
CompostIOT — Nodo Receptor / Gateway (rev. C)
Caja vertical para LILYGO TTGO LoRa32 V2.1_1.6 (T3 V1.6.1) de interior.

Por qué vertical: la antena del emisor queda vertical (apuntando al suelo). Si el
receptor se acuesta sobre la mesa, su antena queda horizontal y la diferencia de
polarización cuesta hasta ~20 dB de enlace. Aquí la placa va de pie, con la
antena saliendo por arriba, y la caja se apoya en un soporte inclinado
(Receptor_Soporte) o se cuelga en la pared con dos ranuras tipo cerradura.

Ejes: +X derecha, +Y arriba, +Z hacia el frente (tapa con ventana OLED).
Lado derecho: micro-USB (energía + puente serial) y ranura microSD.
Lado inferior: acceso al interruptor ON/OFF y al pulsador RST (ambos laterales).

Variante "bateria" (VARIANT o CIOT_RECEPTOR_VARIANT; ver build_receptor_bateria.py):
la caja del receptor NO cambia. Se agrega un compartimento para 2 portapilas 1×18650
en paralelo + protección 1S, cuya tapa lleva el mismo canal inclinado del soporte.
El cable JST sube por la ventana lateral USB/SD hasta la placa.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(
    os.getcwd(), "hardware-cad", "scripts")
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import importlib
import math

import FreeCAD as App
import Part

import branding
import ciot_common as C
import sensors as S

importlib.reload(C)
importlib.reload(S)
importlib.reload(branding)

VARIANT = globals().get("VARIANT", os.environ.get("CIOT_RECEPTOR_VARIANT", "red"))
if VARIANT not in ("red", "bateria"):
    raise ValueError("VARIANT debe ser 'red' o 'bateria'")
BAT = VARIANT == "bateria"
OUT_DIR = os.path.join(C.CAD_DIR, "receptor_bateria" if BAT else "receptor")
DOC_NAME = "CompostIOT_NodoReceptorBateria" if BAT else "CompostIOT_NodoReceptor"
STEP_NAME = "CompostIOT_NodoReceptorBateria_Imprimible.step" if BAT else "CompostIOT_NodoReceptor_Imprimible.step"

WALL = 2.4
FLOOR = 2.4
R_OUT = 5.0
LID_T = 2.5
GLASS_TO_LID = 1.0

# Cavidad interior
XI0, XI1 = -38.0, 38.0
YI0, YI1 = -22.6, 14.2
H = 20.0

# Placa: extremo USB a 0.3 mm de la pared derecha; borde SMA a 0.6 mm de la pared superior
TTGO_CX = XI1 - 0.3 - C.PCB_HY
TTGO_CY = YI1 - 0.6 - C.PCB_HX
TTGO_ZF = H - GLASS_TO_LID + C.OLED_FRONT_Z_S
FRAME = C.BoardFrame("sma_arriba", TTGO_CX, TTGO_CY, TTGO_ZF)
TTGO_PADS_S = [(-11.3, -28.3), (11.3, -28.3)]
M2_PILOT_R = 0.8

OX0, OX1 = XI0 - WALL, XI1 + WALL
OY0, OY1 = YI0 - WALL, YI1 + WALL
OL, OW = OX1 - OX0, OY1 - OY0
OCX, OCY = (OX0 + OX1) / 2.0, (OY0 + OY1) / 2.0

# Torres M3 de la tapa (3: la esquina superior derecha está ocupada por la placa)
BOSSES = [(XI0 + 5.0, YI1 - 4.5, 3.8), (XI0 + 5.0, YI0 + 4.5, 3.8), (XI1 - 2.5, YI0 + 4.5, 3.5)]
M3_PILOT_R = 1.3
M3_CLEAR_R = 1.7
M3_HEAD_R = 3.1
M3_HEAD_D = 1.2       # deja 1.3 mm de tapa bajo la cabeza (con 1.6 quedaban 0.9)

ANT_HOLE = 11.0       # ancho de la ranura en U de la antena, abierta hacia la tapa
ANT_TAB_GAP = 0.2     # holgura por lado de la lengüeta de R2 que cierra la U
# Ranuras de pared: cabeza de tornillo <= 7 mm, cuello <= 3.5 mm
KEY_X = (-12.0, 12.0)
KEY_Y = YI0 + 4.5
KEY_HEAD_R = 3.6
KEY_NECK_W = 3.6
KEY_L = 7.0
WIN = (25.0, 14.0)
WIN_CHAMFER = 1.2


def _p(xs, ys, zs=0.0):
    return FRAME.pt(xs, ys, zs)


def build_base():
    body = C.rbox(OL, OW, H, R_OUT, 0.0, OCX, OCY)
    body = body.cut(C.rbox(XI1 - XI0, YI1 - YI0, H, max(1.0, R_OUT - WALL), FLOOR, OCX, OCY))

    adds = []
    for (bx, by, br) in BOSSES:
        adds.append(C.cyl_z(bx, by, FLOOR - 0.2, br, H - FLOOR + 0.2 - 0.01))
    z_back = FRAME.pcb_back_z()
    for (xs, ys) in C.TTGO_HOLES_S:
        p = _p(xs, ys)
        adds.append(C.standoff(p.x, p.y, FLOOR - 0.2, z_back, 2.8, 4.2, M2_PILOT_R, 7.0))
    for (xs, ys) in TTGO_PADS_S:
        p = _p(xs, ys)
        adds.append(C.standoff(p.x, p.y, FLOOR - 0.2, z_back, 1.8, 3.4))
    body = C.fuse_all(body, adds)

    cuts = []
    for (bx, by, br) in BOSSES:
        cuts.append(C.cyl_z(bx, by, H - 10.0, M3_PILOT_R, 11.0))

    # Antena por la cara superior
    sma_p, _ = FRAME.sma_axis()
    # En U abierta hacia la tapa: el SMA sobresale de la placa y con un agujero cerrado la TTGO
    # no puede bajar recta.
    cuts.append(C.cyl_y(sma_p.x, YI1 - 1.0, sma_p.z, ANT_HOLE / 2.0, WALL + 3.0))
    cuts.append(C.cbox(sma_p.x, YI1 + WALL / 2.0 + 0.5, sma_p.z, ANT_HOLE, WALL + 3.0, H - sma_p.z + 1.0))

    # Ventana lateral derecha: micro-USB + microSD (abierta hacia la tapa)
    ys_usb = [_p(C.USB_S[0], 0).y, _p(C.USB_S[1], 0).y]
    ys_tf = [_p(C.TF_S[0], 0).y, _p(C.TF_S[1], 0).y]
    y0 = min(ys_usb + ys_tf) - 2.0
    y1 = max(ys_usb + ys_tf) + 1.5
    z_usb = (_p(0, 0, C.USB_S[4]).z + _p(0, 0, C.USB_S[5]).z) / 2.0
    z0 = z_usb - 4.6
    cuts.append(C.cbox(XI1 + WALL / 2.0, (y0 + y1) / 2.0, z0, WALL + 2.0, y1 - y0, H - z0 + 1.0))

    # Interruptor ON/OFF y RST (laterales, cara inferior de la placa -> pared inferior)
    sw0, sw1 = _p(0, C.SWITCH_S[2]).x, _p(0, C.SWITCH_S[3]).x
    swz0, swz1 = _p(0, 0, C.SWITCH_S[5]).z, _p(0, 0, C.SWITCH_S[4]).z
    cuts.append(C.cbox((sw0 + sw1) / 2.0, YI0 - WALL / 2.0, swz0 - 0.8, abs(sw1 - sw0) + 1.5, WALL + 2.0,
                       (swz1 - swz0) + 1.6))
    rx = (_p(0, C.RST_S[2]).x + _p(0, C.RST_S[3]).x) / 2.0
    rz = (_p(0, 0, C.RST_S[4]).z + _p(0, 0, C.RST_S[5]).z) / 2.0
    cuts.append(C.cyl_y(rx, YI0 - WALL - 1.0, rz, 1.6, WALL + 2.0))

    # Ventilación en el fondo (bajo y sobre la placa) + 2 ranuras tipo cerradura
    for vx in (-4.0, 0.0, 4.0):
        cuts.append(C.cbox(vx, YI0 + 4.0, -1.0, 2.0, 5.0, FLOOR + 2.0))
    for vx in (-12.0, -4.0, 4.0, 12.0):
        cuts.append(C.cbox(vx, 2.0, -1.0, 2.0, 10.0, FLOOR + 2.0))
    # La cabeza entra por el círculo y la caja baja: el cuello queda en la ranura y la cabeza
    # detrás del fondo, dentro de la caja (hay 6 mm libres hasta la placa).
    for kx in KEY_X:
        cuts.append(C.cyl_z(kx, KEY_Y, -1.0, KEY_HEAD_R, FLOOR + 2.0))
        cuts.append(C.cbox(kx, KEY_Y + KEY_L / 2.0, -1.0, KEY_NECK_W, KEY_L, FLOOR + 2.0))
    body = C.cut_all(body, cuts)

    # Rótulos laterales
    labels = []
    for txt, x, y, z, rot in (("USB", XI1 + WALL, (y0 + y1) / 2.0, z0 - 3.5, "x"),):
        t = branding.make_text_cutout(txt, 0, 0, 0, font_size=3.0, depth=0.4)
        if t is not None:
            t.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)     # normal -> -Y
            t.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 90)     # normal -> +X
            t.translate(App.Vector(x, y, z))
            labels.append(t)
    for txt, x, z in (("ON/OFF", (sw0 + sw1) / 2.0, 4.0), ("RST", rx - 6.5, rz)):
        t = branding.make_text_cutout(txt, 0, 0, 0, font_size=2.4, depth=0.4)
        if t is not None:
            t.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)
            t.translate(App.Vector(x, YI0 - WALL, z))
            labels.append(t)
    if labels:
        body = C.cut_all(body, labels)
    return body.removeSplitter()


def build_lid():
    lid = C.rbox(OL, OW, LID_T, R_OUT, H, OCX, OCY)
    # Labio de centrado (no se pone a la derecha: ahí está el microSD)
    lip = C.rbox(XI1 - XI0 - 0.5, YI1 - YI0 - 0.5, 2.0, max(0.8, R_OUT - WALL - 0.25), H - 2.0, OCX, OCY).cut(
        C.rbox(XI1 - XI0 - 3.3, YI1 - YI0 - 3.3, 3.0, 0.6, H - 2.5, OCX, OCY))
    lip = lip.cut(C.cbox(XI1 - 6.0, OCY, H - 3.0, 12.5, YI1 - YI0 + 4, 4.0))
    for (bx, by, br) in BOSSES:
        lip = lip.cut(C.cyl_z(bx, by, H - 3.0, br + 0.6, 4.0))
    # Lengüeta que cierra la U de la antena; el arco inferior deja un paso de Ø11
    sma_p, _ = FRAME.sma_axis()
    z_tab = sma_p.z + 4.2
    tab = C.cbox(sma_p.x, YI1 + WALL / 2.0, z_tab, ANT_HOLE - 2 * ANT_TAB_GAP, WALL, H - z_tab + 0.01).cut(
        C.cyl_y(sma_p.x, YI1 - 1.0, sma_p.z, ANT_HOLE / 2.0, WALL + 2.0))
    lid = lid.fuse([lip, tab])

    wc = _p(*C.OLED_ACTIVE_C_S)
    inner = C.rrect_face(WIN[0], WIN[1], 1.0, H - 0.01, wc.x, wc.y)
    outer = C.rrect_face(WIN[0] + 2 * WIN_CHAMFER, WIN[1] + 2 * WIN_CHAMFER, 1.0 + WIN_CHAMFER, H + LID_T + 0.01,
                         wc.x, wc.y)
    lid = lid.cut(Part.makeLoft([Part.Wire(inner.OuterWire.Edges), Part.Wire(outer.OuterWire.Edges)], True))
    cuts = []
    for (bx, by, br) in BOSSES:
        cuts.append(C.cyl_z(bx, by, H - 3.0, M3_CLEAR_R, LID_T + 5.0))
        cuts.append(C.m3_counterbore_down(bx, by, H + LID_T, M3_HEAD_D, M3_HEAD_R, M3_CLEAR_R))
    lid = C.cut_all(lid, cuts)

    mark = branding.make_institutional_mark(
        cx_text=-27.0, cy_text=-15.0, z_top=H + LID_T, text_font=2.6, line_gap=3.8,
        text_align="left", max_text_width=52.0, depth=0.5)
    lid = lid.cut(mark)
    t = branding.make_text_cutout("CompostIOT · Receptor", 16.5, 10.0, H + LID_T, font_size=2.6, depth=0.5,
                                  align="left", max_width=20.0)
    if t is not None:
        lid = lid.cut(t)
    return lid.removeSplitter()


# ------------------------------------------------------------------------------
# Soporte de escritorio: canal inclinado 12° hacia atrás
# ------------------------------------------------------------------------------
STAND_TILT = 12.0
STAND_DEPTH_GAP = 0.6
STAND_BASE_W = 62.0
STAND_BASE_CY = 12.0

# Compartimento de baterías (variante "bateria"): mismo largo que la base del soporte
BATT_BOX_W = 66.0                     # ancho exterior (Y)
BATT_WALL = 2.4
BATT_FLOOR = 2.4
BATT_IN_H = S.HOLDER18650_H + 1.0     # alto libre interior
BATT_HOLDER_GAP = 3.0
BATT_CRADLE_H = 3.0
BATT_CRADLE_T = 1.2
BATT_TIE_X = [-25.0, 10.0]
BATT_BOSS_R = 3.6
BATT_CABLE_HOLE = (47.0, STAND_BASE_CY, 3.2)   # x, y, radio: salida del cable JST hacia la ventana USB/SD


def batt_inner():
    """(x0, x1, y0, y1) del interior del compartimento."""
    lx = OL + 1.0 + 24.0                    # ch_len + 24: igual que la base del soporte
    return (OCX - lx / 2.0 + BATT_WALL, OCX + lx / 2.0 - BATT_WALL,
            STAND_BASE_CY - BATT_BOX_W / 2.0 + BATT_WALL, STAND_BASE_CY + BATT_BOX_W / 2.0 - BATT_WALL)


def batt_holders_xy():
    x0, _, _, _ = batt_inner()
    tot = 2 * S.HOLDER18650_W + BATT_HOLDER_GAP
    ya = STAND_BASE_CY - tot / 2.0
    return [(x0 + 1.5, ya), (x0 + 1.5, ya + S.HOLDER18650_W + BATT_HOLDER_GAP)]


def batt_bosses():
    x0, x1, y0, y1 = batt_inner()
    xb = x1 - 2.0
    return [(sx * xb, y) for sx in (-1, 1) for y in (y0 + BATT_BOSS_R, y1 - BATT_BOSS_R)]


def batt_bms_c():
    (hx, _), _ = batt_holders_xy()
    _, x1, _, _ = batt_inner()
    return ((hx + S.HOLDER18650_L + 1.6 + x1) / 2.0, STAND_BASE_CY)


def build_stand(base_w=STAND_BASE_W, battery=False):
    depth = H + LID_T + STAND_DEPTH_GAP          # espesor de la caja + holgura
    t = 2.6
    ch_len = OL + 1.0
    # canal en marco local: X a lo largo, Y = espesor de la caja (0..depth), Z hacia arriba
    floor = C.cbox(OCX, depth / 2.0, 0.0, ch_len + 2 * t, depth + 2 * t, t)
    front = C.cbox(OCX, -t / 2.0, 0.0, ch_len + 2 * t, t, t + 4.0)
    back = C.cbox(OCX, depth + t / 2.0, 0.0, ch_len + 2 * t, t, t + 26.0)
    ch = floor.fuse([front, back])
    # Sin ventana bajo ON/OFF y RST: la cuña y la base la dejaban ciega. Para usarlos se levanta la caja.
    # la caja apoya con el frente hacia -Y local; inclinar hacia atrás
    ch.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -STAND_TILT)
    base = C.rbox(ch_len + 24.0, base_w, 3.0, 6.0, -3.0, OCX, STAND_BASE_CY)
    bb = ch.BoundBox
    dz = -bb.ZMin - 0.6
    ch.translate(App.Vector(0, 0, dz))
    stand = base.fuse(ch)
    # cuña de unión bajo el canal inclinado: alta adelante, donde el canal se separa de la base.
    # Sigue la cara inferior del canal (0.3 mm de solape); no puede asomar dentro de él.
    c, s = math.cos(math.radians(STAND_TILT)), math.sin(math.radians(STAND_TILT))
    front_p, back_p = (-t * c, t * s + dz + 0.3), ((depth + t) * c, -(depth + t) * s + dz + 0.3)
    wedge = C.prism_yz([(front_p[0], -0.5), (back_p[0], -0.5), back_p, front_p],
                       OCX - (ch_len + 2 * t) / 2.0, ch_len + 2 * t)
    stand = stand.fuse(wedge).removeSplitter()
    if battery:
        # Tapa del compartimento: 4 pasos M3 con avellanado + salida del cable JST
        cuts = []
        for (bx, by) in batt_bosses():
            cuts.append(C.cyl_z(bx, by, -4.0, 1.7, 6.0))
            cuts.append(C.cyl_z(bx, by, -1.6, 3.1, 3.0))
        hx, hy, hr = BATT_CABLE_HOLE
        cuts.append(C.cyl_z(hx, hy, -4.0, hr, 6.0))
        stand = C.cut_all(stand, cuts).removeSplitter()
    return stand


def build_battery_box():
    """Compartimento abierto arriba (lo cierra la tapa-soporte), para 2 portapilas 1×18650
    en paralelo con topes, divisor, dos amarres que pasan por encima y zona del BMS."""
    lx = OL + 1.0 + 24.0
    z_top = -3.0
    hc = BATT_FLOOR + BATT_IN_H
    z0 = z_top - hc
    x0i, x1i, y0i, y1i = batt_inner()
    box = C.rbox(lx, BATT_BOX_W, hc, 6.0, z0, OCX, STAND_BASE_CY)
    box = box.cut(C.rbox(x1i - x0i, y1i - y0i, hc, 6.0 - BATT_WALL, z0 + BATT_FLOOR, OCX, STAND_BASE_CY))
    zf = z0 + BATT_FLOOR
    L, W = S.HOLDER18650_L, S.HOLDER18650_W
    (hx, ya), (_, yb) = batt_holders_xy()
    adds = []
    for (bx, by) in batt_bosses():
        adds.append(C.cyl_z(bx, by, zf - 0.2, BATT_BOSS_R, hc - BATT_FLOOR + 0.2 - 0.01))
    h = BATT_CRADLE_H + 0.2
    y_lo, y_hi = ya, yb + W
    adds += [
        C.cbox(hx + L / 2.0, y_lo - BATT_CRADLE_T / 2.0, zf - 0.2, L - 12.0, BATT_CRADLE_T, h),
        C.cbox(hx + L / 2.0, y_hi + BATT_CRADLE_T / 2.0, zf - 0.2, L - 12.0, BATT_CRADLE_T, h),
        C.cbox(hx + L / 2.0, ya + W + BATT_HOLDER_GAP / 2.0, zf - 0.2, L - 12.0, BATT_HOLDER_GAP, h),
    ]
    for (px, py) in batt_holders_xy():
        adds.append(C.cbox(px + L + 0.8, py + W / 2.0, zf - 0.2, 1.6, W - 6.0, h))
    for tx in BATT_TIE_X:
        adds.append(C.zip_tie_bridge(tx, y_lo - BATT_CRADLE_T - 3.6, zf - 0.2, tunnel_axis="y"))
        adds.append(C.zip_tie_bridge(tx, y_hi + BATT_CRADLE_T + 3.6, zf - 0.2, tunnel_axis="y"))
    bx, by = batt_bms_c()
    adds.append(C.cbox(bx, by, zf - 0.2, S.BMS_W - 4.0, S.BMS_L, 0.8).cut(
        C.cbox(bx, by, zf - 1.0, S.BMS_W - 5.6, S.BMS_L - 1.6, 3.0)))
    box = C.fuse_all(box, adds)
    cuts = [C.cyl_z(bx_, by_, z_top - 10.0, 1.3, 10.5) for (bx_, by_) in batt_bosses()]
    box = C.cut_all(box, cuts)
    # Rótulo en el piso, entre los puentes de amarre del lado superior
    t = branding.make_text_cutout("2×18650 EN PARALELO", (BATT_TIE_X[0] + BATT_TIE_X[1]) / 2.0, y1i - 2.2, zf,
                                  font_size=2.4, depth=0.4, align="center", max_width=24.0)
    if t is not None:
        box = box.cut(t)
    return box.removeSplitter()


def build_all():
    if BAT:
        return {
            "Receptor_Bateria_Caja": build_battery_box(),
            "Receptor_Bateria_Tapa_Soporte": build_stand(BATT_BOX_W, battery=True),
        }
    return {
        "Receptor_Base": build_base(),
        "Receptor_Tapa": build_lid(),
        "Receptor_Soporte": build_stand(),
    }


def build_refs():
    refs = {}
    if BAT:
        zf = -3.0 - BATT_IN_H
        for i, (hx, hy) in enumerate(batt_holders_xy(), 1):
            for k, v in S.holder18650_ref(hx, hy, zf).items():
                refs["%s_%d" % (k, i)] = v
        bx, by = batt_bms_c()
        refs["bms"] = S.bms_ref(bx, by, zf)
        return refs
    for k, v in C.ttgo_ref_parts(FRAME).items():
        refs["ttgo_" + k] = v
    return refs


CHECK_SKIP = [] if BAT else ["Receptor_Soporte"]
CHECK_PAIRS = ([("Receptor_Bateria_Tapa_Soporte", "Receptor_Bateria_Caja")] if BAT
               else [("Receptor_Tapa", "Receptor_Base")])


def orient_for_print(name, shape):
    s = shape.copy()
    if name == "Receptor_Tapa":
        s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
    bb = s.BoundBox
    s.translate(App.Vector(-(bb.XMin + bb.XMax) / 2.0, -(bb.YMin + bb.YMax) / 2.0, -bb.ZMin))
    return s


def export(parts, out_dir=OUT_DIR):
    import MeshPart
    os.makedirs(out_dir, exist_ok=True)
    for name, shape in parts.items():
        s = orient_for_print(name, shape)
        mesh = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.15, Relative=False)
        mesh.write(os.path.join(out_dir, name + ".stl"))
    Part.makeCompound(list(parts.values())).exportStep(os.path.join(out_dir, STEP_NAME))


def save_fcstd(parts, refs=None, out_dir=OUT_DIR):
    doc_name = DOC_NAME
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    for name, shape in parts.items():
        o = doc.addObject("Part::Feature", name)
        o.Shape = shape
    grp = doc.addObject("App::DocumentObjectGroup", "Referencias_NoImprimir")
    for n, s in (refs or build_refs()).items():
        o = doc.addObject("Part::Feature", "Ref_" + n)
        o.Shape = s
        grp.addObject(o)
    doc.recompute()
    path = os.path.join(out_dir, DOC_NAME + ".FCStd")
    doc.saveAs(path)
    App.closeDocument(doc_name)
    return path


if __name__ == "__main__":
    p = build_all()
    export(p)
    save_fcstd(p)
