"""Actualiza el proyecto QGIS con la serie Landsat 2005-2025.

Este script se ejecuta desde la consola Python de QGIS. Organiza las capas,
aplica una simbología comparable y guarda el proyecto sin modificar los
GeoTIFF originales.
"""

from pathlib import Path

from qgis.PyQt.QtGui import QColor
from qgis.core import (
    QgsColorRampShader,
    QgsContrastEnhancement,
    QgsFillSymbol,
    QgsLineSymbol,
    QgsMarkerSymbol,
    QgsMultiBandColorRenderer,
    QgsProject,
    QgsRasterLayer,
    QgsRasterShader,
    QgsSingleBandPseudoColorRenderer,
    QgsSingleSymbolRenderer,
    QgsVectorLayer,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA = PROJECT_ROOT / "data" / "processed" / "Proyecto_Monitoreo_Satelital_DGM_intervalos_4_anios"
AOI = DATA / "aoi_dgm_serie_temporal.geojson"
POINT = PROJECT_ROOT / "data" / "aoi" / "punto_referencia_dgm.geojson"
PROJECT_FILE = PROJECT_ROOT / "qgis" / "Monitoreo_Satelital_DGM.qgz"

YEARS = [2005, 2009, 2013, 2017, 2021, 2025]
INTERVALS = [(2005, 2009), (2009, 2013), (2013, 2017), (2017, 2021), (2021, 2025)]


def add_checked(group, layer, checked=False):
    QgsProject.instance().addMapLayer(layer, False)
    node = group.addLayer(layer)
    node.setItemVisibilityChecked(checked)
    return layer


def validate(layer, path):
    if not layer.isValid():
        raise RuntimeError(f"No se pudo cargar: {path}")


def style_rgb(layer):
    provider = layer.dataProvider()
    renderer = QgsMultiBandColorRenderer(provider, 3, 2, 1)
    for band, setter in [(3, renderer.setRedContrastEnhancement),
                         (2, renderer.setGreenContrastEnhancement),
                         (1, renderer.setBlueContrastEnhancement)]:
        stats = provider.bandStatistics(band)
        enhancement = QgsContrastEnhancement(provider.dataType(band))
        enhancement.setContrastEnhancementAlgorithm(
            QgsContrastEnhancement.StretchToMinimumMaximum, True
        )
        enhancement.setMinimumValue(stats.minimumValue)
        enhancement.setMaximumValue(stats.maximumValue)
        setter(enhancement)
    layer.setRenderer(renderer)
    layer.setOpacity(1.0)
    layer.triggerRepaint()


def pseudocolor(layer, minimum, maximum, items):
    ramp = QgsColorRampShader()
    ramp.setColorRampType(QgsColorRampShader.Interpolated)
    ramp.setColorRampItemList([
        QgsColorRampShader.ColorRampItem(value, QColor(color), label)
        for value, color, label in items
    ])
    shader = QgsRasterShader()
    shader.setRasterShaderFunction(ramp)
    renderer = QgsSingleBandPseudoColorRenderer(
        layer.dataProvider(), 1, shader
    )
    renderer.setClassificationMin(minimum)
    renderer.setClassificationMax(maximum)
    layer.setRenderer(renderer)
    layer.triggerRepaint()


project = QgsProject.instance()
project.clear()
project.setCrs(project.crs().fromEpsgId(32719))
root = project.layerTreeRoot()

group_rgb = root.addGroup("01 Composiciones Landsat")
group_bsi = root.addGroup("02 BSI relativo")
group_change = root.addGroup("03 Cambio BSI - intervalos de 4 años")
group_base = root.addGroup("04 Cartografía y referencias")

for year in YEARS:
    path = DATA / f"landsat_composicion_{year}_abril_junio.tif"
    layer = QgsRasterLayer(str(path), f"Landsat {year} - abril-junio")
    validate(layer, path)
    style_rgb(layer)
    add_checked(group_rgb, layer, checked=(year == 2025))

for year in YEARS:
    path = DATA / f"bsi_relativo_{year}.tif"
    layer = QgsRasterLayer(str(path), f"BSI relativo {year}")
    validate(layer, path)
    pseudocolor(layer, -2, 2, [
        (-2, "#2166ac", "Menor respuesta relativa"),
        (0, "#f7f7f7", "Mediana anual"),
        (2, "#b2182b", "Mayor respuesta relativa"),
    ])
    add_checked(group_bsi, layer, checked=False)

for start, end in INTERVALS:
    path = DATA / f"cambio_bsi_relativo_{start}_{end}.tif"
    layer = QgsRasterLayer(str(path), f"Cambio BSI {start}-{end}")
    validate(layer, path)
    pseudocolor(layer, -1.2, 1.2, [
        (-1.2, "#2166ac", "Disminución"),
        (-0.5, "#92c5de", "Disminución moderada"),
        (0, "#f7f7f7", "Cambio bajo"),
        (0.5, "#f4a582", "Aumento moderado"),
        (1.2, "#b2182b", "Aumento"),
    ])
    add_checked(group_change, layer, checked=False)

aoi_layer = QgsVectorLayer(str(AOI), "AOI DGM - 895,06 km²", "ogr")
validate(aoi_layer, AOI)
aoi_symbol = QgsFillSymbol.createSimple({
    "color": "255,255,255,0",
    "outline_color": "220,30,30,255",
    "outline_width": "0.7",
})
aoi_layer.setRenderer(QgsSingleSymbolRenderer(aoi_symbol))
add_checked(group_base, aoi_layer, checked=True)

if POINT.exists():
    point_layer = QgsVectorLayer(str(POINT), "Punto de referencia DGM", "ogr")
    validate(point_layer, POINT)
    point_symbol = QgsMarkerSymbol.createSimple({
        "name": "circle",
        "color": "30,110,190,255",
        "outline_color": "255,255,255,255",
        "outline_width": "0.5",
        "size": "3.2",
    })
    point_layer.setRenderer(QgsSingleSymbolRenderer(point_symbol))
    add_checked(group_base, point_layer, checked=True)

osm = QgsRasterLayer(
    "type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0",
    "OpenStreetMap",
    "wms",
)
if osm.isValid():
    add_checked(group_base, osm, checked=True)

group_rgb.setExpanded(True)
group_bsi.setExpanded(False)
group_change.setExpanded(False)
group_base.setExpanded(False)

project.write(str(PROJECT_FILE))
iface.mapCanvas().setDestinationCrs(project.crs())
iface.setActiveLayer(aoi_layer)
iface.zoomToActiveLayer()
iface.mapCanvas().refresh()
iface.messageBar().pushSuccess(
    "Serie temporal actualizada",
    "Se cargaron 17 rásteres y el AOI; el proyecto quedó guardado.",
)

print("Proyecto actualizado:", PROJECT_FILE)
print("Capas cargadas:", project.count())
