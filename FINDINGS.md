# The Madrid housing squeeze — findings (2026-06-05)

A data story told from **two federated Portolan catalogs**, queried in place with DuckDB — no downloads,
no server, every figure re-runnable. Same pattern as the OGC Connect Helsinki demo (federate real
publishers; keep provenance on every number).

**Catalogs**
- **Comunidad de Madrid** — `https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid` (2,578 datasets; regional housing market)
- **City of Madrid** — `https://storage.googleapis.com/carto-portolan-madrid/madrid-city` (within-city geometry & layers)

**Join key:** municipality name, normalized (uppercase + strip accents + move trailing article) →
**0 / 179 unmatched** against the `idem_v_municipios` geometry.

## The story in four numbers

| # | Finding | Number | Source (catalog · dataset) |
|---|---|---|---|
| 1 | **Prices are past the bubble peak.** Appraised home value in Madrid city | **€3,504 → €4,993 /m² (2005→2025, +42%)** | comunidad · `1004050` Valor tasado vivienda libre |
| 2 | **New supply collapsed and never came back.** Region new-build permits | **73,325 (2003) → 18,568 (2025), −75%** | comunidad · `1006023` Visados de dirección de obra nueva |
| 3 | **A steep affordability gradient.** Dearest vs cheapest of the 28 largest municipalities | **Madrid €4,993 vs Aranjuez €1,931 /m² (2.6×)** | comunidad · `1004050` + `idem_v_municipios` |
| 4 | **Rent burden concentrates in the centre.** Madrid city rent, by postal code (2023) | **Salamanca €20.0 vs Villaverde €10.2 /m²/mo (2×)** | comunidad · `1934259` Alquiler €/m²/mes por código postal |

**The squeeze:** demand-driven prices up ~40% in two decades (now above the 2007 peak), while the
pipeline of new homes is a quarter of its mid-2000s rate — and within the city, rents are twice as high in
the central districts as on the southern periphery.

## Figures produced (`data/`, each carries `_provenance`)

| File | Figure | Type |
|---|---|---|
| `affordability_municipios.geojson` | Appraisal €/m² choropleth (28 largest municipios) | map |
| `squeeze_timeseries.json` | Price (Madrid €/m²) vs region new-build permits, 2005–2025 | dual-axis line |
| `city_rent_postal.json` | Rent €/m²/month by Madrid postal code (54 CPs, 2023) | ranked bars / map |
| `transactions_timeseries.json` | Transactions/yr (⚠ region+national not disambiguated — secondary) | line |
| `vacant_homes_municipios.json` | % vacant homes by municipio (⚠ 2001 census — structural, dated) | map |

## Limitations / honesty notes
- **Appraisal €/m² covers only the 28 municipalities >25,000 inhabitants** (the source's scope) — the
  choropleth is the population centres, not all 179 munis.
- **Vacant homes is 2001 census** (only census vintage in `1003254`) — keep as structural context, not "current".
- **Transactions** (`1005017`) mixes Comunidad-de-Madrid and España totals under `Territorio=NULL`; needs
  disambiguation before use as a headline.
- **City tourist-flat layer (VUT)** not yet materialized — `viviendas_uso_turistico` is *catalogued* in the
  city catalog but has no published bytes; fetch from datos.madrid.es to add the "why rents are high in the
  centre" overlay. (Next step.)
- Framing: **descriptive, not causal** — these are market indicators, not an attribution of cause.

## Available but not yet used (strong next layers)
- `1923100` IPV Base 2015 (current price index) · `1934445` rent index by municipality ·
  `1934430` rent index by city district · `1916304` household income (for a true affordability *ratio*) ·
  `1006046/1006047` free vs protected housing · `1900036` housing stock.

## Next step
Pick the presentation (scrollytelling page vs full Helsinki-style federation webapp) and build it on these
figures. See `QUERIES.md` for every query; `tools/analyze.py` regenerates all of `data/`.
