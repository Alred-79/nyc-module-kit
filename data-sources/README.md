# Data sources

| File | What it holds |
|---|---|
| [SOURCES.md](SOURCES.md) | Hand-picked free sources by topic, with example requests and the latest check result. Start here. |
| [catalog/nyc_open_data.csv](catalog/nyc_open_data.csv) | Every item in the NYC Open Data catalog when it was pulled. |
| [catalog/ny_state_open_data.csv](catalog/ny_state_open_data.csv) | Every item in the New York State catalog when it was pulled. |
| [AVOID.md](AVOID.md) | What not to use, and what needs care. |
| `apis.json` | The same hand-picked list for programs to read. |

## Find a dataset

Open a catalog file in a spreadsheet and search the `name`, `category` or `agency` columns. Rows with an `api_url` can be queried directly. Check `data_updated`: many datasets are old or one-off.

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
python3 data-sources/check.py
```

If a check fails with a certificate error, see "Certificate errors" in the [main README](../README.md).
