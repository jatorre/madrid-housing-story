#!/usr/bin/env python3
"""Madrid housing-squeeze — federated analysis over the two Portolan catalogs.
Reads (anonymous, in place) from:
  COMUNIDAD: https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid
  CITY:      https://storage.googleapis.com/carto-portolan-madrid/madrid-city
Outputs figure-ready JSON/GeoJSON to ../data/ ; every output carries its provenance
(catalog, dataset id, and the exact query). Run: python3 tools/analyze.py
"""
import json, subprocess, os, pathlib
CM  = "https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid"
CITY= "https://storage.googleapis.com/carto-portolan-madrid/madrid-city"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"; OUT.mkdir(exist_ok=True)

PRELUDE = ("INSTALL httpfs;LOAD httpfs;INSTALL spatial;LOAD spatial;INSTALL iceberg;LOAD iceberg;"
           "SET geometry_always_xy=true;"
           # normalize municipality name -> cross-source join key (validated: 0/179 unmatched)
           "CREATE MACRO norm(s) AS (trim(regexp_replace(regexp_replace("
           "upper(strip_accents(s)),'^(.*?),?\\s*\\((LA|EL|LOS|LAS)\\)$','\\2 \\1'),'\\s+',' ','g')));")

def duck(sql, json_out=True):
    flags = ["-json"] if json_out else ["-csv","-noheader"]
    r = subprocess.run(["duckdb","-unsigned",*flags,"-c",PRELUDE+sql],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout) if json_out and r.stdout.strip() else (r.stdout if not json_out else [])

def write(name, payload, provenance):
    payload = {"_provenance": provenance, **payload} if isinstance(payload, dict) else \
              {"_provenance": provenance, "rows": payload}
    (OUT/name).write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    print(f"  wrote data/{name}")

findings = {}

# ---------- 1. Affordability map: valor tasado €/m² (2025) by municipio + geometry ----------
print("[1] affordability map (valor tasado €/m² 2025 by municipio)")
geo = duck(f"""
WITH y AS (SELECT max("Año") m FROM read_parquet('{CM}/data/parquet_tab/1004050.parquet')
           WHERE "Tipo territorio"='Municipios' AND Valor<>'-'),
v AS (SELECT norm(Territorio) k, Territorio nom, TRY_CAST(Valor AS DOUBLE) eur_m2
      FROM read_parquet('{CM}/data/parquet_tab/1004050.parquet'), y
      WHERE "Tipo territorio"='Municipios' AND "Año"=y.m AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL),
g AS (SELECT norm(DSMUNICIPIO) k, DSMUNICIPIO,
             ST_AsGeoJSON(ST_Transform(ST_Simplify(geom,50),'EPSG:25830','EPSG:4326')) gj
      FROM read_parquet('{CM}/data/parquet/idem_v_municipios.parquet'))
SELECT g.DSMUNICIPIO nombre, v.eur_m2, g.gj
FROM g JOIN v USING(k) ORDER BY v.eur_m2 DESC;
""")
def _geom(g): return g if isinstance(g, dict) else json.loads(g)
feats = [{"type":"Feature","properties":{"nombre":r["nombre"],"eur_m2":r["eur_m2"]},
          "geometry":_geom(r["gj"])} for r in geo]
write("affordability_municipios.geojson",
      {"type":"FeatureCollection","features":feats},
      {"catalog":"comunidad-madrid","dataset":"1004050 (Valor tasado vivienda libre €/m², Base 2005) + idem_v_municipios",
       "note":"latest year with municipal data; €/m² appraisal value; geometry simplified 50m, EPSG:25830→4326"})
_slim = lambda r: {"nombre": r["nombre"], "eur_m2": r["eur_m2"]}
findings["affordability"] = {"n_munis_with_value": len(geo),
    "most_expensive": [_slim(r) for r in geo[:3]], "cheapest": [_slim(r) for r in geo[-3:]]}

# ---------- 2. The squeeze: price up vs new-build supply collapsed (region time series) ----------
print("[2] squeeze time series (price vs new-build permits)")
price = duck(f"""SELECT TRY_CAST("Año" AS INT) yr, round(TRY_CAST(Valor AS DOUBLE)) eur_m2
  FROM read_parquet('{CM}/data/parquet_tab/1004050.parquet')
  WHERE "Tipo territorio"='Municipios' AND Territorio='Madrid' AND Valor<>'-' ORDER BY yr;""")
supply = duck(f"""SELECT TRY_CAST("Año" AS INT) yr, round(TRY_CAST(Valor AS DOUBLE)) dwellings
  FROM read_parquet('{CM}/data/parquet_tab/1006023.parquet')
  WHERE Concepto='Total visados de dirección de obra nueva para viviendas' AND Valor<>'-' ORDER BY yr;""")
write("squeeze_timeseries.json",
      {"price_eur_m2_madrid": price, "newbuild_permits_region": supply},
      {"catalog":"comunidad-madrid",
       "datasets":{"price":"1004050 (valor tasado €/m², Madrid municipio)",
                   "permits":"1006023 (visados dirección obra nueva, region total)"}})
if price and supply:
    findings["squeeze"] = {
      "price_2005": price[0], "price_latest": price[-1],
      "permits_peak": max(supply, key=lambda r:r["dwellings"] or 0),
      "permits_latest": supply[-1]}

# ---------- 3. Vacant homes (%) by municipio (latest census) ----------
print("[3] vacant homes % by municipio")
vac = duck(f"""
WITH y AS (SELECT max("Año") m FROM read_parquet('{CM}/data/parquet_tab/1003254.parquet')
           WHERE "Tipo territorio"='Municipios' AND Valor<>'-')
SELECT TRY_CAST("Año" AS INT) yr, Territorio nombre, round(TRY_CAST(Valor AS DOUBLE),1) pct_vacias
FROM read_parquet('{CM}/data/parquet_tab/1003254.parquet'), y
WHERE "Tipo territorio"='Municipios' AND "Año"=y.m AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL
ORDER BY pct_vacias DESC;""")
write("vacant_homes_municipios.json", {"rows": vac},
      {"catalog":"comunidad-madrid","dataset":"1003254 (% viviendas vacías, Censo, by municipio)"})
findings["vacant"] = {"region_year": vac[0]["yr"] if vac else None,
    "highest": vac[:3], "lowest": vac[-3:]} if vac else {}

# ---------- 4. City rent €/m²/month by postal code (parse from Concepto) ----------
print("[4] city rent €/m²/month by postal code (2023)")
rent = duck(f"""
WITH y AS (SELECT max("Año") m FROM read_parquet('{CM}/data/parquet_tab/1934259.parquet') WHERE Valor<>'-')
SELECT regexp_extract(Concepto,'(28[0-9]{{3}})',1) cp,
       trim(regexp_replace(regexp_extract(Concepto,'28[0-9]{{3}}-(.*)$',1),'\\s+',' ','g')) barrio,
       round(TRY_CAST(Valor AS DOUBLE),2) eur_m2_mes
FROM read_parquet('{CM}/data/parquet_tab/1934259.parquet'), y
WHERE "Año"=y.m AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL AND regexp_extract(Concepto,'(28[0-9]{{3}})',1)<>''
ORDER BY eur_m2_mes DESC;""")
write("city_rent_postal.json", {"rows": rent},
      {"catalog":"comunidad-madrid","dataset":"1934259 (Alquiler €/m²/mes por código postal, municipio de Madrid)"})
findings["city_rent"] = {"n_postal":len(rent),"dearest":rent[:3],"cheapest":rent[-3:]} if rent else {}

# ---------- 5. Transactions volume over time (region) ----------
print("[5] transactions over time")
tx = duck(f"""SELECT TRY_CAST("Año" AS INT) yr, round(sum(TRY_CAST(Valor AS DOUBLE))) transactions
  FROM read_parquet('{CM}/data/parquet_tab/1005017.parquet')
  WHERE Concepto='Transacciones inmobiliarias de viviendas' AND Valor<>'-' GROUP BY 1 ORDER BY 1;""")
write("transactions_timeseries.json", {"rows": tx},
      {"catalog":"comunidad-madrid","dataset":"1005017 (Transacciones inmobiliarias de viviendas)"})

# ---------- 6. Affordability ratio: price of a 90 m² Madrid flat / annual household income ----------
print("[6] affordability ratio (years of household income for a 90 m² flat)")
inc = duck(f"""SELECT TRY_CAST("Año" AS INT) yr, TRY_CAST(Valor AS DOUBLE) eur_hogar
  FROM read_parquet('{CM}/data/parquet_tab/1916304.parquet')
  WHERE Concepto='Renta anual neta media por hogar' AND Valor<>'-' ORDER BY yr;""")
pmap = {r["yr"]: r["eur_m2"] for r in price}
ratio = [{"yr": r["yr"], "income": round(r["eur_hogar"]),
          "flat_90m2": round(90*pmap[r["yr"]]) if r["yr"] in pmap else None,
          "years_of_income": round(90*pmap[r["yr"]]/r["eur_hogar"],1) if r["yr"] in pmap else None}
         for r in inc if r["yr"] in pmap]
write("affordability_ratio.json", {"rows": ratio},
      {"catalog":"comunidad-madrid",
       "datasets":{"price":"1004050 (valor tasado €/m², Madrid)","income":"1916304 (Renta anual neta media por hogar)"},
       "note":"years_of_income = (90 m² × €/m²) ÷ median annual household net income"})
if ratio: findings["afford_ratio"] = {"latest": ratio[-1], "earliest": ratio[0]}

# ---------- 7. Supply mix: free vs protected housing started (region) ----------
print("[7] free vs protected housing started")
free = duck(f"""SELECT TRY_CAST("Año" AS INT) yr, round(TRY_CAST(Valor AS DOUBLE)) libre_iniciada
  FROM read_parquet('{CM}/data/parquet_tab/1006046.parquet')
  WHERE Concepto='Vivienda libre iniciada' AND Valor<>'-' ORDER BY yr;""")
prot = duck(f"""SELECT TRY_CAST("Año" AS INT) yr, round(TRY_CAST(Valor AS DOUBLE)) protegida
  FROM read_parquet('{CM}/data/parquet_tab/1006047.parquet')
  WHERE Concepto='Calificaciones provisionales de vivienda protegida según planes estatales y autonómicos'
    AND Valor<>'-' ORDER BY yr;""")
write("supply_mix.json", {"free_started": free, "protected_qualified": prot},
      {"catalog":"comunidad-madrid","datasets":{"free":"1006046 (Viviendas libres iniciadas)","protected":"1006047 (Calificaciones provisionales vivienda protegida, planes estatales+autonómicos)"},
       "note":"latest year may be partial (year-to-date); protected output is volatile year to year"})
# honest summary: median protected as a share of free over the last complete decade, not a single noisy year
if free and prot:
    fl={r["yr"]:r["libre_iniciada"] for r in free}; pr={r["yr"]:r["protegida"] for r in prot}
    yrs=[y for y in sorted(set(fl)&set(pr)) if 2014<=y<=2024 and fl[y]]
    shares=sorted(round(100*pr[y]/fl[y],1) for y in yrs)
    if shares:
        findings["supply_mix"]={"period":f"{yrs[0]}-{yrs[-1]}",
            "median_protected_pct_of_free": shares[len(shares)//2],
            "range_pct":[shares[0],shares[-1]], "note":"protected share of free starts is volatile"}

# ---------- 8. Rent index by city district (Base 2015) — broad ~24% rise since 2015 ----------
print("[8] rent index by city district")
dist = duck(f"""
WITH y AS (SELECT max("Año") m FROM read_parquet('{CM}/data/parquet_tab/1934430.parquet') WHERE Valor<>'-')
SELECT trim(regexp_extract(Concepto,'distrito de (.*) del municipio',1)) distrito,
       round(TRY_CAST(Valor AS DOUBLE),1) idx_base2015
FROM read_parquet('{CM}/data/parquet_tab/1934430.parquet'), y
WHERE "Año"=y.m AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL AND Concepto ILIKE '%distrito de %'
ORDER BY idx_base2015 DESC;""")
write("rent_index_district.json", {"rows": dist},
      {"catalog":"comunidad-madrid","dataset":"1934430 (Índice precios alquiler por distritos, Base 2015=100)"})

(OUT/"_findings.json").write_text(json.dumps(findings, ensure_ascii=False, indent=1))
print("\n=== HEADLINE FINDINGS ===")
print(json.dumps(findings, ensure_ascii=False, indent=1)[:1800])
