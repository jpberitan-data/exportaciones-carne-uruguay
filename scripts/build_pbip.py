"""Genera el proyecto Power BI (.pbip: modelo TMDL + informe PBIR) del tablero de carne.
Uso: python build_pbip.py <carpeta_salida_pbip> <tema.json>
"""
import os, json, uuid, sys, hashlib
OUT = sys.argv[1]
NAME = 'TableroCarneUY'
THEME = 'TemaCarneUY.json'
SM = f'{OUT}/{NAME}.SemanticModel'; RP = f'{OUT}/{NAME}.Report'
def g(): return str(uuid.uuid4())
def hx(s): return hashlib.md5(s.encode()).hexdigest()[:20]
def w(path, txt):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(txt)
def wj(path, obj): w(path, json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

# ---------------- modelo semántico ----------------
wj(f'{SM}/definition.pbism', {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}})
wj(f'{SM}/.platform', {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json", "metadata": {"type": "SemanticModel", "displayName": NAME}, "config": {"version": "2.0", "logicalId": g()}})
w(f'{SM}/definition/database.tmdl', 'database\n\tcompatibilityLevel: 1567\n\n')
tables = ['Calendario', 'Efectos', 'Destinos', 'ExpDestino', 'ExpMensual', 'ProductosSector', 'SectorAnual', 'Productos2025', 'Medidas']
queries = ['CarpetaDatos', 'Destinos', 'ExpDestino', 'ExpMensual', 'ProductosSector', 'SectorAnual', 'Productos2025']
w(f'{SM}/definition/model.tmdl', 'model Model\n\tculture: es-ES\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: es-UY\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n'
  + 'annotation PBI_QueryOrder = ' + json.dumps(queries) + '\n\n'
  + ''.join(f'ref table {t}\n' for t in tables) + '\n')
w(f'{SM}/definition/expressions.tmdl',
  'expression CarpetaDatos = "C:\\TableroCarneUY\\datos\\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
  f'\tlineageTag: {g()}\n\n\tannotation PBI_NavigationStepName = Navegación\n\n\tannotation PBI_ResultType = Text\n\n')

def col(name, dtype, src, summ='none', fmt=None, hidden=False, sortby=None, calc=False, key=False):
    s = f"\tcolumn '{name}'\n\t\tdataType: {dtype}\n"
    if key: s += '\t\tisKey\n'
    if hidden: s += '\t\tisHidden\n'
    if fmt: s += f'\t\tformatString: {fmt}\n'
    s += f'\t\tlineageTag: {g()}\n\t\tsummarizeBy: {summ}\n'
    if calc: s += '\t\tisNameInferred\n'
    s += f'\t\tsourceColumn: {src}\n'
    if sortby: s += f"\t\tsortByColumn: '{sortby}'\n"
    s += '\n\t\tannotation SummarizationSetBy = Automatic\n\n'
    return s

def mpart(tname, fname, ncols, types):
    tl = ', '.join('{"%s", %s}' % (c, t) for c, t in types)
    lines = ['let',
             f'    Origen = Csv.Document(File.Contents(CarpetaDatos & "{fname}"), [Delimiter = ",", Columns = {ncols}, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
             '    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),',
             f'    Tipos = Table.TransformColumnTypes(Encabezados, {{{tl}}}, "en-US")',
             'in', '    Tipos']
    return f"\tpartition {tname} = m\n\t\tmode: import\n\t\tsource =\n" + ''.join(f'\t\t\t\t{l}\n' for l in lines) + '\n\tannotation PBI_ResultType = Table\n\n'

def table(name, body, hidden=False):
    return f"table {name}\n" + ('\tisHidden\n' if hidden else '') + f"\tlineageTag: {g()}\n\n" + body

TXT, NUM, INT, DATE = 'type text', 'type number', 'Int64.Type', 'type date'
SQL = {'type text': 'string', 'type number': 'double', 'Int64.Type': 'int64', 'type date': 'dateTime'}
def csv_table(name, fname, cols, hidden_cols=(), fmts={}, sortby={}, hidden=False):
    body = ''
    for c, t in cols:
        body += col(c, SQL[t], c, fmt=fmts.get(c, 'Short Date' if t == DATE else None), hidden=(c in hidden_cols), sortby=sortby.get(c))
    body += mpart(name, fname, len(cols), cols)
    w(f'{SM}/definition/tables/{name}.tmdl', table(name, body, hidden))

csv_table('Destinos', 'dim_destino.csv', [('CodDestino', TXT), ('DestinoINAC', TXT), ('Destino', TXT), ('Mercado', TXT), ('GrupoDestino', TXT), ('OrdenGrupo', INT)],
          hidden_cols=('CodDestino', 'DestinoINAC', 'OrdenGrupo'), sortby={'GrupoDestino': 'OrdenGrupo'})
csv_table('ExpDestino', 'exp_bovina_destino.csv', [('Fecha', DATE), ('CodDestino', TXT), ('Toneladas', NUM), ('MilesUSD', NUM)],
          hidden_cols=('Fecha', 'CodDestino'), fmts={'Toneladas': '#,0', 'MilesUSD': '#,0'})
csv_table('ExpMensual', 'exp_carne_mensual.csv', [('Fecha', DATE), ('Especie', TXT), ('TonPesoEmbarque', NUM), ('TonPesoCanal', NUM), ('MilesUSD', NUM)],
          hidden_cols=('Fecha',), fmts={'TonPesoEmbarque': '#,0', 'TonPesoCanal': '#,0', 'MilesUSD': '#,0'})
csv_table('ProductosSector', 'dim_producto_sector.csv', [('Producto', TXT), ('Orden', INT)], hidden_cols=('Orden',), sortby={'Producto': 'Orden'})
csv_table('SectorAnual', 'exp_sector_anual.csv', [('Fecha', DATE), ('Producto', TXT), ('MillonesUSD', NUM)], hidden_cols=('Fecha', 'Producto'), fmts={'MillonesUSD': '#,0'})
csv_table('Productos2025', 'exp_productos_2025.csv', [('Anio', INT), ('ClaveProducto', TXT), ('Especie', TXT), ('Tipo', TXT), ('Presentacion', TXT), ('TonPesoEmbarque', NUM), ('TonPesoCanal', NUM), ('USD', NUM)],
          hidden_cols=('ClaveProducto',), fmts={'TonPesoEmbarque': '#,0', 'TonPesoCanal': '#,0', 'USD': '#,0', 'Anio': '0'})

# Calendario (tabla calculada DAX, diaria, rango fijo)
cal_src = '''VAR Base = CALENDAR ( DATE ( 1980, 1, 1 ), DATE ( 2027, 12, 31 ) )
RETURN
    ADDCOLUMNS (
        Base,
        "InicioMes", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 ),
        "Año", YEAR ( [Date] ),
        "MesNum", MONTH ( [Date] ),
        "Mes", SWITCH ( MONTH ( [Date] ), 1, "ene", 2, "feb", 3, "mar", 4, "abr", 5, "may", 6, "jun", 7, "jul", 8, "ago", 9, "set", 10, "oct", 11, "nov", 12, "dic" ),
        "AñoMesNum", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
    )'''
body = col('Date', 'dateTime', '[Date]', fmt='Short Date', calc=True, key=True)
body += col('InicioMes', 'dateTime', '[InicioMes]', fmt='mmm yyyy', calc=True)
body += col('Año', 'int64', '[Año]', calc=True, fmt='0')
body += col('MesNum', 'int64', '[MesNum]', calc=True, hidden=True)
body += col('Mes', 'string', '[Mes]', calc=True, sortby='MesNum')
body += col('AñoMesNum', 'int64', '[AñoMesNum]', calc=True, hidden=True)
body += "\tpartition Calendario = calculated\n\t\tmode: import\n\t\tsource =\n" + ''.join(f'\t\t\t\t{l}\n' for l in cal_src.split('\n')) + '\n'
w(f'{SM}/definition/tables/Calendario.tmdl', f"table Calendario\n\tdataCategory: Time\n\tlineageTag: {g()}\n\n" + body)

# Efectos del puente (tabla calculada desconectada: categorías de la cascada)
body = col('Efecto', 'string', '[Efecto]', calc=True, sortby='Orden') + col('Orden', 'int64', '[Orden]', calc=True, hidden=True)
body += "\tpartition Efectos = calculated\n\t\tmode: import\n\t\tsource = DATATABLE ( \"Efecto\", STRING, \"Orden\", INTEGER, { { \"Año anterior\", 1 }, { \"Más toneladas\", 2 }, { \"Mejor precio\", 3 } } )\n\n"
w(f'{SM}/definition/tables/Efectos.tmdl', f"table Efectos\n\tlineageTag: {g()}\n\n" + body)

# ---------------- medidas ----------------
M = []  # (nombre, carpeta, formato, dax, descripción)
def m(name, folder, fmt, dax, desc=''): M.append((name, folder, fmt, dax.strip('\n'), desc))
AÑO = 'VAR A = [Año de referencia]'
def en_año(expr, offset=0):
    a = 'A' if offset == 0 else f'A - {offset}'
    return f'CALCULATE ( {expr}, REMOVEFILTERS ( Calendario ), Calendario[Año] = {a} )'
def var_pct(expr):
    return f'''{AÑO}
VAR Act = {en_año(expr)}
VAR Ant = {en_año(expr, 1)}
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), DIVIDE ( Act, Ant ) - 1 )'''

m('Año de referencia', 'Año de referencia', '0', '''
VAR Ult = CALCULATE ( YEAR ( MAX ( ExpMensual[Fecha] ) ), REMOVEFILTERS ( Calendario ) )
RETURN
    IF ( HASONEVALUE ( Calendario[Año] ), VALUES ( Calendario[Año] ), Ult )''',
  'Año elegido en el segmentador. Si no hay uno solo elegido, el último año con datos (2025).')

# Base (responden al contexto: sirven para ejes por año)
m('Exportaciones bovinas (M USD)', 'Base', '#,0', 'DIVIDE ( CALCULATE ( SUM ( ExpMensual[MilesUSD] ), ExpMensual[Especie] = "Bovina" ), 1000 )', 'Carne bovina, millones de USD FOB (serie mensual INAC).')
m('Exportaciones ovinas (M USD)', 'Base', '#,0.0', 'DIVIDE ( CALCULATE ( SUM ( ExpMensual[MilesUSD] ), ExpMensual[Especie] = "Ovina" ), 1000 )')
m('Toneladas bovinas (peso canal)', 'Base', '#,0', 'CALCULATE ( SUM ( ExpMensual[TonPesoCanal] ), ExpMensual[Especie] = "Bovina" )')
m('Toneladas bovinas (peso embarque)', 'Base', '#,0', 'CALCULATE ( SUM ( ExpMensual[TonPesoEmbarque] ), ExpMensual[Especie] = "Bovina" )')
m('Precio bovino (USD/t peso canal)', 'Base', '#,0', 'DIVIDE ( [Exportaciones bovinas (M USD)] * 1000000, [Toneladas bovinas (peso canal)] )', 'Precio promedio: valor FOB / toneladas peso canal.')
m('Exportaciones sector cárnico (M USD)', 'Base', '#,0', 'SUM ( SectorAnual[MillonesUSD] )', 'Total del sector: carne bovina, ovina, menudencias, subproductos y otros (serie anual INAC).')

# KPIs del año de referencia
m('Sector cárnico año (M USD)', 'KPI año', '#,0', f'{AÑO}\nRETURN\n    {en_año("[Exportaciones sector cárnico (M USD)]")}')
m('Var sector cárnico año %', 'KPI año', '+0.0%;-0.0%;0.0%', var_pct('[Exportaciones sector cárnico (M USD)]'))
m('Bovina año (M USD)', 'KPI año', '#,0', f'{AÑO}\nRETURN\n    {en_año("[Exportaciones bovinas (M USD)]")}')
m('Var bovina año %', 'KPI año', '+0.0%;-0.0%;0.0%', var_pct('[Exportaciones bovinas (M USD)]'))
m('Toneladas bovinas año', 'KPI año', '#,0', f'{AÑO}\nRETURN\n    {en_año("[Toneladas bovinas (peso canal)]")}')
m('Var toneladas bovinas año %', 'KPI año', '+0.0%;-0.0%;0.0%', var_pct('[Toneladas bovinas (peso canal)]'))
m('Precio bovino año (USD/t)', 'KPI año', '#,0', f'{AÑO}\nRETURN\n    {en_año("[Precio bovino (USD/t peso canal)]")}')
m('Var precio bovino año %', 'KPI año', '+0.0%;-0.0%;0.0%', var_pct('[Precio bovino (USD/t peso canal)]'))

# Destinos (carne bovina, 2004 en adelante)
m('Exportaciones destino (M USD)', 'Destinos', '#,0.0', 'DIVIDE ( SUM ( ExpDestino[MilesUSD] ), 1000 )', 'Carne bovina por destino, millones de USD FOB.')
m('Toneladas destino', 'Destinos', '#,0', 'SUM ( ExpDestino[Toneladas] )', 'Toneladas peso canal.')
m('Precio destino (USD/t)', 'Destinos', '#,0', 'DIVIDE ( SUM ( ExpDestino[MilesUSD] ) * 1000, SUM ( ExpDestino[Toneladas] ) )', 'USD por tonelada peso canal.')
m('Participación destino %', 'Destinos', '0.0%', 'DIVIDE ( [Exportaciones destino (M USD)], CALCULATE ( [Exportaciones destino (M USD)], REMOVEFILTERS ( Destinos ) ) )', 'Parte del valor bovino exportado que va al destino en contexto.')
m('Destino año (M USD)', 'Destinos', '#,0.0', f'{AÑO}\nRETURN\n    {en_año("[Exportaciones destino (M USD)]")}')
m('Toneladas destino año', 'Destinos', '#,0', f'{AÑO}\nRETURN\n    {en_año("[Toneladas destino]")}')
m('Precio destino año (USD/t)', 'Destinos', '#,0', f'{AÑO}\nRETURN\n    {en_año("[Precio destino (USD/t)]")}')
m('Participación destino año %', 'Destinos', '0.0%', f'{AÑO}\nRETURN\n    {en_año("[Participación destino %]")}')
m('Var destino año %', 'Destinos', '+0.0%;-0.0%;0.0%', var_pct('[Exportaciones destino (M USD)]'))
m('Cambio participación (pp)', 'Destinos', '+0.0;-0.0;0.0', f'''{AÑO}
VAR Act = {en_año("[Participación destino %]")}
VAR Ant = {en_año("[Participación destino %]", 1)}
RETURN
    IF ( NOT ISBLANK ( Act ) && NOT ISBLANK ( Ant ), ( Act - Ant ) * 100 )''', 'Puntos porcentuales que ganó o perdió el destino contra el año anterior.')
m('Participación China %', 'Destinos', '0.0%', 'CALCULATE ( [Participación destino %], Destinos[Destino] = "China" )')
m('Participación Estados Unidos %', 'Destinos', '0.0%', 'CALCULATE ( [Participación destino %], Destinos[Destino] = "Estados Unidos" )')
m('Participación Unión Europea %', 'Destinos', '0.0%', 'CALCULATE ( [Participación destino %], Destinos[GrupoDestino] = "Unión Europea" )')
m('Precio China (USD/t)', 'Destinos', '#,0', 'CALCULATE ( [Precio destino (USD/t)], Destinos[Destino] = "China" )')
m('Precio Estados Unidos (USD/t)', 'Destinos', '#,0', 'CALCULATE ( [Precio destino (USD/t)], Destinos[Destino] = "Estados Unidos" )')

# Productos (detalle 2025)
m('Productos (M USD)', 'Productos 2025', '#,0.0', 'DIVIDE ( SUM ( Productos2025[USD] ), 1000000 )')
m('Productos toneladas (peso embarque)', 'Productos 2025', '#,0', 'SUM ( Productos2025[TonPesoEmbarque] )')
m('Precio producto (USD/t peso embarque)', 'Productos 2025', '#,0', 'DIVIDE ( SUM ( Productos2025[USD] ), SUM ( Productos2025[TonPesoEmbarque] ) )')
m('Participación producto %', 'Productos 2025', '0.0%', 'DIVIDE ( SUM ( Productos2025[USD] ), CALCULATE ( SUM ( Productos2025[USD] ), REMOVEFILTERS ( Productos2025 ) ) )', 'Parte del total exportado por el sector cárnico en 2025.')

# Puente: año anterior + efecto volumen + efecto precio = año de referencia
P0 = en_año("[Precio bovino (USD/t peso canal)]", 1); P1 = en_año("[Precio bovino (USD/t peso canal)]")
T0 = en_año("[Toneladas bovinas (peso canal)]", 1); T1 = en_año("[Toneladas bovinas (peso canal)]")
m('Efecto volumen (M USD)', 'Puente', '+#,0;-#,0;0', f"{AÑO}\nRETURN\n    ( {T1} - {T0} ) * {P0} / 1000000", 'Toneladas extra valuadas al precio del año anterior.')
m('Efecto precio (M USD)', 'Puente', '+#,0;-#,0;0', f"{AÑO}\nRETURN\n    ( {P1} - {P0} ) * {T1} / 1000000", 'Cambio de precio aplicado a las toneladas del año.')
m('Parte del precio %', 'Puente', '0%', 'DIVIDE ( [Efecto precio (M USD)], [Efecto volumen (M USD)] + [Efecto precio (M USD)] )', 'Qué parte del aumento explica el precio.')
m('Control puente (M USD)', 'Puente', '0.0', f"{AÑO}\nRETURN\n    {en_año('[Exportaciones bovinas (M USD)]')} - {en_año('[Exportaciones bovinas (M USD)]', 1)} - [Efecto volumen (M USD)] - [Efecto precio (M USD)]", 'Tiene que dar 0: los dos efectos suman la variación total.')
m('Puente (M USD)', 'Puente', '#,0', f"""{AÑO}
RETURN
    SWITCH (
        SELECTEDVALUE ( Efectos[Efecto] ),
        "Año anterior", {en_año('[Exportaciones bovinas (M USD)]', 1)},
        "Más toneladas", [Efecto volumen (M USD)],
        "Mejor precio", [Efecto precio (M USD)]
    )""", 'Valores de la cascada: arranca en el año anterior y suma los dos efectos.')

# Formato y textos
m('Color barra destino', 'Formato', '', '''
SWITCH (
    SELECTEDVALUE ( Destinos[Destino] ),
    "Estados Unidos", "#118DFF",
    "China", "#E66C37",
    "#B3B0AD"
)''', 'Azul para Estados Unidos, naranja para China, gris para el resto.')
m('Último dato (texto)', 'Textos', '', '''
VAR F = CALCULATE ( MAX ( ExpMensual[Fecha] ), REMOVEFILTERS ( Calendario ) )
VAR NombreMes = SWITCH ( MONTH ( F ), 1, "enero", 2, "febrero", 3, "marzo", 4, "abril", 5, "mayo", 6, "junio", 7, "julio", 8, "agosto", 9, "setiembre", 10, "octubre", 11, "noviembre", 12, "diciembre" )
RETURN
    "Exportaciones de carne, INAC · último dato: " & NombreMes & " " & YEAR ( F )''')
m('Titular destinos (texto)', 'Textos', '', f'''{AÑO}
VAR Tabla =
    ADDCOLUMNS (
        VALUES ( Destinos[Destino] ),
        "@v", {en_año("[Exportaciones destino (M USD)]")}
    )
VAR Top1 = TOPN ( 1, Tabla, [@v], DESC )
VAR Nombre = MAXX ( Top1, Destinos[Destino] )
VAR Part = DIVIDE ( MAXX ( Top1, [@v] ), SUMX ( Tabla, [@v] ) )
RETURN
    IF ( NOT ISBLANK ( Nombre ), "En " & A & ", el primer destino de la carne bovina fue " & Nombre & ", con el " & FORMAT ( Part, "0%" ) & " del valor exportado." )''')

# Línea de variación bajo cada tarjeta (texto y color, verde si sube y ladrillo si baja)
for base, var in [('sector', 'Var sector cárnico año %'), ('bovina', 'Var bovina año %'),
                  ('precio', 'Var precio bovino año %'), ('toneladas', 'Var toneladas bovinas año %')]:
    m(f'Delta {base} (texto)', 'Tarjetas', None, f'''
VAR V = [{var}]
VAR A = [Año de referencia]
RETURN
    IF ( NOT ISBLANK ( V ), FORMAT ( V, "+0.0%;-0.0%;0.0%" ) & " contra " & ( A - 1 ) )''')
    m(f'Delta {base} (color)', 'Tarjetas', None, f'IF ( [{var}] < 0, "#C0392B", "#1A8F4A" )')

mb = ''
for name, folder, fmt, dax, desc in M:
    if desc: mb += f'\t/// {desc}\n'
    lines = dax.split('\n')
    if len(lines) == 1:
        mb += f"\tmeasure '{name}' = {lines[0]}\n"
    else:
        mb += f"\tmeasure '{name}' =\n" + ''.join(f'\t\t\t{l}\n' for l in lines)
    if fmt: mb += f'\t\tformatString: {fmt}\n'
    mb += f'\t\tdisplayFolder: {folder}\n\t\tlineageTag: {g()}\n\n'
mb += col('Columna', 'int64', '[x]', calc=True, hidden=True)
mb += '\tpartition Medidas = calculated\n\t\tmode: import\n\t\tsource = ROW ( "x", 0 )\n\n'
w(f'{SM}/definition/tables/Medidas.tmdl', f"table Medidas\n\tlineageTag: {g()}\n\n" + mb)

rels = [('ExpDestino', 'Fecha', 'Calendario', 'Date'), ('ExpMensual', 'Fecha', 'Calendario', 'Date'), ('SectorAnual', 'Fecha', 'Calendario', 'Date'),
        ('ExpDestino', 'CodDestino', 'Destinos', 'CodDestino'), ('SectorAnual', 'Producto', 'ProductosSector', 'Producto')]
w(f'{SM}/definition/relationships.tmdl', ''.join(f"relationship {g()}\n\tfromColumn: {a}.{b}\n\ttoColumn: {c}.{d}\n\n" for a, b, c, d in rels))

# ---------------- informe ----------------
S = 'https://developer.microsoft.com/json-schemas/fabric/item/report'
wj(f'{RP}/definition.pbir', {"$schema": f"{S}/definitionProperties/1.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
wj(f'{RP}/.platform', {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json", "metadata": {"type": "Report", "displayName": NAME}, "config": {"version": "2.0", "logicalId": g()}})
wj(f'{RP}/definition/version.json', {"$schema": f"{S}/definition/versionMetadata/1.0.0/schema.json", "version": "1.0.0"})
theme = json.load(open(sys.argv[2]))
wj(f'{RP}/StaticResources/RegisteredResources/{THEME}', theme)
wj(f'{RP}/StaticResources/SharedResources/BaseThemes/CY24SU06.json', theme)
wj(f'{RP}/definition/report.json', {
    "$schema": f"{S}/definition/report/1.0.0/schema.json",
    "themeCollection": {"baseTheme": {"name": "CY24SU06", "reportVersionAtImport": "5.55", "type": "SharedResources"},
                        "customTheme": {"name": THEME, "reportVersionAtImport": "5.55", "type": "RegisteredResources"}},
    "layoutOptimization": "None",
    "resourcePackages": [
        {"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU06", "path": "BaseThemes/CY24SU06.json", "type": "BaseTheme"}]},
        {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})

def F_meas(p): return {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}}, "Property": p}}
def F_col(t, p): return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}}
def proj(f):
    k = 'Measure' if 'Measure' in f else 'Column'
    ent = f[k]['Expression']['SourceRef']['Entity']; p = f[k]['Property']
    return {"field": f, "queryRef": f"{ent}.{p}", "nativeQueryRef": p}
def lit(s): return {"expr": {"Literal": {"Value": "'" + s.replace("'", "''") + "'"}}}
def L(v): return {"expr": {"Literal": {"Value": v}}}
def vis(page, key, vtype, x, y, wd, ht, roles=None, title=None, sort=None, objects=None, z=0):
    name = hx(page + key)
    v = {"visualType": vtype}
    if roles:
        v["query"] = {"queryState": {r: {"projections": [proj(f) for f in fs]} for r, fs in roles.items()}}
        if sort: v["query"]["sortDefinition"] = {"sort": [{"field": sort[0], "direction": sort[1]}], "isDefaultSort": True}
    if objects: v["objects"] = objects
    if title:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": L("true"), "text": lit(title)}}]}
    if vtype != 'textbox': v["drillFilterOtherVisuals"] = True
    obj = {"$schema": f"{S}/definition/visualContainer/1.0.0/schema.json", "name": name,
           "position": {"x": x, "y": y, "z": z, "width": wd, "height": ht, "tabOrder": z}, "visual": v}
    wj(f'{RP}/definition/pages/{hx(page)}/visuals/{name}/visual.json', obj)
    return name
def delta(page, key, x, y, wd, base, z):
    """Tarjeta chica y sin caja con la variación, apoyada en la parte baja de la tarjeta principal."""
    name = vis(page, key, 'card', x + 6, y + 82, wd - 12, 32, roles={"Values": [F_meas(f'Delta {base} (texto)')]},
               objects={"labels": [{"properties": {"fontSize": L("10D"), "color": {"solid": {"color": {"expr": F_meas(f'Delta {base} (color)')}}}}}],
                        "categoryLabels": [{"properties": {"show": L("false")}}]}, z=z)
    f = f'{RP}/definition/pages/{hx(page)}/visuals/{name}/visual.json'; j = json.load(open(f))
    j['visual']['visualContainerObjects'] = {k: [{"properties": {"show": L("false")}}] for k in ('background', 'border', 'dropShadow', 'title')}
    wj(f, j)
def textbox(page, key, x, y, wd, ht, runs):
    paras = [{"textRuns": [{"value": t, "textStyle": st} for t, st in para]} for para in runs]
    return vis(page, key, 'textbox', x, y, wd, ht, objects={"general": [{"properties": {"paragraphs": paras}}]})
def slicer_año(page, x, y, wd, ht):
    return vis(page, 'slicer', 'slicer', x, y, wd, ht, roles={"Values": [F_col('Calendario', 'Año')]}, title='Año',
               objects={"data": [{"properties": {"mode": L("'Dropdown'")}}],
                        "selection": [{"properties": {"singleSelect": L("true")}}]}, z=50)
def subtitulo(page):
    return vis(page, 'sub', 'card', 760, 16, 300, 56, roles={"Values": [F_meas('Último dato (texto)')]},
               objects={"labels": [{"properties": {"fontSize": L("10D"), "color": {"solid": {"color": L("'#605E5C'")}}}}], "categoryLabels": [{"properties": {"show": L("false")}}]})

B = {"fontWeight": "bold", "fontSize": "20pt", "color": "#252423"}
H = {"fontWeight": "bold", "fontSize": "12pt", "color": "#252423"}
TXTS = {"fontSize": "12pt", "color": "#252423"}
pages = [('p1', '1 · El récord'), ('pb', '2 · De dónde salió'), ('p2', '3 · Quién paga más'), ('p3', '4 · Qué se vende')]
no_filtrar = {}  # página -> visuales que NO deben filtrarse por el segmentador de año (series históricas)

INS1 = ('2025 rompió el récord en dólares, pero no en toneladas: la carne bovina dejó USD 2.749 millones con 546 mil toneladas, '
        'menos que las 572 mil de 2021. El récord lo hizo el precio: USD 5.036 por tonelada peso canal, el más alto de la serie en dólares corrientes.')
INS2 = ('China y Estados Unidos compraron casi las mismas toneladas en 2025 (192 mil contra 189 mil), pero no pagaron lo mismo: '
        'China USD 3.771 por tonelada y Estados Unidos USD 5.001, un 33% más. Estados Unidos volvió a ser el primer comprador en 2024, '
        'algo que no pasaba desde 2007, y en 2025 se llevó el 34% del valor contra 26% de China.')
INS3 = ('La carne bovina es el 83% de lo que exporta el sector. La enfriada es solo el 12,5% de las toneladas bovinas, '
        'pero aporta el 24% del valor: se vende a USD 13.124 por tonelada, más del doble que la congelada (USD 5.926).')

# Página 1: Resumen
p = 'p1'
textbox(p, 'titulo', 24, 12, 720, 64, [[('Récord en dólares, no en toneladas', B)]])
subtitulo(p)
s1 = slicer_año(p, 1076, 12, 180, 64)
cards = [('k1', 'Sector cárnico año (M USD)', 'Sector cárnico (millones USD)'), ('k2', 'Bovina año (M USD)', 'Carne bovina (millones USD)'),
         ('k3', 'Precio bovino año (USD/t)', 'Precio bovino (USD/t peso canal)'), ('k4', 'Toneladas bovinas año', 'Carne bovina (toneladas peso canal)')]
for i, (k, meas, t) in enumerate(cards):
    vis(p, k, 'card', 24 + i * 310, 88, 294, 120, roles={"Values": [F_meas(meas)]}, title=t, z=i + 1)
    delta(p, k + 'd', 24 + i * 310, 88, 294, ['sector', 'bovina', 'precio', 'toneladas'][i], 20 + i)
t1 = vis(p, 'valor', 'clusteredColumnChart', 24, 224, 820, 236, roles={"Category": [F_col('Calendario', 'Año')], "Y": [F_meas('Exportaciones bovinas (M USD)')]},
         title='Carne bovina exportada por año (millones USD, 1980-2025)', z=10)
t2 = vis(p, 'precio', 'lineChart', 24, 476, 820, 228, roles={"Category": [F_col('Calendario', 'Año')], "Y": [F_meas('Precio bovino (USD/t peso canal)')]},
         title='Precio promedio de la carne bovina (USD por tonelada peso canal)', z=11)
vis(p, 'var', 'tableEx', 860, 224, 396, 236, roles={"Values": [F_meas('Var sector cárnico año %'), F_meas('Var bovina año %'), F_meas('Var toneladas bovinas año %'), F_meas('Var precio bovino año %')]},
    title='Cambio contra el año anterior', z=12)
textbox(p, 'insight', 860, 476, 396, 228, [[('Lo que muestran los datos', H)], [(INS1, TXTS)]])
no_filtrar[p] = (s1, [t1, t2])

# Página 2: Destinos
p = 'p2'
textbox(p, 'titulo', 24, 12, 720, 64, [[('Mismas toneladas, distinto precio', B)]])
subtitulo(p)
s2 = slicer_año(p, 1076, 12, 180, 64)
bar_color = {"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": F_meas('Color barra destino')}}}}}]}
vis(p, 'top', 'clusteredBarChart', 24, 88, 520, 616, roles={"Category": [F_col('Destinos', 'Destino')], "Y": [F_meas('Destino año (M USD)')]},
    title='Destinos del año (millones USD)', sort=(F_meas('Destino año (M USD)'), 'Descending'), objects=bar_color, z=1)
t3 = vis(p, 'part', 'lineChart', 560, 88, 696, 280, roles={"Category": [F_col('Calendario', 'Año')], "Y": [F_meas('Participación Estados Unidos %'), F_meas('Participación China %'), F_meas('Participación Unión Europea %')]},
         title='Participación en el valor exportado (2004-2025)', z=2)
vis(p, 'tabla', 'tableEx', 560, 384, 696, 240, roles={"Values": [F_col('Destinos', 'Destino'), F_col('Destinos', 'Mercado'), F_meas('Destino año (M USD)'), F_meas('Participación destino año %'), F_meas('Cambio participación (pp)'), F_meas('Toneladas destino año'), F_meas('Precio destino año (USD/t)')]},
    title='Detalle por destino', sort=(F_meas('Destino año (M USD)'), 'Descending'), z=3)
vis(p, 'titular', 'card', 560, 640, 696, 64, roles={"Values": [F_meas('Titular destinos (texto)')]},
    objects={"labels": [{"properties": {"fontSize": L("12D")}}], "categoryLabels": [{"properties": {"show": L("false")}}]}, z=4)
no_filtrar[p] = (s2, [t3])

# Página 3: Productos
p = 'p3'
textbox(p, 'titulo', 24, 12, 720, 64, [[('La enfriada vale más del doble', B)]])
subtitulo(p)
t4 = vis(p, 'sector', 'columnChart', 24, 88, 820, 300, roles={"Category": [F_col('Calendario', 'Año')], "Series": [F_col('ProductosSector', 'Producto')], "Y": [F_meas('Exportaciones sector cárnico (M USD)')]},
         title='Exportaciones del sector cárnico por producto (millones USD, 1980-2025)', z=1)
vis(p, 'especie', 'clusteredBarChart', 24, 404, 520, 300, roles={"Category": [F_col('Productos2025', 'Especie')], "Y": [F_meas('Productos (M USD)')]},
    title='2025: valor exportado por producto (millones USD)', sort=(F_meas('Productos (M USD)'), 'Descending'), z=2)
vis(p, 'detalle', 'tableEx', 560, 404, 696, 300, roles={"Values": [F_col('Productos2025', 'Especie'), F_col('Productos2025', 'Tipo'), F_col('Productos2025', 'Presentacion'), F_meas('Productos (M USD)'), F_meas('Productos toneladas (peso embarque)'), F_meas('Precio producto (USD/t peso embarque)'), F_meas('Participación producto %')]},
    title='2025: detalle por presentación', sort=(F_meas('Productos (M USD)'), 'Descending'), z=3)
textbox(p, 'insight', 860, 88, 396, 300, [[('Lo que muestran los datos', H)], [(INS3, TXTS)]])

# Página 2: el puente (historia: de dónde salió el récord)
p = 'pb'
textbox(p, 'titulo', 24, 12, 720, 64, [[('El precio puso 2 de cada 3 dólares nuevos', B)]])
subtitulo(p)
slicer_año(p, 1076, 12, 180, 64)
for i, (k, meas, t) in enumerate([('e1', 'Efecto volumen (M USD)', 'Por más toneladas (millones USD)'), ('e2', 'Efecto precio (M USD)', 'Por mejor precio (millones USD)'), ('e3', 'Parte del precio %', 'Parte del aumento que explica el precio')]):
    vis(p, k, 'card', 24 + i * 310, 88, 294, 120, roles={"Values": [F_meas(meas)]}, title=t, z=i + 1)
vis(p, 'cascada', 'waterfallChart', 24, 224, 920, 480, roles={"Category": [F_col('Efectos', 'Efecto')], "Y": [F_meas('Puente (M USD)')]},
    title='De las exportaciones del año anterior a las del año elegido (millones USD)', sort=(F_col('Efectos', 'Efecto'), 'Ascending'), z=10,
    objects={"sentimentColors": [{"properties": {"increaseFill": {"solid": {"color": {"expr": {"Literal": {"Value": "'#1E8463'"}}}}}, "decreaseFill": {"solid": {"color": {"expr": {"Literal": {"Value": "'#C25B4A'"}}}}}, "totalFill": {"solid": {"color": {"expr": {"Literal": {"Value": "'#BF8A30'"}}}}}}}]})
vis(p, 'control', 'card', 960, 88, 296, 120, roles={"Values": [F_meas('Control puente (M USD)')]}, title='Control: total menos efectos (tiene que dar 0)', z=4)
textbox(p, 'insight', 960, 224, 296, 480, [[('Cómo leerlo', H)], [('La primera barra es el año anterior. La segunda suma las toneladas extra al precio de ese año. La tercera suma el cambio de precio sobre las toneladas del año. La última barra es el total del año elegido.', TXTS)], [('', TXTS)], [('En 2025, de los USD 653 millones extra contra 2024, 210 vinieron de más toneladas y 444 del precio.', TXTS)]])

for pid, disp in pages:
    page = {"$schema": f"{S}/definition/page/1.0.0/schema.json", "name": hx(pid), "displayName": disp, "displayOption": "FitToPage", "height": 720, "width": 1280}
    if pid in no_filtrar:
        src, targets = no_filtrar[pid]
        page["visualInteractions"] = [{"source": src, "target": t, "type": "NoFilter"} for t in targets]
    wj(f'{RP}/definition/pages/{hx(pid)}/page.json', page)
wj(f'{RP}/definition/pages/pages.json', {"$schema": f"{S}/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": [hx(p) for p, _ in pages], "activePageName": hx('p1')})
wj(f'{OUT}/{NAME}.pbip', {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
w(f'{OUT}/.gitignore', '**/.pbi/localSettings.json\n**/.pbi/cache.abf\n')
print('ok', len(M), 'medidas')
