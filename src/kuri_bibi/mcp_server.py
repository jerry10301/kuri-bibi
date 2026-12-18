"""MCP server for price comparison across Taiwan e-commerce platforms."""

import argparse
import asyncio
import base64
import io
import json
import os
from importlib import resources
from pathlib import Path
from typing import Any, Literal

from etoon import dumps as toon_encode  # type: ignore[import-untyped]
from fastmcp import Context, FastMCP
from fastmcp.apps.config import UI_EXTENSION_ID, AppConfig, ResourceCSP
from fastmcp.tools import ToolResult
from fastmcp.utilities.types import Image
from msgspec import structs
from pydantic import BaseModel

from kuri_bibi.board_store import BoardStore, new_board_id, valid_id
from kuri_bibi.gallery import build_gallery, contact_sheets, cut_thumbs, folder_name
from kuri_bibi.models import Comparison
from kuri_bibi.service import PriceCompareService, SearchMode

# Share of the classified pool that has to be accessories before the caller is told
# the product itself is probably priced past what the sites returned.
_ACCESSORY_HEAVY = 0.7


def _to_toon(comparison: Comparison) -> str:
    """Serialise both groups as TOON, for LLM token efficiency."""
    result: dict = {
        "main": [structs.asdict(p) for p in comparison.main],
        "accessories": [structs.asdict(p) for p in comparison.accessories],
    }
    if note := _note(comparison):
        result["note"] = note
    return toon_encode(result)


def _note(comparison: Comparison) -> str:
    """Return a hint for the caller when the split suggests narrowing the search."""
    if comparison.pool_size == 0:
        return "No results on any platform. Try a shorter or more common product name."
    if comparison.accessory_count >= comparison.pool_size * _ACCESSORY_HEAVY:
        return (
            f"{comparison.accessory_count} of {comparison.pool_size} listings were accessories, and sites return their cheapest "
            "listings first, so the product itself may be under-represented in `main`. If `main` looks too cheap to be the "
            "real product, search again with min_price near its expected price."
        )
    return ""


mcp = FastMCP(name="kuri-bibi")
service = PriceCompareService()

# Valid platform names
PlatformName = Literal[
    "pchome",
    "momo",
    "coupang",
    "etmall",
    "rakuten",
    "yahoo_shopping",
    "yahoo_auction",
    "costco",
    "pxbox",
    "uniprosperity",
    "books",
    "ruten",
    "buy123",
    "pcone",
    "shopee",
]


# Searching only reads public listings. Remote clients (ChatGPT) treat a tool without
# readOnlyHint as a write and ask the user to confirm every call.
@mcp.tool(annotations={"title": "比價", "readOnlyHint": True, "openWorldHint": True})
async def compare_prices(
    query: str,
    top_n: int = 20,
    accessory_n: int = 10,
    min_price: int = 0,
    max_price: int = 0,
    require_words: list[list[str]] | None = None,
    include_auction: bool = False,
    platform: PlatformName | None = None,
    mode: SearchMode = "full",
) -> str:
    """
    Search cheapest products across all platforms (or single platform if specified),
    split into the product itself (`main`) and its accessories (`accessories`).

    Platforms: Coupang, momo, PChome, ETMall, Rakuten, Yahoo Shopping, Yahoo Auction, Costco, 全聯全電商, 萬家福, 博客來, 露天市集, 生活市集, 松果購物, 蝦皮購物 (via Feebee)

    The result is TOON with `main` and `accessories`, each a list of: name, price, url,
    platform, image, used. When you answer:
    - Show each listing's `image` (the product photo URL, "" if the site gave none) as a
      Markdown image, e.g. ![name](image), so the user can see what each listing is.
    - Label listings with `used` true (e.g. "二手") so the user does not mistake the
      cheapest second-hand or refurbished one for a new price.
    - `note` appears when the results suggest narrowing the search; act on it.

    Args:
        query: Complete product description (brand + type + specs).
            ✅ "SONY 50吋電視", "Apple AirPods Pro"
            ❌ "電視", "耳機" (too broad)

        top_n: How many `main` products to return (default: 20)

        accessory_n: How many accessories (cases, cables, screen protectors, ear tips ...)
            to return in `accessories`, 0 to omit them (default: 10). Accessories are
            labelled from the listing's wording; searching for an accessory itself
            (e.g. "iPhone 16 手機殼") makes cases the `main` product.

        min_price: Min price filter, 0=off (default: 0). Set it near the product's
            expected price when looking for the device itself: most sites otherwise
            send only their cheapest listings, which are mostly accessories.

        max_price: Max price filter, 0=off (default: 0)

        require_words: Require results to contain specific words. AND between groups, OR within group.
            Example: [["SONY", "索尼"], ["50"]] → must have (SONY OR 索尼) AND 50
            Use it to pin a model: [["Pro"]] keeps "AirPods 4" out of an "AirPods Pro" search.

        include_auction: Include bid listings on the marketplaces that carry them,
            Yahoo Auction and Ruten (default: False, buy-now only)

        platform: Search single platform only. Options: pchome, momo, coupang, etmall, rakuten, yahoo_shopping, yahoo_auction, costco, pxbox, uniprosperity, books, ruten, buy123, pcone, shopee
            None = search platforms per `mode` (default)

        mode: Which platforms a multi-platform search covers (default: "full")
            "full" = all 15 platforms, ~2s, best price coverage
            "fast" = the 11 sub-second platforms, ~0.5s, skips pcone/momo/rakuten/ruten
            Ignored when `platform` is set - a named platform is always queried.
    """
    comparison = await service.compare(
        query,
        top_n,
        accessory_n,
        min_price=min_price,
        max_price=max_price,
        require_words=require_words,
        include_auction=include_auction,
        mode=mode,
        platform=platform,
    )
    return _to_toon(comparison)


# Contact sheets hold 25 items each; more than this many would cost more image tokens
# than a shopper's attention span is worth.
BOARD_MAX_ITEMS = 100


# How to publish and fill a board. Sent with each board result rather than in the tool
# description: clients keep only a docstring's opening text, so steps written under
# Returns never reached the model, and here they cost tokens only when a board is built.
BOARD_GUIDE = """\
What to do with this board:
The user is waiting on the board, and writing to it takes a minute or more, so give
them something to read meanwhile and make the board useful as early as possible:
1. Publish the board beside the chat as an artifact page from files on disk:
   index.html, items.json, board-*.jpg, more-*.jpg and mascot-*.webp in the folder (a handful of
   files: the photos are packed into those sprites). Do NOT publish sheet-*.jpg.
   Reuse the board artifact you already made in this conversation: republish it with
   mode "replace" - its capabilities stay, so skip declaring. Only for a new artifact,
   declare {"db": {}, "sample": {"images": true, "webSearch": true}}.
2. Before any db write, send the user the link together with a short buying guide
   they can digest while you sort the board (still in the same turn, as text between
   tool calls): what actually matters when choosing this kind of product for what they
   said they need (e.g. for a laptop that runs 3D: a dedicated GPU, RAM, cooling),
   the price levels you can see in the items list and what each level gets them, and
   any gap or junk in the results. Four to six plain lines, no jargon left unexplained.
   Say the categories will appear on the board in a moment. If the user already said
   what they need, merge it into document boards/<board>/prefs/needs as
   {"list": ["約 600ml", "寬口好洗", ...]} - short chips the board shows under the title.
3. Look at the contact sheets and merge field "groups" into document boards/<board>
   first, on its own, so the board's rows appear right away: 4-10 categories a
   shopper would browse by - kinds that look and get used differently - most useful
   first: [{"name": "寬口提環瓶", "note": "瓶口大好洗，頂上有提環", "nos": [28, 31, ...],
   "words": ["提環", "寬口"]}, ...], and with it "tips": your buying guide boiled down to
   three short lines (the board folds them into a little notebook). Put every board item in one group; keep each
   note to one short line. "words" are name fragments specific to the kind ("冰霸" for
   冰霸杯, not "保溫"): the page uses them to guess which reserve items belong to a
   category until it has looked at their photos.
4. Then merge field "tags" into the same document: {"<no>": {...}} only for items
   with something useful to filter on that the name does not say, in two or three
   short traditional-Chinese facts you can see, e.g. {"9": {"顏色": "黑", "杯口": "寬",
   "提把": true}}; and {"不是商品": true} for items that are not the product at all (a
   coaster in a bottle search). Skip items with nothing to add - the groups already
   say each item's kind.
   The board shows one scrolling row per category, with chips to open one alone. The
   reserve (the summary's "reserve" line) is not on your sheets: when the user opens a
   category, the page has Claude sort the reserve's photos into the groups, writing
   {"no", "分類": name} documents to boards/<board>/tags. Keep "groups" and "tags"
   when you later write the filter fields below (merge, not set).
5. Then tell the user briefly which categories the board has - don't repeat the
   buying guide - and what to do next.
6. When the user says what they want ("粉紅色、有提把"), match it against your tags
   and the names, then write document boards/<board> with fields
   {"label": short summary of the filter, "note": one sentence on what you found,
   "shown": [numbers to show], "highlight": [your top picks], "order": [optional
   ranking], "why": {"<no>": {"text": one sentence on why it fits, "ok": [needs it
   meets], "warn": [where it falls short, e.g. "約 470ml 偏小"]}}}: every highlight
   item gets a "why"; other items may get just "ok"/"warn" chips. Base them on the name,
   your tags and reviews only - never guess a spec. The board updates live; tell the
   user the count and your top picks.
7. Before advising, read boards/<board>/picks: documents {"no", "state": "like"|"no"}
   are what the user marked on the board. Use them ("你喜歡的 3 號和 7 號都是…").
   Also read document boards/<board>/prefs/needs: {"list": [...]} is what the user
   wants now - you wrote it, they may have removed or added chips on the board - so
   treat it as the current requirements (keep it up to date when they tell you more).
   Document boards/<board>/prefs/ask {"q", "options", "answer"?, "skip"?} is the one
   question the board's mascot asked when it opened; the answer is also in needs. To
   ask the user something on the board, write a new {"q", "options": [2-4 short
   chips]} there.
   Also read document boards/<board>/requests/more: {"category", "words", "nos",
   "min", "max", "done"?} means the user pressed 請 Claude 找更多 on that category and
   is waiting. When it is there without "done", search again for just that kind (a
   query from the category name and words, min/max as given), build and publish the
   new board, then mark the old request done (merge {"done": true}).
   Also read collection boards/<board>/reviews: {"no", "product", "facts", "overall", "pros",
   "cons", "fit", "articles", "at"} is a web review summary the page had Claude write
   when the user opened that item. "facts" [{"label", "value", "refs"}] are the
   item's own specs (features, origin, warranty or shelf life...), each cited from a
   page about this very model or read off its name ("fromName"). Each point cites articles by number in "refs" (1-based, into "articles"); every point and article carries "match": "same"
   (this model), "brand" (another model of the brand) or "similar" (another brand);
   say which when you use it, and cite the articles' urls.
   Also read collection watchlist (artifact-wide, not per board; the board calls it
   松果罐, the acorn jar): items the user saved to maybe buy later, kept across searches, each {"id", "name", "price"
   (when added), "platform", "url", "query", "added", "thumb"}. When they ask whether
   watched items got cheaper ("更新松果罐的價格"), search each by its name with
   compare_prices, find the same listing (same url, else the same product on the same
   platform) and merge {"latest": {"price": <now>, "at": <ISO time>}} into its
   document, or {"latest": {"gone": true, "at": ...}} if it is no longer listed. The
   page shows the change; tell them which dropped and by how much. The page's own
   "更新即時價格" button writes {"latest": {"price", "at", "via": "web", "src"}} from a
   web search (or {"unknown": true}); a check of yours replaces it.
   Also read document boards/<board>/prefs/price: {"min", "max"} is the price range
   the user dragged on the board's slider (0 = no bound). Use it as their budget for
   the next round. You can set it too, to narrow the board to a price range.
"""


# How to fill a board the host shows inside the chat (an MCP App: ChatGPT, claude.ai).
# The page is already on screen, and its documents live on this server, reached with
# board_read / board_write instead of an artifact database.
APPS_BOARD_GUIDE = """\
What to do with this board:
The board is already showing in the chat as photo cards (the user sees it under this
tool call). Writing to it takes a minute or more, so give them something to read
meanwhile and make the board useful as early as possible. Write with board_write
(merge is the default), read with board_read; paths below are as the tools take them.
1. Before any write, send a short buying guide as text: what matters when choosing
   this kind of product for what they said they need, the price levels you can see in
   the items list and what each gets them, and any gap or junk in the results. Four to
   six plain lines. Say the categories will appear on the board in a moment. If the
   user already said what they need, write boards/<board>/prefs/needs as
   {"list": ["約 600ml", "寬口好洗", ...]} - short chips the board shows under the title.
2. Look at the contact sheets and write boards/<board> with "groups" first, on its own,
   so the rows appear right away: 4-10 categories a shopper would browse by - kinds
   that look and get used differently - most useful first: [{"name": "寬口提環瓶",
   "note": "瓶口大好洗，頂上有提環", "nos": [28, 31, ...], "words": ["提環", "寬口"]}, ...],
   and "tips": the buying guide boiled down to three short lines. Put every board item
   in one group. "words" are name fragments specific to the kind; the page uses them to
   guess which reserve items belong to a category.
3. Then write "tags" into boards/<board>: {"<no>": {...}} only for items with
   something useful to filter on that the name does not say, two or three short
   traditional-Chinese facts you can see, e.g. {"9": {"顏色": "黑", "提把": true}}; and
   {"不是商品": true} for items that are not the product at all.
4. Tell the user briefly which categories the board has and what to do next.
5. When the user says what they want, match it against your tags and the names, then
   write boards/<board> with {"label": short summary of the filter, "note": one
   sentence, "shown": [numbers to show], "highlight": [top picks], "order": [optional
   ranking], "why": {"<no>": {"text": why it fits, "ok": [needs it meets], "warn":
   [where it falls short]}}}. Every highlight gets a "why". Never guess a spec. The
   board updates within seconds; tell the user the count and your top picks.
6. The user's marks reach you as model context ("喜歡 3、7；不要 5；需求 …"); for the
   full state call board_read: picks, prefs/needs (current requirements, they may have
   edited the chips), prefs/price (budget dragged on the slider), prefs/ask (the
   mascot's question: write {"q", "options": [2-4 chips]} there to ask one),
   requests/more, reviews and the watch list (松果罐).
7. The board asks you things through the chat, as messages from the user:
   - item reviews: search the web, then write boards/<board>/reviews/n<no> as
     {"no", "v": 4, "product", "facts": [{"label", "value", "refs": [article numbers]}
     or {"label", "value", "refs": [], "fromName": true}], "overall", "pros": [{"text",
     "match", "refs"}], "cons": [...], "fit", "articles": [{"url", "title", "match":
     "same"|"brand"|"similar", "about"}], "dropped": 0, "at": ISO time}. refs are
     1-based into articles; only cite pages you actually found.
   - sorting the reserve: call board_reserve_sheets, then write
     boards/<board>/tags/n<no> = {"no", "分類": group name or "其他", "來源": "看圖"}
     (or {"no", "不是商品": true}) for each item.
   - finding more of a category: search again for that kind with browse_products, then
     merge {"done": true} into the old board's boards/<board>/requests/more.
   - watch-list prices: for each watchlist/<id> from board_read, search its name with
     compare_prices, find the same listing and merge {"latest": {"price", "at"}} (or
     {"latest": {"gone": true, "at"}}) into watchlist/<id>; say which got cheaper.
"""

BOARD_URI = "ui://kuri-bibi/board.html"
# The page loads its font from Google Fonts; nothing else leaves the sandbox.
BOARD_CSP = ResourceCSP(resourceDomains=["https://fonts.googleapis.com", "https://fonts.gstatic.com"])


def _board_root(output_dir: str = "") -> Path:
    root = Path(
        output_dir or os.environ.get("KURI_BIBI_BOARD_DIR") or os.environ.get("PRICE_COMPARE_BOARD_DIR") or Path.home() / "kuri-bibi-boards"
    )
    return root.expanduser().resolve()


def _board_folder(query: str, output_dir: str) -> Path:
    """Return where a board for this query is written."""
    return _board_root(output_dir) / folder_name(query)


store = BoardStore(_board_root())
# Set by main() for --http: every client is remote, so boards are always MCP Apps.
_remote = False


def _board_page(for_claude: bool) -> str:
    """Return the board page for an MCP Apps host, its mascot pictures inlined."""
    page = resources.files("kuri_bibi").joinpath("gallery_page.html").read_text(encoding="utf-8")
    assets = {
        art.name: "data:image/webp;base64," + base64.b64encode(art.read_bytes()).decode()
        for art in resources.files("kuri_bibi").joinpath("mascot").iterdir()
        if art.name.endswith(".webp")
    }
    page = page.replace("<script>\n{", f"<script>window.KURI_ASSETS = {json.dumps(assets)};</script>\n<script>\n{{", 1)
    # The page speaks of Claude; in another host the model behind it is someone else.
    return page if for_claude else page.replace("Claude", "AI")


@mcp.resource(BOARD_URI, name="board", title="栗比比看板", app=AppConfig(csp=BOARD_CSP, prefersBorder=True))
def board_resource(ctx: Context) -> str:
    """Return the photo board page that browse_products shows in the chat."""
    info = getattr(getattr(ctx.session, "client_params", None), "clientInfo", None)
    return _board_page("claude" in (getattr(info, "name", "") or "").lower())


@mcp.tool(
    annotations={"title": "看圖一起挑", "readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
    app=AppConfig(resourceUri=BOARD_URI, visibility=["model", "app"]),
    meta={"openai/outputTemplate": BOARD_URI},
)
async def browse_products(
    query: str,
    count: int = 60,
    accessory_n: int = 0,
    min_price: int = 0,
    max_price: int = 0,
    require_words: list[list[str]] | None = None,
    include_auction: bool = False,
    platform: PlatformName | None = None,
    output_dir: str = "",
    ctx: Context | None = None,
) -> ToolResult:
    """
    Build a numbered photo board of search results that the user and you decide on together.

    Use this instead of compare_prices when looks matter - colour, shape, style, pattern -
    things listing names rarely say and shopping sites cannot filter by (bottles, clothes,
    bags, furniture, gifts). The user sees photo cards beside the chat; you see the same
    items as numbered contact sheets returned with this result. Both of you refer to items
    by number.

    Shop in rounds, wide first:
    - Round 1: search the plain product name ("保溫瓶") with no price range and no
      require_words. The board then spreads over the whole price range - several price
      bands, an even share from each, mixed across platforms - so the user sees what kinds
      exist (bottles, tumblers, mugs, food jars; plain store brands to premium brands)
      before deciding anything. Do not narrow the first round on your own guesses.
    - Then group what you see into kinds and price levels, tell the user in two or three
      lines ("看起來有 4 類：直筒瓶、冰霸杯…，價位從 200 到 2000"), and ask which they lean to,
      or let them mark 喜歡/不要 on the board.
    - Next rounds: narrow from what they said and liked - a more specific query or
      require_words for the kind, and min_price/max_price around the prices of the items
      they liked. Keep the words that say who it is for (兒童、嬰兒、寶寶、男、女) in every
      new query: "恐龍小孩衣" narrowed to plain "連身衣" brings back clothes for anyone. Filter the current board first (step 6 of the steps in the result) when it already holds
      enough matches; search again only when it does not.

    The result carries the board's summary, its contact sheets and the steps to publish and
    fill the board. Follow those steps: the board stays empty until you do.

    Args:
        query: What to search for, as for compare_prices.
        count: How many main products to put on the board (max 100).
        accessory_n: Accessories to add after the main products, 0 for none.
        min_price / max_price: Narrow the price range in later rounds. Unset, the range
            spans 1/8x to 8x of what the product usually costs (the median of PChome's
            relevance-ranked results), so broad words like "平板" are not swamped by cables.
        require_words / include_auction / platform: as for compare_prices.
        output_dir: Folder to write the board into; pass a folder your file-publishing tool
            can read (your working folder). Defaults to ~/kuri-bibi-boards.
    """
    comparison, bands = await service.browse(
        query,
        min(max(count, 1), BOARD_MAX_ITEMS),
        accessory_n,
        min_price=min_price,
        max_price=max_price,
        require_words=require_words,
        include_auction=include_auction,
        platform=platform,
    )
    if not comparison.main and not comparison.accessories:
        return ToolResult(content="No results on any platform. Try a shorter or more common product name, or a wider price range.")

    # A host that shows MCP Apps gets the board in the chat, its state kept here. Others
    # (Claude Code) publish the folder as an artifact. A remote client cannot reach this
    # machine's disk, so over --http it is always the former, and output_dir is ignored.
    in_chat = _remote or bool(ctx and ctx.client_supports_extension(UI_EXTENSION_ID))
    if in_chat:
        board = new_board_id()
        gallery = await build_gallery(query, comparison, store.folder_for(board), board)
        store.add(board, query)
    else:
        gallery = await build_gallery(query, comparison, _board_folder(query, output_dir))
    shown = [item for item in gallery.items if item["group"] != "more"]
    reserve = [item for item in gallery.items if item["group"] == "more"]
    with_photo = sum(1 for item in shown if item.get("sprite"))
    summary = "\n".join(
        [
            f"board: {gallery.board}",
            *([] if in_chat else [f"folder: {gallery.folder}"]),
            f"items: {len(shown)} (numbered 1-{len(shown)}, {with_photo} with photos; main products first, by price)",
            (
                f"reserve: {len(reserve)} more listings, numbered {reserve[0]['no']}-{reserve[-1]['no']}, not on your"
                " sheets or the board's rows; the page sorts them into categories when the user opens one"
                if reserve
                else "reserve: none"
            ),
            "price bands searched (an even share from each): " + ", ".join(f"{low}-{high}" for low, high in bands),
            *(
                [f"write groups and tags with board_write to boards/{gallery.board}; read the user's marks with board_read"]
                if in_chat
                else [
                    "publish these files (path relative to folder): " + ", ".join(p.name for p in gallery.files()),
                    f"db: write groups and tags to document boards/{gallery.board}; read boards/{gallery.board}/picks",
                ]
            ),
            "",
            "items (no | price | platform | used | name):",
            *(
                f"{i['no']} | {i['price']} | {i['platform']} | {'二手' if i['used'] else ''} | {i['name'][:60]}"
                + (" | 配件" if i["group"] == "accessory" else "")
                for i in shown
            ),
        ]
    )
    sheets = [Image(path=sheet) for sheet in gallery.sheets]
    if in_chat:
        # The page finds its board by the structured content; the model reads the content.
        return ToolResult(content=[summary, APPS_BOARD_GUIDE, *sheets], structured_content={"board": gallery.board, "query": query})
    # Returned as content blocks with no structured output: the sheets are for the model
    # to look at, and an output schema would make clients expect JSON instead.
    return ToolResult(content=[summary, BOARD_GUIDE, *sheets])


# The board's documents, for the model. Thumbnails in the watch list are for the page only.
def _for_model(docs: dict[str, Any]) -> dict[str, Any]:
    return {path: {k: v for k, v in doc.items() if k != "thumb"} if isinstance(doc, dict) else doc for path, doc in docs.items()}


def _board_or_error(board: str) -> str | None:
    if not valid_id(board):
        return f"No board {board!r}."
    try:
        store.get(board)
    except KeyError as e:
        return str(e.args[0])
    return None


@mcp.tool(annotations={"title": "讀取看板", "readOnlyHint": True, "openWorldHint": False})
def board_read(board: str) -> str:
    """
    Read what the user did on a board shown in the chat (browse_products in ChatGPT, claude.ai).

    Returns every document of the board as JSON keyed by path: boards/<board> (your groups,
    tags and filter), boards/<board>/picks/n<no> ({"no", "state": "like"|"no"}),
    boards/<board>/prefs/needs, prefs/price, prefs/ask, requests/more, reviews/n<no>,
    tags/n<no>, and watchlist/<id> (the user's 松果罐, kept across boards).
    """
    if err := _board_or_error(board):
        return err
    return json.dumps(_for_model(store.documents(board)), ensure_ascii=False)


class BoardWrite(BaseModel):
    """One document write."""

    path: str
    data: dict[str, Any] | None = None
    merge: bool = True


@mcp.tool(annotations={"title": "寫入看板", "readOnlyHint": False, "destructiveHint": False, "openWorldHint": False})
def board_write(board: str, writes: list[BoardWrite]) -> str:
    """
    Write documents of a board shown in the chat; the page shows them within seconds.

    Each write is {"path", "data", "merge"}: path is boards/<board>... or watchlist/<id>
    (as board_read lists them), data a JSON object, or null to delete the document. merge
    (default true) keeps the fields you leave out; false replaces the document. What to
    write where is in the steps that came with browse_products' result.
    """
    if err := _board_or_error(board):
        return err
    done = []
    for w in writes:
        try:
            store.write(board, w.path, w.data, merge=w.merge)
            done.append(w.path)
        except ValueError as e:
            return f"Wrote {len(done)} of {len(writes)}; stopped at {w.path}: {e}"
    return f"Wrote {len(done)} document(s): " + ", ".join(done)


@mcp.tool(annotations={"title": "看備用商品照片", "readOnlyHint": True, "openWorldHint": False})
def board_reserve_sheets(board: str, nos: list[int] | None = None) -> ToolResult:
    """
    Show the photos of a board's reserve listings (those numbered after the board's items) as numbered contact sheets.

    By default the reserve items nobody has sorted yet (no boards/<board>/tags/n<no>),
    at most 100; or the item numbers in nos.
    """
    if err := _board_or_error(board):
        return ToolResult(content=err)
    data = store.items(board)
    docs = store.documents(board)
    items = data.get("items", [])
    if nos:
        wanted = [n for n in nos if any(i["no"] == n for i in items)][:100]
    else:
        wanted = [i["no"] for i in items if i["group"] == "more" and f"boards/{board}/tags/n{i['no']}" not in docs][:100]
    if not wanted:
        return ToolResult(content="Every reserve item is sorted already.")
    thumbs = cut_thumbs(store.get(board).folder, items, wanted)
    lines = [f"{i['no']} | {i['price']} | {i['name'][:60]}" for i in items if i["no"] in set(wanted)]
    images = []
    for sheet in contact_sheets(thumbs, wanted):
        buf = io.BytesIO()
        sheet.save(buf, "JPEG", quality=80)
        images.append(Image(data=buf.getvalue(), format="jpeg"))
    return ToolResult(content=["items (no | price | name):\n" + "\n".join(lines), *images])


# The page's own calls, in one tool so they crowd the model's tool list less. They cannot
# be hidden from it (visibility ["app"]): FastMCP then refuses the page's calls too.
@mcp.tool(annotations={"title": "看板頁面專用", "readOnlyHint": False, "destructiveHint": False, "openWorldHint": False})
def board_page(
    board: str,
    op: Literal["items", "image", "sync", "put"],
    owner: str = "",
    name: str = "",
    since: int = -1,
    path: str = "",
    data: dict[str, Any] | None = None,
) -> ToolResult:
    """Serve the board page shown in the chat. Only the page calls this; never call it yourself (use board_read and board_write)."""
    if err := _board_or_error(board):
        return ToolResult(content=err, structured_content={"error": err})
    try:
        if op == "items":
            items = store.items(board)
            return ToolResult(content=f"{len(items.get('items', []))} items", structured_content=items)
        if op == "image":
            return ToolResult(content=name, structured_content={"data": base64.b64encode(store.image(board, name)).decode()})
        store.claim(board, owner)
        if op == "put":
            store.write(board, path, data)
        elif since != store.version:
            return ToolResult(content="documents", structured_content={"version": store.version, "docs": store.documents(board)})
        return ToolResult(content="ok", structured_content={"version": store.version})
    except (ValueError, OSError) as e:
        return ToolResult(content=str(e), structured_content={"error": str(e)})


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="kuri-bibi-mcp", description="栗比比 MCP 伺服器")
    parser.add_argument(
        "--http",
        action="store_true",
        help="以網址提供服務（Streamable HTTP，路徑 /mcp），給 ChatGPT、claude.ai 網頁版等遠端連線用；不加則用 stdio",
    )
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"), help="監聽位址（預設 127.0.0.1；部署到雲端用 0.0.0.0）")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")), help="連接埠（預設 8000，或環境變數 PORT）")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Entry point for MCP server."""
    args = _parse_args(argv)
    try:
        if args.http:
            global _remote
            _remote = True
            mcp.run(transport="http", host=args.host, port=args.port, path="/mcp")
        else:
            mcp.run()
    finally:
        # One platform holds a connection open across searches; release it on the way
        # out rather than leaving it to interpreter teardown.
        asyncio.run(service.aclose())


if __name__ == "__main__":
    main()
