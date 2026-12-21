"""Limpia los Excel originales de INAC y genera los CSV del tablero.
Uso: python clean.py <carpeta_xls_inac> <carpeta_datos_salida>
Archivos esperados en la carpeta de entrada (nombres de INAC):
  serie-mensual-exportaciones-por-destino-carne-bovina-desde-ano-2004_c7938.xlsx
  serie-mensual-exportaciones-carne-bovina-y-ovina-desde-ano-1980_c12102.xls
  serie-anual-exportaciones-total-sector-carnico-desde-ano-1980_c2046.xls
  serie-anual-exportaciones-totales-del-sector-carnico-por-producto-b_c22161-e7-2025.xls
"""
import sys, os, re, unicodedata
import pandas as pd
import xlrd

IN, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
def f(pat):
    for n in os.listdir(IN):
        if pat in n: return os.path.join(IN, n)
    raise SystemExit(f'No encuentro el archivo {pat} en {IN}')

# ---------- 1. Carne bovina por destino, mensual ----------
d = pd.read_excel(f('c7938'), sheet_name='DATOS', header=9, usecols='A:F').dropna(subset=['Año'])
d.columns = ['Anio', 'Mes', 'Mercado', 'Pais', 'Toneladas', 'MilesUSD']
d['Pais'] = d['Pais'].str.strip(); d['Mercado'] = d['Mercado'].str.strip()
filas_orig = len(d)
tot_orig = d[['Toneladas', 'MilesUSD']].sum()
ceros = ((d.Toneladas == 0) & (d.MilesUSD == 0)).sum()
d = d[~((d.Toneladas == 0) & (d.MilesUSD == 0))]
# mercado armonizado: el último que INAC le asigna a cada país (NAFTA pasó a llamarse USMCA, Reino Unido salió de la UE)
ult = d.sort_values(['Anio', 'Mes']).groupby('Pais')['Mercado'].last()
MERC = {'UNION EUROPEA': 'Unión Europea', 'ASIA': 'Asia', 'USMCA': 'Norteamérica (USMCA)', 'NAFTA': 'Norteamérica (USMCA)',
        'MERCOSUR': 'Mercosur y Chile', 'RESTO DE AMERICA': 'Resto de América', 'RESTO DE EUROPA': 'Resto de Europa',
        'AFRICA': 'África', 'OCEANIA': 'Oceanía', 'OTROS DESTINOS': 'Otros destinos'}
NOMBRE = {'REPÚBLICA POPULAR CHINA': 'China', 'ESTADOS UNIDOS': 'Estados Unidos', 'PAÍSES BAJOS': 'Países Bajos',
          'FEDERACION RUSA': 'Rusia', 'EMIRATOS ÁRABES UNIDOS': 'Emiratos Árabes Unidos', 'REINO UNIDO': 'Reino Unido',
          'COREA DEL SUR': 'Corea del Sur', 'REPÚBLICA CHECA': 'República Checa', 'REPÚBLICA DOMINICANA': 'República Dominicana',
          'REPÚBLICA DEL CONGO': 'República del Congo', 'ZONA FRANCA MONTEVIDEO': 'Zona Franca Montevideo',
          'ZONA FRANCA LIBERTAD': 'Zona Franca Libertad', 'PROVEEDURÍA MARÍTIMA': 'Proveeduría marítima',
          'PALESTINA (ANP)': 'Palestina (ANP)', 'ZONA NEUTRAL PALESTINA': 'Zona neutral Palestina'}
MENORES = {'de', 'del', 'y', 'la', 'las', 'los'}
def titulo(s):
    if s in NOMBRE: return NOMBRE[s]
    ws = s.lower().split()
    return ' '.join(w if (i and w in MENORES) else w[:1].upper() + w[1:] for i, w in enumerate(ws))
paises = sorted(d['Pais'].unique(), key=lambda s: unicodedata.normalize('NFKD', s))
cod = {p: f'D{i + 1:03d}' for i, p in enumerate(paises)}
def grupo(p):
    if p == 'REPÚBLICA POPULAR CHINA': return 'China', 1
    if p == 'ESTADOS UNIDOS': return 'Estados Unidos', 2
    if ult[p] == 'UNION EUROPEA': return 'Unión Europea', 3
    if p == 'ISRAEL': return 'Israel', 4
    return 'Resto del mundo', 5
dim = pd.DataFrame({'CodDestino': [cod[p] for p in paises], 'DestinoINAC': paises, 'Destino': [titulo(p) for p in paises],
                    'Mercado': [MERC[ult[p]] for p in paises], 'GrupoDestino': [grupo(p)[0] for p in paises],
                    'OrdenGrupo': [grupo(p)[1] for p in paises]})
assert dim.Destino.is_unique
d['Fecha'] = pd.to_datetime(dict(year=d.Anio.astype(int), month=d.Mes.astype(int), day=1)).dt.strftime('%Y-%m-%d')
d['CodDestino'] = d['Pais'].map(cod)
duplic = d.duplicated(['Fecha', 'CodDestino']).sum()
fd = d.groupby(['Fecha', 'CodDestino'], as_index=False)[['Toneladas', 'MilesUSD']].sum()
fd['Toneladas'] = fd.Toneladas.round(4); fd['MilesUSD'] = fd.MilesUSD.round(4)
fd.to_csv(f'{OUT}/exp_bovina_destino.csv', index=False)
dim.to_csv(f'{OUT}/dim_destino.csv', index=False)

# ---------- 2. Carne bovina y ovina, mensual ----------
wb = xlrd.open_workbook(f('c12102'))
rows = []
for hoja, esp in [('Bovina', 'Bovina'), ('Ovina', 'Ovina')]:
    sh = wb.sheet_by_name(hoja)
    for r in range(sh.nrows):
        a, m = sh.cell_value(r, 0), sh.cell_value(r, 1)
        if isinstance(a, float) and isinstance(m, float):
            pe, pc, usd = (sh.cell_value(r, c) for c in (2, 3, 4))
            rows.append(dict(Fecha=f'{int(a)}-{int(m):02d}-01', Especie=esp, TonPesoEmbarque=round(pe, 4), TonPesoCanal=round(pc, 4), MilesUSD=round(usd, 4)))
mm = pd.DataFrame(rows)
assert not mm.duplicated(['Fecha', 'Especie']).any()
mm.to_csv(f'{OUT}/exp_carne_mensual.csv', index=False)

# ---------- 3. Total sector cárnico por producto, anual (millones USD) ----------
sh = xlrd.open_workbook(f('c2046')).sheet_by_index(0)
hdr = None; rows = []
PROD = {'CARNE BOVINA': ('Carne bovina', 1), 'CARNE OVINA': ('Carne ovina', 2), 'MENUDENCIAS': ('Menudencias', 3),
        'SUBPRODUCTOS': ('Subproductos', 4), 'OTROS CONCEPTOS': ('Otros conceptos', 5)}
for r in range(sh.nrows):
    v = [sh.cell_value(r, c) for c in range(sh.ncols)]
    if str(v[0]).strip().upper() == 'AÑOS': hdr = [str(x).strip().upper() for x in v]; continue
    if hdr and isinstance(v[0], float):
        tot = v[hdr.index('TOTAL')]
        s = 0
        for c, h in enumerate(hdr):
            if h in PROD:
                rows.append(dict(Fecha=f'{int(v[0])}-01-01', Producto=PROD[h][0], MillonesUSD=v[c])); s += v[c]
        assert abs(s - tot) <= 2, (v[0], s, tot)  # redondeo a millones
sa = pd.DataFrame(rows)
sa.to_csv(f'{OUT}/exp_sector_anual.csv', index=False)
pd.DataFrame([dict(Producto=n, Orden=o) for n, o in PROD.values()]).to_csv(f'{OUT}/dim_producto_sector.csv', index=False)

# ---------- 4. Detalle por producto 2025 ----------
sh = xlrd.open_workbook(f('c22161')).sheet_by_index(0)
def num(x):
    x = str(x).strip()
    if x in ('', '(.)', '-'): return 0.0
    return float(x.replace('.', '').replace(',', '.'))
ACENTOS = {'carnico': 'cárnico', 'Generico': 'Genérico', 'generico': 'genérico', 'alimentacion': 'alimentación'}
def nom(s):
    s = s.split(' / ')[0].strip().capitalize()
    for a, b in ACENTOS.items(): s = re.sub(rf'\b{a}\b', b, s)
    return s
anio = int(re.search(r'(\d{4})', str(sh.cell_value(4, 0))).group(1))
rows = []; l1 = l2 = None; total = None
for r in range(sh.nrows):
    mark = str(sh.cell_value(r, 0)).strip(); name = str(sh.cell_value(r, 1)).strip()
    if not (mark.startswith('*') or name.upper().startswith('TOTAL')): continue
    vals = dict(TonPesoEmbarque=num(sh.cell_value(r, 2)) / 1000, TonPesoCanal=num(sh.cell_value(r, 4)) / 1000, USD=num(sh.cell_value(r, 5)))
    if mark == '*': l1 = nom(name); rows.append(dict(Nivel=1, Especie=l1, Tipo='', Presentacion='', **vals))
    elif mark == '**': l2 = nom(name); rows.append(dict(Nivel=2, Especie=l1, Tipo=l2, Presentacion='', **vals))
    elif mark == '***': rows.append(dict(Nivel=3, Especie=l1, Tipo=l2, Presentacion=nom(name), **vals))
    elif name.upper().startswith('TOTAL'): total = vals
pr = pd.DataFrame(rows)
hojas = pr[pr.Nivel == 3].copy()
for nivel, cols in [(1, ['Especie']), (2, ['Especie', 'Tipo'])]:
    agg = hojas.groupby(cols)[['TonPesoEmbarque', 'USD']].sum()
    ref = pr[pr.Nivel == nivel].set_index(cols)[['TonPesoEmbarque', 'USD']]
    assert ((agg - ref).abs().max() < 1).all(), 'el detalle no suma a los totales'
assert abs(hojas.USD.sum() - total['USD']) < 1 and abs(hojas.TonPesoEmbarque.sum() - total['TonPesoEmbarque']) < 0.01
hojas.insert(0, 'Anio', anio)
hojas['ClaveProducto'] = hojas.Especie + ' | ' + hojas.Tipo + ' | ' + hojas.Presentacion
assert hojas.ClaveProducto.is_unique
for c in ['TonPesoEmbarque', 'TonPesoCanal', 'USD']: hojas[c] = hojas[c].round(3)
hojas[['Anio', 'ClaveProducto', 'Especie', 'Tipo', 'Presentacion', 'TonPesoEmbarque', 'TonPesoCanal', 'USD']].to_csv(f'{OUT}/exp_productos_{anio}.csv', index=False)

# ---------- Controles ----------
print('== Controles')
print(f'Destinos: {filas_orig} filas originales, {ceros} filas en cero descartadas, {duplic} filas repetidas sumadas -> {len(fd)} filas, {len(dim)} destinos')
print('  totales conservados:', abs(fd.Toneladas.sum() - tot_orig.Toneladas) < 0.01, abs(fd.MilesUSD.sum() - tot_orig.MilesUSD) < 0.01)
fd['Anio'] = fd.Fecha.str[:4].astype(int); mm['Anio'] = mm.Fecha.str[:4].astype(int)
cmp = fd.groupby('Anio')[['Toneladas', 'MilesUSD']].sum().join(
    mm[mm.Especie == 'Bovina'].groupby('Anio')[['TonPesoCanal', 'MilesUSD']].sum(), rsuffix='_mensual')
cmp['difTon'] = cmp.Toneladas - cmp.TonPesoCanal; cmp['difUSD'] = cmp.MilesUSD - cmp.MilesUSD_mensual
cmp['difUSD_%'] = cmp.difUSD / cmp.MilesUSD_mensual * 100
print('Destinos vs serie mensual bovina (por año):'); print(cmp[['difTon', 'difUSD', 'difUSD_%']].round(2).to_string())
sec = sa.assign(Anio=sa.Fecha.str[:4].astype(int))
b = sec[sec.Producto == 'Carne bovina'].set_index('Anio').MillonesUSD
print('Bovina sector anual vs destinos (M USD), 2004-2025, dif. máx:', (b.loc[2004:2025] - cmp.MilesUSD / 1000).abs().max().round(2))
print(f'Productos {anio}: {len(hojas)} filas; total USD {total["USD"]:,.0f}; ton p.embarque {total["TonPesoEmbarque"]:,.0f}')
print('Mensual:', mm.groupby('Especie').Fecha.agg(['min', 'max', 'count']).to_string())
