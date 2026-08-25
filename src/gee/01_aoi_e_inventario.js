/**
 * Proyecto: Monitoreo GIS y satelital de División Gabriela Mistral
 * Fase 1: definición provisional del AOI e inventario técnico
 * Entorno: Google Earth Engine Code Editor (JavaScript)
 *
 * IMPORTANTE:
 * - El AOI es analítico y provisional.
 * - No representa un límite legal, ambiental ni de propiedad minera.
 * - Primero se revisará visualmente; después se aprobará o ajustará.
 */

// -----------------------------------------------------------------------------
// 1. PARÁMETROS DOCUMENTADOS
// -----------------------------------------------------------------------------

var DGM_LONGITUDE = -68.799722;
var DGM_LATITUDE = -23.426111;
var AOI_BUFFER_METERS = 15000;
var MAP_ZOOM = 10;

// Coordenada institucional publicada: 23°25'34" S, 68°47'59" O.
var dgmReferencePoint = ee.Geometry.Point(
  [DGM_LONGITUDE, DGM_LATITUDE],
  'EPSG:4326'
);

// Buffer circular y envolvente rectangular de aproximadamente 30 x 30 km.
var aoiBuffer = dgmReferencePoint.buffer(AOI_BUFFER_METERS);
var aoi = aoiBuffer.bounds();

// -----------------------------------------------------------------------------
// 2. VERIFICACIONES BÁSICAS DEL AOI
// -----------------------------------------------------------------------------

print('Punto de referencia DGM (WGS84)', dgmReferencePoint);
print('AOI provisional', aoi);
print('Área aproximada del AOI (km²)', aoi.area(1).divide(1e6));
print('Coordenadas del AOI', aoi.coordinates());

Map.centerObject(aoi, MAP_ZOOM);
Map.addLayer(
  aoi,
  {color: 'F4A261'},
  'AOI provisional: envolvente de buffer 15 km'
);
Map.addLayer(
  aoiBuffer,
  {color: '2A9D8F'},
  'Buffer analítico 15 km',
  false
);
Map.addLayer(
  dgmReferencePoint,
  {color: 'E63946'},
  'Punto institucional DGM'
);

// -----------------------------------------------------------------------------
// 3. INVENTARIO EJECUTABLE: ¿HAY DATOS EN LOS AÑOS SELECCIONADOS?
// -----------------------------------------------------------------------------

var landsat5 = ee.ImageCollection('LANDSAT/LT05/C02/T1_L2')
  .filterBounds(aoi);

var landsat8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .filterBounds(aoi);

var landsat9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')
  .filterBounds(aoi);

var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi);

function reportCollection(collection, label, startDate, endDate) {
  var subset = collection.filterDate(startDate, endDate);

  print(label + ' | cantidad de imágenes', subset.size());
  print(
    label + ' | nubosidad declarada (%)',
    subset.aggregate_array('CLOUD_COVER')
  );

  return subset;
}

var l5_2005 = reportCollection(
  landsat5,
  'Landsat 5 - 2005',
  '2005-01-01',
  '2006-01-01'
);

var l5_2009 = reportCollection(
  landsat5,
  'Landsat 5 - 2009',
  '2009-01-01',
  '2010-01-01'
);

var l8_2025 = reportCollection(
  landsat8,
  'Landsat 8 - 2025',
  '2025-01-01',
  '2026-01-01'
);

var l9_2025 = reportCollection(
  landsat9,
  'Landsat 9 - 2025',
  '2025-01-01',
  '2026-01-01'
);

var s2_2025 = sentinel2
  .filterDate('2025-01-01', '2026-01-01');

print('Sentinel-2 - 2025 | cantidad de imágenes', s2_2025.size());
print(
  'Sentinel-2 - 2025 | nubosidad declarada (%)',
  s2_2025.aggregate_array('CLOUDY_PIXEL_PERCENTAGE')
);

// Datos auxiliares: se cargan para comprobar que cubran el AOI.
var nasadem = ee.Image('NASA/NASADEM_HGT/001').select('elevation');
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
  .filterBounds(aoi);

print('NASADEM | bandas disponibles', nasadem.bandNames());
print(
  'CHIRPS | imágenes 2005-2025',
  chirps.filterDate('2005-01-01', '2026-01-01').size()
);

// Vista de relieve solo para control espacial inicial.
Map.addLayer(
  nasadem.clip(aoi),
  {min: 2000, max: 3200, palette: ['2C7BB6', 'FFFFBF', 'D7191C']},
  'NASADEM - elevación',
  false
);

// -----------------------------------------------------------------------------
// 4. CRITERIO DE CIERRE DE ESTE SCRIPT
// -----------------------------------------------------------------------------

print(
  'Siguiente decisión',
  'Revisar visualmente si el AOI incluye la faena completa y contexto suficiente.'
);

