import cv2
import pytesseract
import re
import numpy as np
import io
from datetime import datetime, timedelta
from flask import Flask, request, render_template_string
from PIL import Image

app = Flask(__name__)

# ==========================================
# 前端 HTML 網頁介面設計
# ==========================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <title>Pikmin 蘑菇重生時間計算機</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f7f6; margin: 40px; color: #333; }
        .container { max-width: 600px; margin: auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
        h2 { text-align: center; color: #2c3e50; }
        form { display: flex; flex-direction: column; gap: 15px; }
        input[type="file"] { padding: 10px; border: 1px dashed #aaa; border-radius: 5px; }
        input[type="submit"] { background-color: #27ae60; color: white; border: none; padding: 12px; font-size: 16px; border-radius: 5px; cursor: pointer; transition: 0.3s; }
        input[type="submit"]:hover { background-color: #219150; }
        .result { background-color: #e8f8f5; padding: 20px; border-left: 5px solid #1abc9c; border-radius: 5px; margin-top: 25px; }
        .error { background-color: #fdebd0; border-left: 5px solid #e67e22; color: #d35400; padding: 15px; margin-top: 25px; }
        .highlight { color: #c0392b; font-size: 1.3em; font-weight: bold; }
        .debug-info { margin-top: 15px; font-size: 0.9em; color: #7f8c8d; background: #fdfefe; padding: 10px; border: 1px dashed #bdc3c7; border-radius: 5px; line-height: 1.5;}
        .time-source { font-size: 0.8em; color: #7f8c8d; font-weight: normal; margin-left: 10px;}
    </style>
</head>
<body>
    <div class="container">
        <h2>🍄 Pikmin 蘑菇重生時間計算機</h2>
        
        <form action="/" method="POST" enctype="multipart/form-data">
            <label>請上傳 Pikmin 大蘑菇截圖：</label>
            <input type="file" name="file" id="fileInput" accept="image/png, image/jpeg" required>
            <input type="hidden" name="file_timestamp" id="fileTimestamp">
            <input type="submit" value="上傳並計算">
        </form>

        {% if error_msg %}
            <div class="error">
                <strong>⚠️ 錯誤：</strong> {{ error_msg }}
            </div>
        {% endif %}

        {% if success %}
            <div class="result">
                <h3>✨ 計算結果：</h3>
                <p>📍 <b>截圖精準時間：</b> {{ screenshot_time }} <span class="time-source">({{ time_source }})</span></p>
                <p>🔍 <b>辨識剩餘時間：</b> 
                    {% if remain_hours > 0 %}{{ remain_hours }} 小時 {% endif %}
                    {% if remain_mins > 0 or remain_hours > 0 %}{{ remain_mins }} 分 {% endif %}
                    {{ remain_secs }} 秒
                </p>
                <hr style="border: 0; height: 1px; background: #bdc3c7; margin: 15px 0;">
                <p>💥 <b>蘑菇推毀時間：</b> {{ destroy_time }}</p>
                <p>🍄 <b>下次重生時間：</b> <span class="highlight">{{ respawn_time }}</span></p>
                
                <div class="debug-info">
                    🤖 <b>OCR 原始讀取文字：</b><br> {{ raw_text }} <br><br>
                    🎛️ <b>成功二值化參數 (Threshold)：</b> {{ best_threshold }}
                </div>
            </div>
        {% endif %}
    </div>

    <!-- 保留 JS 作為圖檔 Info 遺失時的最後保底機制 -->
    <script>
        document.getElementById('fileInput').addEventListener('change', function(e) {
            var file = e.target.files; 
            if (file) {
                document.getElementById('fileTimestamp').value = file.lastModified;
            }
        });
    </script>
</body>
</html>
"""

# ==========================================
# 後端 Web 路由與計算邏輯
# ==========================================
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'GET':
        return render_template_string(HTML_TEMPLATE)

    if request.method == 'POST':
        file = request.files.get('file')
        fallback_timestamp_ms = request.form.get('file_timestamp')

        if not file or file.filename == '':
            return render_template_string(HTML_TEMPLATE, error_msg="請選擇檔案！")

        try:
            file_bytes = file.read()
            screenshot_time = None
            time_source = "未知"
            
            try:
                pil_img = Image.open(io.BytesIO(file_bytes))
                info_time_str = None

                exif_data = pil_img.getexif()
                if exif_data:
                    # 使用小括號避開陣列讀取 Bug
                    for tag in (36867, 306):
                        if tag in exif_data:
                            info_time_str = str(exif_data[tag])
                            break
                
                if not info_time_str and hasattr(pil_img, 'info'):
                    if 'Creation Time' in pil_img.info:
                        info_time_str = str(pil_img.info['Creation Time'])

                if info_time_str:
                    time_nums = re.findall(r'\d+', info_time_str)
                    if len(time_nums) >= 6:
                        # 依序使用 pop(0) 取出數字
                        y = int(time_nums.pop(0))
                        m = int(time_nums.pop(0))
                        d = int(time_nums.pop(0))
                        h = int(time_nums.pop(0))
                        minute = int(time_nums.pop(0))
                        s = int(time_nums.pop(0))
                        screenshot_time = datetime(y, m, d, h, minute, s)
                        time_source = "📌 讀取自圖檔內部 Info"
            except Exception as e:
                print(f"Info 解析失敗: {e}")

            if not screenshot_time:
                if fallback_timestamp_ms and fallback_timestamp_ms != 'undefined':
                    timestamp_s = int(fallback_timestamp_ms) / 1000.0
                    screenshot_time = datetime.fromtimestamp(timestamp_s)
                    time_source = "⚠️ 圖檔 Info 遺失，使用本機修改時間"
                else:
                    return render_template_string(HTML_TEMPLATE, error_msg="圖檔內無時間 Info，且無法讀取本機時間。")

            cv2_img_bytes = np.frombuffer(file_bytes, np.uint8)
            img = cv2.imdecode(cv2_img_bytes, cv2.IMREAD_COLOR)

            if img is None:
                return render_template_string(HTML_TEMPLATE, error_msg="圖片解析失敗，請確認檔案格式。")

            img_h, img_w = img.shape[:2]
            crop_img = img[int(img_h * 0.40):int(img_h * 0.55), 0:int(img_w * 0.5)]
            gray_img = cv2.cvtColor(crop_img, cv2.COLOR_BGR2GRAY)
            enlarged_img = cv2.resize(gray_img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            
            # ========================================================
            # 💡 核心升級：動態二值化與 OCR 辨識防呆機制
            # 策略：以 200 為基準，上下微調 (每次加減 10) 測試最多 5 次
            # ========================================================
            thresholds_to_try = (200, 210, 190, 220, 180) 
            
            remain_match = None
            recognized_text = ""
            best_threshold = None
            current_text = ""  # 💡 修正 2：在迴圈外先宣告變數，避免未定義錯誤

            for thresh in thresholds_to_try:
                _, binary_img = cv2.threshold(enlarged_img, thresh, 255, cv2.THRESH_BINARY_INV)
            # 👇 啟動 Debug：將處理後的二值化圖片存檔到與 app.py 同一個資料夾 👇
            cv2.imwrite('debug_processed.png', binary_img)
    
            # 套用最新的最佳化參數：指定 LSTM 引擎、尋找稀疏文字、並拿掉 eng 語系
                custom_config = r'--oem 1 --psm 11 --dpi 300'
                current_text = pytesseract.image_to_string(binary_img, lang='chi_tra', config=custom_config)
                
                # 嘗試抓取時間格式
                match = re.search(r'(?:([0-9lIi|\]\[]+)\s*小?\s*時\s*)?(?:([0-9lIi|\]\[]+)\s*分\s*)?([0-9lIi|\]\[]+)\s*秒', current_text)
                
                # 如果成功抓到包含「秒」的格式，代表辨識成功，立刻中斷迴圈
                if match:
                    remain_match = match
                    recognized_text = current_text
                    best_threshold = thresh
                    break

            # 如果迴圈跑完還是沒有抓到 match，才回傳失敗
            if not remain_match:
                debug_text = recognized_text.strip() if recognized_text.strip() else current_text.strip()
                if not debug_text:
                    debug_text = "完全無法辨識文字"
                return render_template_string(HTML_TEMPLATE, 
                    error_msg=f"嘗試多種二值化參數後，仍無法辨識出剩餘時間。最後一次的 OCR 辨識結果：[{debug_text}]")

            def parse_num(num_str):
                if not num_str: 
                    return 0
                num_str = re.sub(r'[lIi|\]\[]', '1', num_str)
                return int(num_str)

            remain_hours = parse_num(remain_match.group(1))
            remain_mins = parse_num(remain_match.group(2))
            remain_secs = parse_num(remain_match.group(3))

            duration_until_destroyed = timedelta(hours=remain_hours, minutes=remain_mins, seconds=remain_secs)
            cooldown = timedelta(minutes=5)
            
            destroy_time = screenshot_time + duration_until_destroyed
            respawn_time = destroy_time + cooldown

            return render_template_string(HTML_TEMPLATE,
                success=True,
                screenshot_time=screenshot_time.strftime('%Y-%m-%d %H:%M:%S'),
                time_source=time_source,  
                remain_hours=remain_hours,
                remain_mins=remain_mins,
                remain_secs=remain_secs,
                destroy_time=destroy_time.strftime('%Y-%m-%d %H:%M:%S'),
                respawn_time=respawn_time.strftime('%Y-%m-%d %H:%M:%S'),
                raw_text=recognized_text.strip(),
                best_threshold=best_threshold # 💡 將成功使用的參數顯示在網頁上
            )

        except Exception as e:
            return render_template_string(HTML_TEMPLATE, error_msg=f"程式發生例外錯誤：{str(e)}")

if __name__ == '__main__':
    print("🚀 正在啟動 Web 伺服器，請打開瀏覽器前往 http://127.0.0.1:5001")
    app.run(host='0.0.0.0', port=5001, debug=True)
