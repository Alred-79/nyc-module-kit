# Data sources

| File | What it holds |
|---|---|
| [MASTER_LIST.md](MASTER_LIST.md) | Every listed source and tool with full details. |
| [SOURCES.md](SOURCES.md) | The same sources as a short table. Start here. |
| [AVOID.md](AVOID.md) | What not to use, and what needs care. |
| `apis.json`, `tools.json` | The lists for programs to read. |

## Full catalogs

Every item each portal listed when it was pulled, with a short description.

| File | Portal |
|---|---|
| [nyc_open_data.csv](catalog/nyc_open_data.csv) | New York City |
| [ny_state_open_data.csv](catalog/ny_state_open_data.csv) | New York State |
| [ny_state_health_data.csv](catalog/ny_state_health_data.csv) | New York State health |
| [new_jersey_open_data.csv](catalog/new_jersey_open_data.csv) | New Jersey |
| [us_transportation_data.csv](catalog/us_transportation_data.csv) | U.S. transportation (national) |
| [us_cdc_health_data.csv](catalog/us_cdc_health_data.csv) | U.S. CDC health (national) |
| [gis_ny_state.csv](catalog/gis_ny_state.csv) | New York State map layers |
| [gis_nyc_agency_layers.csv](catalog/gis_nyc_agency_layers.csv) | Map layers from a few city agency ArcGIS accounts (confirm the publisher) |

## Find a dataset

Open a catalog file in a spreadsheet and search the `name`, `description`, `category` or `agency` columns. Large files may not preview on GitHub, so download them. Rows with an `api_url` can be queried directly. Check `data_updated`: many datasets are old or one-off. Map layer files use `service_url` instead.

## Make a first request

No key is needed for the city's open data at light use. This asks for the five newest 311 requests:

```bash
curl -G https://data.cityofnewyork.us/resource/erm2-nwe9.json \
  --data-urlencode '$order=created_date DESC' --data-urlencode '$limit=5'
```

Useful query parts: `$select`, `$where`, `$order`, `$limit`, `$offset`. Heavy use needs a free app token and is rate limited.

## Three habits

1. **Save dated copies.** Many datasets are overwritten in place. `foundation/snapshots.py` does this for you.
2. **Check the newest row,** not just the "updated" date. A portal can show an update while the records are old.
3. **Read the terms** and record the date in your module's manifest.

## Refresh these files

```bash
python3 data-sources/catalog/build_catalog.py
python3 data-sources/catalog/build_gis.py
python3 data-sources/check.py
```

If a check fails with a certificate error, see "Certificate errors" in the [main README](../README.md).
