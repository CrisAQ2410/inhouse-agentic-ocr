"""
LlamaParse API Client and Parsing Pipeline Wrapper.
Handles API invocation, output persistence, and parsing mode management.
"""
import os
import time
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from pypdf import PdfReader

try:
    from llama_parse import LlamaParse
    HAS_LLAMA_PARSE = True
except ImportError:
    HAS_LLAMA_PARSE = False

class LlamaParseRunner:
    """Wrapper around LlamaParse API with robust error handling and artifact saving."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        result_type: str = "markdown",
        language: str = "vi",
        parse_mode: str = "balanced", # options: 'cost_effective', 'balanced', 'premium'
        verbose: bool = True
    ):
        self.api_key = api_key or os.getenv("LLAMA_CLOUD_API_KEY", "")
        self.result_type = result_type
        self.language = language
        self.parse_mode = parse_mode
        self.verbose = verbose
        
    def is_api_key_configured(self) -> bool:
        return bool(self.api_key and not self.api_key.startswith("llx-your-api-key"))

    def parse_document(
        self,
        pdf_path: Path,
        custom_instructions: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Parse a PDF file via LlamaParse API.
        If API key is missing or invalid, provides clear instruction or fallback baseline extraction.
        """
        start_time = time.time()
        
        if not self.is_api_key_configured():
            if self.verbose:
                print(f"[!] Warning: LLAMA_CLOUD_API_KEY is not configured or using default placeholder.")
                print(f"[*] Falling back to local PyPDF extraction for dry-run baseline verification.")
            return self._fallback_local_parse(pdf_path, start_time)

        if not HAS_LLAMA_PARSE:
            raise ImportError("llama-parse package is not installed. Please run: pip install llama-parse")

        # Instruction customized for Vietnamese documents & financial tables
        instructions = custom_instructions or (
            "Trích xuất toàn bộ văn bản và giữ nguyên cấu trúc phân cấp (Tiêu đề Điều/Khoản, Mục, Danh sách). "
            "Bảo toàn chính xác định dạng bảng biểu Markdown, giữ nguyên số liệu tài chính và tên cột. "
            "Không bỏ sót số ký hiệu văn bản, ngày tháng năm, và các chú thích."
        )

        try:
            # Initialize LlamaParse client
            parser = LlamaParse(
                api_key=self.api_key,
                result_type=self.result_type,
                language=self.language,
                parsing_instruction=instructions,
                verbose=self.verbose
            )
            
            if self.verbose:
                print(f"[*] Sending '{pdf_path.name}' to LlamaParse API...")

            documents = parser.load_data(str(pdf_path))
            duration = round(time.time() - start_time, 2)
            
            # Combine all page documents into single markdown
            full_markdown = "\n\n--- PAGE BREAK ---\n\n".join([doc.text for doc in documents])
            
            pages_data = [
                {
                    "page_index": i + 1,
                    "text": doc.text,
                    "metadata": getattr(doc, "metadata", {})
                }
                for i, doc in enumerate(documents)
            ]
            
            return {
                "status": "success",
                "engine": "LlamaParse API",
                "file_path": str(pdf_path),
                "file_name": pdf_path.name,
                "parsed_pages": len(documents),
                "duration_seconds": duration,
                "seconds_per_page": round(duration / max(1, len(documents)), 2),
                "markdown_content": full_markdown,
                "pages_data": pages_data,
                "raw_doc_count": len(documents)
            }
            
        except Exception as e:
            duration = round(time.time() - start_time, 2)
            return {
                "status": "error",
                "engine": "LlamaParse API",
                "file_path": str(pdf_path),
                "file_name": pdf_path.name,
                "error_message": str(e),
                "duration_seconds": duration,
                "markdown_content": "",
                "pages_data": []
            }

    def _fallback_local_parse(self, pdf_path: Path, start_time: float) -> Dict[str, Any]:
        """Local fallback using PyPDF text extraction when API key is not yet provided."""
        reader = PdfReader(str(pdf_path))
        pages_data = []
        full_texts = []
        
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            pages_data.append({
                "page_index": i + 1,
                "text": text,
                "metadata": {"source": "local_pypdf_fallback"}
            })
            full_texts.append(f"## Page {i + 1}\n\n{text}")
            
        duration = round(time.time() - start_time, 2)
        full_markdown = "\n\n--- PAGE BREAK ---\n\n".join(full_texts)
        
        return {
            "status": "fallback_local",
            "engine": "Local PyPDF (Fallback - API Key Needed for LlamaParse)",
            "file_path": str(pdf_path),
            "file_name": pdf_path.name,
            "parsed_pages": len(reader.pages),
            "duration_seconds": duration,
            "seconds_per_page": round(duration / max(1, len(reader.pages)), 2),
            "markdown_content": full_markdown,
            "pages_data": pages_data,
            "raw_doc_count": len(reader.pages)
        }

def save_parse_results(
    parse_result: Dict[str, Any],
    group_key: str,
    output_base_dir: Path
) -> Path:
    """Save parsed markdown and metadata JSON to target folder group."""
    doc_stem = Path(parse_result["file_name"]).stem
    group_out_dir = output_base_dir / group_key / doc_stem
    group_out_dir.mkdir(parents=True, exist_ok=True)
    
    # Save Markdown file
    md_file = group_out_dir / "extracted_content.md"
    with open(md_file, "w", encoding="utf-8") as f:
        f.write(parse_result.get("markdown_content", ""))
        
    # Save Metadata & stats JSON
    meta_to_save = {k: v for k, v in parse_result.items() if k != "markdown_content"}
    json_file = group_out_dir / "parse_metadata.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(meta_to_save, f, ensure_ascii=False, indent=2)
        
    return group_out_dir
