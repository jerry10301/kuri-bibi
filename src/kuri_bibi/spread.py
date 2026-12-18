"""
Pick a first look at a product across its whole price range, not just its cheapest listings.

Every site is searched cheapest-first, so the first N results of a search all sit in one
narrow price band. To show what kinds of a product exist, the board searches several price
bands and takes an even share from each, spread over platforms and over different listings.
"""

import re
from collections.abc import Iterable, Sequence

from kuri_bibi.models import Product

# Price bands for the first look: each band's top is twice its bottom, so five bands span
# 32x - from a plain store-brand bottle to the premium brands.
BANDS = 5
BAND_RATIO = 2.0

# The first band starts at the median price of an unbounded cheapest-first search: past
# the parts, refills and cases that lead it, where the product itself starts.
_MIN_FLOOR = 50

_CJK = re.compile(r"[一-鿿]+")
_LATIN = re.compile(r"[a-z0-9]{2,}")
# Leading store tags (【品牌】, [現貨]) say little about what the listing is.
_TAG = re.compile(r"[【\[(（][^】\])）]*[】\])）]")
_SAME_PREFIX = 10


def band_edges(prices: Sequence[int], min_price: int = 0, max_price: int = 0) -> list[tuple[int, int]]:
    """
    Price bands to search, low to high.

    Args:
        prices: Main-product prices from an unbounded cheapest-first search.
        min_price: Where the first band starts, when the user set it.
        max_price: Where the last band ends, when the user set it.
    """
    if min_price and max_price:
        low, high = min_price, max_price
    else:
        ordered = sorted(prices)
        low = min_price or max(ordered[len(ordered) // 2] if ordered else _MIN_FLOOR, _MIN_FLOOR)
        high = max_price or int(low * BAND_RATIO**BANDS)
    if high <= low:
        return [(low, high)]
    step = (high / low) ** (1 / BANDS)
    edges = [round(low * step**i) for i in range(BANDS + 1)]
    return [(edges[i] if i == 0 else edges[i] + 1, edges[i + 1]) for i in range(BANDS)]


# Bands around a typical price span ANCHOR_SPAN either way of it. The typical price is
# the median of a store's relevance-ranked first page: the cheapest listings of a search
# can be all parts and look-alikes (e-books and mops for "平板"), so where they sit says
# little about where the product itself is priced.
ANCHOR_SPAN = 8


def anchored_range(typical: int, min_price: int = 0, max_price: int = 0) -> tuple[int, int]:
    """Return the range to split into bands around a typical price, within the user's bounds."""
    low = min_price or max(round(typical / ANCHOR_SPAN), _MIN_FLOOR)
    high = max_price or max(round(typical * ANCHOR_SPAN), low * 2)
    return low, high


def relevant(name: str, query: str) -> bool:
    """
    Whether a listing shares any words with the query.

    Some sites answer an unusual query with their whole catalogue (curry, milk, condoms
    for "廣口保溫瓶"). Any two-character run of the query's Chinese, or any of its Latin
    words, in the name is enough to keep it.
    """
    lowered, text = name.lower(), query.lower()
    grams = {run[i : i + 2] for run in _CJK.findall(text) for i in range(len(run) - 1)}
    grams |= {run for run in _CJK.findall(text) if len(run) == 1}
    words = set(_LATIN.findall(text))
    if not grams and not words:
        return True
    return any(g in lowered for g in grams) or any(w in lowered for w in words)


def _key(name: str) -> str:
    """Cut a name to its start without store tags or spaces, to tell near-copies apart."""
    return re.sub(r"\s+", "", _TAG.sub("", name)).lower()[:_SAME_PREFIX]


def spread_pick(bands: Sequence[Iterable[Product]], count: int) -> list[Product]:
    """
    Take an even share of `count` from each band, spread across the band's prices.

    Within a band, the share is taken at evenly spaced points of its price-sorted
    listings, each point moving up to the next listing whose name does not start like
    one already taken (the same bottle in another colour or size). Near-copies fill in
    only when nothing else is left, and a band short of listings leaves its share to
    the others.
    """
    seen_urls: set[str] = set()
    pools: list[list[Product]] = []
    for band in bands:
        pool = []
        for product in sorted(band, key=lambda p: p.price):
            if product.url not in seen_urls:
                seen_urls.add(product.url)
                pool.append(product)
        if pool:
            pools.append(pool)

    taken: list[Product] = []
    taken_urls: set[str] = set()
    taken_keys: set[str] = set()

    def take(pool: list[Product], quota: int, allow_copies: bool) -> None:
        free = [p for p in pool if p.url not in taken_urls]
        for k in range(min(quota, len(free))):
            start = (k * len(free)) // quota
            for product in free[start:] + free[:start]:
                if product.url in taken_urls or (not allow_copies and _key(product.name) in taken_keys):
                    continue
                taken.append(product)
                taken_urls.add(product.url)
                taken_keys.add(_key(product.name))
                break

    for i, pool in enumerate(pools):
        take(pool, count // len(pools) + (1 if i < count % len(pools) else 0), allow_copies=False)
    for allow_copies in (False, True):
        for pool in pools:
            if len(taken) < count:
                take(pool, count - len(taken), allow_copies)
    return sorted(taken, key=lambda p: p.price)
