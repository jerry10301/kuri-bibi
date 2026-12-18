"""
Tag and group a board's listings by rule, before any model looks at them.

The board's model sorts listings into kinds and tags what a name does not say. That
takes it a minute and a strong model. Much of it is already written in the names
Taiwan's sites use - "膳魔師 316不鏽鋼 保溫瓶 500ml 寬口 提環" - so the board can open
with rows and filters before the model answers, and the model only has to check them.

Nothing here knows a product catalogue. Specs are read by pattern, materials and
features from a short vocabulary, brands from words that recur across listings, and
kinds from the words that split this one batch of names apart.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

# -- specs --------------------------------------------------------------------------

_NUM = r"(\d+(?:\.\d+)?)"
# A spec in a range ("1300-5000ml") or a list ("350/500/750ml") names the options on a
# multi-variant listing, not this item, so it is read as "several".
_RANGE = r"(?:\s*[-~～/／、]\s*\d+(?:\.\d+)?)*"
_SPEC_PATTERNS: dict[str, tuple[re.Pattern[str], dict[str, float]]] = {
    "容量": (
        re.compile(_NUM + _RANGE + r"\s*(ml|毫升|cc|c\.c\.|公升|l)(?![a-z])", re.IGNORECASE),
        {"ml": 1, "毫升": 1, "cc": 1, "c.c.": 1, "公升": 1000, "l": 1000},
    ),
    "尺寸": (re.compile(_NUM + _RANGE + r"\s*(吋|寸|inch)", re.IGNORECASE), {"吋": 1, "寸": 1, "inch": 1}),
    "重量": (
        re.compile(r"(?<![\d.])" + _NUM + _RANGE + r"\s*(公斤|kg|公克|克|g)(?![a-z])", re.IGNORECASE),
        {"公斤": 1000, "kg": 1000, "公克": 1, "克": 1, "g": 1},
    ),
}


def _fmt(key: str, value: float) -> str:
    if key == "容量":
        return f"{value / 1000:g}L" if value >= 1000 else f"{value:g}ml"
    if key == "重量":
        return f"{value / 1000:g}kg" if value >= 1000 else f"{value:g}g"
    return f"{value:g}吋"


def specs(name: str) -> dict[str, str]:
    """Read capacity, size and weight from a listing name; omit what is not stated once."""
    out: dict[str, str] = {}
    for key, (pattern, units) in _SPEC_PATTERNS.items():
        values = set()
        ranged = False
        for m in pattern.finditer(name):
            ranged |= bool(re.search(r"[-~～/／、]\s*\d", m.group(0)))
            values.add(float(m.group(1)) * units[m.group(2).lower()])
        if ranged or len(values) > 1:
            out[key] = "多種"
        elif values:
            out[key] = _fmt(key, values.pop())
    return out


# -- materials and features ---------------------------------------------------------

# Label -> spellings. Checked longest first, so 316不鏽鋼 wins over 不鏽鋼.
MATERIALS: dict[str, tuple[str, ...]] = {
    "316不鏽鋼": ("316不鏽鋼", "316不銹鋼", "316 不鏽鋼", "316醫療級"),
    "304不鏽鋼": ("304不鏽鋼", "304不銹鋼", "304 不鏽鋼"),
    "不鏽鋼": ("不鏽鋼", "不銹鋼"),
    "鈦": ("純鈦", "鈦金屬", "鈦合金"),
    "陶瓷": ("陶瓷", "骨瓷", "陶瓷塗層"),
    "玻璃": ("玻璃",),
    "矽膠": ("矽膠", "硅膠"),
    "鋁合金": ("鋁合金", "鋁製"),
    "實木": ("實木", "原木"),
    "竹": ("竹製", "竹纖維"),
    "純棉": ("純棉", "100%棉"),
    "蠶絲": ("蠶絲",),
    "羊毛": ("羊毛", "美麗諾"),
    "亞麻": ("亞麻",),
    "雪紡": ("雪紡",),
    "針織": ("針織",),
    "真皮": ("真皮", "牛皮", "羊皮"),
    "帆布": ("帆布",),
    "尼龍": ("尼龍",),
    "記憶棉": ("記憶棉", "記憶枕"),
    "乳膠": ("乳膠",),
    "羽絨": ("羽絨",),
}
FEATURES: dict[str, tuple[str, ...]] = {
    "防水": ("防水", "潑水", "防潑水"),
    "無線": ("無線",),
    "藍牙": ("藍牙", "藍芽"),
    "降噪": ("降噪", "抗噪"),
    "骨傳導": ("骨傳導",),
    "可折疊": ("折疊", "摺疊"),
    "自動": ("自動開收", "全自動", "自動傘"),
    "抗UV": ("抗uv", "抗UV", "防曬", "抗紫外線"),
    "輕量": ("輕量", "超輕"),
    "大容量": ("大容量",),
    "寬口": ("寬口",),
    "提把": ("提環", "提把", "手提"),
    "吸管": ("吸管",),
    "可充電": ("充電", "usb", "USB", "type-c", "Type-C"),
    "靜音": ("靜音",),
    "遙控": ("遙控",),
    "抗菌": ("抗菌",),
    "可調光": ("調光", "無極調光", "可調亮度"),
    "護眼": ("護眼",),
    "直流變頻": ("dc", "DC直流", "直流"),
}


def _labels(name: str, vocab: dict[str, tuple[str, ...]]) -> list[str]:
    lower = name.lower()
    found: list[str] = []
    for label, spellings in sorted(vocab.items(), key=lambda kv: -max((len(s) for s in kv[1]), default=0)):
        # 316不鏽鋼 already says 不鏽鋼; keep only the most specific
        if any(s.lower() in lower for s in spellings) and not any(label in f or f.endswith(label) for f in found):
            found.append(label)
    return found


def materials(name: str) -> list[str]:
    return _labels(name, MATERIALS)


def features(name: str) -> list[str]:
    return [f for f in _labels(name, FEATURES) if f != "直流變頻" or re.search(r"\bdc\b|直流", name, re.IGNORECASE)]


# -- colour in the name -------------------------------------------------------------

_COLOURS = {
    "黑": "黑",
    "白": "白",
    "灰": "灰",
    "銀": "銀",
    "金": "金",
    "紅": "紅",
    "粉": "粉",
    "橘": "橘",
    "橙": "橘",
    "黃": "黃",
    "綠": "綠",
    "藍": "藍",
    "紫": "紫",
    "棕": "棕",
    "咖啡色": "棕",
    "卡其": "卡其",
    "米": "米",
    "奶茶": "米",
}
# Only where a name states the colour of this listing: "(灰)", "-星沙綠", "/ 紅 ", "黑色".
# A bare 紅 elsewhere is as likely 紅外線, and 金 金牌.
_COLOUR_SLOT = re.compile(
    r"[(（【\[]\s*([^()（）【】\[\]]{0,4}?)\s*[)）】\]]"  # (灰), （黑）
    r"|[-－/／]\s*([\u4e00-\u9fff]{0,3})(?=\s|$|[(（])"  # -星沙綠, / 紅
    r"|(黑|白|灰|銀|金|紅|粉|橘|黃|綠|藍|紫|棕|米)色"  # 黑色
)
# "銀/粉/藍", "白黑紅隨機色": a list of options, not this listing's colour.
_MANY_COLOURS = re.compile(
    r"多色|色可選|[二三四五六七八九十兩\d]+色|款可選|隨機|任選"
    r"|[\u4e00-\u9fff]{1,3}\s*[/／、]\s*[\u4e00-\u9fff]{1,3}\s*[/／、]\s*[\u4e00-\u9fff]{1,3}"
)


def name_colour(name: str) -> str | None:
    if _MANY_COLOURS.search(name):
        return None
    seen: set[str] = set()
    for m in _COLOUR_SLOT.finditer(name):
        slot = next(g for g in m.groups() if g is not None)
        if len(slot) > 4:
            continue
        for word, colour in _COLOURS.items():
            if slot.endswith(word) or slot == word or (m.group(3) and slot == word):
                seen.add(colour)
                break
    return seen.pop() if len(seen) == 1 else None


# -- brands -------------------------------------------------------------------------

# Bracketed words that are about the shop or the offer, never the maker.
_NOT_BRANDS = re.compile(
    r"免運|現貨|出貨|直營|官方|旗艦|正品|台灣|臺灣|限時|特價|熱銷|新品|新款|預購|快速|隔日|當天|團購|優惠|折|送|贈|蝦皮|買|超取|宅配|$"
)
_LATIN = re.compile(r"(?<![A-Za-z0-9])([A-Za-z][A-Za-z&.'-]{1,19})(?![A-Za-z])")
# Words that open listings without naming a maker: product words and spec words.
_LATIN_STOP = {
    "usb", "led", "type", "type-c", "hifi", "mm", "cm", "ml", "kg", "pro", "max", "mini", "plus", "new", "dc", "ac",
    "ok", "diy", "xl", "xxl", "xs", "fit", "ipx", "anc", "enc", "tws", "pd", "the", "and", "for", "with",
    "set", "size", "free", "cc", "uv", "ip", "pu", "pvc", "abs", "pp", "tpu", "lcd", "ddr", "rgb", "argb",
    "bottle", "coffee", "can", "pillow", "logo", "backpack", "bag", "umbrella", "wireless", "bluetooth", "buds",
    "air", "cup", "mug", "lamp", "fan", "shoes", "dress", "laptop", "notebook", "cat", "dog", "pet", "baby",
    "kids", "home", "life", "style", "design", "smart", "premium", "outdoor", "travel", "sport", "sports",
    "upf", "spf", "bsmi", "mit", "sgs", "non-brand", "nonbrand", "taaze", "eslite", "mall", "shop", "store",
    "handheld", "print", "simple", "stand", "essential", "blue", "eco", "love", "perfect", "fun", "best", "good",
    "classic", "basic", "original", "official", "brand", "series", "edition", "version", "model", "gift",
}  # fmt: skip
# A second word that continues a maker's name: "Cooler Master", "Arnold Palmer", "BLACK HAMMER".
_NAME_WORD = re.compile(r"\s+([A-Z][a-z]{2,}|[A-Z]{3,})(?![A-Za-z0-9.-])")
_LEADING_BRACKET = re.compile(r"^[^\u4e00-\u9fffA-Za-z0-9]*[【\[《〔「『(（]([^】\]》〕」』)）]{1,16})[】\]》〕」』)）]\s*")
_LEADING_JUNK = re.compile(r"^[^\u4e00-\u9fffA-Za-z0-9【\[《〔「『(（]+")


def _brand_candidates(name: str) -> set[str]:
    """
    Return the word a listing opens with, when it can be a maker's name.

    Brands lead a listing ("PHILIPS 人體工學…", "【OSPREY】…"); a Latin word further in
    is as likely a model, a spec or a product word, so only the opening is read. Leading
    brackets about the shop or the offer (【蝦皮直營】, 【免運】) are skipped first.
    """
    rest = _LEADING_JUNK.sub("", name)
    for _ in range(3):
        m = _LEADING_BRACKET.match(rest)
        if not m:
            break
        inner = re.sub(r"\s+", " ", m.group(1)).strip()
        if inner and not _NOT_BRANDS.search(inner):
            latin = [w for w in _LATIN.findall(inner) if w.lower() not in _LATIN_STOP]
            if latin:
                return {latin[0].upper()}
            if re.fullmatch(r"[\u4e00-\u9fff]{2,6}", inner):
                return {inner}
            return set()
        rest = _LEADING_JUNK.sub("", rest[m.end() :])
    m = _LATIN.match(rest)
    if m and m.group(1).lower() not in _LATIN_STOP and len(m.group(1)) >= 3:
        brand = m.group(1).rstrip(".-'")
        nxt = _NAME_WORD.match(rest, m.end())
        if nxt and nxt.group(1).lower() not in _LATIN_STOP and (brand.isupper() == nxt.group(1).isupper()):
            brand += " " + nxt.group(1)
        return {brand.upper()}
    return set()


def brands(names: list[str], query: str, platforms: list[str]) -> list[str | None]:
    """
    Name each listing's brand, when a word that reads as one recurs across the batch.

    A brand is believed when it starts two or more listings from more than one shop, or
    three or more from any: one listing's bracket is as likely a shop's name.
    """
    cands = [_brand_candidates(n) for n in names]
    # "ASUS ROG", "EMINENT ALBERT": when the first word also opens listings alone, the
    # second is a model line, not part of the maker's name. "AVEDA AVEDA" is one word.
    alone = {b for c in cands for b in c if " " not in b}
    for c in cands:
        for b in list(c):
            first, _, second = b.partition(" ")
            if second and (first in alone or first == second):
                c.discard(b)
                c.add(first)
    query_upper = query.upper()
    seen_on: dict[str, set[str]] = {}
    count: Counter[str] = Counter()
    for c, plat in zip(cands, platforms):
        for b in c:
            count[b] += 1
            seen_on.setdefault(b, set()).add(plat)
    # A Latin opening word is nearly always the maker (KINTO, OSPREY), so once is enough.
    # A Chinese bracket is as likely the shop (【唯家】), so it has to recur.
    trusted = {b for b, n in count.items() if b not in query_upper and (b.isascii() or n >= 3 or (n >= 2 and len(seen_on[b]) > 1))}
    # Words on most of the batch are the product's own vocabulary, not a maker.
    trusted = {b for b in trusted if count[b] <= max(3, len(names) // 3)}
    out: list[str | None] = []
    for name, c in zip(names, cands):
        hits = list(c & trusted)
        # The earliest in the name: brands lead, model words follow.
        hits.sort(key=lambda b: name.upper().find(b) if b in name.upper() else name.find(b))
        out.append(hits[0] if hits else None)
    return out


# -- kinds --------------------------------------------------------------------------

# Words every listing uses to sell, never to say what it is.
_SALES_WORDS = re.compile(
    r"免運|現貨|出貨|台灣|臺灣|限時|正品|官方|新款|熱銷|爆款|網紅|推薦|特價|優惠|折扣|送禮|禮物|禮品|團購|批發|"
    r"快速|隔日|當天|蝦皮|直營|旗艦|專櫃|品牌|多款|多色|可選|顏色|款式|男女|女生|男生|女款|男款|通用|"
    r"大容量|高品質|超值|好物|必備|必買|家用|居家|生活|日常|夏季|冬季|春夏|秋冬|韓版|日系|韓國|日本|新品|預購|"
    r"公司貨|系列|專用|適用|同款|保證|出清|福利品|二手|全新|可愛|時尚|簡約|質感|商品|產品|一組|入組|"
    r"[0-9０-９]"
)
_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")


def _occurrences(name: str, query: str) -> list[tuple[str, str, str]]:
    """
    (term, char before, char after) for each word a name could be grouped by.

    Words are 2-4 characters cut from the name's Chinese runs, except that a word
    holding the search term keeps up to three characters before it or two after it:
    for 洋裝, 無袖洋裝 and 背心洋裝 are kinds, and 枕頭套 is a kind for 枕頭.
    """
    out = []
    for run in _CJK_RUN.findall(name):
        for n in (2, 3, 4):
            for i in range(len(run) - n + 1):
                t = run[i : i + n]
                if t in query or query in t or _SALES_WORDS.search(t):
                    continue
                out.append((t, run[i - 1] if i else "", run[i + n] if i + n < len(run) else ""))
        if query and len(query) >= 2:
            for m in re.finditer(re.escape(query), run):
                a, b = m.start(), m.end()
                for k in (1, 2, 3):
                    if a - k >= 0:
                        t = run[a - k : b]
                        if not _SALES_WORDS.search(t[:k]):
                            out.append((t, run[a - k - 1] if a - k else "", run[b] if b < len(run) else ""))
                for k in (1, 2):
                    if b + k <= len(run):
                        t = run[a : b + k]
                        if not _SALES_WORDS.search(t[-k:]):
                            out.append((t, run[a - 1] if a else "", run[b + k] if b + k < len(run) else ""))
    return out


@dataclass
class Group:
    name: str
    nos: list[int] = field(default_factory=list)
    words: list[str] = field(default_factory=list)


def _drop_shadowed(df: dict[str, set[int]]) -> dict[str, set[int]]:
    """Keep 冰霸杯 over 霸杯 and 冰霸: a fragment covering nearly the same listings adds nothing."""
    keep = {}
    for t, items in df.items():
        shadowed = any(
            t != u and t in u and len(df[u]) >= 0.8 * len(items)
            for u in df
            if len(u) > len(t) and abs(len(df[u]) - len(items)) <= 0.2 * len(items)
        )
        if not shadowed:
            keep[t] = items
    return keep


def kinds(names: dict[int, str], query: str, max_groups: int = 8) -> list[Group]:
    """
    Split a batch into the kinds its names spell out, plus 其他 for the rest.

    A kind is a word that a good share of the batch carries (5% to 45%) and that names a
    different part of it than the kinds already picked. Picked greedily by how many new
    listings each covers; a word overlapping a chosen kind by more than a third is
    skipped, since rows that repeat each other are no help to browse.
    """
    total = len(names)
    if total < 8:
        return [Group("全部", sorted(names))]
    df: dict[str, set[int]] = {}
    left: dict[str, Counter[str]] = {}
    right: dict[str, Counter[str]] = {}
    for no, name in names.items():
        for t, before, after in _occurrences(name, query):
            df.setdefault(t, set()).add(no)
            left.setdefault(t, Counter())[before] += 1
            right.setdefault(t, Counter())[after] += 1

    def fragment(t: str) -> bool:
        # 袖洋 is nearly always 袖洋裝, 動鞋墊 運動鞋墊: a cut through a longer word.
        n = sum(left[t].values())
        return any(c and k >= 0.7 * n for side in (left[t], right[t]) for c, k in side.most_common(1))

    low, high = max(3, round(total * 0.05)), round(total * 0.45)
    df = {t: s for t, s in df.items() if low <= len(s) <= high and not fragment(t)}
    df = _drop_shadowed(df)

    groups: list[Group] = []
    covered: set[int] = set()
    while len(groups) < max_groups and df:
        best = max(df, key=lambda t: (len(df[t] - covered), len(t)))
        new = df[best] - covered
        if len(new) < low:
            break
        if any(len(df[best] & set(g.nos)) > len(df[best]) / 3 for g in groups):
            del df[best]
            continue
        groups.append(Group(best, sorted(new), [best]))
        covered |= df.pop(best)
    rest = sorted(set(names) - covered)
    if rest:
        groups.append(Group("其他", rest))
    return groups


# -- one board ----------------------------------------------------------------------


def tag_items(items: list[dict], query: str) -> dict[int, dict]:
    """Rule tags for a board's items, keyed by item number. Only what is found is set."""
    brand_of = brands([i["name"] for i in items], query, [i["platform"] for i in items])
    out: dict[int, dict] = {}
    for item, brand in zip(items, brand_of):
        tags: dict = {}
        if brand:
            tags["品牌"] = brand
        tags.update({k: v for k, v in specs(item["name"]).items() if v != "多種"})
        if m := materials(item["name"]):
            tags["材質"] = m[0]
        for f in features(item["name"]):
            tags[f] = True
        if c := name_colour(item["name"]):
            tags["顏色"] = c
        if tags:
            out[item["no"]] = tags
    return out


# -- colour in the photo ------------------------------------------------------------


def _hsv_name(h: float, s: float, v: float) -> str | None:
    """Return a shopper's colour word for one pixel (h in 0-360, s and v in 0-1)."""
    if v < 0.22:
        return "黑"
    # Pastels (lilac, mint) carry little saturation but are not white: only near-neutral is.
    if s < 0.09 or (s < 0.14 and v < 0.75):
        return "白" if v > 0.82 else "灰"
    if s < 0.3 and v > 0.75 and (h < 50 or h > 330):
        return "米" if 20 <= h < 50 else "粉"
    if h < 15 or h >= 345:
        return "粉" if s < 0.5 and v > 0.7 else "紅"
    if h < 40:
        return "棕" if v < 0.6 else "橘"
    if h < 68:
        return "棕" if v < 0.45 else "黃"
    if h < 170:
        return "綠"
    if h < 255:
        return "藍"
    if h < 290:
        return "紫"
    return "粉"


def image_colour(jpeg: bytes) -> str | None:
    """
    Return the main colour of the product in a listing photo, or None when there is no clear one.

    Pixels like the photo's border are taken as backdrop and left out, and the centre
    weighs most, where the product usually sits. A colour is named only when it holds
    over 45% of what is left: a photo of six colour options has no main colour.
    """
    import colorsys
    import io

    from PIL import Image

    try:
        with Image.open(io.BytesIO(jpeg)) as img:
            small = img.convert("RGB").resize((48, 48))
    except Exception:
        return None
    size = 48
    pixels: list[tuple[int, int, int]] = list(small.getdata())  # type: ignore[arg-type]

    def px(x: int, y: int) -> tuple[int, int, int]:
        return pixels[y * size + x]

    border = [px(x, y) for x in range(size) for y in (0, size - 1)] + [px(x, y) for y in range(size) for x in (0, size - 1)]
    bg = tuple(sorted(c[i] for c in border)[len(border) // 2] for i in range(3))

    votes: Counter[str] = Counter()
    for y in range(4, size - 4):
        for x in range(4, size - 4):
            r, g, b = px(x, y)
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) < 40:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            # Skin: a model wearing the product is not its colour. Strong orange still counts.
            if 5 <= h * 360 <= 35 and 0.15 < s < 0.55 and v > 0.35:
                continue
            name = _hsv_name(h * 360, s, v)
            if name:
                # centre pixels count double
                votes[name] += 2 if 12 <= x < 36 and 12 <= y < 36 else 1
    total = sum(votes.values())
    if total < 120:
        return None
    name, n = votes.most_common(1)[0]
    return name if n / total > 0.45 else None
