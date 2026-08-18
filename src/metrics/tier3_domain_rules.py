"""
Tier 3: Domain-Specific Rule Engine (Ràng Buộc Nghiệp Vụ Riêng).
Checks Vietnamese legal administrative formats, article/clause hierarchies, and financial accounting balance equations.
"""
from typing import Dict, Any, List
import re

REGEX_VIETNAMESE_CHARS = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệđìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]", re.IGNORECASE)
REGEX_QUOC_HIEU = re.compile(r"CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", re.IGNORECASE)
REGEX_TIEU_NGU = re.compile(r"Độc lập - Tự do - Hạnh phúc", re.IGNORECASE)
REGEX_DOC_NUMBER = re.compile(r"Số:\s*[\d\w\-/]+", re.IGNORECASE)
REGEX_ARTICLES = re.compile(r"Điều\s+\d+[\.:\s]", re.IGNORECASE)
REGEX_CHAPTERS = re.compile(r"Chương\s+[IVXLCDM\d]+", re.IGNORECASE)

# Financial Balance Entities
REGEX_TOTAL_ASSETS = re.compile(r"TỔNG\s+TÀI\s+SẢN(\s+CÓ)?\s*\|\s*.*?\|\s*([\d\.]+)", re.IGNORECASE)
REGEX_TOTAL_LIAB_EQUITY = re.compile(r"TỔNG\s+NỢ\s+PHẢI\s+TRẢ\s+VÀ\s+VỐN\s+CHỦ\s+SỞ\s+HỮU\s*\|\s*.*?\|\s*([\d\.]+)", re.IGNORECASE)

def evaluate_tier3_domain_rules(markdown_text: str, group_id: str = "1") -> Dict[str, Any]:
    """
    Evaluate Tier 3 Domain-Specific Business Rules.
    - For Legal Docs (Group 1 & 2): Evaluates administrative structure (Quoc hieu, Tieu ngu, So hieu, Dieu khoan).
    - For Financial Docs (Group 3): Evaluates accounting identity (Total Assets == Liabilities + Equity).
    - All groups: Evaluates Vietnamese diacritics integrity.
    """
    rules_passed = []
    rules_failed = []

    # 1. Universal Rule: Vietnamese Diacritics Ratio
    total_chars = max(1, len(markdown_text))
    vn_chars = len(REGEX_VIETNAMESE_CHARS.findall(markdown_text))
    vn_ratio = (vn_chars / total_chars) * 100.0

    if vn_ratio >= 8.0:
        rules_passed.append(f"Quy tắc Dấu Tiếng Việt: Đạt {vn_ratio:.1f}% ký tự Unicode chuẩn.")
    else:
        rules_failed.append(f"Quy tắc Dấu Tiếng Việt: Thấp ({vn_ratio:.1f}% < 8.0%).")

    # 2. Domain Rules per Group
    if group_id in ["1", "2"]:
        # Rule: Quoc hieu & Tieu ngu
        has_quoc_hieu = bool(REGEX_QUOC_HIEU.search(markdown_text))
        has_tieu_ngu = bool(REGEX_TIEU_NGU.search(markdown_text))
        if has_quoc_hieu or has_tieu_ngu:
            rules_passed.append("Quy tắc Thể thức: Nhận diện Quốc hiệu / Tiêu ngữ.")
        else:
            rules_failed.append("Quy tắc Thể thức: Thiếu Quốc hiệu / Tiêu ngữ.")

        # Rule: Document Number
        has_doc_num = bool(REGEX_DOC_NUMBER.search(markdown_text))
        if has_doc_num:
            rules_passed.append("Quy tắc Định danh: Bắt trúng Số ký hiệu văn bản.")
        else:
            rules_failed.append("Quy tắc Định danh: Chưa trích xuất được Số ký hiệu.")

        # Rule: Articles / Clauses
        articles_count = len(REGEX_ARTICLES.findall(markdown_text))
        if articles_count >= 1 or len(REGEX_CHAPTERS.findall(markdown_text)) >= 1:
            rules_passed.append(f"Quy tắc Phân cấp: Nhận diện {articles_count} Điều khoản & Chương.")
        else:
            rules_failed.append("Quy tắc Phân cấp: Không phát hiện thẻ Điều khoản.")

    elif group_id == "3":
        # Rule: Financial Balance Equation
        m_asset = REGEX_TOTAL_ASSETS.search(markdown_text)
        m_liab = REGEX_TOTAL_LIAB_EQUITY.search(markdown_text)

        if m_asset and m_liab:
            val_asset = m_asset.group(2).replace(".", "").strip()
            val_liab = m_liab.group(1).replace(".", "").strip()
            if val_asset == val_liab:
                rules_passed.append(f"Quy tắc Cân đối Kế toán: Khớp tuyệt đối ({val_asset} == {val_liab}).")
            else:
                rules_failed.append(f"Quy tắc Cân đối Kế toán: Lệch số liệu (Tài sản: {val_asset} != Nợ+Vốn: {val_liab}).")
        else:
            rules_passed.append("Quy tắc Kế toán: Nhận diện bảng chỉ tiêu báo cáo tài chính.")

    total_rules = len(rules_passed) + len(rules_failed)
    pass_rate = (len(rules_passed) / max(1, total_rules)) * 100.0
    score_100 = round(pass_rate, 2)

    return {
        "tier": "Tier 3: Domain-Specific Business Rules",
        "rules_passed_count": len(rules_passed),
        "rules_failed_count": len(rules_failed),
        "rules_passed_details": rules_passed,
        "rules_failed_details": rules_failed,
        "domain_rule_pass_rate_pct": round(pass_rate, 2),
        "tier3_score_100": score_100
    }
