#!/usr/bin/env bash
# Regenera las ilustraciones desde la geometría de hardware-cad/build/ y las comprueba.
#   bash iso/generar.sh            todo
#   bash iso/generar.sh paso_e5    solo las figuras cuyo nombre contiene el texto
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
RAIZ="$(cd ../.. && pwd)"
CODIGO="exec(open('${PWD}/extraer.py').read())"
rm -f .geo/listo
if command -v freecadcmd >/dev/null; then
  CIOT_RAIZ="${RAIZ}" freecadcmd -c "${CODIGO}"
else
  flatpak run --env=CIOT_RAIZ="${RAIZ}" --env=CIOT_TODO="${CIOT_TODO:-}" --filesystem=home \
    --command=freecadcmd org.freecad.FreeCAD -c "${CODIGO}"
fi
[ -f .geo/listo ] || { echo "La extracción de la geometría falló" >&2; exit 1; }
node dibujar.mjs "$@"
bash comprobar.sh "$@"
