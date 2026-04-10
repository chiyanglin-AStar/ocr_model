import ollama
import base64
from pathlib import Path

def ocr_image(image_path: str, prompt: str = "Text recognition:") -> str:
    """
    使用 glm-ocr 模型辨識圖片中的文字
    
    Args:
        image_path: 圖片路徑（支援 jpg, png, webp）
        prompt: 辨識指令（見下方指令說明）
    
    Returns:
        辨識出的文字內容
    """
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")
    
    response = ollama.generate(
        model="glm-ocr",
        prompt=prompt,
        images=[image_data]
    )
    return response["response"]

if __name__ == "__main__":
    result = ocr_image("./sign_p1.png", "Text recognition:")
    print(result)
