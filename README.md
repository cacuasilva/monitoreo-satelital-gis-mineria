# Monitoreo satelital del Distrito Gabriela Mistral

<p align="justify">Se desarrolló un análisis multitemporal de la superficie del Distrito Gabriela Mistral, en la Región de Antofagasta, mediante imágenes Landsat, Google Earth Engine, Python y QGIS. El trabajo integró la preparación de imágenes, el cálculo de indicadores espectrales, la comparación territorial y la presentación cartográfica de los resultados.</p>

## Área y periodo de análisis

<p align="justify">Se trabajó con un área analítica situada en el entorno del distrito y con composiciones de imágenes obtenidas entre abril y junio de 2005, 2009, 2013, 2017, 2021 y 2025. Los cinco intervalos resultantes tienen una duración uniforme de cuatro años. La definición del área y el inventario de escenas se documentaron en la <a href="docs/01_definicion_aoi.md">descripción espacial</a> y en el <a href="docs/02_inventario_y_control_calidad.md">control de calidad de imágenes</a>.</p>

## Métodos

<p align="justify">Se revisaron la cobertura y la calidad de las escenas Landsat, se aplicaron máscaras de nubes y se prepararon composiciones estacionales de reflectancia de superficie. Las bandas de Landsat 5, 8 y 9 se organizaron en un esquema común para calcular el Bare Soil Index (BSI). El indicador se normalizó por año con la mediana y el rango intercuartil; posteriormente se clasificaron sus cambios relativos entre periodos y se resumieron por sectores territoriales. La red vial del Ministerio de Obras Públicas y las cuencas de la Dirección General de Aguas aportaron contexto espacial a la cartografía.</p>

<p align="justify">El BSI combina las bandas roja, azul, infrarroja cercana e infrarroja de onda corta. En este estudio se empleó para describir variaciones espectrales de superficies expuestas; su valor también depende de factores como litología, humedad y diferencias entre sensores.</p>

`BSI = ((SWIR1 + rojo) - (NIR + azul)) / ((SWIR1 + rojo) + (NIR + azul))`

## Resultados seleccionados

<p align="justify">La clase de cambio bajo o estabilidad relativa predominó en los cinco intervalos y representó entre 79,44 % y 92,71 % de la superficie válida. Para 2021–2025 se identificaron 286 fragmentos que sumaron 28,52 km² en tres categorías de revisión: prioridad alta, 4,90 km²; prioridad media, 13,33 km²; y revisión exploratoria, 10,29 km². Estas categorías ordenan sectores según el indicador espectral y no constituyen una calificación ambiental.</p>

### Evolución temporal del BSI relativo

[![Evolución temporal del BSI](docs/assets/evolucion_temporal_bsi.jpg)](outputs/mapas/evolucion_temporal_cambio_bsi_2005_2025.pdf)

### Contexto territorial

[![Contexto territorial y sectores BSI](docs/assets/contexto_territorial.jpg)](outputs/maps/contexto_territorial_bsi_2021_2025.pdf)

### Síntesis cuantitativa

[![Síntesis cuantitativa territorial](docs/assets/sintesis_cuantitativa.jpg)](outputs/maps/sintesis_cuantitativa_territorial_bsi_2021_2025.pdf)

<p align="justify">El <a href="outputs/informe_tecnico/Informe_tecnico_monitoreo_satelital_DGM.pdf">informe técnico</a> expone el procedimiento, las métricas, los mapas y el alcance de la interpretación. La variación del BSI describe un cambio espectral; por sí sola no identifica su causa.</p>

## Exploración interactiva

<p align="justify">Se elaboró una aplicación en Streamlit para consultar la composición porcentual de las clases de cambio por intervalo, comparar sectores territoriales y examinar los resultados de 2021–2025. Los gráficos también se encuentran en un cuaderno de Google Colab que utiliza las tablas resumidas del repositorio.</p>

[Abrir aplicación](https://monitoreo-satelital-gis-mineria.streamlit.app/) · [Abrir cuaderno de gráficos](https://colab.research.google.com/github/cacuasilva/monitoreo-satelital-gis-mineria/blob/main/notebooks/02_dashboard_graficos_colab.ipynb)

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Material del proyecto

- [Informe técnico](outputs/informe_tecnico/Informe_tecnico_monitoreo_satelital_DGM.pdf)
- [Definición del área analítica](docs/01_definicion_aoi.md)
- [Inventario Landsat y control de calidad](docs/02_inventario_y_control_calidad.md)
- [Cuaderno de visualización](notebooks/02_dashboard_graficos_colab.ipynb)
- [Resultados tabulares](data/results/)
- [Condiciones de uso](NOTICE.md)

## Fuentes

<p align="justify">Se utilizaron Landsat Collection 2 Level 2 del U.S. Geological Survey, Google Earth Engine, cartografía vial de la Dirección de Vialidad del Ministerio de Obras Públicas y cuencas de la Dirección General de Aguas. La formulación del BSI sigue a Rikimaru, Roy y Miyatake (2002). Como antecedentes metodológicos se consultaron Diek et al. (2021), DOI: 10.3390/rs13030474, y Montero et al. (2024), DOI: 10.3390/land13081301.</p>

<p align="justify">Esta publicación reúne una selección del código, las tablas y los productos elaborados. Los archivos de trabajo de gran tamaño y la implementación completa se conservan fuera del repositorio. Los usos de la muestra se describen en <a href="NOTICE.md">NOTICE.md</a>.</p>

