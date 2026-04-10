from pdf2image import convert_from_path
from pathlib import Path
from PIL import Image

def pdf_to_images(
    pdf_path: str,
    output_dir: str = "./pdf_pages",
    dpi: int = 200,
    fmt: str = "PNG",
    page_range: tuple = None
) -> list:
    """
    將 PDF 每一頁轉換成圖片並儲存到資料夾

    Args:
        pdf_path   : PDF 檔案路徑
        output_dir : 輸出圖片的資料夾（不存在會自動建立）
        dpi        : 解析度，越高越清晰（建議 150~300），預設 200
        fmt        : 圖片格式，支援 PNG / JPEG / TIFF
        page_range : 只轉特定頁，例如 (1, 3) 代表第 1~3 頁；None = 全部

    Returns:
        儲存好的圖片路徑列表
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 轉換 PDF → PIL Image 列表
    kwargs = {"dpi": dpi, "fmt": fmt}
    if page_range:
        kwargs["first_page"], kwargs["last_page"] = page_range

    pages = convert_from_path(pdf_path, **kwargs)

    saved = []
    for i, page in enumerate(pages, start=1):
        page_num = (page_range[0] + i - 1) if page_range else i
        filename = out / f"page_{page_num:03d}.{fmt.lower()}"
        page.save(filename, fmt)
        print(f"  已儲存: {filename}")
        saved.append(str(filename))

    print(f"\n完成！共 {len(saved)} 頁 → {output_dir}")
    return saved


if __name__ == "__main__":
    # 基本用法：整份 PDF 轉 PNG
    images = pdf_to_images("./pdf/pdf_src1.pdf")

    # 只轉第 2~5 頁，高解析度 JPEG
    images = pdf_to_images(
        pdf_path="./pdf/pdf_src1.pdf",
        output_dir="./output_pages",
        dpi=300,
        fmt="JPEG",
        page_range=(10, 15)
    )
