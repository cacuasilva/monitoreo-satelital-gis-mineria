"""Genera imágenes ligeras para mostrar las láminas en el README."""

from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "assets"
OUTPUT.mkdir(parents=True, exist_ok=True)

FIGURES = {
    "evolucion_temporal_bsi.jpg": ROOT / "outputs" / "mapas" / "lamina_03_comparacion_temporal_cambio_bsi_2005_2025.png",
    "contexto_territorial.jpg": ROOT / "outputs" / "maps" / "07_contexto_territorial_BSI_2021_2025.png",
    "sintesis_cuantitativa.jpg": ROOT / "outputs" / "maps" / "08_sintesis_cuantitativa_territorial_BSI_2021_2025.png",
}

for name, source in FIGURES.items():
    image = Image.open(source).convert("RGB")
    if image.width > 1800:
        height = round(image.height * 1800 / image.width)
        image = image.resize((1800, height), Image.Resampling.LANCZOS)
    destination = OUTPUT / name
    image.save(destination, quality=88, optimize=True, progressive=True, dpi=(144, 144))
    print(destination)
