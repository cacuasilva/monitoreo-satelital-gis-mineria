from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
PNG = ROOT / "outputs" / "mapas" / "lamina_03_comparacion_temporal_cambio_bsi_2005_2025.png"
PDF = ROOT / "outputs" / "mapas" / "lamina_03_comparacion_temporal_cambio_bsi_2005_2025.pdf"
ARIAL = Path(r"C:\Windows\Fonts\arial.ttf")
ARIAL_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")


def fuente(tamano, negrita=False):
    return ImageFont.truetype(str(ARIAL_BOLD if negrita else ARIAL), tamano)


imagen = Image.open(PNG).convert("RGB")
dibujo = ImageDraw.Draw(imagen)

# Interior del panel inferior derecho. Se conserva el marco original de la lámina.
izq, sup, der, inf = 2445, 1515, 3565, 2645
dibujo.rectangle((izq, sup, der, inf), fill="white")

dibujo.text((izq + 70, sup + 58), "SIMBOLOGÍA COMÚN", font=fuente(72, True), fill="black")

clases = [
    ("#2b70b3", "Disminución fuerte  (≤ -1)"),
    ("#91c4dc", "Disminución moderada  (-1 a -0,5)"),
    ("#f1f1f1", "Cambio bajo  (-0,5 a 0,5)"),
    ("#ef9b78", "Aumento moderado  (0,5 a 1)"),
    ("#bb1e2e", "Aumento fuerte  (≥ 1)"),
]

y = sup + 185
for color, etiqueta in clases:
    dibujo.rectangle((izq + 80, y, izq + 235, y + 72), fill=color, outline="black", width=3)
    dibujo.text((izq + 280, y + 5), etiqueta, font=fuente(53), fill="black")
    y += 128

dibujo.line((izq + 75, y + 15, der - 75, y + 15), fill="black", width=3)
dibujo.text((izq + 78, y + 48), "LECTURA DEL MAPA", font=fuente(48, True), fill="black")
dibujo.text((izq + 78, y + 112), "Azul: disminución   |   Blanco: cambio bajo   |   Rojo: aumento",
            font=fuente(37), fill="black")
dibujo.text((izq + 78, y + 170), "Los colores representan cambios relativos del BSI.",
            font=fuente(37), fill="black")
dibujo.text((izq + 78, y + 220), "No atribuyen por sí solos causalidad minera ni impacto ambiental.",
            font=fuente(34), fill="black")

# Se redibuja el marco completo al final para evitar que los bordes inferior y
# derecho queden ocultos o cortados al reemplazar el interior del panel.
dibujo.rectangle((izq + 2, sup + 2, der - 2, inf - 2), outline="#425760", width=6)

imagen.save(PNG, dpi=(300, 300), optimize=True)
imagen.save(PDF, "PDF", resolution=300.0, quality=95)
print(PNG)
print(PDF)
