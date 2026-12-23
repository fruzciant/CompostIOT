"""
CompostIOT — Nodo Emisor de intemperie (rev. C)
Caja paramétrica para LILYGO TTGO LoRa32 V2.1_1.6 (T3 V1.6.1, SX1278 433 MHz)
+ sensor de pH CWT-Soil-PH-V5 + placa perforada de conexiones 7×3 cm.

Montaje en campo: vertical, sobre estaca, con TODAS las perforaciones en la cara
inferior (-Y): antena, alimentación, sondas. La cara superior queda ciega y
protegida por un alero, así la lluvia no tiene por dónde entrar.

Ejes de la caja:
  +X derecha, +Y arriba (en campo), +Z hacia el frente (tapa con visor OLED).
  Z = 0 es la cara trasera exterior (va contra la estaca).

Ejecutar sin GUI:
  freecadcmd -c "exec(open('hardware-cad/scripts/build_emisor.py').read())"
o con la GUI de FreeCAD abierta (genera además el documento .FCStd con colores).

Variantes (VARIANT, o variable de entorno CIOT_EMISOR_VARIANT):
  "red"     (por defecto) adaptador 12 V + reductor; geometría de la revisión B sin cambios.
  "bateria" caja BAY_H - 3 mm más profunda con 2 portapilas 1×18650 en el piso, bajo la
            placa de módulos (sin reductor). Salida en hardware-cad/emisor_bateria/
            (ver build_emisor_bateria.py). Tapa, empaque y tapones son los mismos de emisor/.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(
    os.getcwd(), "hardware-cad", "scripts")
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import importlib

import FreeCAD as App
import Part

import branding
import ciot_common as C
import sensors as S

importlib.reload(C)
importlib.reload(S)
importlib.reload(branding)

VARIANT = globals().get("VARIANT", os.environ.get("CIOT_EMISOR_VARIANT", "red"))
if VARIANT not in ("red", "bateria"):
    raise ValueError("VARIANT debe ser 'red' o 'bateria'")
BAT = VARIANT == "bateria"
OUT_DIR = os.path.join(C.CAD_DIR, "emisor_bateria" if BAT else "emisor")
DOC_NAME = "CompostIOT_NodoEmisorBateria" if BAT else "CompostIOT_NodoEmisor"
STEP_NAME = "CompostIOT_NodoEmisorBateria_Imprimible.step" if BAT else "CompostIOT_NodoEmisor_Imprimible.step"


def N(name):
    """Nombre de pieza según la variante (solo cambian las piezas que son distintas)."""
    if BAT and name in ("Emisor_Base", "Emisor_Placa_Modulos"):
        return name.replace("Emisor_", "EmisorBat_")
    return name


# ==============================================================================
# PARÁMETROS
# ==============================================================================
L = 156.0           # ancho exterior (X)
W = 100.0           # alto exterior (Y)
# Bahía de baterías (solo variante "bateria"): los portapilas apoyan en el piso y la
# placa de módulos sube BAY_H; la caja crece lo mismo que sube la placa.
BAY_CLEAR = 1.0
BAY_H = S.HOLDER18650_H + BAY_CLEAR
H = 36.0 + ((BAY_H - 3.0) if BAT else 0.0)   # profundidad de la base hasta el plano de la tapa (Z)
WALL = 3.0
FLOOR = 3.0
R_OUT = 7.0

# Borde superior reforzado para el canal del empaque
RIM_W = 6.5         # ancho del borde medido desde la cara exterior
RIM_H = 6.0         # altura del refuerzo (Z = H-RIM_H .. H)
RIM_CHAMFER = RIM_W - WALL   # chaflán 45° bajo el refuerzo (imprimible sin soporte)
GROOVE_C = RIM_W / 2.0       # línea media del canal, desde la cara exterior
GROOVE_W = 2.4
GROOVE_D = 3.2
# Empaque de labio: una base que llena el canal y un labio delgado inclinado que la lengüeta
# dobla. Un anillo macizo de TPU 95A pediría miles de newtons a 4 tornillos M3 y la tapa
# quedaría abierta por el centro; el labio pide unas decenas (ver verificaciones.empaque).
GASKET_BAND = 2.2
GASKET_BASE_H = 0.6
GASKET_H = 3.0                       # alto total del labio sin comprimir
LIP_T = 0.5
LIP_BASE_OFF = -0.95                 # borde interior del labio, desde la línea media del canal
LIP_LEAN = 0.8                       # corrimiento hacia afuera en la punta
TONGUE_BAND = 1.4
TONGUE_H = 1.2

# Tapa
LID_T = 3.5
# Nervios interiores (la tapa se imprime boca abajo: crecen hacia arriba, sin soporte). Frenan
# el pandeo entre tornillos separados 140 mm. El inferior es bajo porque pasa sobre la TTGO.
RIB_X = 63.0
RIB_TOP = (40.2, 43.1, 7.5)          # y0, y1, alto
RIB_BOT = (-43.1, -40.6, 2.8)
LENS_POCKET = (31.0, 20.0, 2.0)      # rebaje interno para ventana de acrílico 30×19×2
LENS_SIZE = (30.0, 19.0, 2.0)
WIN = (25.0, 14.0)                   # abertura visible del OLED
WIN_CHAMFER = 1.5

# Tornillería tapa: 4× M3×12 autorroscante (o inserto M3 si BOSS_INSERT=True)
BOSS_OFF = 8.0
BOSS_R = 4.5
BOSS_INSERT = False
M3_PILOT_R = 1.3 if not BOSS_INSERT else 2.05
M3_CLEAR_R = 1.7
M3_HEAD_R = 3.25
M3_HEAD_D = 2.0

# Placa TTGO (marco de referencia: SMA hacia abajo, OLED al frente)
TTGO_EDGE_GAP = 4.0                  # borde SMA del PCB a la cara interna inferior
GLASS_TO_LID = 1.5                   # cristal OLED -> cara interna de la tapa
TTGO_CX = 30.0
INNER_HY = W / 2.0 - WALL
TTGO_CY = -INNER_HY + TTGO_EDGE_GAP + C.PCB_HX
TTGO_ZF = H - GLASS_TO_LID + C.OLED_FRONT_Z_S          # cara del OLED del PCB
FRAME = C.BoardFrame("sma_abajo", TTGO_CX, TTGO_CY, TTGO_ZF)
M2_PILOT_R = 0.8                     # tornillo M2×6 metálico (piloto Ø1.6)
# Apoyos en el extremo USB: el inferior se corre hacia el centro para despejar
# la contratuerca del prensaestopas T y la tuerca de la antena.
TTGO_PADS_S = [(-11.3, -27.0), (11.3, -30.6)]

# Perforaciones inferiores (-Y). Z de centro de prensaestopas:
GLAND_Z = 15.0
HOLE_PG7 = 12.7
HOLE_PG9 = 15.4
ANT_HOLE = 11.0                      # deja pasar la tuerca moleteada de la antena
PORTS = [
    # (nombre, x, diámetro, z)
    ("pH", -54.0, HOLE_PG9, GLAND_Z),    # sonda CWT-Soil-PH-V5 (cable de 4 hilos)
    ("12V", -32.0, HOLE_PG9, GLAND_Z),   # adaptador 12 V DC
    ("T", -11.0, HOLE_PG7, GLAND_Z),
    ("ANT", None, ANT_HOLE, None),   # se calcula desde el eje SMA
    # H pasa bajo la TTGO: x = 47 cae libre entre los Dupont de IO12 (x 40.6) e IO39 (x 53.3)
    ("H", 47.0, HOLE_PG7, GLAND_Z),
]

# Alero superior
ROOF_T = 3.0
ROOF_EXT = 18.0      # vuelo por delante de la tapa
GUSSET_T = 3.0
GUSSET_DEPTH = 15.0
GUSSET_TIP = 4.0     # profundidad de la cartela en la punta del alero
ROOF_GAP = 0.4       # holgura de la tapa con el alero y las cartelas

# Orejas de montaje
EAR_EXT = 18.0
EAR_Y = 80.0
EAR_T = 6.0
EAR_HOLE_R = 2.75     # M5
EAR_HOLE_DY = 28.0

# Placa de módulos atornillada al fondo: placa de conexiones 7×3 cm (borneras hacia
# los prensaestopas), reductor 12->5 V y comparador LM393 del higrómetro.
PLATE_X0, PLATE_X1 = -64.0, 64.0
PLATE_Y0, PLATE_Y1 = -12.5, 46.0
PLATE_T = 2.5
PLATE_BOSS_H = BAY_H if BAT else 3.0
PLATE_SCREWS = [(-58.0, -4.0), (58.0, -4.0), (58.0, 38.0), (-4.0, 40.0)]
PLATE_Z0 = FLOOR + PLATE_BOSS_H
PERF_C = (-6.0, 4.0)           # placa perforada 7×3 cm
BUCK_C = (-36.0, 33.0)         # reductor LM2596 (o MP1584)
LM393_C = (22.0, 33.0)         # comparador del higrómetro
MODULE_STANDOFF_H = 4.0
PLATE_HEAD_D = 1.2             # asiento de la cabeza M3; deja 1.3 mm de placa y 0.3 mm bajo la punta
MODULE_PILOT_D = 5.4           # piloto de los separadores: entra 1.4 mm en la placa (tornillos de 6)

# Portapilas (variante "bateria"): esquina mínima de cada uno, a lo largo de X.
HOLDER_GAP = 3.0                       # divisor central entre los dos portapilas
HOLDERS_XY = [(-50.0, -11.5), (-50.0, -11.5 + S.HOLDER18650_W + HOLDER_GAP)]
CRADLE_H = 3.0                         # altura de topes y divisor
CRADLE_T = 1.2                         # espesor de los topes laterales exteriores
TIE_X = [-30.0, 8.0]                   # amarres que abrazan los dos portapilas (pasan por encima)
BMS_C = (41.0, 0.0)                    # zona del módulo de protección 1S (BMS_W en X × BMS_L en Y)
TTGO_POST_RB = (5.5, 4.6) if BAT else (4.5, 3.8)   # radio base: postes con tornillo / apoyos
# Cara plana de los postes con tornillo, para despejar el Dupont del primer pin (y_s 27.07)
POST_FLAT_YS = 27.45
POST_FLAT_H = 24.0                     # cabezal 2.5 + Dupont 14 + curva del cable


def ant_port():
    p, _ = FRAME.sma_axis()
    return p.x, p.z


# ==============================================================================
# BAHÍA DE BATERÍAS (variante "bateria")
# ==============================================================================
def battery_cradle():
    """Topes bajos en el piso para dos portapilas 1×18650, puentes para dos amarres que
    los abrazan por encima (sujetan también las celdas) y marco que señala la zona del BMS."""
    L, W = S.HOLDER18650_L, S.HOLDER18650_W
    (x0, y0a), (_, y0b) = HOLDERS_XY
    z0 = FLOOR - 0.2
    h = CRADLE_H + 0.2
    y_lo, y_hi = y0a, y0b + W
    out = [
        C.cbox(x0 + L / 2.0, y_lo - CRADLE_T / 2.0, z0, L - 12.0, CRADLE_T, h),        # tope inferior
        C.cbox(x0 + L / 2.0, y_hi + CRADLE_T / 2.0, z0, L - 12.0, CRADLE_T, h),        # tope superior
        C.cbox(x0 + L / 2.0, y0a + W + HOLDER_GAP / 2.0, z0, L - 12.0, HOLDER_GAP, h),  # divisor
    ]
    for (hx, hy) in HOLDERS_XY:                                                     # topes de extremo
        for ex in (hx - 0.8, hx + L + 0.8):
            out.append(C.cbox(ex, hy + W / 2.0, z0, 1.6, W - 6.0, h))
    for tx in TIE_X:
        out.append(C.zip_tie_bridge(tx, y_lo - CRADLE_T - 3.6, FLOOR - 0.2, tunnel_axis="y"))
        out.append(C.zip_tie_bridge(tx, y_hi + CRADLE_T + 3.6, FLOOR - 0.2, tunnel_axis="y"))
    frame = C.cbox(BMS_C[0], BMS_C[1], z0, S.BMS_W, S.BMS_L, 0.8).cut(
        C.cbox(BMS_C[0], BMS_C[1], z0 - 1.0, S.BMS_W - 1.6, S.BMS_L - 1.6, 3.0))
    out.append(frame)
    return out


# ==============================================================================
# BASE
# ==============================================================================
def build_base():
    inner_l = L - 2 * WALL
    inner_w = W - 2 * WALL
    body = C.rbox(L, W, H, R_OUT)

    # Orejas laterales en la cara trasera
    ears = C.rbox(L + 2 * EAR_EXT, EAR_Y, EAR_T, 5.0)
    # Alero superior (losa vertical en impresión) + dos cartelas
    # losa del alero separada 0.4 mm de la tapa; unida a la pared superior solo bajo Z = H
    roof_l = L + 2 * (ROOF_GAP + GUSSET_T)
    roof = C.cbox(0, W / 2.0 + ROOF_GAP + ROOF_T / 2.0, 0.0, roof_l, ROOF_T, H + LID_T + ROOF_EXT).fuse(
        C.cbox(0, W / 2.0 + 0.2, 0.0, L - 2.0, 0.5, H))
    z_top = H + LID_T + ROOF_EXT
    gussets = []
    for sx in (-1, 1):
        # Por fuera de la tapa: nacen en la cama, se unen a la pared lateral bajo Z = H y son
        # más hondas en la raíz que en la punta. La tapa entra y sale recta entre las dos.
        x0 = L / 2.0 + ROOF_GAP if sx > 0 else -L / 2.0 - ROOF_GAP - GUSSET_T
        y1 = W / 2.0 + ROOF_GAP + 0.1
        gussets.append(C.prism_yz([(W / 2.0 - GUSSET_DEPTH, 0.0), (y1, 0.0), (y1, z_top),
                                   (y1 - GUSSET_TIP, z_top), (W / 2.0 - GUSSET_DEPTH, H)], x0, GUSSET_T))
        gussets.append(C.cbox(sx * (L / 2.0 + ROOF_GAP / 2.0), W / 2.0 - GUSSET_DEPTH + 4.0, 0.0,
                              ROOF_GAP + 0.4, 8.0, H))
    body = C.fuse_all(body, [ears, roof] + gussets)

    # Cavidad: parte baja con pared WALL, chaflán 45°, borde superior RIM_W
    z_ch0 = H - RIM_H - RIM_CHAMFER
    cav_low = C.rbox(inner_l, inner_w, z_ch0 - FLOOR + 0.01, R_OUT - WALL, FLOOR)
    cham = Part.makeLoft([
        Part.Wire(C.rrect_face(inner_l, inner_w, R_OUT - WALL, z_ch0).OuterWire.Edges),
        Part.Wire(C.rrect_face(L - 2 * RIM_W, W - 2 * RIM_W, max(1.0, R_OUT - RIM_W), H - RIM_H).OuterWire.Edges),
    ], True)
    cav_top = C.rbox(L - 2 * RIM_W, W - 2 * RIM_W, RIM_H + 1.0, max(1.0, R_OUT - RIM_W), H - RIM_H - 0.01)
    body = body.cut(cav_low).cut(cham).cut(cav_top)

    adds = []
    # Torres M3 de la tapa, unidas a las esquinas
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx, by = sx * (L / 2.0 - BOSS_OFF), sy * (W / 2.0 - BOSS_OFF)
            adds.append(C.cyl_z(bx, by, FLOOR - 0.2, BOSS_R, H - FLOOR + 0.2 - 0.01))
            cx = (bx + sx * (L / 2.0 - WALL + 0.5)) / 2.0
            cy = (by + sy * (W / 2.0 - WALL + 0.5)) / 2.0
            adds.append(C.cbox(cx, cy, FLOOR - 0.2, abs(sx * (L / 2.0 - WALL + 0.5) - bx),
                               abs(sy * (W / 2.0 - WALL + 0.5) - by), H - FLOOR + 0.2 - 0.01))

    # Postes TTGO: 2 con tornillo M2 en el extremo de agujeros + 2 apoyos en el extremo USB
    z_back = FRAME.pcb_back_z()
    for (xs, ys) in C.TTGO_HOLES_S:
        p = FRAME.pt(xs, ys)
        flat_x = FRAME.pt(0.0, POST_FLAT_YS).x
        adds.append(C.standoff(p.x, p.y, FLOOR - 0.2, z_back, 2.8, TTGO_POST_RB[0], M2_PILOT_R, 8.0).cut(
            C.cbox(flat_x - 5.0, p.y, z_back - POST_FLAT_H, 10.0, 14.0, POST_FLAT_H + 1.0)))
    for (xs, ys) in TTGO_PADS_S:
        p = FRAME.pt(xs, ys)
        adds.append(C.standoff(p.x, p.y, FLOOR - 0.2, z_back, 2.2, TTGO_POST_RB[1]))
    ha, hb = FRAME.pt(*C.TTGO_HOLES_S[0]), FRAME.pt(*C.TTGO_HOLES_S[1])
    if BAT:
        # Nervadura alta entre los dos postes largos; termina 8 mm bajo la placa para no
        # tocar los componentes traseros. Se funde con los postes antes del resto.
        web = C.cbox(ha.x, (ha.y + hb.y) / 2.0, FLOOR - 0.2, 2.4, abs(hb.y - ha.y), z_back - 8.0 - FLOOR)
        i_post = len(adds) - 4                       # los dos postes con tornillo (antes de los apoyos)
        tall = adds[i_post].fuse(adds[i_post + 1]).fuse(web).removeSplitter()
        adds = adds[:i_post] + [tall] + adds[i_post + 2:]
    else:
        adds.append(C.cbox(ha.x, (ha.y + hb.y) / 2.0, FLOOR - 0.2, 2.4, abs(hb.y - ha.y), 12.0))

    # Torretas de la placa de módulos (en la variante con batería son columnas)
    for (x, y) in PLATE_SCREWS:
        if BAT:
            adds.append(C.standoff(x, y, FLOOR - 0.2, FLOOR + PLATE_BOSS_H, 4.0, 5.0))
        else:
            adds.append(C.cyl_z(x, y, FLOOR - 0.2, 4.0, PLATE_BOSS_H + 0.2))

    if BAT:
        adds += battery_cradle()

    # Refuerzo exterior alrededor de los pasos inferiores (asiento plano de prensaestopas)
    body = C.fuse_all(body, adds)

    # Canal del empaque (después de las torres para que las atraviese limpio)
    cuts = [C.rring(L - 2 * GROOVE_C, W - 2 * GROOVE_C, R_OUT - GROOVE_C, GROOVE_W, GROOVE_D + 1.0, H - GROOVE_D)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx, by = sx * (L / 2.0 - BOSS_OFF), sy * (W / 2.0 - BOSS_OFF)
            cuts.append(C.cyl_z(bx, by, H - 13.0, M3_PILOT_R, 14.0))
    for (x, y) in PLATE_SCREWS:
        cuts.append(C.cyl_z(x, y, 1.0, 1.3, FLOOR + PLATE_BOSS_H))   # M3×6 autorroscante

    # Pasos inferiores
    ax, az = ant_port()
    for name, x, d, z in PORTS:
        if name == "ANT":
            x, z = ax, az
            cuts.append(C.teardrop_y(x, -W / 2.0 - 2.0, z, d / 2.0, WALL + RIM_W + 4.0))
        else:
            cuts.append(C.teardrop_y(x, -W / 2.0 - 2.0, z, d / 2.0, WALL + 4.0))

    # Orejas: M5 + ranura vertical para abrazadera o amarre
    for sx in (-1, 1):
        ex = sx * (L / 2.0 + EAR_EXT / 2.0)
        for sy in (-1, 1):
            cuts.append(C.cyl_z(ex, sy * EAR_HOLE_DY, -1.0, EAR_HOLE_R, EAR_T + 2.0))
        cuts.append(C.cbox(ex, 0.0, -1.0, 4.5, 16.0, EAR_T + 2.0))

    body = C.cut_all(body, cuts)

    # Rótulos en bajo relieve en la cara inferior exterior, por encima (hacia el frente)
    # de la brida de cada prensaestopas para que no queden tapados.
    flange_r = {"pH": 11.0, "12V": 11.0, "T": 8.5, "H": 8.5, "ANT": 6.4}
    labels = []
    for name, x, d, z in PORTS:
        if name == "ANT":
            x, z = ax, az
        # ANT va más pequeño: entre su agujero y el borde solo quedan 6.6 mm
        t = branding.make_text_cutout(name, 0.0, 0.0, 0.0, font_size=3.0 if name == "ANT" else 4.0, depth=0.5,
                                      align="center")
        if t is None:
            continue
        # texto creado en XY (normal +Z) -> cara -Y; lectura +X, arriba +Z: no queda en espejo
        t.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)
        t.translate(App.Vector(x, -W / 2.0, z + flange_r[name] + (3.0 if name == "ANT" else 4.2)))
        labels.append(t)
    if labels:
        body = C.cut_all(body, labels)

    return body.removeSplitter()


# ==============================================================================
# TAPA (se imprime con la cara exterior sobre la cama: sin soportes)
# ==============================================================================
def lid_window_center():
    p = FRAME.pt(*C.OLED_ACTIVE_C_S)
    return p.x, p.y


def build_lid():
    lid = C.rbox(L, W, LID_T, R_OUT, H)
    tongue = C.rring(L - 2 * GROOVE_C, W - 2 * GROOVE_C, R_OUT - GROOVE_C, TONGUE_BAND, TONGUE_H + 0.01, H - TONGUE_H)
    ribs = [C.cbox(0.0, (y0 + y1) / 2.0, H - h, 2 * RIB_X, y1 - y0, h + 0.01) for (y0, y1, h) in (RIB_TOP, RIB_BOT)]
    lid = lid.fuse([tongue] + ribs)

    wx, wy = lid_window_center()
    pl, pw, pd = LENS_POCKET
    pocket = C.cbox(wx, wy, H - 0.5, pl, pw, pd + 0.5)
    z_skin = H + pd
    inner = C.rrect_face(WIN[0], WIN[1], 1.0, z_skin - 0.01, wx, wy)
    outer = C.rrect_face(WIN[0] + 2 * WIN_CHAMFER, WIN[1] + 2 * WIN_CHAMFER, 1.0 + WIN_CHAMFER, H + LID_T + 0.01, wx, wy)
    window = Part.makeLoft([Part.Wire(inner.OuterWire.Edges), Part.Wire(outer.OuterWire.Edges)], True)
    lid = lid.cut(pocket).cut(window)

    cuts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx, by = sx * (L / 2.0 - BOSS_OFF), sy * (W / 2.0 - BOSS_OFF)
            cuts.append(C.cyl_z(bx, by, H - 2.0, M3_CLEAR_R, LID_T + 4.0))
            cuts.append(C.m3_counterbore_down(bx, by, H + LID_T, M3_HEAD_D, M3_HEAD_R, M3_CLEAR_R))
    lid = C.cut_all(lid, cuts)

    mark = branding.make_institutional_mark(
        cx_text=-62.0, cy_text=32.0, z_top=H + LID_T, text_font=4.0,
        line_gap=6.2, text_align="left", max_text_width=96.0, depth=0.6,
    )
    lid = lid.cut(mark)
    t = branding.make_text_cutout("CompostIOT · Nodo emisor", -62.0, 16.0, H + LID_T,
                                  font_size=4.0, depth=0.6, align="left")
    if t is not None:
        lid = lid.cut(t)
    return lid.removeSplitter()


def build_lens_ref():
    wx, wy = lid_window_center()
    a, b, c = LENS_SIZE
    return C.cbox(wx, wy, H, a, b, c)


# ==============================================================================
# EMPAQUE, PASACABLE Y TAPÓN (TPU 95A)
# ==============================================================================
def build_gasket():
    z0 = H - GROOVE_D
    ln, wd, r = L - 2 * GROOVE_C, W - 2 * GROOVE_C, R_OUT - GROOVE_C
    base = C.rring(ln, wd, r, GASKET_BAND, GASKET_BASE_H, z0)
    a = LIP_BASE_OFF
    lip = C.rring_offsets(ln, wd, r, (a, a + LIP_T), (a + LIP_LEAN, a + LIP_LEAN + LIP_T),
                          z0 + GASKET_BASE_H - 0.2, z0 + GASKET_H)
    return base.fuse(lip).removeSplitter()


def place_on_bottom(shape, x, z):
    """Las piezas de paso se modelan con eje +Z y origen en la cara exterior;
    aquí se llevan al agujero de la cara inferior (eje -Y hacia afuera)."""
    s = shape.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)  # +Z -> -Y
    s.translate(App.Vector(x, -W / 2.0, z))
    return s


# ==============================================================================
# PLACA DE MÓDULOS
# ==============================================================================
def build_module_plate():
    plate = C.cbox((PLATE_X0 + PLATE_X1) / 2.0, (PLATE_Y0 + PLATE_Y1) / 2.0, PLATE_Z0,
                   PLATE_X1 - PLATE_X0, PLATE_Y1 - PLATE_Y0, PLATE_T)
    z_top = PLATE_Z0 + PLATE_T
    adds, cuts = [], []
    for (x, y) in PLATE_SCREWS:
        cuts.append(C.cyl_z(x, y, PLATE_Z0 - 1.0, 1.7, PLATE_T + 2.0))
        cuts.append(C.cyl_z(x, y, z_top - PLATE_HEAD_D, 3.1, 2.0))   # asiento cabeza M3 cilíndrica

    if not BAT:
        # Reductor: marco de 1.2 mm + 2 ranuras para un amarre que pasa por debajo de la placa
        bl, bw = S.BUCK_L + 0.8, S.BUCK_W + 0.8
        frame = C.cbox(BUCK_C[0], BUCK_C[1], z_top - 0.1, bl + 3.2, bw + 3.2, 1.3).cut(
            C.cbox(BUCK_C[0], BUCK_C[1], z_top - 1.0, bl, bw, 3.0))
        adds.append(frame)
        cuts.append(C.cbox(BUCK_C[0], BUCK_C[1] - bw / 2.0 - 3.4, PLATE_Z0 - 1.0, 4.6, 2.2, PLATE_T + 4.0))
        # arriba el amarre rodea el canto de la placa: muesca para que no roce la pared de la base
        cuts.append(C.cbox(BUCK_C[0], PLATE_Y1 - 0.7 + 1.0, PLATE_Z0 - 1.0, 4.6, 3.4, PLATE_T + 4.0))
    else:
        # Sin reductor: ventana grande para pasar los cables de la batería y ver los portapilas.
        # No lleva marco: el reductor no tiene dónde montarse en esta variante.
        cuts.append(C.cbox(BUCK_C[0], BUCK_C[1] - 1.0, PLATE_Z0 - 1.0, 40.0, 18.0, PLATE_T + 2.0))
    # Comparador LM393: un separador M3 en su agujero + apoyo en el otro extremo + amarre
    hx, hy = LM393_C[0] + S.LM393_HOLE[0], LM393_C[1] + S.LM393_HOLE[1]
    adds.append(C.standoff(hx, hy, z_top - 0.1, z_top + MODULE_STANDOFF_H, 2.8, 3.6))
    cuts.append(C.cyl_z(hx, hy, z_top + MODULE_STANDOFF_H - MODULE_PILOT_D, 1.3, MODULE_PILOT_D + 1.0))
    adds.append(C.cbox(LM393_C[0] + S.LM393_L / 2.0 - 8.0, LM393_C[1], z_top - 0.1, 3.0, S.LM393_W - 2.0,
                       MODULE_STANDOFF_H + 0.1))
    for sy in (-1, 1):
        cuts.append(C.cbox(LM393_C[0] + 4.0, LM393_C[1] + sy * (S.LM393_W / 2.0 + 2.6), PLATE_Z0 - 1.0, 4.6, 2.2,
                           PLATE_T + 2.0))
    # Placa perforada 7×3 cm (tornillo M2×6 autorroscante)
    for (dx, dy) in S.PERF_HOLES:
        x = PERF_C[0] + dx
        y = PERF_C[1] + dy
        adds.append(C.standoff(x, y, z_top - 0.1, z_top + MODULE_STANDOFF_H, 2.4, 3.2))
        cuts.append(C.cyl_z(x, y, z_top + MODULE_STANDOFF_H - MODULE_PILOT_D, 0.8, MODULE_PILOT_D + 1.0))

    plate = C.fuse_all(plate, adds)

    # Aligeramientos (ahorran material y dejan ver el cableado)
    cuts.append(C.cbox(PERF_C[0], PERF_C[1], PLATE_Z0 - 1.0, 54.0, 16.0, PLATE_T + 2.0))
    cuts.append(C.cbox(48.0, 17.0, PLATE_Z0 - 1.0, 16.0, 36.0, PLATE_T + 2.0))
    plate = C.cut_all(plate, cuts)

    t = branding.make_text_cutout("CIOT-E4B" if BAT else "CIOT-E4", 41.5, PLATE_Y1 - 4.0, z_top, font_size=2.5,
                                  depth=0.4)
    if t is not None:
        plate = plate.cut(t)
    return plate.removeSplitter()


# ==============================================================================
# REFERENCIAS (no se imprimen)
# ==============================================================================
def ref_buck():
    return S.buck_ref(BUCK_C[0], BUCK_C[1], PLATE_Z0 + PLATE_T + 1.0)


def ref_lm393():
    return S.lm393_ref(LM393_C[0], LM393_C[1], PLATE_Z0 + PLATE_T + MODULE_STANDOFF_H)


def ref_perfboard():
    z0 = PLATE_Z0 + PLATE_T + MODULE_STANDOFF_H
    return S.perfboard_ref(PERF_C[0], PERF_C[1], z0)


def ref_glands():
    out = []
    for name, x, d, z in PORTS:
        if name in ("pH", "12V", "T", "H"):
            kind = "PG9" if name in ("pH", "12V") else "PG7"
            out.append((name, place_on_bottom(S.gland_ref(kind, WALL), x, z)))
    return out


def build_all():
    parts = {
        N("Emisor_Base"): build_base(),
        "Emisor_Tapa": build_lid(),
        "Emisor_Empaque_TPU": build_gasket(),
        "Emisor_Tapon_PG9_TPU": place_on_bottom(S.build_blank_plug(HOLE_PG9, WALL), -54.0, GLAND_Z),
        N("Emisor_Placa_Modulos"): build_module_plate(),
        "Sonda_Humedad_Capuchon": S.build_fork_cap(),
    }
    return parts


# Piezas que se exportan como STL en OUT_DIR. En la variante con batería solo las
# nuevas: tapa, empaque, tapones y capuchón se imprimen de emisor/.
EXPORT_PARTS = ["EmisorBat_Base", "EmisorBat_Placa_Modulos"] if BAT else None


PRINT_ORIENT = {
    # rotaciones para dejar cada STL apoyado en su cara correcta sobre la cama
    "Emisor_Base": None,                                 # fondo sobre la cama
    "EmisorBat_Base": None,
    "EmisorBat_Placa_Modulos": None,
    "Emisor_Tapa": ("flip",),                            # cara exterior sobre la cama
    "Emisor_Empaque_TPU": None,
    "Emisor_Tapon_PG9_TPU": ("bed_from_bottom",),
    "Emisor_Placa_Modulos": None,
    "Sonda_Humedad_Capuchon": None,
}


def orient_for_print(name, shape):
    s = shape.copy()
    rule = PRINT_ORIENT.get(name)
    if rule == ("flip",):
        s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
    elif rule == ("bed_from_bottom",):
        # en su sitio la brida exterior mira a -Y: girar +90° la deja contra la cama
        s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)
    bb = s.BoundBox
    s.translate(App.Vector(-(bb.XMin + bb.XMax) / 2.0, -(bb.YMin + bb.YMax) / 2.0, -bb.ZMin))
    return s


def export(parts, out_dir=OUT_DIR):
    import MeshPart
    os.makedirs(out_dir, exist_ok=True)
    names = [k for k in parts if EXPORT_PARTS is None or k in EXPORT_PARTS]
    for name in names:
        s = orient_for_print(name, parts[name])
        mesh = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.15, Relative=False)
        mesh.write(os.path.join(out_dir, name + ".stl"))
    comp = [parts[k] for k in names]
    Part.makeCompound(comp).exportStep(os.path.join(out_dir, STEP_NAME))


def build_refs():
    """Sólidos de referencia (no se imprimen) en posición de ensamble."""
    refs = {}
    for k, v in C.ttgo_ref_parts(FRAME).items():
        refs["ttgo_" + k] = v
    if not BAT:
        for k, v in ref_buck().items():
            refs["buck_" + k] = v
    else:
        for i, (hx, hy) in enumerate(HOLDERS_XY, 1):
            for k, v in S.holder18650_ref(hx, hy, FLOOR).items():
                refs["%s_%d" % (k, i)] = v
        refs["bms"] = S.bms_ref(BMS_C[0], BMS_C[1], FLOOR)
    for k, v in ref_lm393().items():
        refs["lm393_" + k] = v
    for k, v in ref_perfboard().items():
        refs["perf_" + k] = v
    refs["acrilico"] = build_lens_ref()
    for n, g in ref_glands():
        refs["prensaestopas_" + n] = g
    return refs


CHECK_SKIP = ["Emisor_Tapon_PG9_TPU", "Sonda_Humedad_Capuchon"]
CHECK_PAIRS = [("Emisor_Tapa", N("Emisor_Base")), ("Emisor_Empaque_TPU", N("Emisor_Base")),
               ("Emisor_Empaque_TPU", "Emisor_Tapa"), (N("Emisor_Placa_Modulos"), N("Emisor_Base")),
               ("Emisor_Tapon_PG9_TPU", N("Emisor_Base"))]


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


def main():
    parts = build_all()
    for n, s in parts.items():
        print("%-28s valid=%s solids=%d vol=%.0f mm3 bb=%s" % (
            n, s.isValid(), len(s.Solids), s.Volume,
            tuple(round(v, 1) for v in (s.BoundBox.XLength, s.BoundBox.YLength, s.BoundBox.ZLength))))
    export(parts)
    save_fcstd(parts, build_refs())
    print("OK emisor ->", OUT_DIR)
    return parts


if __name__ == "__main__":
    main()
