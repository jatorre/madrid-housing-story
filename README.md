# The Madrid Housing Squeeze — a federated data story

A data story about housing in Madrid, told from **two federated [Portolan](https://github.com/jatorre/portolan-catalog-template) catalogs**
queried in place with DuckDB — no downloads, no server, every figure re-runnable with its provenance.
Built in the spirit of the OGC Connect Helsinki demo (federate real publishers; keep the publisher + query on
every number).

**Thesis:** demand-driven prices are back above the 2007 peak while new supply runs at a quarter of its
mid-2000s rate — and within the city the rent burden concentrates in the centre. See **[`FINDINGS.md`](FINDINGS.md)**.

## Catalogs used
- **Comunidad de Madrid** — `https://storage.googleapis.com/carto-portolan-madrid/comunidad-madrid` — regional housing market (prices, permits, rents, stock).
- **City of Madrid** — `https://storage.googleapis.com/carto-portolan-madrid/madrid-city` — within-city geometry & layers.

## Reproduce
```bash
python3 tools/analyze.py     # runs the federated DuckDB queries → data/*.json + data/*.geojson
```
Every query is in **[`QUERIES.md`](QUERIES.md)**; every output JSON carries a `_provenance` block.

## Status
**Analysis phase complete** — figures validated in `data/`. Presentation (scrollytelling page vs full
Helsinki-style federation webapp) is the next step. Open items in `FINDINGS.md` (city tourist-flat overlay,
affordability *ratio* vs income, current rent index).

## Layout
```
FINDINGS.md        the story + headline numbers + provenance + honesty notes
QUERIES.md         every figure's DuckDB query
tools/analyze.py   federated analysis → data/
data/*.json|geojson  figure-ready outputs (git-tracked; small)
```
