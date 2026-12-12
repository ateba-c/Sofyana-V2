"""
French regional variant helpers (upgrades.md §5.6, Decision 8).

'qc' (OQLF, Québec & US) is the active variant now; 'fr' (France / francophone Africa)
can be added later by tagging only variant-specific entries in quiz/french/data/*.json.
"""
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings

DATA_DIR = Path(__file__).resolve().parent / 'data'


def active_variant() -> str:
    return (getattr(settings, 'FRENCH_VARIANT', 'qc') or 'qc').strip().lower()


def filter_variant(items, variant=None):
    """Keep items with no 'variant' tag (shared) or matching the active variant."""
    v = (variant or active_variant()).lower()
    out = []
    for item in items:
        iv = item.get('variant') if isinstance(item, dict) else None
        if not iv or iv == 'all' or iv == v or (isinstance(iv, list) and v in iv):
            out.append(item)
    return out


@lru_cache(maxsize=32)
def load_data(filename: str):
    """Load a versioned JSON dataset from quiz/french/data/."""
    with open(DATA_DIR / filename, encoding='utf-8') as fh:
        return json.load(fh)
