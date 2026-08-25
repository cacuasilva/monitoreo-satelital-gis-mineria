"""Crea en QGIS la lámina de contexto territorial del BSI 2021-2025.

La composición prescinde de la imagen Landsat para priorizar la lectura de los
vectores. Se ejecuta desde la consola Python de QGIS y exporta PDF y PNG.
"""

from pathlib import Path

from qgis.PyQt.QtGui import QColor, QFont
from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemMapGrid,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutMeasurement,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsLegendStyle,
    QgsLineSymbol,
    QgsPrintLayout,
    QgsProject,
    QgsRasterLayer,
    QgsSingleSymbolRenderer,
    QgsUnitTypes,
)


proyecto = QgsProject.instance()
raiz = proyecto.layerTreeRoot()


def capa(nombre):
    coincidencias = proyecto.mapLayersByName(nombre)
    if not coincidencias:
        raise RuntimeError(f"No se encontró la capa: {nombre}")
    return coincidencias[0]


def buscar_contiene(texto):
    texto = texto.lower()
    for candidata in proyecto.mapLayers().values():
        if texto in candidata.name().lower():
            return candidata
    raise RuntimeError(f"No se encontró una capa que contenga: {texto}")


red_vial = capa("Red vial MOP — Antofagasta 2026")
cuencas = capa("Cuencas BNA — DGA")
acuiferos = capa("Acuíferos protegidos — DGA")
vegas = capa("Vegas protegidas — DGA")
aoi = buscar_contiene("AOI DGM")
punto = buscar_contiene("Punto de referencia DGM")
sectores = capa("Sectores prioritarios 2021-2025")

# Relieve sombreado de referencia. Se usa con baja opacidad para aportar forma
# al terreno sin competir con las categorías de prioridad.
nombre_relieve = "Relieve sombreado Esri"
coincidencias_relieve = proyecto.mapLayersByName(nombre_relieve)
if coincidencias_relieve:
    relieve = coincidencias_relieve[0]
else:
    uri_relieve = (
        "type=xyz&url=https://server.arcgisonline.com/ArcGIS/rest/services/"
        "Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}&zmax=15&zmin=0"
    )
    relieve = QgsRasterLayer(uri_relieve, nombre_relieve, "wms")
    if not relieve.isValid():
        raise RuntimeError("No fue posible cargar el servicio de relieve sombreado")
    proyecto.addMapLayer(relieve, False)
    grupo_contexto = raiz.findGroup("06 Contexto territorial oficial (validación)")
    if grupo_contexto:
        grupo_contexto.addLayer(relieve)
    else:
        raiz.insertLayer(0, relieve)
relieve.renderer().setOpacity(0.28)

# Simbología sobria para el cruce territorial.
red_vial.setRenderer(
    QgsSingleSymbolRenderer(
        QgsLineSymbol.createSimple(
            {"color": "96,78,52,235", "width": "1.05", "line_style": "solid"}
        )
    )
)
cuencas.setRenderer(
    QgsSingleSymbolRenderer(
        QgsFillSymbol.createSimple(
            {
                "color": "0,0,0,0",
                "outline_color": "45,121,181,215",
                "outline_width": "0.85",
                "outline_style": "dash",
            }
        )
    )
)

# Visibilidad de trabajo: solo los datos que sostienen esta lectura.
for nombre_grupo in ("01 Composiciones Landsat", "02 BSI relativo", "03 Cambio BSI - intervalos de 4 años"):
    grupo = raiz.findGroup(nombre_grupo)
    if grupo:
        grupo.setItemVisibilityChecked(False)

for elemento, visible in (
    (red_vial, True),
    (cuencas, True),
    (acuiferos, False),
    (vegas, False),
    (aoi, True),
    (punto, True),
    (sectores, True),
):
    nodo = raiz.findLayer(elemento.id())
    if nodo:
        nodo.setItemVisibilityChecked(visible)

for otro_nombre in ("Sectores prioritarios 2017-2021",):
    for otra in proyecto.mapLayersByName(otro_nombre):
        nodo = raiz.findLayer(otra.id())
        if nodo:
            nodo.setItemVisibilityChecked(False)

extension_aoi = QgsCoordinateTransform(
    aoi.crs(), proyecto.crs(), proyecto
).transformBoundingBox(aoi.extent())
extension_mapa = extension_aoi.buffered(max(extension_aoi.width(), extension_aoi.height()) * 0.10)
extension_sectores = QgsCoordinateTransform(
    sectores.crs(), proyecto.crs(), proyecto
).transformBoundingBox(sectores.extent())
extension_detalle = extension_sectores.buffered(
    max(extension_sectores.width(), extension_sectores.height()) * 0.32
)

iface.mapCanvas().setCanvasColor(QColor("#f4f2ed"))
iface.mapCanvas().setExtent(extension_mapa)
iface.mapCanvas().refresh()

# Sustituir una versión previa de la lámina para mantener un único producto.
nombre_lamina = "07 Contexto territorial y sectores BSI 2021-2025"
administrador = proyecto.layoutManager()
anterior = administrador.layoutByName(nombre_lamina)
if anterior:
    administrador.removeLayout(anterior)

lamina = QgsPrintLayout(proyecto)
lamina.initializeDefaults()
lamina.setName(nombre_lamina)
administrador.addLayout(lamina)
pagina = lamina.pageCollection().page(0)
pagina.setPageSize(QgsLayoutSize(420, 297, QgsUnitTypes.LayoutMillimeters))

mapa = QgsLayoutItemMap(lamina)
lamina.addLayoutItem(mapa)
mapa.setBackgroundColor(QColor("#f4f2ed"))
mapa.setFrameEnabled(True)
mapa.setFrameStrokeColor(QColor("#34434b"))
mapa.setFrameStrokeWidth(
    QgsLayoutMeasurement(0.45, QgsUnitTypes.LayoutMillimeters)
)
mapa.attemptMove(QgsLayoutPoint(10, 24, QgsUnitTypes.LayoutMillimeters))
mapa.attemptResize(QgsLayoutSize(400, 263, QgsUnitTypes.LayoutMillimeters))
mapa.setLayers([punto, sectores, red_vial, cuencas, relieve])
mapa.setKeepLayerSet(True)
mapa.zoomToExtent(extension_detalle)

# Coordenadas UTM únicamente en el marco, sin cuadrícula interior.
grilla = QgsLayoutItemMapGrid("Coordenadas UTM 19S", mapa)
mapa.grids().addGrid(grilla)
grilla.setCrs(QgsCoordinateReferenceSystem("EPSG:32719"))
grilla.setEnabled(True)
grilla.setIntervalX(5000)
grilla.setIntervalY(5000)
grilla.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly)
grilla.setFrameStyle(QgsLayoutItemMapGrid.ExteriorTicks)
grilla.setFrameWidth(1.2)
grilla.setAnnotationEnabled(True)
grilla.setAnnotationFormat(QgsLayoutItemMapGrid.Decimal)
grilla.setAnnotationPrecision(0)
grilla.setAnnotationFont(QFont("Arial", 7))
grilla.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Left)
grilla.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Bottom)

titulo = QgsLayoutItemLabel(lamina)
titulo.setText("CONTEXTO TERRITORIAL Y SECTORES PRIORITARIOS DE REVISIÓN")
titulo.setFont(QFont("Arial", 17, QFont.Bold))
titulo.setFontColor(QColor("#26343b"))
titulo.attemptMove(QgsLayoutPoint(12, 5, QgsUnitTypes.LayoutMillimeters))
titulo.attemptResize(QgsLayoutSize(396, 9, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(titulo)

subtitulo = QgsLayoutItemLabel(lamina)
subtitulo.setText(
    "Cambio relativo del BSI 2021–2025 | Distrito Gabriela Mistral, Región de Antofagasta"
)
subtitulo.setFont(QFont("Arial", 9))
subtitulo.setFontColor(QColor("#425760"))
subtitulo.attemptMove(QgsLayoutPoint(12, 14, QgsUnitTypes.LayoutMillimeters))
subtitulo.attemptResize(QgsLayoutSize(396, 6, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(subtitulo)

leyenda = QgsLayoutItemLegend(lamina)
leyenda.setTitle("SIMBOLOGÍA")
leyenda.setLinkedMap(mapa)
leyenda.setAutoUpdateModel(False)
modelo = leyenda.model().rootGroup()
modelo.removeAllChildren()
for elemento in (sectores, red_vial, cuencas, punto):
    modelo.addLayer(elemento)
leyenda.setStyleFont(QgsLegendStyle.Title, QFont("Arial", 11, QFont.Bold))
leyenda.setStyleFont(QgsLegendStyle.SymbolLabel, QFont("Arial", 8))
leyenda.setBackgroundEnabled(True)
leyenda.setBackgroundColor(QColor(255, 255, 255, 225))
leyenda.setFrameEnabled(True)
leyenda.setFrameStrokeColor(QColor("#425760"))
leyenda.setFrameStrokeWidth(
    QgsLayoutMeasurement(0.35, QgsUnitTypes.LayoutMillimeters)
)
leyenda.attemptMove(QgsLayoutPoint(300, 32, QgsUnitTypes.LayoutMillimeters))
leyenda.attemptResize(QgsLayoutSize(101, 86, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(leyenda)
leyenda.adjustBoxSize()

norte = QgsLayoutItemPicture(lamina)
norte.setPicturePath(
    "C:/Program Files/QGIS 3.44.13/apps/qgis-ltr/svg/arrows/NorthArrow_04.svg"
)
norte.setSvgFillColor(QColor("#1f2d33"))
norte.setSvgStrokeColor(QColor("#1f2d33"))
norte.attemptMove(QgsLayoutPoint(22, 220, QgsUnitTypes.LayoutMillimeters))
norte.attemptResize(QgsLayoutSize(18, 27, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(norte)

escala = QgsLayoutItemScaleBar(lamina)
escala.setStyle("Single Box")
escala.setLinkedMap(mapa)
escala.setUnits(Qgis.DistanceUnit.Meters)
escala.setUnitsPerSegment(2500)
escala.setNumberOfSegments(2)
escala.setNumberOfSegmentsLeft(0)
escala.setUnitLabel("m")
escala.setFont(QFont("Arial", 8, QFont.Bold))
escala.setFillColor(QColor("#1f2d33"))
escala.setFillColor2(QColor("#ffffff"))
escala.setLineColor(QColor("#1f2d33"))
escala.attemptMove(QgsLayoutPoint(15, 253, QgsUnitTypes.LayoutMillimeters))
escala.attemptResize(QgsLayoutSize(48, 12, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(escala)

nota = QgsLayoutItemLabel(lamina)
nota.setText(
    "Fuentes: DGA–MOP, Dirección de Vialidad MOP, Esri World Hillshade y análisis propio Landsat C2 L2. "
    "Los sectores orientan la revisión territorial y no atribuyen causalidad minera por sí solos."
)
nota.setFont(QFont("Arial", 7))
nota.setFontColor(QColor("#425760"))
nota.setBackgroundEnabled(True)
nota.setBackgroundColor(QColor(255, 255, 255, 205))
nota.attemptMove(QgsLayoutPoint(15, 273, QgsUnitTypes.LayoutMillimeters))
nota.attemptResize(QgsLayoutSize(278, 11, QgsUnitTypes.LayoutMillimeters))
lamina.addLayoutItem(nota)

salida = Path(proyecto.fileName()).resolve().parents[1] / "outputs" / "maps"
salida.mkdir(parents=True, exist_ok=True)
exportador = QgsLayoutExporter(lamina)
png = salida / "07_contexto_territorial_BSI_2021_2025.png"
pdf = salida / "07_contexto_territorial_BSI_2021_2025.pdf"
ajustes_png = QgsLayoutExporter.ImageExportSettings()
ajustes_png.dpi = 300
ajustes_pdf = QgsLayoutExporter.PdfExportSettings()
ajustes_pdf.dpi = 300
resultado_png = exportador.exportToImage(str(png), ajustes_png)
resultado_pdf = exportador.exportToPdf(str(pdf), ajustes_pdf)

proyecto.write()
print(f"Lámina creada: {nombre_lamina}")
print(f"PNG: {png} | resultado {resultado_png}")
print(f"PDF: {pdf} | resultado {resultado_pdf}")
