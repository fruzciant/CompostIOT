#!/usr/bin/env bash
# Comprueba las figuras. bash iso/comprobar.sh [texto ... | --autoprueba]
cd "$(dirname "${BASH_SOURCE[0]}")"
exec "$(command -v uv || echo "${HOME}/.local/bin/uv")" run --no-project --with shapely --with numpy --with fonttools python comprobar.py "$@"
