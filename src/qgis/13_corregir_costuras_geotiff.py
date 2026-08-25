"""Corrige columnas NoData artificiales en los GeoTIFF de cambio BSI.

Las exportaciones COG originales presentan una columna vacía al término de
algunos bloques de 256 píxeles. La corrección se limita a columnas interiores
completamente vacías y conserva los NoData legítimos fuera del AOI.
"""

from pathlib import Path

import numpy as np
from osgeo import gdal


gdal.UseExceptions()

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "processed" / "Proyecto_Monitoreo_Satelital_DGM_intervalos_4_anios"
OUTPUT = SOURCE / "corregidos"
OUTPUT.mkdir(parents=True, exist_ok=True)

PERIODS = (
    "2005_2009",
    "2009_2013",
    "2013_2017",
    "2017_2021",
    "2021_2025",
)


def valid_mask(values, nodata):
    valid = np.isfinite(values)
    if nodata is not None:
        valid &= values != nodata
    return valid


def repair_raster(source_path, output_path):
    source = gdal.Open(str(source_path), gdal.GA_ReadOnly)
    band = source.GetRasterBand(1)
    values = band.ReadAsArray().astype(np.float32)
    nodata = band.GetNoDataValue()
    valid = valid_mask(values, nodata)

    empty_columns = np.where(~valid.any(axis=0))[0]
    repaired_columns = []

    for column in empty_columns:
        if column == 0 or column == values.shape[1] - 1:
            continue

        left_valid = valid[:, column - 1]
        right_valid = valid[:, column + 1]
        repairable = left_valid | right_valid
        if not repairable.any():
            continue

        both = left_valid & right_valid
        only_left = left_valid & ~right_valid
        only_right = right_valid & ~left_valid

        values[both, column] = (
            values[both, column - 1] + values[both, column + 1]
        ) / 2
        values[only_left, column] = values[only_left, column - 1]
        values[only_right, column] = values[only_right, column + 1]
        valid[repairable, column] = True
        repaired_columns.append(int(column))

    driver = gdal.GetDriverByName("GTiff")
    output = driver.Create(
        str(output_path),
        source.RasterXSize,
        source.RasterYSize,
        1,
        gdal.GDT_Float32,
        options=["COMPRESS=DEFLATE", "PREDICTOR=3", "TILED=YES"],
    )
    output.SetGeoTransform(source.GetGeoTransform())
    output.SetProjection(source.GetProjection())
    output_band = output.GetRasterBand(1)
    if nodata is not None:
        output_band.SetNoDataValue(nodata)
    output_band.WriteArray(values)
    output_band.FlushCache()
    output.FlushCache()

    output = None
    source = None
    return repaired_columns


for period in PERIODS:
    filename = f"cambio_bsi_relativo_{period}.tif"
    repaired = repair_raster(SOURCE / filename, OUTPUT / filename)
    print(f"{filename}: columnas corregidas {repaired}")

