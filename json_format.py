"""JSON text formatting for the Juplend APY data files."""

from __future__ import annotations

import json
from typing import Any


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
