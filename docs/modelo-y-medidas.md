# Modelo y medidas

## Tablas

| Tabla | Origen | Qué tiene |
|---|---|---|
| `Calendario` | DAX (tabla calculada) | Un día por fila de 1980 a 2027, con `InicioMes`, `Año`, `Mes`. Marcada como tabla de fechas. |
| `Destinos` | `dim_destino.csv` | 118 destinos: nombre, mercado (agrupación de INAC armonizada) y grupo para el tablero (China, Estados Unidos, Unión Europea, Israel, Resto del mundo). |
| `ExpDestino` | `exp_bovina_destino.csv` | Carne bovina por destino y mes, 2004-2025: toneladas peso canal y miles de USD FOB. |
| `ExpMensual` | `exp_carne_mensual.csv` | Carne bovina (desde 1980) y ovina (desde 1990) por mes: toneladas peso embarque, peso canal y miles de USD FOB. |
| `SectorAnual` | `exp_sector_anual.csv` | Total del sector cárnico por año y producto, 1980-2025, en millones de USD. |
| `ProductosSector` | `dim_producto_sector.csv` | Los 5 productos de `SectorAnual` con su orden (para la leyenda). |
| `Productos2025` | `exp_productos_2025.csv` | Detalle 2025 por especie, tipo y presentación (49 filas): toneladas y USD. No se relaciona con el calendario (es un solo año). |
| `Medidas` | DAX `ROW ( "x", 0 )` | Solo guarda las medidas. |

## Relaciones (todas de varios a uno, filtro en una dirección)

| Desde | Hacia |
|---|---|
| `ExpDestino[Fecha]` | `Calendario[Date]` |
| `ExpMensual[Fecha]` | `Calendario[Date]` |
| `SectorAnual[Fecha]` | `Calendario[Date]` |
| `ExpDestino[CodDestino]` | `Destinos[CodDestino]` |
| `SectorAnual[Producto]` | `ProductosSector[Producto]` |

## Parámetro

`CarpetaDatos` = `C:\TableroCarneUY\datos\` (termina en `\`). Todas las consultas leen los CSV desde ahí, con configuración regional Inglés (Estados Unidos) para que el punto decimal se lea bien.

## Cómo funcionan las medidas

- **Base**: sumas simples que responden al contexto. Sirven para los gráficos con el año en el eje.
- **Año de referencia**: el año elegido en el segmentador de la página. Si no se eligió uno solo, toma el último año con datos (2025). Las tarjetas y las barras "del año" usan este año, así el tablero abre mostrando 2025 sin depender de un filtro guardado.
- **KPI año** y las medidas "año" de **Destinos**: calculan la base en el año de referencia (`REMOVEFILTERS ( Calendario )` y `Calendario[Año] = A`). El año se guarda antes en una variable; si se usara la medida directo dentro del filtro, se evaluaría fila por fila y daría mal.
- **Participación destino %**: valor del destino / valor de todos los destinos (`REMOVEFILTERS ( Destinos )`).
- **Precio**: valor FOB / toneladas. En destinos y en la serie bovina se usa peso canal; en el detalle de productos 2025, peso embarque (es lo que publica INAC por producto).

## Valores para comprobar (año 2025, sin elegir año)

| Medida | Valor esperado |
|---|---|
| Sector cárnico año (M USD) | 3.297 (INAC publica 3.296: cada producto viene redondeado a millones) |
| Var sector cárnico año % | +27,7% |
| Bovina año (M USD) | 2.749 |
| Var bovina año % | +31,2% |
| Toneladas bovinas año | 545.796 |
| Var toneladas bovinas año % | +10,0% |
| Precio bovino año (USD/t) | 5.036 (2024: 4.223) |
| Var precio bovino año % | +19,3% |
| Destino año: Estados Unidos | 946,1 · 34,4% · +3,0 pp · 189.202 t · 5.001 USD/t |
| Destino año: China | 723,4 · 26,3% · -3,7 pp · 191.843 t · 3.771 USD/t |
| Destino año: Países Bajos | 284,4 · 10,3% · +1,2 pp · 8.170 USD/t |
| Participación Unión Europea % (2025) | 21,1% (2024: 16,9%) |
| Titular destinos (texto) | "En 2025, el primer destino de la carne bovina fue Estados Unidos, con el 34% del valor exportado." |
| Productos (M USD), Carne bovina | 2.748,9 (83,4% del total de 3.296,3) |
| Precio producto: bovina enfriada / congelada | 13.124 / 5.926 USD/t peso embarque |

Si eliges 2024 en el segmentador: Bovina año 2.095,5 M USD, Estados Unidos 31,5% y China 30,0%.

## Medidas (DAX)

Se crean en la tabla `Medidas`. Los nombres tienen que ser exactamente estos, porque varias medidas usan otras.

### Año de referencia

**Año de referencia** · formato `0`

Año elegido en el segmentador. Si no hay uno solo elegido, el último año con datos (2025).

```dax
Año de referencia =
VAR Ult = CALCULATE ( YEAR ( MAX ( ExpMensual[Fecha] ) ), REMOVEFILTERS ( Calendario ) )
RETURN
    IF ( HASONEVALUE ( Calendario[Año] ), VALUES ( Calendario[Año] ), Ult )
```


### Base

**Exportaciones bovinas (M USD)** · formato `#,0`

Carne bovina, millones de USD FOB (serie mensual INAC).

```dax
Exportaciones bovinas (M USD) =
DIVIDE ( CALCULATE ( SUM ( ExpMensual[MilesUSD] ), ExpMensual[Especie] = "Bovina" ), 1000 )
```

**Exportaciones ovinas (M USD)** · formato `#,0.0`

```dax
Exportaciones ovinas (M USD) =
DIVIDE ( CALCULATE ( SUM ( ExpMensual[MilesUSD] ), ExpMensual[Especie] = "Ovina" ), 1000 )
```

**Toneladas bovinas (peso canal)** · formato `#,0`

```dax
Toneladas bovinas (peso canal) =
CALCULATE ( SUM ( ExpMensual[TonPesoCanal] ), ExpMensual[Especie] = "Bovina" )
```

**Toneladas bovinas (peso embarque)** · formato `#,0`

```dax
Toneladas bovinas (peso embarque) =
CALCULATE ( SUM ( ExpMensual[TonPesoEmbarque] ), ExpMensual[Especie] = "Bovina" )
```

**Precio bovino (USD/t peso canal)** · formato `#,0`

Precio promedio: valor FOB / toneladas peso canal.

```dax
Precio bovino (USD/t peso canal) =
DIVIDE ( [Exportaciones bovinas (M USD)] * 1000000, [Toneladas bovinas (peso canal)] )
```

**Exportaciones sector cárnico (M USD)** · formato `#,0`

Total del sector: carne bovina, ovina, menudencias, subproductos y otros (serie anual INAC).

```dax
Exportaciones sector cárnico (M USD) =
SUM ( SectorAnual[MillonesUSD] )
```


### KPI año

**Sector cárnico año (M USD)** · formato `#,0`

```dax
Sector cárnico año (M USD) =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Exportaciones sector cárnico (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Var sector cárnico año %** · formato `+0.0%;-0.0%;0.0%`

```dax
Var sector cárnico año % =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Exportaciones sector cárnico (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Exportaciones sector cárnico (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )
```

**Bovina año (M USD)** · formato `#,0`

```dax
Bovina año (M USD) =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Var bovina año %** · formato `+0.0%;-0.0%;0.0%`

```dax
Var bovina año % =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )
```

**Toneladas bovinas año** · formato `#,0`

```dax
Toneladas bovinas año =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Toneladas bovinas (peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Var toneladas bovinas año %** · formato `+0.0%;-0.0%;0.0%`

```dax
Var toneladas bovinas año % =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Toneladas bovinas (peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Toneladas bovinas (peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )
```

**Precio bovino año (USD/t)** · formato `#,0`

```dax
Precio bovino año (USD/t) =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Precio bovino (USD/t peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Var precio bovino año %** · formato `+0.0%;-0.0%;0.0%`

```dax
Var precio bovino año % =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Precio bovino (USD/t peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Precio bovino (USD/t peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )
```


### Destinos

**Exportaciones destino (M USD)** · formato `#,0.0`

Carne bovina por destino, millones de USD FOB.

```dax
Exportaciones destino (M USD) =
DIVIDE ( SUM ( ExpDestino[MilesUSD] ), 1000 )
```

**Toneladas destino** · formato `#,0`

Toneladas peso canal.

```dax
Toneladas destino =
SUM ( ExpDestino[Toneladas] )
```

**Precio destino (USD/t)** · formato `#,0`

USD por tonelada peso canal.

```dax
Precio destino (USD/t) =
DIVIDE ( SUM ( ExpDestino[MilesUSD] ) * 1000, SUM ( ExpDestino[Toneladas] ) )
```

**Participación destino %** · formato `0.0%`

Parte del valor bovino exportado que va al destino en contexto.

```dax
Participación destino % =
DIVIDE ( [Exportaciones destino (M USD)], CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Destinos ) ) )
```

**Destino año (M USD)** · formato `#,0.0`

```dax
Destino año (M USD) =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Toneladas destino año** · formato `#,0`

```dax
Toneladas destino año =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Toneladas destino], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Precio destino año (USD/t)** · formato `#,0`

```dax
Precio destino año (USD/t) =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Precio destino (USD/t)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Participación destino año %** · formato `0.0%`

```dax
Participación destino año % =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Participación destino %], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
```

**Var destino año %** · formato `+0.0%;-0.0%;0.0%`

```dax
Var destino año % =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )
```

**Cambio participación (pp)** · formato `+0.0;-0.0;0.0`

Puntos porcentuales que ganó o perdió el destino contra el año anterior.

```dax
Cambio participación (pp) =
VAR A = [Año de referencia]
VAR Act = CALCULATE ( [Participación destino %], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
VAR Ant = CALCULATE ( [Participación destino %], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 )
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), ( Act - Ant ) * 100 )
```

**Participación China %** · formato `0.0%`

```dax
Participación China % =
CALCULATE ( [Participación destino %], Destinos[Destino] = "China" )
```

**Participación Estados Unidos %** · formato `0.0%`

```dax
Participación Estados Unidos % =
CALCULATE ( [Participación destino %], Destinos[Destino] = "Estados Unidos" )
```

**Participación Unión Europea %** · formato `0.0%`

```dax
Participación Unión Europea % =
CALCULATE ( [Participación destino %], Destinos[GrupoDestino] = "Unión Europea" )
```

**Precio China (USD/t)** · formato `#,0`

```dax
Precio China (USD/t) =
CALCULATE ( [Precio destino (USD/t)], Destinos[Destino] = "China" )
```

**Precio Estados Unidos (USD/t)** · formato `#,0`

```dax
Precio Estados Unidos (USD/t) =
CALCULATE ( [Precio destino (USD/t)], Destinos[Destino] = "Estados Unidos" )
```


### Productos 2025

**Productos (M USD)** · formato `#,0.0`

```dax
Productos (M USD) =
DIVIDE ( SUM ( Productos2025[USD] ), 1000000 )
```

**Productos toneladas (peso embarque)** · formato `#,0`

```dax
Productos toneladas (peso embarque) =
SUM ( Productos2025[TonPesoEmbarque] )
```

**Precio producto (USD/t peso embarque)** · formato `#,0`

```dax
Precio producto (USD/t peso embarque) =
DIVIDE ( SUM ( Productos2025[USD] ), SUM ( Productos2025[TonPesoEmbarque] ) )
```

**Participación producto %** · formato `0.0%`

Parte del total exportado por el sector cárnico en 2025.

```dax
Participación producto % =
DIVIDE ( SUM ( Productos2025[USD] ), CALCULATE ( SUM ( Productos2025[USD] ), REMOVEFILTERS ( Productos2025 ) ) )
```


### Formato

**Color barra destino**

Azul para Estados Unidos, naranja para China, gris para el resto.

```dax
Color barra destino =
SWITCH (
    SELECTEDVALUE ( Destinos[Destino] ),
    "Estados Unidos", "#118DFF",
    "China", "#E66C37",
    "#B3B0AD"
)
```


### Textos

**Último dato (texto)**

```dax
Último dato (texto) =
VAR F = CALCULATE ( MAX ( ExpMensual[Fecha] ), REMOVEFILTERS ( Calendario ) )
VAR NombreMes = SWITCH ( MONTH ( F ), 1, "enero", 2, "febrero", 3, "marzo", 4, "abril", 5, "mayo", 6, "junio", 7, "julio", 8, "agosto", 9, "setiembre", 10, "octubre", 11, "noviembre", 12, "diciembre" )
RETURN
    "Exportaciones de carne, INAC · último dato: " & NombreMes & " " & YEAR ( F )
```

**Titular destinos (texto)**

```dax
Titular destinos (texto) =
VAR A = [Año de referencia]
VAR Tabla =
    ADDCOLUMNS (
        VALUES ( Destinos[Destino] ),
        "@v", CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A )
    )
VAR Top1 = TOPN ( 1, Tabla, [@v], DESC )
VAR Nombre = MAXX ( Top1, Destinos[Destino] )
VAR Part = DIVIDE ( MAXX ( Top1, [@v] ), SUMX ( Tabla, [@v] ) )
RETURN
    IF ( NOT ISBLANK ( Nombre ), "En " & A & ", el primer destino de la carne bovina fue " & Nombre & ", con el " & FORMAT ( Part, "0%" ) & " del valor exportado." )
```

## Medidas de la historia (serie «Kilos y pesos»)

Se sumaron para las páginas con título-conclusión.

La tabla calculada `Efectos` tiene las categorías de la cascada:

```dax
Efectos = DATATABLE ( "Efecto", STRING, "Orden", INTEGER, { { "Año anterior", 1 }, { "Más toneladas", 2 }, { "Mejor precio", 3 } } )
```

Ordená `Efecto` por `Orden`. La cascada usa `Efectos[Efecto]` en el eje y `Puente (M USD)` en los valores.

**Efecto volumen (M USD)**

```dax
Efecto volumen (M USD) =
VAR A = [Año de referencia]
RETURN
    ( CALCULATE ( [Toneladas bovinas (peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A ) - CALCULATE ( [Toneladas bovinas (peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 ) ) * CALCULATE ( [Precio bovino (USD/t peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 ) / 1000000
```

**Efecto precio (M USD)**

```dax
Efecto precio (M USD) =
VAR A = [Año de referencia]
RETURN
    ( CALCULATE ( [Precio bovino (USD/t peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A ) - CALCULATE ( [Precio bovino (USD/t peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 ) ) * CALCULATE ( [Toneladas bovinas (peso canal)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A ) / 1000000
```

**Parte del precio %**

```dax
Parte del precio % =
DIVIDE ( [Efecto precio (M USD)], [Efecto volumen (M USD)] + [Efecto precio (M USD)] )
```

**Control puente (M USD)**

```dax
Control puente (M USD) =
VAR A = [Año de referencia]
RETURN
    CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A ) - CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 ) - [Efecto volumen (M USD)] - [Efecto precio (M USD)]
```

**Puente (M USD)**

```dax
Puente (M USD) =
VAR A = [Año de referencia]
RETURN
    SWITCH (
        SELECTEDVALUE ( Efectos[Efecto] ),
        "Año anterior", CALCULATE ( [Exportaciones bovinas (M USD)], REMOVEFILTERS ( Calendario ), Calendario[Año] = A - 1 ),
        "Más toneladas", [Efecto volumen (M USD)],
        "Mejor precio", [Efecto precio (M USD)]
    )
```

