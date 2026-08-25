"""Crea una lámina comparativa de los cinco intervalos de cambio BSI.

El diseño utiliza la misma extensión, clasificación y paleta en todos los
paneles. De este modo, las diferencias visuales responden al cambio observado
y no a ajustes cartográficos distintos entre periodos.
"""

from pathlib import Path

from qgis.core import (
    Qgis,
    QgsColorRampShader,
    QgsCoordinateTransform,
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemMap,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutItemShape,
    QgsLayoutMeasurement,
    QgsLayoutPoint,
    QgsLayoutRenderContext,
    QgsLayoutSize,
    QgsPrintLayout,
    QgsProject,
    QgsRasterLayer,
    QgsRasterShader,
    QgsRectangle,
    QgsSingleBandPseudoColorRenderer,
    QgsUnitTypes,
)
from qgis.PyQt.QtGui import QColor, QFont


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "Proyecto_Monitoreo_Satelital_DGM_intervalos_4_anios"
OUTPUTS = ROOT / "outputs" / "mapas"
INTERVALS = [
    (2005, 2009),
    (2009, 2013),
    (2013, 2017),
    (2017, 2021),
    (2021, 2025),
]

project = QgsProject.instance()


def find_layer(prefix):
    for layer in project.mapLayers().values():
        if layer.name().startswith(prefix):
            return layer
    return None


def style_change(layer):
    ramp = QgsColorRampShader()
    ramp.setColorRampType(QgsColorRampShader.Interpolated)
    ramp.setColorRampItemList([
        QgsColorRampShader.ColorRampItem(-1.2, QColor("#2166AC"), "Disminución fuerte"),
        QgsColorRampShader.ColorRampItem(-0.5, QColor("#92C5DE"), "Disminución moderada"),
        QgsColorRampShader.ColorRampItem(0.0, QColor("#F7F7F7"), "Cambio bajo"),
        QgsColorRampShader.ColorRampItem(0.5, QColor("#F4A582"), "Aumento moderado"),
        QgsColorRampShader.ColorRampItem(1.2, QColor("#B2182B"), "Aumento fuerte"),
    ])
    shader = QgsRasterShader()
    shader.setRasterShaderFunction(ramp)
    renderer = QgsSingleBandPseudoColorRenderer(layer.dataProvider(), 1, shader)
    renderer.setClassificationMin(-1.2)
    renderer.setClassificationMax(1.2)
    layer.setRenderer(renderer)
    layer.triggerRepaint()


def add_label(text, x, y, width, height, size=8, bold=False, color="#263238", background=None):
    item = QgsLayoutItemLabel(layout)
    item.setText(text)
    item.setFont(QFont("Arial", int(size), QFont.Bold if bold else QFont.Normal))
    item.setFontColor(QColor(color))
    if background:
        item.setBackgroundEnabled(True)
        item.setBackgroundColor(QColor(background))
        item.setMarginX(1.5)
        item.setMarginY(1.0)
    item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    item.attemptResize(QgsLayoutSize(width, height, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(item)
    return item


def add_swatch(color, x, y, width=10, height=5):
    shape = QgsLayoutItemShape(layout)
    shape.setShapeType(QgsLayoutItemShape.Rectangle)
    shape.setSymbol(QgsFillSymbol.createSimple({
        "color": color,
        "outline_color": "85,85,85,255",
        "outline_width": "0.25",
    }))
    shape.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    shape.attemptResize(QgsLayoutSize(width, height, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(shape)


def add_panel_box(x, y, width, height, fill="255,255,255,245", outline="#455A64"):
    shape = QgsLayoutItemShape(layout)
    shape.setShapeType(QgsLayoutItemShape.Rectangle)
    shape.setSymbol(QgsFillSymbol.createSimple({
        "color": fill,
        "outline_color": outline,
        "outline_width": "0.45",
    }))
    shape.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    shape.attemptResize(QgsLayoutSize(width, height, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(shape)
    return shape


# Recupera o carga los cinco rásteres y fuerza una simbología comparable.
change_layers = {}
for start, end in INTERVALS:
    prefix = f"Cambio BSI {start}-{end}"
    original_path = DATA / f"cambio_bsi_relativo_{start}_{end}.tif"
    corrected_path = DATA / "corregidos" / original_path.name
    path = corrected_path if corrected_path.exists() else original_path
    layer = find_layer(prefix)
    if layer is None:
        layer = QgsRasterLayer(str(path), prefix)
        if not layer.isValid():
            raise RuntimeError(f"No fue posible cargar {path}")
        project.addMapLayer(layer)
    elif Path(layer.source()) != path:
        layer.setDataSource(str(path), prefix, "gdal")
    style_change(layer)
    change_layers[(start, end)] = layer

aoi = find_layer("AOI DGM")
reference = find_layer("Punto de referencia DGM")
if aoi is None:
    raise RuntimeError("No se encontró la capa del AOI en el proyecto")

# Extensión común con un margen pequeño para que los paneles sean comparables.
if aoi.crs() != project.crs():
    transform = QgsCoordinateTransform(aoi.crs(), project.crs(), project)
    extent = transform.transformBoundingBox(aoi.extent())
else:
    extent = QgsRectangle(aoi.extent())
extent.grow(max(extent.width(), extent.height()) * 0.015)

layout_name = "Lamina 03 - Comparacion temporal cambio BSI"
manager = project.layoutManager()
previous = manager.layoutByName(layout_name)
if previous:
    manager.removeLayout(previous)

layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName(layout_name)
manager.addLayout(layout)
page = layout.pageCollection().page(0)
page.setPageSize(QgsLayoutSize(420, 320, QgsUnitTypes.LayoutMillimeters))

add_label("EVOLUCIÓN DEL CAMBIO RELATIVO DEL BSI", 10, 7, 400, 10, 17, True)
add_label(
    "Intervalos homogéneos de cuatro años | Distrito Gabriela Mistral, Región de Antofagasta",
    10, 19, 400, 9, 11, True, "#455A64"
)

panel_positions = [
    (8, 34), (145, 34), (282, 34),
    (8, 174), (145, 174),
]
panel_width = 130
panel_height = 130

# Ajusta la extensión común a la proporción rectangular de cada panel. Así el
# mapa llena el marco sin barras blancas ni deformación.
map_extent = QgsRectangle(extent)
target_ratio = panel_width / panel_height
current_ratio = map_extent.width() / map_extent.height()
center_x = map_extent.center().x()
center_y = map_extent.center().y()
if current_ratio < target_ratio:
    half_width = map_extent.height() * target_ratio / 2
    map_extent.setXMinimum(center_x - half_width)
    map_extent.setXMaximum(center_x + half_width)
elif current_ratio > target_ratio:
    half_height = map_extent.width() / target_ratio / 2
    map_extent.setYMinimum(center_y - half_height)
    map_extent.setYMaximum(center_y + half_height)

maps = []
for (start, end), (x, y) in zip(INTERVALS, panel_positions):
    map_item = QgsLayoutItemMap(layout)
    map_item.setId(f"Mapa {start}-{end}")
    map_item.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    map_item.setCrs(project.crs())
    map_item.attemptResize(QgsLayoutSize(panel_width, panel_height, QgsUnitTypes.LayoutMillimeters))
    layers = [aoi, change_layers[(start, end)]]
    if reference is not None:
        layers.insert(0, reference)
    map_item.setLayers(layers)
    map_item.setKeepLayerSet(True)
    map_item.setFrameEnabled(True)
    map_item.setFrameStrokeColor(QColor("#37474F"))
    map_item.setFrameStrokeWidth(
        QgsLayoutMeasurement(0.35, QgsUnitTypes.LayoutMillimeters)
    )
    layout.addLayoutItem(map_item)
    map_item.setExtent(map_extent)
    map_item.refresh()
    maps.append(map_item)

    add_label(
        f"{start}–{end}", x + 3, y + 3, 38, 9,
        10, True, "#263238", QColor(255, 255, 255, 235)
    )

    scale = QgsLayoutItemScaleBar(layout)
    scale.setLinkedMap(map_item)
    scale.setStyle("Single Box")
    scale.setUnits(Qgis.DistanceUnit.Kilometers)
    scale.setUnitLabel("km")
    scale.setNumberOfSegments(2)
    scale.setNumberOfSegmentsLeft(0)
    scale.setUnitsPerSegment(2.5)
    scale.setFont(QFont("Arial", 8, QFont.Bold))
    scale.setFontColor(QColor("#111111"))
    scale.applyDefaultSize()
    scale.attemptMove(QgsLayoutPoint(x + 99, y + 102, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(scale)

    # Cada panel conserva sus propios elementos de orientación. El norte usa
    # una geometría común y queda centrado respecto de la escala gráfica.
    north_width = 10.88
    north_height = 17.36
    north_scale_gap = 5.43
    scale_position = scale.positionWithUnits()
    scale_size = scale.sizeWithUnits()

    north = QgsLayoutItemPicture(layout)
    north.setPicturePath(str(ROOT / "assets" / "norte_simple_negro.svg"))
    north.attemptResize(
        QgsLayoutSize(north_width, north_height, QgsUnitTypes.LayoutMillimeters)
    )
    north.attemptMove(
        QgsLayoutPoint(
            scale_position.x() + (scale_size.width() - north_width) / 2,
            scale_position.y() - north_scale_gap - north_height,
            QgsUnitTypes.LayoutMillimeters,
        )
    )
    layout.addLayoutItem(north)

# Panel informativo con marco propio y tipografía dimensionada para impresión.
info_x = 282
add_panel_box(info_x, 174, 130, 130)
add_label("SIMBOLOGÍA COMÚN", info_x + 6, 179, 118, 10, 13, True)
legend_items = [
    ("#2166AC", "Disminución fuerte  (≤ -1)"),
    ("#92C5DE", "Disminución moderada  (-1 a -0,5)"),
    ("#F7F7F7", "Cambio bajo o estabilidad  (-0,5 a 0,5)"),
    ("#F4A582", "Aumento moderado  (0,5 a 1)"),
    ("#B2182B", "Aumento fuerte  (≥ 1)"),
]
legend_y = [193, 205, 217, 229, 241]
for (color, label), yy in zip(legend_items, legend_y):
    add_swatch(color, info_x + 7, yy, 12, 6)
    add_label(label, info_x + 24, yy - 0.5, 99, 8, 9)

add_label(
    "LECTURA DEL MAPA\n"
    "Rojo: aumento relativo del BSI. Azul: disminución. Blanco: cambio bajo.\n"
    "Los resultados orientan la revisión territorial y no atribuyen causalidad minera por sí solos.",
    info_x + 7, 255, 116, 18, 9, False, "#37474F"
)
add_label(
    "WGS 84 / UTM 19S (EPSG:32719) | Landsat C2 L2 | Resolución espacial: 30 m | "
    "Ventana estacional: abril–junio | Elaboración propia, 2026",
    info_x + 7, 283, 116, 10, 8, False, "#455A64"
)

project.write()
project.setDirty(False)

OUTPUTS.mkdir(parents=True, exist_ok=True)
exporter = QgsLayoutExporter(layout)
pdf_path = OUTPUTS / "lamina_03_comparacion_temporal_cambio_bsi_2005_2025.pdf"
png_path = OUTPUTS / "lamina_03_comparacion_temporal_cambio_bsi_2005_2025.png"
render_flag = QgsLayoutRenderContext.FlagDisableTiledRasterLayerRenders
pdf_settings = QgsLayoutExporter.PdfExportSettings()
pdf_settings.rasterizeWholeImage = True
pdf_settings.flags = pdf_settings.flags | render_flag
pdf_result = exporter.exportToPdf(str(pdf_path), pdf_settings)
image_settings = QgsLayoutExporter.ImageExportSettings()
image_settings.dpi = 220
image_settings.flags = image_settings.flags | render_flag
png_result = exporter.exportToImage(str(png_path), image_settings)

iface.openLayoutDesigner(layout)
print("Lámina comparativa creada:", pdf_path)
print("Resultados de exportación PDF/PNG:", pdf_result, png_result)
