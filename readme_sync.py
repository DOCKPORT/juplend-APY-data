"""README JSON shape block sync for the Juplend APY data."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

from json_format import render_document

ROOT: Final[Path] = Path(__file__).resolve().parent
README_PATH: Final[Path] = ROOT / "README.md"
README_START: Final[str] = "<!-- json-shape:start -->"
README_END: Final[str] = "<!-- json-shape:end -->"
SHAPE_ROWS: Final[int] = 2
SHAPE_SYMBOL: Final[str] = "USDC"


def readme_preview(document: dict[str, Any]) -> dict[str, Any]:
    """Return the short document for the README JSON shape block."""
    history = document["series"][SHAPE_SYMBOL]["history"]
    return {
        "meta": document["meta"],
        "series": {SHAPE_SYMBOL: {"history": history[-SHAPE_ROWS:]}},
    }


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
