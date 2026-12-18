"""CLI entry point for price comparison."""

import argparse
import asyncio
import html
import pathlib
import tempfile
import webbrowser

from kuri_bibi.gallery import PLATFORM_NAMES
from kuri_bibi.models import Comparison, Product
from kuri_bibi.service import PriceCompareService

# ANSI Color Codes
COLORS = {
    "momo": "\033[38;5;206m",  # Pink
    "pchome": "\033[38;5;196m",  # Red
    "coupang": "\033[38;5;40m",  # Green
    "etmall": "\033[38;5;214m",  # Orange
    "rakuten": "\033[38;5;160m",  # Dark Red
    "yahoo_shopping": "\033[38;5;93m",  # Purple
    "yahoo_auction": "\033[38;5;129m",  # Light Purple
    "shopee": "\033[38;5;202m",  # Shopee orange
    "default_plat": "\033[38;5;250m",  # Gray
    "reset": "\033[0m",
    "bold": "\033[1m",
    "price": "\033[38;5;51m",  # Cyan
    "url": "\033[38;5;244m",  # Gray
    "header": "\033[1;38;5;226m",  # Bold Yellow
}


def get_platform_color(platform: str) -> str:
    """Get color code for platform."""
    return COLORS.get(platform, COLORS["default_plat"])


def format_price(price: int) -> str:
    """Format price with thousand separators."""
    return f"${price:,}"


def print_products(title: str, products: list[Product]) -> None:
    """Print one group of results."""
    print(f"\n{COLORS['header']}{title}{COLORS['reset']}（{len(products)} 筆）\n")
    for i, product in enumerate(products, 1):
        plat_color = get_platform_color(product.platform)
        plat_tag = f"[{plat_color}{PLATFORM_NAMES.get(product.platform, product.platform)}{COLORS['reset']}]"
        price_tag = f"{COLORS['price']}{format_price(product.price):>10}{COLORS['reset']}"
        name = f"{product.name[:50]}{'...' if len(product.name) > 50 else ''}"

        used_tag = f" {COLORS['header']}[二手]{COLORS['reset']}" if product.used else ""
        print(f"{i:2}. {plat_tag} {price_tag}{used_tag}")
        print(f"    {COLORS['bold']}商品:{COLORS['reset']} {name}")
        print(f"    {COLORS['bold']}網址:{COLORS['reset']} {COLORS['url']}{product.url}{COLORS['reset']}")
        if product.image:
            print(f"    {COLORS['bold']}圖片:{COLORS['reset']} {COLORS['url']}{product.image}{COLORS['reset']}")
        print()


def render_html(query: str, comparison: Comparison) -> str:
    """Render both groups as a standalone page of photo cards."""

    def cards(products: list[Product]) -> str:
        if not products:
            return '<p class="empty">沒有結果</p>'
        out = []
        for p in products:
            img = (
                f'<img src="{html.escape(p.image)}" alt="" loading="lazy" referrerpolicy="no-referrer">'
                if p.image
                else '<div class="noimg">無圖片</div>'
            )
            out.append(
                f'<a class="card" href="{html.escape(p.url)}" target="_blank" rel="noopener">{img}'
                f'<div class="price">{format_price(p.price)}{'<span class="used">二手</span>' if p.used else ""}</div>'
                f'<div class="plat">{html.escape(PLATFORM_NAMES.get(p.platform, p.platform))}</div>'
                f'<div class="name">{html.escape(p.name)}</div></a>'
            )
        return '<div class="grid">' + "".join(out) + "</div>"

    accessories = f"<h2>配件（{len(comparison.accessories)} 筆）</h2>{cards(comparison.accessories)}" if comparison.accessories else ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><title>比價：{html.escape(query)}</title>
<style>
body{{font-family:system-ui,"Microsoft JhengHei",sans-serif;margin:24px;color:#222;background:#fafafa}}
h1{{font-size:22px}} h2{{font-size:18px;margin-top:32px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px}}
.card{{background:#fff;border:1px solid #e5e5e5;border-radius:8px;padding:10px;text-decoration:none;color:inherit;display:flex;flex-direction:column;gap:4px}}
.card:hover{{border-color:#888}}
.card img,.noimg{{width:100%;aspect-ratio:1;object-fit:contain;background:#f3f3f3;border-radius:4px}}
.noimg{{display:flex;align-items:center;justify-content:center;color:#999;font-size:13px}}
.price{{font-size:18px;font-weight:600;color:#c0392b}} .plat{{font-size:12px;color:#666}}
.used{{margin-left:6px;padding:1px 6px;border-radius:4px;background:#f39c12;color:#fff;font-size:12px;vertical-align:middle}}
.name{{font-size:13px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}
.empty{{color:#999}}
</style></head><body>
<h1>比價：{html.escape(query)}</h1>
<h2>主商品（{len(comparison.main)} 筆）</h2>{cards(comparison.main)}
{accessories}
</body></html>"""


async def run(args: argparse.Namespace) -> None:
    """Run price comparison and display results."""
    print(f"\n{COLORS['bold']}搜尋商品:{COLORS['reset']} {COLORS['header']}{args.query}{COLORS['reset']}")

    if args.min > 0 or args.max > 0:
        price_range = []
        if args.min > 0:
            price_range.append(f"最低 {COLORS['price']}${args.min:,}{COLORS['reset']}")
        if args.max > 0:
            price_range.append(f"最高 {COLORS['price']}${args.max:,}{COLORS['reset']}")
        print(f"價格範圍: {' ~ '.join(price_range)}")

    if args.desc:
        print("排序: 高→低")

    print(f"{COLORS['url']}={'=' * 60}{COLORS['reset']}")

    # Each --require is one group; commas inside it are alternatives.
    require_words = [[w.strip() for w in group.split(",") if w.strip()] for group in args.require] or None

    service = PriceCompareService()
    try:
        comparison = await service.compare(
            args.query,
            args.top,
            args.accessories,
            min_price=args.min,
            max_price=args.max,
            require_words=require_words,
            include_auction=args.auction,
            mode="fast" if args.fast else "full",
            platform=args.platform,
            descending=args.desc,
        )
    finally:
        await service.aclose()

    if not comparison.main and not comparison.accessories:
        print(f"{COLORS['bold']}找不到任何商品{COLORS['reset']}")
        return

    print_products("主商品", comparison.main)
    if comparison.accessories:
        print_products("配件", comparison.accessories)

    if args.html is not None:
        path = pathlib.Path(args.html) if args.html else pathlib.Path(tempfile.gettempdir()) / "kuri-bibi.html"
        path.write_text(render_html(args.query, comparison), encoding="utf-8")
        print(f"圖片版結果: {path}")
        webbrowser.open(path.resolve().as_uri())


def main() -> None:
    parser = argparse.ArgumentParser(description="比價工具 - 支援全台大電商平台最低價搜尋 (momo, PChome, Coupang, Yahoo等)")
    parser.add_argument("query", help="搜尋關鍵字")
    parser.add_argument("-n", "--top", type=int, default=10, help="主商品顯示筆數 (預設: 10)")
    parser.add_argument("-a", "--accessories", type=int, default=5, help="配件顯示筆數，0 = 不顯示 (預設: 5)")
    parser.add_argument("--min", type=int, default=0, help="最低價格過濾")
    parser.add_argument("--max", type=int, default=0, help="最高價格過濾")
    parser.add_argument("--desc", action="store_true", help="價格由高到低排序")
    parser.add_argument(
        "-r",
        "--require",
        action="append",
        default=[],
        metavar="字詞",
        help="商品名稱必須包含的字，逗號分隔表示「其一即可」；可重複使用，每組都要符合。例：-r SONY,索尼 -r 電視",
    )
    parser.add_argument("-p", "--platform", choices=sorted(PLATFORM_NAMES), help="只查單一平台")
    parser.add_argument("--fast", action="store_true", help="快速模式：只查回應較快的 11 個平台")
    parser.add_argument("--auction", action="store_true", help="包含 Yahoo拍賣與露天的競標商品")
    parser.add_argument(
        "--html",
        nargs="?",
        const="",
        default=None,
        metavar="檔案",
        help="另外產生附商品圖片的網頁並開啟；可指定存檔位置",
    )

    args = parser.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
