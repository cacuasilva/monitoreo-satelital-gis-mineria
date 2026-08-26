# Monitoreo satelital y análisis GIS del Distrito Gabriela Mistral

Proyecto de portafolio orientado al seguimiento territorial de un distrito minero mediante imágenes Landsat, Google Earth Engine, Python y QGIS. El trabajo integra inventario de datos, procesamiento multitemporal, análisis espacial, administración de productos geográficos y comunicación técnica.

## Dashboard interactivo

El repositorio incorpora un dashboard ejecutivo desarrollado en Streamlit. La aplicación permite seleccionar intervalos homogéneos de cuatro años, comparar las clases de cambio relativo del BSI, contrastar zonas territoriales y revisar la priorización exploratoria de 2021–2025.

[Abrir dashboard interactivo](https://monitoreo-satelital-gis-mineria.streamlit.app/)

[Abrir los gráficos en Google Colab](https://colab.research.google.com/github/cacuasilva/monitoreo-satelital-gis-mineria/blob/main/notebooks/02_dashboard_graficos_colab.ipynb)

Para ejecutarlo localmente:

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

La aplicación utiliza exclusivamente los archivos resumidos incluidos en `data/results/`; no requiere descargar los GeoTIFF originales.

La publicación demuestra el método y una selección de resultados. No corresponde a una entrega operacional, evaluación de impacto ambiental ni caracterización oficial de instalaciones de Codelco.

## Problema abordado

En territorios mineros extensos, la información satelital permite reconocer sectores donde la respuesta espectral de la superficie cambió y donde conviene profundizar una revisión. El análisis debe separar esa función de apoyo de cualquier atribución causal: un cambio del índice no demuestra por sí solo expansión minera, impacto ambiental o incumplimiento.

## Solución implementada

Se construyó una serie Landsat para 2005, 2009, 2013, 2017, 2021 y 2025, utilizando composiciones de abril a junio. Los años generan cinco intervalos homogéneos de cuatro años y permiten comparar la evolución sin confundir magnitud de cambio con diferencias en la duración de los periodos.

El flujo incluyó:

1. Inventario y control de calidad de escenas Landsat.
2. Reflectancia de superficie, máscaras de nubes y composiciones estacionales.
3. Homogeneización de bandas Landsat 5, 8 y 9.
4. Cálculo y normalización robusta del Bare Soil Index (BSI).
5. Cuantificación de cinco clases de cambio relativo.
6. Delimitación exploratoria de sectores prioritarios para 2021–2025.
7. Integración GIS con la red vial del MOP y cuencas de la DGA.
8. Elaboración de cartografía, métricas e informe técnico.

## Indicador BSI

El Bare Soil Index combina las bandas roja, azul, infrarroja cercana e infrarroja de onda corta:

`BSI = ((SWIR1 + rojo) - (NIR + azul)) / ((SWIR1 + rojo) + (NIR + azul))`

En este proyecto se utiliza como indicador de variación espectral de superficies expuestas. Su respuesta también puede cambiar por litología, humedad, atmósfera, geometría de observación y diferencias entre sensores.

## Resultados principales

El cambio bajo o estabilidad relativa predominó en todos los intervalos y representó entre 79,44 % y 92,71 % de la superficie válida. Para 2021–2025 se delimitaron 286 fragmentos que abarcan 28,52 km²:

- prioridad alta: 4,90 km²;
- prioridad media: 13,33 km²;
- revisión exploratoria: 10,29 km².

La clasificación ordena sectores para revisión documental, contraste con cartografía interna o verificación de terreno. No constituye una calificación ambiental.

## Productos seleccionados

### Evolución temporal del cambio relativo del BSI

[![Evolución temporal del BSI](docs/assets/evolucion_temporal_bsi.jpg)](outputs/mapas/lamina_03_comparacion_temporal_cambio_bsi_2005_2025.pdf)

### Contexto territorial oficial

[![Contexto territorial y sectores BSI](docs/assets/contexto_territorial.jpg)](outputs/maps/07_contexto_territorial_BSI_2021_2025.pdf)

### Síntesis cuantitativa

[![Síntesis cuantitativa territorial](docs/assets/sintesis_cuantitativa.jpg)](outputs/maps/08_sintesis_cuantitativa_territorial_BSI_2021_2025.pdf)

El [informe técnico](outputs/informe_tecnico/Informe_tecnico_monitoreo_satelital_DGM.pdf) reúne la metodología, los resultados, sus aplicaciones para la gestión minera y las limitaciones del estudio.

## Tecnologías

- Google Earth Engine y Google Colab para inventario y procesamiento satelital.
- Python para análisis, control de calidad y generación de productos.
- QGIS 3.44 LTR para integración territorial, simbología y composición cartográfica.
- Landsat Collection 2 Level 2 como fuente de reflectancia de superficie.
- Datos oficiales de la Dirección de Vialidad del MOP y de la DGA.

## Reproducción del flujo

### 1. Preparar Earth Engine

1. Registrar un proyecto propio de Google Cloud habilitado para Earth Engine.
2. Abrir `notebooks/01_definicion_AOI_inventario.ipynb` en Colab.
3. Sustituir `TU_PROYECTO_GCP` por el identificador del proyecto personal.
4. Ejecutar el cuaderno en orden para autenticar, definir el AOI e inventariar las escenas.

### 2. Preparar Python

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Los módulos GDAL y PyQGIS deben obtenerse mediante la instalación de QGIS; no se recomienda instalarlos desde `pip` para este flujo.

### 3. Incorporar los rásteres

Los GeoTIFF originales y derivados no forman parte de la muestra pública debido a su tamaño. Las exportaciones de Earth Engine deben guardarse bajo `data/processed/` respetando los nombres utilizados por los scripts de `src/qgis/`.

### 4. Ejecutar el análisis GIS

Los scripts de `src/qgis/` se ejecutan con el entorno Python de QGIS. Los módulos de `src/gis/` realizan la integración territorial, validación de capas oficiales y elaboración de láminas. Todas las rutas se resuelven a partir de la ubicación del repositorio.

El archivo de proyecto QGIS no se distribuye porque depende de rásteres pesados excluidos de la publicación. Los estilos, scripts, GeoPackage derivado, productos cartográficos y métricas resumidas permiten revisar el trabajo realizado.

## Estructura del repositorio

```text
data/
  aoi/                  Área analítica y punto de referencia
  inventory/            Inventario y procedencia de las fuentes
  results/              Métricas resumidas y sectores derivados
docs/                   Decisiones técnicas y previsualizaciones
notebooks/              Flujo inicial en Python y Earth Engine
outputs/                Informe, resumen tabular y láminas finales
qgis/styles/            Estilos cartográficos reutilizables
src/
  gee/                  Consulta inicial en Earth Engine
  gis/                  Integración y análisis territorial
  qgis/                 Procesamiento y composición cartográfica
  reportes/             Figuras y productos de comunicación
  utilidades/           Preparación de recursos para publicación
```

## Fuentes principales

- U.S. Geological Survey, Landsat Collection 2 Level 2.
- Google Earth Engine.
- Dirección de Vialidad del Ministerio de Obras Públicas, red vial de Antofagasta.
- Dirección General de Aguas, cuencas de la Base Nacional del Agua.
- Rikimaru, Roy y Miyatake (2002), formulación del Bare Soil Index.
- Diek et al. (2021), aplicación del BSI en series Landsat. DOI: 10.3390/rs13030474.
- Montero et al. (2024), monitoreo de áreas mineras mediante Landsat y procesamiento en nube. DOI: 10.3390/land13081301.

## Alcance de publicación y derechos

El repositorio excluye documentos privados de aprendizaje, lecturas descargadas, credenciales, archivos temporales, datos originales pesados y productos internos de control de calidad. Las condiciones de revisión y reutilización se indican en [NOTICE.md](NOTICE.md). No se proporciona una licencia de explotación comercial.
