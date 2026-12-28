#!/usr/bin/env python3
"""Fetch the Juplend total APY history from Turso and write the JSON file."""

from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

import requests

TIMEOUT_SECONDS: Final[float] = 20.0
MAX_RETRIES: Final[int] = 2
RETRY_STATUS: Final[frozenset[int]] = frozenset({429, 502, 503, 504})
RETRY_PAUSE_SECONDS: Final[float] = 2.0

PIPELINE_PATH: Final[str] = "/v2/pipeline"
URL_PREFIXES: Final[tuple[str, ...]] = ("libsql://", "turso://", "https://", "http://")
TABLE: Final[str] = "RatesTotalAPYPlot"
SYMBOLS: Final[tuple[str, ...]] = (
    "USDC",
    "USDT",
    "USDS",
    "USDG",
    "USDGO",
    "JUPUSD",
    "SOL",
    "EURC",
)
APY_DECIMALS: Final[int] = 6

ROOT: Final[Path] = Path(__file__).resolve().parent
OUTPUT_PATH: Final[Path] = ROOT / "Data" / "juplend-apy.json"
README_PATH: Final[Path] = ROOT / "README.md"
KEYS_PATH: Final[Path] = ROOT / "turso_keys"
README_START: Final[str] = "<!-- json-shape:start -->"
README_END: Final[str] = "<!-- json-shape:end -->"
SHAPE_ROWS: Final[int] = 2
KEY_NAMES: Final[dict[str, str]] = {
    "read": "TURSO_READ_TOKEN",
    "libsql": "TURSO_URL",
}
COLUMNS: Final[str] = ", ".join(
    ("fetched_at", *(symbol.lower() for symbol in SYMBOLS))
)
SELECT_SQL: Final[str] = f"SELECT {COLUMNS} FROM {TABLE} ORDER BY fetched_at"


class BuildError(RuntimeError):
    """Raised when the data fetch or the JSON write fails."""


def read_keys_file(path: Path) -> dict[str, str]:
    """Return the key values from the local turso_keys file.

    The token line uses the "read: <token>" form. The URL line is a bare
    database URL, such as "libsql://host".
    """
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if text.startswith(URL_PREFIXES):
            values["libsql"] = text
            continue
        name, separator, value = text.partition(":")
        key = name.strip().lower()
        if separator and key in KEY_NAMES:
            values[key] = value.strip()
    return values


def credentials() -> tuple[str, str]:
    """Return the Turso URL and read token. Use the local file as a fallback."""
    url = os.getenv("TURSO_URL", "").strip()
    token = os.getenv("TURSO_READ_TOKEN", "").strip()
    if not url or not token:
        local = read_keys_file(KEYS_PATH)
        url = url or local.get("libsql", "")
        token = token or local.get("read", "")
    if not url or not token:
        raise BuildError(
            "Missing Turso credentials. Set TURSO_URL and TURSO_READ_TOKEN, "
            "or add the libsql and read lines to turso_keys."
        )
    return url, token


def endpoint_url(url: str) -> str:
    """Return the https pipeline URL for the database."""
    cleaned = url.strip().rstrip("/")
    for prefix in ("libsql://", "turso://"):
        if cleaned.startswith(prefix):
            return "https://" + cleaned[len(prefix) :] + PIPELINE_PATH
    return cleaned + PIPELINE_PATH


def cell_value(cell: dict[str, Any]) -> Any:
    """Return the Python value of one Turso result cell."""
    kind = cell.get("type")
    value = cell.get("value")
    if kind == "null" or value is None:
        return None
    if kind == "integer":
        return int(value)
    if kind == "real":
        return float(value)
    return value

def query_rows(url: str, token: str) -> list[list[Any]]:
    """Run the select statement and return all rows."""
    body = {
        "requests": [
            {"type": "execute", "stmt": {"sql": SELECT_SQL}},
            {"type": "close"},
        ]
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    target = endpoint_url(url)
    response: requests.Response | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = requests.post(
                target, json=body, headers=headers, timeout=TIMEOUT_SECONDS
            )
        except requests.RequestException as error:
            if attempt >= MAX_RETRIES:
                raise BuildError(f"Turso request failed: {error}") from error
            time.sleep(RETRY_PAUSE_SECONDS)
            continue
        if response.status_code in RETRY_STATUS and attempt < MAX_RETRIES:
            time.sleep(RETRY_PAUSE_SECONDS)
            continue
        break

    if response is None:
        raise BuildError("Turso request failed: no response.")
    if response.status_code != 200:
        raise BuildError(
            f"Turso returned status {response.status_code}: "
            f"{response.text[:200]}"
        )
    try:
        payload = response.json()
    except ValueError as error:
        raise BuildError("Turso response is not valid JSON.") from error

    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list) or not results:
        raise BuildError("Turso response has no results.")
    first = results[0]
    if isinstance(first, dict) and first.get("type") == "error":
        message = (first.get("error") or {}).get("message", "unknown error")
        raise BuildError(f"Turso query failed: {message}")

    result = first.get("response", {}).get("result", {})
    raw_rows = result.get("rows") or []
    return [[cell_value(cell) for cell in row] for row in raw_rows]


def daily_rows(rows: Sequence[Sequence[Any]]) -> list[tuple[str, list[Any]]]:
    """Keep one row per day: the last fetched_at of that day."""
    by_date: dict[str, tuple[str, list[Any]]] = {}
    for row in rows:
        stamp = str(row[0] or "").strip()
        if len(stamp) < 10:
            continue
        day = stamp[:10]
        values = list(row[1:])
        current = by_date.get(day)
        if current is None or stamp >= current[0]:
            by_date[day] = (stamp, values)
    return [by_date[day] for day in sorted(by_date)]


def apy_value(value: Any) -> float | None:
    """Return a rounded APY number, or None for an empty or invalid value."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number, APY_DECIMALS)


def make_document(rows: Sequence[Sequence[Any]]) -> dict[str, Any]:
    """Return the JSON document."""
    days = daily_rows(rows)
    dates = [stamp[:10] for stamp, _ in days]
    series: dict[str, dict[str, Any]] = {}
    for index, symbol in enumerate(SYMBOLS):
        history = []
        for stamp, values in days:
            apy = apy_value(values[index])
            if apy is not None:
                history.append({"date": stamp[:10], "apy": apy})
        series[symbol] = {"history": history}
    meta: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": TABLE,
        "apy_unit": "percent",
        "series_count": len(SYMBOLS),
        "day_count": len(days),
        "first_date": dates[0] if dates else None,
        "last_date": dates[-1] if dates else None,
    }
    return {"meta": meta, "series": series}


def series_match(path: Path, document: dict[str, Any]) -> bool:
    """Return True when the file holds the same series data."""
    try:
        existing = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(existing, dict):
        return False
    return existing.get("series") == document["series"]


def readme_preview(document: dict[str, Any]) -> dict[str, Any]:
    """Return the short document for the README JSON shape block."""
    symbol = SYMBOLS[0]
    history = document["series"][symbol]["history"]
    return {
        "meta": document["meta"],
        "series": {symbol: {"history": history[-SHAPE_ROWS:]}},
    }


def render_document(document: dict[str, Any]) -> str:
    """Return the JSON text, with one line per history row."""
    lines = ["{", ' "meta": {']
    meta_items = list(document["meta"].items())
    for index, (key, value) in enumerate(meta_items):
        comma = "," if index < len(meta_items) - 1 else ""
        lines.append(f"  {json.dumps(key)}: {json.dumps(value)}{comma}")
    lines.append(" },")
    lines.append(' "series": {')
    series_items = list(document["series"].items())
    for series_index, (symbol, entry) in enumerate(series_items):
        series_comma = "," if series_index < len(series_items) - 1 else ""
        rows = entry["history"]
        lines.append(f"  {json.dumps(symbol)}: {{")
        lines.append('   "history": [')
        for row_index, row in enumerate(rows):
            comma = "," if row_index < len(rows) - 1 else ""
            pairs = ", ".join(
                f"{json.dumps(key)}: {json.dumps(value)}"
                for key, value in row.items()
            )
            lines.append(f"    {{ {pairs} }}{comma}")
        lines.append("   ]")
        lines.append(f"  }}{series_comma}")
    lines.extend([" }", "}"])
    return "\n".join(lines)


def shape_block(document: dict[str, Any]) -> str:
    """Return the fenced JSON block for the README."""
    preview = readme_preview(document)
    return "```json\n" + render_document(preview) + "\n```"


def update_readme(document: dict[str, Any]) -> bool:
    """Write the JSON shape block in the README. Return True on a change."""
    if not README_PATH.is_file():
        return False
    text = README_PATH.read_text(encoding="utf-8")
    start = text.find(README_START)
    end = text.find(README_END)
    if start < 0 or end < start:
        return False
    block = shape_block(document)
    new_text = (
        text[: start + len(README_START)]
        + "\n"
        + block
        + "\n"
        + text[end:]
    )
    if new_text == text:
        return False
    README_PATH.write_text(new_text, encoding="utf-8")
    return True


def main() -> int:
    """Fetch the data and write the JSON file."""
    try:
        url, token = credentials()
        rows = query_rows(url, token)
    except BuildError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    document = make_document(rows)
    if OUTPUT_PATH.is_file() and series_match(OUTPUT_PATH, document):
        print(f"No change. {OUTPUT_PATH} is current.")
        return 0
    text = render_document(document) + "\n"
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(text, encoding="utf-8")
    meta = document["meta"]
    print(
        f"Wrote {OUTPUT_PATH} with {meta['series_count']} series "
        f"and {meta['day_count']} days."
    )
    if update_readme(document):
        print(f"Updated the JSON shape block in {README_PATH}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

