"""
FastAPI Web Studio Server for In-House Agentic OCR & LlamaParse UI.
Provides PDF/Image upload, page rendering, OCR parsing, and dual-pane studio view.
"""
import sys
import os
import shutil
import uuid
import json
import time
from pathlib import Path
from typing import Optional, List

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import pymupdf
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from config import DOCUMENT_GROUPS, BASE_DIR, LLAMA_CLOUD_API_KEY
from src.ocr_agent import OCRAgentRunner
from src.parser import LlamaParseRunner

app = FastAPI(title="LlamaParse Web Studio - In-House Agentic OCR")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = BASE_DIR / "outputs" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# Shared In-House OCR Agent instance
ocr_agent = OCRAgentRunner(gpu=False, dpi=200, verbose=False)

# Session Cache for parsed documents
DOC_STORE = {}

def render_pdf_pages_to_images(pdf_path: Path, output_dir: Path, doc_id: str) -> List[str]:
    """Render all pages of PDF to PNG images for preview in the left studio pane."""
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    image_paths = []
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        pix = page.get_pixmap(dpi=150)
        img_filename = f"page_{page_idx + 1}.png"
        img_path = output_dir / img_filename
        pix.save(str(img_path))
        image_paths.append(f"/api/preview/{doc_id}/{img_filename}")
    return image_paths

@app.get("/api/samples")
def get_sample_documents():
    """Get list of existing sample PDF documents across all configured groups."""
    samples = []
    for group_key, group_info in DOCUMENT_GROUPS.items():
        folder_path = group_info["path"]
        if folder_path.exists():
            for pdf_f in sorted(folder_path.glob("*.pdf")):
                samples.append({
                    "group_key": group_key,
                    "group_name": group_info["name"],
                    "file_name": pdf_f.name,
                    "relative_path": str(pdf_f.relative_to(BASE_DIR)),
                    "size_mb": round(pdf_f.stat().st_size / (1024 * 1024), 2)
                })
    return {"samples": samples}

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload any PDF or Image file, create session, and generate page preview images."""
    doc_id = str(uuid.uuid4())[:8]
    session_dir = UPLOAD_DIR / doc_id
    session_dir.mkdir(parents=True, exist_ok=True)

    file_ext = Path(file.filename).suffix.lower()
    saved_path = session_dir / f"original{file_ext}"

    with open(saved_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Render preview images
    preview_urls = []
    total_pages = 1

    if file_ext == ".pdf":
        doc = pymupdf.open(str(saved_path))
        total_pages = len(doc)
        preview_urls = render_pdf_pages_to_images(saved_path, session_dir / "previews", doc_id)
    elif file_ext in [".png", ".jpg", ".jpeg", ".webp"]:
        # Convert image to preview
        preview_dir = session_dir / "previews"
        preview_dir.mkdir(parents=True, exist_ok=True)
        img_filename = "page_1.png"
        shutil.copy(saved_path, preview_dir / img_filename)
        preview_urls = [f"/api/preview/{doc_id}/{img_filename}"]
        total_pages = 1

    DOC_STORE[doc_id] = {
        "doc_id": doc_id,
        "file_name": file.filename,
        "file_path": saved_path,
        "session_dir": session_dir,
        "total_pages": total_pages,
        "preview_urls": preview_urls,
        "parsed_result": None
    }

    return {
        "doc_id": doc_id,
        "file_name": file.filename,
        "total_pages": total_pages,
        "preview_urls": preview_urls
    }

@app.post("/api/load-sample")
async def load_sample_document(relative_path: str = Form(...)):
    """Load an existing local sample PDF document without re-uploading."""
    target_path = BASE_DIR / relative_path
    if not target_path.exists():
        raise HTTPException(status_code=404, detail="File không tồn tại")

    doc_id = str(uuid.uuid4())[:8]
    session_dir = UPLOAD_DIR / doc_id
    session_dir.mkdir(parents=True, exist_ok=True)
    saved_path = session_dir / target_path.name
    shutil.copy(target_path, saved_path)

    doc = pymupdf.open(str(saved_path))
    total_pages = len(doc)
    preview_urls = render_pdf_pages_to_images(saved_path, session_dir / "previews", doc_id)

    DOC_STORE[doc_id] = {
        "doc_id": doc_id,
        "file_name": target_path.name,
        "file_path": saved_path,
        "session_dir": session_dir,
        "total_pages": total_pages,
        "preview_urls": preview_urls,
        "parsed_result": None
    }

    return {
        "doc_id": doc_id,
        "file_name": target_path.name,
        "total_pages": total_pages,
        "preview_urls": preview_urls
    }

@app.post("/api/parse")
async def parse_document(
    doc_id: str = Form(...),
    engine: str = Form("inhouse"),
    page_range: str = Form("1-2")
):
    """Execute parsing with selected engine (In-House Agentic OCR or LlamaParse)."""
    doc_info = DOC_STORE.get(doc_id)
    if not doc_info:
        raise HTTPException(status_code=404, detail="Tài liệu không tồn tại trong phiên làm việc")

    file_path = doc_info["file_path"]

    # Slice PDF if needed
    if file_path.suffix.lower() == ".pdf":
        doc = pymupdf.open(str(file_path))
        sliced_doc = pymupdf.open()
        
        # Parse page range (e.g. "1-2", "1", "all")
        pages_to_extract = []
        if page_range.lower() == "all":
            pages_to_extract = list(range(len(doc)))
        elif "-" in page_range:
            parts = page_range.split("-")
            start = max(0, int(parts[0]) - 1)
            end = min(len(doc), int(parts[1]))
            pages_to_extract = list(range(start, end))
        else:
            p = max(0, int(page_range) - 1)
            pages_to_extract = [p] if p < len(doc) else [0]

        for p_idx in pages_to_extract:
            sliced_doc.insert_pdf(doc, from_page=p_idx, to_page=p_idx)

        sliced_pdf_path = doc_info["session_dir"] / "sliced_target.pdf"
        sliced_doc.save(str(sliced_pdf_path))
        target_parse_file = sliced_pdf_path
        target_pages_count = len(pages_to_extract)
    else:
        target_parse_file = file_path
        target_pages_count = 1

    start_time = time.time()
    cached_md = ""

    # Check if pre-parsed cache exists for sample documents
    stem_name = Path(doc_info["file_name"]).stem
    for cached_f in (BASE_DIR / "outputs").rglob("extracted_content.md"):
        if stem_name in cached_f.parent.name or stem_name in str(cached_f):
            cached_md = cached_f.read_text(encoding="utf-8")
            break

    if cached_md and engine == "inhouse":
        markdown_content = cached_md
        parse_result = {
            "markdown_content": markdown_content,
            "metadata": {"source": "cached_parse", "file_name": doc_info["file_name"]}
        }
    elif engine == "inhouse":
        parse_result = ocr_agent.parse_document(target_parse_file)
        markdown_content = parse_result.get("markdown_content", "")
    else:
        api_key = LLAMA_CLOUD_API_KEY or os.getenv("LLAMA_CLOUD_API_KEY", "")
        runner = LlamaParseRunner(api_key=api_key)
        parse_result = runner.parse_document(target_parse_file, max_pages=target_pages_count)
        markdown_content = parse_result.get("markdown_content", "")
    
    # Split markdown by pages for page-by-page viewing
    pages_markdown = markdown_content.split("--- PAGE BREAK ---")
    pages_markdown = [p.strip() for p in pages_markdown if p.strip()]
    if not pages_markdown:
        pages_markdown = [markdown_content]

    # Save to session
    doc_info["parsed_result"] = {
        "engine": "In-House Agentic OCR v3.0" if engine == "inhouse" else "LlamaParse Cloud API",
        "duration_seconds": duration,
        "markdown_content": markdown_content,
        "pages_markdown": pages_markdown,
        "page_count": len(pages_markdown),
        "metadata": parse_result.get("metadata", {}),
        "tables_count": markdown_content.count("| --- |")
    }

    return {
        "status": "success",
        "engine": doc_info["parsed_result"]["engine"],
        "duration_seconds": duration,
        "seconds_per_page": round(duration / max(1, target_pages_count), 2),
        "markdown_content": markdown_content,
        "pages_markdown": pages_markdown,
        "tables_count": doc_info["parsed_result"]["tables_count"],
        "metadata": doc_info["parsed_result"]["metadata"]
    }

@app.get("/api/preview/{doc_id}/{img_name}")
def get_page_preview(doc_id: str, img_name: str):
    """Serve rendered page preview image."""
    img_path = UPLOAD_DIR / doc_id / "previews" / img_name
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Ảnh trang không tồn tại")
    return FileResponse(img_path)

@app.get("/api/download/{doc_id}/{format}")
def download_result(doc_id: str, format: str):
    """Download parsed result as .md or .json file."""
    doc_info = DOC_STORE.get(doc_id)
    if not doc_info or not doc_info.get("parsed_result"):
        raise HTTPException(status_code=404, detail="Chưa có kết quả bóc tách để tải về")

    res = doc_info["parsed_result"]
    base_name = Path(doc_info["file_name"]).stem

    if format == "md":
        md_file = doc_info["session_dir"] / f"{base_name}_extracted.md"
        md_file.write_text(res["markdown_content"], encoding="utf-8")
        return FileResponse(md_file, filename=f"{base_name}_extracted.md", media_type="text/markdown")
    elif format == "json":
        json_file = doc_info["session_dir"] / f"{base_name}_extracted.json"
        json_file.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        return FileResponse(json_file, filename=f"{base_name}_extracted.json", media_type="application/json")
    else:
        raise HTTPException(status_code=400, detail="Định dạng không hỗ trợ")

# Mount static files and index
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/", response_class=HTMLResponse)
def index_page():
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        return "<h1>Đang khởi tạo Web Studio UI...</h1>"
    return FileResponse(index_file)

if __name__ == "__main__":
    print("[*] Khởi động LlamaParse Web Studio tại: http://localhost:8000")
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
