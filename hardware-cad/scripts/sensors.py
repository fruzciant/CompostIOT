"""
CompostIOT — cotas de sensores, módulos y accesorios comerciales + piezas
impresas que dependen de ellos (pasacable de pH, tapón, capuchón de humedad).

Cotas marcadas [MEDIR] son las más comunes en el mercado; verifícalas con un
calibrador sobre tu pieza antes de imprimir y ajusta aquí.
"""

import FreeCAD as App
import Part

import ciot_common as C

# ------------------------------------------------------------------------------
# Sensor de pH de suelo ComWinTop CWT-Soil-PH-V5 (salida 0-5 V, alimentación 10-30 V)
# Sonda sellada con su propia electrónica: dentro de la caja solo entra su cable.
# ------------------------------------------------------------------------------
PH_CABLE_D = 6.0          # cable de 4 hilos (marrón, amarillo, negro, azul) [MEDIR]

# ------------------------------------------------------------------------------
# Higrómetro resistivo (horquilla YL-69/FC-28 + comparador YL-38 con LM393)
# La horquilla va en la pila; el comparador queda dentro de la caja, seco.
# ------------------------------------------------------------------------------
FORK_L = 60.0             # [MEDIR]
FORK_W = 20.0
FORK_T = 1.6
FORK_HEAD_L = 12.0        # zona superior con los 2 pines
FORK_PIN_H = 8.5          # pines macho perpendiculares a la placa
FORK_CABLE_D = 4.5        # cable de 2 hilos de extensión

LM393_L = 32.0            # placa YL-38 [MEDIR]
LM393_W = 14.0
LM393_T = 1.6
LM393_HOLE = (-LM393_L / 2.0 + 4.5, 0.0)   # agujero Ø3 cerca del extremo de la horquilla

# ------------------------------------------------------------------------------
# Reductor 12 V -> 5 V (módulo LM2596 de 43×21 mm; un MP1584 de 22×17 también cabe)
# ------------------------------------------------------------------------------
BUCK_L = 43.5
BUCK_W = 21.2
BUCK_H = 14.0

# ------------------------------------------------------------------------------
# Batería 18650 (variantes con batería). Se usan portapilas INDIVIDUALES 1×18650
# cableados en paralelo: los dobles comerciales vienen casi siempre en serie.
# ------------------------------------------------------------------------------
HOLDER18650_L = 78.0      # largo exterior del portapilas [MEDIR]
HOLDER18650_W = 21.0      # ancho exterior [MEDIR]
HOLDER18650_H = 20.0      # alto exterior sobre el piso, con la celda puesta [MEDIR]
CELL18650_D = 18.6        # celda de punta plana sin protección (65 mm)
CELL18650_L = 65.2
BMS_L = 40.0              # zona reservada para el módulo de protección 1S (DW01A + FS8205A)
BMS_W = 20.0


def holder18650_ref(x0, y0, z0):
    """Portapilas 1×18650 a lo largo de X con su celda (solo para verificar y renderizar).
    (x0, y0, z0) = esquina mínima del portapilas."""
    L, W, H = HOLDER18650_L, HOLDER18650_W, HOLDER18650_H
    body = Part.makeBox(L, W, 2.0, App.Vector(x0, y0, z0))
    for sx in (0, 1):
        body = body.fuse(Part.makeBox(4.0, W, H - 4.0, App.Vector(x0 + sx * (L - 4.0), y0, z0)))
    for sy in (0, 1):
        body = body.fuse(Part.makeBox(L, 1.4, H * 0.55, App.Vector(x0, y0 + sy * (W - 1.4), z0)))
    r = CELL18650_D / 2.0
    cell = Part.makeCylinder(r, CELL18650_L, App.Vector(x0 + (L - CELL18650_L) / 2.0, y0 + W / 2.0, z0 + 1.2 + r),
                             App.Vector(1, 0, 0))
    return {"portapilas": body.removeSplitter(), "celda": cell}


def bms_ref(cx, cy, z0):
    """Módulo de protección típico (~34 × 14 × 3 mm) acostado a lo largo de Y dentro de su zona."""
    lx, ly = BMS_W - 6.0, BMS_L - 6.0
    return Part.makeBox(lx, ly, 3.0, App.Vector(cx - lx / 2.0, cy - ly / 2.0, z0))


# ------------------------------------------------------------------------------
# Placa perforada 7×3 cm de conexiones
# ------------------------------------------------------------------------------
# Placa 3×7 cm (o media placa 5×7 cortada): 70 × 30 mm, agujeros de esquina Ø2–3 mm.
PERF_L = 70.0
PERF_W = 30.0
PERF_T = 1.6
PERF_HOLE_D = 2.0
PERF_HOLE_INSET = 2.0     # [MEDIR]; si no coinciden, perfora la placa con broca de 2 mm
PERF_HOLES = [
    (sx * (PERF_L / 2.0 - PERF_HOLE_INSET), sy * (PERF_W / 2.0 - PERF_HOLE_INSET))
    for sx in (-1, 1) for sy in (-1, 1)
]

# ------------------------------------------------------------------------------
# Prensaestopas PG (nylon IP68). Modelo simplificado para renders.
# ------------------------------------------------------------------------------
GLANDS = {
    #       rosca, largo rosca, hex brida (entre caras), alto brida, domo Ø, alto domo, contratuerca AF, alto
    "PG7": (12.5, 8.0, 15.0, 3.0, 16.0, 19.0, 15.0, 4.0),
    "PG9": (15.2, 8.0, 19.0, 3.0, 20.0, 23.0, 19.0, 4.5),
}


def _hex_z(af, z0, h):
    import math
    r = af / 2.0 / math.cos(math.radians(30))
    pts = [App.Vector(r * math.cos(math.radians(30 + 60 * i)), r * math.sin(math.radians(30 + 60 * i)), z0)
           for i in range(6)]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, h))


def gland_ref(kind, wall):
    """Prensaestopas en marco local: eje +Z hacia afuera, z=0 en la cara exterior."""
    d, lt, af, hf, dd, hd, naf, nh = GLANDS[kind]
    flange = _hex_z(af, 0.0, hf)
    dome = Part.makeCylinder(dd / 2.0, hd - 3.0, App.Vector(0, 0, hf)).fuse(
        Part.makeSphere(dd / 2.0 * 0.95, App.Vector(0, 0, hf + hd - 3.0 - dd * 0.3)).common(
            Part.makeCylinder(dd / 2.0, hd, App.Vector(0, 0, hf))))
    thread = Part.makeCylinder(d / 2.0, lt, App.Vector(0, 0, -lt))
    nut = _hex_z(naf, -wall - nh, nh).cut(Part.makeCylinder(d / 2.0 - 0.2, nh + 1, App.Vector(0, 0, -wall - nh - 0.5)))
    return flange.fuse([dome, thread, nut]).removeSplitter()


# ------------------------------------------------------------------------------
# Tapón ciego TPU para un paso que no se use (p. ej. sin sensor de pH)
# ------------------------------------------------------------------------------
def build_blank_plug(hole_d, wall):
    neck = Part.makeCylinder(hole_d / 2.0, wall, App.Vector(0, 0, -wall))
    f_out = Part.makeCylinder(hole_d / 2.0 + 3.0, 2.0, App.Vector(0, 0, 0))
    # labio de retención con las dos caras a 45°: se imprime con la brida en la cama, sin soporte
    r = hole_d / 2.0
    f_in = Part.makeCone(r + 1.2, r, 1.2, App.Vector(0, 0, -wall - 1.2)).fuse(
        Part.makeCone(r - 0.4, r + 1.2, 1.6, App.Vector(0, 0, -wall - 2.8)))
    return neck.fuse([f_out, f_in]).removeSplitter()


# ------------------------------------------------------------------------------
# Capuchón para la cabeza de la horquilla resistiva (PETG/ASA + silicona).
# Cubre los dos pines y las soldaduras del cable; la horquilla queda libre.
# ------------------------------------------------------------------------------
CAP_WALL = 1.8
CAP_COVER = FORK_HEAD_L + 6.0


def build_fork_cap():
    in_w = FORK_W + 0.8
    in_t = FORK_T + FORK_PIN_H + 1.5
    out_w = in_w + 2 * CAP_WALL
    out_t = in_t + 2 * CAP_WALL
    top = 2.0
    body = C.rbox(out_w, out_t, CAP_COVER + top, 1.6)
    cavity = C.rbox(in_w, in_t, CAP_COVER + 0.01, 0.6, -0.01)
    nozzle = Part.makeCone(5.0, 4.0, 9.0, App.Vector(0, in_t / 2.0 - FORK_T - 3.0, CAP_COVER + top - 0.01))
    body = body.fuse(nozzle)
    bore = Part.makeCylinder((FORK_CABLE_D + 0.4) / 2.0, CAP_COVER + top + 12.0,
                             App.Vector(0, in_t / 2.0 - FORK_T - 3.0, -1.0))
    # techo a dos aguas de 45° hasta el paso del cable: sin él, 11.6 mm de puente con un agujero
    yb, rb = in_t / 2.0 - FORK_T - 3.0, (FORK_CABLE_D + 0.4) / 2.0
    y0, y1 = -in_t / 2.0, in_t / 2.0
    roof = C.prism_yz([(y0, CAP_COVER - (yb - rb - y0)), (yb - rb, CAP_COVER), (y0, CAP_COVER)], -in_w / 2.0, in_w).fuse(
        C.prism_yz([(y1, CAP_COVER - (y1 - yb - rb)), (yb + rb, CAP_COVER), (y1, CAP_COVER)], -in_w / 2.0, in_w))
    body = body.cut(cavity.cut(roof)).cut(bore)
    # dos agujeros pasantes Ø2 cerca del techo: sale el aire al rellenar con silicona
    for sx in (-1, 1):
        body = body.cut(Part.makeCylinder(1.0, out_t + 2, App.Vector(sx * (in_w / 2.0 - 3.0), -out_t / 2.0 - 1,
                                                                    CAP_COVER - 3.0), App.Vector(0, 1, 0)))
    return body.removeSplitter()


# ------------------------------------------------------------------------------
# Referencias visuales (no se imprimen)
# ------------------------------------------------------------------------------
def fork_ref():
    """Horquilla con la cabeza arriba (z = 0..FORK_HEAD_L) y las puntas hacia -Z."""
    w = FORK_W
    prong = 5.0
    gap = w - 2 * prong
    head = Part.makeBox(w, FORK_T, FORK_HEAD_L + 8.0, App.Vector(-w / 2.0, -FORK_T / 2.0, -8.0))
    p1 = Part.makeBox(prong, FORK_T, FORK_L - FORK_HEAD_L - 8.0, App.Vector(-w / 2.0, -FORK_T / 2.0, -FORK_L + FORK_HEAD_L))
    p2 = Part.makeBox(prong, FORK_T, FORK_L - FORK_HEAD_L - 8.0, App.Vector(w / 2.0 - prong, -FORK_T / 2.0, -FORK_L + FORK_HEAD_L))
    pcb = head.fuse([p1, p2])
    pins = Part.makeCompound([Part.makeBox(0.64, FORK_PIN_H, 0.64, App.Vector(sx * 1.27 - 0.32, FORK_T / 2.0, FORK_HEAD_L - 5.0))
                              for sx in (-1, 1)])
    cable = Part.makeCylinder(FORK_CABLE_D / 2.0, 60.0, App.Vector(0, FORK_T / 2.0 + 5.0, FORK_HEAD_L))
    return {"pcb": pcb, "pines": pins, "cable": cable}


def lm393_ref(cx, cy, z0):
    pcb = Part.makeBox(LM393_L, LM393_W, LM393_T, App.Vector(cx - LM393_L / 2.0, cy - LM393_W / 2.0, z0))
    pcb = pcb.cut(Part.makeCylinder(1.5, 5, App.Vector(cx + LM393_HOLE[0], cy + LM393_HOLE[1], z0 - 1)))
    chip = Part.makeBox(5.0, 4.0, 1.8, App.Vector(cx - 2.0, cy - 2.0, z0 + LM393_T))
    pot = Part.makeBox(6.8, 6.8, 7.0, App.Vector(cx - 9.0, cy - 3.4, z0 + LM393_T))
    pins4 = Part.makeBox(2.5, 10.2, 8.5, App.Vector(cx + LM393_L / 2.0 - 3.0, cy - 5.1, z0 + LM393_T))
    pins2 = Part.makeBox(2.5, 5.1, 8.5, App.Vector(cx - LM393_L / 2.0 + 0.5, cy - 2.55, z0 + LM393_T))
    return {"pcb": pcb, "componentes": chip.fuse([pot, pins4, pins2])}


def buck_ref(cx, cy, z0):
    pcb = Part.makeBox(BUCK_L, BUCK_W, 1.6, App.Vector(cx - BUCK_L / 2.0, cy - BUCK_W / 2.0, z0))
    coil = Part.makeBox(12.0, 12.0, 7.0, App.Vector(cx - 4.0, cy - 6.0, z0 + 1.6))
    cap1 = Part.makeCylinder(4.0, 11.0, App.Vector(cx - 14.0, cy - 4.5, z0 + 1.6))
    cap2 = Part.makeCylinder(4.0, 11.0, App.Vector(cx + 15.0, cy + 4.5, z0 + 1.6))
    ic = Part.makeBox(10.0, 9.0, 4.5, App.Vector(cx + 9.0, cy - 9.0, z0 + 1.6))
    pot = Part.makeBox(9.5, 4.8, 10.0, App.Vector(cx - 18.0, cy + 3.0, z0 + 1.6))
    return {"pcb": pcb, "componentes": coil.fuse([cap1, cap2, ic, pot])}


def ds18b20_ref(length_cable=80.0):
    tube = Part.makeCylinder(3.0, 50.0, App.Vector(0, 0, -50.0))
    tip = Part.makeSphere(3.0, App.Vector(0, 0, -50.0))
    cable = Part.makeCylinder(2.0, length_cable, App.Vector(0, 0, 0))
    return {"tubo": tube.fuse(tip), "cable": cable}


def screw_ref(d, length, head_d=None, head_h=None):
    """Tornillo de cabeza cilíndrica con punta en z = 0 y cabeza arriba (para renders)."""
    head_d = head_d or d * 1.8
    head_h = head_h or d * 0.8
    shaft = Part.makeCylinder(d / 2.0, length, App.Vector(0, 0, 0))
    head = Part.makeCylinder(head_d / 2.0, head_h, App.Vector(0, 0, length))
    slot = Part.makeBox(head_d * 0.18, head_d * 1.2, head_h, App.Vector(-head_d * 0.09, -head_d * 0.6, length + head_h * 0.45))
    return shaft.fuse(head).cut(slot)


def perf_xy(cx, cy, hueco):
    """Centro de un agujero («C19»: fila C, columna 19) de la placa perforada de 24 × 10, vista por
    los componentes con las borneras abajo. Distribución: docs-typst/assets/placa_conexiones.json."""
    f, c = "ABCDEFGHIJ".index(hueco[0]), int(hueco[1:])
    return cx + (c - 12.5) * 2.54, cy + (4.5 - f) * 2.54


def perfboard_ref(cx, cy, z0):
    pcb = Part.makeBox(PERF_L, PERF_W, PERF_T, App.Vector(cx - PERF_L / 2.0, cy - PERF_W / 2.0, z0))
    for (dx, dy) in PERF_HOLES:
        pcb = pcb.cut(Part.makeCylinder(PERF_HOLE_D / 2.0, 5, App.Vector(cx + dx, cy + dy, z0 - 1)))
    z = z0 + PERF_T
    # borneras de 5.08 mm en el orden de los pasos: J1 (pH, 4 polos), J2 (12 V, 2) y J3 (temperatura, 3)
    blocks = []
    for h, n in (("I2", 4), ("I11", 2), ("I16", 3)):
        x, y = perf_xy(cx, cy, h)
        blocks.append(Part.makeBox(n * 5.08, 7.6, 10.0, App.Vector(x - 2.54, y - 3.8, z)))
    # tiras de pines H1 (a la TTGO, vertical) y H2 (al YL-38), y los Dupont hembra que reciben
    tiras, dup, w = [], [], 2.54
    for fila in (["%s24" % f for f in "ABCDEFG"], ["C19", "C20", "C21"]):
        for h in fila:
            x, y = perf_xy(cx, cy, h)
            tiras.append(Part.makeBox(w, w, 2.5, App.Vector(x - w / 2, y - w / 2, z)).fuse(
                Part.makeBox(0.64, 0.64, 6.0, App.Vector(x - 0.32, y - 0.32, z + 2.5))))
            dup.append(Part.makeBox(w - 0.01, w - 0.01, 14.0, App.Vector(x - w / 2 + 0.005, y - w / 2 + 0.005, z + 2.5)))
    # diodos y resistencias acostados
    ax = []
    for a, b, r, largo in (("G11", "C11", 1.35, 5.0), ("A8", "A12", 1.35, 5.0), ("G16", "G20", 1.15, 6.3),
                           ("D6", "D10", 1.15, 6.3), ("C14", "G14", 1.15, 6.3)):
        p, q = [App.Vector(*perf_xy(cx, cy, h), z + r) for h in (a, b)]
        d = (q - p).normalize()
        m = (p + q) * 0.5
        ax.append(Part.makeCylinder(r, largo, m - d * (largo / 2.0), d).fuse(
            Part.makeCylinder(0.35, (q - p).Length, p, d)))
    return {"pcb": pcb, "borneras": Part.makeCompound(blocks), "header": Part.makeCompound(tiras),
            "axiales": Part.makeCompound(ax), "dupont": Part.makeCompound(dup)}
