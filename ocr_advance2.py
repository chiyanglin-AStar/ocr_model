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
