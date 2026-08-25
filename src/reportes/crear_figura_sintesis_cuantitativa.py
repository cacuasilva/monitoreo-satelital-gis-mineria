from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "informe_tecnico" / "figuras" / "sintesis_cuantitativa_legible.png"
FONT_CANDIDATES = {
    False: [Path(r"C:\Windows\Fonts\arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")],
    True: [Path(r"C:\Windows\Fonts\arialbd.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")],
}


def font(size, bold=False):
    for candidate in FONT_CANDIDATES[bold]:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size=size)


W, H = 2100, 1700
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
ink = "#26343b"

d.text((80, 55), "SÍNTESIS CUANTITATIVA DE SECTORES PRIORITARIOS", font=font(62, True), fill=ink)
d.text((80, 132), "Cambio relativo del BSI 2021–2025 | Distrito Gabriela Mistral", font=font(38), fill=ink)

# Superficie priorizada
d.text((80, 235), "SUPERFICIE PRIORIZADA", font=font(48, True), fill=ink)
d.text((80, 292), "Área ocupada por categoría (km²)", font=font(33), fill=ink)
superficies = [
    ("Prioridad alta", 4.90, "#bb1e2e"),
    ("Prioridad media", 13.33, "#e98661"),
    ("Revisión exploratoria", 10.29, "#ddb458"),
]
max_val = 13.33
for i, (label, value, color) in enumerate(superficies):
    y = 375 + i * 120
    d.text((80, y + 9), label, font=font(34), fill=ink)
    x0, x1 = 650, 650 + int(1040 * value / max_val)
    d.rounded_rectangle((x0, y, x1, y + 65), radius=8, fill=color)
    value_text = f"{value:.2f}".replace(".", ",")
    tx = min(x1 + 28, 1920)
    d.text((tx, y + 8), value_text, font=font(36, True), fill=ink)
d.text((80, 735), "Total: 28,52 km² distribuidos en 286 fragmentos", font=font(36, True), fill=ink)

# Proximidad a red vial
d.text((80, 845), "PROXIMIDAD A LA RED VIAL MOP", font=font(48, True), fill=ink)
d.text((80, 902), "Distribución porcentual de la superficie por franja de distancia", font=font(33), fill=ink)
proximidad = [
    ("Alta", (0.0, 1.2, 98.8)),
    ("Media", (5.3, 8.3, 86.4)),
    ("Exploratoria", (22.8, 26.8, 50.4)),
]
colors = ("#4fa2cc", "#90c6df", "#d5dade")
for i, (label, values) in enumerate(proximidad):
    y = 995 + i * 120
    d.text((80, y + 8), label, font=font(34), fill=ink)
    x = 650
    for value, color in zip(values, colors):
        width = int(1200 * value / 100)
        if width:
            d.rectangle((x, y, x + width, y + 65), fill=color)
        x += width
    d.text((1460, y + 10), f"{values[2]:.1f}% a más de 1 km".replace(".", ","), font=font(31, True), fill=ink)

legend_y = 1375
legend = [("#4fa2cc", "0–500 m"), ("#90c6df", "500–1.000 m"), ("#d5dade", "Más de 1 km")]
for i, (color, label) in enumerate(legend):
    x = 650 + i * 390
    d.rectangle((x, legend_y, x + 45, legend_y + 45), fill=color)
    d.text((x + 62, legend_y + 3), label, font=font(29), fill=ink)

d.line((80, 1495, 2020, 1495), fill="#82939b", width=3)
d.text((80, 1530), "LECTURA", font=font(34, True), fill=ink)
d.text((295, 1530), "La prioridad media concentra la mayor superficie. La red MOP no incluye necesariamente",
       font=font(29), fill=ink)
d.text((295, 1570), "los caminos internos de la faena; por ello, la proximidad se interpreta como contexto territorial.",
       font=font(29), fill=ink)

img.save(OUT, dpi=(300, 300), optimize=True)
print(OUT)
