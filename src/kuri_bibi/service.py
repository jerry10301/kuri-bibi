"""Price comparison service - MCP-ready interface."""

import asyncio
import heapq
from operator import attrgetter
from typing import TYPE_CHECKING, Literal

from kuri_bibi.classify import accessory_terms, device_tokens, is_accessory, matches_query, searched_kinds
from kuri_bibi.models import Comparison, Product, SearchResult
from kuri_bibi.platforms import (
    Buy123Platform,
    CostcoPlatform,
    ETMallPlatform,
    FeebeeBooksPlatform,
    FeebeeCoupangPlatform,
    FeebeeShopeePlatform,
    MomoPlatform,
    PChomePlatform,
    PconePlatform,
    PxboxPlatform,
    RakutenPlatform,
    RutenPlatform,
    UniProsperityPlatform,
    YahooAuctionPlatform,
    YahooShoppingPlatform,
)
from kuri_bibi.spread import anchored_range, band_edges, relevant, spread_pick
from kuri_bibi.utils import KeywordGroups, flatten

# Per-platform result cap for a classified search: past every adapter's own pool, so
# nothing is cut before accessories are told apart from the product.
CLASSIFY_POOL = 200

# How many price bands the photo board searches at once; see browse().
BAND_CONCURRENCY = 2

# Listings the photo board carries beyond what it shows, spread over the same bands, so a
# category the viewer opens can fill out at once. See gallery.RESERVE_CELL for their photos.
BOARD_RESERVE = 150

# Which platforms a multi-platform fan-out covers. Mirrored as a Literal in mcp_server.
type SearchMode = Literal["full", "fast"]
MODES: frozenset[str] = frozenset({"full", "fast"})

if TYPE_CHECKING:
    from collections.abc import Coroutine

    from kuri_bibi.platforms.base import BasePlatform


class PriceCompareService:
    """Main service for comparing prices across platforms."""

    __slots__ = ("platforms",)

    # A concurrent search costs as much wall-clock as its slowest member, so a site
    # that stalls or refuses connections would otherwise set the latency for all of
    # them. Healthy platforms answer well inside this; a stalled one is simply dropped.
    PLATFORM_TIMEOUT = 3.0
    # The HTTP client runs each request on a worker thread that a timed-out search cannot
    # cancel: the thread stays busy until the client's own timeout. Keeping that close to
    # PLATFORM_TIMEOUT stops abandoned requests from filling the pool and slowing the
    # next search and the photo downloads behind it.
    CLIENT_TIMEOUT = PLATFORM_TIMEOUT + 1.0

    # Platforms that answer a 100-result query inside 0.5s reliably, measured over
    # randomised interleaved runs across 10 queries: median <= 0.5s and worst case
    # <= 1.2s. The rest are excluded by their own server render time, not by anything
    # client-side (pcone ~1.9s, momo ~0.9s, rakuten median 0.59s,
    # ruten median 0.57s with an 8s tail). Every platform stays reachable through the
    # single-platform path regardless of which set a fan-out uses.
    FAST_PLATFORMS = frozenset(
        {"etmall", "pchome", "buy123", "yahoo_auction", "yahoo_shopping", "uniprosperity", "pxbox", "books", "costco", "shopee", "coupang"}
    )

    def __init__(self) -> None:
        self.platforms: dict[str, BasePlatform] = {
            "books": FeebeeBooksPlatform(timeout=self.CLIENT_TIMEOUT),
            "buy123": Buy123Platform(timeout=self.CLIENT_TIMEOUT),
            "costco": CostcoPlatform(timeout=self.CLIENT_TIMEOUT),
            "coupang": FeebeeCoupangPlatform(timeout=self.CLIENT_TIMEOUT),
            "etmall": ETMallPlatform(timeout=self.CLIENT_TIMEOUT),
            "momo": MomoPlatform(timeout=self.CLIENT_TIMEOUT),
            "pchome": PChomePlatform(timeout=self.CLIENT_TIMEOUT),
            "pcone": PconePlatform(timeout=self.CLIENT_TIMEOUT),
            "pxbox": PxboxPlatform(timeout=self.CLIENT_TIMEOUT),
            "rakuten": RakutenPlatform(timeout=self.CLIENT_TIMEOUT),
            "ruten": RutenPlatform(timeout=self.CLIENT_TIMEOUT),
            "shopee": FeebeeShopeePlatform(timeout=self.CLIENT_TIMEOUT),
            "uniprosperity": UniProsperityPlatform(timeout=self.CLIENT_TIMEOUT),
            "yahoo_auction": YahooAuctionPlatform(timeout=self.CLIENT_TIMEOUT),
            "yahoo_shopping": YahooShoppingPlatform(timeout=self.CLIENT_TIMEOUT),
        }

    async def search_all_platforms(
        self,
        query: str,
        max_per_platform: int = 100,
        min_price: int = 0,
        max_price: int = 0,
        require_words: KeywordGroups = None,
        include_auction: bool = False,
        mode: SearchMode = "full",
    ) -> SearchResult:
        """
        Search across platforms concurrently.

        Args:
            mode: "full" queries every platform; "fast" queries only FAST_PLATFORMS,
                trading the slower sites' coverage for a sub-second answer.
        """
        args = (query, max_per_platform, min_price, max_price, require_words)
        platforms = self._select(mode)
        results = await asyncio.gather(
            *(asyncio.wait_for(p.search(*args, include_auction=include_auction), self.PLATFORM_TIMEOUT) for p in platforms),
            return_exceptions=True,
        )
        products = [p for p in flatten(r for r in results if isinstance(r, list)) if matches_query(query, p.name)]
        return SearchResult(query=query, products=products, total_count=len(products))

    def _select(self, mode: SearchMode) -> list["BasePlatform"]:
        """
        Return the platforms a fan-out in this mode should query.

        Raises:
            ValueError: The mode is not one of MODES. A typo would otherwise fall through
                to the full set and quietly cost seconds per call.
        """
        if mode not in MODES:
            msg = f"unknown mode {mode!r}, expected one of {sorted(MODES)}"
            raise ValueError(msg)
        if mode == "fast":
            return [p for name, p in self.platforms.items() if name in self.FAST_PLATFORMS]
        return list(self.platforms.values())

    async def aclose(self) -> None:
        """Release any connection a platform is holding open across searches."""
        for platform in self.platforms.values():
            closer = getattr(platform, "aclose", None)
            if closer is not None:
                await closer()

    async def get_cheapest(
        self,
        query: str,
        top_n: int = 10,
        max_per_platform: int = 50,
        min_price: int = 0,
        max_price: int = 0,
        descending: bool = False,
        require_words: KeywordGroups = None,
        include_auction: bool = False,
        mode: SearchMode = "full",
    ) -> list[Product]:
        """Get top N products sorted by price. Uses heapq for O(n log k)."""
        result = await self.search_all_platforms(query, max_per_platform, min_price, max_price, require_words, include_auction, mode)
        if descending:
            return heapq.nlargest(top_n, result.products, key=attrgetter("price"))
        return heapq.nsmallest(top_n, result.products, key=attrgetter("price"))

    async def compare(
        self,
        query: str,
        top_n: int = 20,
        accessory_n: int = 10,
        min_price: int = 0,
        max_price: int = 0,
        require_words: KeywordGroups = None,
        include_auction: bool = False,
        mode: SearchMode = "full",
        platform: str | None = None,
        descending: bool = False,
    ) -> Comparison:
        """
        Search and split the results into the product itself and its accessories.

        Classification runs over each platform's whole candidate pool, before anything
        is cut to top_n. Cutting first would let the cheap accessories that lead every
        price-sorted pool crowd the product out of its own results.

        Args:
            accessory_n: How many accessories to return alongside, 0 for none.
            platform: Search this one platform only, ignoring mode.
        """
        if platform:
            products = await self.platforms[platform].search(
                query, CLASSIFY_POOL, min_price, max_price, require_words, include_auction=include_auction
            )
            products = [p for p in products if matches_query(query, p.name)]
        else:
            result = await self.search_all_platforms(query, CLASSIFY_POOL, min_price, max_price, require_words, include_auction, mode)
            products = result.products

        terms, tokens, kinds = accessory_terms(query), device_tokens(query), searched_kinds(query)
        main: list[Product] = []
        accessories: list[Product] = []
        for product in products:
            (accessories if is_accessory(product.name, terms, tokens, kinds) else main).append(product)

        pick = heapq.nlargest if descending else heapq.nsmallest
        price = attrgetter("price")
        return Comparison(
            main=pick(top_n, main, key=price),
            accessories=pick(accessory_n, accessories, key=price) if accessory_n > 0 else [],
            pool_size=len(products),
            accessory_count=len(accessories),
        )

    async def _typical_price(self, query: str) -> int | None:
        """Return what the product usually costs, from PChome's relevance order, or None."""
        pchome = self.platforms.get("pchome")
        if not isinstance(pchome, PChomePlatform):
            return None
        try:
            return await asyncio.wait_for(pchome.typical_price(query), self.PLATFORM_TIMEOUT)
        except TimeoutError:
            return None

    async def browse(
        self,
        query: str,
        count: int = 60,
        accessory_n: int = 0,
        min_price: int = 0,
        max_price: int = 0,
        require_words: KeywordGroups = None,
        include_auction: bool = False,
        platform: str | None = None,
    ) -> tuple[Comparison, list[tuple[int, int]]]:
        """
        Search for a first look across the product's whole price range, for the photo board.

        compare() returns the cheapest listings, which all sit in one narrow band. This
        searches a few price bands at once and takes an even share from each, so the board
        shows the kinds of product there are before the user narrows anything down.
        Searches the fast platforms only: six searches over the slow ones take too long.

        Returns:
            The comparison, and the price bands that were searched.
        """
        unbounded = CLASSIFY_POOL * len(self.platforms)

        def search(top_n: int, accessories: int, low: int, high: int) -> "Coroutine[None, None, Comparison]":
            return self.compare(query, top_n, accessories, low, high, require_words, include_auction, "fast", platform)

        typical_task = asyncio.create_task(self._typical_price(query)) if not (min_price and max_price) else None
        base = await search(unbounded, accessory_n, min_price, max_price)
        typical = await typical_task if typical_task else None
        prices = [p.price for p in base.main if relevant(p.name, query)]
        if typical:
            low, high = anchored_range(typical, min_price, max_price)
            bands = band_edges(prices, low, high)
        else:
            bands = band_edges(prices, min_price, max_price)
        # Two bands at a time: with all of them at once, momo, PChome and Shopee refuse
        # some of the requests and those bands come back without them.
        gate = asyncio.Semaphore(BAND_CONCURRENCY)

        async def band(low: int, high: int) -> list[Product]:
            async with gate:
                try:
                    result = await search(unbounded, 0, low, high)
                except Exception:
                    return []
            return [p for p in result.main if relevant(p.name, query)]

        pools = list(await asyncio.gather(*(band(low, high) for low, high in bands)))
        main = spread_pick(pools, count)
        shown = {p.url for p in main}
        extra = spread_pick([[p for p in pool if p.url not in shown] for pool in pools], BOARD_RESERVE)
        return (
            Comparison(
                main=main,
                extra=extra,
                accessories=base.accessories,
                pool_size=sum(len(pool) for pool in pools),
                accessory_count=base.accessory_count,
            ),
            bands,
        )
