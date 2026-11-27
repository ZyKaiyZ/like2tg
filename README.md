# like2tg

一個輕量、模組化的非同步背景機器人，定期抓取你在 X (Twitter) 上的最新按讚貼文，並自動增量轉發至指定的 Telegram 頻道或群組。

## 核心特性

* **增量同步機制：** 首次啟動時自動建立基準線（Baseline），後續僅抓取並推播新增的按讚貼文，避免歷史貼文洗版。
* **狀態持久化：** 採用 SQLite（啟用 WAL 模式）記錄已同步的貼文狀態與游標，重啟程式不會重複推播。
* **多媒體支援：** 自動解析貼文中的圖片（Photo）、影片（Video，自動挑選最高畫質 MP4 串流）與 GIF 動圖。
* **風控與節流保護：** 支援單輪最大推播數限制（`DEFAULT_MAX_PUBLISH_PER_RUN`）、推播間隔延遲，以及 `429 Rate Limit` 與憑證過期例外處理。

## 環境需求

* **Python：** `>= 3.13`
* **套件管理工具：** [uv](https://docs.astral.sh/uv/)
* **Telegram Bot：** 透過 [@BotFather](https://t.me/BotFather) 建立機器人並取得 Token，將機器人加入目標頻道／群組並賦予發送訊息權限。
* **X (Twitter) Cookies：** 已登入 X 帳號的瀏覽器匯出 JSON 格式 Cookies 檔。

## 快速開始

### 1. 安裝依賴

```bash
uv sync
```

### 2. 準備 X Cookies

1. 在瀏覽器（Chrome / Edge / Brave）登入你的 X 帳號。
2. 使用 Cookie 匯出擴充套件（例如 **Cookie-Editor**）在 `x.com` 頁面匯出 **JSON** 格式。
3. 將檔案儲存至 `data/x_cookies.json`。

### 3. 設定環境變數

在專案根目錄建立 `.env` 檔案並填入以下設定：

```env
# Telegram 設定
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
TELEGRAM_THREAD_ID=

# 檔案路徑
X_COOKIES_PATH=
DATABASE_PATH=

# 排程與推播參數
CHECK_INTERVAL=
DEFAULT_FETCH_LIMIT=
DEFAULT_MAX_PUBLISH_PER_RUN=
DEFAULT_PUBLISH_INTERVAL_SECONDS=
```

### 4. 啟動機器人

```bash
uv run ./src/main.py
```

* 首次執行時，若資料庫尚無紀錄，機器人會建立初始基準線並發送提示訊息：`✅ X initialized, future likes will be synced automatically.`。
* 之後每當你在 X 上按讚新貼文，機器人便會在下一個輪詢週期自動轉發至 Telegram。

## 環境變數說明

| 變數名稱 | 必填 | 預設值 | 說明 |
| --- | --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | 是 | - | Telegram Bot API Token |
| `TELEGRAM_CHAT_ID` | 是 | - | 目標頻道或群組 ID（如 `-100...` 或 `@channel`） |
| `TELEGRAM_THREAD_ID` | 否 | `None` | 若目標為超級群組的 Forum Topic，填入對應的 Topic ID |
| `X_COOKIES_PATH` | 是 | - | X 登入憑證 Cookies JSON 檔案路徑 |
| `DATABASE_PATH` | 否 | `data/state.db` | SQLite 狀態資料庫儲存路徑 |
| `CHECK_INTERVAL` | 否 | `600` | 輪詢檢查間隔（秒），最小值 `30` |
| `DEFAULT_FETCH_LIMIT` | 否 | `20` | 每次向 X 請求的最新按讚貼文數量上限 |
| `DEFAULT_MAX_PUBLISH_PER_RUN` | 否 | `5` | 單輪最多推播幾則貼文，防止一次累積過多觸發風控 |
| `DEFAULT_PUBLISH_INTERVAL_SECONDS` | 否 | `1.5` | 每則推播之間的發送延遲秒數 |

## 開發與程式碼品質檢查

本專案使用 `ruff` 進行格式化與 Lint，`pyright` 進行嚴格靜態型別檢查，`pytest` 執行測試：

```bash
# 程式碼檢查與自動格式化
uv run ruff check --fix .
uv run ruff format .

# 靜態型別檢查 (Strict Mode)
uv run pyright

# 執行單元測試與覆蓋率報告
uv run pytest
```