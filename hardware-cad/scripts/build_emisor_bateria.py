"""
CompostIOT — Nodo Emisor, variante con batería interna 2×18650 (1S2P).

Es la misma caja de build_emisor.py con VARIANT = "bateria": la base crece en
profundidad lo que mide un portapilas 1×18650 (+1 mm), las dos celdas van en el
piso bajo la placa de módulos y la placa no lleva reductor 12 -> 5 V.
Salida: hardware-cad/emisor_bateria/ (solo base y placa de módulos; la tapa, el
empaque, los tapones y el capuchón son los de hardware-cad/emisor/).

Uso sin GUI:   NODE=emisor_bateria freecadcmd check_build.py
"""

import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(
    os.getcwd(), "hardware-cad", "scripts")

_mod = runpy.run_path(os.path.join(HERE, "build_emisor.py"), init_globals={"VARIANT": "bateria"},
                      run_name="emisor_bateria")
globals().update({k: v for k, v in _mod.items() if not k.startswith("__")})

if __name__ == "__main__":
    main()  # noqa: F821  (definida en build_emisor.py)
