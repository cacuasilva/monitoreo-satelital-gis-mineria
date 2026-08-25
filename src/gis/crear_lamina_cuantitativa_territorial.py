"""Crea en QGIS la lámina cuantitativa territorial del BSI 2021-2025.

Integra el mapa de sectores prioritarios, contexto oficial y dos gráficos
resumidos. Se ejecuta desde la consola Python de QGIS.
"""

from pathlib import Path

from qgis.PyQt.QtGui import QColor, QFont
from qgis.core import (
    Qgis, QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemLegend,
    QgsLayoutItemMap, QgsLayoutItemPicture, QgsLayoutItemScaleBar,
    QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutSize, QgsLegendStyle,
    QgsPrintLayout, QgsProject, QgsUnitTypes,
)

proyecto = QgsProject.instance()
raiz_repo = Path(proyecto.fileName()).resolve().parents[1]

def capa(nombre):
    capas = proyecto.mapLayersByName(nombre)
    if not capas:
        raise RuntimeError(f"No se encontró la capa: {nombre}")
    return capas[0]

sectores = capa("Sectores prioritarios 2021-2025")
red_vial = capa("Red vial MOP — Antofagasta 2026")
cuencas = capa("Cuencas BNA — DGA")
relieve = capa("Relieve sombreado Esri")
punto = next(c for c in proyecto.mapLayers().values() if "Punto de referencia DGM" in c.name())

nombre = "08 Síntesis cuantitativa territorial BSI 2021-2025"
administrador = proyecto.layoutManager()
previa = administrador.layoutByName(nombre)
if previa:
    administrador.removeLayout(previa)

lamina = QgsPrintLayout(proyecto)
lamina.initializeDefaults()
lamina.setName(nombre)
administrador.addLayout(lamina)
lamina.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297, QgsUnitTypes.LayoutMillimeters))

def etiqueta(texto, x, y, ancho, alto, tam, negrita=False, color="#26343b"):
    item = QgsLayoutItemLabel(lamina)
    item.setText(texto)
    item.setFont(QFont("Arial", tam, QFont.Bold if negrita else QFont.Normal))
    item.setFontColor(QColor(color))
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    item.attemptResize(QgsLayoutSize(ancho, alto, QgsUnitTypes.LayoutMillimeters))
    lamina.addLayoutItem(item)
    return item

etiqueta("SÍNTESIS CUANTITATIVA DE SECTORES PRIORITARIOS", 12, 6, 396, 9, 17, True)
etiqueta("Cambio relativo del BSI 2021–2025 | Distrito Gabriela Mistral, Región de Antofagasta", 12, 15, 396, 6, 9)

mapa = QgsLayoutItemMap(lamina)
lamina.addLayoutItem(mapa)
mapa.attemptMove(QgsLayoutPoint(12, 27, QgsUnitTypes.LayoutMillimeters))
mapa.attemptResize(QgsLayoutSize(253, 250, QgsUnitTypes.LayoutMillimeters))
mapa.setFrameEnabled(True)
mapa.setFrameStrokeColor(QColor("#34434b"))
mapa.setFrameStrokeWidth(QgsLayoutMeasurement(0.45, QgsUnitTypes.LayoutMillimeters))
mapa.setBackgroundColor(QColor("#f4f2ed"))
mapa.setLayers([punto, sectores, red_vial, cuencas, relieve])
mapa.setKeepLayerSet(True)
extension = sectores.extent().buffered(max(sectores.extent().width(), sectores.extent().height()) * 0.28)
mapa.zoomToExtent(extension)

leyenda = QgsLayoutItemLegend(lamina)
leyenda.setTitle("SIMBOLOGÍA CARTOGRÁFICA")
leyenda.setLinkedMap(mapa)
leyenda.setAutoUpdateModel(False)
modelo = leyenda.model().rootGroup(); modelo.removeAllChildren()
for elemento in (sectores, red_vial, cuencas, punto): modelo.addLayer(elemento)
leyenda.setStyleFont(QgsLegendStyle.Title, QFont("Arial", 10, QFont.Bold))
leyenda.setStyleFont(QgsLegendStyle.SymbolLabel, QFont("Arial", 7))
leyenda.setBackgroundEnabled(True); leyenda.setBackgroundColor(QColor(255,255,255,225))
leyenda.setFrameEnabled(True); leyenda.setFrameStrokeColor(QColor("#425760"))
leyenda.attemptMove(QgsLayoutPoint(18, 34, QgsUnitTypes.LayoutMillimeters))
leyenda.attemptResize(QgsLayoutSize(82, 69, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(leyenda); leyenda.adjustBoxSize()

norte = QgsLayoutItemPicture(lamina)
norte.setPicturePath("C:/Program Files/QGIS 3.44.13/apps/qgis-ltr/svg/arrows/NorthArrow_04.svg")
norte.setSvgFillColor(QColor("#1f2d33")); norte.setSvgStrokeColor(QColor("#1f2d33"))
norte.attemptMove(QgsLayoutPoint(232, 218, QgsUnitTypes.LayoutMillimeters))
norte.attemptResize(QgsLayoutSize(16, 24, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(norte)

escala = QgsLayoutItemScaleBar(lamina)
escala.setStyle("Single Box"); escala.setLinkedMap(mapa)
escala.setUnits(Qgis.DistanceUnit.Meters); escala.setUnitsPerSegment(2500)
escala.setNumberOfSegments(2); escala.setNumberOfSegmentsLeft(0); escala.setUnitLabel("m")
escala.setFont(QFont("Arial", 8, QFont.Bold)); escala.setFillColor(QColor("#1f2d33")); escala.setFillColor2(QColor("white"))
escala.attemptMove(QgsLayoutPoint(205, 248, QgsUnitTypes.LayoutMillimeters))
escala.attemptResize(QgsLayoutSize(48, 12, QgsUnitTypes.LayoutMillimeters)); lamina.addLayoutItem(escala)

def imagen(ruta, x, y, ancho, alto):
    item = QgsLayoutItemPicture(lamina); item.setPicturePath(str(ruta))
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    item.attemptResize(QgsLayoutSize(ancho, alto, QgsUnitTypes.LayoutMillimeters))
    lamina.addLayoutItem(item); return item

carpeta = raiz_repo / "outputs" / "analisis_territorial"
imagen(carpeta / "grafico_superficie_prioridad.svg", 273, 29, 135, 56)
imagen(carpeta / "grafico_proximidad_vial.svg", 273, 91, 135, 67)

lectura = etiqueta(
    "LECTURA EJECUTIVA\n\n"
    "• La prioridad media concentra la mayor superficie (13,33 km²).\n"
    "• La prioridad alta suma 4,90 km² y está mayoritariamente a más de 1 km de la red MOP.\n"
    "• Los sectores exploratorios presentan mayor cercanía relativa a caminos oficiales.\n"
    "• 27,98 km² se localizan en la cuenca 026 y 0,54 km² en la cuenca 025.\n\n"
    "USO PROPUESTO\n"
    "Orientar revisión documental, contraste con caminos internos y verificación de terreno según criticidad operativa y ambiental.",
    276, 165, 128, 77, 8, False)
lectura.setBackgroundEnabled(True); lectura.setBackgroundColor(QColor(244,247,248,235))
lectura.setFrameEnabled(True); lectura.setFrameStrokeColor(QColor("#82939b"))

nota = etiqueta(
    "ALCANCE Y LIMITACIONES\n"
    "El BSI identifica cambio espectral relativo; no demuestra impacto, incumplimiento ni causalidad minera. "
    "La red MOP puede omitir caminos internos. La cuenca entrega contexto territorial, no evidencia de afectación hídrica.",
    276, 247, 128, 30, 7, False, "#425760")

etiqueta("Fuentes: Landsat C2 L2, DGA y Dirección de Vialidad MOP | WGS 84 / UTM 19S | Resolución: 30 m | Elaboración propia, 2026", 13, 281, 394, 7, 6, False, "#52656d")

salida = raiz_repo / "outputs" / "maps"; salida.mkdir(parents=True, exist_ok=True)
exportador = QgsLayoutExporter(lamina)
png = salida / "08_sintesis_cuantitativa_territorial_BSI_2021_2025.png"
pdf = salida / "08_sintesis_cuantitativa_territorial_BSI_2021_2025.pdf"
aj_png = QgsLayoutExporter.ImageExportSettings(); aj_png.dpi = 300
aj_pdf = QgsLayoutExporter.PdfExportSettings(); aj_pdf.dpi = 300; aj_pdf.rasterizeWholeImage = True
print("PNG", exportador.exportToImage(str(png), aj_png), png)
print("PDF", exportador.exportToPdf(str(pdf), aj_pdf), pdf)
proyecto.write()
print("Lámina creada:", nombre)
