# CompostIOT — Documentación y Guías de Aprendizaje (Typst)

Material educativo, técnico y manual visual de ensamble construidos con **Typst** sobre la plantilla **`@preview/obelisk:0.2.0`**.

## Documentos incluidos

1. **`01_guia_completa.typ`** → `pdf/01_guia_completa.pdf`
   - Guía completa en papel carta: lista de compras, catálogo de piezas y componentes, tornillería y plantillas a escala 1:1 (con barra de control de 50 mm), filamentos y ajustes de impresión con gramos y tiempos de PrusaSlicer, placas de impresión, electrónica, ensamble del emisor y del receptor paso a paso, firmware, instalación en campo, calibración y problemas frecuentes.
   - Plantilla en `guia.typ`, dibujos 1:1 en `escala.typ`, esquemas y tablas de prueba en `diagramas.typ`, ilustraciones en `assets/iso/` (ver abajo).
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

## Ilustraciones

Los SVG de `assets/iso/` se generan desde las piezas reales del CAD. No los edites a mano:

```bash
bash iso/generar.sh             # todas las figuras y su comprobación
bash iso/generar.sh paso_e5     # solo las que contienen ese texto
bash iso/comprobar.sh --autoprueba   # planta un error de cada tipo y exige que se detecte
cp ../hardware-cad/build/slice_stats.json assets/guia/impresion.json   # gramos y tiempos
```

Requisitos: FreeCAD (`freecadcmd` o el flatpak), Node 22 o posterior y `uv`. Antes hay que construir el CAD (`hardware-cad/scripts/check_build.py`), que deja los BREP y `montaje.json` en `hardware-cad/build/`.

| Archivo | Qué hace |
| :--- | :--- |
| `iso/extraer.py` | BREP → mallas (`iso/.geo/`, no se versiona) |
| `iso/escenas.mjs` | Tabla de figuras: qué piezas, cuáles son nuevas, qué se rotula. Es lo que se edita para cambiar un dibujo |
| `iso/montaje.mjs` | Lee de `montaje.json` cómo entra cada pieza y dónde asienta cada tornillo |
| `iso/motor.mjs`, `formas.mjs`, `etiquetas.mjs`, `estilo.mjs` | Proyección con `isometric.js`, oclusión, rótulos y colores |
| `iso/comprobar.py` | Revisa cada SVG contra la geometría con código aparte |

Una unidad del SVG es un punto en el papel. La guía coloca las figuras a tamaño natural: no les pongas `width`, porque cambiaría el grosor del trazo.

## Placa de conexiones

La distribución de la placa perforada (qué va en cada agujero y por dónde van las pistas) está en `assets/placa_conexiones.json`. La dibuja `placa-conexiones()` en `diagramas.typ`, y `python3 placa_check.py` comprueba que una exactamente las redes del esquema, sin cortos. Si mueves una bornera o una tira de pines, cambia también `perfboard_ref()` en `hardware-cad/scripts/sensors.py`.
