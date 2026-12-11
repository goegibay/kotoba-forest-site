# 言葉森林 Kotoba Forest 官網

言葉森林（JLPT 日文單字 App）的產品官網。每種語言一個靜態頁，App Store 與 Google Play 雙商店下載。

- 內容規則：存在私人文件，不在本 repo
- 語言（目前發布）：zh-TW（`/`）、zh-CN（`/zh-CN/`）、en（`/en/`）、id（`/id/`）。右上選單切換語言頁；舊連結 `?lang=en`、`#id` 會導到對應語言頁
- 截圖：`img/<語言>-<0..7>.jpg`，來自 Google Play 各語言商店截圖（ASO v2）。順序：0 森林、1 森林選擇、2 單字卡、3 單字庫、4 統計、5 趨勢、6 診斷、7 設定考期

## 修改

```bash
# 改 src/ 之後重建（需要 node 讀 src/i18n.js）
python3 build.py
# 本機預覽
python3 -m http.server 8000   # 開 http://localhost:8000
```

- `build.py`：產生各語言 `index.html`（文字直接寫在 HTML）、`sitemap.xml`、`robots.txt`；發布語言在 `LANGS`，網址在 `BASE`
- `src/body.html`：版面、樣式、互動腳本
- `src/i18n.js`：各語文字（專有名詞以 App 的 `lib/i18n/locales/*.ts` 為準）
- `src/alt.json`：截圖替代文字
- `index.html`、`<語言>/index.html`：建置產物，不要直接改
