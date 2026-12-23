"""Pasa las formas BREP de hardware-cad/build/ a mallas JSON para dibujar.py (ver README de docs-typst).

Se ejecuta dentro de freecadcmd (lo llama iso/generar.sh). No modifica hardware-cad/.
Cada malla sale en las coordenadas de ensamble del CAD:
  v  vértices en milésimas de mm, soldados entre caras vecinas
  t  triángulos (tres índices), con la normal hacia afuera
  f  número de cara BREP de cada triángulo (los bordes dentro de una cara curva no se dibujan)
  g  caras que son texto grabado: su fondo se sube a la superficie y se pinta como tinta,
     porque a la escala del papel el surco de 0.5 mm sería una mancha de líneas
"""
import glob
import json
import os
import runpy
import sys

import FreeCAD as App
import Part

sys.dont_write_bytecode = True
RAIZ = os.environ["CIOT_RAIZ"]
SCRIPTS = os.path.join(RAIZ, "hardware-cad", "scripts")
BUILD = os.path.join(RAIZ, "hardware-cad", "build")
SALIDA = os.path.join(RAIZ, "docs-typst", "iso", ".geo")
sys.path.insert(0, SCRIPTS)
import ciot_common as C  # noqa: E402
import sensors as S  # noqa: E402

NODOS = ("emisor", "receptor", "emisor_bateria", "receptor_bateria")
TOL = 0.02          # desviación de la malla, mm
GRABADO_MAX = 0.75  # profundidad máxima de un texto grabado, mm


def grabados(shape):
    """{índice de cara: vector que sube el fondo} y el conjunto de paredes que sobran."""
    caras = shape.Faces
    por_arista = {}
    for i, f in enumerate(caras):
        for e in f.Edges:
            por_arista.setdefault(e.hashCode(), []).append((e, i))

    def vecinas(e):
        return [i for (o, i) in por_arista[e.hashCode()] if o.isSame(e)]

    fondos, sobran, vistas = {}, set(), set()
    for i, f in enumerate(caras):
        if len(f.Wires) < 2 or f.Surface.TypeId != "Part::GeomPlane":
            continue
        n = f.normalAt(0, 0)
        d0 = f.Vertexes[0].Point.dot(n)
        for w in f.Wires:
            if w.isSame(f.OuterWire):
                continue
            comp, cola, ok = set(), [], True
            for e in w.Edges:
                cola += [j for j in vecinas(e) if j != i]
            while cola and ok:
                j = cola.pop()
                if j in comp or j == i:
                    continue
                comp.add(j)
                h = [v.Point.dot(n) - d0 for v in caras[j].Vertexes]
                if min(h) < -GRABADO_MAX or max(h) > 1e-3 or len(comp) > 120:
                    ok = False
                    break
                for e in caras[j].Edges:
                    cola += [q for q in vecinas(e) if q not in comp]
            if not ok or comp & vistas:
                continue
            vistas |= comp
            for j in comp:
                h = [v.Point.dot(n) - d0 for v in caras[j].Vertexes]
                if max(h) < -1e-3 and max(h) - min(h) < 1e-3:
                    fondos[j] = n * (-h[0])
                elif max(h) - min(h) > 1e-3:
                    sobran.add(j)
    # Letras que tocan un borde o un corte: no cierran como agujero de la cara grande
    planos = [(f, f.normalAt(0, 0)) for f in caras if f.Area > 300 and f.Surface.TypeId == "Part::GeomPlane"]
    for i, f in enumerate(caras):
        if i in vistas or f.Area > 40 or f.Surface.TypeId != "Part::GeomPlane":
            continue
        n = f.normalAt(0, 0)
        for grande, m in planos:
            h = (f.Vertexes[0].Point - grande.Vertexes[0].Point).dot(n)
            if n.dot(m) < 0.9999 or not -GRABADO_MAX <= h <= -0.2:
                continue
            lados = {j for e in f.Edges for j in vecinas(e) if j != i}
            alto = [[(v.Point - f.Vertexes[0].Point).dot(n) for v in caras[j].Vertexes] for j in lados]
            if sum(max(a) < 0.75 and min(a) > -1e-3 for a in alto) >= len(lados) - 1:
                fondos[i] = n * (-h)
                sobran |= {j for j, a in zip(lados, alto) if max(a) < 0.75 and min(a) > -1e-3}
                break
    return fondos, sobran


def renglones(shape, fondos):
    """{cara grabada: alto de su renglón en mm}. Un renglón chico se omite entero, no letra por letra."""
    cajas = {i: shape.Faces[i].BoundBox for i in fondos}
    padre = {i: i for i in cajas}

    def raiz(i):
        while padre[i] != i:
            i = padre[i]
        return i

    def lados(b):
        return ((b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax))

    for i, a in cajas.items():
        for j, b in cajas.items():
            hueco = sorted(max(p[0], q[0]) - min(p[1], q[1]) for p, q in zip(lados(a), lados(b)))
            # vecinas en el renglón: se solapan en dos ejes y en el tercero caben espacios entre palabras
            if i < j and (hueco[2] < 1.6 or (hueco[1] < 0.01 and hueco[2] < 9)):
                padre[raiz(i)] = raiz(j)
    alto = {}
    for i, b in cajas.items():          # alto de la letra: en las caras laterales es Z; en las tapas, Y
        h = b.ZLength if b.ZLength > 0.01 else b.YLength
        alto[raiz(i)] = max(alto.get(raiz(i), 0), h)
    return {i: round(alto[raiz(i)], 2) for i in cajas}


def malla(shape):
    shape.tessellate(TOL)
    fondos, sobran = grabados(shape)
    ids, v, t, fc, g = {}, [], [], [], []
    for i, f in enumerate(shape.Faces):
        if i in sobran:
            continue
        pts, tris = f.tessellate(TOL)
        if i in fondos:
            pts = [p + fondos[i] for p in pts]
            g.append(i)
        loc = []
        for p in pts:
            k = (round(p.x * 1000), round(p.y * 1000), round(p.z * 1000))
            if k not in ids:
                ids[k] = len(ids)
                v.extend(k)
            loc.append(ids[k])
        for a, b, c in tris:
            a, b, c = loc[a], loc[b], loc[c]
            if a != b and b != c and a != c:
                t.extend((a, b, c))
                fc.append(i)
    b = shape.BoundBox
    cil = set()          # cilindros (agujeros, vástagos): centro, eje, radio y extremos sobre el eje
    for f in shape.Faces:
        if f.Surface.TypeId == "Part::GeomCylinder":
            c, e, r = f.Surface.Center, f.Surface.Axis, f.Surface.Radius
            if max(abs(e.x), abs(e.y), abs(e.z)) < 0.9999:
                continue
            k = max(range(3), key=lambda q: abs(e[q]))
            bb = f.BoundBox
            lo, hi = ((bb.XMin, bb.XMax), (bb.YMin, bb.YMax), (bb.ZMin, bb.ZMax))[k]
            p = [round(q, 2) for q in c]
            p[k] = 0
            cil.add((k, p[0], p[1], p[2], round(r, 2), round(lo, 2), round(hi, 2)))
    return {"cil": sorted(cil), "v": v, "t": t, "f": fc, "g": g, "alto": renglones(shape, fondos),
            "caja": [round(q, 3) for q in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)]}


def guardar(nombre, shape):
    m = malla(shape)
    ruta = os.path.join(SALIDA, nombre + ".json")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w") as fh:
        json.dump(m, fh, separators=(",", ":"))
    print("%-48s %6d tri  %3d grabadas" % (nombre, len(m["f"]), len(m["g"])))


def tornillo(d, largo, dk, kh):
    """Tornillo de cabeza redonda, punta en z = 0. Sin la ranura: a este tamaño sería una mancha."""
    v = Part.makeCylinder(d / 2.0, largo).fuse(Part.makeCylinder(dk / 2.0, kh, App.Vector(0, 0, largo)))
    return v.removeSplitter()


def gel():
    """Sobre de gel de sílice de 1 g (≈ 30 × 22 × 4 mm)."""
    b = Part.makeBox(30, 22, 4)
    return b.makeFillet(3, [e for e in b.Edges if e.BoundBox.ZLength > 3])


def comerciales():
    pg = {"pg7": "PG7", "pg9": "PG9"}
    out = {k: S.gland_ref(v, 3.0) for k, v in pg.items()}
    out.update({
        "m3x12": tornillo(3, 12, 5.6, 2.4), "m3x10": tornillo(3, 10, 5.6, 2.4),
        "m3x6": tornillo(3, 6, 5.6, 2.4),
        "m2x6": tornillo(2, 6, 3.8, 1.6),
        "gel": gel(),
    })
    f = S.fork_ref()
    out["horquilla"] = Part.makeCompound([f["pcb"], f["pines"]])
    d = S.ds18b20_ref(30.0)
    out["ds18b20_tubo"], out["ds18b20_cable"] = d["tubo"], d["cable"]
    return out


def limpias(nodo):
    """Versión de dibujo de las piezas compradas: mismas cotas y posición que la referencia del CAD,
    sin el detalle que en el papel sería una mancha (el STEP de la placa tiene 786 caras)."""
    m = runpy.run_path(os.path.join(SCRIPTS, "build_%s.py" % nodo), run_name="dibujo")
    if "FRAME" not in m or nodo == "receptor_bateria":
        return {}
    F = m["FRAME"]
    hx, hy = C.PCB_HX, C.PCB_HY
    q = F.box_s
    pcb = q(-hx, hx, -hy, hy, 0, 1)
    pcb = pcb.makeFillet(1.5, [e for e in pcb.Edges if abs(e.BoundBox.ZLength - 1) < 1e-6])
    y0, y1 = -4.68 - 1.27, 25.8 + 1.27
    pcb = pcb.fuse([
        q(-12.4, -10.2, y0, y1, -0.15, 0), q(10.5, 12.7, y0, y1, -0.15, 0),              # filas de pines
        q(*C.USB_S[:4], -2.6, 0), q(*C.TF_S[:4], -1.8, 0),                               # micro-USB y microSD
        q(-6.1, 8.9, -3.6, 9.4, 1, 3.5), q(-6.5, 7.8, 26.3, 32.1, 1, 5.7),               # LoRa y JST, detrás
        q(10.3, 13.8, -26.0, -17.6, 1, 4.9), q(13.8, 15.6, -23.4, -20.4, 2.0, 3.8),      # interruptor
        q(10.8, 13.1, -12.6, -8.0, 1, 3.0), q(13.1, 14.2, -11.4, -9.2, 1.4, 2.6)])       # RST
    pcb = pcb.cut([Part.makeCylinder(C.TTGO_HOLE_D / 2, 4, F.pt(x, y, 2.5)) for x, y in C.TTGO_HOLES_S]).removeSplitter()
    ax, ay = C.OLED_ACTIVE_C_S
    oled = q(-9.2, 9.6, -11.3, 22.2, -2.5, 0).fuse(q(*C.OLED_GLASS_S, -3.7, -2.5)).cut(
        q(ax - 5.45, ax + 5.45, ay - 10.85, ay + 10.85, -3.8, -3.6))
    ys, zs = C.SMA_AXIS_S
    p = F.pt(-hx, ys, zs)
    d = (F.pt(-hx - 1, ys, zs) - p)
    sma = q(-13.4, -7.2, ys - 3.2, ys + 3.2, 1, zs + 3.2).fuse(Part.makeCylinder(3.1, 6.4, p, d))
    out = {"ttgo_pcb": pcb, "ttgo_oled": oled, "ttgo_sma": sma.removeSplitter()}
    if nodo == "receptor":
        return out
    out["ttgo_cabezal"] = Part.makeCompound([q(x - 1.27, x + 1.27, y0, y1, 1, 3.5) for x in (-11.3, 11.6)])
    cx, cy = m["PERF_C"]
    z = m["PLATE_Z0"] + m["PLATE_T"] + m["MODULE_STANDOFF_H"] + S.PERF_T
    bl = []
    for h, n in (("I2", 4), ("I11", 2), ("I16", 3)):
        x, y = S.perf_xy(cx, cy, h)
        b = Part.makeBox(n * 5.08, 7.6, 10.0, App.Vector(x - 2.54, y - 3.8, z))
        b = b.cut([Part.makeBox(3.4, 2.5, 4.4, App.Vector(x + 5.08 * i - 1.7, y - 3.8, z + 1.4)) for i in range(n)]
                  + [Part.makeCylinder(1.75, 1.0, App.Vector(x + 5.08 * i, y + 0.6, z + 9.0)) for i in range(n)])
        bl.append(b)
    out["perf_borneras"] = Part.makeCompound(bl)
    ti = []
    for hs in (("A24", "G24"), ("C19", "C21")):
        (xa, ya), (xb, yb) = [S.perf_xy(cx, cy, h) for h in hs]
        x0, x1, yy0, yy1 = min(xa, xb) - 1.27, max(xa, xb) + 1.27, min(ya, yb) - 1.27, max(ya, yb) + 1.27
        n = int(round(max(x1 - x0, yy1 - yy0) / 2.54))
        pins = [Part.makeBox(0.9, 0.9, 6.0, App.Vector(xa + (xb - xa) * i / (n - 1) - 0.45, ya + (yb - ya) * i / (n - 1) - 0.45, z + 2.5)) for i in range(n)]
        ti.append(Part.makeBox(x1 - x0, yy1 - yy0, 2.5, App.Vector(x0, yy0, z)).fuse(pins))
    out["perf_header"] = Part.makeCompound(ti)
    return out


def main():
    solo = os.environ.get("CIOT_NODOS")
    for nodo in (solo.split(",") if solo else NODOS):
        limpia = limpias(nodo)
        for ruta in sorted(glob.glob(os.path.join(BUILD, nodo, "*.brep"))):
            nombre = os.path.splitext(os.path.basename(ruta))[0]
            destino = os.path.join(SALIDA, nodo, nombre + ".json")
            hecho = os.path.getmtime(destino) if os.path.exists(destino) else 0
            if hecho > max(os.path.getmtime(ruta), os.path.getmtime(os.path.join(RAIZ, "docs-typst", "iso", "extraer.py")) if nombre[4:] in limpia else 0) and not os.environ.get("CIOT_TODO"):
                continue
            s = limpia.get(nombre[4:])
            if s is None:
                s = Part.Shape()
                s.read(ruta)
            guardar(nodo + "/" + nombre, s)
    for k, s in comerciales().items():
        guardar("comercial/" + k, s)
    open(os.path.join(SALIDA, "listo"), "w").close()    # freecadcmd sale con 0 aunque el script falle


main()
