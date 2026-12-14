"""Secret lookup: environment variables first, then an optional fallback (e.g. Streamlit secrets)."""

from __future__ import annotations

import os
from collections.abc import Callable


def get_secret(name: str, fallback: Callable[[str], str] | None = None) -> str | None:
    value = os.environ.get(name)
    if value:
        return value
    if fallback is not None:
        try:
            return fallback(name) or None
        except Exception:
            return None
    return None
