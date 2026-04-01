"""Parse raw input into a preliminary dict structure."""

from __future__ import annotations

import json
from typing import Any


def parse_input(raw: str) -> dict[str, Any]:
    """Try to parse *raw* as JSON; fall back to raw text wrapper.

    Returns a dict that the normalizer can work with.  If the input is
    valid JSON it is returned as-is.  Otherwise the raw text is wrapped
    in ``{"raw_text": ...}`` so downstream stages can still process it.
    """
    text = raw.strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
        # JSON array or scalar — wrap it so the normalizer has a dict
        return {"raw_text": text}
    except json.JSONDecodeError:
        return {"raw_text": text}
