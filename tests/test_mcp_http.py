"""HTTP mode: what ChatGPT and claude.ai see when they connect by URL."""

import socket
import subprocess
import sys
import time

import pytest
from fastmcp import Client

from kuri_bibi.mcp_server import _parse_args


def test_default_is_stdio_on_localhost() -> None:
    args = _parse_args([])
    assert not args.http
    assert args.host == "127.0.0.1"
    assert args.port == 8000


def test_http_flags() -> None:
    args = _parse_args(["--http", "--host", "192.168.0.10", "--port", "9000"])
    assert args.http
    assert args.host == "192.168.0.10"
    assert args.port == 9000


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def http_server():
    port = _free_port()
    proc = subprocess.Popen(  # noqa: S603 - fixed argv, our own interpreter
        [sys.executable, "-c", "from kuri_bibi.mcp_server import main; main()", "--http", "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.2)
    else:
        proc.kill()
        pytest.fail("HTTP server did not start")
    yield f"http://127.0.0.1:{port}/mcp"
    proc.kill()
    proc.wait()


async def test_http_offers_search_and_the_in_chat_board(http_server: str) -> None:
    async with Client(http_server) as client:
        tools = {t.name: t for t in await client.list_tools()}
    # Remote clients get the board as an MCP App shown in the chat, with its own tools.
    assert set(tools) == {"compare_prices", "browse_products", "board_read", "board_write", "board_reserve_sheets", "board_page"}
    # Without readOnlyHint ChatGPT asks the user to confirm every search.
    search = tools["compare_prices"].annotations
    assert search is not None
    assert search.readOnlyHint is True
