"""Yahoo Shopping (Yahoo購物中心) platform implementation."""

from collections.abc import Iterator
from contextlib import suppress
from typing import TYPE_CHECKING
from urllib.parse import quote

import msgspec
import never_primp as primp

if TYPE_CHECKING:
    from never_primp import IMPERSONATE

from kuri_bibi.platforms.base import BasePlatform, Candidate

# The search page is server-rendered and embeds its results as JSON in this script tag.
# Yahoo's own page no longer calls the GraphQL endpoint for a search, and the persisted
# query hash this adapter used to send was retired (PersistedQueryNotFound) in 2026,
# so the page is the only source.
_ISOREDUX_START = b'<script id="isoredux-data" type="mime/invalid">'
_ISOREDUX_END = b"</script>"


class _YahooProduct(msgspec.Struct):
    """Yahoo Shopping product from API response."""

    ec_title: str = ""
    ec_price: float = 0.0
    ec_item_url: str = ""
    ec_productid: str = ""
    # Usually an absolute URL, but some hits carry only a bare file name here
    # ("p0891265109228-item-678axf4x1000x1000-m.jpg"); ec_img_uri then holds the URL.
    ec_image: str = ""
    ec_img_uri: str = ""


class _EcSearch(msgspec.Struct):
    hits: list[_YahooProduct] = []


class _Search(msgspec.Struct):
    ecsearch: _EcSearch = msgspec.field(default_factory=_EcSearch)


class _IsoreduxData(msgspec.Struct):
    search: _Search = msgspec.field(default_factory=_Search)


_html_decoder = msgspec.json.Decoder(_IsoreduxData, strict=False)


class YahooShoppingPlatform(BasePlatform[list]):
    """Yahoo Shopping (Yahoo購物中心) platform."""

    __slots__ = ("_impersonate", "_timeout")

    name = "yahoo_shopping"
    _HTML_URL = "https://tw.buy.yahoo.com/search/product"
    # sort=price is the site's price-ascending sort; the pipeline confirms the order.
    # minp/maxp are the page's own price-filter parameters; either works alone.
    PRICE_RANGE_ON_SITE = True

    def __init__(
        self,
        impersonate: "IMPERSONATE | None" = "chrome_142",
        timeout: float = 30.0,
    ) -> None:
        self._impersonate = impersonate
        self._timeout = timeout

    async def _fetch(
        self, query: str, max_results: int, *, include_auction: bool = False, min_price: int = 0, max_price: int = 0
    ) -> list | None:
        """Read hits out of the isoredux blob embedded in the rendered search page."""
        async with primp.AsyncClient(
            impersonate=self._impersonate,
            impersonate_os="windows",
            timeout=self._timeout,
            http2_only=True,
            headers={"accept": "text/html,application/xhtml+xml"},
        ) as client:
            with suppress(Exception):
                resp = await client.get(self._search_url(query, min_price, max_price))
                if resp.status_code != 200:
                    return None

                start = resp.content.find(_ISOREDUX_START)
                if start == -1:
                    return None
                start += len(_ISOREDUX_START)
                if (end := resp.content.find(_ISOREDUX_END, start)) == -1:
                    return None
                return _html_decoder.decode(resp.content[start:end]).search.ecsearch.hits
        return None

    def _search_url(self, query: str, min_price: int = 0, max_price: int = 0) -> str:
        """Build the search URL, naming only the price bounds that are set."""
        url = f"{self._HTML_URL}?p={quote(query)}&sort=price"
        if min_price:
            url += f"&minp={min_price}"
        if max_price:
            url += f"&maxp={max_price}"
        return url

    def _extract(self, payload: list) -> Iterator[Candidate]:
        """Read hits out of a response."""
        for item in payload:
            if not item.ec_item_url:
                continue
            # Unlike Yahoo Auction this property exposes no variant range - only
            # ec_listprice (the pre-discount price) and ec_price - so nothing to pass on.
            image = item.ec_image if item.ec_image.startswith("http") else item.ec_img_uri
            yield Candidate(id=item.ec_productid, name=item.ec_title, price=item.ec_price, url=item.ec_item_url, image=image)
