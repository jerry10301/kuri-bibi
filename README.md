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
| `browse_products` | 外型比規格重要、還沒決定買哪款（保溫瓶、衣服、包包、家具、禮物） | 對話裡（或聊天視窗旁）的商品照片看板，和 AI 一起篩選 |

## 看板：和小栗一起挑

> 看板有兩種顯示方式，栗比比會自動選：
> - **ChatGPT、claude.ai 網頁版、Claude Desktop**：看板直接顯示在對話裡（MCP Apps），可以按「放大看板」全螢幕看。
> - **Claude Code 等不支援 MCP Apps 的應用程式**：Claude 把看板建立成聊天旁邊的 Artifact 頁面。
>
> 在對話裡的看板不能自己呼叫 AI，所以查評價、看備用商品照片分類、更新松果罐價格這三件事，會改成按下按鈕後在聊天裡請 AI 做，做好再顯示回看板。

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

### Perplexity

Perplexity（macOS 桌面版）：Settings → Connectors → Add Connector → Simple，指令填 `uv run --directory /path/to/kuri-bibi kuri-bibi-mcp`。詳見 [Perplexity 說明](https://www.perplexity.ai/help-center/en/articles/11502712-local-and-remote-mcps-for-perplexity)。

> 從原專案升級：舊指令 `price-compare-mcp`、`price-compare` 仍然可以用，原本的設定不用改。

## 在 ChatGPT、claude.ai 網頁版使用

ChatGPT 和 claude.ai 網頁版不會在你的電腦上執行程式，只能用「網址」連到 MCP 伺服器。所以要做兩件事：讓栗比比用網址提供服務，再給它一個外面連得到的 HTTPS 網址。

> 比價和看板都能用：看板會直接顯示在對話裡。看板的資料（分類、你按的喜歡、松果罐）存在執行栗比比的電腦上，預設在 `~/kuri-bibi-boards`。

### 步驟 1：用網址模式啟動栗比比

先照上面「安裝」把專案下載好，然後在專案資料夾執行：

```bash
uv run kuri-bibi-mcp --http
```

看到 `Uvicorn running on http://127.0.0.1:8000` 就是好了。這個視窗不要關。

### 步驟 2：取得公開的 HTTPS 網址

用 Cloudflare 的免費通道，不用註冊帳號。另外開一個終端機視窗：

```powershell
winget install --id Cloudflare.cloudflared
```

```bash
cloudflared tunnel --url http://localhost:8000
```

畫面上會出現一個像 `https://xxxx-xxxx.trycloudflare.com` 的網址。**連線網址是它後面加上 `/mcp`**，例如 `https://xxxx-xxxx.trycloudflare.com/mcp`。

> macOS 用 `brew install cloudflared` 安裝。

要注意：
- **電腦要開著**：兩個視窗都要一直開著，關掉後 ChatGPT、Claude 就連不到。
- **網址每次都會變**：重新執行 `cloudflared` 會拿到新網址，要回到 ChatGPT、claude.ai 把連接器的網址改掉。想要固定網址，可以用 Cloudflare 帳號建立[具名通道](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/)。
- **知道網址的人都能用**：栗比比只會查公開的商品價格，不會碰到你的檔案或帳號，但搜尋是從你的網路連出去的。不用的時候把兩個視窗關掉。
- **為什麼不放到雲端主機**：博客來等網站會擋海外和雲端機房的連線，在台灣的電腦上執行，15 個平台才查得齊。

### 步驟 3A：連到 ChatGPT

<!-- CHATGPT_STEPS -->

### 步驟 3B：連到 claude.ai 網頁版

<!-- CLAUDE_STEPS -->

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

工具會寫出看板頁面、商品縮圖拼圖和小栗的圖檔，並回傳給 AI 看的編號縮圖。支援 MCP Apps 的應用程式會直接在對話裡顯示看板，AI 用 `board_write`、`board_read` 寫入分類、標籤和推薦、讀取你按的喜歡；其他應用程式則由 Claude 依工具說明把看板建立成 Artifact 頁面。網址模式下 `output_dir` 不會使用，看板一律存在伺服器自己的資料夾。網站的商品圖片不能直接顯示在頁面上，所以工具會先下載縮圖，每次約 1～2 秒。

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

## 授權

[MIT](LICENSE)。依授權保留原作者 coseto6125 的版權聲明。

## 參考資料

- [Model Context Protocol 官方文件](https://modelcontextprotocol.io/docs/develop/connect-local-servers)
- [Claude Desktop 使用本機 MCP 伺服器](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)

## 版本歷史

### 未發布
- 🌐 **網址模式**：`kuri-bibi-mcp --http` 以 Streamable HTTP（`/mcp`）提供服務，給 ChatGPT、claude.ai 網頁版連線；`compare_prices` 標示為唯讀，ChatGPT 不會每次搜尋都要求確認
- 🪟 **看板改用 MCP Apps**：ChatGPT、claude.ai、Claude Desktop 直接在對話裡顯示看板，不必建立 Artifact；看板資料存在栗比比這邊，AI 用新工具 `board_read`、`board_write` 讀寫，看板每 3 秒同步；你按的喜歡、需求和價格範圍會自動告訴 AI。查評價、備用商品分類、更新松果罐價格改成在聊天裡請 AI 做（新工具 `board_reserve_sheets` 讓 AI 看備用商品照片）。Claude Code 仍用 Artifact 看板
- 🐛 **工具說明沒有完整送到 AI**：FastMCP 只保留 docstring 開頭的說明和參數，寫在 `Returns` 底下的內容會被丟掉，所以看板的 7 個操作步驟、比價結果要顯示圖片和標示二手的說明，AI 都沒收到。比價的說明移到開頭；看板步驟改成隨結果一起回傳，只在建看板時才佔用字數。測試改成檢查 AI 實際收到的內容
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

v0.5.0 及更早的版本是原專案的紀錄，請見 [coseto6125/mcp-taiwan-price-compare](https://github.com/coseto6125/mcp-taiwan-price-compare)。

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

開發工具：[pytest](https://github.com/pytest-dev/pytest)、[Ruff](https://github.com/astral-sh/ruff)、[mypy](https://github.com/python/mypy)，皆為 MIT 授權。

其他素材：
- 字體：[Chiron GoRound TC](https://fonts.google.com/specimen/Chiron+GoRound+TC)（SIL Open Font License），由 Google Fonts 提供。
- 吉祥物「小栗」：本專案原創角色。插畫由 Google Gemini（Antigravity CLI）依角色設定生成，再去背、裁切成看板用的圖檔。
- 商品價格與圖片來自各購物網站，版權屬於各網站與賣家。
