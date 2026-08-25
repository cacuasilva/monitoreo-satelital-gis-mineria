"""Carga y simboliza el GeoPackage de sectores prioritarios en QGIS."""

from pathlib import Path

from qgis.core import (
    QgsCategorizedSymbolRenderer,
    QgsFillSymbol,
    QgsProject,
    QgsRendererCategory,
    QgsVectorLayer,
)


ROOT = Path(__file__).resolve().parents[2]
GPKG = ROOT / "data" / "results" / "sectores_prioritarios_bsi.gpkg"
GROUP_NAME = "05 Sectores prioritarios (exploratorio)"

project = QgsProject.instance()
tree = project.layerTreeRoot()

old_group = tree.findGroup(GROUP_NAME)
if old_group:
    layer_ids = [node.layerId() for node in old_group.findLayers()]
    for layer_id in layer_ids:
        project.removeMapLayer(layer_id)
    tree.removeChildNode(old_group)

group = tree.addGroup(GROUP_NAME)

categories = []
for value, label, fill, outline in [
    ("Alta", "Prioridad alta", "#d7191c55", "#b2182b"),
    ("Media", "Prioridad media", "#fdae6155", "#ef8a62"),
    ("Exploratoria", "Revisión exploratoria", "#ffffbf33", "#d8b365"),
]:
    symbol = QgsFillSymbol.createSimple(
        {
            "color": fill,
            "outline_color": outline,
            "outline_width": "0.45",
        }
    )
    categories.append(QgsRendererCategory(value, symbol, label))

loaded = {}
for period in ("2017_2021", "2021_2025"):
    uri = f"{GPKG}|layername=sectores_{period}"
    display_period = period.replace("_", "-")
    layer = QgsVectorLayer(uri, f"Sectores prioritarios {display_period}", "ogr")
    if not layer.isValid():
        raise RuntimeError(f"No fue posible cargar sectores_{period}")
    layer.setRenderer(QgsCategorizedSymbolRenderer("prioridad", categories))
    project.addMapLayer(layer, False)
    node = group.addLayer(layer)
    node.setItemVisibilityChecked(display_period == "2021-2025")
    loaded[display_period] = layer

group.setExpanded(True)
iface.mapCanvas().setExtent(loaded["2021-2025"].extent())
iface.mapCanvas().refresh()
project.write()

print("Sectores prioritarios cargados y simbolizados.")
print("Visible: 2021-2025. Disponible: 2017-2021.")
print("Interpretación exploratoria: no atribuye causalidad minera por sí sola.")
