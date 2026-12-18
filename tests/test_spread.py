"""Offline tests for the board's first look across the price range."""

import itertools

from kuri_bibi.models import Product
from kuri_bibi.spread import anchored_range, band_edges, relevant, spread_pick


def _p(name: str, price: int, platform: str = "momo") -> Product:
    return Product(name=name, price=price, url=f"https://x/{platform}/{name}/{price}", platform=platform)


def test_bands_start_at_the_median_and_double() -> None:
    """Test unset bounds give five doubling bands from where the product itself starts."""
    assert band_edges([10, 20, 100, 200, 300]) == [(100, 200), (201, 400), (401, 800), (801, 1600), (1601, 3200)]


def test_bands_fill_the_range_the_user_set() -> None:
    """Test a set range is split into bands that cover it end to end."""
    bands = band_edges([], 500, 1500)
    assert bands[0][0] == 500
    assert bands[-1][1] == 1500
    assert all(b[0] == a[1] + 1 for a, b in itertools.pairwise(bands))


def test_bands_never_start_below_the_floor() -> None:
    """Test a pool of cheap odds and ends does not start the bands at a few dollars."""
    assert band_edges([5, 8, 9])[0][0] == 50


def test_relevant_drops_listings_that_share_nothing_with_the_query() -> None:
    """Test a site's whole-catalogue answer is dropped, a listing of the same kind kept."""
    assert relevant("316不鏽鋼保溫杯 500ml", "廣口保溫瓶")
    assert not relevant("S&B 特樂口元氣咖哩 1公斤", "廣口保溫瓶")
    assert relevant("Hydro Flask 標準口 24oz", "hydro flask")


def test_spread_pick_takes_an_even_share_from_every_band() -> None:
    """Test each band gives its share and the result is sorted by price."""
    bands = [[_p(f"a{i}", 100 + i) for i in range(20)], [_p(f"b{i}", 500 + i) for i in range(20)]]
    picked = spread_pick(bands, 10)
    assert sum(p.price < 500 for p in picked) == 5
    assert [p.price for p in picked] == sorted(p.price for p in picked)


def test_spread_pick_spreads_within_a_band() -> None:
    """Test a band's share reaches across its prices instead of its cheapest few."""
    picked = spread_pick([[_p(f"n{i}", 100 + i * 10) for i in range(10)]], 2)
    assert [p.price for p in picked] == [100, 150]


def test_spread_pick_skips_near_copies_until_nothing_else_is_left() -> None:
    """Test the same bottle in another colour is taken only to fill the board."""
    band = [_p("【鍋寶】超真空保溫瓶500ml 紅", 100), _p("【鍋寶】超真空保溫瓶500ml 藍", 101), _p("膳魔師 保溫杯", 300)]
    assert [p.price for p in spread_pick([band], 2)] == [100, 300]
    assert len(spread_pick([band], 3)) == 3


def test_a_short_band_leaves_its_share_to_the_others() -> None:
    """Test the board still fills when the top band has only one listing."""
    bands = [[_p(f"a{i}", 100 + i) for i in range(10)], [_p("top", 2000)]]
    assert len(spread_pick(bands, 6)) == 6


def test_anchored_range_spans_eight_times_either_way_of_the_typical_price() -> None:
    """Test a tablet's typical price, not its cheap cables, sets where the bands sit."""
    assert anchored_range(11090) == (1386, 88720)
    assert band_edges([], *anchored_range(11090))[0][0] == 1386


def test_anchored_range_keeps_the_users_bounds_and_a_floor() -> None:
    """Test a user's bound wins, and a cheap product's range does not start below the floor."""
    assert anchored_range(11090, min_price=5000) == (5000, 88720)
    assert anchored_range(11090, max_price=20000) == (1386, 20000)
    assert anchored_range(120) == (50, 960)
