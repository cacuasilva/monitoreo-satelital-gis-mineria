"""Estadísticas espaciales exploratorias del cambio de BSI relativo.

Este script se ejecuta desde la consola Python de QGIS. Resume la superficie
por clase de cambio y por distancia al punto de referencia de DGM.

Las categorías representan magnitud de cambio espectral relativo. No deben
interpretarse automáticamente como expansión minera o impacto ambiental.
"""

from pathlib import Path
import csv

import numpy as np
from osgeo import gdal, osr


REPO = Path(__file__).resolve().parents[2]
DATA_DIR = (
    REPO
    / "data"
    / "processed"
    / "Proyecto_Monitoreo_Satelital_DGM_intervalos_4_anios"
)
OUTPUT_DIR = REPO / "data" / "results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REFERENCE_LONGITUDE = -68.799722
REFERENCE_LATITUDE = -23.426111

RASTERS = {
    "2005-2009": DATA_DIR / "cambio_bsi_relativo_2005_2009.tif",
    "2009-2013": DATA_DIR / "cambio_bsi_relativo_2009_2013.tif",
    "2013-2017": DATA_DIR / "cambio_bsi_relativo_2013_2017.tif",
    "2017-2021": DATA_DIR / "cambio_bsi_relativo_2017_2021.tif",
    "2021-2025": DATA_DIR / "cambio_bsi_relativo_2021_2025.tif",
}

CLASSES = [
    (1, "Disminución fuerte", None, -1.0),
    (2, "Disminución moderada", -1.0, -0.5),
    (3, "Cambio bajo o estabilidad relativa", -0.5, 0.5),
    (4, "Aumento moderado", 0.5, 1.0),
    (5, "Aumento fuerte", 1.0, None),
]

ZONES = [
    ("central_0_5_km", "Zona analítica central (0-5 km)", 0, 5_000),
    ("contexto_5_15_km", "Contexto territorial (5-15 km)", 5_000, 15_000),
    (
        "exterior_buffer_dentro_aoi",
        "Exterior del buffer dentro del AOI (>15 km)",
        15_000,
        None,
    ),
]


def projected_reference(dataset):
    """Transforma el punto de referencia desde WGS84 al CRS del ráster."""
    source = osr.SpatialReference()
    source.ImportFromEPSG(4326)
    source.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

    target = osr.SpatialReference()
    target.ImportFromWkt(dataset.GetProjection())
    target.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

    transform = osr.CoordinateTransformation(source, target)
    x, y, _ = transform.TransformPoint(REFERENCE_LONGITUDE, REFERENCE_LATITUDE)
    return x, y


def classify(values):
    """Asigna cinco clases usando unidades de BSI relativo normalizado."""
    result = np.full(values.shape, 0, dtype=np.uint8)
    result[values <= -1.0] = 1
    result[(values > -1.0) & (values < -0.5)] = 2
    result[(values >= -0.5) & (values <= 0.5)] = 3
    result[(values > 0.5) & (values < 1.0)] = 4
    result[values >= 1.0] = 5
    return result


def zone_mask(distances, minimum, maximum):
    mask = distances >= minimum
    if maximum is not None:
        mask &= distances < maximum
    return mask


summary_rows = []
class_rows = []
zone_rows = []

for period, raster_path in RASTERS.items():
    dataset = gdal.Open(str(raster_path), gdal.GA_ReadOnly)
    if dataset is None:
        raise RuntimeError(f"No fue posible abrir {raster_path}")

    band = dataset.GetRasterBand(1)
    array = band.ReadAsArray().astype(np.float64)
    nodata = band.GetNoDataValue()
    valid = np.isfinite(array)
    if nodata is not None:
        valid &= array != nodata

    transform = dataset.GetGeoTransform()
    pixel_area_km2 = abs(transform[1] * transform[5]) / 1_000_000
    valid_values = array[valid]
    classified = classify(array)

    summary_rows.append(
        {
            "periodo": period,
            "pixeles_validos": int(valid.sum()),
            "superficie_valida_km2": round(valid.sum() * pixel_area_km2, 4),
            "media": float(np.mean(valid_values)),
            "desviacion_estandar": float(np.std(valid_values)),
            "p02": float(np.percentile(valid_values, 2)),
            "mediana": float(np.median(valid_values)),
            "p98": float(np.percentile(valid_values, 98)),
        }
    )

    for code, label, lower, upper in CLASSES:
        count = int((valid & (classified == code)).sum())
        class_rows.append(
            {
                "periodo": period,
                "codigo_clase": code,
                "clase": label,
                "limite_inferior": "" if lower is None else lower,
                "limite_superior": "" if upper is None else upper,
                "pixeles": count,
                "superficie_km2": round(count * pixel_area_km2, 4),
                "porcentaje_superficie_valida": round(100 * count / valid.sum(), 4),
            }
        )

    rows, cols = np.indices(array.shape)
    x = transform[0] + (cols + 0.5) * transform[1]
    y = transform[3] + (rows + 0.5) * transform[5]
    ref_x, ref_y = projected_reference(dataset)
    distances = np.hypot(x - ref_x, y - ref_y)

    for zone_id, zone_label, minimum, maximum in ZONES:
        in_zone = valid & zone_mask(distances, minimum, maximum)
        zone_total = int(in_zone.sum())

        for code, class_label, _, _ in CLASSES:
            count = int((in_zone & (classified == code)).sum())
            zone_rows.append(
                {
                    "periodo": period,
                    "zona": zone_id,
                    "descripcion_zona": zone_label,
                    "codigo_clase": code,
                    "clase": class_label,
                    "pixeles": count,
                    "superficie_km2": round(count * pixel_area_km2, 4),
                    "porcentaje_zona_valida": (
                        round(100 * count / zone_total, 4) if zone_total else 0
                    ),
                }
            )

    dataset = None


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


write_csv(OUTPUT_DIR / "resumen_cambio_bsi.csv", summary_rows)
write_csv(OUTPUT_DIR / "superficie_clases_cambio_bsi.csv", class_rows)
write_csv(OUTPUT_DIR / "superficie_cambio_bsi_por_zona.csv", zone_rows)

print("Estadísticas espaciales calculadas correctamente")
for row in summary_rows:
    print(
        row["periodo"],
        "| superficie válida:",
        f'{row["superficie_valida_km2"]:.2f} km²',
        "| mediana:",
        f'{row["mediana"]:.4f}',
    )
