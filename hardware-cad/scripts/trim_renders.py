"""Recorta el blanco sobrante de los renders y deja un margen uniforme (se corre con python3 del sistema)."""
import sys
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2] / "docs-typst" / "assets"


def trim(path, pad=24):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA"):
        bbox = im.getchannel("A").getbbox()
    else:
        im = im.convert("RGB")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 8 else 0)
        bbox = diff.getbbox()
    if not bbox:
        return
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(im.width, x1 + pad), min(im.height, y1 + pad)
    im.crop((x0, y0, x1, y1)).save(path.with_suffix(".png"), optimize=True)


if __name__ == "__main__":
    for sub in ("pasos", "piezas"):
        for p in sorted((ROOT / sub).glob("*.png")):
            trim(p, 30 if sub == "pasos" else 10)
    # guía completa: las vistas a escala (esc_*) se recortan al contorno exacto
    for p in sorted((ROOT / "guia").glob("*.png")):
        n = p.name
        trim(p, 0 if n.startswith("esc_") else (10 if n.startswith(("pieza_", "comp_")) else 30))
    print("ok")
