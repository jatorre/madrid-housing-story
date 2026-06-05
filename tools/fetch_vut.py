#!/usr/bin/env python3
"""City zoom: licensed tourist dwellings (VUT) by district, joined to the district rent index.
Source: City of Madrid open data #300694 'Viviendas de uso turístico con licencia'
(XLSX on geoportal.madrid.es). This dataset is CATALOGUED in the city Portolan catalog but not yet
materialized — here we fetch the source directly and aggregate. Honest caveat: LICENSED VUT only
(a known undercount of the real STR stock). Output: ../data/city_vut_district.json
"""
import json, subprocess, os, urllib.request, pathlib
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
CM  = "https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid"
SRC = "https://datos.madrid.es/dataset/300694-0-viviendas-turisticas-geoportal/resource/300694-1-viviendas-turisticas-geoportal/download/300694-1-viviendas-turisticas-geoportal.zip"
xlsx = "/tmp/vut_src.xlsx"

print("[vut] downloading source xlsx (follows redirect to geoportal.madrid.es) ...")
req = urllib.request.Request(SRC, headers={"User-Agent":"housing-story/1.0"})
with urllib.request.urlopen(req, timeout=120) as r, open(xlsx,"wb") as f:
    f.write(r.read())

# aggregate VUT by district + join the district rent index (Base 2015) from the comunidad catalog
sql = f"""
INSTALL excel;LOAD excel;INSTALL httpfs;LOAD httpfs;
CREATE MACRO ndist(s) AS upper(strip_accents(trim(regexp_replace(s,'^Distrito de ','' ))));
WITH vut AS (
  SELECT ndist(DISTRITO) d, count(*) vut_licencias, sum(TRY_CAST(UNIDADES_VUT AS DOUBLE)) vut_unidades
  FROM read_xlsx('{xlsx}') WHERE DISTRITO IS NOT NULL GROUP BY 1),
ry AS (SELECT max("Año") m FROM read_parquet('{CM}/data/parquet_tab/1934430.parquet') WHERE Valor<>'-'),
rent AS (
  SELECT upper(strip_accents(trim(regexp_extract(Concepto,'distrito de (.*) del municipio',1)))) d,
         round(TRY_CAST(Valor AS DOUBLE),1) rent_idx_2015
  FROM read_parquet('{CM}/data/parquet_tab/1934430.parquet'), ry
  WHERE "Año"=ry.m AND Concepto ILIKE '%distrito de %' AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL)
SELECT v.d AS distrito, v.vut_licencias, CAST(v.vut_unidades AS INT) vut_unidades, r.rent_idx_2015
FROM vut v LEFT JOIN rent r USING(d) ORDER BY v.vut_licencias DESC;
"""
r = subprocess.run(["duckdb","-unsigned","-json","-c",sql], capture_output=True, text=True)
if r.returncode: raise SystemExit(r.stderr[-800:])
rows = json.loads(r.stdout)
total = sum(x["vut_licencias"] for x in rows)
payload = {"_provenance":{"catalog":"city-of-madrid (open data #300694, not yet materialized in catalog)",
            "dataset":"Viviendas de uso turístico con licencia (XLSX) + comunidad 1934430 (rent index by district)",
            "caveat":"LICENSED VUT only — undercounts the real short-term-rental stock"},
           "total_licensed_vut": total, "rows": rows}
(OUT/"city_vut_district.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))
print(f"[vut] {total} licensed VUT across {len(rows)} districts -> data/city_vut_district.json")
for x in rows[:6]:
    print(f"   {x['vut_licencias']:>4}  {x['distrito']:<22} rent_idx={x['rent_idx_2015']}")
