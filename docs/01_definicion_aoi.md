# Definición inicial del área de interés (AOI)

## 1. Propósito

Delimitar un espacio de trabajo suficientemente amplio para observar la División Gabriela Mistral, sus principales componentes superficiales y el contexto inmediato de relieve y drenaje.

## 2. Referencia espacial

- **Lugar:** sector Pampa Elvira, comuna de Sierra Gorda, Región de Antofagasta.
- **Coordenada geográfica institucional:** 23°25′34″ S, 68°47′59″ O.
- **Coordenada decimal utilizada:** longitud **-68.799722**, latitud **-23.426111**.
- **Sistema geográfico:** WGS 84, EPSG:4326.
- **Sistema proyectado previsto para mediciones:** WGS 84 / UTM zona 19S, EPSG:32719.

La coordenada proviene de un Procedimiento General de Emergencias de la División Gabriela Mistral. Se utiliza como referencia reproducible de localización, no como centro geométrico oficial ni como límite legal.

## 3. Geometría inicial

Se crea un punto en la coordenada de referencia, se aplica un **buffer de 15.000 m** y luego se obtiene su envolvente rectangular. El resultado es un AOI aproximado de 30 × 30 km.

### Razones para usar 15 km

1. Incluye un margen alrededor de la coordenada institucional para localizar visualmente rajo, botaderos, depósitos, caminos e instalaciones.
2. Permite observar drenajes y sectores de referencia no intervenidos próximos.
3. Mantiene un tamaño manejable para inspección y procesamiento inicial.
4. Puede reducirse o modificarse sin alterar la lógica del proyecto.

## 4. Lo que el AOI no representa

- No es un límite de propiedad minera.
- No es el polígono aprobado ambientalmente.
- No es una concesión ni un área de influencia oficial.
- No demuestra por sí mismo impacto, riesgo o responsabilidad ambiental.

## 5. Criterios para aprobar el AOI definitivo

- Contiene todos los componentes superficiales visibles relevantes.
- Incluye espacio no intervenido para comparación.
- Incluye drenajes y relieve inmediato útiles para el análisis GIS.
- No incorpora una extensión excesiva que diluya la pregunta minera.
- Su geometría y sistema de coordenadas quedan documentados.

## 6. Validación realizada en Python y Earth Engine

La geometría se construyó desde Google Colab mediante la API de Python de Earth Engine. Para reproducir el flujo, cada usuario debe registrar su propio proyecto de Google Cloud y sustituir `TU_PROYECTO_GCP` en el cuaderno.

El cálculo efectuado por Earth Engine entregó una superficie aproximada de **895,06 km²** para la envolvente rectangular. El valor es coherente con el tamaño esperado de aproximadamente 30 × 30 km; la diferencia se explica por la geometría geodésica del buffer y su envolvente.

La inspección sobre un mapa base satelital confirmó que:

1. la coordenada de referencia coincide con la ubicación visible de DGM;
2. la faena queda aproximadamente centrada y completamente contenida;
3. el buffer conserva contexto territorial y sectores no intervenidos próximos;
4. la extensión no incorpora innecesariamente todo el Salar de Atacama; y
5. el rectángulo es adecuado para iniciar el inventario de imágenes.

**Decisión:** aprobar el AOI de 15 km como **AOI analítico preliminar**. Podrá refinarse posteriormente si la interpretación multitemporal exige una geometría más ajustada.

## 7. Implementación reproducible

El procedimiento principal se conserva en `notebooks/01_definicion_AOI_inventario.ipynb`. El archivo JavaScript de `src/gee/` queda como referencia auxiliar, mientras que el flujo principal del portafolio se desarrollará en Python.

Las credenciales y los resultados de autenticación no se almacenan en el repositorio.

## 8. Continuidad del análisis

El AOI aprobado se aplicó a una serie Landsat de 2005, 2009, 2013, 2017, 2021 y 2025. Las fechas forman cinco intervalos uniformes de cuatro años. Dentro del mismo rectángulo se definieron tres zonas analíticas por distancia al punto de referencia: 0-5 km, 5-15 km y el sector exterior al buffer circular que permanece dentro del AOI. Estas zonas apoyan comparaciones territoriales y no representan límites oficiales.

## Fuente de ubicación

Codelco, *Procedimiento General de Emergencias Divisional*, División Gabriela Mistral, versión 2020. Coordenadas publicadas: 23°25′34″ S, 68°47′59″ O.
