"""
Configuration settings for LlamaParse & In-House OCR Agent evaluation project.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR

LLAMA_CLOUD_API_KEY = os.getenv("LLAMA_CLOUD_API_KEY", "").strip()

# Document Groups
DOCUMENT_GROUPS = {
    "1": {
        "name": "Legal & Administrative Documents (VBHN, NĐ-CP, NQ-CP)",
        "description": "Văn bản quy phạm pháp luật, nghị định, nghị quyết, quy chuẩn định dạng hành chính nhà nước.",
        "path": BASE_DIR / "1",
        "recommended_pages": "1-5",
    },
    "2": {
        "name": "Drafts, Decisions & Complex Policies (Dự thảo, Đề án, Luật)",
        "description": "Dự thảo luật, quyết định công bố thủ tục, đề án tái cấu trúc có phụ lục danh mục.",
        "path": BASE_DIR / "2",
        "recommended_pages": "1-6",
    },
    "3": {
        "name": "Financial Statements (Báo cáo tài chính Ngân hàng - MBB, VCB)",
        "description": "BCTC hợp nhất / riêng lẻ gồm Bảng Cân đối kế toán, Báo cáo KQKD, Lưu chuyển tiền tệ và Thuyết minh.",
        "path": BASE_DIR / "3",
        "recommended_pages": "1-8",
    },
    "CERT": {
        "name": "Certificates & Product Catalogues (ISO & Hồ sơ năng lực)",
        "description": "Giấy chứng nhận ISO 9001, Catalogue kỹ thuật phụ kiện, Hồ sơ năng lực doanh nghiệp.",
        "path": BASE_DIR / "CERT-CATALOGUE",
        "recommended_pages": "1-2",
    },
    "VBPL1": {
        "name": "Legal Regulations Group 1 (Nghị định & Thông tư BTC/BCA)",
        "description": "Nghị định Cư trú, Đấu giá biển số xe, Kiểm soát TTHC, Thông tư BTC/BCA.",
        "path": BASE_DIR / "VBPL1",
        "recommended_pages": "1-2",
    },
    "VBPL2": {
        "name": "Legal Regulations Group 2 (Luật & Nghị định Đầu tư/Xử phạt)",
        "description": "Luật Bảo vệ dữ liệu cá nhân, Hiến pháp 2013, Nghị định Đầu tư đặc biệt, Xử lý VPHC.",
        "path": BASE_DIR / "VBPL2",
        "recommended_pages": "1-2",
    }
}

# Output Directories
OUTPUT_DIR = BASE_DIR / os.getenv("OUTPUT_DIR", "outputs")
SPLIT_CACHE_DIR = OUTPUT_DIR / "split_cache"
REPORTS_DIR = OUTPUT_DIR / "reports"

# Defaults
DEFAULT_RESULT_TYPE = os.getenv("PARSER_RESULT_TYPE", "markdown")
DEFAULT_LANGUAGE = os.getenv("PARSER_LANGUAGE", "vi")
DEFAULT_MAX_PAGES = int(os.getenv("DEFAULT_MAX_PAGES", "5"))

# Ensure essential output dirs exist
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SPLIT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
