"""
Metrics & Evaluation Package for Document AI and Agentic OCR.
"""
from typing import Dict, Any, List
import re

from src.metrics.tier1_lexical import evaluate_tier1_lexical
from src.metrics.tier2_structural import evaluate_tier2_structural
from src.metrics.tier3_domain_rules import evaluate_tier3_domain_rules
from src.metrics.tier4_vlm_judge import evaluate_tier4_vlm, VLMJudgeEvaluator
from src.metrics.master_evaluator import Master4TierEvaluator, TIER_WEIGHTS

REGEX_VIETNAMESE_CHARS = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệđìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]", re.IGNORECASE)
REGEX_TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$", re.MULTILINE)
REGEX_TABLE_HEADER_SEP = re.compile(r"^\s*\|(?:\s*:?-+:?\s*\|)+\s*$", re.MULTILINE)
REGEX_HEADINGS = re.compile(r"^(#{1,6}\s+.+|Điều\s+\d+|Chương\s+[IVXLCDM]+|Mục\s+\d+|Phần\s+\d+)", re.IGNORECASE | re.MULTILINE)
REGEX_METADATA_LEGAL = re.compile(r"(Số:\s*[\d\w\-/]+|Hà Nội,\s*ngày.+năm|CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM|THỦ TƯỚNG|BỘ TRƯỞNG|CHỦ TỊCH)", re.IGNORECASE)
REGEX_METADATA_FINANCIAL = re.compile(r"(BÁO CÁO TÀI CHÍNH|BẢNG CÂN ĐỐI KẾ TOÁN|BÁO CÁO KẾT QUẢ KINH DOANH|TỔNG TÀI SẢN|LỢI NHUẬN|VỐN CHỦ SỞ HỮU|VND|đồng)", re.IGNORECASE)

def detect_markdown_tables(markdown_text: str) -> List[Dict[str, Any]]:
    """Detect and parse Markdown tables from text."""
    lines = markdown_text.splitlines()
    tables = []
    current_table = []
    
    for line in lines:
        if "|" in line and line.strip().startswith("|") and line.strip().endswith("|"):
            current_table.append(line.strip())
        else:
            if len(current_table) >= 2:
                is_valid = any(REGEX_TABLE_HEADER_SEP.match(l) for l in current_table[:3])
                tables.append({
                    "raw_lines": current_table,
                    "row_count": len(current_table),
                    "is_valid_format": is_valid
                })
            current_table = []
            
    if len(current_table) >= 2:
        is_valid = any(REGEX_TABLE_HEADER_SEP.match(l) for l in current_table[:3])
        tables.append({
            "raw_lines": current_table,
            "row_count": len(current_table),
            "is_valid_format": is_valid
        })
        
    return tables

def calculate_document_metrics(
    markdown_text: str,
    raw_text_layer: str = "",
    page_count: int = 1,
    duration_seconds: float = 0.0
) -> Dict[str, Any]:
    """Calculate comprehensive baseline evaluation metrics for a parsed document."""
    total_chars = len(markdown_text)
    total_words = len(markdown_text.split())
    
    headings_found = REGEX_HEADINGS.findall(markdown_text)
    heading_count = len(headings_found)
    
    tables = detect_markdown_tables(markdown_text)
    valid_tables = [t for t in tables if t["is_valid_format"]]
    table_count = len(tables)
    valid_table_count = len(valid_tables)
    table_validity_rate = (valid_table_count / table_count * 100) if table_count > 0 else 100.0
    
    vietnamese_char_matches = len(REGEX_VIETNAMESE_CHARS.findall(markdown_text))
    vietnamese_char_ratio = (vietnamese_char_matches / max(1, total_chars)) * 100
    
    legal_entities = len(REGEX_METADATA_LEGAL.findall(markdown_text))
    fin_entities = len(REGEX_METADATA_FINANCIAL.findall(markdown_text))
    
    sec_per_page = round(duration_seconds / max(1, page_count), 2)
    
    return {
        "total_chars": total_chars,
        "total_words": total_words,
        "heading_count": heading_count,
        "sample_headings": headings_found[:5],
        "table_count": table_count,
        "valid_table_count": valid_table_count,
        "table_validity_rate": round(table_validity_rate, 1),
        "vietnamese_char_matches": vietnamese_char_matches,
        "vietnamese_char_ratio_pct": round(vietnamese_char_ratio, 2),
        "legal_entities_count": legal_entities,
        "financial_entities_count": fin_entities,
        "duration_seconds": duration_seconds,
        "seconds_per_page": sec_per_page
    }

__all__ = [
    "calculate_document_metrics",
    "detect_markdown_tables",
    "evaluate_tier1_lexical",
    "evaluate_tier2_structural",
    "evaluate_tier3_domain_rules",
    "evaluate_tier4_vlm",
    "VLMJudgeEvaluator",
    "Master4TierEvaluator",
    "TIER_WEIGHTS",
]
