# 🍄 Pikmin 蘑菇重生時間計算機 (Pikmin Mushroom Respawn Calculator)

這是一個專為《Pikmin Bloom》玩家設計的輔助工具。透過上傳遊戲中大蘑菇的戰鬥截圖，本程式能自動辨識畫面上的剩餘時間，並結合截圖的精確拍攝時間，自動計算出該**蘑菇被摧毀的時刻**以及**下一隻蘑菇的重生時間**（摧毀時間 + 5 分鐘冷卻時間）。

---

## 📌 主要目的與功能

### 1. 核心目的
在《Pikmin Bloom》中，掌握蘑菇重生的精確時間對於搶佔大蘑菇或規劃打菇時程至關重要。本專案提供一個簡單易用的 Web 介面，讓玩家上傳截圖後一鍵算出結果，免去手動計算的繁瑣步驟與出錯。

### 2. 主要功能
*   **輕量 Web 介面**：使用 Flask 框架架設，支援電腦與手機瀏覽器操作。
*   **精準時間回溯**：
    *   優先讀取圖檔內部的 EXIF 元資料（如拍照時間 `EXIF 36867`、`EXIF 306`）或 PNG `Creation Time`，確保即便在截圖一段時間後上傳，也能以「截圖當下的精準時間」為基準進行計算。
    *   若圖檔無時間元資料，會透過前端 JavaScript 獲取該圖檔在本機的最後修改時間（Last Modified）作為保底。
*   **專屬影像預處理**：
    *   自動將圖片裁剪至關鍵的「剩餘時間」區域（高度 40% ~ 55%，寬度 0% ~ 50% 範圍），避免畫面其他雜亂元素干擾。
    *   將該區域轉為灰階並放大兩倍，提升 OCR 文字辨識的清晰度。
*   **動態二值化（Binarization）與防呆機制**：
    *   針對不同截圖的背景與亮度，自動嘗試多種二值化閥值（依序為 `200`, `210`, `190`, `220`, `180`）。
    *   只要其中一種閥值成功辨識出符合「小時/分/秒」的格式即停止嘗試，大幅提高不同光暗背景下的辨識成功率。
*   **進階 Tesseract OCR 辨識**：
    *   採用繁體中文（`chi_tra`）語系檔。
    *   使用 LSTM 辨識引擎與稀疏文字偵測參數（`--oem 1 --psm 11 --dpi 300`）進行高精度解析。
*   **字元容錯修正**：自動將 OCR 辨識中容易與數字 `1` 混淆的符號（如 `l`, `I`, `i`, `|`, `]`, `[`）替換為 `1`。
*   **偵錯資訊顯示**：於結果頁面提供 OCR 原始辨識文字與成功二值化參數，方便排查無法辨識的圖片。

---

## 🛠️ 所需安裝套件與環境設定

本專案除了 Python 套件外，還必須在系統中安裝 **Tesseract OCR 引擎**。

### 1. 安裝系統相依性：Tesseract OCR

Tesseract 是本程式進行文字辨識的核心引擎，請依據您的作業系統進行安裝：

#### 🍏 macOS (使用 Homebrew)
請在終端機執行以下指令安裝主程式與語言包：
```bash
# 安裝 Tesseract OCR 主程式
brew install tesseract

# 安裝所有語言包 (包含 chi_tra 繁體中文)
brew install tesseract-lang
```

#### 🪟 Windows
1.  前往 [UB Mannheim Tesseract Windows 安裝檔](https://github.com/UB-Mannheim/tesseract/wiki) 下載最新版的安裝檔 (`.exe`)。
2.  執行安裝程式，在選擇元件（Choose Components）步驟中，展開 **Additional language data (download)**，勾選 **Traditional Chinese (繁體中文)**。
3.  完成安裝後，將 Tesseract 的安裝路徑（預設通常為 `C:\Program Files\Tesseract-OCR`）新增至系統的**環境變數 (Path)** 中，使系統命令列能直接調用 `tesseract`。

#### 🐧 Linux (Ubuntu / Debian)
請在終端機執行：
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
sudo apt-get install tesseract-ocr-chi-tra
```

---

### 2. 安裝 Python 依賴套件

建議先建立一個 Python 虛擬環境 (Virtual Environment)，再安裝所需的套件：

#### 步驟 A：建立並啟動虛擬環境 (選用，但強烈建議)
```bash
# 建立虛擬環境
python -m venv venv

# 啟動虛擬環境 (macOS / Linux)
source venv/bin/activate

# 啟動虛擬環境 (Windows Command Prompt)
venv\Scripts\activate

# 啟動虛擬環境 (Windows PowerShell)
.\venv\Scripts\Activate.ps1
```

#### 步驟 B：安裝套件
您可以直接使用 `requirements.txt` 安裝所有依賴庫：
```bash
pip install -r requirements.txt
```

或者手動安裝：
```bash
pip install Flask opencv-python pytesseract numpy Pillow
```

這些套件分別代表：
*   `Flask`：提供輕量化 Web 網頁伺服器與路由。
*   `opencv-python` (cv2)：用於截圖的裁剪、轉灰階、放大及二值化預處理。
*   `pytesseract`：Python 呼叫 Tesseract OCR 引擎的介面。
*   `numpy`：處理 OpenCV 影像資料的陣列運算。
*   `Pillow` (PIL)：讀取上傳圖片的 EXIF 等時間元資料。

---

## 🚀 執行與使用方式

1.  在專案根目錄下，於終端機執行：
    ```bash
    python app.py
    ```
2.  當終端機顯示 `🚀 正在啟動 Web 伺服器，請打開瀏覽器前往 http://127.0.0.1:5001` 後，使用瀏覽器打開該網址。
3.  點擊 **選擇檔案** 上傳您的 Pikmin Bloom 大蘑菇截圖。
4.  點擊 **上傳並計算**，網頁隨即會顯示：
    *   截圖的精準取得時間（並標示時間來源，例如 EXIF 或本機修改時間）。
    *   辨識出的剩餘時間。
    *   計算出的蘑菇摧毀時間。
    *   **下一隻蘑菇重生時間**（醒目紅字顯示）。
    *   底部的 OCR 原始辨識文字與 Threshold 閥值（供偵錯參考）。

---

## 📸 截圖上傳注意事項

1.  **畫面完整度**：截圖必須包含大蘑菇畫面上顯示「剩餘時間」（例如：`1小時23分45秒`）的區域，該區域一般位於畫面左側偏中上部。
2.  **圖片解析度**：請上傳原始截圖，避免經過其他社群軟體過度壓縮（壓縮可能導致剩餘時間文字模糊而無法辨識）。
3.  **語系設定**：本程式預設以繁體中文辨識，因此您的遊戲語言介面應為**繁體中文**。
