"""
CompostIOT — utilidades geométricas comunes y modelo de referencia de la placa
LILYGO TTGO LoRa32 V2.1_1.6 (T3 V1.6.1).

Todas las cotas de la placa provienen del modelo STEP oficial de LILYGO
(Xinyuan-LilyGO/LilyGo-LoRa-Series/dimensions/T3_V1.6_3D.7z) y del plano
T3-V1.6-DXF.png del mismo repositorio. Se guardan aquí en el sistema de
coordenadas propio de ese STEP ("coordenadas placa", sufijo _s):

  x_s : ancho de la placa. x_s = -13.565 es el borde del conector SMA.
  y_s : largo de la placa. y_s = -32.235 es el extremo del micro-USB / microSD.
  z_s : espesor. z_s = 0 es la cara del OLED (frente); el PCB ocupa 0..1 mm
        y los componentes traseros (SMA, LoRa, JST) crecen hacia z_s > 1.
"""

import math
import os

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
CAD_DIR = os.path.dirname(HERE)
REF_DIR = os.path.join(CAD_DIR, "referencias", "lilygo_t3_v1.6.1")
TTGO_STEP = os.path.join(REF_DIR, "t3_v1-6.stp")

# ------------------------------------------------------------------------------
# Placa TTGO LoRa32 V2.1_1.6 (coordenadas placa)
# ------------------------------------------------------------------------------
PCB_X = 27.13
PCB_Y = 64.47
PCB_T = 1.0
PCB_HX = PCB_X / 2.0
PCB_HY = PCB_Y / 2.0

# Solo existen 2 agujeros de montaje (Ø2.0 mm), en el extremo opuesto al USB
TTGO_HOLES_S = [(-10.12, 29.67), (12.03, 29.67)]
TTGO_HOLE_D = 2.0
# Apoyos sin tornillo en el extremo USB (zona libre de componentes traseros)
TTGO_PADS_S = [(-11.3, -30.6), (11.3, -30.6)]

# Conector SMA hembra en ángulo recto (cara trasera)
SMA_AXIS_S = (-17.73, 7.5)          # (y_s, z_s) del eje
SMA_TIP_X_S = -20.03                # cara del conector (6.47 mm fuera del PCB)
SMA_NUT_START_X_S = -14.83          # inicio de la tuerca moleteada de la antena
ANT_NUT_D = 9.3                     # diámetro tuerca moleteada antena
ANT_LEN = 50.0                      # longitud aproximada de la antena 433 MHz

OLED_GLASS_S = (-8.54, 8.26, -6.88, 17.82)   # x0, x1, y0, y1 (z_s -3.7..-2.5)
OLED_FRONT_Z_S = -3.7
OLED_ACTIVE_C_S = (-1.0, 5.5)                # centro aprox. del área activa
USB_S = (2.65, 10.55, -33.23, -27.7, -2.71, 0.9)
TF_S = (-11.11, -0.22, -32.13, -27.18, -2.7, 0.0)
SWITCH_S = (10.26, 15.66, -26.0, -17.62, 1.0, 4.9)   # interruptor lateral ON/OFF
RST_S = (10.29, 14.27, -13.21, -7.41, 1.0, 3.0)      # pulsador RST lateral
BACK_MAX_Z_S = 5.65     # componentes traseros (sin contar el SMA)
SMA_BACK_MAX_Z_S = 10.87


class BoardFrame:
    """Transformación rígida de coordenadas placa -> coordenadas caja.

    mode = "sma_abajo"  (emisor):   X = y_s + cx,  Y =  x_s + cy, Z = -z_s + zf
    mode = "sma_arriba" (receptor): X = -y_s + cx, Y = -x_s + cy, Z = -z_s + zf
    Ambas matrices tienen determinante +1 (rotación pura, sin espejo).
    """

    def __init__(self, mode, cx, cy, zf):
        self.mode = mode
        self.cx = cx
        self.cy = cy
        self.zf = zf

    def pt(self, xs, ys, zs=0.0):
        if self.mode == "sma_abajo":
            return App.Vector(ys + self.cx, xs + self.cy, -zs + self.zf)
        return App.Vector(-ys + self.cx, -xs + self.cy, -zs + self.zf)

    def matrix(self):
        m = App.Matrix()
        if self.mode == "sma_abajo":
            m.A11, m.A12, m.A13, m.A14 = 0, 1, 0, self.cx
            m.A21, m.A22, m.A23, m.A24 = 1, 0, 0, self.cy
        else:
            m.A11, m.A12, m.A13, m.A14 = 0, -1, 0, self.cx
            m.A21, m.A22, m.A23, m.A24 = -1, 0, 0, self.cy
        m.A31, m.A32, m.A33, m.A34 = 0, 0, -1, self.zf
        return m

    def placement(self):
        return App.Placement(self.matrix())

    def box_s(self, x0, x1, y0, y1, z0, z1):
        """Caja alineada definida en coordenadas placa, devuelta en coordenadas caja."""
        a = self.pt(x0, y0, z0)
        b = self.pt(x1, y1, z1)
        lo = App.Vector(min(a.x, b.x), min(a.y, b.y), min(a.z, b.z))
        hi = App.Vector(max(a.x, b.x), max(a.y, b.y), max(a.z, b.z))
        return Part.makeBox(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, lo)

    # Datos útiles ya transformados
    def pcb_back_z(self):
        return self.zf - PCB_T

    def sma_axis(self):
        """(punto sobre el eje en el borde del PCB, vector dirección hacia afuera)."""
        y_s, z_s = SMA_AXIS_S
        p = self.pt(-PCB_HX, y_s, z_s)
        d = self.pt(-PCB_HX - 1.0, y_s, z_s).sub(p)
        return p, d


_TTGO_CACHE = {}


def load_ttgo_step():
    """Carga el modelo STEP oficial (solo para renders/verificación, nunca para imprimir)."""
    if "shape" not in _TTGO_CACHE:
        s = Part.Shape()
        s.read(TTGO_STEP)
        _TTGO_CACHE["shape"] = s
    return _TTGO_CACHE["shape"]


def ttgo_ref_parts(frame, with_antenna=True):
    """Devuelve dict de sólidos de referencia transformados (pcb, sma, oled, antena)."""
    s = load_ttgo_step()
    m = frame.matrix()
    solids = s.Solids
    out = {}
    board = Part.makeCompound([solids[0], solids[5]]).transformGeometry(m)
    out["pcb"] = board
    out["sma"] = solids[1].transformGeometry(m)
    out["oled"] = Part.makeCompound([solids[2], solids[3]]).transformGeometry(m)
    if with_antenna:
        out["antena"] = solids[4].transformGeometry(m)
    return out


# ------------------------------------------------------------------------------
# Primitivas
# ------------------------------------------------------------------------------
def rrect_face(length, width, radius, z=0.0, cx=0.0, cy=0.0):
    hx = length / 2.0
    hy = width / 2.0
    r = max(0.2, min(radius, hx - 0.05, hy - 0.05))
    k = r * (1.0 - math.sqrt(2.0) / 2.0)
    V = lambda x, y: App.Vector(cx + x, cy + y, z)
    p = [V(-hx + r, -hy), V(hx - r, -hy), V(hx, -hy + r), V(hx, hy - r),
         V(hx - r, hy), V(-hx + r, hy), V(-hx, hy - r), V(-hx, -hy + r)]
    a = [V(hx - k, -hy + k), V(hx - k, hy - k), V(-hx + k, hy - k), V(-hx + k, -hy + k)]
    edges = [
        Part.LineSegment(p[0], p[1]).toShape(), Part.Arc(p[1], a[0], p[2]).toShape(),
        Part.LineSegment(p[2], p[3]).toShape(), Part.Arc(p[3], a[1], p[4]).toShape(),
        Part.LineSegment(p[4], p[5]).toShape(), Part.Arc(p[5], a[2], p[6]).toShape(),
        Part.LineSegment(p[6], p[7]).toShape(), Part.Arc(p[7], a[3], p[0]).toShape(),
    ]
    return Part.Face(Part.Wire(edges))


def rbox(length, width, height, radius, z0=0.0, cx=0.0, cy=0.0):
    return rrect_face(length, width, radius, z0, cx, cy).extrude(App.Vector(0, 0, height))


def rring(length, width, radius, band, height, z0=0.0):
    """Anillo rectangular redondeado; length/width/radius describen la línea media."""
    outer = rbox(length + band, width + band, height, radius + band / 2.0, z0)
    inner = rbox(length - band, width - band, height + 2.0, max(0.3, radius - band / 2.0), z0 - 1.0)
    return outer.cut(inner)


def cbox(cx, cy, z0, lx, ly, lz):
    return Part.makeBox(lx, ly, lz, App.Vector(cx - lx / 2.0, cy - ly / 2.0, z0))


def cyl(p, d, r, h):
    return Part.makeCylinder(r, h, p, d)


def cyl_z(cx, cy, z0, r, h):
    return Part.makeCylinder(r, h, App.Vector(cx, cy, z0), App.Vector(0, 0, 1))


def cone_z(cx, cy, z0, r0, r1, h):
    return Part.makeCone(r0, r1, h, App.Vector(cx, cy, z0), App.Vector(0, 0, 1))


def cyl_y(cx, y0, cz, r, h):
    return Part.makeCylinder(r, h, App.Vector(cx, y0, cz), App.Vector(0, 1, 0))


def cyl_x(x0, cy, cz, r, h):
    return Part.makeCylinder(r, h, App.Vector(x0, cy, cz), App.Vector(1, 0, 0))


def prism_yz(points_yz, x0, thickness):
    """Prisma extruido en X a partir de un polígono en el plano YZ."""
    pts = [App.Vector(x0, y, z) for (y, z) in points_yz]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(thickness, 0, 0))


def prism_xz(points_xz, y0, thickness):
    pts = [App.Vector(x, y0, z) for (x, z) in points_xz]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, thickness, 0))


def fuse_all(base, shapes):
    shapes = [s for s in shapes if s is not None]
    if not shapes:
        return base
    return base.multiFuse(shapes)


def cut_all(base, shapes):
    shapes = [s for s in shapes if s is not None]
    if not shapes:
        return base
    return base.cut(Part.makeCompound(shapes))


def standoff(cx, cy, z0, z_top, r_top, r_base, pilot_r=0.0, pilot_depth=0.0):
    """Poste cónico (más ancho en la base para rigidez) con agujero piloto opcional."""
    h = z_top - z0
    post = cone_z(cx, cy, z0, r_base, r_top, h)
    if pilot_r > 0.0:
        post = post.cut(cyl_z(cx, cy, z_top - pilot_depth, pilot_r, pilot_depth + 0.5))
    return post


def m3_counterbore_down(cx, cy, z_face, depth, head_r, clear_r, layer=0.2):
    """Alojamiento de cabeza que se imprime con su boca contra la cama. Sin apoyo, el
    anillo del fondo quedaría en el aire; dos escalones de una capa (franja y cuadrado)
    lo convierten en puentes rectos. z_face = cara exterior; el hueco crece hacia -Z."""
    big = cyl_z(cx, cy, z_face - depth, head_r, depth + 1.0)
    strip = cyl_z(cx, cy, z_face - depth - layer, head_r, layer + 0.01).common(
        cbox(cx, cy, z_face - depth - layer, 2 * clear_r, 4 * head_r, layer + 0.01))
    square = cbox(cx, cy, z_face - depth - 2 * layer, 2 * clear_r, 2 * clear_r, layer + 0.01)
    return big.fuse([strip, square])


def rring_offsets(length, width, radius, prof0, prof1, z0, z1):
    """Anillo de pared inclinada: prof = (desfase interior, desfase exterior) respecto a la
    línea media length x width, en la base (z0) y en la punta (z1)."""
    def loft(o0, o1):
        w = [Part.Wire(rrect_face(length + 2 * o, width + 2 * o, radius + o, z).OuterWire.Edges)
             for o, z in ((o0, z0), (o1, z1))]
        return Part.makeLoft(w, True, True)
    return loft(prof0[1], prof1[1]).cut(loft(prof0[0], prof1[0]))


def zip_tie_bridge(cx, cy, z0, tunnel_axis="x", arch=5.0, slot_w=4.0, slot_h=1.8, wall=1.6):
    """Puente (arco) para amarre plástico de hasta 3.6 mm de ancho.
    tunnel_axis: dirección por la que pasa el amarre (perpendicular al cable)."""
    h = slot_h + wall
    across = slot_w + 2 * wall
    if tunnel_axis == "x":
        body = cbox(cx, cy, z0, arch, across, h)
        tunnel = cbox(cx, cy, z0 - 0.1, arch + 1.0, slot_w, slot_h + 0.1)
    else:
        body = cbox(cx, cy, z0, across, arch, h)
        tunnel = cbox(cx, cy, z0 - 0.1, slot_w, arch + 1.0, slot_h + 0.1)
    return body.cut(tunnel)


def arrow(p, d, length, r=1.2, color=None):
    """Flecha 3D (para renders estilo manual): vástago + punta cónica."""
    d = App.Vector(d)
    d.normalize()
    head = min(length * 0.35, 7.0)
    shaft = Part.makeCylinder(r, length - head, p, d)
    tip = Part.makeCone(r * 2.6, 0.0, head, p.add(d.multiply(length - head)), d)
    return shaft.fuse(tip)


def teardrop_y(cx, y0, cz, r, h, cap=0.6):
    """Agujero horizontal (eje Y) imprimible sin soporte: círculo + techo a 45°
    truncado a r + cap sobre el centro (así no se sale del sello del prensaestopas)."""
    k = r / math.sqrt(2.0)
    apex = r * math.sqrt(2.0)
    top = min(apex, r + cap)
    # polígono del techo en XZ, recortado a 'top'
    dx_top = max(0.0, apex - top)          # a 45°: ancho = distancia al ápice
    pts = [(cx - k, cz + k), (cx + k, cz + k), (cx + dx_top, cz + top), (cx - dx_top, cz + top)]
    if dx_top < 1e-6:
        pts = [(cx - k, cz + k), (cx + k, cz + k), (cx, cz + top)]
    roof = prism_xz(pts, y0, h)
    return cyl_y(cx, y0, cz, r, h).fuse(roof)
