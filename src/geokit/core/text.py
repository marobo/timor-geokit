"""Name normalization for search. Names themselves are always stored verbatim."""

import unicodedata


def normalize_name(name: str) -> str:
    """Accent-stripped, case-folded, whitespace-collapsed form of ``name``.

    >>> normalize_name("  Liquiçá ")
    'liquica'
    """
    decomposed = unicodedata.normalize("NFKD", name)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())
