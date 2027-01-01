# juplend-APY-data

[![Update APY data](https://github.com/DOCKPORT/juplend-APY-data/actions/workflows/update-data.yml/badge.svg?branch=main)](https://github.com/DOCKPORT/juplend-APY-data/actions/workflows/update-data.yml)

Free APY history for Jupiter Lend Earn tokens on Solana, as one public JSON file.


## Endpoint

```text
https://raw.githubusercontent.com/DOCKPORT/juplend-APY-data/main/Data/juplend-apy.json
```

- No API key.
- No request limit.
- No signup.


## What you get

- Daily total APY for 8 currencies.
- History from 22 November 2026.
- One new point each day.
- A flat JSON file that any app, script, or sheet can read.

## Currencies

| Symbol | Token |
| --- | --- |
| `USDC` | USD Coin |
| `USDT` | Tether USD |
| `USDS` | Sky Dollar |
| `USDG` | Global Dollar |
| `USDGO` | USDGO |
| `JUPUSD` | Jupiter USD |
| `SOL` | Solana |
| `EURC` | Euro Coin |

## How to use it

Fetch the raw URL with any HTTP client. The file needs no headers.

- Simple `GET` request. Parse the JSON body.
- Read `meta` for `apy_unit`, `generated_utc`, `first_date`, and `last_date`.
- Read `series[SYMBOL].history` for the daily rows.
- Each row holds `date` in `YYYY-MM-DD` form and `apy`. The `meta.apy_unit`
  field states that the unit is a percentage.

## JSON shape

The block shows the current `meta` object and the 2 latest rows of the `USDC`
series. The daily update keeps this block in step with the JSON file.

<!-- json-shape:start -->
```json
{
 "meta": {
  "generated_utc": "2027-01-01T07:54:17Z",
  "source": "RatesTotalAPYPlot",
  "apy_unit": "percent",
  "series_count": 8,
  "day_count": 41,
  "first_date": "2026-11-22",
  "last_date": "2027-01-01"
 },
 "series": {
  "USDC": {
   "history": [
    { "date": "2026-12-31", "apy": 6.940241 },
    { "date": "2027-01-01", "apy": 4.060263 }
   ]
  }
 }
}
```
<!-- json-shape:end -->

## Data

The rates come from the Jupiter Lend API. The APY value is total APY: supply
APY plus rewards APY. Records come from our own daily snapshots.

Related project: [mr.juplend](https://github.com/DOCKPORT/mr.juplend) shows the
latest rates and history charts.

## Notes

- The file is updated one time each day.
- Values are for information only. They are not financial advice.
- The data is free to use.

