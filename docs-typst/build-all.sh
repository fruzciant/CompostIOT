#!/usr/bin/env bash
# Compila las guías en PDF (papel carta). Usa las fuentes incluidas en fonts/.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"
mkdir -p pdf

for src in 01_guia_completa.typ 02_guia_aprendizaje.typ 03_guia_plataforma_software.typ; do
  out="pdf/${src%.typ}.pdf"
  echo "Compilando ${src} -> ${out}..."
  typst compile --font-path fonts --ignore-system-fonts "${src}" "${out}"
done

ls -lh pdf/
