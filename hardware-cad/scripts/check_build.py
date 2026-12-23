"""
Construye un nodo sin GUI, lo verifica y exporta STL/STEP/FCStd más el BREP de cada pieza
en hardware-cad/build/<nodo>/ (de ahí salen los dibujos). Verifica:
  - interferencias en posición final contra la placa (STEP oficial), módulos, Dupont, cables
    y prensaestopas;
  - lo que lista verificaciones.py: trayectoria de montaje, tornillos, destornillador,
    contratuercas, voladizos, ranuras de pared, empaque y soporte.
Todo queda en build/<nodo>/report.json; "ok" es false si hay algo en "fallas". La secuencia de
montaje se escribe en build/montaje.json.

Uso (freecadcmd):  NODE=emisor freecadcmd check_build.py
  EXPORT=0                    solo verifica: no escribe ninguna pieza (report en CIOT_REPORT)
  CIOT_GEOM=/ruta/scripts     prueba la geometría de otra copia (contraprueba; implica EXPORT=0)
  CIOT_REPORT=/ruta/x.json    dónde escribir el informe cuando EXPORT=0
  SOLO=trayectorias,tornillos solo esas pruebas (nunca para exportar)
"""

import json
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(
    os.getcwd(), "hardware-cad", "scripts")
GEOM = os.environ.get("CIOT_GEOM", HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, GEOM)      # con CIOT_GEOM, las cotas y módulos salen de la otra copia


def _verificaciones():
    import importlib.util
    sp = importlib.util.spec_from_file_location("verificaciones", os.path.join(HERE, "verificaciones.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def run(node, do_export=True, solo=None):
    VF = _verificaciones()
    mod = runpy.run_path(os.path.join(GEOM, "build_%s.py" % node), run_name="check")
    C = mod["C"]
    parts = mod["build_all"]()
    refs = mod["build_refs"]()
    refs.update(VF.refs_extra(node, mod))
    report = {"parts": {}, "interferences": [], "pairs": []}
    for n, s in parts.items():
        report["parts"][n] = dict(valid=s.isValid(), solids=len(s.Solids), volume=round(s.Volume, 1),
                                  bbox=[round(v, 2) for v in (s.BoundBox.XMin, s.BoundBox.XMax, s.BoundBox.YMin,
                                                              s.BoundBox.YMax, s.BoundBox.ZMin, s.BoundBox.ZMax)])
    skip = set(mod.get("CHECK_SKIP", []))
    for pn, ps in parts.items():
        if pn in skip:
            continue
        for rn, rs in refs.items():
            if not ps.BoundBox.intersect(rs.BoundBox):
                continue
            try:
                v = ps.common(rs).Volume
            except Exception:  # noqa
                v = -1.0
            if abs(v) > 0.01:
                report["interferences"].append([pn, rn, round(v, 2)])
    for a, b in mod.get("CHECK_PAIRS", []):
        v = parts[a].common(parts[b]).Volume
        report["pairs"].append([a, b, round(v, 2)])
    blandas = ("TPU",)         # el empaque y el tapón se deforman: su cruce es el apriete de diseño
    fallas = ["interferencia %s / %s: %s mm3" % tuple(x) for x in report["interferences"]]
    fallas += ["pieza %s: valida=%s solidos=%d" % (n, p["valid"], p["solids"]) for n, p in report["parts"].items()
               if not p["valid"] or p["solids"] != 1]
    fallas += ["par %s / %s: %s mm3" % (a, b, v) for a, b, v in report["pairs"]
               if v > 0.01 and not any(t in a + b for t in blandas)]
    extra, f = VF.verificar(node, mod, parts, refs, solo)
    report.update(extra)
    report["fallas"] = fallas + f
    report["ok"] = not report["fallas"]

    if do_export:
        build_dir = os.path.join(C.CAD_DIR, "build", node)
        os.makedirs(build_dir, exist_ok=True)
        for n, s in parts.items():
            s.exportBrep(os.path.join(build_dir, n + ".brep"))
        for n, s in refs.items():
            s.exportBrep(os.path.join(build_dir, "Ref_" + n + ".brep"))
        mod["export"](parts)
        mod["save_fcstd"](parts, refs)
        with open(os.path.join(build_dir, "report.json"), "w") as fh:
            json.dump(report, fh, indent=1, ensure_ascii=False)
        with open(os.path.join(build_dir, "montaje_nodo.json"), "w") as fh:
            json.dump(VF.exportar_montaje(node, mod, report), fh, indent=1, ensure_ascii=False)
        unir_montaje(os.path.join(C.CAD_DIR, "build"))
    elif os.environ.get("CIOT_REPORT"):
        with open(os.environ["CIOT_REPORT"], "w") as fh:
            json.dump(report, fh, indent=1, ensure_ascii=False)
    return report


def unir_montaje(build):
    """build/montaje.json = los montaje_nodo.json de cada nodo ya construido."""
    out = {"_formato": "Coordenadas de ensamble del nodo, mm y grados. Los BREP están en su posición FINAL. "
                       "matriz_inicial lleva el BREP a donde empieza; después se aplican 'movimientos' en orden. "
                       "Un movimiento con giro y traslacion hace los dos a la vez: primero el giro sobre 'centro' "
                       "(coordenadas de ensamble), luego la traslacion. verificado=false: solo para dibujar."}
    for node in ("emisor", "emisor_bateria", "receptor", "receptor_bateria"):
        p = os.path.join(build, node, "montaje_nodo.json")
        if os.path.exists(p):
            with open(p) as fh:
                out[node] = json.load(fh)
    with open(os.path.join(build, "montaje.json"), "w") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    node = os.environ.get("NODE", "emisor")
    solo = os.environ.get("SOLO")
    exporta = os.environ.get("EXPORT", "1") == "1" and GEOM == HERE and not solo
    rep = run(node, do_export=exporta, solo=solo.split(",") if solo else None)
    print(json.dumps({k: rep[k] for k in ("parts", "pairs", "fallas", "ok")}, indent=1, ensure_ascii=False))
    print("RESULTADO:", "OK" if rep["ok"] else "FALLA", node)
