import os
import yaml
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from PyPDF2 import PdfReader
from docx import Document as DocxDocument
from pptx import Presentation
# OCR dependencies
try:
    from PIL import Image
    import pytesseract
    
    OCR_AVAILABLE = True
    print("[extract_text] OCR dependencies loaded.")
except ImportError:
    OCR_AVAILABLE = False
    print("[extract_text] OCR dependencies NOT available.")

def compute_file_hash(file_path: str) -> str:
    """Compute SHA256 hash of a file for caching."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


# Simple cache directory
CACHE_DIR = os.path.join(os.path.dirname(__file__), "../../cache/text_extraction")
os.makedirs(CACHE_DIR, exist_ok=True)

# Load extraction config from settings.yaml
def get_extraction_config():
    config_path = os.path.join(os.path.dirname(__file__), "../../ragtest/settings.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    extraction = config.get("extraction", {})
    dpi = extraction.get("dpi", 500)
    parallelism = extraction.get("parallelism", 4)
    return dpi, parallelism

def extract_text_from_pdf(file_path: str, dpi: int = None, parallelism: int = None) -> str:
    if dpi is None or parallelism is None:
        dpi, parallelism = get_extraction_config()
    print(f"[extract_text_from_pdf] Start: {file_path}")
    page_texts = []
    with open(file_path, "rb") as f:
        reader = PdfReader(f)
        def extract_page_text(page):
            try:
                return page.extract_text() or ""
            except Exception as e:
                print(f"[extract_text_from_pdf] PyPDF2 failed for a page: {e}")
                return ""
        with ThreadPoolExecutor(max_workers=parallelism) as executor:
            futures = [executor.submit(extract_page_text, page) for page in reader.pages]
            results = [future.result() for future in futures]
            for i, page_text in enumerate(results):
                if page_text.strip():
                    print(f"[extract_text_from_pdf] Extracted text from page {i}")
                else:
                    print(f"[extract_text_from_pdf] No text from page {i}, will use OCR if available")
                page_texts.append(page_text)
    # If any page is empty and OCR is available, run OCR for those pages
    if OCR_AVAILABLE:
        try:
            from pdf2image import convert_from_path
            images = convert_from_path(file_path, dpi=dpi)
            def ocr_image(img):
                return pytesseract.image_to_string(img)
            with ThreadPoolExecutor(max_workers=parallelism) as executor:
                ocr_futures = {}
                for idx, (img, page_text) in enumerate(zip(images, page_texts)):
                    if not page_text.strip():
                        ocr_futures[idx] = executor.submit(ocr_image, img)
                for idx, future in ocr_futures.items():
                    ocr_result = future.result()
                    print(f"[extract_text_from_pdf] OCR fallback used for page {idx}")
                    page_texts[idx] = ocr_result
        except Exception as e:
            print(f"[extract_text_from_pdf] OCR fallback failed for PDF {file_path}: {e}")
    print(f"[extract_text_from_pdf] Done: {file_path}")
    return "\n".join(page_texts)

def extract_text_from_image(file_path: str, dpi: int = None) -> Optional[str]:
    if dpi is None:
        dpi, _ = get_extraction_config()
    print(f"[extract_text_from_image] Start: {file_path}")
    if not OCR_AVAILABLE:
        print("[extract_text_from_image] OCR dependencies not installed.")
        return None
    try:
        img = Image.open(file_path)
        # Optionally convert DPI
        if hasattr(img, 'info') and 'dpi' in img.info:
            img.info['dpi'] = (dpi, dpi)
        text = pytesseract.image_to_string(img)
        print(f"[extract_text_from_image] OCR complete: {file_path}")
        return text
    except Exception as e:
        print(f"[extract_text_from_image] Error extracting text from image {file_path}: {e}")
        return None

def extract_text_from_docx(file_path: str) -> str:
    print(f"[extract_text_from_docx] Start: {file_path}")
    doc = DocxDocument(file_path)
    text = "\n".join([p.text for p in doc.paragraphs])
    print(f"[extract_text_from_docx] Done: {file_path}")
    return text

def extract_text_from_pptx(file_path: str) -> str:
    print(f"[extract_text_from_pptx] Start: {file_path}")
    prs = Presentation(file_path)
    text_runs = []
    for slide_idx, slide in enumerate(prs.slides):
        print(f"[extract_text_from_pptx] Slide {slide_idx}")
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text_runs.append(shape.text)
    print(f"[extract_text_from_pptx] Done: {file_path}")
    return "\n".join(text_runs)

def extract_text_from_txt(file_path: str) -> str:
    print(f"[extract_text_from_txt] Start: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()
    print(f"[extract_text_from_txt] Done: {file_path}")
    return text

def extract_text(file_path: str, dpi: int = None) -> Optional[str]:
    if dpi is None:
        dpi, parallelism = get_extraction_config()
    print(f"[extract_text] Start: {file_path}")
    file_hash = compute_file_hash(file_path)
    cache_path = os.path.join(CACHE_DIR, f"{file_hash}.txt")
    if os.path.exists(cache_path):
        print(f"[extract_text] Using cached result for {file_path}")
        with open(cache_path, "r", encoding="utf-8") as f:
            return f.read()
    print(f"[extract_text] Start: {file_path}")
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".pdf":
            print("here again")
            result = extract_text_from_pdf(file_path, dpi=dpi, parallelism=parallelism)
        elif ext == ".docx":
            result = extract_text_from_docx(file_path)
        elif ext == ".pptx":
            result = extract_text_from_pptx(file_path)
        elif ext in [".txt", ".md"]:
            result = extract_text_from_txt(file_path)
        elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
            result = extract_text_from_image(file_path, dpi=dpi)
        else:
            print(f"[extract_text] Unsupported file extension: {ext}")
            return None
        print(f"[extract_text] Extraction complete for {file_path}")
        # Cache result
        with open(cache_path, "w", encoding="utf-8") as f:
            f.write(result)
        return result
    except Exception as e:
        print(f"[extract_text] Error extracting text from {file_path}: {e}")
        return None
