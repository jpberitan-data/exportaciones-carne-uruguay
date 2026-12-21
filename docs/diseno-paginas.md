# Diseño de las 3 páginas

Estilo Power BI estándar, igual que el tablero de inflación:

- Páginas de 1280 × 720, fondo gris claro `#F3F2F1`.
- Visuales en tarjetas blancas con sombra inferior, sin borde. Texto en Segoe UI.
- Colores: azul `#118DFF` para Estados Unidos y la serie principal, naranja `#E66C37` para China, gris `#B3B0AD` para el resto de los destinos.
- Arriba a la izquierda, el título. Arriba a la derecha, la fuente ("Exportaciones de carne, INAC · último dato: diciembre 2025") y el segmentador de año (páginas 1 y 2).
- Tema: `tema/TemaCarneUY.json`.

## Mensaje principal

2025 fue el mejor año de la serie para la carne uruguaya: el sector cárnico exportó casi USD 3.300 millones y la carne bovina USD 2.749 millones, a USD 5.036 por tonelada peso canal, el precio más alto en dólares corrientes. Detrás hay un cambio de destino: Estados Unidos volvió a ser el primer comprador en 2024, algo que no pasaba desde 2012, y en 2025 se llevó el 34% del valor contra el 26% de China. China compra casi las mismas toneladas, pero paga bastante menos por tonelada.

## Página 1: Resumen

| Zona | Visual | Contenido |
|---|---|---|
| Arriba | Texto | "Exportaciones de carne de Uruguay" |
| Arriba derecha | Tarjeta + segmentador | Fuente y último dato · Año (lista desplegable, selección única) |
| Fila de tarjetas | 4 tarjetas | Sector cárnico (M USD) · Carne bovina (M USD) · Precio bovino (USD/t peso canal) · Toneladas bovinas peso canal. Muestran el año elegido o 2025. |
| Centro izquierda | Columnas | Carne bovina exportada por año, 1980-2025 (millones USD) |
| Abajo izquierda | Línea | Precio promedio de la carne bovina por año (USD/t peso canal) |
| Derecha arriba | Tabla | Cambio contra el año anterior: sector, bovina, toneladas y precio |
| Derecha abajo | Texto | "Lo que muestran los datos": récord de 2025 |

El segmentador no filtra los dos gráficos históricos (interacción "Ninguno"), así siempre se ve toda la serie.

## Página 2: Destinos

| Zona | Visual | Contenido |
|---|---|---|
| Arriba | Texto + tarjeta + segmentador | "A dónde va la carne bovina" · fuente · año |
| Izquierda | Barras horizontales | Destinos del año en millones USD, de mayor a menor. Estados Unidos en azul, China en naranja, el resto en gris. |
| Derecha arriba | Líneas | Participación en el valor exportado 2004-2025: Estados Unidos, China, Unión Europea. Se ve el salto de China desde 2013, el pico de 2019-2022 y el cruce de 2024. |
| Derecha centro | Tabla | Destino, mercado, M USD, participación, cambio en puntos, toneladas y USD por tonelada del año |
| Abajo derecha | Tarjeta | Titular dinámico: primer destino del año y su participación |

El segmentador no filtra el gráfico de líneas.

## Página 3: Productos

| Zona | Visual | Contenido |
|---|---|---|
| Arriba | Texto + tarjeta | "Qué exporta el sector cárnico" · fuente |
| Arriba izquierda | Columnas apiladas | Exportaciones del sector por producto y año, 1980-2025: carne bovina, carne ovina, menudencias, subproductos, otros |
| Arriba derecha | Texto | "Lo que muestran los datos": la carne enfriada vale más del doble por tonelada |
| Abajo izquierda | Barras horizontales | 2025: valor por producto (11 categorías de INAC) |
| Abajo derecha | Tabla | 2025: especie, tipo, presentación, M USD, toneladas peso embarque, USD por tonelada, participación |

Esta página no tiene segmentador: el detalle por producto es solo de 2025.
