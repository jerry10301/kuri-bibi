"""
Build a shared, numbered product board that a person and Claude look at together.

A search's listing names rarely say what a product looks like - colour, shape, whether a
bottle has a handle - so the photos carry information the sites' own filters do not. This
module turns a Comparison into a folder that serves both readers with the same numbers:

- `board-N.jpg` sprites and `items.json`, which the board page (`index.html`) shows
  beside the chat. That page cannot load remote images, so the photos travel with it,
  packed into a few images so publishing sends a handful of files rather than one a photo.
- `sheet-N.jpg` contact sheets: the board's thumbnails in a numbered grid, for Claude.
- `more-N.jpg` sprites: the reserve - listings the board carries but does not show until
  the person opens a category they match - packed into a few images, since an artifact
  takes a limited number of files per publish.

Claude publishes the folder as an artifact, tags each item from the sheets into the page's
database, and narrows what the board shows as the person says what they want.
"""

import asyncio
import io
import json
import re
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from importlib import resources
from pathlib import Path

import never_primp as primp
from PIL import Image, ImageDraw, ImageFont

from kuri_bibi.models import Comparison, Product

THUMB_SIZE = 240
SHEET_COLS = 5
SHEET_ROWS = 5
SHEET_CELL = 200
# Sprites: square cells, photo centred on white, COLS across. The board's are sharper,
# since the detail view shows them larger.
BOARD_CELL = 240
BOARD_COLS = 10
BOARD_ROWS = 10
RESERVE_CELL = 160
RESERVE_COLS = 10
RESERVE_ROWS = 10
# Concurrent image downloads. Thumbnails are small, so latency dominates, not bandwidth.
_CONCURRENCY = 32
_IMAGE_TIMEOUT = 4.0
# Yahoo's image host answers 406 to a client that does not ask for images explicitly.
_IMAGE_HEADERS = {"accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"}

PLATFORM_NAMES = {
    "momo": "momo",
    "pchome": "PChome",
    "coupang": "酷澎",
    "etmall": "東森",
    "rakuten": "樂天",
    "yahoo_shopping": "Yahoo購物",
    "yahoo_auction": "Yahoo拍賣",
    "costco": "Costco",
    "pxbox": "全聯",
    "uniprosperity": "萬家福",
    "books": "博客來",
    "ruten": "露天",
    "buy123": "生活市集",
    "pcone": "松果",
    "shopee": "蝦皮(經飛比)",
}


@dataclass(frozen=True, slots=True)
class Gallery:
    """A built board folder: where it is, what it holds, and the sheets for Claude."""

    folder: Path
    board: str
    items: list[dict]
    sheets: list[Path]

    def files(self) -> list[Path]:
        """Return every file of the board page, for publishing."""
        return [
            self.folder / "index.html",
            self.folder / "items.json",
            *sorted(self.folder.glob("board-*.jpg")),
            *sorted(self.folder.glob("more-*.jpg")),
            *sorted(self.folder.glob("mascot-*.webp")),
        ]


def folder_name(query: str) -> str:
    """Return a filesystem-safe folder name for a query, keeping CJK characters."""
    return re.sub(r"[^\w-]+", "-", query).strip("-")[:40] or "search"


def numbered(comparison: Comparison) -> list[tuple[int, str, Product]]:
    """Return the main products, the accessories, then the reserve ("more"), numbered from 1."""
    rows = [("main", p) for p in comparison.main] + [("accessory", p) for p in comparison.accessories] + [("more", p) for p in comparison.extra]
    return [(no, group, product) for no, (group, product) in enumerate(rows, 1)]


def thumbnail(data: bytes) -> bytes | None:
    """Return a square-bounded JPEG thumbnail of an image, or None if it cannot be read."""
    with suppress(Exception), Image.open(io.BytesIO(data)) as img:
        img.thumbnail((THUMB_SIZE, THUMB_SIZE))
        canvas = Image.new("RGB", img.size, "white")
        rgba = img.convert("RGBA")
        canvas.paste(rgba, mask=rgba.getchannel("A"))
        out = io.BytesIO()
        canvas.save(out, "JPEG", quality=82)
        return out.getvalue()
    return None


async def _download(urls: dict[int, str]) -> dict[int, bytes]:
    """Fetch and shrink every image concurrently; a failed one is simply left out."""
    gate = asyncio.Semaphore(_CONCURRENCY)
    async with primp.AsyncClient(
        impersonate="chrome_142", impersonate_os="windows", timeout=_IMAGE_TIMEOUT, follow_redirects=True, headers=_IMAGE_HEADERS
    ) as client:

        async def one(no: int, url: str) -> tuple[int, bytes | None]:
            async with gate:
                with suppress(Exception):
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        return no, await asyncio.to_thread(thumbnail, resp.content)
            return no, None

        results = await asyncio.gather(*(one(no, url) for no, url in urls.items()))
    return {no: data for no, data in results if data}


def contact_sheets(thumbs: dict[int, bytes], numbers: list[int]) -> list[Image.Image]:
    """Lay thumbnails out in numbered grids, SHEET_COLS x SHEET_ROWS to a sheet."""
    per_sheet = SHEET_COLS * SHEET_ROWS
    font = ImageFont.load_default(size=30)
    sheets = []
    for start in range(0, len(numbers), per_sheet):
        chunk = numbers[start : start + per_sheet]
        rows = -(-len(chunk) // SHEET_COLS)
        sheet = Image.new("RGB", (SHEET_COLS * SHEET_CELL, rows * SHEET_CELL), "white")
        draw = ImageDraw.Draw(sheet)
        for i, no in enumerate(chunk):
            x, y = (i % SHEET_COLS) * SHEET_CELL, (i // SHEET_COLS) * SHEET_CELL
            if no in thumbs:
                with Image.open(io.BytesIO(thumbs[no])) as img:
                    img.thumbnail((SHEET_CELL - 8, SHEET_CELL - 8))
                    sheet.paste(img, (x + (SHEET_CELL - img.width) // 2, y + (SHEET_CELL - img.height) // 2))
            else:
                draw.text((x + 40, y + 90), "no image", fill="#999", font=ImageFont.load_default(size=20))
            draw.rectangle((x, y, x + SHEET_CELL - 1, y + SHEET_CELL - 1), outline="#ccc")
            label = str(no)
            box = draw.textbbox((0, 0), label, font=font)
            draw.rectangle((x, y, x + box[2] + 14, y + box[3] + 10), fill="#d4380d")
            draw.text((x + 7, y + 3), label, fill="white", font=font)
        sheets.append(sheet)
    return sheets


def pack_sprites(thumbs: dict[int, bytes], numbers: list[int], cell: int, cols: int, rows_max: int) -> list[tuple[Image.Image, dict[int, int]]]:
    """
    Pack thumbnails into sprites of square cells, cols x rows_max cells each.

    Returns each sprite with the cell index of every item number on it; items without a
    photo get no cell.
    """
    per_sheet = cols * rows_max
    with_photo = [no for no in numbers if no in thumbs]
    out = []
    for start in range(0, len(with_photo), per_sheet):
        chunk = with_photo[start : start + per_sheet]
        rows = -(-len(chunk) // cols)
        sprite = Image.new("RGB", (cols * cell, rows * cell), "white")
        for i, no in enumerate(chunk):
            with Image.open(io.BytesIO(thumbs[no])) as img:
                img.thumbnail((cell, cell))
                x, y = (i % cols) * cell, (i // cols) * cell
                sprite.paste(img, (x + (cell - img.width) // 2, y + (cell - img.height) // 2))
        out.append((sprite, {no: i for i, no in enumerate(chunk)}))
    return out


def reserve_sprites(thumbs: dict[int, bytes], numbers: list[int]) -> list[tuple[Image.Image, dict[int, int]]]:
    """Pack reserve thumbnails into sprites, RESERVE_COLS x RESERVE_ROWS cells each."""
    return pack_sprites(thumbs, numbers, RESERVE_CELL, RESERVE_COLS, RESERVE_ROWS)


def cut_thumbs(folder: Path, items: list[dict], numbers: list[int]) -> dict[int, bytes]:
    """Cut the photos of numbered items back out of the board's sprites, as JPEG bytes."""
    by_no = {item["no"]: item for item in items}
    out: dict[int, bytes] = {}
    sprites: dict[str, Image.Image] = {}
    for no in numbers:
        sprite = by_no.get(no, {}).get("sprite")
        if not sprite:
            continue
        if sprite["src"] not in sprites:
            with Image.open(folder / sprite["src"]) as raw:
                sprites[sprite["src"]] = raw.convert("RGB")
        img = sprites[sprite["src"]]
        cell = img.width // sprite["cols"]
        x, y = (sprite["cell"] % sprite["cols"]) * cell, (sprite["cell"] // sprite["cols"]) * cell
        buf = io.BytesIO()
        img.crop((x, y, x + cell, y + cell)).save(buf, "JPEG", quality=85)
        out[no] = buf.getvalue()
    return out


async def build_gallery(query: str, comparison: Comparison, folder: Path, board: str = "") -> Gallery:
    """
    Write the board for a comparison into folder and return what was written.

    Args:
        query: The search, shown as the board's title.
        comparison: The results to show; main products are numbered before accessories,
            and the reserve (comparison.extra) after both.
        folder: Created if missing. Old thumbnails in it are replaced.
        board: The board's id; by default one is made from the time.
    """
    rows = numbered(comparison)
    thumbs = await _download({no: p.image for no, _, p in rows if p.image})
    return await asyncio.to_thread(write_gallery, query, rows, thumbs, folder, board)


def write_gallery(query: str, rows: list[tuple[int, str, Product]], thumbs: dict[int, bytes], folder: Path, board: str = "") -> Gallery:
    """Write the board's files for numbered rows and their downloaded thumbnails."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in [*folder.glob("sheet-*.jpg"), *folder.glob("more-*.jpg"), *folder.glob("board-*.jpg"), *folder.glob("img/*.jpg")]:
        old.unlink()

    sprite_of: dict[int, dict] = {}
    shown = [no for no, group, _ in rows if group != "more"]
    reserve = [no for no, group, _ in rows if group == "more"]
    for prefix, numbers, cell, cols, rows_max in (
        ("board", shown, BOARD_CELL, BOARD_COLS, BOARD_ROWS),
        ("more", reserve, RESERVE_CELL, RESERVE_COLS, RESERVE_ROWS),
    ):
        for n, (sprite, cells) in enumerate(pack_sprites(thumbs, numbers, cell, cols, rows_max), 1):
            name = f"{prefix}-{n}.jpg"
            sprite.save(folder / name, "JPEG", quality=82 if prefix == "board" else 80)
            for no, c in cells.items():
                sprite_of[no] = {"src": name, "cell": c, "cols": cols, "rows": -(-len(cells) // cols)}

    items = []
    for no, group, p in rows:
        items.append(
            {
                "no": no,
                "group": group,
                "name": p.name,
                "price": p.price,
                "platform": PLATFORM_NAMES.get(p.platform, p.platform),
                "url": p.url,
                "used": p.used,
                "img": "",
            }
        )
        if no in sprite_of:
            items[-1]["sprite"] = sprite_of[no]

    # The board id keys this search's picks and tags in the page's database, so a new
    # search published to the same page does not inherit the numbers of the last one.
    board = board or "b" + datetime.now().strftime("%Y%m%d%H%M%S")
    payload = {"query": query, "board": board, "items": items}
    (folder / "items.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    page = resources.files("kuri_bibi").joinpath("gallery_page.html").read_text(encoding="utf-8")
    (folder / "index.html").write_text(page, encoding="utf-8")
    # The board's mascot, Xiao Li: one small illustration per mood, plus a waving animation
    # for the corner of the page.
    for art in resources.files("kuri_bibi").joinpath("mascot").iterdir():
        if art.name.endswith(".webp"):
            (folder / art.name).write_bytes(art.read_bytes())

    sheets = []
    # The reserve stays off the sheets: the board page has Claude look at a reserve item's
    # photo only once the viewer opens a category, so a search does not pay for all of them.
    for i, sheet in enumerate(contact_sheets(thumbs, [no for no, group, _ in rows if group != "more"]), 1):
        path = folder / f"sheet-{i}.jpg"
        sheet.save(path, "JPEG", quality=80)
        sheets.append(path)
    return Gallery(folder=folder, board=board, items=items, sheets=sheets)
