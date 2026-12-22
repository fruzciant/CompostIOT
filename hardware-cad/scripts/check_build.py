"""
Construye una caja (emisor o receptor) sin GUI, verifica interferencias contra
los modelos de referencia (placa TTGO del STEP oficial, módulos, prensaestopas),
exporta STL/STEP/FCStd y guarda BREP de cada pieza en hardware-cad/build/<nodo>/
para que el script de renders no tenga que repetir operaciones booleanas.

Uso (freecadcmd):  NODE=emisor freecadcmd check_build.py
"""

import json
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    "/home/mauricio/Documents/Proyectos/CompostIOT/hardware-cad/scripts"
sys.path.insert(0, HERE)


def run(node, do_export=True):
    mod = runpy.run_path(os.path.join(HERE, "build_%s.py" % node), run_name="check")
    C = mod["C"]
    parts = mod["build_all"]()
    refs = mod["build_refs"]()
    build_dir = os.path.join(C.CAD_DIR, "build", node)
    os.makedirs(build_dir, exist_ok=True)
    report = {"parts": {}, "interferences": [], "pairs": []}
    for n, s in parts.items():
        report["parts"][n] = dict(valid=s.isValid(), solids=len(s.Solids), volume=round(s.Volume, 1),
                                  bbox=[round(v, 2) for v in (s.BoundBox.XMin, s.BoundBox.XMax, s.BoundBox.YMin,
                                                              s.BoundBox.YMax, s.BoundBox.ZMin, s.BoundBox.ZMax)])
        s.exportBrep(os.path.join(build_dir, n + ".brep"))
    for n, s in refs.items():
        s.exportBrep(os.path.join(build_dir, "Ref_" + n + ".brep"))

    skip = set(mod.get("CHECK_SKIP", []))
    for pn, ps in parts.items():
        if pn in skip:
            continue
        for rn, rs in refs.items():
            if not ps.BoundBox.intersect(rs.BoundBox):
                continue
            try:
                v = ps.common(rs).Volume
            except Exception as e:  # noqa
                v = -1.0
            if abs(v) > 0.01:
                report["interferences"].append([pn, rn, round(v, 2)])
    for a, b in mod.get("CHECK_PAIRS", []):
        v = parts[a].common(parts[b]).Volume
        report["pairs"].append([a, b, round(v, 2)])
    if do_export:
        mod["export"](parts)
        mod["save_fcstd"](parts, refs)
    with open(os.path.join(build_dir, "report.json"), "w") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    return report


if __name__ == "__main__":
    node = os.environ.get("NODE", "emisor")
    rep = run(node, do_export=os.environ.get("EXPORT", "1") == "1")
    print(json.dumps(rep, indent=1, ensure_ascii=False))
