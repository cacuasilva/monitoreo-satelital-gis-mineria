from pathlib import Path

from qgis.core import (
    Qgis,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsPrintLayout,
    QgsProject,
    QgsRasterLayer,
    QgsUnitTypes,
)
from qgis.PyQt.QtGui import QColor, QFont


project = QgsProject.instance()
root = project.layerTreeRoot()
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def find_layer(prefix):
    for layer in project.mapLayers().values():
        if layer.name().startswith(prefix):
            return layer
    return None


# Esta versión RGB se generó desde el GeoTIFF reparado y conserva su georreferencia.
base_path = Path(
    PROJECT_ROOT / "data" / "results" / "landsat_2025_base_cartografica_rgb_v2.tif"
)
base = find_layer("Base cartográfica corregida 2025")
if base is None or Path(base.source()) != base_path:
    if base is not None:
        project.removeMapLayer(base.id())
    base = QgsRasterLayer(str(base_path), "Base cartográfica corregida 2025 | Landsat 8-9")
    if not base.isValid():
        raise RuntimeError("No fue posible cargar la base cartográfica corregida")
    project.addMapLayer(base, False)
    group = root.findGroup("01 Composiciones Landsat") or root.insertGroup(0, "01 Composiciones Landsat")
    group.insertLayer(0, base)

sectors = find_layer("Sectores prioritarios 2021-2025")
aoi = find_layer("AOI DGM")
reference = find_layer("Punto de referencia DGM")
if any(layer is None for layer in (sectors, aoi, reference)):
    raise RuntimeError("Faltan capas necesarias para crear la lámina")

# Paleta contrastante para un fondo desértico. Se modifica la simbología de la
# capa GIS, no los valores ni la clasificación de los polígonos.
priority_colors = {
    "alta": (QColor("#BE1E2D"), QColor("#8E1622")),
    "media": (QColor("#F57837"), QColor("#B95022")),
    "exploratoria": (QColor("#00A6D6"), QColor("#007B9F")),
}
renderer = sectors.renderer()
if hasattr(renderer, "categories"):
    for index, category in enumerate(renderer.categories()):
        label = category.label().lower()
        for key, (fill_color, stroke_color) in priority_colors.items():
            if key in label:
                symbol = category.symbol().clone()
                symbol.setColor(fill_color)
                symbol.setOpacity(0.82)
                symbol_layer = symbol.symbolLayer(0)
                if hasattr(symbol_layer, "setStrokeColor"):
                    symbol_layer.setStrokeColor(stroke_color)
                    symbol_layer.setStrokeWidth(0.35)
                renderer.updateCategorySymbol(index, symbol)
    sectors.setRenderer(renderer)
sectors.triggerRepaint()

# La composición usa capas GIS reales y un orden fijo de dibujo.
map_layers = [reference, aoi, sectors, base]
for node in root.findLayers():
    node.setItemVisibilityChecked(node.layer() in map_layers)
root.setHasCustomLayerOrder(True)
root.setCustomLayerOrder(map_layers)
iface.mapCanvas().setLayers(map_layers)
iface.mapCanvas().setExtent(base.extent())
iface.mapCanvas().refresh()

layout_name = "Lamina 02 - Sectores prioritarios BSI - formato cuadrado"
manager = project.layoutManager()
old_layout = manager.layoutByName(layout_name)
if old_layout is not None:
    manager.removeLayout(old_layout)

layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName(layout_name)
manager.addLayout(layout)

page = layout.pageCollection().page(0)
page.setPageSize(QgsLayoutSize(210, 210, QgsUnitTypes.LayoutMillimeters))

# Mapa principal: ocupa la página completa y conserva la proporción del AOI.
map_item = QgsLayoutItemMap(layout)
map_item.setId("Mapa principal 2021-2025")
map_item.attemptMove(QgsLayoutPoint(0, 0, QgsUnitTypes.LayoutMillimeters))
map_item.attemptResize(QgsLayoutSize(210, 210, QgsUnitTypes.LayoutMillimeters))
map_item.setExtent(base.extent())
map_item.setLayers(map_layers)
map_item.setKeepLayerSet(True)
map_item.setFrameEnabled(False)
layout.addLayoutItem(map_item)

# Título integrado en el mapa mediante un fondo blanco translúcido.
title = QgsLayoutItemLabel(layout)
title.setId("Título")
title.setText(
    "SECTORES PRIORITARIOS DE REVISIÓN TERRITORIAL\n"
    "Cambio relativo del BSI | 2021–2025 | Distrito Gabriela Mistral"
)
title.setFont(QFont("Arial", 12, QFont.Bold))
title.setFontColor(QColor("#263238"))
title.setBackgroundEnabled(True)
title.setBackgroundColor(QColor(255, 255, 255, 225))
title.setMarginX(2.5)
title.setMarginY(1.5)
title.attemptMove(QgsLayoutPoint(5, 5, QgsUnitTypes.LayoutMillimeters))
title.attemptResize(QgsLayoutSize(143, 18, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(title)

# Leyenda pequeña, dentro del cuerpo cartográfico.
legend = QgsLayoutItemLegend(layout)
legend.setId("Simbología")
legend.setTitle("Simbología")
legend.setLinkedMap(map_item)
legend.setAutoUpdateModel(False)
legend.model().rootGroup().clear()
legend_sector_node = legend.model().rootGroup().addLayer(sectors)
legend_sector_node.setCustomProperty("legend/title-label", "Sectores 2021–2025")
legend.model().rootGroup().addLayer(aoi)
legend.model().rootGroup().addLayer(reference)
legend.setStyleFont(Qgis.LegendComponent.Title, QFont("Arial", 9, QFont.Bold))
legend.setStyleFont(Qgis.LegendComponent.SymbolLabel, QFont("Arial", 6))
legend.setBackgroundEnabled(True)
legend.setBackgroundColor(QColor(255, 255, 255, 215))
legend.setFrameEnabled(False)
legend.attemptMove(QgsLayoutPoint(151, 27, QgsUnitTypes.LayoutMillimeters))
legend.attemptResize(QgsLayoutSize(54, 55, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(legend)

# Norte sin recuadro.
north = QgsLayoutItemPicture(layout)
north.setId("Norte")
north.setPicturePath(r"C:\Program Files\QGIS 3.44.13\apps\qgis-ltr\svg\arrows\NorthArrow_04.svg")
north.attemptMove(QgsLayoutPoint(185, 88, QgsUnitTypes.LayoutMillimeters))
north.attemptResize(QgsLayoutSize(12, 18, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(north)

# Escala gráfica sin panel de fondo.
scale = QgsLayoutItemScaleBar(layout)
scale.setId("Escala gráfica")
scale.setLinkedMap(map_item)
scale.setStyle("Single Box")
scale.setUnits(Qgis.DistanceUnit.Kilometers)
scale.setUnitLabel("km")
scale.setNumberOfSegments(2)
scale.setNumberOfSegmentsLeft(0)
scale.setUnitsPerSegment(2.5)
scale.setFont(QFont("Arial", 6))
scale.setFontColor(QColor("#FFFFFF"))
scale.applyDefaultSize()
scale.setUnitLabel("km")
scale.attemptMove(QgsLayoutPoint(166, 172, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(scale)

# Coordenadas UTM discretas en las esquinas.
coordinate_specs = [
    ("505530 E", 5, 202),
    ("535470 E", 181, 202),
    ("7424280 N", 2, 25),
    ("7394310 N", 2, 195),
]
for text, x, y in coordinate_specs:
    item = QgsLayoutItemLabel(layout)
    item.setText(text)
    item.setFont(QFont("Arial", 5))
    item.setFontColor(QColor("#FFFFFF"))
    item.setBackgroundEnabled(True)
    item.setBackgroundColor(QColor(38, 50, 56, 155))
    item.adjustSizeToText()
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(item)

# Ficha técnica mínima dentro del mapa.
notes = QgsLayoutItemLabel(layout)
notes.setId("Ficha técnica")
notes.setText(
    "WGS 84 / UTM 19S (EPSG:32719) | Landsat 8–9 C2 L2 | 30 m\n"
    "Elaboración propia, 2026. Resultado exploratorio; requiere verificación en terreno."
)
notes.setFont(QFont("Arial", 5))
notes.setFontColor(QColor("#263238"))
notes.setBackgroundEnabled(True)
notes.setBackgroundColor(QColor(255, 255, 255, 205))
notes.setMarginX(1.5)
notes.setMarginY(1)
notes.attemptMove(QgsLayoutPoint(92, 188, QgsUnitTypes.LayoutMillimeters))
notes.attemptResize(QgsLayoutSize(113, 14, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(notes)

project.write()
project.setDirty(False)

output_dir = PROJECT_ROOT / "outputs" / "mapas"
output_dir.mkdir(parents=True, exist_ok=True)
exporter = QgsLayoutExporter(layout)
pdf_path = output_dir / "lamina_02_qgis_sectores_prioritarios_bsi_2021_2025.pdf"
png_path = output_dir / "lamina_02_qgis_sectores_prioritarios_bsi_2021_2025.png"
exporter.exportToPdf(str(pdf_path), QgsLayoutExporter.PdfExportSettings())
settings = QgsLayoutExporter.ImageExportSettings()
settings.dpi = 220
exporter.exportToImage(str(png_path), settings)

iface.openLayoutDesigner(layout)
print("Lámina QGIS cuadrada creada y exportada:", pdf_path)
