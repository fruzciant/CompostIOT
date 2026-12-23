"""Comprueba las figuras de assets/iso contra la geometría, con código aparte del que dibuja.

  uv run --no-project --with shapely --with numpy --with fonttools python comprobar.py [texto ...]
  ... comprobar.py --autoprueba     planta un error de cada tipo y exige que se detecte

Por figura: todo dentro del viewBox; un solo grosor de trazo; rótulos sin tocarse, sin tocar el
dibujo ni las líneas de otros; cada ancla sobre un punto visible de la pieza que nombra; silueta
del SVG igual a la proyección de las mallas BREP; nada en espejo. Además: mallas al día.
"""
import copy
import json
import multiprocessing
import os
import re
import sys
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from shapely import box, contains_xy, polygons, union_all
from shapely.geometry import LineString, Point, Polygon
from shapely.validation import make_valid

AQUI = Path(__file__).resolve().parent
SVG = Path(os.environ.get("CIOT_SALIDA", AQUI.parent / "assets" / "iso"))
GEO = AQUI / ".geo"
BUILD = AQUI.parents[1] / "hardware-cad" / "build"
COS30 = np.cos(np.pi / 6)
VISTAS = {"mesa": np.array([[1, 0, 0], [0, -1, 0], [0, 0, 1.0]]),
          "campo": np.array([[1, 0, 0], [0, 0, 1], [0, 1.0, 0]])}
NUM = r"-?\d+(?:\.\d+)?"
_mallas, _fuentes = {}, {}


def malla(g):
    if isinstance(g, dict):
        return np.array(g["v"]).reshape(-1, 3), np.array(g["t"]).reshape(-1, 3)
    if g not in _mallas:
        m = json.loads((GEO / f"{g}.json").read_text())
        _mallas[g] = (np.array(m["v"]).reshape(-1, 3) / 1000, np.array(m["t"]).reshape(-1, 3))
    return _mallas[g]


def ancho(texto, archivo, cuerpo):
    if archivo not in _fuentes:
        f = TTFont(AQUI.parent / "fonts" / archivo)
        _fuentes[archivo] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    cmap, hmtx, em = _fuentes[archivo]
    return sum(hmtx[cmap[ord(c)]][0] for c in texto) / em * cuerpo


def proyectar(f):
    """Triángulos de cada pieza en pantalla: (n, 3, 3) con x, y, profundidad; y su normal·vista."""
    out = []
    for p in f["piezas"]:
        M = np.array(p["M"]).reshape(3, 4)
        ts, ns, cs = [], [], []
        for g in p["geo"]:
            v, t = malla(g)
            a = v @ M[:, :3].T + M[:, 3]
            tri = a[t]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])    # hacia afuera, mano derecha
            V = VISTAS[f["vista"]]
            w = tri @ V.T
            s = f["escala"]
            xy = np.stack([f["origen"][0] + (w[..., 0] - w[..., 1]) * COS30 * s,
                           f["origen"][1] + ((w[..., 0] + w[..., 1]) / 2 - w[..., 2]) * s, w.sum(-1)], -1)
            ts.append(xy)
            q = n @ V.T
            ns.append(q.sum(1))
            q = q / np.maximum(np.linalg.norm(q, axis=1), 1e-12)[:, None]
            z = (q[:, 2] >= q[:, 0] - 0.02) & (q[:, 2] >= q[:, 1] - 0.02)
            cs.append(np.where(z, "arriba", np.where(q[:, 1] >= q[:, 0], "izquierda", "derecha")))
        t, n, c = np.concatenate(ts), np.concatenate(ns), np.concatenate(cs)
        t, n, c = t[n > 1e-6], n[n > 1e-6], c[n > 1e-6]              # solo lo que mira al lector
        lo, hi = t[..., :2].min(1), t[..., :2].max(1)
        out.append((t, n, (lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]), c))
    return out


def volumen(p):
    """Volumen con signo de la pieza ya movida: negativo si el movimiento la reflejó."""
    M = np.array(p["M"]).reshape(3, 4)
    tot = 0
    for g in p["geo"]:
        v, t = malla(g)
        a = (v - v.mean(0)) @ M[:, :3].T
        tot += np.einsum("ij,ij->i", a[t[:, 0]], np.cross(a[t[:, 1]], a[t[:, 2]])).sum() / 6
    return tot


def al_frente(f, proy, x, y):
    """(pieza, cara) que tapa a las demás en el punto (x, y) de la pantalla."""
    mejor, res = -1e9, (None, None)
    for p, (t, n, caja, cara) in zip(f["piezas"], proy):
        i = np.flatnonzero((caja[0] <= x) & (caja[2] >= x) & (caja[1] <= y) & (caja[3] >= y))
        if not len(i):
            continue
        a, b, c = t[i, 0], t[i, 1], t[i, 2]
        det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
        det = np.where(np.abs(det) < 1e-9, np.nan, det)
        u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / det
        v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / det
        d = np.where((u >= 0) & (v >= 0) & (u + v <= 1), a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]), -1e9)
        k = d.argmax()
        if d[k] > mejor:
            mejor, res = d[k], (p["id"], cara[i[k]])
    return res


def trazos(d):
    for t in re.split(r"(?=M)", d):
        q = [float(x) for x in re.findall(NUM, t)]
        if q:
            yield np.array(q).reshape(-1, 2), t.rstrip().endswith("Z")


def comprobar(svg, f):
    malo = []
    W, H = map(float, re.search(rf'viewBox="0 0 ({NUM}) ({NUM})"', svg).groups())
    grosores = set(re.findall(r"stroke-width\s*[:=]\s*\"?([\d.]+)", svg))
    if len(grosores) != 1:
        malo.append(f"hay {len(grosores)} grosores de trazo: {sorted(grosores)}")
    if "transform" in svg or "vector-effect" in svg:
        malo.append("hay grupos transformados: el grosor ya no es único")

    # --- elementos ---------------------------------------------------------------------------
    lineas = []
    for cls, d in re.findall(r'<path class="([\w-]+)" d="([^"]*)"', svg):
        for pts, _ in trazos(d):
            lineas.append((cls, pts))
    todo = np.concatenate([p for _, p in lineas])
    m = float(max(grosores)) / 2
    if todo.min() < m - 0.05 or todo[:, 0].max() > W - m + 0.05 or todo[:, 1].max() > H - m + 0.05:
        malo.append(f"hay trazos fuera del viewBox ({todo.min(0)} a {todo.max(0)} en {W}×{H})")
    cajas = []
    for cls, x, y, lado, txt in re.findall(rf'<text class="([\w-]+)" x="({NUM})" y="({NUM})" text-anchor="(\w+)">([^<]*)<', svg):
        txt = txt.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
        cu = 7.2 if cls == "valor" else 8.5
        w = ancho(txt, "IBMPlexMono-Regular.ttf" if cls == "valor" else "Inter-SemiBold.ttf", cu)
        x, y = float(x), float(y)
        b = box(x - (w if lado == "end" else 0), y - 0.75 * cu, x + (0 if lado == "end" else w), y + 0.2 * cu)
        cajas.append((txt, b))
        if b.bounds[0] < 0 or b.bounds[1] < 0 or b.bounds[2] > W or b.bounds[3] > H:
            malo.append(f"el texto «{txt}» se sale del viewBox")
    for i, (t1, b1) in enumerate(cajas):
        for t2, b2 in cajas[i + 1:]:
            if b1.intersects(b2):
                malo.append(f"los textos «{t1}» y «{t2}» se tocan")

    # --- silueta: relleno del SVG contra la proyección de las mallas ----------------------------
    proy = proyectar(f)
    tris = np.concatenate([q[0] for q in proy])[..., :2]
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    tris = tris[np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) > 1e-7]
    real = union_all(polygons(tris), grid_size=1e-3)
    # Los rellenos van anidados: el primero abarca la figura entera y cada uno pinta sobre el anterior
    capas = []
    for cls, d in re.findall(r'<path class="((?:arriba|izquierda|derecha|grabado)(?:-n)?)" d="([^"]*)"', svg):
        forma = Polygon()
        for p, _ in sorted(trazos(d), key=lambda q: -Polygon(q[0]).area):
            forma = forma.symmetric_difference(make_valid(Polygon(p)))
        capas.append((cls, forma))
    dibujo = capas[0][1]
    TOL = 0.45
    falta = real.difference(dibujo.buffer(TOL)).area
    sobra = dibujo.difference(real.buffer(TOL)).area
    if falta > 1.5 or sobra > 1.5:
        malo.append(f"la silueta no coincide con el BREP (falta {falta:.1f} pt², sobra {sobra:.1f} pt²)")

    # --- rótulos ------------------------------------------------------------------------------
    for t, b in cajas:
        if b.intersects(real):
            malo.append(f"el texto «{t}» pisa el dibujo")
        for cls, p in lineas:
            if cls.startswith("linea") and len(p) == 2 and LineString(p).intersects(b):
                malo.append(f"una línea atraviesa el texto «{t}»")
                break
    circulos = [tuple(map(float, c)) for c in re.findall(rf'<circle class="ancla[\w-]*" cx="({NUM})" cy="({NUM})"', svg)]
    if len(circulos) != len(f["etiquetas"]):
        malo.append(f"{len(circulos)} anclas para {len(f['etiquetas'])} rótulos")
    for e, (x, y) in zip(f["etiquetas"], circulos):
        quien, _ = al_frente(f, proy, x, y)
        if quien != e["a"]:
            malo.append(f"«{e['nombre']}» debe señalar {e['a']} y su ancla cae en {quien}")

    # --- oclusión: en puntos al azar, el color del SVG es el de la pieza y la cara que quedan delante ---
    azar = np.random.default_rng(7)
    x0, y0, x1, y1 = real.bounds
    mal = vistos = 0
    for x, y in azar.uniform((x0, y0), (x1, y1), (260, 2)):
        r = {al_frente(f, proy, x + dx, y + dy) for dx, dy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))}
        if len(r) != 1:
            continue                                                # junto a un borde: no decide
        quien, cara = r.pop()
        if quien is None:
            continue
        vistos += 1
        pinta = [c for c, forma in capas if contains_xy(forma, x, y)]
        espera = cara + ("-n" if next(p for p in f["piezas"] if p["id"] == quien)["nuevo"] else "")
        mal += not pinta or not (pinta[-1] == espera or pinta[-1].startswith("grabado") or (quien == "TTGO" and pinta[-1].startswith("derecha")))
    if mal > 0.02 * vistos:
        malo.append(f"oclusión: {mal} de {vistos} puntos no muestran la pieza o la cara que está delante")

    # --- espejo: un triángulo que mira al lector debe verse en sentido antihorario ------------------
    for p, (t, *_) in zip(f["piezas"], proy):
        area = (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])
        if area.sum() > 0 or volumen(p) < 0:                        # y de pantalla crece hacia abajo
            malo.append(f"{p['id']} sale en espejo")
    return malo


def mallas_al_dia():
    malo = []
    for nodo in ("emisor", "receptor", "emisor_bateria", "receptor_bateria"):
        for b in (BUILD / nodo).glob("*.brep"):
            g = GEO / nodo / f"{b.stem}.json"
            if not g.exists() or g.stat().st_mtime < b.stat().st_mtime:
                malo.append(f"{nodo}/{b.stem}: la malla es más vieja que el BREP; ejecuta iso/generar.sh")
        rep = json.loads((BUILD / nodo / "report.json").read_text())
        for n, d in rep["parts"].items():
            c = json.loads((GEO / nodo / f"{n}.json").read_text())["caja"]
            if max(abs(a - b) for a, b in zip(c, d["bbox"])) > 0.02:
                malo.append(f"{nodo}/{n}: la malla no mide lo que dice report.json")
    return malo


def autoprueba():
    ruta = next(GEO.glob("fichas/paso_e9_tapa.json"))
    f = json.loads(ruta.read_text())
    svg = (SVG / f"{ruta.stem}.svg").read_text()
    assert not comprobar(svg, f), "la figura de base ya trae errores"
    otra = next(p["id"] for p in f["piezas"] if p["id"] != f["etiquetas"][0]["a"])

    def ficha(cambio):
        g = copy.deepcopy(f)
        cambio(g)
        return svg, g

    def mover_pieza(g):
        g["piezas"][0]["M"][3] += 3

    x = re.search(rf'<text class="nombre[\w-]*" x="({NUM})" y="({NUM})"', svg)
    casos = {
        "trazo de otro grosor": (svg.replace('class="linea-n"', 'style="stroke-width:1.2" class="linea-n"', 1), f),
        "punto fuera del viewBox": (svg.replace('class="linea" d="', 'class="linea" d="M-9 5L20 5', 1), f),
        "texto fuera del viewBox": (svg.replace(x.group(0), x.group(0).replace(f'x="{x.group(1)}"', 'x="-20"')), f),
        "texto sobre el dibujo": (svg.replace(x.group(0), x.group(0).replace(f'y="{x.group(2)}"', f'y="{f["alto"] / 2}"')), f),
        "rótulo que nombra otra pieza": ficha(lambda g: g["etiquetas"][0].update(a=otra)),
        "pieza corrida 3 mm respecto al BREP": ficha(mover_pieza),
        "pieza mal ocluida (acento en la que no es)": ficha(lambda g: g["piezas"][-5].update(nuevo=False)),
        "pieza en espejo": ficha(lambda g: g["piezas"][0].update(M=[-q if i < 4 else q for i, q in enumerate(g["piezas"][0]["M"])])),
    }
    bien = True
    for nombre, (s, g) in casos.items():
        r = comprobar(s, g)
        print(f"{'DETECTADO ' if r else 'NO DETECTADO'} {nombre}: {r[0] if r else '-'}")
        bien &= bool(r)
    return bien


def revisar(ruta):
    return comprobar((SVG / f"{ruta.stem}.svg").read_text(), json.loads(ruta.read_text()))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--autoprueba"]:
        sys.exit(0 if autoprueba() else 1)
    malas = [] if args or "CIOT_SALIDA" in os.environ else mallas_al_dia()
    for q in malas:
        print("FALLA ", q)
    rutas = [q for q in sorted(GEO.glob("fichas/*.json"))
             if (not args or any(a in q.stem for a in args)) and (SVG / f"{q.stem}.svg").exists()]
    with multiprocessing.Pool() as grupo:
        for ruta, r in zip(rutas, grupo.imap(revisar, rutas)):
            for q in r:
                malas.append(q)
                print(f"FALLA  {ruta.stem}: {q}")
    print(f"{len(rutas)} figuras comprobadas, {len(malas)} fallas")
    sys.exit(1 if malas else 0)
