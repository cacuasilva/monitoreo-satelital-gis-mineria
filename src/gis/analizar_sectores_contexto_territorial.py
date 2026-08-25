"""Cuantifica la relación de los sectores BSI 2021-2025 con caminos y cuencas.

Se ejecuta desde la consola Python de QGIS. Genera una capa GeoPackage con
métricas por polígono y dos CSV: detalle y resumen por prioridad/proximidad.
Las superficies por franja se obtienen mediante intersección geométrica real.
"""

import csv
from collections import defaultdict
from pathlib import Path

from qgis.PyQt.QtCore import QVariant
from qgis.core import (
    QgsCoordinateTransform,
    QgsFeature,
    QgsField,
    QgsFields,
    QgsGeometry,
    QgsProject,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsWkbTypes,
)


proyecto = QgsProject.instance()
raiz_repo = Path(proyecto.fileName()).resolve().parents[1]
salida = raiz_repo / "data" / "processed" / "gis"
salida.mkdir(parents=True, exist_ok=True)


def obtener_capa(nombre):
    capas = proyecto.mapLayersByName(nombre)
    if not capas:
        raise RuntimeError(f"No se encontró la capa: {nombre}")
    return capas[0]


sectores = obtener_capa("Sectores prioritarios 2021-2025")
red_vial = obtener_capa("Red vial MOP — Antofagasta 2026")
cuencas = obtener_capa("Cuencas BNA — DGA")
crs_trabajo = sectores.crs()

if crs_trabajo.isGeographic():
    raise RuntimeError("La capa de sectores debe estar en un CRS proyectado para medir metros")

extension_analisis = QgsGeometry.fromRect(sectores.extent().buffered(1500))


def geometrias_transformadas(capa, recortar=None):
    transformar = QgsCoordinateTransform(capa.crs(), crs_trabajo, proyecto)
    resultado = []
    for entidad in capa.getFeatures():
        geometria = entidad.geometry()
        if geometria.isEmpty():
            continue
        geometria.transform(transformar)
        if recortar is not None:
            if not geometria.intersects(recortar):
                continue
            geometria = geometria.intersection(recortar)
        if not geometria.isEmpty():
            resultado.append((entidad, geometria))
    return resultado


tramos_viales = geometrias_transformadas(red_vial, extension_analisis)
if not tramos_viales:
    raise RuntimeError("La red vial no contiene geometrías en el entorno de análisis")
geometria_vial = QgsGeometry.unaryUnion([g for _, g in tramos_viales])
buffer_500 = geometria_vial.buffer(500, 8)
buffer_1000 = geometria_vial.buffer(1000, 8)

cuencas_locales = geometrias_transformadas(cuencas, extension_analisis)


def elegir_campo(capa, candidatos):
    disponibles = {campo.name().lower(): campo.name() for campo in capa.fields()}
    for candidato in candidatos:
        if candidato.lower() in disponibles:
            return disponibles[candidato.lower()]
    return None


campo_codigo = elegir_campo(
    cuencas, ["COD_CUEN", "COD_CUENCA", "CODIGO", "COD_BNA", "COD"]
)
campo_nombre = elegir_campo(
    cuencas, ["NOM_CUEN", "NOM_CUENCA", "NOMBRE", "NOM_BNA", "CUENCA"]
)

campos_salida = QgsFields(sectores.fields())
for campo in (
    QgsField("area_km2", QVariant.Double, len=18, prec=5),
    QgsField("dist_vial_m", QVariant.Double, len=18, prec=1),
    QgsField("franja_vial", QVariant.String, len=20),
    QgsField("km2_0_500", QVariant.Double, len=18, prec=5),
    QgsField("km2_500_1k", QVariant.Double, len=18, prec=5),
    QgsField("km2_mas_1k", QVariant.Double, len=18, prec=5),
    QgsField("cuenca_cod", QVariant.String, len=40),
    QgsField("cuenca_nom", QVariant.String, len=120),
):
    campos_salida.append(campo)

tipo_geometria = QgsWkbTypes.displayString(sectores.wkbType())
capa_resultado = QgsVectorLayer(
    f"{tipo_geometria}?crs={crs_trabajo.authid()}",
    "Sectores prioritarios 2021-2025 — métricas territoriales",
    "memory",
)
capa_resultado.dataProvider().addAttributes(campos_salida)
capa_resultado.updateFields()

detalle = []
resumen = defaultdict(
    lambda: {
        "fragmentos": 0,
        "area_km2": 0.0,
        "km2_0_500": 0.0,
        "km2_500_1k": 0.0,
        "km2_mas_1k": 0.0,
    }
)

for sector in sectores.getFeatures():
    geometria = sector.geometry()
    if geometria.isEmpty():
        continue
    area_m2 = geometria.area()
    if area_m2 <= 0:
        continue

    inter_500 = geometria.intersection(buffer_500).area()
    inter_1000 = geometria.intersection(buffer_1000).area()
    area_0_500 = max(0.0, min(area_m2, inter_500))
    area_500_1000 = max(0.0, min(area_m2, inter_1000) - area_0_500)
    area_mas_1000 = max(0.0, area_m2 - area_0_500 - area_500_1000)
    distancia = geometria.distance(geometria_vial)

    if distancia <= 500:
        franja = "0-500 m"
    elif distancia <= 1000:
        franja = "500-1000 m"
    else:
        franja = ">1000 m"

    mejor_cuenca = None
    mejor_area = 0.0
    for entidad_cuenca, geometria_cuenca in cuencas_locales:
        if not geometria.intersects(geometria_cuenca):
            continue
        area_inter = geometria.intersection(geometria_cuenca).area()
        if area_inter > mejor_area:
            mejor_area = area_inter
            mejor_cuenca = entidad_cuenca

    codigo = str(mejor_cuenca[campo_codigo]) if mejor_cuenca and campo_codigo else ""
    nombre = str(mejor_cuenca[campo_nombre]) if mejor_cuenca and campo_nombre else ""
    prioridad = str(sector["prioridad"] or "Sin clasificación")

    valores_metricas = [
        area_m2 / 1e6,
        distancia,
        franja,
        area_0_500 / 1e6,
        area_500_1000 / 1e6,
        area_mas_1000 / 1e6,
        codigo,
        nombre,
    ]
    nueva = QgsFeature(capa_resultado.fields())
    nueva.setGeometry(geometria)
    nueva.setAttributes(sector.attributes() + valores_metricas)
    capa_resultado.dataProvider().addFeature(nueva)

    fila = {
        "fid_origen": sector.id(),
        "prioridad": prioridad,
        "magnitud": str(sector["magnitud"] or ""),
        "zona": str(sector["zona"] or ""),
        "area_km2": area_m2 / 1e6,
        "dist_vial_m": distancia,
        "franja_vial": franja,
        "km2_0_500": area_0_500 / 1e6,
        "km2_500_1k": area_500_1000 / 1e6,
        "km2_mas_1k": area_mas_1000 / 1e6,
        "cuenca_cod": codigo,
        "cuenca_nom": nombre,
    }
    detalle.append(fila)
    acumulado = resumen[prioridad]
    acumulado["fragmentos"] += 1
    acumulado["area_km2"] += fila["area_km2"]
    acumulado["km2_0_500"] += fila["km2_0_500"]
    acumulado["km2_500_1k"] += fila["km2_500_1k"]
    acumulado["km2_mas_1k"] += fila["km2_mas_1k"]

capa_resultado.updateExtents()

ruta_gpkg = salida / "sectores_prioritarios_2021_2025_metricas.gpkg"
opciones = QgsVectorFileWriter.SaveVectorOptions()
opciones.driverName = "GPKG"
opciones.layerName = "sectores_metricas"
opciones.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile
resultado_escritura = QgsVectorFileWriter.writeAsVectorFormatV3(
    capa_resultado,
    str(ruta_gpkg),
    proyecto.transformContext(),
    opciones,
)
if resultado_escritura[0] != QgsVectorFileWriter.NoError:
    raise RuntimeError(f"Error al escribir GeoPackage: {resultado_escritura}")

ruta_detalle = salida / "sectores_prioritarios_2021_2025_metricas.csv"
with ruta_detalle.open("w", newline="", encoding="utf-8-sig") as archivo:
    escritor = csv.DictWriter(archivo, fieldnames=list(detalle[0]))
    escritor.writeheader()
    escritor.writerows(detalle)

ruta_resumen = salida / "resumen_prioridad_proximidad_vial_2021_2025.csv"
filas_resumen = []
for prioridad, valores in sorted(resumen.items()):
    total = valores["area_km2"]
    fila = {"prioridad": prioridad, **valores}
    for clave in ("km2_0_500", "km2_500_1k", "km2_mas_1k"):
        fila[f"pct_{clave.removeprefix('km2_')}"] = (
            100 * valores[clave] / total if total else 0.0
        )
    filas_resumen.append(fila)

with ruta_resumen.open("w", newline="", encoding="utf-8-sig") as archivo:
    escritor = csv.DictWriter(archivo, fieldnames=list(filas_resumen[0]))
    escritor.writeheader()
    escritor.writerows(filas_resumen)

# Cargar el resultado una sola vez en el proyecto, apagado por defecto.
for existente in proyecto.mapLayersByName(capa_resultado.name()):
    proyecto.removeMapLayer(existente.id())
capa_guardada = QgsVectorLayer(
    f"{ruta_gpkg}|layername=sectores_metricas", capa_resultado.name(), "ogr"
)
proyecto.addMapLayer(capa_guardada)
nodo = proyecto.layerTreeRoot().findLayer(capa_guardada.id())
nodo.setItemVisibilityChecked(False)
proyecto.write()

print(f"Sectores procesados: {len(detalle)}")
for fila in filas_resumen:
    print(
        f"{fila['prioridad']}: {fila['area_km2']:.2f} km² | "
        f"0-500 m {fila['pct_0_500']:.1f}% | "
        f"500-1000 m {fila['pct_500_1k']:.1f}% | "
        f">1000 m {fila['pct_mas_1k']:.1f}%"
    )
print(f"GeoPackage: {ruta_gpkg}")
print(f"CSV resumen: {ruta_resumen}")
