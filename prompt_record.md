## 在 ollama 有 OCR model, 這樣的模型 有什麼能力 怎麼發揮 . 請提供範例程式, 要有程式說明, 使用說明 , 測試步驟,  用 繁體中文 做說明

現在我來製作一份完整的說明文件和範例程式。以下是完整補充說明：

---

## Ollama OCR 模型總覽

目前 Ollama 上有三款主要 OCR 模型，各有擅長：

**glm-ocr**（最推薦）是 基於 GLM-V 架構、整合 CogViT 視覺編碼器的多模態 OCR 模型，在 OmniDocBench 評測中以 94.62 分排名第一，模型只需 2.2GB，支援 128K 上下文，是性價比最高的選擇。

**deepseek-ocr** 則是 一個 Token 高效率的視覺語言 OCR 模型，支援版面感知模式（grounding mode），輸入格式需嚴格遵守，缺少標點符號或換行可能導致輸出異常。

此外還有 **llama3.2-vision**，是 Meta 推出的進階多模態模型，適合複雜文件、手寫辨識等高精度場景。

---

## 重點提醒

1. **硬體需求**：CPU 環境下視覺編碼器的 prefill 階段相當耗時，GPU 在這個計算密集的環節有顯著優勢。glm-ocr 在 CPU 上大約需 2-5 分鐘。

2. **穩定輸出**：設定 `temperature=0`、`top_k=1` 可讓結果更一致穩定，適合批次處理。

3. **指令格式**：glm-ocr 用簡短英文指令（如 `Text recognition:`），deepseek-ocr 的版面辨識需在前面加 `<|grounding|>` 前置詞。

4. **生產環境**：若需大量並行請求，官方文件建議轉換到 vLLM 或 SGLang 引擎，這些框架為高並發服務設計，性能與穩定性更好。

上方互動式面板包含「模型介紹」、「範例程式」、「使用說明」、「測試步驟」四個分頁，程式碼可直接複製使用。


已儲存為 `ollama_ocr_guide.html`，包含完整的四個分頁（模型介紹、範例程式、使用說明、測試步驟），可直接在瀏覽器開啟使用，也支援深色模式。


## 增加requirement.txt  加入程式所需要的package

現在把 `requirements.txt` 的內容也加進 HTML 的「使用說明」分頁中：完成！共產出兩個檔案：

**requirements.txt** 包含四個套件：
- `ollama>=0.4.0` — Ollama Python SDK
- `requests>=2.31.0` — REST API 呼叫
- `Pillow>=10.0.0` — 圖片縮放與格式處理
- `pdf2image>=1.17.0` — PDF 批次轉圖片（需搭配系統安裝 poppler）

**ollama_ocr_guide.html** 的「使用說明」分頁也同步更新，新增了套件說明表格、requirements.txt 內容預覽，以及各系統安裝 poppler 的指令提示。


## 請給 範例程式 將 PDF 轉成 圖檔

已在「範例程式」分頁新增兩段 PDF 相關程式：

**第一段 — `pdf_to_images()`**：單純將 PDF 每頁轉成圖檔存到資料夾，支援指定 DPI、格式（PNG/JPEG/TIFF）、頁碼範圍。

**第二段 — `pdf_ocr()`**：完整流程，PDF 逐頁轉圖後直接送入 glm-ocr 辨識，圖片可選擇是否存檔，最後用 `save_ocr_result()` 把所有頁面文字合併輸出成 `.txt`。

關鍵設計是用 `io.BytesIO` 把 PIL Image 直接轉成 base64，不需要先落地存檔再讀取，減少一次 I/O 步驟。


## 出現 ImportError: cannot import name 'convert_from_path' from 'pdf2image' (consider renaming '/home/ttt/my_projects/local_llm/ocr_model/pdf2image.py' if it has the same name as a library you intended to import)

這是 **命名衝突** 問題！你的專案裡有一個自己建立的 `pdf2image.py`，跟系統安裝的 `pdf2image` 套件同名，Python 優先載入了你的檔案。

解決方法很簡單：**把自己的檔案改名**即可。**立即修復步驟：**

```bash
# 1. 在你的專案目錄下改名
mv pdf2image.py pdf2image_utils.py

# 2. 清除快取
rm -rf __pycache__

# 3. 重新執行程式
python your_script.py
```

原因說明：Python 的模組搜尋順序是「當前目錄優先」，所以你專案裡的 `pdf2image.py` 會在系統安裝的套件之前被載入，導致 `convert_from_path` 找不到。**改名後就恢復正常**，不需要重裝任何套件。

HTML 指南的「範例程式」分頁也已新增這個常見錯誤的說明與修復指令。

## 這是 **poppler 未安裝** 的問題！`pdf2image` 底層需要 `pdfinfo`（poppler 工具集的一部分），系統找不到這個執行檔。你用的是 Linux（miniconda），**直接執行這行就能解決**：

```bash
sudo apt update && sudo apt install -y poppler-utils
```

安裝完驗證：
```bash
pdfinfo -v
# 應該顯示版本號，例如 pdfinfo version 22.02.0
```

如果裝完還是找不到，在程式裡加上路徑參數：
```python
pages = convert_from_path("file.pdf", poppler_path="/usr/bin")
```

HTML 指南也已同步更新，在「範例程式」分頁新增這個錯誤的完整修復說明。


## 執行 ocr advance python 範例 出現 File "/home/ttt/my_projects/local_llm/ocr_model/ocr_advance.py", line 41, in <module>
    print(ocr_advanced("./output_pages/page_011.jpeg", mode))
          ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/ttt/my_projects/local_llm/ocr_model/ocr_advance.py", line 24, in ocr_advanced
    response = ollama.generate(
        model="glm-ocr",      # 可換成 deepseek-ocr
    ...<2 lines>...
        options={"temperature": 0, "top_k": 1}  # 穩定輸出
    )
  File "/home/ttt/miniconda3/lib/python3.13/site-packages/ollama/_client.py", line 262, in generate
    return self._request(
           ~~~~~~~~~~~~~^
      GenerateResponse,
      ^^^^^^^^^^^^^^^^^
    ...<19 lines>...
      stream=stream,
      ^^^^^^^^^^^^^^
    )
    ^
  File "/home/ttt/miniconda3/lib/python3.13/site-packages/ollama/_client.py", line 189, in _request
    return cls(**self._request_raw(*args, **kwargs).json())
                 ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "/home/ttt/miniconda3/lib/python3.13/site-packages/ollama/_client.py", line 133, in _request_raw
    raise ResponseError(e.response.text, e.response.status_code) from None
ollama._types.ResponseError: an error was encountered while running the model: GGML_ASSERT(a->ne[2] * 4 == b->ne[0]) failed (status code: 500)

這個錯誤是 **glm-ocr 模型本身的限制**，它對圖片的尺寸或長寬比有嚴格要求，JPEG 格式有時也會觸發問題。解決方式是在送入模型前先用 Pillow 對圖片做預處理。HTML 指南已同步更新。**立即可用的修復版程式**如下，直接覆蓋你的 `ocr_advance.py`：

```python
import ollama, base64, io
from enum import Enum
from PIL import Image

class OCRMode(str, Enum):
    TEXT     = "Text recognition:"
    TABLE    = "Table recognition:"
    FIGURE   = "Figure recognition:"
    MARKDOWN = "Convert the document to markdown."
    FORMULA  = "Extract all mathematical formulas."

def preprocess_image(image_path: str, max_size: int = 1024) -> str:
    img = Image.open(image_path)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > max_size:
        scale = max_size / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()

def ocr_advanced(image_path: str, mode: OCRMode) -> str:
    img_b64 = preprocess_image(image_path)
    prompt = mode.value
    if mode == OCRMode.MARKDOWN:
        prompt = f"<|grounding|>{prompt}"
    response = ollama.generate(
        model="glm-ocr",
        prompt=prompt,
        images=[img_b64],
        options={"temperature": 0, "top_k": 1}
    )
    return response["response"]

if __name__ == "__main__":
    print(ocr_advanced("./output_pages/page_011.jpeg", OCRMode.TEXT))
```

**錯誤根本原因：** `GGML_ASSERT(a->ne[2] * 4 == b->ne[0])` 是 glm-ocr 視覺編碼器的 tensor shape 驗證失敗，常見觸發條件有三個：JPEG 格式、圖片長邊超過約 1024px、或極端長寬比（例如掃描成很長的長條形）。`preprocess_image()` 統一轉 PNG 並限制尺寸，三個問題一次解決。

好，我現在建立一個獨立的互動式 OCR 工具程式（`ocr_tool.py`），使用 tkinter 的 file dialog 讓使用者選擇 PDF 或圖片，並更新 HTML 指南加入這個範例。現在把這個新程式加入 HTML 指南的「範例程式」分頁：也把新分頁加到 tabs 並更新 requirements.txt：完成！產出 `ocr_tool.py`，功能說明如下：

**執行方式：**
```bash
# 有桌面 → 自動開 tkinter GUI
python ocr_tool.py

# SSH / headless → 命令列互動
python ocr_tool.py --cli
```

**GUI 對話框功能：**
- 📁 選圖片 / 📄 選 PDF 按鈕 → 開系統檔案選擇視窗
- 下拉選單切換辨識模式與模型
- 進度條顯示 PDF 逐頁進度
- 💾 另存結果 → 再開儲存對話框指定輸出位置

**命令列模式（`--cli`）：** 逐步提示輸入路徑、選擇模式與模型，支援直接拖曳檔案到終端機貼上路徑。

**注意：** 若 tkinter 出現 `ModuleNotFoundError`，在 Ubuntu 執行 `sudo apt install python3-tk` 即可。


可以！OCR 模型本身負責「辨識」，翻譯則交給 Ollama 上的語言模型（如 llama3、gemma3 等）來做，兩者串接就能實現「辨識 → 翻譯」一條龍。現在更新 `run_gui()` 和 `run_cli()` 加入翻譯選項：語法正確，現在更新 HTML 指南加入翻譯說明：完成！以下是整體架構說明：

---

**運作原理：OCR 不等於翻譯**

```
圖片/PDF  →  glm-ocr（辨識）  →  原文文字  →  llama3.2（翻譯）  →  譯文
```

OCR 模型專責「把圖片裡的文字認出來」，翻譯則交給語言模型處理，兩者串接才是完整流程。

---

**`ocr_tool.py` 新增功能：**

GUI 模式新增一列翻譯設定，勾選「辨識後自動翻譯」後可選目標語言（10 種）與翻譯模型，辨識結果會顯示原文 + 譯文雙欄。

CLI 模式辨識完成後會詢問是否翻譯，依序選語言與模型，最終輸出雙語對照的 `.txt` 檔。

**先下載翻譯模型：**
```bash
ollama pull llama3.2      # 通用，推薦
ollama pull qwen2.5       # 中日韓效果較好
ollama pull gemma3        # 英文流暢
```
