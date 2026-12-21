# Guía paso a paso (PC con Windows y Power BI Desktop)

Tiempo estimado: 20 a 30 minutos.

## 1. Preparar la carpeta

1. Copia la carpeta `tablero-carne` a la PC.
2. Crea `C:\TableroCarneUY\` y copia adentro la carpeta `datos` con los 6 CSV. Tiene que quedar `C:\TableroCarneUY\datos\exp_carne_mensual.csv`.
   Si prefieres otra ubicación, después cambias el parámetro `CarpetaDatos` (paso 3).

## 2. Activar el formato de proyecto (una sola vez)

En Power BI Desktop: Archivo > Opciones y configuración > Opciones > Características en versión preliminar. Activa **Guardar como proyecto de Power BI (.pbip)**, **Almacenar el modelo semántico con formato TMDL** y **Almacenar informes con el formato PBIR**. Reinicia Power BI Desktop. En versiones recientes algunas de estas opciones ya vienen activadas o ya no aparecen: en ese caso no hace falta tocarlas. Si ya lo hiciste para el tablero de inflación, no hace falta repetirlo.

## 3. Abrir y actualizar

1. Abre `pbip/TableroCarneUY.pbip`.
2. Si tus datos no están en `C:\TableroCarneUY\datos\`: Inicio > Transformar datos > Editar parámetros > `CarpetaDatos`. Pon tu ruta terminada en `\`.
3. Inicio > **Actualizar**. Los datos no viajan dentro del proyecto, así que hasta que actualices los visuales aparecen vacíos.
4. Comprueba las tarjetas de la página 1 (sin elegir año): sector cárnico **3.297**, carne bovina **2.749**, precio **5.036** USD/t, **545.796** toneladas. Los demás valores para comprobar están en `docs/modelo-y-medidas.md`.

## 4. Revisar y pulir

El proyecto se generó fuera de Power BI Desktop y no se pudo abrir para probarlo. Lo más sólido es el modelo (tablas, relaciones y medidas). Los visuales son una base. Revisa:

- Que el tema se haya aplicado: fondo gris claro y tarjetas blancas. Si no, aplícalo en Ver > Temas > Buscar temas > `tema/TemaCarneUY.json`.
- Que las barras y tablas estén ordenadas de mayor a menor (menú … del visual > Ordenar eje / ordenar por la columna de M USD).
- Que en las barras de destinos Estados Unidos se vea en azul y China en naranja. Si no: Formato > Barras > Colores > fx > Valor del campo > `Color barra destino`.
- Que el segmentador de año **no** filtre los gráficos históricos (columnas y línea de precio en la página 1, líneas de participación en la página 2). Para revisarlo: selecciona el segmentador > Formato > **Editar interacciones** y en esos gráficos elige el ícono de "Ninguno" (círculo tachado).
- Que la leyenda de las columnas apiladas de la página 3 siga el orden carne bovina, carne ovina, menudencias, subproductos, otros conceptos.
- El segmentador muestra años de 1980 a 2027. Para que muestre solo años con datos: selecciónalo y en el panel Filtros, filtro de nivel visual sobre `Año`, deja de 1980 a 2025 (en la página 2, de 2004 a 2025, que es lo que cubre la serie por destino).
- Formato de ejes y etiquetas de datos a tu gusto.

## 5. Guardar como .pbix

Archivo > Guardar como > tipo **Archivo de Power BI (.pbix)**. Ese .pbix es el que muestras y del que sacas capturas.

## 6. Plan B: si el proyecto no abre

Si Power BI Desktop muestra un error al abrir el .pbip, arma el mismo tablero en un archivo nuevo:

1. Archivo nuevo > Obtener datos > Texto/CSV. Carga los 6 CSV.
2. En Power Query, para cada consulta: `CodDestino` y los nombres como **Texto**, `Fecha` como **Fecha**, toneladas y USD como **Número decimal**, `Orden`, `OrdenGrupo` y `Anio` como **Número entero**. Si el decimal se lee mal (por ejemplo 280.6969 aparece como 2806969), usa Cambiar tipo > Usar configuración regional > Inglés (Estados Unidos).
3. Renombra las consultas: `Destinos` (dim_destino), `ExpDestino` (exp_bovina_destino), `ExpMensual` (exp_carne_mensual), `SectorAnual` (exp_sector_anual), `ProductosSector` (dim_producto_sector), `Productos2025` (exp_productos_2025). Cerrar y aplicar.
4. Modelado > Nueva tabla, para el calendario:

```dax
Calendario =
VAR Base = CALENDAR ( DATE ( 1980, 1, 1 ), DATE ( 2027, 12, 31 ) )
RETURN
    ADDCOLUMNS (
        Base,
        "InicioMes", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 ),
        "Año", YEAR ( [Date] ),
        "MesNum", MONTH ( [Date] ),
        "Mes", SWITCH ( MONTH ( [Date] ), 1, "ene", 2, "feb", 3, "mar", 4, "abr", 5, "may", 6, "jun", 7, "jul", 8, "ago", 9, "set", 10, "oct", 11, "nov", 12, "dic" ),
        "AñoMesNum", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
    )
```

   Márcala como tabla de fechas (columna `Date`).
5. En `Destinos`, ordena `GrupoDestino` por `OrdenGrupo`. En `ProductosSector`, ordena `Producto` por `Orden` (Herramientas de columnas > Ordenar por columna).
6. Nueva tabla `Medidas = ROW ( "x", 0 )` y oculta su columna.
7. Relaciones, en la vista de modelo: las 5 de `docs/modelo-y-medidas.md`.
8. Crea las medidas en la tabla `Medidas`, copiando el DAX de `docs/modelo-y-medidas.md`. Ojo con los nombres: muchas medidas usan otras, así que tienen que llamarse exactamente igual. Empieza por `Año de referencia` y las de la carpeta Base.
9. Aplica el tema y arma las 3 páginas siguiendo `docs/diseno-paginas.md`.
