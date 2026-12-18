"""Offline tests for main-product / accessory classification and image handling."""

import pytest

from kuri_bibi.classify import accessory_terms, device_tokens, is_accessory, is_used, matches_query, searched_kinds
from kuri_bibi.mcp_server import _to_toon
from kuri_bibi.models import Comparison, Product
from kuri_bibi.platforms.base import BasePlatform, Candidate
from kuri_bibi.service import PriceCompareService
from kuri_bibi.utils import normalize_image


def classify(query: str, name: str) -> bool:
    return is_accessory(name, accessory_terms(query), device_tokens(query), searched_kinds(query))


@pytest.mark.parametrize(
    "name",
    [
        "台灣現貨 Airpods pro2掛繩 apple airpods 防丟繩 編織掛繩",
        "【Q哥】矽膠耳塞套適用 AirPods Pro 1 2代 矽膠套 耳機套",
        "適用於Apple AirPods Pro耳機防塵.第三代無線藍牙耳機揚聲器埠絡",
        "POLYWELL Type-C To Lightning 極短收納PD快充線 10公分",
    ],
)
def test_accessories_of_the_searched_product_are_labelled(name: str) -> None:
    """Test the listings that led a real AirPods Pro search are read as accessories."""
    assert classify("Apple AirPods Pro", name)


@pytest.mark.parametrize(
    "name",
    [
        "Apple AirPods Pro 3 USB-C 白 MFHP4TAA",
        "【福利品】AirPods Pro 2 USB-C 原廠公司貨",
    ],
)
def test_the_product_itself_is_main(name: str) -> None:
    """Test the earbuds themselves are not mistaken for accessories."""
    assert not classify("Apple AirPods Pro", name)


@pytest.mark.parametrize(
    "name",
    [
        "【創藝】買10送1檸檬酸除垢劑 單包 茶垢清潔 保溫瓶清潔",
        "刷杯子 杯刷 海綿杯刷 奶瓶刷 洗杯刷 保溫瓶 保溫壺",
        "不動化學不銹鋼保溫瓶用茶垢水垢清潔粉",
        "【 SIMBA 】TEENYLITE不鏽鋼保溫瓶上蓋組",
        "小獅王辛巴 不鏽鋼保溫瓶吸管替換組【新品上市】",
        "日本 水壺止滑套 水壺底套 防撞套 矽膠 保溫瓶",
        "解放雙手 網格水壺背帶 水壺袋 保溫瓶外出背帶",
        "冰霸杯提袋 手搖杯杯套 保溫瓶提帶",
    ],
)
def test_cleaning_supplies_and_spare_parts_are_accessories(name: str) -> None:
    """Test the cheap brushes, descalers and lids that led a real 保溫瓶 search are accessories."""
    assert classify("保溫瓶", name)


@pytest.mark.parametrize(
    "name",
    [
        "LocknLock樂扣樂扣限量版不鏽鋼保溫瓶/ 340ml/ 白",
        "大耳狗喜拿提繩不鏽鋼保溫瓶500ml【台灣正版現貨】",
        "Home Tune家音 316不鏽鋼鎖扣彈蓋直飲水壺350ml 雙層真空保溫瓶",
    ],
)
def test_bottles_themselves_stay_main(name: str) -> None:
    """Test a bottle with a lid, a strap or a flip cap is still the bottle."""
    assert not classify("保溫瓶", name)


def test_a_tax_note_up_front_does_not_hide_the_rest_of_the_name() -> None:
    """Test 【含稅】 is not read as the start of a gift and the accessory words still count."""
    assert classify("AirPods Pro", "【含稅】 適用於airpods pro 防丟耳機防丟矽膠套耳掛")


@pytest.mark.parametrize(
    "name",
    [
        "【Apple】A+級福利品 iPhone 16 Pro 128G 6.3吋(原廠零件/電池健康度85%↑)",
        "【Apple】A+級福利品 iPhone 16 Pro 256G 6.3吋 (原廠盒裝&充電線/電池85%以上))",
        "iphone 16 ProMax沙漠金 256G 女用機全機包膜9.9成新 無損傷",
    ],
)
def test_refurbished_phone_descriptions_stay_main(name: str) -> None:
    """Test 原廠零件, 原廠盒裝&充電線 and 全機包膜 describe the phone, not a part for sale."""
    assert not classify("iPhone 16", name)
    assert is_used(name)


def test_a_case_search_takes_listings_that_call_themselves_covers() -> None:
    """Test 手機殼 and 保護套 are one kind: a case search keeps both in main."""
    assert not classify("iPhone 16 手機殼", "裸機質感 超薄 透明殼 iPhone 16/15/14 手機殼 保護套 軟殼")
    assert not classify("iPhone 16 保護貼", "iPhone 16 鋼化膜 滿版")


def test_a_case_with_a_built_in_stand_is_still_a_case() -> None:
    """Test a case search keeps cases that also mention a stand, while a bare stand stays an accessory."""
    assert not classify("iPhone 16 手機殼", "軍規防摔手機殼 iPhone 16 鋼鐵指環支架 防摔殼")
    assert classify("iPhone 16 手機殼", "iPhone 16 桌上型手機支架")


def test_a_brush_is_the_main_product_when_brushes_are_searched_for() -> None:
    """Test the brush group switches off for a brush search."""
    assert not classify("杯刷", "刷杯子 杯刷 海綿杯刷 奶瓶刷 洗杯刷 保溫瓶 保溫壺")


@pytest.mark.parametrize(
    "name",
    [
        "Apple AirPods Pro (第 2 代) 全新未拆封（ 贈送透明殼僅此一個）有盒裝有配件",
        "【Apple】S+級福利品 AirPods Pro 3(USB-C)含原廠外盒、原廠配件",
        "Apple 蘋果 AirPods Pro 3 主動式降噪 藍芽耳機 搭售二代3C清潔組+矽膠保護殼",
        "保護套組【Apple】AirPods Pro 3",
        "【台灣公司貨】Apple AirPods Pro 3 USB-C原廠藍芽耳機(MFHP4TA/A)藍牙 主動式降噪 H2晶片 IP57等防水防塵",
    ],
)
def test_what_comes_with_the_device_does_not_make_it_an_accessory(name: str) -> None:
    """Test bundled extras, 'comes with accessories' and model codes leave the device in main."""
    assert not classify("AirPods Pro", name)


@pytest.mark.parametrize(
    ("name", "used"),
    [
        ("『認證B級』Apple AirPods Pro 二代《二手》", True),
        ("【Second 3C】Apple AirPods Pro 3 二手 福利品", True),
        ("【Apple】S+級福利品 AirPods Pro 3", True),
        ("iPhone 15 128G 9成新 展示機", True),
        ("Apple AirPods Pro (第 2 代) 全新未拆封", False),
        ("Apple AirPods Pro 3 台灣公司貨", False),
    ],
)
def test_second_hand_listings_are_flagged(name: str, used: bool) -> None:
    """Test second-hand and refurbished wording sets the flag, and 全新未拆封 does not."""
    assert is_used(name) is used


def test_the_pipeline_flags_used_listings() -> None:
    """Test build() carries the second-hand flag onto each Product."""
    candidates = [Candidate("1", "AirPods Pro 二手", 5000, "https://a/1"), Candidate("2", "AirPods Pro", 6000, "https://a/2")]
    products = _FakePlatform(candidates).build(iter(candidates))
    assert [(p.name, p.used) for p in products] == [("AirPods Pro 二手", True), ("AirPods Pro", False)]


def test_a_gift_named_in_the_listing_does_not_make_it_an_accessory() -> None:
    """Test 'phone, case thrown in' stays a phone."""
    assert not classify("iPhone 16", "Apple iPhone 16 128G 黑色 送保護殼+玻璃貼")
    assert not classify("iPhone 16", "【贈保護貼】Apple iPhone 16 128G")


def test_searching_for_an_accessory_makes_it_the_main_product() -> None:
    """Test a case is the main product when cases are what was searched for."""
    assert classify("iPhone 16", "iPhone 16 透明防摔手機殼")
    assert not classify("iPhone 16 手機殼", "iPhone 16 透明防摔手機殼")
    # The 殼 group switches off as a whole, not just the exact word in the query.
    assert not classify("iPhone 16 手機殼", "iPhone 16 磁吸保護殼")


def test_fits_clause_only_counts_when_it_names_the_query() -> None:
    """Test '適用滾筒洗衣機' on a detergent does not make it an accessory."""
    assert not classify("洗衣精", "濃縮洗衣精 適用滾筒洗衣機 2000g")
    assert classify("Switch", "收納硬殼包 適用 Nintendo Switch OLED")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("//media.etmall.com.tw/a.jpg", "https://media.etmall.com.tw/a.jpg"),
        ("http://img.example.com/a.jpg", "https://img.example.com/a.jpg"),
        ("https://img.example.com/a.jpg", "https://img.example.com/a.jpg"),
        ("/relative/a.jpg", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_image(raw: object, expected: str) -> None:
    """Test image references become absolute https URLs or nothing."""
    assert normalize_image(raw) == expected


class _FakePlatform(BasePlatform[list]):
    name = "fake"

    def __init__(self, candidates: list[Candidate]) -> None:
        self._candidates = candidates

    async def _fetch(self, query: str, max_results: int, *, include_auction: bool = False) -> list | None:  # noqa: ARG002 - fixed payload
        return self._candidates

    def _extract(self, payload: list) -> list[Candidate]:
        return payload


@pytest.mark.asyncio
async def test_compare_classifies_before_cutting_to_top_n() -> None:
    """Test cheap accessories cannot crowd the product out of a small top_n."""
    candidates = [Candidate(id=f"a{i}", name=f"AirPods Pro 矽膠保護套 {i}", price=100 + i, url="https://x/a") for i in range(30)]
    candidates.append(Candidate(id="p", name="Apple AirPods Pro 3", price=6990, url="https://x/p", image="//img/p.jpg"))

    service = PriceCompareService()
    service.platforms = {"fake": _FakePlatform(candidates)}
    result = await service.compare("AirPods Pro", top_n=1, accessory_n=2)

    assert [p.name for p in result.main] == ["Apple AirPods Pro 3"]
    assert result.main[0].image == "https://img/p.jpg"
    assert [p.price for p in result.accessories] == [100, 101]
    assert (result.pool_size, result.accessory_count) == (31, 30)


@pytest.mark.asyncio
async def test_compare_can_omit_accessories() -> None:
    """Test accessory_n=0 returns no accessories."""
    service = PriceCompareService()
    service.platforms = {"fake": _FakePlatform([Candidate(id="a", name="AirPods Pro 掛繩", price=9, url="https://x")])}
    result = await service.compare("AirPods Pro", accessory_n=0)
    assert result.accessories == []


def test_mcp_output_carries_both_groups_and_a_note_when_accessory_heavy() -> None:
    """Test the tool output names both groups, the image field, and the narrowing hint."""
    main = [Product(name="AirPods Pro 3", price=6990, url="https://x/p", platform="momo", image="https://img/p.jpg")]
    out = _to_toon(Comparison(main=main, accessories=[], pool_size=10, accessory_count=9))
    assert "main[1]" in out
    assert "image" in out
    assert "https://img/p.jpg" in out
    assert "accessories" in out
    assert "min_price" in out  # the hint tells the caller how to narrow

    quiet = _to_toon(Comparison(main=main, accessories=[], pool_size=10, accessory_count=1))
    assert "note" not in quiet


def test_a_listing_running_through_a_model_series_is_an_accessory() -> None:
    """Test 'fits iPhone 13 14 15 16' reads as an accessory, a single model does not."""
    assert classify("iPhone 16", "防塵貼片 手機防塵貼 防刮 iphone 13 14 15 16")
    assert classify("iPhone 16", "蘋果 維修工具 防水膠 iPhone XS Max XR 11 12 13 14 15 16")
    assert not classify("iPhone 16", "Apple iPhone 16 128G 6.1吋")
    assert not classify("SONY 電視", "SONY 55吋 65吋 75吋 4K 液晶電視")


def test_cases_that_fit_the_phone_are_main_in_a_case_search() -> None:
    """Test 'fits iPhone' does not push cases out of a search for cases."""
    assert not classify("iPhone 16 手機殼", "四角防摔透明手機殼 保護殼 適用iPhone 17 16 15 14 13")


class _RecordingPlatform(BasePlatform[list]):
    """Records what `_fetch` was asked for; opts in to a site-side price range."""

    name = "recording"
    PRICE_RANGE_ON_SITE = True

    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def _fetch(self, query: str, max_results: int, *, include_auction: bool = False, **price: int) -> list | None:  # noqa: ARG002 - recorded only
        self.calls.append(price)
        return []

    def _extract(self, payload: list) -> list[Candidate]:
        return payload


@pytest.mark.asyncio
async def test_price_range_reaches_sites_that_take_it() -> None:
    """Test an opted-in adapter receives the bounds, and only when one is set."""
    platform = _RecordingPlatform()
    await platform.search("iPhone 16", min_price=20000, max_price=40000)
    await platform.search("iPhone 16")
    assert platform.calls == [{"min_price": 20000, "max_price": 40000}, {}]


@pytest.mark.asyncio
async def test_price_range_is_not_sent_to_sites_that_do_not_take_it() -> None:
    """Test adapters that have not opted in keep their plain `_fetch` signature."""
    platform = _RecordingPlatform()
    platform.PRICE_RANGE_ON_SITE = False
    await platform.search("iPhone 16", min_price=20000)
    assert platform.calls == [{}]


def test_momo_payload_carries_the_price_range() -> None:
    """Test momo's request names priceS/priceE only for the bounds that are set."""
    from kuri_bibi.platforms.momo import MomoPlatform

    data = MomoPlatform()._build_payload("iPhone 16", 1, 20000, 0)["data"]
    assert data["priceS"] == "20000"
    assert "priceE" not in data
    assert "priceS" not in MomoPlatform()._build_payload("iPhone 16", 1)["data"]


# Real titles each platform returned for these searches.
@pytest.mark.parametrize(
    ("query", "name"),
    [
        ("恐龍小孩衣", "小男童 恐龍短袖圓領T恤【灰色】7-19碼 RQ POLO小童 春夏童裝 短袖上衣"),
        ("恐龍小孩衣", "JOYBABY 童裝 恐龍深黃款棉質短袖包屁衣 短袖嬰兒服 童衣 連身衣"),
        ("童裝 連身衣", "JOYBABY 春夏童裝 短袖包屁衣 卡通肩扣薄款連身衣 深藍恐龍"),
        ("嬰兒連身衣", "Mesenfants 【2入】日系空氣棉包屁衣 新生兒純棉連身衣 春秋冬款斜開式長袖睡衣"),
        ("保溫瓶", "【NON-BRAND】316不鏽鋼動物派對保溫杯520ml(1個)"),
        ("AirPods Pro", "Apple AirPods Pro 3 主動降噪"),
        ("女生 後背包", "Ucon Acrobatics Hajo Medium Phantom 後背包M (銀河灰)"),
        ("iPhone 16 手機殼", "iPhone16 透明防摔手機殼"),
    ],
)
def test_listings_about_the_query_match(query: str, name: str) -> None:
    """Test near matches stay: 保溫杯 for 保溫瓶, 新生兒 for 嬰兒, a bag that names no gender."""
    assert matches_query(query, name)


@pytest.mark.parametrize(
    ("query", "name"),
    [
        ("童裝 連身衣", "Celia 摟空吊帶開襠連體網衣連身絲網襪性感情趣內睡衣 2082"),
        ("童裝 連身衣", "大尺碼冰絲凍感寬鬆居家外出上衣連身裙 /M-XL /透氣舒適親膚"),
        ("恐龍 連身衣", "Gaoria心跳之夜連身吊帶蕾絲鏤空 情趣睡衣"),
        ("恐龍小孩衣", "丹尼船長 X 蜜蜂工坊聯名 米米花 嚴選龍眼蜂蜜味 60公克 X 10包"),
        ("恐龍小孩衣", "問號旋轉無痕防滑衣架 曬衣架 晾衣架 掛衣架 吊衣架 收納衣櫃"),
        ("保溫瓶", "MY MOTTO 提拉米蘇風味威化餅 30公克 X 20包"),
        ("AirPods Pro", "Apple AirPods 5 MKFT4TA/A 藍芽耳機 (配備無線充電盒)"),
        ("女生 後背包", "男款 商務後背包 15.6吋"),
    ],
)
def test_listings_off_the_query_do_not_match(query: str, name: str) -> None:
    """Test padding is dropped: snacks for 保溫瓶, lingerie for 童裝 連身衣, AirPods 5 for Pro."""
    assert not matches_query(query, name)


@pytest.mark.asyncio
async def test_compare_drops_listings_off_the_query() -> None:
    """Test a platform's padding does not reach the results."""
    candidates = [
        Candidate(id="b", name="膳魔師 真空保溫瓶 500ml", price=590, url="https://x/b"),
        Candidate(id="s", name="義美 巧克力酥片 35公克 X 28入", price=199, url="https://x/s"),
    ]
    service = PriceCompareService()
    service.platforms = {"fake": _FakePlatform(candidates)}
    result = await service.compare("保溫瓶", top_n=10, accessory_n=10, mode="full")
    assert [p.name for p in result.main + result.accessories] == ["膳魔師 真空保溫瓶 500ml"]
