# Like2TG

將 X 帳號按讚的貼文輪詢後發到 Telegram 私人頻道。採用非官方 Twikit 與 Cookie；不需要 X 官方 API，但 X 可能隨時變更介面、限制存取或使 Cookie 失效。

## 準備

1. 安裝 Python 3.13 以上與 [uv](https://docs.astral.sh/uv/)。
2. 透過 Telegram 的 BotFather 建立 bot，加入私人頻道並設為有發文權限的管理員。取得頻道的數字 chat ID（通常以 `-100` 開頭）；可透過 Telegram Bot API 的 `getUpdates` 在頻道發文後取得 `channel_post.chat.id`。不要將 token 貼給任何第三方服務。
3. 以自己的 X 帳號登入，將 Cookie 匯出至專案根目錄的 `cookies.json`。Twikit 預期的是名稱到值的 JSON 物件，例如 `{"auth_token": "...", "ct0": "..."}`，不是瀏覽器 Cookie 物件的陣列。必須使用自己帳號有效的 Cookie，且帳號須能讀取自己的按讚清單。
4. 在專案根目錄建立 `.env`：

   ```dotenv
   TG_BOT_TOKEN=你的_bot_token
   TG_CHAT_ID=-100你的頻道ID
   CHECK_INTERVAL=600
   # X_COOKIES_FILE=cookies.json
   # STATE_FILE=likes.sqlite3
   ```

5. 執行：

   ```powershell
   uv sync --group dev
   uv run python src\main.py
   ```

程式必須持續執行才會輪詢，按 `Ctrl+C` 停止。`CHECK_INTERVAL` 是兩次同步之間的等待秒數，必須大於零；同步本身及 Telegram 發送也會耗時。出現授權錯誤時，重新匯出 Cookie 並重啟；程式不會自動將更新後的 Cookie 寫回檔案。

## 行為與限制

- **首次啟動會推送 X 目前可分頁取得的所有既有按讚**，可能產生大量訊息與 API 流量。之後按讚也會推送；不能保證 X 會提供完整歷史或所有分頁。每次輪詢都會掃描可取得的清單，帳號按讚量大時可能很慢或遭遇速率限制。
- 按來源帳號、頻道與貼文 ID 去重，成功發送後寫入 SQLite。重啟需保留 `likes.sqlite3`；刪除或更換資料庫、帳號或頻道會重新推送。已送出的貼文取消讚再重新按讚不會再次推送。舊版的 `sent_tweets.json` 不會自動匯入。
- 貼文依清單順序反向發送；圖片、影片和 GIF 會附帶原文與連結。影片超過 50 MiB 時只發說明與連結；無可用 MP4 或網路錯誤會記錄錯誤並在下次輪詢重試。
- Telegram 不支援跨訊息交易：若一篇貼文的部分媒體已送出後失敗，或送出後尚未寫入資料庫就中斷，重試可能造成重複。輪詢期間取消讚、X 清單缺漏或服務停機都可能導致漏送，無法保證即時或恰好一次投遞。
- `.env`、Cookie 與資料庫均含敏感資料，請勿上傳或分享。使用自訂檔案路徑時也要確保不會被 Git 追蹤，並限制檔案權限。

## 維護與測試

`src\models.py` 是來源無關的貼文模型；`src\service.py` 定義來源、投遞及狀態介面；`src\x_source.py`、`src\delivery.py` 與 `src\storage.py` 是各自的實作。未來可新增社群來源並提供自己的帳號／頻道 scope；目前沒有實作 Instagram，能否讀取 IG 按讚取決於該平台提供的介面與權限。

```powershell
uv run pytest
uv run ruff check src tests
uv run pyright
```

測試使用模擬資料，不會連接真實 X 或 Telegram。