"""Ordena y simboliza la cartografía oficial cargada en el proyecto QGIS.

Debe ejecutarse desde la consola Python de QGIS. No modifica las fuentes
originales: solo cambia nombres, simbología, visibilidad y orden del proyecto.
"""

from pathlib import Path

from qgis.core import (
    QgsFillSymbol,
    QgsLineSymbol,
    QgsProject,
    QgsSingleSymbolRenderer,
)


proyecto = QgsProject.instance()
raiz = proyecto.layerTreeRoot()


def buscar_por_archivo(nombre_archivo):
    nombre_archivo = nombre_archivo.lower()
    for capa in proyecto.mapLayers().values():
        archivo = Path(capa.source().split("|")[0]).name.lower()
        if archivo == nombre_archivo:
            return capa
    raise RuntimeError(f"No se encontró la fuente: {nombre_archivo}")


red_vial = buscar_por_archivo("doc.kml")
cuencas = buscar_por_archivo("cuencas_bna.shp")
acuiferos = buscar_por_archivo("acuiferos_protegidos_vegas_y_bofedales.shp")
vegas = buscar_por_archivo("vegas_protegidas.shp")

red_vial.setName("Red vial MOP — Antofagasta 2026")
cuencas.setName("Cuencas BNA — DGA")
acuiferos.setName("Acuíferos protegidos — DGA")
vegas.setName("Vegas protegidas — DGA")

# La red vial aporta referencia territorial sin competir con el BSI.
red_vial.setRenderer(
    red_vial.renderer().clone()
)
if red_vial.geometryType() == 1:
    red_vial.setRenderer(
        QgsSingleSymbolRenderer(
            QgsLineSymbol.createSimple(
                {"color": "92,78,55,210", "width": "0.65", "line_style": "solid"}
            )
        )
    )

# Cuencas: contorno azul y relleno transparente para conservar la imagen base.
cuencas.renderer().setSymbol(
    QgsFillSymbol.createSimple(
        {
            "color": "0,0,0,0",
            "outline_color": "55,126,184,185",
            "outline_width": "0.75",
        }
    )
)

# Capas revisadas sin intersección: simbología preparada, apagadas por defecto.
acuiferos.renderer().setSymbol(
    QgsFillSymbol.createSimple(
        {
            "color": "39,174,96,35",
            "outline_color": "39,174,96,190",
            "outline_width": "0.65",
        }
    )
)
vegas.renderer().setSymbol(
    QgsFillSymbol.createSimple(
        {
            "color": "142,68,173,45",
            "outline_color": "142,68,173,200",
            "outline_width": "0.65",
        }
    )
)

nombre_grupo = "06 Contexto territorial oficial (validación)"
grupo = raiz.findGroup(nombre_grupo)
if grupo is None:
    grupo = raiz.insertGroup(0, nombre_grupo)

for capa, visible in (
    (red_vial, True),
    (cuencas, True),
    (acuiferos, False),
    (vegas, False),
):
    nodo_actual = raiz.findLayer(capa.id())
    if nodo_actual is not None and nodo_actual.parent() != grupo:
        clon = nodo_actual.clone()
        grupo.addChildNode(clon)
        nodo_actual.parent().removeChildNode(nodo_actual)
    nodo = raiz.findLayer(capa.id())
    nodo.setItemVisibilityChecked(visible)

grupo.setExpanded(True)
for capa in (red_vial, cuencas, acuiferos, vegas):
    capa.triggerRepaint()

proyecto.setDirty(True)
print("Contexto oficial organizado y simbolizado; proyecto pendiente de guardar.")
