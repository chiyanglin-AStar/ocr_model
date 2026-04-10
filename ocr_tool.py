"""
ocr_tool.py — 互動式 Ollama OCR 工具
支援：
  - tkinter 檔案選擇對話框（圖片 / PDF）
  - 命令列文字路徑輸入（無 GUI 環境備用）
  - glm-ocr 多模式辨識（文字 / 表格 / Markdown / 公式）
  - PDF 逐頁轉圖後 OCR
  - 結果輸出至終端機及 .txt 檔案

需求套件：pip install -r requirements.txt
系統需求：poppler（pdf2image 依賴）
"""

import sys
import io
import base64
import argparse
from enum import Enum
from pathlib import Path

import ollama
from PIL import Image

# ── PDF 轉圖支援（可選）──────────────────────────────────────
try:
    from pdf2image import convert_from_path
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# ── tkinter GUI 支援（可選，headless 環境會 fallback）────────
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    GUI_SUPPORT = True
except ImportError:
    GUI_SUPPORT = False


# ════════════════════════════════════════════════════════════
# OCR 模式定義
# ════════════════════════════════════════════════════════════
class OCRMode(str, Enum):
    TEXT     = "Text recognition:"
    TABLE    = "Table recognition:"
    FIGURE   = "Figure recognition:"
    MARKDOWN = "Convert the document to markdown."
    FORMULA  = "Extract all mathematical formulas."

MODE_LABELS = {
    "純文字":   OCRMode.TEXT,
    "表格辨識": OCRMode.TABLE,
    "圖表解析": OCRMode.FIGURE,
    "Markdown": OCRMode.MARKDOWN,
    "公式提取": OCRMode.FORMULA,
}


# ════════════════════════════════════════════════════════════
# 圖片預處理（避免 glm-ocr GGML_ASSERT 錯誤）
# ════════════════════════════════════════════════════════════
def preprocess_image(source, max_size: int = 1024) -> str:
    """
    將圖片（路徑字串 或 PIL.Image）預處理後轉為 base64 PNG

    - 自動轉換 RGBA/P → RGB
    - 等比例縮放至長邊 max_size 以內
    - 統一輸出 PNG（glm-ocr 最穩定格式）
    """
    img = Image.open(source) if isinstance(source, (str, Path)) else source
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > max_size:
        scale = max_size / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


# ════════════════════════════════════════════════════════════
# 核心 OCR 函式
# ════════════════════════════════════════════════════════════
def ocr_image(image_source, mode: OCRMode, model: str = "glm-ocr") -> str:
    """單張圖片 OCR"""
    img_b64 = preprocess_image(image_source)
    prompt = mode.value
    if mode == OCRMode.MARKDOWN:
        prompt = f"<|grounding|>{prompt}"
    resp = ollama.generate(
        model=model,
        prompt=prompt,
        images=[img_b64],
        options={"temperature": 0, "top_k": 1},
    )
    return resp["response"]


def ocr_pdf(pdf_path: str, mode: OCRMode, dpi: int = 200,
            model: str = "glm-ocr", progress_cb=None) -> dict:
    """
    PDF 逐頁 OCR

    Args:
        pdf_path    : PDF 路徑
        mode        : OCR 模式
        dpi         : 轉圖解析度
        model       : Ollama 模型名稱
        progress_cb : 進度回呼 fn(current, total, page_text)，可選

    Returns:
        { "page_1": "辨識文字...", ... }
    """
    if not PDF_SUPPORT:
        raise RuntimeError("pdf2image 未安裝，請執行：pip install pdf2image")
    pages = convert_from_path(pdf_path, dpi=dpi)
    results = {}
    for i, page in enumerate(pages, 1):
        text = ocr_image(page, mode, model)
        results[f"page_{i}"] = text
        if progress_cb:
            progress_cb(i, len(pages), text)
    return results


def save_result(results: dict, output_path: str):
    """將辨識結果寫入 .txt"""
    with open(output_path, "w", encoding="utf-8") as f:
        for page, text in results.items():
            f.write(f"===== {page} =====\n{text.strip()}\n\n")
    print(f"\n結果已儲存：{output_path}")


# ════════════════════════════════════════════════════════════
# 翻譯模組（OCR 結果 → 指定語言）
# ════════════════════════════════════════════════════════════

LANGUAGES = {
    "繁體中文": "Traditional Chinese",
    "簡體中文": "Simplified Chinese",
    "英文":     "English",
    "日文":     "Japanese",
    "韓文":     "Korean",
    "法文":     "French",
    "德文":     "German",
    "西班牙文": "Spanish",
    "越南文":   "Vietnamese",
    "泰文":     "Thai",
}

TRANSLATE_MODELS = ["gemma3:270m","gemma3:4b","llama3.2", "qwen2.5", "mistral"]


def translate_text(text: str, target_lang: str,
                   model: str = "llama3.2") -> str:
    """
    使用 Ollama 語言模型翻譯文字

    Args:
        text        : 要翻譯的原文（OCR 辨識結果）
        target_lang : 目標語言英文名稱，例如 "Traditional Chinese"
        model       : Ollama 語言模型，預設 llama3.2

    Returns:
        翻譯後的文字
    """
    prompt = (
        f"Translate the following text into {target_lang}.\n"
        f"Output ONLY the translated text, no explanations or extra words.\n\n"
        f"{text}"
    )
    resp = ollama.generate(
        model=model,
        prompt=prompt,
        options={"temperature": 0.2},
    )
    return resp["response"].strip()


def ocr_and_translate(image_source, ocr_mode: OCRMode,
                      target_lang: str,
                      ocr_model: str = "glm-ocr",
                      translate_model: str = "llama3.2") -> dict:
    """
    OCR 辨識後直接翻譯，一次完成

    Returns:
        { "original": "辨識原文", "translated": "翻譯結果", "language": "目標語言" }
    """
    print(f"[1/2] OCR 辨識中（{ocr_model}）...")
    original = ocr_image(image_source, ocr_mode, ocr_model)

    print(f"[2/2] 翻譯成 {target_lang}（{translate_model}）...")
    translated = translate_text(original, target_lang, translate_model)

    return {
        "original":   original,
        "translated": translated,
        "language":   target_lang,
    }


def ocr_pdf_and_translate(pdf_path: str, ocr_mode: OCRMode,
                           target_lang: str, dpi: int = 200,
                           ocr_model: str = "glm-ocr",
                           translate_model: str = "llama3.2",
                           progress_cb=None) -> dict:
    """PDF 逐頁 OCR + 翻譯"""
    if not PDF_SUPPORT:
        raise RuntimeError("pdf2image 未安裝，請執行：pip install pdf2image")

    pages = convert_from_path(pdf_path, dpi=dpi)
    results = {}

    for i, page in enumerate(pages, 1):
        print(f"  [{i}/{len(pages)}] OCR 辨識第 {i} 頁...")
        original = ocr_image(page, ocr_mode, ocr_model)

        print(f"  [{i}/{len(pages)}] 翻譯第 {i} 頁 → {target_lang}...")
        translated = translate_text(original, target_lang, translate_model)

        results[f"page_{i}"] = {
            "original": original,
            "translated": translated,
        }
        if progress_cb:
            progress_cb(i, len(pages), original, translated)

    return results


def save_bilingual_result(results: dict, output_path: str,
                           target_lang: str):
    """儲存雙語對照結果（原文 + 譯文）"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"目標語言：{target_lang}\n")
        f.write("=" * 50 + "\n\n")
        for page, data in results.items():
            f.write(f"===== {page} — 原文 =====\n")
            f.write(data["original"].strip() + "\n\n")
            f.write(f"===== {page} — 譯文（{target_lang}）=====\n")
            f.write(data["translated"].strip() + "\n\n")
    print(f"雙語結果已儲存：{output_path}")



# ════════════════════════════════════════════════════════════
# GUI 模式（tkinter）
# ════════════════════════════════════════════════════════════
def run_gui():
    root = tk.Tk()
    root.title("Ollama OCR 工具")
    root.geometry("700x660")
    root.resizable(True, True)

    # ── 變數 ──
    file_path_var    = tk.StringVar()
    mode_var         = tk.StringVar(value="純文字")
    model_var        = tk.StringVar(value="glm-ocr")
    translate_var    = tk.BooleanVar(value=False)
    lang_var         = tk.StringVar(value="繁體中文")
    trans_model_var  = tk.StringVar(value="llama3.2")
    status_var       = tk.StringVar(value="請選擇檔案後點擊「開始辨識」")

    # ── 頂部：檔案選擇 ──
    top = tk.Frame(root, pady=10, padx=12)
    top.pack(fill="x")

    tk.Label(top, text="輸入檔案", width=8, anchor="w").pack(side="left")
    tk.Entry(top, textvariable=file_path_var, width=46).pack(side="left", padx=4)

    def browse_image():
        path = filedialog.askopenfilename(
            title="選擇圖片",
            filetypes=[("圖片檔案", "*.png *.jpg *.jpeg *.webp *.tiff *.bmp"),
                       ("所有檔案", "*.*")]
        )
        if path:
            file_path_var.set(path)
            status_var.set(f"已選擇圖片：{Path(path).name}")

    def browse_pdf():
        path = filedialog.askopenfilename(
            title="選擇 PDF",
            filetypes=[("PDF 檔案", "*.pdf"), ("所有檔案", "*.*")]
        )
        if path:
            file_path_var.set(path)
            status_var.set(f"已選擇 PDF：{Path(path).name}")

    tk.Button(top, text="📁 選圖片", command=browse_image, width=9).pack(side="left", padx=2)
    tk.Button(top, text="📄 選 PDF", command=browse_pdf,   width=9).pack(side="left", padx=2)

    # ── 設定列 ──
    cfg = tk.Frame(root, padx=12, pady=4)
    cfg.pack(fill="x")

    tk.Label(cfg, text="辨識模式", width=8, anchor="w").pack(side="left")
    mode_cb = ttk.Combobox(cfg, textvariable=mode_var,
                           values=list(MODE_LABELS.keys()),
                           state="readonly", width=14)
    mode_cb.pack(side="left", padx=4)

    tk.Label(cfg, text="  模型", anchor="w").pack(side="left")
    model_cb = ttk.Combobox(cfg, textvariable=model_var,
                             values=["glm-ocr", "deepseek-ocr", "llama3.2-vision"],
                             state="readonly", width=18)
    model_cb.pack(side="left", padx=4)

    # ── 翻譯設定列 ──
    trans_frame = tk.Frame(root, padx=12, pady=4)
    trans_frame.pack(fill="x")

    tk.Checkbutton(trans_frame, text="辨識後自動翻譯",
                   variable=translate_var).pack(side="left")

    tk.Label(trans_frame, text="  目標語言", anchor="w").pack(side="left")
    lang_cb = ttk.Combobox(trans_frame, textvariable=lang_var,
                            values=list(LANGUAGES.keys()),
                            state="readonly", width=10)
    lang_cb.pack(side="left", padx=4)

    tk.Label(trans_frame, text="  翻譯模型", anchor="w").pack(side="left")
    trans_model_cb = ttk.Combobox(trans_frame, textvariable=trans_model_var,
                                   values=TRANSLATE_MODELS,
                                   state="readonly", width=12)
    trans_model_cb.pack(side="left", padx=4)

    # ── 進度條 ──
    prog_var = tk.IntVar(value=0)
    prog_bar = ttk.Progressbar(root, variable=prog_var, maximum=100)
    prog_bar.pack(fill="x", padx=12, pady=4)

    # ── 結果文字區 ──
    result_frame = tk.Frame(root, padx=12)
    result_frame.pack(fill="both", expand=True)
    scrollbar = tk.Scrollbar(result_frame)
    scrollbar.pack(side="right", fill="y")
    result_text = tk.Text(result_frame, wrap="word", font=("Courier New", 11),
                          yscrollcommand=scrollbar.set)
    result_text.pack(fill="both", expand=True)
    scrollbar.config(command=result_text.yview)

    # ── 狀態列 ──
    tk.Label(root, textvariable=status_var, anchor="w",
             fg="#555", font=("Arial", 10)).pack(fill="x", padx=12, pady=2)

    # ── 按鈕列 ──
    btn_frame = tk.Frame(root, pady=8)
    btn_frame.pack()

    def run_ocr():
        path = file_path_var.get().strip()
        if not path:
            messagebox.showwarning("提示", "請先選擇圖片或 PDF 檔案")
            return

        mode = MODE_LABELS[mode_var.get()]
        model = model_var.get()
        result_text.delete("1.0", "end")
        prog_var.set(0)

        ext = Path(path).suffix.lower()

        if ext == ".pdf":
            if not PDF_SUPPORT:
                messagebox.showerror("錯誤", "請安裝 pdf2image：\npip install pdf2image")
                return
            status_var.set("PDF 辨識中，請稍候...")
            root.update()
            total_pages = [0]

            do_translate = translate_var.get()
            tgt = LANGUAGES[lang_var.get()] if do_translate else None

            def on_progress(cur, total, text):
                total_pages[0] = total
                pct = int(cur / total * (50 if do_translate else 100))
                prog_var.set(pct)
                result_text.insert("end", f"\n===== 第 {cur} 頁（原文）=====\n{text}\n")
                result_text.see("end")
                status_var.set(f"OCR {cur}/{total} 頁...")
                root.update()

            try:
                if do_translate:
                    bilingual = {}
                    def on_prog_trans(cur, total, orig, trans):
                        pct = int(cur / total * 100)
                        prog_var.set(pct)
                        result_text.insert("end",
                            f"\n===== 第 {cur} 頁原文 =====\n{orig}\n"
                            f"===== 第 {cur} 頁譯文（{lang_var.get()}）=====\n{trans}\n")
                        result_text.see("end")
                        status_var.set(f"OCR+翻譯 {cur}/{total} 頁...")
                        root.update()
                    results = ocr_pdf_and_translate(
                        path, mode, tgt,
                        ocr_model=model, translate_model=trans_model_var.get(),
                        progress_cb=on_prog_trans)
                    prog_var.set(100)
                    out_path = str(Path(path).with_suffix("")) + "_ocr.txt"
                    save_bilingual_result(results, out_path, lang_var.get())
                else:
                    results = ocr_pdf(path, mode, model=model, progress_cb=on_progress)
                    prog_var.set(100)
                    out_path = str(Path(path).with_suffix("")) + "_ocr.txt"
                    save_result(results, out_path)

                status_var.set(f"✅ PDF 完成，共 {len(results)} 頁")
                messagebox.showinfo("完成", f"完成！\n結果已儲存至：\n{out_path}")
            except Exception as e:
                messagebox.showerror("錯誤", str(e))
                status_var.set("❌ 發生錯誤")

        else:
            status_var.set("圖片辨識中，請稍候...")
            root.update()
            try:
                text = ocr_image(path, mode, model)
                result_text.insert("end", "===== 原文 =====\n" + text)
                prog_var.set(50 if translate_var.get() else 100)

                if translate_var.get():
                    tgt = LANGUAGES[lang_var.get()]
                    status_var.set(f"翻譯成 {lang_var.get()}...")
                    root.update()
                    translated = translate_text(text, tgt, trans_model_var.get())
                    result_text.insert("end", f"\n\n===== 譯文（{lang_var.get()}）=====\n" + translated)
                    prog_var.set(100)
                    results_data = {"page_1": {"original": text, "translated": translated}}
                    out_path = str(Path(path).with_suffix("")) + "_ocr.txt"
                    save_bilingual_result(results_data, out_path, lang_var.get())
                else:
                    out_path = str(Path(path).with_suffix("")) + "_ocr.txt"
                    save_result({"page_1": text}, out_path)

                status_var.set("✅ 辨識完成")
                messagebox.showinfo("完成", f"完成！\n結果已儲存至：\n{out_path}")
            except Exception as e:
                messagebox.showerror("錯誤", str(e))
                status_var.set("❌ 發生錯誤")

    def clear_result():
        result_text.delete("1.0", "end")
        prog_var.set(0)
        status_var.set("已清除")

    def save_manual():
        content = result_text.get("1.0", "end").strip()
        if not content:
            messagebox.showwarning("提示", "結果區為空，無法儲存")
            return
        out = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文字檔", "*.txt"), ("所有檔案", "*.*")],
            title="儲存辨識結果"
        )
        if out:
            with open(out, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("完成", f"已儲存：{out}")

    tk.Button(btn_frame, text="▶ 開始辨識", command=run_ocr,
              width=12, bg="#185FA5", fg="white", font=("Arial", 11, "bold")).pack(side="left", padx=6)
    tk.Button(btn_frame, text="💾 另存結果", command=save_manual, width=10).pack(side="left", padx=4)
    tk.Button(btn_frame, text="🗑 清除",     command=clear_result, width=8).pack(side="left", padx=4)

    root.mainloop()


# ════════════════════════════════════════════════════════════
# 命令列模式（無 GUI 環境備用）
# ════════════════════════════════════════════════════════════
def run_cli():
    print("=" * 50)
    print("  Ollama OCR 工具（命令列模式）")
    print("=" * 50)

    # 輸入路徑
    while True:
        path = input("\n請輸入圖片或 PDF 路徑（直接拖曳或貼上）：\n> ").strip().strip("'\"")
        if Path(path).exists():
            break
        print(f"  ❌ 找不到檔案：{path}，請重新輸入")

    # 選擇模式
    print("\n辨識模式：")
    mode_list = list(MODE_LABELS.items())
    for i, (label, _) in enumerate(mode_list, 1):
        print(f"  {i}. {label}")
    while True:
        choice = input("請選擇模式編號（預設 1）：").strip() or "1"
        if choice.isdigit() and 1 <= int(choice) <= len(mode_list):
            mode_name, mode = mode_list[int(choice) - 1]
            break
        print("  請輸入有效編號")

    # 選擇模型
    models = ["glm-ocr", "deepseek-ocr", "llama3.2-vision"]
    print("\n模型選擇：")
    for i, m in enumerate(models, 1):
        print(f"  {i}. {m}")
    while True:
        mc = input("請選擇模型編號（預設 1）：").strip() or "1"
        if mc.isdigit() and 1 <= int(mc) <= len(models):
            model = models[int(mc) - 1]
            break
        print("  請輸入有效編號")

    print(f"\n✅ 設定：{Path(path).name} ｜ {mode_name} ｜ {model}")
    print("開始辨識中...\n")

    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        if not PDF_SUPPORT:
            print("❌ 未安裝 pdf2image，請執行：pip install pdf2image")
            sys.exit(1)

        results = {}
        def on_progress(cur, total, text):
            print(f"  [{cur}/{total}] 第 {cur} 頁完成")
            results[f"page_{cur}"] = text

        ocr_pdf(path, mode, model=model, progress_cb=on_progress)

    else:
        text = ocr_image(path, mode, model)
        results = {"page_1": text}
        print("\n===== 辨識結果 =====")
        print(text)

    # 是否翻譯
    do_translate = input("\n是否翻譯辨識結果？(y/N)：").strip().lower() == "y"

    if do_translate:
        print("\n目標語言：")
        lang_list = list(LANGUAGES.items())
        for i, (label, _) in enumerate(lang_list, 1):
            print(f"  {i}. {label}")
        while True:
            lc = input("請選擇語言編號（預設 1）：").strip() or "1"
            if lc.isdigit() and 1 <= int(lc) <= len(lang_list):
                lang_label, lang_en = lang_list[int(lc) - 1]
                break
            print("  請輸入有效編號")

        print("\n翻譯模型：")
        for i, m in enumerate(TRANSLATE_MODELS, 1):
            print(f"  {i}. {m}")
        while True:
            tmc = input("請選擇翻譯模型編號（預設 1）：").strip() or "1"
            if tmc.isdigit() and 1 <= int(tmc) <= len(TRANSLATE_MODELS):
                trans_model = TRANSLATE_MODELS[int(tmc) - 1]
                break
            print("  請輸入有效編號")

        print(f"\n翻譯成 {lang_label}（{trans_model}）中...")
        bilingual = {}
        for page, orig_text in results.items():
            if isinstance(orig_text, dict):
                orig_text = orig_text.get("original", orig_text)
            print(f"  翻譯 {page}...")
            trans = translate_text(orig_text, lang_en, trans_model)
            bilingual[page] = {"original": orig_text, "translated": trans}
            print(f"\n  --- {page} 譯文 ---\n  {trans[:120]}...\n")

        out_path = str(Path(path).with_suffix("")) + "_ocr.txt"
        save_bilingual_result(bilingual, out_path, lang_label)
    else:
        # 儲存
        out_path = str(Path(path).with_suffix("")) + "_ocr.txt"
        save_result(results, out_path)


# ════════════════════════════════════════════════════════════
# 程式進入點
# ════════════════════════════════════════════════════════════
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ollama OCR 工具")
    parser.add_argument("--cli", action="store_true", help="強制使用命令列模式（不開 GUI）")
    args = parser.parse_args()

    if args.cli or not GUI_SUPPORT:
        run_cli()
    else:
        run_gui()
