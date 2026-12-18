<p align="center"><img src="assets/mascot/xiaoli_welcome.png" alt="小栗：披著薄荷綠斗篷、拿著綠色筆記本的小松鼠" width="200"></p>

<h1 align="center">栗比比 Kuri Bibi</h1>

<p align="center">小栗陪你比一比：和 Claude 一起比價、一起挑的台灣購物小幫手</p>

---

栗比比是一個 [MCP](https://modelcontextprotocol.io/) 伺服器。裝進 Claude（或其他支援 MCP 的 AI 助理）之後，你可以：

- **用一句話比價**：「幫我找 AirPods Pro 最便宜的」，它會同時查 15 個台灣購物網站，把主商品和配件分開列出。
- **看照片一起挑**：「我想買保溫瓶」，它會在聊天視窗旁邊做出一個商品照片看板。吉祥物小松鼠「小栗」先問你一題，Claude 按類別整理商品、挑出推薦並寫上理由，你在看板上按喜歡或收藏，Claude 都看得到。

> 本專案以 [coseto6125/mcp-taiwan-price-compare](https://github.com/coseto6125/mcp-taiwan-price-compare)（MIT 授權）為基礎延伸開發，詳見[致謝與使用的開源專案](#致謝與使用的開源專案)。

## 支援的平台

momo、PChome、Coupang 酷澎、ETMall 東森、Rakuten 樂天、Yahoo購物中心、Yahoo拍賣、Costco、全聯全電商、萬家福、博客來、露天市集、生活市集、松果購物、蝦皮購物（經飛比價格），共 15 個。

## 兩個工具

| 工具 | 適合 | 結果 |
|------|------|------|
| `compare_prices` | 已經知道要買哪一款，想找最低價 | 各平台最便宜的商品清單，分成主商品與配件，附圖片和連結 |
| `browse_products` | 外型比規格重要、還沒決定買哪款（保溫瓶、衣服、包包、家具、禮物） | 聊天視窗旁的商品照片看板，和 Claude 一起篩選 |

## 看板：和小栗一起挑

> 看板需要能建立 Artifact 頁面的 Claude 應用程式（Claude Desktop、claude.ai）。

**打開看板時**
- **小栗先問一題**：例如「最在意哪一點？好洗／輕、好帶／保溫久／便宜就好」。題目由 Claude 依這次搜尋的商品出，也可以按「還沒想法，先隨便看看」跳過。
- **你的需求**：你的答案和你在聊天說的條件，會變成標題下方的小標籤。可以按 ✕ 拿掉，或「＋ 加條件」，Claude 下一輪會照著挑。
- **先廣後窄**：第一輪不設價位，價格範圍切成 5 段，每段平均挑商品、混合各平台，讓你先看到有哪些種類和價位。第一輪只查 10 個快速平台，約 10 秒。

**逛的時候**
- **按分類瀏覽**：像串流平台的片單，Claude 看過照片後把商品分類，一類一排，可以左右滑；點分類可以只看那一類。
- **小栗幫你挑的**：Claude 的推薦用大卡片顯示，每件附一句推薦理由，加上綠色「✓ 符合的地方」和橘色「要注意的地方」標籤（例如「約 470ml 偏小」）。理由只根據商品名稱、標籤和評價寫，不亂猜規格。
- **小筆記**：Claude 的選購重點收在可以展開的「小筆記」裡，不擋住商品。
- **點進分類自動補商品**：同一次搜尋另外帶了最多 150 件備用商品。點進某一類時，看板請 Claude 看照片把它們分類，補在下方。想要更多，按「請 Claude 找更多這類」。
- **商品資訊與網路評價**：點商品照片，看板請 Claude 上網查規格和評價（PTT、Dcard、Mobile01、部落格），每一點都附 [1]、[2] 引用；評的不是同一款會標出來，沒有同款評價時會先提醒。
- **篩選與排序**：只看喜歡、隱藏二手或配件、價格滑桿、排序都收在這個按鈕裡。

**挑好之後**
- **喜歡／不要**：你按的 Claude 都看得到，聊天時會照著幫你縮小範圍。
- **松果罐**：按商品右上角的松果收藏，換搜別的東西也會留著。「更新即時價格」會請 Claude 上網查目前價格，顯示降了或漲了多少。

**小栗**
- 待在畫面右下角，平常會揮手。Claude 在分類時它在想，你按喜歡或收藏時它跳一下，查不到時不好意思，你慢慢逛時打瞌睡。點它會說一句小提示。
- 對話泡泡可以收起來。電腦開了「減少動態效果」時，小栗就不動。
- 插畫原圖在 `assets/mascot/`。

## 安裝

需要 [uv](https://docs.astral.sh/uv/) 和 Python 3.13 以上。栗比比還沒上架 PyPI，請下載原始碼後在本機執行：

```bash
git clone https://github.com/jerry10301/kuri-bibi.git
cd kuri-bibi
uv sync
```

下面設定裡的 `/path/to/kuri-bibi` 換成你放專案的資料夾。

### Claude Code

```bash
claude mcp add kuri-bibi -- uv run --directory /path/to/kuri-bibi kuri-bibi-mcp
```

### Claude Desktop

編輯設定檔：

| 系統 | 路徑 |
|------|------|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |
| Linux | `~/.config/Claude/claude_desktop_config.json` |

```json
{
  "mcpServers": {
    "kuri-bibi": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/kuri-bibi", "kuri-bibi-mcp"]
    }
  }
}
```

### Gemini CLI

在 `~/.gemini/settings.json` 加上同樣的 `mcpServers` 設定。Gemini CLI 沒有 Artifact 頁面，只能用 `compare_prices`。

### ChatGPT 與 Perplexity

- **ChatGPT（Developer Mode，Plus 以上方案）**：只接受遠端 HTTPS 的 MCP 伺服器，需要先部署或用 ngrok 轉出去，再到 Settings → Connectors 新增。詳見 [OpenAI 說明](https://developers.openai.com/apps-sdk/deploy/connect-chatgpt/)。
- **Perplexity（macOS 桌面版）**：Settings → Connectors → Add Connector → Simple，指令填 `uv run --directory /path/to/kuri-bibi kuri-bibi-mcp`。詳見 [Perplexity 說明](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity)。

> 從原專案升級：舊指令 `price-compare-mcp`、`price-compare` 仍然可以用，原本的設定不用改。

## 工具參數

### compare_prices

| 參數 | 類型 | 預設值 | 說明 |
|------|------|--------|------|
| `query` | str | （必填） | 搜尋關鍵字 |
| `top_n` | int | 20 | 主商品回傳筆數 |
| `accessory_n` | int | 10 | 配件（手機殼、充電線、保護貼、耳塞套…）回傳筆數，0 = 不回傳 |
| `min_price` / `max_price` | int | 0 | 價格範圍，0 = 不限 |
| `require_words` | list[list[str]] | None | 名稱必須包含的字。組與組是「而且」，組內是「或」。例：`[["SONY", "索尼"], ["電視", "TV"]]` |
| `include_auction` | bool | False | 是否包含 Yahoo拍賣與露天的競標商品 |
| `platform` | str | None | 只查一個平台：pchome、momo、coupang、etmall、rakuten、yahoo_shopping、yahoo_auction、costco、pxbox、uniprosperity、books、ruten、buy123、pcone、shopee |
| `mode` | str | `"full"` | `full` 查全部 15 個平台，約 2 秒；`fast` 查 10 個快速平台，約 0.5 秒 |

**回傳**：TOON 格式（比 JSON 省 token），包含：
- `main`、`accessories`：主商品與配件，每筆有 `name`、`price`、`url`、`platform`、`image`、`used`
- `note`：只在需要時出現，例如結果幾乎都是配件時，提示用 `min_price` 重新搜尋

**怎麼分主商品和配件**：看商品名稱。例如含「保護殼」「充電線」「耳塞套」，或寫「適用 iPhone 16」、列出一串型號的，歸為配件；清潔用品、替換零件、杯套也算配件。名稱裡的贈品（「送保護殼」「含原廠配件」）不影響判斷。搜尋配件本身時（如「iPhone 16 手機殼」），手機殼會算主商品。

**二手標示**：名稱寫「二手」「福利品」「認證B級」「9成新」「展示機」的商品，`used` 為 true，避免把最便宜的二手價誤當新品價。

```python
compare_prices(query="SONY 50吋電視")                         # 全部平台
compare_prices(query="Apple AirPods Pro", platform="pchome")  # 只查 PChome
compare_prices(                                                # (JBL 或 BOSE) 而且 (防水 或 IP67)
    query="藍牙喇叭",
    require_words=[["JBL", "BOSE"], ["防水", "IP67"]],
    min_price=500, max_price=5000,
)
```

> Coupang 等平台有時會混進不相關的便宜商品，用 `require_words` 可以濾掉。全部平台一起查的時間取決於最慢的平台（pcone 約 1.9 秒，是網站本身的速度），要更快請用 `mode="fast"`。

### browse_products

| 參數 | 類型 | 預設值 | 說明 |
|------|------|--------|------|
| `query` | str | （必填） | 搜尋關鍵字 |
| `count` | int | 60 | 看板上的主商品數（最多 100），平均分到各價位段 |
| `accessory_n` | int | 0 | 加在後面的配件數 |
| `min_price` / `max_price` | int | 0 | 之後幾輪用來縮小價位。不設時以這類商品的一般價格為中心，往下、往上各 8 倍，避免「平板」這類詞被便宜配件洗掉 |
| `require_words` / `include_auction` / `platform` | | | 同 `compare_prices` |
| `output_dir` | str | `~/kuri-bibi-boards` | 看板檔案放的資料夾，也可以用環境變數 `KURI_BIBI_BOARD_DIR` 設定 |

工具會寫出看板頁面、商品縮圖拼圖和小栗的圖檔，並回傳給 Claude 看的編號縮圖。Claude 會依工具說明把看板建立成 Artifact 頁面，再寫入分類、標籤和推薦。網站的商品圖片不能直接顯示在頁面上，所以工具會先下載縮圖，每次約 1～2 秒。

## 直接在終端機比價

```bash
uv run kuri-bibi "Nintendo Switch"
uv run kuri-bibi "Sony 耳機" -n 5 --min 1000 --max 5000 --desc
uv run kuri-bibi "保溫瓶" --html          # 另外產生附圖片的網頁
```

| 參數 | 說明 |
|------|------|
| `query` | 搜尋關鍵字（必填） |
| `-n`, `--top` | 主商品顯示筆數（預設 10） |
| `-a`, `--accessories` | 配件顯示筆數，0 = 不顯示（預設 5） |
| `--min` / `--max` | 價格範圍 |
| `--desc` | 價格由高到低 |
| `-r`, `--require` | 名稱必須包含的字，逗號分隔表示「其一即可」，可重複使用。例：`-r SONY,索尼 -r 電視` |
| `-p`, `--platform` | 只查一個平台，例如 `momo` |
| `--fast` | 只查回應快的平台 |
| `--auction` | 包含 Yahoo拍賣與露天的競標商品 |
| `--html [檔案]` | 另外產生附商品圖片的網頁並用瀏覽器打開 |

## 開發

```bash
uv sync --extra dev
uv run pytest -m "not live"                          # 離線測試，約 10 秒
uv run pytest -m live                                # 真的連到各購物網站
uv run ruff check src tests
uv run mypy src/kuri_bibi/ --ignore-missing-imports
```

- 程式在 `src/kuri_bibi/`：`platforms/` 是各平台的搜尋，`service.py` 負責同時查詢與合併，`classify.py` 分主商品與配件，`gallery.py` 和 `gallery_page.html` 是看板，`mcp_server.py` 是 MCP 工具。
- 新增平台時，繼承 `BasePlatform`，實作 `_fetch`（連網）和 `_extract`（解析），去重、價格範圍、排序由共用流程處理。

## 致謝與使用的開源專案

本專案是 [coseto6125/mcp-taiwan-price-compare](https://github.com/coseto6125/mcp-taiwan-price-compare)（MIT 授權，© 2024 coseto6125）的延伸版本。原本 14 個平台的搜尋與比價程式來自原專案；蝦皮（經飛比價格）、主商品／配件分類改善、二手標示、看板與小栗是本專案加上的。

程式使用的開源套件：

| 套件 | 用途 | 授權 |
|------|------|------|
| [FastMCP](https://github.com/PrefectHQ/fastmcp) | MCP 伺服器框架 | Apache-2.0 |
| [never_primp](https://github.com/Neverland/never_primp) | 模擬瀏覽器的連線，抓取各購物網站 | MIT |
| [msgspec](https://github.com/jcrist/msgspec) | 快速解析網站回傳的 JSON | BSD-3-Clause |
| [etoon](https://github.com/coseto6125/etoon) | TOON 格式輸出，減少 token 用量 | Apache-2.0 |
| [Pillow](https://github.com/python-pillow/Pillow) | 看板的商品縮圖、拼圖與吉祥物圖檔 | MIT-CMU |

開發工具：[pytest](https://github.com/pytest-dev/pytest)、[Ruff](https://github.com/astral-sh/ruff)、[mypy](https://github.com/python/mypy)、[tiktoken](https://github.com/openai/tiktoken)，皆為 MIT 授權。

其他素材：
- 字體：[Chiron GoRound TC](https://fonts.google.com/specimen/Chiron+GoRound+TC)（SIL Open Font License），由 Google Fonts 提供。
- 吉祥物「小栗」：本專案原創角色。插畫由 Google Gemini（Antigravity CLI）依角色設定生成，再去背、裁切成看板用的圖檔。
- 商品價格與圖片來自各購物網站，版權屬於各網站與賣家。

## 授權

[MIT](LICENSE)。依授權保留原作者 coseto6125 的版權聲明。

## 參考資料

- [Model Context Protocol 官方文件](https://modelcontextprotocol.io/docs/develop/connect-local-servers)
- [Claude Desktop 使用本機 MCP 伺服器](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)

## 版本歷史

### 未發布
- 🏷️ **改名「栗比比 Kuri Bibi」**：套件名稱改為 `kuri-bibi`，新增指令 `kuri-bibi-mcp`、`kuri-bibi`（舊指令 `price-compare-mcp`、`price-compare` 保留）；README 重寫，註明原專案出處、使用的開源套件與素材來源
- 📓 **看板新風格**：暖色筆記本風格（米白底、白卡片、圓體字，橘色只用在價格）；小栗待在右下角陪逛、會揮手；看板打開先問一題、記下「你的需求」標籤；推薦商品附理由和符合／注意標籤；選購重點收成小筆記；篩選收進「篩選與排序」；收藏清單改名「松果罐」
- 🐿️ **看板吉祥物小栗**：原創小松鼠，依狀況換表情（分類中、你按喜歡、查評價、查不到、閒置），尊重「減少動態效果」設定
- 🖼️ **看圖一起挑**：新工具 `browse_products`，在聊天視窗旁做出附編號的商品照片看板；Claude 看縮圖分類、貼標籤、依你的描述篩選，你按的「喜歡／不要」Claude 也看得到；點商品可看 Claude 上網整理的規格與評價（附引用）；新增依賴 Pillow
- 🛍️ **蝦皮購物（`shopee`）**：從飛比價格收錄的蝦皮商品讀取，不需登入、約 0.2 秒，列入 `fast` 模式；價格是飛比最近一次收錄的，下單前請到蝦皮確認
- 🖼️ **商品圖片**：所有平台的結果都附圖片網址（`image`）；CLI 新增 `--html`
- 🗂️ **主商品／配件分類**：結果分成 `main` 與 `accessories`，新增 `accessory_n`；杯刷、除垢劑、杯套、替換零件也算配件，名稱裡的贈品不再造成誤判
- 🏷️ **二手標示**：每筆結果新增 `used` 欄位
- 💡 **搜尋提示**：結果幾乎都是配件時回傳 `note`
- 💰 **價格範圍交給網站處理**：momo、ETMall、樂天、萬家福直接用 `min_price`／`max_price` 向網站查詢，設定最低價後找得到更多正品
- ⌨️ **CLI 補齊參數**：`--require`、`--platform`、`--fast`、`--auction`、`--accessories`

### v0.5.0 (2026-08-03)
- 🏗️ **架構深化**：`BasePlatform` 由純介面宣告改為承載共用管線（去重、價格轉型、價格上下界、關鍵字分組、排序、截斷）。各平台只需實作 `_fetch`（連網）與 `_extract`（純函式），規則無法在平台間漂移
- 🐛 **ETMall 靜默失效**：`PageSize` 超過約 45 會回 400，而 service 固定傳 100，等於該平台在每次全平台搜尋都回 0 筆。改為分頁抓取後恢復
- 🐛 **排序宣稱不可信**：Coupang 的 `salePriceAsc`（實測 16 處逆序）與 Rakuten 的 `LowestPrice`（前 5 筆為贊助排序 720/2160/740/1080/1160）都不是真正升冪。改為一律由管線排序，`ordered_by_price` 這個會出錯的宣告直接移除
- 🧹 **依平台的基礎過濾**：各站以自身的資料特性排除「不是該商品售價」的刊登
  - Rakuten／Yahoo拍賣：站方回報價格區間者為多規格賣場的地板價（Rakuten 咖啡查詢中 47/100 是多規格，一個 $1~$140 的咖啡紙杯賣場會以 $1 排在最前）。實測 206 筆區間刊登的價差分佈在 6 倍與 10 倍之間有明顯谷底，超過 8 倍者排除。Yahoo購物中心沒有回報區間的欄位，不適用此規則
  - PChome：`【加價購】` 無法單獨購買
  - Yahoo拍賣：【徵】／求購／收購中（買方刊登）、請勿下標等佔位刊登、訂金專區、一元起標、滿額贈。比對的是交易意圖用語而非主題字，因此「維修工具」「訂製印章」這類以用途命名的正常商品會保留（早期版本比對裸的維修／訂製／客製化，60 筆結果丟掉 49 筆）
  - 仍會保留的是關鍵字灌水造成的偶然命中（例如 $1 髮圈因有「咖啡色」選項而命中「咖啡」），那屬相關性問題，請用 `require_words` 過濾
- 🐛 **ETMall 與 PChome 缺少去重**：其餘 12 個平台都有，這兩個沒有，共用管線一併補上
- 🐛 **分頁的 all-or-nothing 讓 ETMall 常態消音**：任一頁失敗就丟棄整組結果，實測 8 次搜尋有 3 次因此完全無結果，而每一次重試都會成功。改為逐頁重試，但仍拒絕有破洞的結果集（缺的若是第一頁，回的甚至不是站方最便宜的那批）
- 🐛 **商品名含跳脫引號被截斷**：先對整頁 unescape 再比對，`&quot;` 會變成裸引號提前關掉屬性比對，`SONY 27&quot;LCD` 只解析出 `SONY 27`。改為只對捕獲值做 unescape，並加上三個平台的跳脫引號 fixture 釘住
- 🛒 **平台擴充**：7 → 14 個平台，新增 Costco、全聯全電商、萬家福、博客來、露天市集、生活市集、松果購物，各附完整整合測試
- 🐛 **Coupang 修復**：該站改版為 Next.js 後舊選擇器全數失效、靜默回傳 0 筆。改以 CSS Module 前綴比對，並將已失效的 `sorter=LOWEST_PRICE_ASC` 換成 `salePriceAsc` 恢復低價優先
- ⚡ **`mode` 參數**：`full`（預設，14 平台，約 2.1 秒）／`fast`（9 個次秒級平台，約 0.5 秒）。指定 `platform` 時不受影響，慢平台一律可查
- 🔬 **離線解析測試**：新增 `tests/fixtures/` 與 `tests/test_parsers.py`，解析回歸不再需要真實網路才驗得出來（70 個測試、約 1.2 秒）。另附 `tests/fixtures/regenerate.py` 一次重抓全部 17 個 fixture，寫入前先用測試同一套 parser 讀回來，解析結果比現有 fixture 差就拒寫
- 🔧 **CI**：移除無 cp313 wheel 的 `regex-rs`（改用 stdlib `re`，實測快 2.4 倍）、平台矩陣補齊至 14 個、連網測試以 `live` marker 與離線測試分層（單一站台掛掉只紅該平台），發版流程加上閘門，版本號與測試未過不會上傳
- 🚀 **效能**：pcone 改用持久連線（2.42 → 2.00 秒）、rakuten 修正結果數上限（原本寫死只回 60 筆）、service 層加上單平台 3 秒上限

### v0.4.0 (2026-05-13)
- 📦 **CLI 全域指令**：新增 `price-compare` 與 `price-compare-mcp` 進入點
- ⬆️ **依賴升級**

### v0.3.3 (2025-12-08)
- 🔄 **工具統一**：合併 `compare_prices` 和 `search_platform` 為單一工具
  - `platform=None`（預設）：搜尋所有 14 平台
  - `platform="momo"` 等：搜尋指定單一平台
- 📝 **Prompt 強化**：優化 MCP 工具描述，讓 LLM 更容易理解使用方式

### v0.3.2 (2025-12-08)
- 🚀 **搜尋優化**：動態調整搜尋量，根據 `require_words` 過濾條件自動增加搜尋範圍
- 🎯 **結果完整性**：確保過濾品牌/型號時不漏掉最低價商品
- 📝 **Prompt 強化**：改進工具描述，明確標示 ✅ 正確用法和 ❌ 錯誤用法

### v0.3.1 (2025-12-08)
- 🐛 **Bug 修復**：修正 Yahoo 拍賣價格解析問題
- 📝 **文件更新**：完善 README 和 API 文件

### v0.3.0 (2025-12-08)
- ✨ **重大重構**：大規模架構重構，優化平台搜尋效率
- 🔄 **參數優化**：
  - 重命名 `coupang_keywords` → `require_words`（支援多平台）
  - 新增關鍵字分組邏輯（組間 AND、組內 OR）
  - 新增 `include_auction` 參數支援 Yahoo 拍賣競標商品
- 🚀 **性能改進**：
  - 使用 TOON 格式壓縮回應，降低 LLM token 消耗 ~30%
  - 優化平台架構，改進並發搜尋效率
- 🧪 **完整測試**：新增 CI/CD pipeline 和全平台測試覆蓋
- 📦 **依賴更新**：新增 `toon_format` 用於結果序列化

### v0.2.1 (2025-12-07)
- ✨ 更新 momo 和 rakuten 平台的 GraphQL 實現
- 📝 新增 yahoo 購物中心規劃文檔
- 🔧 優化 coupang 平台實現

### v0.2.0
- 新增多個電商平台支持
- 初版功能完善

### v0.1.0
- 項目初始版本
