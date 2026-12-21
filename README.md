# Exportaciones de carne de Uruguay · tablero en Power BI

Tablero de 3 páginas sobre cuánto exporta Uruguay en carne, cuánto vale, a qué precio y a qué destinos. Datos oficiales de INAC de 1980 a 2025.

## La pregunta de negocio

¿Uruguay exporta más carne o la vende mejor? ¿Y a quién se la vende?

## Lo que muestran los datos

2025 fue el mejor año de la serie. El sector cárnico exportó casi USD 3.300 millones (el máximo anterior era 3.211 en 2022) y la carne bovina USD 2.749 millones, a USD 5.036 por tonelada peso canal, el precio más alto de la serie en dólares corrientes.

El cambio de fondo está en los destinos. Estados Unidos volvió a ser el primer comprador de carne bovina en 2024, algo que no pasaba desde 2012, y en 2025 se llevó el 34% del valor contra el 26% de China. China compró casi las mismas toneladas (192 mil contra 189 mil), pero pagó USD 3.771 por tonelada y Estados Unidos USD 5.001.

## Vista previa

![Página Resumen](capturas/vista-previa-resumen.png)

> Vista previa aproximada de la página Resumen, dibujada con los datos reales del tablero. No es una captura de Power BI; las capturas reales se suman al guardar el .pbix.

## Páginas

1. **Resumen:** exportaciones del sector, toneladas, precio promedio y su variación contra el año anterior.
2. **Destinos:** participación de cada mercado, precio por destino y cómo cambió el reparto entre años.
3. **Productos:** detalle 2025 por especie, tipo y presentación (enfriada, congelada, menudencias).

## Diseño

Los tableros comparten una misma identidad visual: franja superior verde con mi monograma y la firma, acentos dorados sobre los indicadores, fondo cálido y tipografía Roboto. La jerarquía es simple: el número manda, los títulos de cada panel van en gris y las tablas tienen encabezados livianos. Los colores de las series (verde, dorado y violeta) se eligieron para distinguirse también con daltonismo.

- `tema/TemaJPBeritan.json`: tema de Power BI con la paleta, la tipografía y el estilo de tarjetas, tablas y ejes.
- `scripts/aplicar_marca.py`: aplica el tema, genera el fondo de cada página (con el logo de `tema/logo-jb-dorado.png`) y ajusta títulos y subtítulos.
- Debajo de cada tarjeta del Resumen va la variación contra el año anterior, en verde si sube y en rojo ladrillo si baja (medidas `Delta … (texto)` y `Delta … (color)`). Responde al segmentador de año.
- Para que Power BI Desktop muestre Roboto, la fuente tiene que estar instalada en Windows (es gratuita en Google Fonts). Sin ella, Power BI usa su fuente por defecto.

## Fuente

Instituto Nacional de Carnes (INAC), Estadísticas > Exportaciones: https://www.inac.uy/innovaportal/v/5540/37/innova.bs/exportaciones

1. Serie mensual de exportaciones de carne bovina por destino, desde 2004.
2. Serie mensual de exportaciones de carne bovina y ovina, desde 1980.
3. Serie anual de exportaciones totales del sector cárnico, desde 1980.
4. Exportaciones del sector cárnico por producto, año 2025.

Descargados el 18 de diciembre de 2026, con datos hasta diciembre de 2025. Valores en USD FOB corrientes (sin ajustar por inflación).

## Modelo

Esquema estrella con un calendario común y una tabla solo para medidas.

| Tabla | Contenido |
|---|---|
| `Calendario` | Tabla de fechas en DAX, de 1980 a 2027 |
| `Destinos` | 118 destinos con su mercado y grupo (China, Estados Unidos, Unión Europea, Israel, resto) |
| `ExpDestino` | Carne bovina por destino y mes, 2004-2025 |
| `ExpMensual` | Carne bovina y ovina por mes, desde 1980 |
| `SectorAnual` | Total del sector cárnico por año y producto |
| `Productos2025` | Detalle 2025 por especie, tipo y presentación |

Todas las relaciones son de varios a uno, con filtro en una dirección. El detalle completo está en [`docs/modelo-y-medidas.md`](docs/modelo-y-medidas.md).

## Medidas DAX destacadas

Precio por tonelada del año elegido, para comparar destinos que compran volúmenes parecidos a precios distintos:

```dax
Precio destino (USD/t) =
DIVIDE ( SUM ( ExpDestino[MilesUSD] ) * 1000, SUM ( ExpDestino[Toneladas] ) )
```

Participación de cada destino en el valor exportado, sin importar qué destino esté filtrado:

```dax
Participación destino % =
DIVIDE (
    [Exportaciones destino (M USD)],
    CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Destinos ) )
)
```

Variación interanual que se calcula sobre el año de referencia y queda en blanco si falta uno de los dos años:

```dax
Var bovina año % =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )
```

## Limpieza y validación

- Se leyó la hoja de datos de INAC, no las tablas dinámicas. Se quitaron filas con 0 toneladas y 0 USD y se sumó una fila repetida. Los totales no cambian.
- INAC cambió agrupaciones con los años (NAFTA pasó a USMCA, Reino Unido salió de la Unión Europea). Cada destino quedó en el mercado de su último dato, para comparar años de forma pareja.
- La suma de todos los destinos coincide con la serie mensual de carne bovina en cada año de 2004 a 2025 (diferencia máxima 0,02%).
- El total del sector cárnico coincide con INAC e INE: USD 3.211 millones en 2022, 2.667 en 2023, 2.580 en 2024 y 3.296 en 2025.

## Qué hay en el repositorio

| Carpeta / archivo | Para qué |
|---|---|
| `datos/` | Los 6 CSV limpios que lee el tablero |
| `pbip/` | Proyecto de Power BI en formato PBIP (modelo TMDL + informe PBIR) |
| `scripts/clean.py` | Limpia los Excel de INAC y genera los CSV |
| `scripts/build_pbip.py` | Genera el proyecto `pbip` (después se corre `aplicar_marca.py`) |
| `docs/` | Modelo, todas las medidas DAX, valores para comprobar y diseño de cada página |
| `tema/` | Tema de Power BI (`TemaJPBeritan.json`) |
| `GUIA-paso-a-paso.md` | Cómo abrirlo y actualizarlo |

## Cómo abrirlo

1. Descargá el repositorio (botón **Code > Download ZIP**) y descomprimilo.
2. Copiá la carpeta `datos` a `C:\TableroCarneUY\datos\`, o cambiá el parámetro `CarpetaDatos` en Power Query por tu ruta (terminada en `\`).
3. Abrí `pbip/TableroCarneUY.pbip` con Power BI Desktop (Windows) y actualizá.

El paso a paso completo, con valores para comprobar, está en [`GUIA-paso-a-paso.md`](GUIA-paso-a-paso.md).

Para actualizar con datos nuevos: `python scripts/clean.py <carpeta_con_los_xls> datos` (necesita pandas, openpyxl y xlrd).

---

Hecho por Juan Pablo Beritán, analista de datos · [LinkedIn](https://www.linkedin.com/in/jpberitan-data/)
