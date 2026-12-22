"""Estadísticas de impresión con PrusaSlicer CLI (perfil genérico 0.4 mm, cama 220 × 220).
Uso: python3 slice_stats.py /ruta/a/prusa-slicer [CÓDIGO ...]   -> escribe build/slice_stats.json
Con códigos (p. ej. E7 E8 R4 R5) solo se laminan esas piezas y se conservan las demás del JSON."""
import json, re, subprocess, sys, tempfile
from pathlib import Path

CAD = Path(__file__).resolve().parents[1]
PS = sys.argv[1] if len(sys.argv) > 1 else "prusa-slicer"
# pieza: (stl, material, densidad, perímetros, relleno, patrón, temp, cama)
PARTS = {
    "E1": ("emisor/Emisor_Base.stl", "PETG", 1.27, 4, 25, "gyroid", 240, 80),
    "E2": ("emisor/Emisor_Tapa.stl", "PETG", 1.27, 4, 30, "gyroid", 240, 80),
    "E3": ("emisor/Emisor_Empaque_TPU.stl", "TPU 95A", 1.21, 2, 100, "rectilinear", 225, 50),
    "E4": ("emisor/Emisor_Placa_Modulos.stl", "PETG", 1.27, 3, 25, "gyroid", 240, 80),
    "E5": ("emisor/Sonda_Humedad_Capuchon.stl", "PETG", 1.27, 4, 100, "rectilinear", 240, 80),
    "E6": ("emisor/Emisor_Tapon_PG9_TPU.stl", "TPU 95A", 1.21, 3, 100, "rectilinear", 225, 50),
    "R1": ("receptor/Receptor_Base.stl", "PLA+", 1.24, 3, 20, "gyroid", 215, 60),
    "R2": ("receptor/Receptor_Tapa.stl", "PLA+", 1.24, 3, 20, "gyroid", 215, 60),
    "R3": ("receptor/Receptor_Soporte.stl", "PLA+", 1.24, 3, 15, "gyroid", 215, 60),
    # Variantes con batería 18650
    "E7": ("emisor_bateria/EmisorBat_Base.stl", "PETG", 1.27, 4, 25, "gyroid", 240, 80),
    "E8": ("emisor_bateria/EmisorBat_Placa_Modulos.stl", "PETG", 1.27, 3, 25, "gyroid", 240, 80),
    "R4": ("receptor_bateria/Receptor_Bateria_Caja.stl", "PLA+", 1.24, 3, 20, "gyroid", 215, 60),
    "R5": ("receptor_bateria/Receptor_Bateria_Tapa_Soporte.stl", "PLA+", 1.24, 3, 15, "gyroid", 215, 60),
}
ONLY = sys.argv[2:]


def parse_time(s):
    t = 0
    for v, u in re.findall(r"(\d+)([dhms])", s):
        t += int(v) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u]
    return t


OUT_JSON = CAD / "build" / "slice_stats.json"
out = json.loads(OUT_JSON.read_text()) if ONLY and OUT_JSON.exists() else {}
with tempfile.TemporaryDirectory() as td:
    for code, (stl, mat, rho, per, inf, pat, te, tb) in PARTS.items():
        if ONLY and code not in ONLY:
            continue
        g = Path(td) / (code + ".gcode")
        args = [PS, "--export-gcode", "--output", str(g), "--nozzle-diameter", "0.4", "--filament-diameter", "1.75",
                "--layer-height", "0.2", "--first-layer-height", "0.2", "--perimeters", str(per),
                "--fill-density", f"{inf}%", "--fill-pattern", pat, "--top-solid-layers", "5",
                "--bottom-solid-layers", "4", "--filament-density", str(rho),
                "--bed-shape", "0x0,220x0,220x220,0x220", "--center", "110,110",
                "--temperature", str(te), "--bed-temperature", str(tb)]
        if mat.startswith("TPU"):
            args += ["--max-volumetric-speed", "3.5", "--retract-length", "0.8"]
        args.append(str(CAD / stl))
        subprocess.run(args, check=True, capture_output=True)
        txt = g.read_text(errors="ignore")
        grams = float(re.search(r"; total filament used \[g\] = ([\d.]+)", txt).group(1))
        tm = parse_time(re.search(r"; estimated printing time \(normal mode\) = (.+)", txt).group(1))
        out[code] = {"stl": stl, "material": mat, "g": round(grams, 1), "s": tm, "perimetros": per, "relleno": inf}
        print(code, out[code])
(CAD / "build").mkdir(exist_ok=True)
OUT_JSON.write_text(json.dumps({k: out[k] for k in PARTS if k in out}, indent=1, ensure_ascii=False))
