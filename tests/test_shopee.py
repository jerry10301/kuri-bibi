"""
Integration tests for Shopee listings read through Feebee.

These tests make real API calls to verify the platform is working.
Run with: pytest tests/test_shopee.py -v
"""

import pytest

from kuri_bibi.platforms.feebee import FeebeeShopeePlatform

# Every test in this module reaches its platform over the network, so a site outage
# reds it for reasons unrelated to the code. Deselect with `pytest -m "not live"`.
pytestmark = pytest.mark.live


class TestFeebeeShopee:
    """Test Shopee listings read through Feebee."""

    @pytest.mark.asyncio
    async def test_search_basic(self) -> None:
        """Test basic search returns Shopee listings with prices, links and photos."""
        products = await FeebeeShopeePlatform().search("保溫瓶", max_results=10)
        assert len(products) > 0
        assert all(p.platform == "shopee" for p in products)
        assert all(p.price > 0 for p in products)
        assert all(p.url.startswith("https://shopee.tw/product/") for p in products)
        assert all(p.image.startswith("https://") for p in products)

    @pytest.mark.asyncio
    async def test_search_with_price_range(self) -> None:
        """Test the price range reaches the site and bounds every result."""
        products = await FeebeeShopeePlatform().search("保溫瓶", max_results=40, min_price=500, max_price=900)
        assert len(products) > 0
        assert all(500 <= p.price <= 900 for p in products)

    @pytest.mark.asyncio
    async def test_search_returns_price_ascending(self) -> None:
        """Test results come back cheapest first."""
        products = await FeebeeShopeePlatform().search("保溫瓶", max_results=60)
        assert len(products) > 30, "more than one page was read"
        assert [p.price for p in products] == sorted(p.price for p in products)
