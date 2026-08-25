# Inventario Landsat y control de calidad

## 1. Propósito

Comprobar que existen observaciones Landsat suficientes y comparables para representar 2005, 2009, 2013, 2017, 2021 y 2025 antes de interpretar cambios superficiales en el entorno de División Gabriela Mistral.

## 2. Diseño temporal y sensores

La serie forma cinco intervalos uniformes de cuatro años. Landsat 5 representa 2005 y 2009; Landsat 8 representa 2013, 2017 y 2021; para 2025 se combinan Landsat 8 y 9. El intervalo 2009-2013 cruza generaciones de sensores y requiere cautela adicional.

| Año | Sensor | Imágenes iniciales | Hasta 10 % de nubes | Hasta 20 % de nubes |
|---:|---|---:|---:|---:|
| 2005 | Landsat 5 | 40 | 29 | 37 |
| 2009 | Landsat 5 | 35 | 27 | 33 |
| 2013 | Landsat 8 | 40 | 28 | 36 |
| 2017 | Landsat 8 | 69 | 51 | 63 |
| 2021 | Landsat 8 | 68 | 55 | 65 |
| 2025 | Landsat 8 + 9 | 131 | 99 | 117 |

`CLOUD_COVER` se utilizó como filtro preliminar. El preprocesamiento aplicó `QA_PIXEL` y `QA_RADSAT` para excluir relleno, nubes, cirros, sombras, nieve y saturación por píxel.

## 3. Cobertura espacial

La combinación WRS path 233 / row 076 fue la única que cubrió al menos 99 % del AOI de manera consistente.

| Año | Escenas con cobertura ≥99 % | Seleccionadas tras control inicial |
|---:|---:|---:|
| 2005 | 19 | 17 |
| 2009 | 19 | 19 |
| 2013 | 15 | 15 |
| 2017 | 23 | 21 |
| 2021 | 23 | 23 |
| 2025 | 45 | 39 |

Las combinaciones 001/076 y 233/077 se excluyeron porque intersectaban el AOI parcialmente.

## 4. Ventana temporal común

Se seleccionó el periodo del 1 de abril al 30 de junio y un máximo de 10 % de nubosidad general.

| Año | Escenas incorporadas a la mediana |
|---:|---:|
| 2005 | 4 |
| 2009 | 5 |
| 2013 | 4 |
| 2017 | 5 |
| 2021 | 5 |
| 2025 | 9 |

La composición por mediana reduce la influencia de nubes residuales, ruido y valores anómalos de una fecha individual.

## 5. Homologación y control radiométrico

Las bandas ópticas se escalaron según Landsat Collection 2 Level 2 y se renombraron como `blue`, `green`, `red`, `nir`, `swir1` y `swir2`. La homologación permite ejecutar el mismo flujo, pero no vuelve idéntica la respuesta espectral de Landsat 5 y Landsat 8/9.

Durante el control de 2013 se detectó un máximo de BSI igual a 29,53 y percentiles centrales artificialmente repetidos. Las escenas y la cobertura espacial eran correctas; el problema se originaba en reflectancias negativas que producían denominadores cercanos a cero. Se incorporó una máscara de reflectancias entre 0 y 1 y se repitió el procesamiento completo. El P98 de 2013 se corrigió de 0,1466 a 0,1845.

## 6. BSI relativo

El Bare Soil Index se utiliza como indicador exploratorio de superficies expuestas. Un valor alto no equivale automáticamente a actividad minera, especialmente en un ambiente desértico. Para reducir diferencias generales entre sensores, cada año se normalizó mediante:

`BSI relativo = (BSI - mediana) / (P75 - P25)`

| Año | P25 | Mediana | P75 | Rango intercuartil |
|---:|---:|---:|---:|---:|
| 2005 | 0,1299 | 0,1455 | 0,1611 | 0,0312 |
| 2009 | 0,1416 | 0,1572 | 0,1709 | 0,0293 |
| 2013 | 0,1279 | 0,1397 | 0,1494 | 0,0214 |
| 2017 | 0,1309 | 0,1426 | 0,1541 | 0,0232 |
| 2021 | 0,1270 | 0,1387 | 0,1463 | 0,0193 |
| 2025 | 0,1280 | 0,1397 | 0,1474 | 0,0195 |

## 7. Superficie clasificada por intervalo

Los umbrales exploratorios agrupan disminución fuerte y moderada, cambio bajo y aumento moderado y fuerte. No representan significancia estadística ni límites ambientales oficiales.

| Periodo | Cambio bajo | Aumento | Disminución |
|---|---:|---:|---:|
| 2005-2009 | 79,44 % | 9,11 % | 11,45 % |
| 2009-2013 | 80,83 % | 8,63 % | 10,55 % |
| 2013-2017 | 92,71 % | 2,74 % | 4,55 % |
| 2017-2021 | 87,06 % | 7,16 % | 5,79 % |
| 2021-2025 | 88,13 % | 6,12 % | 5,75 % |

## 8. Comparación territorial

En la zona analítica de 0-5 km, el aumento del BSI relativo llegó a 22,46 % en 2017-2021 y 23,02 % en 2021-2025. En el contexto de 5-15 km alcanzó 5,32 % y 3,42 %, respectivamente. La concentración apoya una revisión dirigida del entorno de DGM, pero no demuestra causalidad ni sustituye límites oficiales, antecedentes operacionales o inspecciones de terreno.

## 9. Productos para QGIS

Se validaron 17 GeoTIFF y un GeoJSON: seis composiciones de seis bandas, seis BSI relativos, cinco cambios y el AOI. Todos los rásteres utilizan EPSG:32719, resolución de 30 m, dimensiones 998 × 999 píxeles y NoData -9999. Los archivos pesados se mantienen fuera del control de versiones.

## 10. Próximo paso

Incorporar la serie completa a QGIS, actualizar la estructura de capas y calcular estadísticas espaciales reproducibles por clase y zona. La interpretación final contrastará las anomalías con composiciones naturales y elementos territoriales visibles.
