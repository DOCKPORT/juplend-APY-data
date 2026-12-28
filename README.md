# juplend-APY-data

A public JSON file with the full total APY history for Jupiter Lend Earn tokens.

Anyone can use the file as a data source. Fetch the raw GitHub URL of the JSON
file. No key and no request limit apply.

## What it does

- Lists every currency with its complete daily total APY history.
- Starts from the first recorded day and adds one row each day.
- Keeps the data in one static JSON file that any app can read.

## Data source

The data comes from the `RatesTotalAPYPlot` table in the shared Turso
database. The same database serves [mr.juplend](https://github.com/DOCKPORT/mr.juplend).

The table holds one row per day:

- `fetched_at` is the primary key and the time stamp of the snapshot.
- Each currency has its own column: `usdc`, `usdt`, `usds`, `usdg`, `usdgo`,
  `jupusd`, `sol`, `eurc`.
- Each value is the total APY for that currency on that day.

The file holds total APY only. Pool size, liquidity, and utilization data stay
out of scope.

## JSON shape

- `meta` holds `generated_utc` and `series_count`.
- `series` holds one entry per currency, keyed by the symbol in upper case.
- Each series holds `name` and `history`.
- Each `history` row holds the date and the total APY value.
- A day with no value gives a gap. The build does not invent values.

## Update flow

- A GitHub Actions workflow runs one time each day.
- The workflow reads the Turso URL and the read token from GitHub secrets.
- The workflow queries all rows in `RatesTotalAPYPlot`.
- The workflow writes the JSON file and commits it to this repository.
- The raw GitHub URL then serves the new file.

## Secrets

The workflow uses these repository secrets:

- `TURSO_DATABASE_URL` holds the database URL.
- `TURSO_READ_TOKEN` holds the read token.

Credentials stay in secrets. The repository and the JSON file hold no
credentials. The `.gitignore` file excludes the local `turso_keys` file.

## Status

The project is at the start:

- The JSON path and file name are not set.
- The build script is not written.
- The workflow file is not written.
