"""Shopee (蝦皮購物), Coupang (酷澎) and 博客來 listings, read through the Feebee (飛比價格) price index."""

from collections.abc import Iterator
from contextlib import suppress
from functools import partial
from typing import TYPE_CHECKING
from urllib.parse import parse_qs, quote, urlparse

import msgspec
import never_primp as primp

if TYPE_CHECKING:
    from never_primp import IMPERSONATE

from kuri_bibi.platforms.base import BasePlatform, Candidate


class _Doc(msgspec.Struct):
    """One entry of a search page. Ads and suggestions share the list with products."""

    type: str = ""
    title: str = ""
    ql: int | float | str | None = None  # the listing's price
    image: str = ""
    # Feebee's own "find the same product" link. Its query string carries the listing's
    # real address on the store, which the `url` field hides behind a tracking redirect.
    compare_found_url: str = ""


class _Data(msgspec.Struct):
    docs: list[_Doc] = []


class _Page(msgspec.Struct):
    data: _Data | None = None


_decoder = msgspec.json.Decoder(_Page)


class FeebeePlatform(BasePlatform[list[bytes]]):
    """
    One store's listings, read through Feebee.

    Some stores answer anonymous searches only behind a signed-in, fingerprinted browser
    or a bot check. Feebee indexes their listings and serves them from a plain JSON
    endpoint, so a subclass names the store and this asks Feebee for that store alone.
    Prices are Feebee's last crawl of the listing, which can trail what the store shows
    at that moment.
    """

    __slots__ = ("_impersonate", "_timeout")

    # The endpoint the search page's infinite scroll calls. sort=p is price ascending;
    # prs limits the results to the subclass's _PROVIDERS, Feebee's names for the stores.
    _SEARCH_URL = "https://api.feebee.com.tw/web/search?q={}&sort=p&tab=item&page={}&prs={}"
    _PROVIDERS = ""
    _HOST = ""
    _PAGE_SIZE = 30
    _MAX_PAGES = 4
    # pl/ph restrict the search to a price range on the site.
    PRICE_RANGE_ON_SITE = True

    def __init__(self, impersonate: "IMPERSONATE | None" = "chrome_142", timeout: float = 30.0) -> None:
        self._impersonate = impersonate
        self._timeout = timeout

    async def _fetch(
        self, query: str, max_results: int, *, include_auction: bool = False, min_price: int = 0, max_price: int = 0
    ) -> list[bytes] | None:
        """Fetch as many result pages as max_results needs, concurrently."""
        pages = min(-(-max_results // self._PAGE_SIZE), self._MAX_PAGES)  # ceiling division
        price = (f"&pl={min_price}" if min_price else "") + (f"&ph={max_price}" if max_price else "")

        async with primp.AsyncClient(
            impersonate=self._impersonate,
            impersonate_os="windows",
            timeout=self._timeout,
            headers={"accept": "application/json", "referer": "https://feebee.com.tw/"},
        ) as client:
            requests = [
                partial(client.get, self._SEARCH_URL.format(quote(query), page, self._PROVIDERS) + price) for page in range(1, pages + 1)
            ]
            return await self._fetch_pages(requests)

    def _image(self, image: str) -> str:
        """Return the photo address to use for a listing."""
        return image

    def _listing_id(self, url: str) -> str:
        """Return the store's id for a listing, from its address."""
        return url.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]

    def _extract(self, payload: list[bytes]) -> Iterator[Candidate]:
        """Read the store's listings out of each page body."""
        for body in payload:
            with suppress(msgspec.DecodeError):
                page = _decoder.decode(body)
                if not page.data:
                    continue
                for doc in page.data.docs:
                    if not doc.type.startswith("items") or doc.ql is None:
                        continue
                    found = parse_qs(urlparse(doc.compare_found_url).query)
                    url = (found.get("url") or [""])[0]
                    # Only a direct address on the store is kept: the alternative is
                    # Feebee's tracking redirect, and the listing id comes from this address.
                    if urlparse(url).hostname != self._HOST:
                        continue
                    image = self._image((found.get("image") or [""])[0] or doc.image)
                    yield Candidate(id=self._listing_id(url), name=doc.title, price=doc.ql, url=url, image=image)


class FeebeeShopeePlatform(FeebeePlatform):
    """Shopee (蝦皮購物): Shopee itself and its curated-seller shelf."""

    __slots__ = ()

    name = "shopee"
    _PROVIDERS = "spstore,spstorevip"
    _HOST = "shopee.tw"

    def _image(self, image: str) -> str:
        """Return Shopee's thumbnail of a full-size photo (about 1/7 the bytes); anything else as is."""
        if image.startswith("https://cf.shopee.tw/file/") and not image.endswith("_tn"):
            return f"{image}_tn"
        return image


class FeebeeCoupangPlatform(FeebeePlatform):
    """Coupang (酷澎). Its own search now refuses scripts at Akamai's bot check."""

    __slots__ = ()

    name = "coupang"
    _PROVIDERS = "coupang"
    _HOST = "www.tw.coupang.com"

    def _image(self, image: str) -> str:
        """Return the photo over HTTPS; Feebee keeps Coupang's CDN addresses as http."""
        return "https://" + image.removeprefix("http://") if image.startswith("http://") else image

    def _listing_id(self, url: str) -> str:
        """Return the vendorItemId: one product page holds several sellers' offers."""
        return (parse_qs(urlparse(url).query).get("vendorItemId") or [super()._listing_id(url)])[0]


class FeebeeBooksPlatform(FeebeePlatform):
    """博客來. Its own search now asks for Cloudflare's human check."""

    __slots__ = ()

    name = "books"
    _PROVIDERS = "books"
    _HOST = "www.books.com.tw"
