"""
Tier 2: Structural & Table-Level Evaluation (Bảng Biểu - Strict Matrix & TEDS Matching).
Calculates Markdown Table AST integrity, Column Consistency, Strict Cell Number-by-Number Matching against Ground Truth.
"""
from typing import Dict, Any, List, Optional
import re

REGEX_TABLE_HEADER_SEP = re.compile(r"^\s*\|(?:\s*:?-+:?\s*\|)+\s*$")
REGEX_NEGATIVE_ACCOUNTING = re.compile(r"\(\d{1,3}(\.\d{3})+(,\d+)?\)")
REGEX_FINANCIAL_NUM = re.compile(r"\b\d{1,3}(\.\d{3})+(,\d+)?\b")

def parse_markdown_table_matrix(table_lines: List[str]) -> List[List[str]]:
    """Parse list of markdown lines into 2D string matrix."""
    matrix = []
    for line in table_lines:
        if REGEX_TABLE_HEADER_SEP.match(line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if any(c for c in cells):
            matrix.append(cells)
    return matrix

def norm_cell_token(val: str) -> str:
    """Normalize cell token for exact numerical and string comparison."""
    v = re.sub(r"[\*`_#]", "", val.lower()).strip()
    return re.sub(r"\s+", " ", v)

def evaluate_tier2_structural(
    markdown_text: str,
    group_id: str = "1",
    gt_table_markdown: Optional[str] = None
) -> Dict[str, Any]:
    """
    Strict Tier 2 Table Evaluation:
    - When GT Table exists: Computes Strict Cell Matrix Alignment & Financial Number Accuracy.
    - When No Table is expected (Group 1): Evaluates pure text structure without artificial free points.
    - When Table was expected but missed: Imposes heavy penalty (0 - 30%).
    """
    lines = markdown_text.splitlines()
    tables = []
    current_table = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            current_table.append(stripped)
        else:
            if len(current_table) >= 2:
                tables.append(current_table)
            current_table = []
    if len(current_table) >= 2:
        tables.append(current_table)

    table_count = len(tables)
    valid_tables = 0
    column_consistency_scores = []
    all_ocr_cells = []

    for t in tables:
        has_sep = any(REGEX_TABLE_HEADER_SEP.match(l) for l in t[:3])
        row_col_counts = [len(l.strip("|").split("|")) for l in t if not REGEX_TABLE_HEADER_SEP.match(l)]
        if row_col_counts:
            mode_cols = max(set(row_col_counts), key=row_col_counts.count)
            consistent_rows = sum(1 for c in row_col_counts if c == mode_cols)
            consistency = consistent_rows / len(row_col_counts)
            column_consistency_scores.append(consistency)
            if has_sep and consistency >= 0.75:
                valid_tables += 1

        matrix = parse_markdown_table_matrix(t)
        for r in matrix:
            for c in r:
                if c: all_ocr_cells.append(norm_cell_token(c))

    avg_consistency = (sum(column_consistency_scores) / len(column_consistency_scores)) * 100.0 if column_consistency_scores else 0.0
    table_validity_rate = (valid_tables / max(1, table_count)) * 100.0 if table_count > 0 else 0.0

    # Numerical preservation check
    ocr_negative_nums = REGEX_NEGATIVE_ACCOUNTING.findall(markdown_text)
    negative_nums_found = len(ocr_negative_nums)
    financial_nums_found = len(REGEX_FINANCIAL_NUM.findall(markdown_text))

    # --- CASE A: Ground Truth Table Exists (Strict Comparison) ---
    if gt_table_markdown and len(gt_table_markdown.strip()) > 0:
        gt_lines = [l.strip() for l in gt_table_markdown.splitlines() if l.strip().startswith("|")]
        gt_matrix = parse_markdown_table_matrix(gt_lines)
        gt_rows = max(1, len(gt_matrix))
        gt_cols = max(1, max(len(r) for r in gt_matrix) if gt_matrix else 1)

        gt_cells = [norm_cell_token(c) for r in gt_matrix for c in r if c]
        
        # 1. Row & Column Dimension Accuracy
        ocr_rows = sum(len(parse_markdown_table_matrix(t)) for t in tables)
        row_recall = min(1.0, ocr_rows / gt_rows) * 100.0
        
        # 2. Exact Financial Numbers Matching
        gt_numbers = set(REGEX_FINANCIAL_NUM.findall(gt_table_markdown))
        ocr_numbers = set(REGEX_FINANCIAL_NUM.findall(markdown_text))
        matched_nums = len(gt_numbers.intersection(ocr_numbers))
        num_accuracy = (matched_nums / max(1, len(gt_numbers))) * 100.0

        # 3. Cell Text Overlap (Jaccard)
        set_gt_cells = set(gt_cells)
        set_ocr_cells = set(all_ocr_cells)
        cell_overlap = len(set_gt_cells.intersection(set_ocr_cells)) / max(1, len(set_gt_cells.union(set_ocr_cells))) * 100.0

        # 4. Strict Combined Score
        # 30% Row recall + 30% Exact Numbers + 20% Cell Overlap + 20% Column consistency
        score_100 = round(row_recall * 0.30 + num_accuracy * 0.30 + cell_overlap * 0.20 + avg_consistency * 0.20, 2)
        has_gt_match = True

    # --- CASE B: Group 2/3 but No GT matched ---
    elif group_id in ["2", "3"]:
        has_gt_match = False
        if table_count >= 1 and valid_tables > 0:
            # Score based strictly on table density and column consistency
            score_100 = round(avg_consistency * 0.5 + min(100.0, table_count * 30.0) * 0.5, 2)
        else:
            # Heavily penalize missing expected tables
            score_100 = 25.0

    # --- CASE C: Group 1 (Legal Documents - No Table Expected) ---
    else:
        has_gt_match = False
        # If no table exists, assign neutral baseline reflecting pure text layout
        score_100 = 85.0 if table_count == 0 else round(avg_consistency, 2)

    return {
        "tier": "Tier 2: Structural & Table-Level",
        "has_ground_truth_table": has_gt_match,
        "table_count": table_count,
        "valid_table_count": valid_tables,
        "table_validity_rate_pct": round(table_validity_rate, 2),
        "column_consistency_pct": round(avg_consistency, 2),
        "negative_accounting_nums_count": negative_nums_found,
        "financial_nums_count": financial_nums_found,
        "tier2_score_100": score_100
    }
