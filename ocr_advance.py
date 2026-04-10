import ollama, base64, json
from enum import Enum

class OCRMode(str, Enum):
    TEXT      = "Text recognition:"           # 純文字提取
    TABLE     = "Table recognition:"          # 表格辨識
    FIGURE    = "Figure recognition:"         # 圖表辨識
    MARKDOWN  = "Convert the document to markdown."  # Markdown 輸出
    FORMULA   = "Extract all mathematical formulas." # 公式提取

def ocr_advanced(image_path: str, mode: OCRMode) -> str:
    """
    進階 OCR：依據模式選擇不同辨識策略
    """
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    # deepseek-ocr 的 grounding 模式前置詞
    grounding_modes = [OCRMode.MARKDOWN]
    prompt = mode.value
    if mode in grounding_modes:
        prompt = f"<|grounding|>{prompt}"

    response = ollama.generate(
        model="glm-ocr",      # 可換成 deepseek-ocr
        prompt=prompt,
        images=[img_b64],
        options={"temperature": 0, "top_k": 1}  # 穩定輸出
    )
    return response["response"]

# 使用範例
if __name__ == "__main__":
    modes = {
        "純文字": OCRMode.TEXT,
        "表格":   OCRMode.TABLE,
        "Markdown": OCRMode.MARKDOWN,
    }
    for name, mode in modes.items():
        print(f"\n=== {name} 模式 ===")
        print(ocr_advanced("./output_pages/page_011.jpeg", mode))
