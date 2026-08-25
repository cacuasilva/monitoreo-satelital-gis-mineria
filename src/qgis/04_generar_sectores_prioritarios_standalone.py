"""Genera polígonos exploratorios de aumentos BSI sin abrir QGIS.

Entradas: cambios BSI 2017-2021 y 2021-2025.
Salida: GeoPackage con parches de al menos 1 ha y resumen CSV.

La clasificación es una herramienta de priorización. No demuestra por sí sola
que el cambio haya sido causado por actividad minera.
"""

from collections import defaultdict
from pathlib import Path
import csv
import math

import numpy as np
from osgeo import gdal, ogr, osr


gdal.UseExceptions()

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "Proyecto_Monitoreo_Satelital_DGM_intervalos_4_anios"
RESULTS = ROOT / "data" / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

OUTPUT_GPKG = RESULTS / "sectores_prioritarios_bsi.gpkg"
OUTPUT_CSV = RESULTS / "resumen_sectores_prioritarios.csv"
MIN_AREA_M2 = 10_000.0
REFERENCE_LON = -68.799722
REFERENCE_LAT = -23.426111

INTERVALS = {
    "2017-2021": DATA / "cambio_bsi_relativo_2017_2021.tif",
    "2021-2025": DATA / "cambio_bsi_relativo_2021_2025.tif",
}


def reference_in_target_crs(target_srs):
    geographic = osr.SpatialReference()
    geographic.ImportFromEPSG(4326)
    geographic.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    target = target_srs.Clone()
    target.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    transform = osr.CoordinateTransformation(geographic, target)
    x, y, _ = transform.TransformPoint(REFERENCE_LON, REFERENCE_LAT)
    return x, y


def create_classified_raster(source):
    band = source.GetRasterBand(1)
    values = band.ReadAsArray().astype(np.float32)
    nodata = band.GetNoDataValue()
    valid = np.isfinite(values)
    if nodata is not None:
        valid &= values != nodata

    classified = np.zeros(values.shape, dtype=np.uint8)
    classified[valid & (values >= 0.5) & (values < 1.0)] = 4
    classified[valid & (values >= 1.0)] = 5

    memory = gdal.GetDriverByName("MEM").Create(
        "", source.RasterXSize, source.RasterYSize, 1, gdal.GDT_Byte
    )
    memory.SetGeoTransform(source.GetGeoTransform())
    memory.SetProjection(source.GetProjection())
    out_band = memory.GetRasterBand(1)
    out_band.WriteArray(classified)
    out_band.SetNoDataValue(0)
    out_band.FlushCache()
    return memory


def polygonize_to_memory(classified, spatial_ref):
    datasource = ogr.GetDriverByName("Memory").CreateDataSource("")
    layer = datasource.CreateLayer("parches", spatial_ref, ogr.wkbPolygon)
    layer.CreateField(ogr.FieldDefn("clase", ogr.OFTInteger))
    band = classified.GetRasterBand(1)
    gdal.Polygonize(band, band.GetMaskBand(), layer, 0, ["8CONNECTED=8"])
    return datasource, layer


def create_output_layer(datasource, name, spatial_ref):
    layer = datasource.CreateLayer(name, spatial_ref, ogr.wkbMultiPolygon)
    fields = [
        ("id_sector", ogr.OFTInteger),
        ("periodo", ogr.OFTString),
        ("clase", ogr.OFTInteger),
        ("magnitud", ogr.OFTString),
        ("area_ha", ogr.OFTReal),
        ("dist_km", ogr.OFTReal),
        ("zona", ogr.OFTString),
        ("prioridad", ogr.OFTString),
    ]
    for field_name, field_type in fields:
        definition = ogr.FieldDefn(field_name, field_type)
        if field_type == ogr.OFTReal:
            definition.SetWidth(14)
            definition.SetPrecision(2)
        layer.CreateField(definition)
    return layer


def classify_zone(distance_km):
    if distance_km <= 5:
        return "Zona central 0-5 km"
    if distance_km <= 15:
        return "Contexto 5-15 km"
    return "Exterior >15 km"


def classify_priority(class_code, area_ha, distance_km):
    if class_code == 5 and (distance_km <= 5 or area_ha >= 5):
        return "Alta"
    if class_code == 5 or distance_km <= 5:
        return "Media"
    return "Exploratoria"


if OUTPUT_GPKG.exists():
    raise RuntimeError(
        f"Ya existe {OUTPUT_GPKG}. Se detuvo el proceso para no sobrescribir resultados."
    )

driver = ogr.GetDriverByName("GPKG")
output = driver.CreateDataSource(str(OUTPUT_GPKG))
if output is None:
    raise RuntimeError(f"No fue posible crear {OUTPUT_GPKG}")

summary = defaultdict(lambda: [0, 0.0])

for period, raster_path in INTERVALS.items():
    print(f"Procesando {period}: {raster_path.name}")
    source = gdal.Open(str(raster_path), gdal.GA_ReadOnly)
    if source is None:
        raise RuntimeError(f"No fue posible abrir {raster_path}")

    spatial_ref = osr.SpatialReference(wkt=source.GetProjection())
    ref_x, ref_y = reference_in_target_crs(spatial_ref)
    classified = create_classified_raster(source)
    memory_ds, memory_layer = polygonize_to_memory(classified, spatial_ref)
    layer_name = f"sectores_{period.replace('-', '_')}"
    target = create_output_layer(output, layer_name, spatial_ref)
    target_definition = target.GetLayerDefn()

    sector_id = 0
    for source_feature in memory_layer:
        class_code = source_feature.GetField("clase")
        if class_code not in (4, 5):
            continue
        geometry = source_feature.GetGeometryRef()
        if geometry is None:
            continue
        area_m2 = geometry.GetArea()
        if area_m2 < MIN_AREA_M2:
            continue

        area_ha = area_m2 / 10_000.0
        centroid = geometry.Centroid()
        distance_km = math.hypot(centroid.GetX() - ref_x, centroid.GetY() - ref_y) / 1000.0
        magnitude = "Aumento fuerte" if class_code == 5 else "Aumento moderado"
        zone = classify_zone(distance_km)
        priority = classify_priority(class_code, area_ha, distance_km)

        sector_id += 1
        feature = ogr.Feature(target_definition)
        feature.SetField("id_sector", sector_id)
        feature.SetField("periodo", period)
        feature.SetField("clase", class_code)
        feature.SetField("magnitud", magnitude)
        feature.SetField("area_ha", round(area_ha, 2))
        feature.SetField("dist_km", round(distance_km, 2))
        feature.SetField("zona", zone)
        feature.SetField("prioridad", priority)
        multi = ogr.ForceToMultiPolygon(geometry.Clone())
        feature.SetGeometry(multi)
        target.CreateFeature(feature)
        feature = None

        key = (period, magnitude, priority)
        summary[key][0] += 1
        summary[key][1] += area_ha

    print(f"  {sector_id} sectores de al menos 1 ha")
    target.SyncToDisk()
    memory_layer = None
    memory_ds = None
    classified = None
    source = None

output = None

with OUTPUT_CSV.open("w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.writer(handle, delimiter=";")
    writer.writerow(["periodo", "magnitud", "prioridad", "cantidad", "superficie_ha"])
    for (period, magnitude, priority), (count, area_ha) in sorted(summary.items()):
        writer.writerow([period, magnitude, priority, count, round(area_ha, 2)])

print(f"GeoPackage creado: {OUTPUT_GPKG}")
print(f"Resumen creado: {OUTPUT_CSV}")
print("Resultado exploratorio: requiere interpretación visual y validación temática.")
