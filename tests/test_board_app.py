"""Offline tests for the board shown inside the chat as an MCP App (ChatGPT, claude.ai)."""

import base64
import io
import json

import pytest
from fastmcp import Client
from PIL import Image

from kuri_bibi import mcp_server
from kuri_bibi.board_store import BoardStore, new_board_id, valid_id
from kuri_bibi.models import Comparison, Product

COMPARISON = Comparison(
    main=[
        Product(name="粉紅保溫瓶", price=300, url="https://shopee.tw/product/1/2", platform="shopee", image="https://x/1"),
        Product(name="黑色保溫瓶", price=500, url="https://a/2", platform="momo", image="https://x/2"),
    ],
    accessories=[],
    extra=[Product(name=f"冰霸杯 {n}", price=600 + n, url=f"https://a/r{n}", platform="momo", image=f"https://x/r{n}") for n in range(3)],
)


def _jpeg(color: str) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (300, 300), color).save(out, "JPEG")
    return out.getvalue()


@pytest.fixture
def in_chat(tmp_path, monkeypatch) -> BoardStore:
    """Make the server show boards in the chat, stored under tmp_path, with a canned search."""

    async def fake_browse(*_args, **_kwargs) -> tuple[Comparison, list[tuple[int, int]]]:
        return COMPARISON, [(100, 1000)]

    async def fake_download(urls: dict) -> dict:
        return {no: _jpeg("red") for no in urls}

    store = BoardStore(tmp_path)
    monkeypatch.setattr(type(mcp_server.service), "browse", fake_browse)
    monkeypatch.setattr("kuri_bibi.gallery._download", fake_download)
    monkeypatch.setattr(mcp_server, "store", store)
    monkeypatch.setattr(mcp_server, "_remote", True)
    return store


async def _browse(client: Client) -> str:
    result = await client.call_tool("browse_products", {"query": "保溫瓶"})
    return result.structured_content["board"]


@pytest.mark.asyncio
async def test_browse_in_chat_hands_the_page_its_board_and_the_model_the_app_steps(in_chat) -> None:
    """Test the result names the board for the page and carries the in-chat steps, not publishing ones."""
    async with Client(mcp_server.mcp) as client:
        result = await client.call_tool("browse_products", {"query": "保溫瓶", "output_dir": "C:/somewhere/else"})
    board = result.structured_content["board"]
    text, guide, *images = result.content
    assert result.structured_content["query"] == "保溫瓶"
    assert guide.text == mcp_server.APPS_BOARD_GUIDE
    assert "folder:" not in text.text
    assert "publish" not in text.text
    assert images
    # A remote caller's output_dir is ignored: the board lives in the server's own store.
    assert (in_chat.folder_for(board) / "items.json").is_file()


@pytest.mark.asyncio
@pytest.mark.usefixtures("in_chat")
async def test_page_and_model_share_the_board_documents() -> None:
    """Test what the page marks reaches the model, and what the model writes reaches the page."""
    async with Client(mcp_server.mcp) as client:
        board = await _browse(client)
        items = (await client.call_tool("board_page", {"board": board, "op": "items"})).structured_content
        assert [i["no"] for i in items["items"]] == [1, 2, 3, 4, 5]
        sprite = items["items"][0]["sprite"]["src"]
        image = (await client.call_tool("board_page", {"board": board, "op": "image", "name": sprite})).structured_content
        assert base64.b64decode(image["data"])[:2] == b"\xff\xd8"

        owner = "o" + "1" * 20
        pick = {"board": board, "op": "put", "owner": owner, "path": f"boards/{board}/picks/n2", "data": {"no": 2, "state": "like"}}
        await client.call_tool("board_page", pick)
        watch = {"id": "w1", "name": "粉紅保溫瓶", "price": 300, "thumb": "data:image/jpeg;base64,AAAA"}
        await client.call_tool("board_page", {**pick, "path": "watchlist/w1", "data": watch})

        seen = json.loads((await client.call_tool("board_read", {"board": board})).content[0].text)
        assert seen[f"boards/{board}/picks/n2"] == {"no": 2, "state": "like"}
        # The page keeps a thumbnail with each watched item; the model does not need it.
        assert seen["watchlist/w1"] == {"id": "w1", "name": "粉紅保溫瓶", "price": 300}

        writes = [
            {"path": f"boards/{board}", "data": {"groups": [{"name": "直筒", "nos": [1, 2]}]}},
            {"path": f"boards/{board}", "data": {"tips": ["先看容量"]}},
            {"path": "watchlist/w1", "data": {"latest": {"price": 250, "at": "2026-12-18"}}},
        ]
        await client.call_tool("board_write", {"board": board, "writes": writes})
        synced = (await client.call_tool("board_page", {"board": board, "op": "sync", "owner": owner})).structured_content
        # Writes merge by default, so the tips did not wipe the groups.
        assert synced["docs"][f"boards/{board}"] == {"groups": [{"name": "直筒", "nos": [1, 2]}], "tips": ["先看容量"]}
        assert synced["docs"]["watchlist/w1"]["latest"]["price"] == 250
        assert synced["docs"]["watchlist/w1"]["thumb"].startswith("data:")
        # Polling with the version it has gets nothing back until something changes.
        again = {"board": board, "op": "sync", "owner": owner, "since": synced["version"]}
        assert "docs" not in (await client.call_tool("board_page", again)).structured_content


@pytest.mark.asyncio
@pytest.mark.usefixtures("in_chat")
async def test_writes_outside_the_board_are_refused() -> None:
    """Test a write cannot reach another board, a file path or an owner nobody has opened."""
    async with Client(mcp_server.mcp) as client:
        board = await _browse(client)
        for path in ["boards/other/picks/n1", "../../etc/passwd", f"boards/{board}/../x", "watchlist/w1"]:
            text = (await client.call_tool("board_write", {"board": board, "writes": [{"path": path, "data": {"a": 1}}]})).content[0].text
            assert text.startswith("Wrote 0 of 1"), path
        bad = (await client.call_tool("board_page", {"board": board, "op": "image", "name": "../items.json"})).structured_content
        assert "error" in bad
        assert "No board" in (await client.call_tool("board_read", {"board": "../x"})).content[0].text


@pytest.mark.asyncio
@pytest.mark.usefixtures("in_chat")
async def test_reserve_sheets_show_the_unsorted_reserve() -> None:
    """Test the model can look at reserve photos, and sorted ones drop out."""
    async with Client(mcp_server.mcp) as client:
        board = await _browse(client)
        first = await client.call_tool("board_reserve_sheets", {"board": board})
        assert "3 | 600 | 冰霸杯 0" in first.content[0].text
        assert [c.type for c in first.content[1:]] == ["image"]
        tags = [{"path": f"boards/{board}/tags/n{n}", "data": {"no": n, "分類": "其他"}} for n in (3, 4, 5)]
        await client.call_tool("board_write", {"board": board, "writes": tags})
        assert "sorted already" in (await client.call_tool("board_reserve_sheets", {"board": board})).content[0].text


def test_board_documents_survive_a_restart(tmp_path) -> None:
    """Test a new store reads a board's documents and its owner's watch list back from disk."""
    board = new_board_id()
    store = BoardStore(tmp_path)
    store.folder_for(board).mkdir(parents=True)
    (store.folder_for(board) / "items.json").write_text(json.dumps({"query": "q", "items": []}), encoding="utf-8")
    store.add(board, "q")
    store.claim(board, "owner1")
    store.write(board, f"boards/{board}/prefs/needs", {"list": ["500ml"]})
    store.write(board, "watchlist/w9", {"id": "w9"})

    docs = BoardStore(tmp_path).documents(board)
    assert docs == {f"boards/{board}/prefs/needs": {"list": ["500ml"]}, "watchlist/w9": {"id": "w9"}}


def test_board_ids_are_unguessable_and_path_safe() -> None:
    """Test ids carry randomness and only plain characters."""
    ids = {new_board_id() for _ in range(50)}
    assert len(ids) == 50
    assert all(valid_id(i) for i in ids)
    assert not valid_id("../etc")


@pytest.mark.asyncio
async def test_board_page_resource_is_an_mcp_app_with_its_pictures_inlined() -> None:
    """Test hosts find the page through the tool, as an MCP App, and it needs no files beside it."""
    async with Client(mcp_server.mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
        assert tools["browse_products"].meta["ui"]["resourceUri"] == mcp_server.BOARD_URI
        resources = {str(r.uri): r for r in await client.list_resources()}
        assert resources[mcp_server.BOARD_URI].mimeType == "text/html;profile=mcp-app"
        page = (await client.read_resource(mcp_server.BOARD_URI))[0].text
    assert "window.KURI_ASSETS = " in page
    assert "data:image/webp;base64," in page
    # This test client is not Claude, so the page speaks of "AI".
    assert "Claude" not in page
