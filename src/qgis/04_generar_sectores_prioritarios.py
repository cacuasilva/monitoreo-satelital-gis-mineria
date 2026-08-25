"""Genera sectores exploratorios de cambio BSI para revisión cartográfica.

El procedimiento no modifica los rásteres originales. Clasifica únicamente
aumentos moderados (0,5 a <1) y fuertes (>=1), elimina agrupaciones menores
a 12 píxeles y conserva polígonos con al menos una hectárea.
"""

from pathlib import Path
import csv
import math

import processing
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor
from qgis.core import (
    QgsCoordinateTransform,
    QgsFeature,
    QgsField,
    QgsFillSymbol,
    QgsGeometry,
    QgsPointXY,
    QgsProject,
    QgsRasterLayer,
    QgsRendererCategory,
    QgsCategorizedSymbolRenderer,
    QgsCoordinateReferenceSystem,
    QgsVectorFileWriter,
    QgsVectorLayer,
)


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "Proyecto_Monitoreo_Satelital_DGM_intervalos_4_anios"
RESULTS = ROOT / "data" / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

GPKG = RESULTS / "sectores_prioritarios_bsi.gpkg"
CSV_PATH = RESULTS / "resumen_sectores_prioritarios.csv"
MIN_PIXELS = 12
MIN_AREA_M2 = 10_000.0
REFERENCE_LON_LAT = QgsPointXY(-68.799722, -23.426111)

INTERVALS = {
    "2017-2021": DATA / "cambio_bsi_relativo_2017_2021.tif",
    "2021-2025": DATA / "cambio_bsi_relativo_2021_2025.tif",
}


def classify_and_polygonize(period, raster_path):
    raster = QgsRasterLayer(str(raster_path), "cambio")
    if not raster.isValid():
        raise RuntimeError(f"No fue posible abrir {raster_path}")

    classified = processing.run(
        "qgis:rastercalculator",
        {
            "EXPRESSION": '(\"cambio@1\" >= 0.5) * 4 + (\"cambio@1\" >= 1.0) * 1',
            "LAYERS": [raster],
            "CELLSIZE": raster.rasterUnitsPerPixelX(),
            "EXTENT": raster.extent(),
            "CRS": raster.crs(),
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]

    sieved = processing.run(
        "gdal:sieve",
        {
            "INPUT": classified,
            "THRESHOLD": MIN_PIXELS,
            "EIGHT_CONNECTEDNESS": True,
            "NO_MASK": False,
            "MASK_LAYER": None,
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]

    polygons = processing.run(
        "gdal:polygonize",
        {
            "INPUT": sieved,
            "BAND": 1,
            "FIELD": "clase",
            "EIGHT_CONNECTEDNESS": True,
            "EXTRA": "",
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]

    selected = processing.run(
        "native:extractbyexpression",
        {
            "INPUT": polygons,
            "EXPRESSION": f'\"clase\" IN (4, 5) AND area($geometry) >= {MIN_AREA_M2}',
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
    )["OUTPUT"]

    layer = QgsVectorLayer(selected, f"Sectores prioritarios {period}", "ogr")
    if not layer.isValid():
        raise RuntimeError(f"No se pudo crear la capa vectorial de {period}")

    provider = layer.dataProvider()
    provider.addAttributes(
        [
            QgsField("periodo", QVariant.String, len=9),
            QgsField("magnitud", QVariant.String, len=24),
            QgsField("area_ha", QVariant.Double, len=14, prec=2),
            QgsField("dist_km", QVariant.Double, len=14, prec=2),
            QgsField("zona", QVariant.String, len=30),
            QgsField("prioridad", QVariant.String, len=14),
        ]
    )
    layer.updateFields()

    transform = QgsCoordinateTransform(
        QgsCoordinateReferenceSystem("EPSG:4326"), layer.crs(), QgsProject.instance()
    )
    reference = transform.transform(REFERENCE_LON_LAT)

    idx = {name: layer.fields().indexFromName(name) for name in [
        "periodo", "magnitud", "area_ha", "dist_km", "zona", "prioridad"
    ]}

    layer.startEditing()
    for feature in layer.getFeatures():
        area_ha = feature.geometry().area() / 10_000.0
        centroid = feature.geometry().centroid().asPoint()
        distance_km = math.hypot(centroid.x() - reference.x(), centroid.y() - reference.y()) / 1000.0
        magnitude = "Aumento fuerte" if feature["clase"] == 5 else "Aumento moderado"
        if distance_km <= 5:
            zone = "Zona central 0-5 km"
        elif distance_km <= 15:
            zone = "Contexto 5-15 km"
        else:
            zone = "Exterior >15 km"

        if feature["clase"] == 5 and (distance_km <= 5 or area_ha >= 5):
            priority = "Alta"
        elif feature["clase"] == 5 or distance_km <= 5:
            priority = "Media"
        else:
            priority = "Exploratoria"

        layer.changeAttributeValue(feature.id(), idx["periodo"], period)
        layer.changeAttributeValue(feature.id(), idx["magnitud"], magnitude)
        layer.changeAttributeValue(feature.id(), idx["area_ha"], round(area_ha, 2))
        layer.changeAttributeValue(feature.id(), idx["dist_km"], round(distance_km, 2))
        layer.changeAttributeValue(feature.id(), idx["zona"], zone)
        layer.changeAttributeValue(feature.id(), idx["prioridad"], priority)
    layer.commitChanges()
    return layer


def save_to_geopackage(layer, layer_name, overwrite_file):
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "GPKG"
    options.layerName = layer_name
    options.fileEncoding = "UTF-8"
    options.actionOnExistingFile = (
        QgsVectorFileWriter.CreateOrOverwriteFile
        if overwrite_file
        else QgsVectorFileWriter.CreateOrOverwriteLayer
    )
    result = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, str(GPKG), QgsProject.instance().transformContext(), options
    )
    if result[0] != QgsVectorFileWriter.NoError:
        raise RuntimeError(f"Error al guardar {layer_name}: {result}")


def apply_style(layer):
    categories = []
    for value, label, color in [
        (4, "Aumento moderado", "#fdae61"),
        (5, "Aumento fuerte", "#d7191c"),
    ]:
        symbol = QgsFillSymbol.createSimple(
            {
                "color": f"{color}70",
                "outline_color": color,
                "outline_width": "0.6",
            }
        )
        categories.append(QgsRendererCategory(value, symbol, label))
    layer.setRenderer(QgsCategorizedSymbolRenderer("clase", categories))
    layer.setOpacity(0.75)
    layer.triggerRepaint()


if GPKG.exists():
    raise RuntimeError(
        f"El archivo {GPKG.name} ya existe. Se detuvo el proceso para no sobrescribir resultados previos."
    )

created = {}
for index, (period, raster_path) in enumerate(INTERVALS.items()):
    print(f"Procesando sectores prioritarios {period}...")
    temp_layer = classify_and_polygonize(period, raster_path)
    layer_name = f"sectores_{period.replace('-', '_')}"
    save_to_geopackage(temp_layer, layer_name, overwrite_file=(index == 0))
    created[period] = layer_name

project = QgsProject.instance()
root = project.layerTreeRoot()
old_group = root.findGroup("05 Sectores prioritarios (exploratorio)")
if old_group:
    root.removeChildNode(old_group)
group = root.addGroup("05 Sectores prioritarios (exploratorio)")

loaded = {}
for period, layer_name in created.items():
    uri = f"{GPKG}|layername={layer_name}"
    layer = QgsVectorLayer(uri, f"Sectores prioritarios {period}", "ogr")
    if not layer.isValid():
        raise RuntimeError(f"No fue posible cargar {layer_name}")
    apply_style(layer)
    project.addMapLayer(layer, False)
    group.addLayer(layer)
    loaded[period] = layer

with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.writer(handle, delimiter=";")
    writer.writerow(["periodo", "magnitud", "prioridad", "cantidad", "superficie_ha"])
    for period, layer in loaded.items():
        totals = {}
        for feature in layer.getFeatures():
            key = (feature["magnitud"], feature["prioridad"])
            count, area = totals.get(key, (0, 0.0))
            totals[key] = (count + 1, area + float(feature["area_ha"]))
        for (magnitude, priority), (count, area) in sorted(totals.items()):
            writer.writerow([period, magnitude, priority, count, round(area, 2)])

# Vista de inspección: composición reciente y polígonos recientes. Las demás
# capas permanecen disponibles, pero apagadas para evitar superposiciones.
for map_layer in project.mapLayers().values():
    node = root.findLayer(map_layer.id())
    if node:
        node.setItemVisibilityChecked(False)

for map_layer in project.mapLayers().values():
    node = root.findLayer(map_layer.id())
    if node and map_layer.name() in {
        "Landsat 2025 - abril a junio",
        "Sectores prioritarios 2021-2025",
        "AOI DGM",
        "Punto de referencia DGM",
    }:
        node.setItemVisibilityChecked(True)

group.setExpanded(True)
project.write()
print(f"GeoPackage creado: {GPKG}")
print(f"Resumen creado: {CSV_PATH}")
for period, layer in loaded.items():
    print(f"{period}: {layer.featureCount()} sectores >= 1 ha")
print("Proceso finalizado. La prioridad es exploratoria y requiere validación temática o de terreno.")
