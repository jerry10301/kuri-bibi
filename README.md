<p align="center"><img src="assets/mascot/xiaoli_welcome.png" alt="小栗：披著薄荷綠斗篷、拿著綠色筆記本的小松鼠" width="200"></p>

<h1 align="center">栗比比 Kuri Bibi</h1>

<p align="center">小栗陪你比一比：和 Claude 一起比價、一起挑的台灣購物小幫手</p>

---

栗比比是一個 [MCP](https://modelcontextprotocol.io/) 伺服器。加進 ChatGPT、Claude（或其他支援 MCP 的 AI 助理）之後，你可以：

- **用一句話比價**：「幫我找 AirPods Pro 最便宜的」，它會同時查 15 個台灣購物網站，把主商品和配件分開列出。
- **看照片一起挑**：「我想買保溫瓶」，它會在對話裡做出一個商品照片看板。吉祥物小松鼠「小栗」先問你一題，Claude 按類別整理商品、挑出推薦並寫上理由，你在看板上按喜歡或收藏，Claude 都看得到。

**不用安裝，馬上試**：到 <https://skwicat.com/kuri-bibi> 照著把連接器加進 ChatGPT 或 claude.ai 就能用。

> 本專案以 [coseto6125/mcp-taiwan-price-compare](https://github.com/coseto6125/mcp-taiwan-price-compare)（MIT 授權）為基礎延伸開發，詳見[致謝與使用的開源專案](#致謝與使用的開源專案)。

## 支援的平台

momo、PChome、Coupang 酷澎、ETMall 東森、Rakuten 樂天、Yahoo購物中心、Yahoo拍賣、Costco、全聯全電商、萬家福、博客來、露天市集、生活市集、松果購物、蝦皮購物，共 15 個。

蝦皮、酷澎、博客來的網站會擋程式查詢，這三家改從[飛比價格](https://feebee.com.tw/)收錄的商品讀取，價格是飛比最近一次收錄的，下單前請到賣場確認。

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

不想下載專案的話，也可以直接連網路上的栗比比（見[在 ChatGPT、claude.ai 使用](#在-chatgptclaudeai-使用不用安裝)）：

```bash
claude mcp add --transport http kuri-bibi https://skwicat.com/kuri-bibi/mcp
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

## 在 ChatGPT、claude.ai 使用（不用安裝）

栗比比已經架在網路上，加一個連接器就能用，不用下載任何東西。完整圖文教學：**<https://skwicat.com/kuri-bibi>**

連接器網址：

```
https://skwicat.com/kuri-bibi/mcp
```

### ChatGPT

1. 打開 [chatgpt.com/plugins](https://chatgpt.com/plugins)，按右上角的「新增」→「新增自訂 MCP 伺服器」。
2. 名稱填「栗比比」，伺服器 URL 貼上連接器網址，身分驗證改成「無需身分驗證」，勾選「我已瞭解並希望繼續」，按「建立為外掛程式」。
3. 按「連接 栗比比」。
4. 開新對話，輸入 `@栗` 選「栗比比」，再打想買的東西，例如「我想買保溫瓶，幫我做個看板挑」。

<p><img src="deploy/cloudflare-worker/shots/chatgpt-2-form.webp" alt="ChatGPT 的新增自訂 MCP 伺服器表單" width="360"> <img src="deploy/cloudflare-worker/shots/chatgpt-6-board.webp" alt="ChatGPT 對話裡的保溫瓶看板" width="360"></p>

實測 ChatGPT 免費帳號的網頁版就能加。

### claude.ai（Claude Desktop、手機 App 會跟著有）

1. 打開 [claude.ai/plugins](https://claude.ai/plugins)（左側選單「外掛程式」），按右上角的「新增 ▾」，選新增自訂連接器。
2. 伺服器 URL 貼上連接器網址，按「繼續」。
3. 名稱預設是「Skwicat MCP」，改成「栗比比」；登入方式維持「無需登入」，按「新增」。
4. 看到「已連接至 栗比比」就好了。按「在對話中試用」開新對話，打想買的東西。第一次用時 Claude 可能會問能不能使用栗比比的工具，選允許。

<p><img src="deploy/cloudflare-worker/shots/claude-3-name.webp" alt="claude.ai 新增自訂連接器，名稱改成栗比比" width="360"> <img src="deploy/cloudflare-worker/shots/claude-6-board.webp" alt="claude.ai 對話裡的保溫瓶看板" width="360"></p>

免費方案可以加 1 個自訂連接器；Team、Enterprise 方案要由組織擁有者在管理設定裡加。

### 要知道的事

- **免費**：回答你的是你自己的 ChatGPT 或 Claude，用的是你帳號原本的額度。
- **只查公開價格**：不用登入，不會碰到你的帳號或檔案。
- **看板 7 天後刪除**：看板只存商品、AI 的分類和你按的喜歡。松果罐用瀏覽器裡的隨機編號區分，不對應任何身分。
- **可能暫停**：伺服器設了每月預算上限，用量超過時當月會停止服務，下個月恢復。

## 自己架設

想在自己的電腦或雲端帳號執行，讓 ChatGPT、claude.ai 連到你自己的網址，先照上面「安裝」把專案下載好，再用網址模式啟動：

```bash
uv run kuri-bibi-mcp --http
```

服務在 `http://127.0.0.1:8000/mcp`。ChatGPT、claude.ai 只能連到外面連得到的 HTTPS 網址，所以還要一個公開網址，下面兩種擇一。看板資料預設存在 `~/kuri-bibi-boards`，可用環境變數 `KURI_BIBI_BOARD_DIR` 改位置。

### 在自己的電腦上，用 Cloudflare 免費通道

另外開一個終端機視窗（macOS 用 `brew install cloudflared` 安裝）：

```powershell
winget install --id Cloudflare.cloudflared
```

```bash
cloudflared tunnel --url http://localhost:8000
```

畫面上的 `https://xxxx-xxxx.trycloudflare.com` 後面加上 `/mcp` 就是連接器網址。電腦和兩個視窗都要一直開著；每次重新執行網址都會變，要固定網址可以用 Cloudflare 帳號建立[具名通道](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/)。知道網址的人都能用，不用時把視窗關掉。

### 放到 Google Cloud Run

skwicat.com 上的栗比比就是這樣架的：

- **`Dockerfile`**：網址模式的容器。放在台灣機房（`asia-east1`），15 個平台都查得到，結果和在台灣的電腦上一樣。
- **看板資料**：掛一個 Cloud Storage bucket 到容器裡，`KURI_BIBI_BOARD_DIR` 指到掛載的資料夾；bucket 設生命週期規則，`app-boards/` 7 天後刪除。
- **`deploy/budget-cap/`**：預算上限。帳單預算通知送到 Pub/Sub，這個 Cloud Function 收到用量達到預算的通知時，把專案的帳單帳戶解除連結，服務就停下來，不會超支。
- **`deploy/cloudflare-worker/`**：把 `skwicat.com/kuri-bibi` 轉到 Cloud Run 的 Cloudflare Worker，網址根目錄是上面的教學頁。Cloud Run 位址用 `npx wrangler secret put ORIGIN` 設定，不放進 git。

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
| `mode` | str | `"full"` | `full` 查全部 15 個平台，約 2 秒；`fast` 查 11 個快速平台，約 0.5 秒 |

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

> 平台有時會混進只沾到邊的商品，用 `require_words` 可以再濾得更嚴。全部平台一起查的時間取決於最慢的平台（pcone 約 1.9 秒，是網站本身的速度），要更快請用 `mode="fast"`。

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

### v0.6.0（2026-12-18）
- 🔧 **酷澎、博客來恢復可用**：兩個網站現在都會擋程式查詢（酷澎回「沒有權限存取此頁面」，博客來要求勾選「確認您是人類」），原本的搜尋一直查不到東西。改成和蝦皮一樣從飛比價格讀取，每次約 0.2 秒，酷澎也列入 `fast` 模式
- 🎯 **只留和搜尋相符的商品**：各平台常塞不相關的商品（搜保溫瓶出現零食），AI 把搜尋縮短時還會撈回不同對象的商品（「恐龍小孩衣」縮成「連身衣」）。現在商品名稱要對上搜尋的每個詞才會列出，「小孩、兒童、寶寶、嬰兒」等視為同一個詞
- ☁️ **架在網路上**：<https://skwicat.com/kuri-bibi> 提供連接器網址和圖文教學，ChatGPT、claude.ai 加個連接器就能用。服務跑在 Cloud Run 台灣機房，設每月預算上限，超過自動停用帳單；新增 `Dockerfile` 與 `deploy/`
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

本專案是 [coseto6125/mcp-taiwan-price-compare](https://github.com/coseto6125/mcp-taiwan-price-compare)（MIT 授權，© 2024 coseto6125）的延伸版本。原本 14 個平台的搜尋與比價程式來自原專案；蝦皮、酷澎、博客來改經飛比價格讀取、商品與搜尋相符檢查、主商品／配件分類改善、二手標示、看板與小栗是本專案加上的。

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
