# juplend-APY-data

Free APY history for Jupiter Lend Earn tokens on Solana, as one public JSON file.

Jupiter Lend shows today's rates only. This project keeps the full record. Use
the file as a data source for charts, alerts, spread checks, and research.

## Endpoint

```text
https://raw.githubusercontent.com/DOCKPORT/juplend-APY-data/main/Data/juplend-apy.json
```

- No API key.
- No request limit.
- No signup.
- One JSON file for every currency.

## What you get

- Daily total APY for 8 currencies.
- History from 22 November 2026.
- One new point each day.
- A flat JSON file that any app, script, or sheet can read.
- No gaps filled with guesses. A missing day stays missing.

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
- Read `meta` for `generated_utc`, `first_date`, and `last_date`.
- Read `series[SYMBOL].history` for the daily rows.
- Each row holds `date` in `YYYY-MM-DD` form and `apy` as a percent value.

## JSON shape

```json
{
  "meta": {
    "generated_utc": "2026-12-28T19:52:44Z",
    "source": "RatesTotalAPYPlot",
    "series_count": 8,
    "day_count": 37,
    "first_date": "2026-11-22",
    "last_date": "2026-12-28"
  },
  "series": {
    "USDC": {
      "name": "USDC",
      "history": [
        { "date": "2026-11-22", "apy": 4.101896 },
        { "date": "2026-11-23", "apy": 4.237316 }
      ]
    }
  }
}
```

## Data

The rates come from the Jupiter Lend API. The APY value is total APY: supply
APY plus rewards APY. Records come from our own daily snapshots.

Related project: [mr.juplend](https://github.com/DOCKPORT/mr.juplend) shows the
latest rates and history charts.

## Notes

- The file is updated one time each day.
- Values are for information only. They are not financial advice.
- The data is free to use.

