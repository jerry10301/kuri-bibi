"""
Split search results into the product a shopper asked for and its accessories.

A price-ascending search for a device is mostly accessories: the 100 cheapest
listings for "AirPods Pro" are lanyards, ear tips and cases, and the earbuds only
start where the accessories run out. Rather than hiding them - someone buying a phone
may well want a case - results are labelled so they can be shown apart.

The signal is the listing's own wording. Terms are grouped by the noun they share
(殼, 套, 線 ...), and a group is switched off when that noun is in the query: whoever
searches for 手機殼 is shopping for cases, so a case is the main product there.
"""

import re

# Accessory vocabulary, keyed by the noun that marks the group. When the key appears
# in the query, the whole group counts as the thing being searched for.
ACCESSORY_GROUPS: dict[str, tuple[str, ...]] = {
    # Bare 殼: every kind of case (空壓殼, 太空殼, 磁吸殼 ...) ends in it, devices never do.
    "殼": ("殼", "壳"),
    "套": (
        "保護套",
        "皮套",
        "矽膠套",
        "耳機套",
        "收納套",
        "防塵套",
        "耳塞套",
        "手機套",
        "鍵盤套",
        "插頭套",
        "杯套",
        "杯底套",
        "瓶套",
        "水壺套",
        "隔熱套",
        "止滑套",
        "防滑套",
        "底套",
        "防撞套",
        "保护套",
    ),
    "貼": ("保護貼", "玻璃貼", "螢幕貼", "鏡頭貼", "防塵貼", "防窺貼", "按鍵貼", "貼紙", "包膜"),
    "膜": ("鋼化膜", "保護膜", "螢幕膜", "鏡頭膜", "水凝膜", "貼膜", "前膜", "背膜", "防窺膜"),
    "玻璃": ("鋼化玻璃", "玻璃保護"),
    "鏡頭": ("鏡頭圈", "鏡頭保護", "鏡頭蓋"),
    "線": ("充電線", "傳輸線", "轉接線", "編織線", "快充線"),
    "充電": ("充電器", "充電頭", "充電座", "充電盤"),
    "轉接": ("轉接頭", "轉接器"),
    "耳塞": ("耳塞", "耳帽", "耳翼", "耳掛", "耳勾", "替換耳"),
    "繩": ("掛繩", "防丟繩", "手機繩", "吊繩"),
    "防丟": ("防丟",),
    "支架": ("支架",),
    "錶帶": ("錶帶",),
    "收納": ("收納包", "收納盒", "收納袋", "水壺袋", "水杯袋"),
    "線器": ("咬線器", "繞線器", "集線器"),
    "配件": ("配件", "副廠", "替換頭", "替換刷頭", "濾網", "濾芯", "防塵塞"),
    "遙控器": ("遙控器",),
    "盒": ("紙盒", "外盒", "包裝盒", "空盒", "製冰盒", "冰塊盒"),
    "模型": ("模型機", "仿製", "道具機"),
    # Replacement parts: a lid or a seal for a bottle is not the bottle.
    "零件": ("零件", "上蓋", "杯蓋", "瓶蓋", "墊圈", "密封圈", "止水圈", "氣孔塞", "替換組", "備品"),
    # Cleaning the product: brushes and descalers name the thing they clean in full.
    "刷": ("杯刷", "瓶刷", "清潔刷", "清洗刷", "蓋刷", "縫隙刷", "海綿刷", "海棉刷", "長柄刷", "刷具"),
    "清潔": ("清潔劑", "清潔錠", "清潔粉", "清潔組", "清洗劑", "除垢", "洗淨劑", "去汙"),
    "墊": ("杯墊", "隔熱墊", "止滑墊"),
    "架": ("杯架", "水壺架", "置放架", "瀝水", "晾乾架"),
    "提": ("提袋", "提帶"),
    "帶": ("背帶", "揹帶"),
}

# Listings for the product itself often name what is thrown in with it
# ("iPhone 16 送保護殼+玻璃貼"). Those words describe a gift, not the listing, so the
# text from a gift marker onwards is ignored, as is a bracketed promo like 【贈保護貼】.
_GIFT_BRACKET = re.compile(r"[【\[(（][^】\])）]*?(?:贈|送)[^】\])）]*[】\])）]")
# momo names a device-plus-extras bundle "保護套組【Apple】AirPods Pro 3": a set label up
# front, then the device. The label says what comes with the device, not what is sold.
# One unbroken word: "小獅王辛巴 不鏽鋼保溫瓶吸管替換組【新品上市】" is a part, not a label.
_BUNDLE_PREFIX = re.compile(r"^[^\s【\[]{1,16}組(?=【)")

# "買10送1" is a quantity deal, not a gift: cutting at its 送 would drop the whole name.
_BULK_DEAL = re.compile(r"買\s*\d+\s*送\s*\d+")
# Not 含 on its own: "【含稅】" opens many names and would cut the whole of them.
_GIFT_TAIL = re.compile(r"(?:加贈|贈送|買就送|再送|好禮|贈品|贈|送|附|搭售|搭配).*")
# "有盒裝有配件", "含原廠外盒、原廠配件", "原廠盒裝&充電線", "全機包膜": the listing says
# what the device comes with, not that it is that part.
_INCLUDED = re.compile(r"(?:原廠|有|全|含|附)\s*(?:盒裝\s*[&＆+、]\s*)?(?:外盒|配件|零件|充電線)|配件齊全?|全機包膜")

# Groups that name the same kind of accessory: whoever searches for 手機殼 also wants
# the listings that call themselves 保護套, and 保護貼 shoppers want 鋼化膜 too.
_SAME_KIND: dict[str, tuple[str, ...]] = {
    "殼": ("套",),
    "套": ("殼",),
    "貼": ("膜", "玻璃"),
    "膜": ("貼", "玻璃"),
    "玻璃": ("貼", "膜"),
}

# Second-hand and refurbished listings. They are still the product, so they stay in
# `main`, but a shopper comparing prices needs to know the cheapest one is not new.
# "全新未拆封" says the opposite, hence the lookbehind on 拆封.
_USED = re.compile(
    r"二手|中古|福利品|福利機|整新|展示機|展示品|近全新|[九89]成新|99新|(?<!未)拆封品|認證\s*[A-DS]\+?\s*級|[A-DS]\+?級(?:品|福利|二手)"
)


# "適用於 AirPods Pro", "相容 iPhone 15", "for Switch": a listing that declares what it
# fits is something for the searched product, not the product. Only counts when what
# follows names the query, so "洗衣精 適用滾筒洗衣機" stays a detergent.
_FITS = re.compile(r"(?:適用|相容|兼容|專用|for)\s*[於于]?\s*(.{0,30})", re.IGNORECASE)
_TOKEN_SPLIT = re.compile(r"[\s,，/]+")

# A listing that runs through a model series ("iPhone 13 14 15 16", "11 12 13 Pro Max")
# is one item made to fit them all; the device itself names a single model.
# Digits glued to letters are part of a model code (MFHP4TA, H2, IP57), not a series.
_NUMBER = re.compile(r"(?<![A-Za-z0-9.])(\d{1,2})(?![A-Za-z0-9.])")
_SERIES_RUN = 3


def query_tokens(query: str) -> tuple[str, ...]:
    """Return the words of a query worth matching on, lowercased."""
    return tuple(t for t in _TOKEN_SPLIT.split(query.lower()) if len(t) >= 2)


def _runs_through_a_series(name: str) -> bool:
    """Return whether the name lists three or more consecutive model numbers."""
    numbers = {int(n) for n in _NUMBER.findall(name)}
    return any(all(n + step in numbers for step in range(_SERIES_RUN)) for n in numbers if n >= 2)


def searches_for_accessory(query: str) -> bool:
    """Return whether the query itself names an accessory kind, like 手機殼 or 充電線."""
    q = query.lower()
    return any(key in q for key in ACCESSORY_GROUPS)


def accessory_terms(query: str) -> tuple[str, ...]:
    """Return the accessory terms that apply to this query, minus the groups it asks for."""
    q = query.lower()
    wanted = {key for key in ACCESSORY_GROUPS if key in q}
    wanted |= {kin for key in wanted for kin in _SAME_KIND.get(key, ())}
    return tuple(term for key, terms in ACCESSORY_GROUPS.items() if key not in wanted for term in terms if term not in q)


def searched_kinds(query: str) -> tuple[str, ...]:
    """Return the words of the query that name an accessory kind, like 手機殼 in "iPhone 16 手機殼"."""
    return tuple(token for token in query_tokens(query) if any(key in token for key in ACCESSORY_GROUPS))


def is_accessory(name: str, terms: tuple[str, ...], tokens: tuple[str, ...] = (), kinds: tuple[str, ...] = ()) -> bool:
    """
    Return whether a listing name reads as an accessory, ignoring any gift it mentions.

    Args:
        name: The listing's name.
        terms: From accessory_terms(query).
        tokens: From device_tokens(query). Enables the checks that a listing is made
            to fit the searched device; empty when the search is for an accessory,
            since then fitting the device is exactly what the wanted product does.
        kinds: From searched_kinds(query). A listing that names the accessory searched
            for is that product, whatever else it mentions: a 手機殼 with a 支架 built
            in is still a case to someone shopping for cases.
    """
    core = _GIFT_TAIL.sub("", _INCLUDED.sub("", _GIFT_BRACKET.sub("", _BULK_DEAL.sub("", _BUNDLE_PREFIX.sub("", name))))).lower()
    if any(kind in core for kind in kinds):
        return False
    if any(term in core for term in terms):
        return True
    if not tokens:
        return False
    return _runs_through_a_series(core) or any(token in fits[1] for fits in _FITS.finditer(core) for token in tokens)


def device_tokens(query: str) -> tuple[str, ...]:
    """Return query_tokens for a device search, or () when the query is for an accessory."""
    return () if searches_for_accessory(query) else query_tokens(query)


# Who a product is for, said many ways. Each group folds to one letter before matching, so
# "小孩衣" finds "兒童上衣" and "嬰兒連身衣" finds "新生兒包屁衣".
_AUDIENCE = (
    ("童", re.compile(r"小孩|兒童|孩童|童裝|[小中大]童|寶寶|嬰幼兒|嬰兒|幼兒|新生兒|baby|kids?|童", re.IGNORECASE)),
    ("女", re.compile(r"女生|女性|女士|女款|女用|女童|女裝|女")),
    ("男", re.compile(r"男生|男性|男士|男款|男用|男童|男裝|男")),
)
_QUERY_PART = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")


def _fold(text: str) -> str:
    text = text.lower()
    for letter, words in _AUDIENCE:
        text = words.sub(letter, text)
    return text


def matches_query(query: str, name: str) -> bool:
    """
    Return whether a listing is about what was searched for.

    Every platform pads its results: a supermarket answers "保溫瓶" with snacks, and
    "童裝 連身衣" brings back adult clothes that only share 連身衣. A listing has to carry each
    space-separated term of the query: all of a short term (恐龍), half the characters or
    words of a longer one, so 保溫杯 still counts for 保溫瓶. A term for 男 or 女 only
    rules out a listing for the other one, since most bags and bottles name neither.
    """
    title = _fold(name)
    for term in _fold(query).split():
        if term in {"男", "女"}:
            other = "女" if term == "男" else "男"
            if other in title and term not in title:
                return False
            continue
        parts = _QUERY_PART.findall(term)
        need = len(parts) if len(parts) <= 2 else -(-len(parts) // 2)
        if sum(part in title for part in parts) < need:
            return False
    return True


def is_used(name: str) -> bool:
    """Return whether a listing name says it is second-hand or refurbished."""
    return _USED.search(name) is not None
