"""
CompostIOT — Nodo Receptor, variante con batería 2×18650 (respaldo ante cortes y
pruebas de alcance). La caja del receptor es la misma de build_receptor.py; esta
variante solo agrega el compartimento de baterías y su tapa con el canal inclinado.
Salida: hardware-cad/receptor_bateria/

Uso sin GUI:   NODE=receptor_bateria freecadcmd check_build.py
"""

import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(
    os.getcwd(), "hardware-cad", "scripts")

_mod = runpy.run_path(os.path.join(HERE, "build_receptor.py"), init_globals={"VARIANT": "bateria"},
                      run_name="receptor_bateria")
globals().update({k: v for k, v in _mod.items() if not k.startswith("__")})

if __name__ == "__main__":
    _p = build_all()  # noqa: F821
    export(_p)  # noqa: F821
    save_fcstd(_p)  # noqa: F821
