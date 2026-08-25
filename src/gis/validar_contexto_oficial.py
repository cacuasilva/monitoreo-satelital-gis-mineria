"""Verifica la relación espacial entre el AOI y cartografía oficial de contexto.

El script se ejecuta con el entorno Python incluido en QGIS. Cada fuente se
reproyecta temporalmente al CRS del AOI antes de calcular intersecciones y
distancias; no modifica los archivos originales.
"""

from pathlib import Path

from qgis.core import (
    QgsApplication,
    QgsCoordinateTransform,
    QgsGeometry,
    QgsProject,
    QgsVectorLayer,
)


RAIZ = Path(__file__).resolve().parents[2]
AOI = RAIZ / "data" / "aoi" / "aoi_dgm.geojson"
CONTEXTO = RAIZ / "data" / "raw" / "contexto_oficial"

FUENTES = {
    "Red vial MOP Antofagasta 2026": (
        CONTEXTO / "Red_Vial_Chile_Antofagasta_2026" / "doc.kml"
    ),
    "Cuencas BNA DGA": (
        CONTEXTO / "DGA_Cuencas_BNA" / "Cuencas_BNA" / "Cuencas_BNA.shp"
    ),
    "Acuíferos protegidos DGA": (
        CONTEXTO
        / "DGA_Acuiferos_Vegas_Protegidas"
        / "Acuiferos_y_Vegas_Protegidas"
        / "Acuiferos_Protegidos_Vegas_y_Bofedales.shp"
    ),
    "Vegas protegidas DGA": (
        CONTEXTO
        / "DGA_Acuiferos_Vegas_Protegidas"
        / "Acuiferos_y_Vegas_Protegidas"
        / "Vegas_Protegidas.shp"
    ),
}


def cargar_vector(ruta: Path, nombre: str) -> QgsVectorLayer:
    capa = QgsVectorLayer(str(ruta), nombre, "ogr")
    if not capa.isValid():
        raise RuntimeError(f"No fue posible abrir: {ruta}")
    return capa


def main() -> None:
    aoi = cargar_vector(AOI, "AOI DGM")
    geometria_aoi = QgsGeometry.unaryUnion(
        [entidad.geometry() for entidad in aoi.getFeatures()]
    )

    print(f"CRS de análisis: {aoi.crs().authid()}")
    for nombre, ruta in FUENTES.items():
        capa = cargar_vector(ruta, nombre)
        transformar = QgsCoordinateTransform(
            capa.crs(), aoi.crs(), QgsProject.instance()
        )
        geometrias = []
        for entidad in capa.getFeatures():
            geometria = entidad.geometry()
            geometria.transform(transformar)
            geometrias.append(geometria)

        intersecciones = sum(
            geometria.intersects(geometria_aoi) for geometria in geometrias
        )
        distancia_minima = min(
            (geometria.distance(geometria_aoi) for geometria in geometrias),
            default=float("nan"),
        )
        print(
            f"{nombre}: {capa.featureCount()} entidades; "
            f"{intersecciones} intersectan el AOI; "
            f"distancia mínima {distancia_minima / 1000:.2f} km"
        )


if __name__ == "__main__":
    aplicacion_qgis = QgsApplication.instance()
    aplicacion_propia = aplicacion_qgis is None
    if aplicacion_propia:
        aplicacion_qgis = QgsApplication([], False)
        aplicacion_qgis.initQgis()
    try:
        main()
    finally:
        if aplicacion_propia:
            aplicacion_qgis.exitQgis()
