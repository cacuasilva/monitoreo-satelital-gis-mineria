"""Muestra de inventario satelital con la API de Python de Earth Engine.

El área de interés es analítica y provisional. No representa un límite legal,
ambiental ni de propiedad minera.
"""

import ee


LONGITUD_REFERENCIA = -68.799722
LATITUD_REFERENCIA = -23.426111
RADIO_AOI_METROS = 15_000


def crear_aoi() -> tuple[ee.Geometry, ee.Geometry, ee.Geometry]:
    """Construye el punto, su buffer analítico y la envolvente rectangular."""
    punto = ee.Geometry.Point([LONGITUD_REFERENCIA, LATITUD_REFERENCIA])
    buffer_analitico = punto.buffer(RADIO_AOI_METROS)
    aoi = buffer_analitico.bounds()
    return punto, buffer_analitico, aoi


def resumir_coleccion(
    coleccion_id: str,
    aoi: ee.Geometry,
    fecha_inicial: str,
    fecha_final: str,
    campo_nubosidad: str,
) -> ee.Dictionary:
    """Resume disponibilidad y nubosidad declarada para un periodo."""
    coleccion = (
        ee.ImageCollection(coleccion_id)
        .filterBounds(aoi)
        .filterDate(fecha_inicial, fecha_final)
    )
    return ee.Dictionary(
        {
            "cantidad_imagenes": coleccion.size(),
            "nubosidad_declarada": coleccion.aggregate_array(campo_nubosidad),
        }
    )


def construir_inventario(aoi: ee.Geometry) -> dict[str, ee.Dictionary]:
    """Prepara una selección representativa del inventario multitemporal."""
    consultas = {
        "Landsat 5 - 2005": (
            "LANDSAT/LT05/C02/T1_L2",
            "2005-01-01",
            "2006-01-01",
            "CLOUD_COVER",
        ),
        "Landsat 5 - 2009": (
            "LANDSAT/LT05/C02/T1_L2",
            "2009-01-01",
            "2010-01-01",
            "CLOUD_COVER",
        ),
        "Landsat 8 - 2025": (
            "LANDSAT/LC08/C02/T1_L2",
            "2025-01-01",
            "2026-01-01",
            "CLOUD_COVER",
        ),
        "Landsat 9 - 2025": (
            "LANDSAT/LC09/C02/T1_L2",
            "2025-01-01",
            "2026-01-01",
            "CLOUD_COVER",
        ),
        "Sentinel-2 - 2025": (
            "COPERNICUS/S2_SR_HARMONIZED",
            "2025-01-01",
            "2026-01-01",
            "CLOUDY_PIXEL_PERCENTAGE",
        ),
    }
    return {
        nombre: resumir_coleccion(coleccion, aoi, inicio, fin, nubosidad)
        for nombre, (coleccion, inicio, fin, nubosidad) in consultas.items()
    }


def main() -> None:
    """Ejecuta la muestra una vez autenticada e inicializada Earth Engine."""
    punto, _, aoi = crear_aoi()
    inventario = construir_inventario(aoi)

    print("Punto de referencia:", punto.getInfo())
    print("Superficie aproximada del AOI (km²):", aoi.area(1).divide(1e6).getInfo())
    for nombre, resumen in inventario.items():
        print(nombre, resumen.getInfo())


if __name__ == "__main__":
    # La autenticación y ee.Initialize(project="...") se realizan fuera de esta
    # muestra para no incorporar credenciales ni configuraciones personales.
    main()
