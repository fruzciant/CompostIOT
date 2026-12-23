"""Comprueba assets/placa_conexiones.json: que la distribución de la placa perforada conecte
exactamente las redes del esquema, sin cortos ni cruces.   python3 placa_check.py"""
import json
import sys
from pathlib import Path

ESQUEMA = {   # terminales que debe unir cada red (diagramas.typ, esquema)
    "12V": {"J1.+V", "D2.k", "hilo.IN+"},
    "12V_ENT": {"J2.+", "D2.a"},
    "GND": {"J1.GND", "J1.SIG-", "J2.-", "J3.GND", "R3.k", "H1.GND", "H2.GND", "hilo.IN-", "hilo.OUT-", "Puente.a", "Puente.k"},
    "SIG": {"J1.SIG", "R2.a"},
    "IO39": {"R2.k", "R3.a", "H1.IO39"},
    "3V3": {"J3.VDD", "R1.a", "H1.3V3"},
    "IO4": {"J3.DQ", "R1.k", "H1.IO4"},
    "OUT+": {"hilo.OUT+", "D1.a"},
    "5V": {"D1.k", "H1.5V"},
    "IO12": {"H2.VCC", "H1.IO12"},
    "IO36": {"H2.AO", "H1.IO36"},
}


def rc(p):
    return "ABCDEFGHIJ".index(p[0]), int(p[1:])


def comprobar(d):
    malo, term = [], {}

    def pon(nombre, hueco, red):
        f, c = rc(hueco)
        if not (0 <= f < d["filas"] and 1 <= c <= d["columnas"]):
            malo.append(f"{nombre} fuera de la placa ({hueco})")
        term[nombre] = (rc(hueco), red)
    for g in d["borneras"] + d["pines"]:
        for h, n, red in g["pines"]:
            pon(f"{g['ref']}.{n}", h, red)
    for q in d["componentes"]:
        pon(q["ref"] + ".a", *q["a"])
        pon(q["ref"] + ".k", *q["k"])
        (f1, c1), (f2, c2) = rc(q["a"][0]), rc(q["k"][0])
        if (f1 != f2 and c1 != c2) or abs(f1 - f2) + abs(c1 - c2) < 4:
            malo.append(f"{q['ref']}: necesita 4 pasos en línea recta")
    for h, n, red in d["hilos"]:
        pon("hilo." + n, h, red)
    padre = {}

    def raiz(x):
        padre.setdefault(x, x)
        while padre[x] != x:
            x = padre[x]
        return x
    dueno = {}
    for p in d["pistas"]:
        P = [rc(q) for q in p["puntos"]]
        for a, b in zip(P, P[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                malo.append(f"pista {p} en diagonal")
            n = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
            paso = [(a[0] + (b[0] - a[0]) * i // n, a[1] + (b[1] - a[1]) * i // n) for i in range(n + 1)]
            for q in paso:                       # cada agujero pertenece a una sola red
                if dueno.setdefault(q, p["red"]) != p["red"]:
                    malo.append(f"corto en {'ABCDEFGHIJ'[q[0]]}{q[1]}: {dueno[q]} con {p['red']}")
                padre[raiz(q)] = raiz(paso[0])
    huecos = {}
    for n, (h, red) in term.items():
        if dueno.get(h, red) != red:
            malo.append(f"{n} ({red}) cae sobre la pista {dueno[h]}")
        if h in huecos and huecos[h][1] != red:
            malo.append(f"{n} y {huecos[h][0]} comparten agujero")
        huecos[h] = (n, red)
    padre[raiz(term["Puente.a"][0])] = raiz(term["Puente.k"][0])
    grupos = {}
    for n, (h, _) in term.items():
        grupos.setdefault(raiz(h), set()).add(n)
    real = sorted(map(sorted, grupos.values()))
    if real != sorted(map(sorted, ESQUEMA.values())):
        for r in ESQUEMA.values():
            if r not in grupos.values():
                malo.append(f"red distinta del esquema: {sorted(r)}")
    return malo


if __name__ == "__main__":
    d = json.loads((Path(__file__).parent / "assets/placa_conexiones.json").read_text())
    # Autoprueba: una pista que toca otra red y una que falta tienen que detectarse
    x = json.loads(json.dumps(d)); x["pistas"].append({"red": "5V", "puntos": ["A12", "B12"]})
    y = json.loads(json.dumps(d)); y["pistas"].pop()
    assert comprobar(x) and comprobar(y), "la comprobación no detecta errores plantados"
    malo = comprobar(d)
    print("\n".join(malo) or "placa de conexiones: coincide con el esquema, sin cortos ni cruces")
    sys.exit(bool(malo))
