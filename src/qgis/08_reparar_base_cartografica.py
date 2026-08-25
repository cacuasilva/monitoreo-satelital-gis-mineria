from osgeo import gdal
import numpy as np
from pathlib import Path

gdal.UseExceptions()

ROOT = Path(__file__).resolve().parents[2]
source = ROOT / "data" / "results" / "landsat_2025_base_cartografica.tif"
target = ROOT / "data" / "results" / "landsat_2025_base_cartografica_corregida.tif"

src = gdal.Open(str(source))
driver = gdal.GetDriverByName("GTiff")
dst = driver.CreateCopy(str(target), src, strict=0, options=["TILED=NO", "COMPRESS=LZW", "BIGTIFF=IF_SAFER"])

repaired_columns = set()
repaired_rows = set()

for band_number in range(1, src.RasterCount + 1):
    source_band = src.GetRasterBand(band_number)
    target_band = dst.GetRasterBand(band_number)
    array = source_band.ReadAsArray()
    nodata = source_band.GetNoDataValue()
    finite = np.isfinite(array)
    if nodata is not None:
        finite &= array != nodata

    bad_columns = np.where(finite.sum(axis=0) < array.shape[0] * 0.05)[0]
    bad_rows = np.where(finite.sum(axis=1) < array.shape[1] * 0.05)[0]

    for column in bad_columns:
        if 0 < column < array.shape[1] - 1:
            left = array[:, column - 1]
            right = array[:, column + 1]
            replacement = np.nanmean(np.stack([left, right]), axis=0)
            mask = ~finite[:, column]
            array[mask, column] = replacement[mask]
            repaired_columns.add(int(column))

    for row in bad_rows:
        if 0 < row < array.shape[0] - 1:
            upper = array[row - 1, :]
            lower = array[row + 1, :]
            replacement = np.nanmean(np.stack([upper, lower]), axis=0)
            mask = ~finite[row, :]
            array[row, mask] = replacement[mask]
            repaired_rows.add(int(row))

    target_band.WriteArray(array)
    target_band.SetDescription(source_band.GetDescription())
    target_band.SetNoDataValue(nodata)

dst.SetMetadataItem(
    "CARTOGRAPHIC_REPAIR",
    "Interpolacion lineal exclusiva para costuras NaN de exportacion; no usar como raster analitico",
)
dst.FlushCache()
dst = None
src = None

print("Columnas reparadas:", sorted(repaired_columns))
print("Filas reparadas:", sorted(repaired_rows))
print("Copia cartografica creada:", target)
