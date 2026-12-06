"""Related independent business categories for common discovery references."""

RELATED_CATEGORIES = {
    "burlington": ("vintage store", "discount store"),
    "starbucks": ("independent cafe",),
    "barnes & noble": ("local bookstore", "used bookstore"),
    "museum": ("gallery", "art supply store"),
    "italian restaurant": ("bakery", "dessert cafe"),
}


def related_categories(reference: str) -> list[str]:
    """Return categories for a reference after normalizing case and whitespace."""
    key = " ".join(reference.casefold().split())
    return list(RELATED_CATEGORIES.get(key, ()))
