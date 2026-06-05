# Queries — every figure is re-runnable

All anonymous, in place, no credentials. `CM` = comunidad catalog base
(`https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid`).
`tools/analyze.py` runs all of these and writes `data/`. Prelude for every query:

```sql
INSTALL httpfs;LOAD httpfs; INSTALL spatial;LOAD spatial; INSTALL iceberg;LOAD iceberg;
SET geometry_always_xy=true;
-- cross-source municipality join key (0/179 unmatched vs idem_v_municipios):
CREATE MACRO norm(s) AS (trim(regexp_replace(regexp_replace(
  upper(strip_accents(s)),'^(.*?),?\s*\((LA|EL|LOS|LAS)\)$','\2 \1'),'\s+',' ','g')));
```

### 1 · Affordability map — appraisal €/m² by municipio + geometry
```sql
WITH y AS (SELECT max("Año") m FROM read_parquet('$CM/data/parquet_tab/1004050.parquet')
           WHERE "Tipo territorio"='Municipios' AND Valor<>'-'),
v AS (SELECT norm(Territorio) k, TRY_CAST(Valor AS DOUBLE) eur_m2
      FROM read_parquet('$CM/data/parquet_tab/1004050.parquet'), y
      WHERE "Tipo territorio"='Municipios' AND "Año"=y.m AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL),
g AS (SELECT norm(DSMUNICIPIO) k, DSMUNICIPIO,
             ST_AsGeoJSON(ST_Transform(ST_Simplify(geom,50),'EPSG:25830','EPSG:4326')) gj
      FROM read_parquet('$CM/data/parquet/idem_v_municipios.parquet'))
SELECT g.DSMUNICIPIO nombre, v.eur_m2, g.gj FROM g JOIN v USING(k) ORDER BY v.eur_m2 DESC;
```

### 2 · The squeeze — price (Madrid €/m²) vs region new-build permits
```sql
-- price
SELECT TRY_CAST("Año" AS INT) yr, round(TRY_CAST(Valor AS DOUBLE)) eur_m2
FROM read_parquet('$CM/data/parquet_tab/1004050.parquet')
WHERE "Tipo territorio"='Municipios' AND Territorio='Madrid' AND Valor<>'-' ORDER BY yr;
-- new-build permits (region)
SELECT TRY_CAST("Año" AS INT) yr, round(TRY_CAST(Valor AS DOUBLE)) dwellings
FROM read_parquet('$CM/data/parquet_tab/1006023.parquet')
WHERE Concepto='Total visados de dirección de obra nueva para viviendas' AND Valor<>'-' ORDER BY yr;
```

### 3 · City rent €/m²/month by postal code (parse CP + barrio from Concepto)
```sql
WITH y AS (SELECT max("Año") m FROM read_parquet('$CM/data/parquet_tab/1934259.parquet') WHERE Valor<>'-')
SELECT regexp_extract(Concepto,'(28[0-9]{3})',1) cp,
       trim(regexp_extract(Concepto,'28[0-9]{3}-(.*)$',1)) barrio,
       round(TRY_CAST(Valor AS DOUBLE),2) eur_m2_mes
FROM read_parquet('$CM/data/parquet_tab/1934259.parquet'), y
WHERE "Año"=y.m AND TRY_CAST(Valor AS DOUBLE) IS NOT NULL ORDER BY eur_m2_mes DESC;
```

### 4 · Vacant homes % by municipio  (`1003254`, 2001 census — structural context)
### 5 · Transactions/yr  (`1005017` — filter `Concepto='Transacciones inmobiliarias de viviendas'`; disambiguate territory first)

See `tools/analyze.py` for the exact, runnable Python wrapping these.
