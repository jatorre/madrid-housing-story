# The Madrid housing squeeze — findings (2026-06-05)

A data story told from **two federated Portolan catalogs**, queried in place with DuckDB — no downloads,
no server, every figure re-runnable. Same pattern as the OGC Connect Helsinki demo (federate real
publishers; keep provenance on every number).

**Catalogs**
- **Comunidad de Madrid** — `https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid` (2,578 datasets; regional housing market)
- **City of Madrid** — `https://storage.googleapis.com/carto-portolan-madrid/madrid-city` (within-city geometry & layers)

**Join key:** municipality name, normalized (uppercase + strip accents + move trailing article) →
**0 / 179 unmatched** against the `idem_v_municipios` geometry.

## The story in five numbers

| # | Finding | Number | Source (catalog · dataset) |
|---|---|---|---|
| 1 | **Prices are past the bubble peak.** Appraised home value in Madrid city | **€3,504 → €4,993 /m² (2005→2025, +42%)** | comunidad · `1004050` Valor tasado vivienda libre |
| 2 | **New supply collapsed and never came back.** Region new-build permits | **73,325 (2003) → 18,568 (2025), −75%** | comunidad · `1006023` Visados de dirección de obra nueva |
| 3 | **Buying keeps getting harder.** A 90 m² Madrid flat, in years of median household income | **8.5× (2009) → 9.5× (2025)** | comunidad · `1004050` + `1916304` Renta media por hogar |
| 4 | **A steep affordability gradient.** Dearest vs cheapest of the 28 largest municipalities | **Madrid €4,993 vs Aranjuez €1,931 /m² (2.6×)** | comunidad · `1004050` + `idem_v_municipios` |
| 5 | **Rent burden concentrates in the centre.** Madrid city rent, by postal code (2023) | **Salamanca €20.0 vs Villaverde €10.2 /m²/mo (2×)** | comunidad · `1934259` Alquiler €/m²/mes por código postal |

**The squeeze:** demand-driven prices up ~40% in two decades (now above the 2007 peak) and a 90 m² home now
costs ~9.5 years of a household's income, while the pipeline of new homes runs at a quarter of its mid-2000s
rate — and within the city, rents are twice as high in the central districts as on the southern periphery.

### Supporting layers
- **Rents rose broadly, not just downtown:** the rent price index is **119.5–124.3 (Base 2015=100)** across all
  20 city districts (2024) — a ~20–24 % rise everywhere; the *level* differs (figure 5), the *growth* is citywide.
  (comunidad · `1934430`)
- **Protected housing fills only part of the gap:** new protected-housing qualifications are a **median ~20 %**
  of free-housing starts over 2014–2024, and volatile (12–69 %). (comunidad · `1006046` + `1006047`)

### City zoom — where short-term rentals concentrate
**995 licensed tourist dwellings (VUT)** cluster in the central, high-rent districts: **Centro (174)**,
**Tetuán (122)**, **Ciudad Lineal (104)**, **Arganzuela (85)** — the same core where rent €/m² is highest
(figure 5). The "why" behind central rent pressure. *(City of Madrid open data #300694; **licensed VUT only**,
a known undercount of the real short-term-rental stock — `data/city_vut_district.json`.)*

## Figures produced (`data/`, each carries `_provenance`)

| File | Figure | Type |
|---|---|---|
| `affordability_municipios.geojson` | Appraisal €/m² choropleth (28 largest municipios) | map |
| `squeeze_timeseries.json` | Price (Madrid €/m²) vs region new-build permits, 2005–2025 | dual-axis line |
| `affordability_ratio.json` | Years of household income for a 90 m² Madrid flat, 2009–2025 | line |
| `city_rent_postal.json` | Rent €/m²/month by Madrid postal code (54 CPs, 2023) | ranked bars / map |
| `rent_index_district.json` | Rent price index by city district (Base 2015=100, 2024) | bars |
| `supply_mix.json` | Free vs protected housing started, by year | grouped bars |
| `city_vut_district.json` | Licensed tourist dwellings (VUT) by district + rent index | map / bars |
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

## Still open
- **Promote VUT into the city catalog:** it's now materialized for the story (`data/city_vut_district.json`,
  995 licensed flats by district) but still only *catalogued* (not published bytes) in the City Portolan
  catalog — a clean follow-up is to convert + publish it there. Also: the source has addresses but no
  coordinates, so it's district-level; geocoding the `DIRECCION` field would enable a point/heat map.
- `1923100` IPV Base 2015 (current price index) and `1900036` housing stock — available, not yet charted.
- The district rent index has no "Centro" row, so VUT-vs-rent join is null for Centro (the top VUT district).

## Next step
Pick the presentation (scrollytelling page vs full Helsinki-style federation webapp) and build it on these
figures. See `QUERIES.md` for every query; `tools/analyze.py` regenerates all of `data/`.
