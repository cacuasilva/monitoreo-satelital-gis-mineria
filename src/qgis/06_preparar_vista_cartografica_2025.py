from qgis.core import QgsProject, QgsFillSymbol, QgsMarkerSymbol
from qgis.PyQt.QtGui import QColor


project = QgsProject.instance()
root = project.layerTreeRoot()


def find_layer(prefix):
    for layer in project.mapLayers().values():
        if layer.name().startswith(prefix):
            return layer
    return None


landsat = find_layer("Landsat 2025")
sectors = find_layer("Sectores prioritarios 2021-2025")
aoi = find_layer("AOI DGM")
reference = find_layer("Punto de referencia DGM")

required = {
    "Landsat 2025": landsat,
    "sectores prioritarios": sectors,
    "AOI": aoi,
    "punto de referencia": reference,
}
missing = [name for name, layer in required.items() if layer is None]
if missing:
    raise RuntimeError("No se encontraron estas capas: " + ", ".join(missing))

# Vista de interpretación: una sola imagen base y referencias esenciales.
for node in root.findLayers():
    node.setItemVisibilityChecked(False)

for layer in (landsat, sectors, aoi, reference):
    node = root.findLayer(layer.id())
    node.setItemVisibilityChecked(True)
    parent = node.parent()
    while parent is not None and parent != root:
        parent.setItemVisibilityChecked(True)
        parent = parent.parent()

# Los polígonos conservan su clasificación, pero dejan ver la imagen satelital.
sectors.setOpacity(0.78)

# AOI sin relleno, con borde rojo discreto.
aoi.setRenderer(
    aoi.renderer().clone()
)
aoi.renderer().setSymbol(
    QgsFillSymbol.createSimple(
        {
            "color": "255,255,255,0",
            "outline_color": "220,45,45,220",
            "outline_width": "0.7",
        }
    )
)

# Punto DGM azul con borde blanco para mantener legibilidad.
reference.renderer().setSymbol(
    QgsMarkerSymbol.createSimple(
        {
            "name": "circle",
            "color": "25,95,210,255",
            "outline_color": "255,255,255,255",
            "outline_width": "0.5",
            "size": "3.2",
        }
    )
)

# Orden de dibujo: referencias y sectores sobre la imagen Landsat.
root.setHasCustomLayerOrder(True)
root.setCustomLayerOrder([reference, aoi, sectors, landsat])

# Ajustar la vista a la imagen base, cuya extensión y CRS son los del análisis.
iface.mapCanvas().setExtent(landsat.extent())
iface.mapCanvas().refresh()
project.write()
project.setDirty(False)

print("Vista cartográfica 2025 preparada: Landsat + sectores + AOI + referencia DGM")
