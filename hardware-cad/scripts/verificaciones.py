"""
CompostIOT — verificaciones de montaje y fabricación (las llama check_build.py).

No basta con que las piezas no se crucen en su posición final: hay que poder llevarlas
hasta ahí. Aquí están la secuencia de montaje de cada nodo (única fuente: también se
escribe en build/montaje.json para los dibujos) y las pruebas que dependen de ella:

  trayectorias   cada pieza recorre sus movimientos sin tocar lo ya instalado
  referencias    Dupont, cables con curvatura, contratuercas y módulos entre sí
  tornillos      rosca útil, holgura bajo la punta y material restante, medidos en la pieza
  destornillador vástago y mango sobre cada tornillo, con lo ya instalado puesto
  contratuercas  giro completo de cada tuerca y cada brida junto a sus vecinas
  voladizos      puentes y caras colgantes en la orientación de impresión
  cerradura      ranuras de pared del receptor
  empaque        fuerza de cierre y pandeo de la tapa (ESTIMADO, no medido)
  soporte        vuelco del receptor en R3 / R5 (ESTIMADO)

Todas las longitudes en mm. `mod` es el espacio de nombres de build_<nodo>.py, así que las
mismas pruebas corren sobre una geometría anterior (CIOT_GEOM, ver check_build.py).
"""

import math

import FreeCAD as App
import Part

V = App.Vector
TOL = 0.01          # mm3; el mismo umbral de las interferencias en posición final
PASO = 1.0          # mm entre muestras de una trayectoria
PASO_ANG = 1.0      # grados entre muestras

# --- Cableado de la TTGO (cotas estándar de 2.54 mm) --------------------------------
HDR_ROWS = {"izq": -11.3, "der": 11.6}     # x_s de cada tira (la izq. es la del SMA)
HDR_Y0 = 25.8                              # y_s del primer pin
HDR_N = 13
HDR_PLASTIC = 2.5
HDR_PIN = 6.0                              # pin libre bajo el plástico
HDR_SOLDER = 1.8                           # soldadura y punta por la cara del OLED
DUPONT_L = 14.0
DUPONT_W = 2.54
WIRE_R = 0.7
WIRE_BEND = 5.0
# (tira, índice): 36, 39, IO12, IO4 | GND, 3.3V, GND, 5V. Solo se conecta un GND; se reservan los dos.
PINS_EMISOR = [("izq", 0), ("izq", 1), ("izq", 6), ("izq", 11), ("der", 9), ("der", 10), ("der", 11), ("der", 12)]

# --- Tornillos ISO 7045: cabeza Ø, alto; destornillador: radio del vástago -----------
SCREWS = {"M3": dict(d=3.0, dk=5.6, k=2.4, drv=3.0), "M2": dict(d=2.0, dk=3.8, k=1.6, drv=2.0)}
DRV_SHAFT, DRV_LEN, DRV_HANDLE_R = 60.0, 120.0, 12.0

# Tornillos de los que no depende la sujeción: su choque se publica en "avisos", no en "fallas".
# lm393: la posición del agujero y del potenciómetro del YL-38 cambia con el fabricante [MEDIR];
# con las cotas supuestas la cabeza M3 no cabe. El módulo queda sujeto por el amarre.
OPCIONALES = {"lm393"}
TTGO_INCLINA = 15.0           # grados con que entra la TTGO al emisor
BRIDGE_MAX = 12.0            # puente recto admisible con ventilador de capa
E_TPU, E_PETG = 26.0, 1900.0  # MPa, piezas impresas (valores típicos, SUPUESTOS)


# ==============================================================================
# Utilidades
# ==============================================================================
def vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return abs(a.common(b).Volume)


def cil(p, d, r, h):
    return Part.makeCylinder(r, h, p, d)


def tubo(p, d, r, tramos):
    """Cable: tramos ("recto", L) o ("curva", R, dir): giro de 90° hacia dir."""
    p, d = V(p), V(d).normalize()
    out = []
    for t in tramos:
        if t[0] == "recto":
            out.append(cil(p, d, r, t[1]))
            p = p.add(V(d).multiply(t[1]))
        else:
            R, e = t[1], V(t[2]).normalize()
            c = p.add(V(e).multiply(R))
            eje = d.cross(e)
            cara = Part.Face(Part.Wire(Part.makeCircle(r, p, d)))
            out.append(cara.revolve(c, eje, 90))
            p = c.add(V(d).multiply(R))
            d = e
    s = out[0]
    return s.fuse(out[1:]) if len(out) > 1 else s


def cdm(s):
    """(centro de masa, volumen) también para compuestos."""
    v = sum(q.Volume for q in s.Solids)
    c = V(0, 0, 0)
    for q in s.Solids:
        c = c.add(V(q.CenterOfMass).multiply(q.Volume / v))
    return c, v


def tras(*v):
    return {"traslacion": [float(x) for x in v]}


def giro(eje, angulo, centro, tr=None):
    m = {"giro": {"eje": list(eje), "angulo": float(angulo), "centro": [float(x) for x in centro]}}
    if tr:
        m["traslacion"] = [float(x) for x in tr]
    return m


def invertir(retiro):
    """Convierte una secuencia de retiro (desde la posición final) en la de montaje."""
    out = []
    for m in reversed(retiro):
        n = {}
        d = m.get("traslacion", [0.0, 0.0, 0.0])
        if "giro" in m:
            g = m["giro"]
            n["giro"] = {"eje": g["eje"], "angulo": -g["angulo"],
                         "centro": [round(a + b, 4) for a, b in zip(g["centro"], d)]}
        if any(d):
            n["traslacion"] = [-x for x in d]
        out.append(n)
    return out


def _pl(m, t=1.0):
    """Movimiento parcial t (0..1) como Placement: giro sobre su centro y luego traslación."""
    p = App.Placement()
    if "giro" in m:
        g = m["giro"]
        p = App.Placement(V(0, 0, 0), App.Rotation(V(*g["eje"]), g["angulo"] * t), V(*g["centro"]))
    if "traslacion" in m:
        p = App.Placement(V(*[x * t for x in m["traslacion"]]), App.Rotation()).multiply(p)
    return p


def pose_inicial(movs):
    p = App.Placement()
    for m in movs:
        p = _pl(m).multiply(p)
    return p.inverse()


def muestras(movs):
    """(índice de movimiento, t, Placement respecto a la posición final)."""
    base = pose_inicial(movs)
    yield 0, 0.0, base
    for i, m in enumerate(movs):
        L = V(*m.get("traslacion", [0, 0, 0])).Length
        a = abs(m["giro"]["angulo"]) if "giro" in m else 0.0
        n = max(1, int(math.ceil(max(L / PASO, a / PASO_ANG))))
        for k in range(1, n + 1):
            yield i, k / n, _pl(m, k / n).multiply(base)
        base = _pl(m).multiply(base)


def recorrer(mueve, fijos, movs, corta=False):
    """Peor choque (mm3) a lo largo de la trayectoria y dónde ocurre."""
    peor, donde, n = 0.0, None, 0
    for i, t, p in muestras(movs):
        n += 1
        for nm, s in mueve.items():
            q = s.copy()
            q.Placement = p.multiply(s.Placement)
            for nf, f in fijos.items():
                v = vol(q, f)
                if v > peor:
                    peor, donde = v, [nm, nf, i, round(t, 2)]
        if corta and peor > TOL:
            break
    return {"choque_max_mm3": round(peor, 2), "donde": donde if peor > TOL else None, "muestras": n}


# ==============================================================================
# Referencias que antes no se modelaban
# ==============================================================================
def refs_ttgo_cabezal(mod):
    F = mod["FRAME"]
    ph = HDR_N - 1
    tiras, dup, cab = [], [], []
    for x in HDR_ROWS.values():
        y0, y1 = HDR_Y0 - ph * 2.54 - 1.27, HDR_Y0 + 1.27
        tiras.append(F.box_s(x - 1.27, x + 1.27, y0, y1, 1.0, 1.0 + HDR_PLASTIC))
        for i in range(HDR_N):
            y = HDR_Y0 - i * 2.54
            tiras.append(F.box_s(x - 0.32, x + 0.32, y - 0.32, y + 0.32, 1.0 + HDR_PLASTIC, 1.0 + HDR_PLASTIC + HDR_PIN))
            tiras.append(F.box_s(x - 0.9, x + 0.9, y - 0.9, y + 0.9, -HDR_SOLDER, 0.0))
    h = DUPONT_W / 2.0 - 0.005
    for fila, i in PINS_EMISOR:
        x, y = HDR_ROWS[fila], HDR_Y0 - i * 2.54
        z0 = 1.0 + HDR_PLASTIC
        dup.append(F.box_s(x - h, x + h, y - h, y + h, z0, z0 + DUPONT_L))
        p = F.pt(x, y, z0 + DUPONT_L)
        cab.append(tubo(p, V(0, 0, -1), WIRE_R, [("recto", 1.0), ("curva", WIRE_BEND, V(0, 1, 0))]))
    return {"ttgo_cabezal": Part.makeCompound(tiras), "ttgo_dupont": Part.makeCompound(dup),
            "ttgo_cables_dupont": Part.makeCompound(cab)}


def refs_cables_emisor(mod):
    """Cables desde el prensaestopas hacia adentro. H es el único que cruza bajo la TTGO."""
    y0 = -mod["W"] / 2.0 + 8.02      # donde termina la rosca del prensaestopas (adentro el cable la llena)
    up, Y = V(0, 0, 1), V(0, 1, 0)
    S = mod["S"]
    out = {}
    for n, x, d, z in mod["PORTS"]:
        if n in ("pH", "12V") and not mod["BAT"]:
            out["cable_" + n] = tubo(V(x, y0, z), Y, 3.0, [("recto", 18.0)])
        elif n == "T":
            out["cable_T"] = tubo(V(x, y0, z), Y, 2.0, [("recto", 18.0)])
        elif n == "H":
            r = S.FORK_CABLE_D / 2.0
            if mod["BAT"]:    # sube por la ventana de la placa de módulos, R = 15
                tr = [("recto", -12.0 - y0), ("curva", 15.0, up), ("recto", 10.0)]
            else:             # recto bajo la TTGO y por el pasillo entre la perforada y el LM393, R = 15
                tr = [("recto", 7.0 - y0), ("curva", 15.0, V(-1, 0, 0)), ("recto", 20.0)]
            out["cable_H"] = tubo(V(x, y0, z), Y, r, tr)
    return out


def ref_clavija_usb(mod):
    """Cuerpo de una clavija micro-USB común, 11 × 7.5 mm, metida hasta 0.5 mm del conector."""
    F, C = mod["FRAME"], mod["C"]
    x0, x1, y0, _, z0, z1 = C.USB_S
    xc, zc = (x0 + x1) / 2.0, (z0 + z1) / 2.0
    return {"clavija_usb": F.box_s(xc - 5.5, xc + 5.5, y0 - 20.5, y0 - 0.5, zc - 3.75, zc + 3.75)}


def refs_extra(node, mod):
    if node.startswith("emisor"):
        r = refs_ttgo_cabezal(mod)
        r.update(refs_cables_emisor(mod))
        return r
    return {} if mod["BAT"] else ref_clavija_usb(mod)


def pose_receptor_en_soporte(mod):
    """Matriz de la caja del receptor (coordenadas de build_receptor) apoyada en R3 / R5.
    Repite la construcción del canal de build_stand: la base toca el piso y la espalda, el respaldo."""
    C, t = mod["C"], 2.6
    depth = mod["H"] + mod["LID_T"] + mod["STAND_DEPTH_GAP"]
    ch_len = mod["OL"] + 1.0
    ch = C.cbox(mod["OCX"], depth / 2.0, 0.0, ch_len + 2 * t, depth + 2 * t, t).fuse([
        C.cbox(mod["OCX"], -t / 2.0, 0.0, ch_len + 2 * t, t, t + 4.0),
        C.cbox(mod["OCX"], depth + t / 2.0, 0.0, ch_len + 2 * t, t, t + 26.0)])
    rot = App.Rotation(V(1, 0, 0), -mod["STAND_TILT"])
    ch.rotate(V(0, 0, 0), V(1, 0, 0), -mod["STAND_TILT"])
    dz = -ch.BoundBox.ZMin - 0.6
    # local: (x, y, z) -> (x, depth - z, t + y - OY0)
    a = App.Placement(V(0, depth - 0.02, t + 0.02 - mod["OY0"]), App.Rotation(V(1, 0, 0), 90))
    return App.Placement(V(0, 0, dz), rot).multiply(a)


# ==============================================================================
# Secuencias de montaje
# ==============================================================================
def montaje(node, mod):
    """Lista ordenada de pasos: pieza, breps que se mueven juntos, movimientos desde la
    posición inicial hasta la final (coordenadas de ensamble).
    ignora: piezas con las que SÍ debe cruzarse (la rosca de la antena sobre el SMA en el STEP,
    el empaque que la lengüeta comprime). flexibles: cables que se doblan durante el movimiento;
    en posición final sí se comprueban."""
    X = (1, 0, 0)
    if node.startswith("emisor"):
        bat = mod["BAT"]
        placa = "EmisorBat_Placa_Modulos" if bat else "Emisor_Placa_Modulos"
        H = mod["H"]
        z_pl = mod["PLATE_Z0"]
        pasos = []
        pasos.append(dict(codigo="E2v", pieza="acrilico", breps=["Ref_acrilico"], sobre=["Emisor_Tapa"],
                          movimientos=[tras(0, 0, 25)], nota="Se pega en la tapa, por dentro."))
        for n in ("pH", "12V", "T", "H"):
            pasos.append(dict(codigo="PG", pieza="prensaestopas_" + n, breps=["Ref_prensaestopas_" + n],
                              movimientos=[tras(0, 45, 0)], solo_dibujo=True,
                              nota="Cuerpo desde afuera; la contratuerca va por dentro y después."))
        if bat:
            for i in (1, 2):
                pasos.append(dict(codigo="BAT", pieza="portapilas_%d" % i,
                                  breps=["Ref_portapilas_%d" % i, "Ref_celda_%d" % i], movimientos=[tras(0, 0, -70)]))
            pasos.append(dict(codigo="BMS", pieza="bms", breps=["Ref_bms"], movimientos=[tras(0, 0, -70)]))
        mods = ["Ref_perf_pcb", "Ref_perf_borneras", "Ref_perf_header", "Ref_perf_axiales", "Ref_lm393_pcb", "Ref_lm393_componentes"]
        if not bat:
            mods += ["Ref_buck_pcb", "Ref_buck_componentes"]
        # La placa (58.5 mm) es más ancha que el espacio entre el borde superior y los postes de la
        # TTGO: entra con el canto superior hundido y se endereza abajo.
        c = (0.0, mod["PLATE_Y1"], z_pl + mod["PLATE_T"] / 2.0)
        up = H - 6.0 - 3.5 - (z_pl + mod["PLATE_T"]) - 1.0          # canto superior justo bajo el chaflán
        pasos.append(dict(codigo="E8" if bat else "E4", pieza=placa, breps=[placa] + mods, movimientos=invertir([
            tras(0, 0, min(4.0, up)), giro(X, -16, (c[0], c[1], c[2] + min(4.0, up)), (0, -1.0, 0)),
            tras(0, -4.5, 9.0), tras(0, 0, 70)])))
        pasos.append(dict(codigo="H1", pieza="perf_dupont", breps=["Ref_perf_dupont"], movimientos=[tras(0, 0, -20)],
                          solo_dibujo=True, nota="Dupont sobre H1 y H2: ya están puestos cuando entra la TTGO."))
        pasos.append(dict(codigo="TTGO", pieza="ttgo", breps=["Ref_ttgo_pcb", "Ref_ttgo_sma", "Ref_ttgo_oled",
                          "Ref_ttgo_cabezal", "Ref_ttgo_dupont", "Ref_ttgo_cables_dupont"],
                          movimientos=invertir(retiro_ttgo_emisor(mod)), flexibles=["Ref_ttgo_cables_dupont"],
                          nota="Con los Dupont ya puestos. Entra inclinada, con el conector de antena por delante."))
        pasos.append(dict(codigo="ANT", pieza="antena", breps=["Ref_ttgo_antena"], movimientos=[tras(0, 60, 0)],
                          ignora=["Ref_ttgo_sma"]))
        for n in ("pH", "12V", "T", "H"):
            if bat and n in ("pH", "12V"):
                continue
            pasos.append(dict(codigo="CABLE", pieza="cable_" + n, breps=["Ref_cable_" + n],
                              movimientos=[tras(0, 40, 0)], solo_dibujo=True, nota="Cable flexible."))
        pasos.append(dict(codigo="E3", pieza="Emisor_Empaque_TPU", breps=["Emisor_Empaque_TPU"],
                          movimientos=[tras(0, 0, -30)]))
        pasos.append(dict(codigo="E2", pieza="Emisor_Tapa", breps=["Emisor_Tapa", "Ref_acrilico"],
                          movimientos=[tras(0, 0, -60)], ignora=["Emisor_Empaque_TPU"]))
        return pasos
    if node == "receptor":
        return [
            dict(codigo="TTGO", pieza="ttgo", breps=["Ref_ttgo_pcb", "Ref_ttgo_sma", "Ref_ttgo_oled"],
                 movimientos=[tras(0, 0, -40)], nota="Recta desde el frente."),
            dict(codigo="ANT", pieza="antena", breps=["Ref_ttgo_antena"], movimientos=[tras(0, -60, 0)],
                 ignora=["Ref_ttgo_sma"]),
            dict(codigo="R2", pieza="Receptor_Tapa", breps=["Receptor_Tapa"], movimientos=[tras(0, 0, -40)]),
            dict(codigo="USB", pieza="clavija_usb", breps=["Ref_clavija_usb"], movimientos=[tras(-40, 0, 0)]),
        ]
    return [dict(codigo="BAT", pieza="portapilas_%d" % i, breps=["Ref_portapilas_%d" % i, "Ref_celda_%d" % i],
                 movimientos=[tras(0, 0, -50)]) for i in (1, 2)] + [
        dict(codigo="BMS", pieza="bms", breps=["Ref_bms"], movimientos=[tras(0, 0, -50)]),
        dict(codigo="R5", pieza="Receptor_Bateria_Tapa_Soporte", breps=["Receptor_Bateria_Tapa_Soporte"],
             movimientos=[tras(0, 0, -50)])]


def retiro_ttgo_emisor(mod):
    """El SMA llega hasta el agujero ANT (6 mm más allá del borde superior de la caja) y el JST cuelga
    entre los postes: ni recta ni deslizando. Se levanta el lado de adentro, pivotando sobre
    el poste de abajo, se retira el SMA del agujero y sube."""
    fr = mod["FRAME"]
    borde = fr.pt(-mod["C"].PCB_HX, 0).y
    return [giro((1, 0, 0), TTGO_INCLINA, (0, borde + 0.7, fr.pcb_back_z()), (0, 0.3, 0.4)),
            tras(0, 7.0, 1.0), tras(0, 0, 60)]


def pieza_fija(node):
    return {"emisor": "Emisor_Base", "emisor_bateria": "EmisorBat_Base", "receptor": "Receptor_Base",
            "receptor_bateria": "Receptor_Bateria_Caja"}[node]


def _forma(nm, parts, refs):
    return refs[nm[4:]] if nm.startswith("Ref_") else parts[nm]


def prueba_trayectorias(node, parts, refs, pasos):
    base = pieza_fija(node)
    puestos = {base: parts[base]}
    out = {}
    for p in pasos:
        mueve = {b: _forma(b, parts, refs) for b in p["breps"]}
        if p.get("solo_dibujo"):
            puestos.update(mueve)
            continue
        if "sobre" in p:
            fijos = {k: parts[k] for k in p["sobre"]}
        else:
            fijos = {k: s for k, s in puestos.items() if k not in p.get("ignora", [])}
        rig = {k: s for k, s in mueve.items() if k not in p.get("flexibles", [])}
        out[p["pieza"]] = recorrer(rig, fijos, p["movimientos"])
        if "sobre" not in p:
            puestos.update(mueve)
    return out


# ==============================================================================
# Referencias entre sí
# ==============================================================================
def prueba_referencias(refs):
    grupo = lambda n: {"celda": "bat", "portapilas": "bat"}.get(n.split("_")[0], n.split("_")[0])
    ks = sorted(refs)
    out = []
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            if grupo(a) == grupo(b) and grupo(a) != "prensaestopas":
                continue
            v = vol(refs[a], refs[b])
            if v > TOL:
                out.append([a, b, round(v, 2)])
    return out


# ==============================================================================
# Tornillos y destornillador
# ==============================================================================
def tornillos(node, mod):
    """(nombre, métrica, largo, [(x, y)], pieza que aprieta, pieza roscada, paso tras el cual se pone)."""
    if node.startswith("emisor"):
        base = pieza_fija(node)
        placa = mod["N"]("Emisor_Placa_Modulos")
        bx, by = mod["L"] / 2.0 - mod["BOSS_OFF"], mod["W"] / 2.0 - mod["BOSS_OFF"]
        S = mod["S"]
        F = mod["FRAME"]
        hs = [F.pt(*h) for h in mod["C"].TTGO_HOLES_S]
        return [
            ("tapa", "M3", 12, [(sx * bx, sy * by) for sx in (-1, 1) for sy in (-1, 1)], "Emisor_Tapa", base, "Emisor_Tapa"),
            ("placa_modulos", "M3", 6, mod["PLATE_SCREWS"], placa, base, placa),
            ("lm393", "M3", 6, [(mod["LM393_C"][0] + S.LM393_HOLE[0], mod["LM393_C"][1] + S.LM393_HOLE[1])],
             "Ref_lm393_pcb", placa, None),
            ("perforada", "M2", 6, [(mod["PERF_C"][0] + dx, mod["PERF_C"][1] + dy) for dx, dy in S.PERF_HOLES],
             "Ref_perf_pcb", placa, None),
            ("ttgo", "M2", 6, [(h.x, h.y) for h in hs], "Ref_ttgo_pcb", base, "ttgo"),
        ]
    if node == "receptor":
        F = mod["FRAME"]
        hs = [F.pt(*h) for h in mod["C"].TTGO_HOLES_S]
        return [("tapa", "M3", 10, [(b[0], b[1]) for b in mod["BOSSES"]], "Receptor_Tapa", "Receptor_Base", "Receptor_Tapa"),
                ("ttgo", "M2", 6, [(h.x, h.y) for h in hs], "Ref_ttgo_pcb", "Receptor_Base", "ttgo")]
    return [("tapa_soporte", "M3", 10, mod["batt_bosses"](), "Receptor_Bateria_Tapa_Soporte", "Receptor_Bateria_Caja",
             "Receptor_Bateria_Tapa_Soporte")]


def _anillo(s, x, y, z, r, n=12):
    return sum(1 for i in range(n) if s.isInside(V(x + r * math.cos(2 * math.pi * (i + 0.5) / n),
                                                   y + r * math.sin(2 * math.pi * (i + 0.5) / n), z), 1e-4, False)) / n


def _recorte(s, x, y, r=6.0):
    """Columna alrededor del eje: isInside sobre la pieza entera (textos, STEP) es muy lento."""
    bb = s.BoundBox
    return s.common(Part.makeBox(2 * r, 2 * r, bb.ZLength + 2, V(x - r, y - r, bb.ZMin - 1)))


def medir_tornillo(clamp, rosca, met, largo, x, y):
    k = SCREWS[met]
    d = k["d"]
    c, t = _recorte(clamp, x, y), _recorte(rosca, x, y)
    dz = 0.05
    zt, zb = c.BoundBox.ZMax, c.BoundBox.ZMin
    r_as = (k["dk"] / 2.0 + d / 2.0) / 2.0          # radio medio del asiento de la cabeza
    # cabeza libre: donde el anillo de la cabeza deja de estar vacío, bajando
    z = zt + dz / 2
    while z > zb and _anillo(c, x, y, z, r_as) == 0.0:
        z -= dz
    seat = z + dz / 2
    zz = seat - dz / 2
    grosor = 0.0
    while zz > zb - dz and _anillo(c, x, y, zz, r_as) > 0.0:
        grosor += dz
        zz -= dz
    punta = seat - largo
    eng, pared_min = 0.0, 1.0
    zz = punta + dz / 2
    while zz < seat:
        if _anillo(t, x, y, zz, d / 2.0 - 0.12) > 0.7:
            eng += dz
            pared_min = min(pared_min, _anillo(t, x, y, zz, d / 2.0 + 0.8))
        zz += dz
    zz = seat
    dentro = lambda q: t.isInside(V(x, y, q), 1e-4, False)
    while zz > t.BoundBox.ZMin and not dentro(zz):
        zz -= dz
    fondo = zz
    piel = 0.0
    while zz > t.BoundBox.ZMin - dz and dentro(zz):
        piel += dz
        zz -= dz
    ciego = piel > 0
    return dict(asiento_z=round(seat, 2), bajo_cabeza=round(grosor, 2), rosca_util=round(eng, 2),
                holgura_punta=round(punta - fondo, 2) if ciego else None, piel=round(piel, 2) if ciego else 0.0,
                pared=round(pared_min, 2))


def prueba_tornillos(node, mod, parts, refs, pasos):
    med, drv, fallas, avisos = {}, {}, [], []
    base = pieza_fija(node)
    orden = [p["pieza"] for p in pasos]
    for nombre, met, largo, pts, cl, ro, tras_paso in tornillos(node, mod):
        k = SCREWS[met]
        peor = None
        for (x, y) in pts:
            m = medir_tornillo(_forma(cl, parts, refs), _forma(ro, parts, refs), met, largo, x, y)
            m["xy"] = [round(x, 2), round(y, 2)]
            med.setdefault(nombre, []).append(m)
            if m["rosca_util"] < 1.4 * k["d"]:
                fallas.append("tornillo %s %s: rosca util %.2f" % (nombre, m["xy"], m["rosca_util"]))
            if m["holgura_punta"] is not None and m["holgura_punta"] < 0.25:
                fallas.append("tornillo %s %s: la punta toca fondo (%.2f)" % (nombre, m["xy"], m["holgura_punta"]))
            if m["piel"] < 0.8:
                fallas.append("tornillo %s %s: perfora (piel %.2f)" % (nombre, m["xy"], m["piel"]))
            if not cl.startswith("Ref_") and m["bajo_cabeza"] < 1.0:
                fallas.append("tornillo %s %s: solo %.2f mm bajo la cabeza" % (nombre, m["xy"], m["bajo_cabeza"]))
            z0 = m["asiento_z"]
            h = cil(V(x, y, z0 + 0.05), V(0, 0, 1), k["dk"] / 2.0, k["k"]).fuse([
                cil(V(x, y, z0 + k["k"]), V(0, 0, 1), k["drv"], DRV_LEN),
                cil(V(x, y, z0 + k["k"] + DRV_SHAFT), V(0, 0, 1), DRV_HANDLE_R, DRV_LEN - DRV_SHAFT)])
            # lo instalado hasta ese paso (los módulos se atornillan con la placa fuera de la caja)
            if tras_paso is None:
                fij = {b: _forma(b, parts, refs) for p in pasos if p["pieza"] == ro for b in p["breps"]}
            else:
                fij = {base: parts[base]}
                for p in pasos[:orden.index(tras_paso) + 1]:
                    if "sobre" not in p:
                        fij.update({b: _forma(b, parts, refs) for b in p["breps"]})
            for nf, f in fij.items():
                if nf == "Ref_ttgo_antena":
                    continue
                v = vol(h, f)
                if v > TOL and (peor is None or v > peor[2]):
                    peor = [m["xy"], nf, round(v, 2)]
        drv[nombre] = peor
        if peor:
            (avisos if nombre in OPCIONALES else fallas).append(
                "destornillador %s: choca con %s %s mm3" % (nombre, peor[1], peor[2]))
    return med, drv, fallas, avisos


# ==============================================================================
# Contratuercas
# ==============================================================================
def prueba_contratuercas(mod, base):
    """Cada tuerca y cada brida giran 360°: cilindro circunscrito al hexágono, también en las vecinas."""
    S, wall, yw = mod["S"], mod["WALL"], -mod["W"] / 2.0
    cs, out = {}, []
    for n, x, d, z in mod["PORTS"]:
        if n == "ANT":
            continue
        g = S.GLANDS["PG9" if n in ("pH", "12V") else "PG7"]
        rn, rf = g[6] / 2.0 / math.cos(math.pi / 6), g[2] / 2.0 / math.cos(math.pi / 6)
        cs[n + "_tuerca"] = cil(V(x, yw + wall + 0.02, z), V(0, 1, 0), rn, g[7])
        cs[n + "_brida"] = cil(V(x, yw - 0.02, z), V(0, -1, 0), rf, g[3])
    ks = list(cs)
    for i, a in enumerate(ks):
        v = vol(cs[a], base)
        if v > TOL:
            out.append([a, "base", round(v, 2)])
        for b in ks[i + 1:]:
            v = vol(cs[a], cs[b])
            if v > TOL:
                out.append([a, b, round(v, 2)])
    return out


# ==============================================================================
# Voladizos en la orientación de impresión
# ==============================================================================
def voladizos(shape):
    """Caras que miran a la cama sin apoyo. Para las horizontales mide el puente: la menor
    dirección (0/45/90/135°) en la que todas las cuerdas terminan en material de abajo."""
    out = []
    z0 = shape.BoundBox.ZMin
    for f in shape.Faces:
        bb = f.BoundBox
        if bb.ZMax < z0 + 0.05 or f.Area < 1.0:
            continue
        plano = isinstance(f.Surface, Part.Plane)
        if plano:
            u = f.ParameterRange
            nz = f.normalAt((u[0] + u[1]) / 2, (u[2] + u[3]) / 2).z
            if nz > -0.75:
                continue
            if nz > -0.999:
                out.append(dict(tipo="inclinada", angulo=round(math.degrees(math.asin(min(1, -nz))), 0),
                                area=round(f.Area, 1), z=round(bb.ZMin - z0, 2), centro=_c(bb)))
                continue
            luz = _puente(shape, f)
            if luz > 2.5:
                out.append(dict(tipo="puente", luz=round(luz, 1), area=round(f.Area, 1), z=round(bb.ZMin - z0, 2),
                                centro=_c(bb)))
        else:
            vs, ts = f.tessellate(0.1)
            a = 0.0
            for t in ts:
                p, q, r = (vs[i] for i in t)
                n = (q - p).cross(r - p)
                ln = n.Length
                if ln > 1e-9:
                    cn = V(n).multiply(1.0 / ln)
                    if cn.z < -0.80:
                        a += ln / 2.0
            if a > 3.0:
                w = min(bb.XLength, bb.YLength)
                out.append(dict(tipo="curva", area=round(a, 1), ancho=round(w, 1), z=round(bb.ZMin - z0, 2), centro=_c(bb)))
    return out


def _c(bb):
    return [round((bb.XMin + bb.XMax) / 2, 1), round((bb.YMin + bb.YMax) / 2, 1)]


def _puente(shape, f):
    bb = f.BoundBox
    cx, cy, z = (bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2, bb.ZMin
    R = math.hypot(bb.XLength, bb.YLength) / 2 + 0.5
    zona = shape.common(Part.makeBox(bb.XLength + 3, bb.YLength + 3, 0.3, V(bb.XMin - 1.5, bb.YMin - 1.5, z - 0.3)))
    mejor = 1e9
    paso = max(0.4, R / 40.0)
    for ang in (0, 45, 90, 135):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        peor = 0.0
        n = int(R / paso)
        for i in range(-n, n + 1):
            ox, oy = cx - s * (i + 0.37) * paso, cy + c * (i + 0.37) * paso
            ln = Part.makeLine(V(ox - c * R, oy - s * R, z), V(ox + c * R, oy + s * R, z)).common(f)
            for e in ln.Edges:
                p, q = e.Vertexes[0].Point, e.Vertexes[-1].Point
                L = (q - p).Length
                if L < 0.05:
                    continue
                u = V(q - p).multiply(1.0 / L)
                ok = all(zona.isInside(V(w.x, w.y, z - 0.1), 1e-3, True)
                         for w in (p - V(u).multiply(0.15), q + V(u).multiply(0.15)))
                # un extremo sin apoyo es voladizo: penaliza el triple de su largo
                peor = max(peor, L if ok else 3.0 * L)
        mejor = min(mejor, peor)
    return mejor


# ==============================================================================
# Ranuras de pared, empaque, soporte
# ==============================================================================
def prueba_cerradura(mod, base, refs):
    KX = mod.get("KEY_X", (-12.0, 12.0))
    ky = mod.get("KEY_Y", mod["YI0"] + 4.5)
    kl = mod.get("KEY_L", 7.0)
    fl = mod["FLOOR"]
    up = V(0, 0, 1)
    r_h, r_n, h_h = 3.5, 1.75, 3.0
    ttgo = [s for n, s in refs.items() if n.startswith("ttgo")]
    out = {}
    entra = colgado = 0.0
    retiene = 1e9
    for x in KX:
        entra = max(entra, vol(cil(V(x, ky, -1), up, r_h, fl + 1 + h_h), base))
        ys = ky + kl - 1.85
        cab = cil(V(x, ys, fl + 0.02), up, r_h, h_h)
        cuello = cil(V(x, ys, -1), up, r_n, fl + 1)
        colgado = max(colgado, vol(cab, base), vol(cuello, base), *[vol(cab, t) for t in ttgo])
        # al tirar de la caja hacia afuera la cabeza debe topar con el fondo
        retiene = min(retiene, vol(cil(V(x, ys, fl - 0.5), up, r_h, 0.5), base) / 0.5)
    def ancho(z):
        y = ky + kl - 2.0
        return round(sum(0.05 for i in range(-120, 121) if not base.isInside(V(KX[1] + i * 0.05, y, z), 1e-4, True)), 2)
    out.update(choque_al_entrar=round(entra, 2), choque_colgado=round(colgado, 2), area_que_retiene_mm2=round(retiene, 1),
               ancho_afuera=ancho(0.3), ancho_adentro=ancho(fl - 0.1))
    f = []
    if entra > TOL:
        f.append("cerradura: la cabeza no entra (%.1f mm3)" % entra)
    if colgado > TOL:
        f.append("cerradura: choque con la caja colgada (%.1f mm3)" % colgado)
    if retiene < 8.0:
        f.append("cerradura: no retiene la cabeza (%.1f mm2)" % retiene)
    return out, f


def _inercia_tapa(lid, x, z0):
    """Momento de inercia (mm4) de la sección de la tapa en x, sin la lengüeta."""
    e = 0.2
    s = lid.common(Part.makeBox(e, 200, 40, V(x, -100, z0 - 20)))
    if s.Volume < 1e-6:
        return 0.0
    A = s.Volume / e
    zc = sum(q.CenterOfMass.z * q.Volume for q in s.Solids) / s.Volume
    I = 0.0
    for q in s.Solids:
        I += _z2(q, zc)
    return I / e


def _z2(q, zc):
    """∫(z - zc)² dV del sólido."""
    m = q.MatrixOfInertia
    # tensor en el centro de masa: Ixx = ∫(y²+z²), Iyy = ∫(x²+z²), Izz = ∫(x²+y²)
    z2 = (m.A11 + m.A22 - m.A33) / 2.0
    return z2 + q.Volume * (q.CenterOfMass.z - zc) ** 2


def prueba_empaque(mod, parts):
    H = mod["H"]
    lid = parts["Emisor_Tapa"]
    hueco = mod["GROOVE_D"] - mod["TONGUE_H"]
    apr = mod["GASKET_H"] - hueco
    ln = mod["L"] - 2 * mod["GROOVE_C"]
    wd = mod["W"] - 2 * mod["GROOVE_C"]
    per = 2 * (ln + wd)
    if "LIP_T" in mod:
        h = mod["GASKET_H"] - mod["GASKET_BASE_H"]
        q = math.pi ** 2 * E_TPU / 0.75 * mod["LIP_T"] ** 3 / 12.0 / (4.0 * h ** 2)      # cota superior: pandeo de Euler
        modelo = "labio (pandeo)"
    else:
        q = E_TPU * apr / mod["GASKET_H"] * min(mod["TONGUE_BAND"], mod["GASKET_BAND"])
        modelo = "macizo (compresión)"
    Ls = mod["L"] - 2 * mod["BOSS_OFF"]
    I = min(_inercia_tapa(lid, x, H) for x in (-20.3, 10.3))
    flecha = 5.0 * 2 * q * Ls ** 4 / (384.0 * E_PETG * I)
    out = dict(ESTIMADO=True, modelo=modelo, apriete_mm=round(apr, 2), fuerza_por_mm=round(q, 3),
               fuerza_total_N=round(q * per), fuerza_por_tornillo_N=round(q * per / 4), inercia_tapa_mm4=round(I),
               flecha_centro_mm=round(flecha, 2), margen_en_el_centro_mm=round(apr - flecha, 2))
    f = []
    if apr - flecha < 0.2:
        f.append("empaque: la tapa cede antes que el empaque (flecha lineal %.1f mm, apriete %.2f)" % (flecha, apr))
    if q * per / 4 > 300:
        f.append("empaque: %d N por tornillo M3 en plástico" % (q * per / 4))
    return out, f


def prueba_soporte(mod, soporte, caja, tapa, ttgo_refs, extra_g=0.0):
    """Vuelco estático. Masas ESTIMADAS: plástico impreso 0.75 g/cm3 efectivos, placa 25 g, antena 9 g."""
    p = pose_receptor_en_soporte(mod)
    it = []
    for s, g in ((caja, caja.Volume * 0.75e-3), (tapa, tapa.Volume * 0.75e-3)):
        it.append((p.multVec(cdm(s)[0]), g))
    it.append((p.multVec(mod["FRAME"].pt(0, 0, 1.0)), 25.0))
    ant = p.multVec(mod["FRAME"].pt(-42.0, mod["C"].SMA_AXIS_S[0], mod["C"].SMA_AXIS_S[1]))
    it.append((ant, 9.0))
    bs = soporte.BoundBox
    it.append((cdm(soporte)[0], soporte.Volume * 0.75e-3))
    if extra_g:
        it.append((V(cdm(soporte)[0].x, mod["STAND_BASE_CY"], -15), extra_g))
    M = sum(g for _, g in it)
    cm = V(sum(q.x * g for q, g in it) / M, sum(q.y * g for q, g in it) / M, sum(q.z * g for q, g in it) / M)
    zmin = bs.ZMin
    punta = p.multVec(mod["FRAME"].pt(-65.0, mod["C"].SMA_AXIS_S[0], mod["C"].SMA_AXIS_S[1]))
    usb = p.multVec(mod["FRAME"].pt(6.6, -33.2, -0.9))
    W = M * 9.81e-3
    out = dict(ESTIMADO=True, masa_g=round(M), centro=[round(cm.x, 1), round(cm.y, 1), round(cm.z, 1)],
               margen_atras_mm=round(bs.YMax - cm.y, 1), margen_adelante_mm=round(cm.y - bs.YMin, 1),
               margen_lado_usb_mm=round(bs.XMax - cm.x, 1),
               empuje_en_antena_que_vuelca_N=round(W * (bs.YMax - cm.y) / (punta.z - zmin), 2),
               tiron_horizontal_usb_que_vuelca_N=round(W * (bs.XMax - cm.x) / (usb.z - zmin), 2))
    f = []
    if min(bs.YMax - cm.y, cm.y - bs.YMin, bs.XMax - cm.x) < 10.0:
        f.append("soporte: centro de masa a menos de 10 mm del borde")
    # la caja en el canal no se cruza con el soporte y entra recta a lo largo del canal
    cj = {}
    for n, s in [("caja", caja), ("tapa", tapa)] + list(ttgo_refs.items()):
        q = s.copy()
        q.Placement = p.multiply(s.Placement)
        cj[n] = q
    dr = p.Rotation.multVec(V(0, 1, 0))
    tr = recorrer(cj, {"soporte": soporte}, [tras(*V(dr).multiply(-45.0))])
    out["entrada_en_canal"] = tr
    if tr["choque_max_mm3"] > TOL:
        f.append("soporte: el receptor choca al entrar en el canal %s" % tr)
    # ventana OLED por encima del labio delantero
    out["labio_tapa_hasta_y"] = round(mod["OY0"] + 4.0, 1)
    out["ventana_oled_desde_y"] = round(mod["FRAME"].pt(*mod["C"].OLED_ACTIVE_C_S).y - mod["WIN"][1] / 2 - mod["WIN_CHAMFER"], 1)
    if out["labio_tapa_hasta_y"] > out["ventana_oled_desde_y"]:
        f.append("soporte: el labio tapa la pantalla")
    out["pose_receptor"] = matriz(p)
    return out, f


def matriz(p):
    m = p.toMatrix()
    return [[round(x, 5) for x in r] for r in ((m.A11, m.A12, m.A13, m.A14), (m.A21, m.A22, m.A23, m.A24),
                                                (m.A31, m.A32, m.A33, m.A34), (0, 0, 0, 1))]


def prueba_capuchon(mod, cap):
    """La horquilla (con sus dos pines enteros) entra recta por la boca de E5."""
    S = mod["S"]
    in_t = S.FORK_T + S.FORK_PIN_H + 1.5
    fk = S.fork_ref()
    m = {}
    for k in ("pcb", "pines"):
        s = fk[k].copy()
        s.rotate(V(0, 0, 0), V(0, 0, 1), 180)
        s.translate(V(0, in_t / 2.0 - S.FORK_T / 2.0 - 0.4, 0))
        m[k] = s
    return recorrer(m, {"E5": cap}, [tras(0, 0, 40)])


# ==============================================================================
# Todo junto
# ==============================================================================
def verificar(node, mod, parts, refs, solo=None):
    """Devuelve (dict para report.json, lista de fallas)."""
    R, F = {}, []
    base = parts[pieza_fija(node)]
    pasos = montaje(node, mod)
    quiere = lambda k: solo is None or k in solo
    if quiere("trayectorias"):
        R["trayectorias"] = prueba_trayectorias(node, parts, refs, pasos)
        if "Sonda_Humedad_Capuchon" in parts:
            R["trayectorias"]["horquilla_en_capuchon"] = prueba_capuchon(mod, parts["Sonda_Humedad_Capuchon"])
        F += ["trayectoria %s: %s mm3 en %s" % (k, v["choque_max_mm3"], v["donde"])
              for k, v in R["trayectorias"].items() if v["choque_max_mm3"] > TOL]
    if quiere("referencias"):
        R["referencias"] = prueba_referencias(refs)
        F += ["referencias %s / %s: %s mm3" % tuple(x) for x in R["referencias"]]
    if quiere("tornillos"):
        med, drv, f, R["avisos"] = prueba_tornillos(node, mod, parts, refs, pasos)
        R["tornillos"], R["destornillador"] = med, drv
        F += f
    if quiere("voladizos"):
        R["voladizos"] = {}
        for n, s in parts.items():
            vs = voladizos(mod["orient_for_print"](n, s))
            R["voladizos"][n] = vs
            F += ["voladizo %s: %s" % (n, v) for v in vs
                  if (v["tipo"] == "puente" and v["luz"] > BRIDGE_MAX) or (v["tipo"] == "inclinada" and v["area"] > 5)
                  or (v["tipo"] == "curva" and v["ancho"] > 6.0)]
    if node.startswith("emisor"):
        if quiere("contratuercas"):
            R["contratuercas"] = prueba_contratuercas(mod, base)
            F += ["contratuerca %s / %s: %s mm3" % tuple(x) for x in R["contratuercas"]]
        if quiere("empaque"):
            R["empaque"], f = prueba_empaque(mod, parts)
            F += f
    elif node == "receptor":
        if quiere("cerradura"):
            R["cerradura"], f = prueba_cerradura(mod, base, refs)
            F += f
        if quiere("soporte"):
            R["soporte"], f = prueba_soporte(mod, parts["Receptor_Soporte"], base, parts["Receptor_Tapa"],
                                            {k: v for k, v in refs.items() if k == "clavija_usb" or k == "ttgo_sma"})
            F += f
    elif quiere("soporte"):
        rx = mod["build_base"](), mod["build_lid"]()
        R["soporte"], f = prueba_soporte(mod, parts["Receptor_Bateria_Tapa_Soporte"], rx[0], rx[1],
                                        ref_clavija_usb(mod), extra_g=2 * 46 + 2 * 12 + 45)
        F += f
    return R, F


def exportar_montaje(node, mod, reporte):
    """Secuencia de montaje de un nodo para los dibujos."""
    out = {"fija": pieza_fija(node), "pasos": [], "tornillos": []}
    for p in montaje(node, mod):
        q = {k: v for k, v in p.items() if k not in ("ignora",)}
        q["matriz_inicial"] = matriz(pose_inicial(p["movimientos"]))
        q["verificado"] = not p.get("solo_dibujo", False)
        out["pasos"].append(q)
    med = reporte.get("tornillos", {})
    for nombre, met, largo, pts, cl, ro, tras_paso in tornillos(node, mod):
        for m in med.get(nombre, []):
            out["tornillos"].append(dict(grupo=nombre, tornillo="%sx%d" % (met, largo), asiento=m["xy"] + [m["asiento_z"]],
                                         direccion=[0, 0, -1], aprieta=cl, rosca_en=ro, despues_de=tras_paso or "suelta_la_placa"))
    if "soporte" in reporte:
        out["receptor_en_soporte"] = {"matriz": reporte["soporte"]["pose_receptor"], "soporte": "Receptor_Soporte"
                                      if node == "receptor" else "Receptor_Bateria_Tapa_Soporte",
                                      "piezas": "todas las de build/receptor/ salvo Receptor_Soporte",
                                      "movimiento_final": "baja 45 mm a lo largo del eje +Y local (columna 2 de la matriz)"}
    return out
