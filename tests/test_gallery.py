"""Offline tests for the shared product board."""

import io
import json

import pytest
from fastmcp import Client
from PIL import Image

from kuri_bibi import mcp_server
from kuri_bibi.gallery import contact_sheets, folder_name, numbered, reserve_sprites, thumbnail, write_gallery
from kuri_bibi.models import Comparison, Product

# Xiao Li, the board's mascot: one illustration per mood and the waving animation.
MASCOT = [f"mascot-{m}.webp" for m in ("asking", "found", "happy", "resting", "sorry", "thinking", "wave")]


def _jpeg(color: str = "red", size: tuple[int, int] = (600, 400)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, color).save(out, "JPEG")
    return out.getvalue()


def _png_with_alpha() -> bytes:
    out = io.BytesIO()
    Image.new("RGBA", (300, 300), (0, 0, 0, 0)).save(out, "PNG")
    return out.getvalue()


COMPARISON = Comparison(
    main=[
        Product(name="粉紅保溫瓶", price=300, url="https://shopee.tw/product/1/2", platform="shopee", image="https://x/a"),
        Product(name="二手 保溫瓶", price=200, url="https://a/2", platform="momo", used=True),
    ],
    accessories=[Product(name="杯刷", price=30, url="https://a/3", platform="pchome")],
)


def test_thumbnail_shrinks_and_flattens_to_jpeg() -> None:
    """Test a large image comes back as a JPEG within the thumbnail box, transparency on white."""
    with Image.open(io.BytesIO(thumbnail(_jpeg()) or b"")) as img:
        assert img.format == "JPEG"
        assert max(img.size) <= 240
    with Image.open(io.BytesIO(thumbnail(_png_with_alpha()) or b"")) as img:
        assert img.getpixel((5, 5)) == (255, 255, 255)


def test_thumbnail_returns_none_for_what_is_not_an_image() -> None:
    """Test an HTML error page saved as an image is dropped, not written."""
    assert thumbnail(b"<html>blocked</html>") is None


def test_main_products_are_numbered_before_accessories() -> None:
    """Test numbering runs 1..n through main products first."""
    assert [(no, group, p.name) for no, group, p in numbered(COMPARISON)] == [
        (1, "main", "粉紅保溫瓶"),
        (2, "main", "二手 保溫瓶"),
        (3, "accessory", "杯刷"),
    ]


def test_contact_sheets_hold_25_items_each() -> None:
    """Test 30 items make two sheets, the second only as tall as its rows."""
    thumbs = {no: thumbnail(_jpeg()) or b"" for no in range(1, 31)}
    sheets = contact_sheets(thumbs, list(range(1, 31)))
    assert [s.size for s in sheets] == [(1000, 1000), (1000, 200)]


def test_folder_name_keeps_chinese_and_drops_path_characters() -> None:
    """Test a query becomes one safe folder name."""
    assert folder_name("粉紅 保溫瓶/500ml") == "粉紅-保溫瓶-500ml"
    assert folder_name("../..") == "search"


def test_write_gallery_writes_the_page_its_data_and_the_sheets(tmp_path) -> None:
    """Test the folder holds what the page and Claude each read, with photos only where downloaded."""
    gallery = write_gallery("保溫瓶", numbered(COMPARISON), {1: thumbnail(_jpeg()) or b""}, tmp_path)

    data = json.loads((tmp_path / "items.json").read_text(encoding="utf-8"))
    assert data["query"] == "保溫瓶"
    assert data["board"] == gallery.board
    assert [(i["no"], i.get("sprite"), i["used"], i["platform"]) for i in data["items"]] == [
        (1, {"src": "board-1.jpg", "cell": 0, "cols": 10, "rows": 1}, False, "蝦皮(經飛比)"),
        (2, None, True, "momo"),
        (3, None, False, "PChome"),
    ]
    assert (tmp_path / "index.html").read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
    assert [p.name for p in gallery.files()] == ["index.html", "items.json", "board-1.jpg", *MASCOT]
    with Image.open(tmp_path / "board-1.jpg") as sprite:
        assert sprite.size == (2400, 240)
    assert [p.name for p in gallery.sheets] == ["sheet-1.jpg"]


def test_rebuilding_a_board_drops_the_previous_search_photos(tmp_path) -> None:
    """Test a stale photo from the last search cannot be published with the new one."""
    write_gallery("a", numbered(COMPARISON), {1: thumbnail(_jpeg()) or b"", 2: thumbnail(_jpeg()) or b""}, tmp_path)
    write_gallery("b", numbered(COMPARISON), {}, tmp_path)
    assert sorted(p.name for p in tmp_path.glob("board-*.jpg")) == []


@pytest.mark.asyncio
async def test_browse_products_returns_the_summary_and_sheets(tmp_path, monkeypatch) -> None:
    """Test the MCP tool answers with the item list and contact-sheet images, no structured output."""

    async def fake_browse(*_args, **_kwargs) -> tuple[Comparison, list[tuple[int, int]]]:
        return COMPARISON, [(100, 200), (201, 400)]

    async def no_download(_urls: dict) -> dict:
        return {}

    monkeypatch.setattr(type(mcp_server.service), "browse", fake_browse)
    monkeypatch.setattr("kuri_bibi.gallery._download", no_download)

    async with Client(mcp_server.mcp) as client:
        result = await client.call_tool("browse_products", {"query": "保溫瓶", "output_dir": str(tmp_path)})

    text, guide, *images = result.content
    assert "board: b" in text.text
    # The steps travel with the result: a client keeps only a description's opening text.
    assert guide.text == mcp_server.BOARD_GUIDE
    assert "boards/<board>/picks" in guide.text
    assert "price bands searched (an even share from each): 100-200, 201-400" in text.text
    assert "1 | 300 | 蝦皮(經飛比) |  | 粉紅保溫瓶" in text.text
    assert "3 | 30 | PChome |  | 杯刷 | 配件" in text.text
    assert [i.mimeType for i in images] == ["image/jpeg"]
    assert (tmp_path / "保溫瓶" / "index.html").exists()


WITH_RESERVE = Comparison(
    main=COMPARISON.main,
    accessories=[],
    extra=[Product(name=f"冰霸杯 {n}", price=500 + n, url=f"https://a/r{n}", platform="momo", image="https://x/r") for n in range(12)],
)


def test_reserve_is_numbered_last_and_kept_off_the_contact_sheets(tmp_path) -> None:
    """Test the reserve gets numbers after the board, sprite cells, and no sheet or img file."""
    rows = numbered(WITH_RESERVE)
    assert [group for _, group, _ in rows] == ["main", "main", *["more"] * 12]
    thumbs = {no: thumbnail(_jpeg()) or b"" for no, _, _ in rows}
    gallery = write_gallery("保溫瓶", rows, thumbs, tmp_path)

    data = json.loads((tmp_path / "items.json").read_text(encoding="utf-8"))
    reserve = [i for i in data["items"] if i["group"] == "more"]
    assert [i["no"] for i in reserve] == list(range(3, 15))
    assert all(i["img"] == "" for i in reserve)
    assert reserve[0]["sprite"] == {"src": "more-1.jpg", "cell": 0, "cols": 10, "rows": 2}
    assert reserve[11]["sprite"]["cell"] == 11
    assert [p.name for p in gallery.files()] == [
        "index.html",
        "items.json",
        "board-1.jpg",
        "more-1.jpg",
        *MASCOT,
    ]
    with Image.open(tmp_path / "sheet-1.jpg") as sheet:
        assert sheet.size == (1000, 200)


def test_reserve_sprites_hold_a_hundred_each_and_skip_items_without_photos() -> None:
    """Test 150 reserve photos make two sprites, and a missing photo takes no cell."""
    thumbs = {no: thumbnail(_jpeg()) or b"" for no in range(1, 152) if no != 5}
    sprites = reserve_sprites(thumbs, list(range(1, 152)))
    assert [s.size for s, _ in sprites] == [(1600, 1600), (1600, 800)]
    assert 5 not in sprites[0][1]
    assert sprites[0][1][6] == 4
