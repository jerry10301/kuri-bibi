"""Data models for price comparison service."""

from msgspec import Struct


class Product(Struct, frozen=True):
    """Represents a product from any platform."""

    name: str
    price: int
    url: str
    platform: str
    # Product photo as the site serves it, or "" when the site did not supply one.
    image: str = ""
    # The listing says it is second-hand or refurbished (二手, 福利品, 認證B級 ...).
    used: bool = False


class SearchResult(Struct):
    """Aggregated search results from all platforms."""

    query: str
    products: list[Product]
    total_count: int


class Comparison(Struct):
    """Search results split into the product searched for and its accessories."""

    main: list[Product]
    accessories: list[Product]
    # How many listings were classified, and how many of those read as accessories,
    # before either list was cut. A pool that is nearly all accessories means the
    # product itself likely sits past the cheapest listings the sites returned.
    pool_size: int = 0
    accessory_count: int = 0
    # More of the product beyond main, for a photo board to draw on when the viewer opens
    # one category: listings the board's searches found but did not put on it.
    extra: list[Product] = []
