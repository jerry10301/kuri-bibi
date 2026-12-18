"""PChome platform implementation."""

from collections.abc import Iterator
from contextlib import suppress
from functools import partial
from typing import TYPE_CHECKING
from urllib.parse import quote

import msgspec
import never_primp as primp

if TYPE_CHECKING:
    from never_primp import IMPERSONATE

from kuri_bibi.platforms.base import BasePlatform, Candidate


class _PChomeProd(msgspec.Struct, rename="pascal"):
    """PChome product from API response (v4.3 capitalises every field)."""

    id: str
    name: str
    price: int
    pic_b: str = ""


class _PChomeResponse(msgspec.Struct, rename="pascal"):
    """PChome API response."""

    prods: list[_PChomeProd] = []


_decoder = msgspec.json.Decoder(_PChomeResponse)


class PChomePlatform(BasePlatform[list[bytes]]):
    """PChome 24h shopping platform."""

    __slots__ = ("_impersonate", "_timeout")

    name = "pchome"
    # sort=prc/ac picks WHICH items come back (the cheapest), but pages are
    # fetched concurrently and concatenated, so the pipeline orders the result.
    # v3.3 was retired in late 2026 (404 "File not found"); v4.3 serves the same
    # query parameters with PascalCase field names (Prods, Id, Name, Price, PicB).
    _BASE_URL = "https://ecshweb.pchome.com.tw/search/v4.3/all/results"
    _PRODUCT_URL = "https://24h.pchome.com.tw/prod/{}"
    # PicB is a path on PChome's image CDN, e.g. /items/DMBN1AB900G44JW/000001_1697710181.jpg
    _IMAGE_HOST = "https://cs-a.ecimg.tw"
    # PChome marks add-on items with this prefix and exposes no field for them. They
    # cannot be bought on their own, so their price is not one a shopper can pay.
    _ADD_ON_MARKER = "【加價購】"
    _PAGE_SIZE = 20
    _MAX_PAGES = 5
    # The API takes price=min-max as a server-side range, inclusive at both ends. It
    # rejects an open end ("5000-" is a 400), so a missing bound is filled in.
    PRICE_RANGE_ON_SITE = True
    _PRICE_CEILING = 99_999_999

    def __init__(self, impersonate: "IMPERSONATE | None" = "chrome_142", timeout: float = 30.0) -> None:
        self._impersonate = impersonate
        self._timeout = timeout

    async def _fetch(
        self, query: str, max_results: int, *, include_auction: bool = False, min_price: int = 0, max_price: int = 0
    ) -> list[bytes] | None:
        """Fetch as many result pages as max_results needs, concurrently."""
        pages = min(-(-max_results // self._PAGE_SIZE), self._MAX_PAGES)  # ceiling division

        async with primp.AsyncClient(impersonate=self._impersonate, timeout=self._timeout, http2_only=True) as client:
            requests = [partial(client.get, self._page_url(query, p, min_price, max_price)) for p in range(1, pages + 1)]
            return await self._fetch_pages(requests)

    async def typical_price(self, query: str) -> int | None:
        """
        Return the median price of the site's relevance-ranked first page, or None.

        Search results are fetched cheapest-first, which for a broad word ("平板") is all
        cables and cases. PChome's own relevance order puts the product itself first, so
        its first page says what the product usually costs.
        """
        with suppress(Exception):
            async with primp.AsyncClient(impersonate=self._impersonate, timeout=self._timeout, http2_only=True) as client:
                resp = await client.get(f"{self._BASE_URL}?q={quote(query)}&page=1")
                if resp.status_code == 200:
                    prices = sorted(p.price for p in _decoder.decode(resp.content).prods if p.price > 0 and self._ADD_ON_MARKER not in p.name)
                    if len(prices) >= 5:
                        return prices[len(prices) // 2]
        return None

    def _page_url(self, query: str, page: int, min_price: int = 0, max_price: int = 0) -> str:
        """Build one result page's URL, with the price range only when a bound is set."""
        url = f"{self._BASE_URL}?q={quote(query)}&page={page}&sort=prc/ac"
        if min_price or max_price:
            url += f"&price={min_price}-{max_price or self._PRICE_CEILING}"
        return url

    def _extract(self, payload: list[bytes]) -> Iterator[Candidate]:
        """Read products out of each page body."""
        for body in payload:
            with suppress(msgspec.DecodeError):
                for item in _decoder.decode(body).prods:
                    if self._ADD_ON_MARKER in item.name:
                        continue
                    yield Candidate(
                        id=item.id,
                        name=item.name,
                        price=item.price,
                        url=self._PRODUCT_URL.format(item.id),
                        image=f"{self._IMAGE_HOST}{item.pic_b}" if item.pic_b else "",
                    )
