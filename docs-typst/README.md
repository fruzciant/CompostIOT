# CompostIOT — Documentación y Guías de Aprendizaje (Typst)

Material educativo, técnico y manual visual de ensamble estilo LEGO construidos con **Typst** sobre la plantilla **`@preview/obelisk:0.2.0`**.

## Documentos incluidos

1. **`01_guia_completa.typ`** → `pdf/01_guia_completa.pdf`
   - Guía completa en papel carta: lista de compras, catálogo de piezas y componentes, tornillería y plantillas a escala 1:1 (con barra de control de 50 mm), filamentos y ajustes de impresión con gramos y tiempos de PrusaSlicer, placas de impresión, electrónica, ensamble del emisor y del receptor paso a paso, firmware, instalación en campo, calibración y problemas frecuentes.
   - Plantilla en `guia.typ`, dibujos 1:1 en `escala.typ`, esquemas en `diagramas.typ`. Las ilustraciones salen de `hardware-cad/scripts/render_guia.py` hacia `assets/guia/`.
2. **`02_guia_aprendizaje.typ`** → `pdf/02_guia_aprendizaje.pdf`
   - Guía formativa para aprendices tecnólogos del área ambiental: las 4 fases del compostaje, lectura científica de curvas térmicas, matriz de diagnóstico en campo y 3 actividades prácticas (incluyendo laboratorio remoto).
3. **`03_guia_plataforma_software.typ`** → `pdf/03_guia_plataforma_software.pdf`
   - Guía operativa y de despliegue: modo Localhost vs. Nube, cliente nativo Go/Wails (llavero del SO + caché SQLite offline), app móvil teléfono/tablet y permisos por rol.

## Compilar todos los PDFs

```bash
cd docs-typst
bash build-all.sh
```

Todas las guías salen en tamaño carta. Las fuentes (TeX Gyre Pagella, Inter, IBM Plex Mono, licencias libres) están en `fonts/`; el script compila con `--font-path fonts`, así que no hace falta instalarlas.
