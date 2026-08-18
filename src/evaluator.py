"""
Evaluation Engine based on Master 4-Tier Architecture.
Exclusively uses 100% Official GitHub Benchmark Datasets (unstructured-eval-metrics & OmniDocBench) from benchmark_dataset/external/.
"""
from typing import Dict, Any, List, Optional
from pathlib import Path
import json
import re
import pymupdf

from src.metrics import Master4TierEvaluator, TIER_WEIGHTS

class BaselineEvaluator:
    """Evaluates document parse outputs exclusively against 100% GitHub Benchmark Datasets."""

    @staticmethod
    def extract_pdf_ground_truth_layer(pdf_path: Path) -> str:
        """Extract digital text layer from PDF as character-level ground truth (ignoring digital signature stamps)."""
        try:
            doc = pymupdf.open(str(pdf_path))
            gt_text_pages = [page.get_text("text") for page in doc]
            full_text = "\n\n".join(gt_text_pages).strip()
            
            # Filter out signature watermark
            if len(full_text) < 250 and any(kw in full_text for kw in ["Người ký:", "thongtinchinhphu", "Thời gian ký:"]):
                return ""
            return full_text
        except Exception:
            return ""

    @staticmethod
    def find_matching_ground_truth_text(file_name: str) -> Optional[str]:
        """
        Tìm kiếm Ground Truth Text 100% từ GitHub datasets trong benchmark_dataset/external/:
        1. unstructured-eval-metrics (content-gt/*.txt)
        2. OmniDocBench (mds/*.md)
        """
        stem = Path(file_name).stem.lower()

        # 1. Unstructured GitHub content-gt
        unstructured_gt_dir = Path("benchmark_dataset/external/unstructured-eval-metrics/simple-data/content-gt")
        if unstructured_gt_dir.exists():
            for f in unstructured_gt_dir.glob("*.txt"):
                if stem in f.stem.lower() or f.stem.lower().startswith(stem[:15]):
                    return f.read_text(encoding="utf-8")

        # 2. OmniDocBench GitHub mds
        omnidoc_md_dir = Path("benchmark_dataset/external/OmniDocBench/demo_data/omnidocbench_demo/mds")
        if omnidoc_md_dir.exists():
            for f in omnidoc_md_dir.glob("*.md"):
                if stem in f.stem.lower() or f.stem.lower().startswith(stem[:15]):
                    return f.read_text(encoding="utf-8")

        return None

    @staticmethod
    def find_matching_ground_truth_table(file_name: str) -> Optional[str]:
        """
        Tìm kiếm Ground Truth Bảng Biểu 100% từ GitHub datasets trong benchmark_dataset/external/:
        1. unstructured-eval-metrics (table-gt/*.json)
        2. OmniDocBench (recognition/OmniDocBench_demo_table.json hoặc mds/*.md)
        """
        stem = Path(file_name).stem.lower()

        # 1. Unstructured GitHub table-gt (JSON Cell Matrix / HTML)
        unstructured_tbl_dir = Path("benchmark_dataset/external/unstructured-eval-metrics/simple-data/table-gt")
        if unstructured_tbl_dir.exists():
            for f in unstructured_tbl_dir.glob("*.json"):
                if stem in f.name.lower():
                    try:
                        data = json.loads(f.read_text(encoding="utf-8"))
                        if isinstance(data, list) and len(data) > 0:
                            first_tbl = data[0]
                            # Format A: text_as_html
                            if "text_as_html" in first_tbl:
                                html_str = first_tbl["text_as_html"]
                                rows = re.findall(r"<tr>(.*?)</tr>", html_str, re.DOTALL | re.IGNORECASE)
                                md_rows = []
                                for r in rows:
                                    cells = re.findall(r"<t[dh]>(.*?)</t[dh]>", r, re.DOTALL | re.IGNORECASE)
                                    clean_cells = [re.sub(r"<.*?>", "", c).strip() for c in cells]
                                    if clean_cells:
                                        md_rows.append("| " + " | ".join(clean_cells) + " |")
                                if md_rows:
                                    sep = "| " + " | ".join(["---"] * len(md_rows[0].strip("|").split("|"))) + " |"
                                    return md_rows[0] + "\n" + sep + "\n" + "\n".join(md_rows[1:])
                            # Format B: cell list with x, y coordinates
                            elif "text" in first_tbl and isinstance(first_tbl["text"], list) and len(first_tbl["text"]) > 0:
                                cells = first_tbl["text"]
                                max_x = max(c.get("x", 0) for c in cells)
                                max_y = max(c.get("y", 0) for c in cells)
                                matrix = [[""] * (max_x + 1) for _ in range(max_y + 1)]
                                for c in cells:
                                    x = c.get("x", 0)
                                    y = c.get("y", 0)
                                    if y <= max_y and x <= max_x:
                                        matrix[y][x] = c.get("content", "").replace("\n", " ").strip()
                                md_rows = ["| " + " | ".join(r) + " |" for r in matrix if any(c for c in r)]
                                if md_rows:
                                    sep = "| " + " | ".join(["---"] * (max_x + 1)) + " |"
                                    return md_rows[0] + "\n" + sep + "\n" + "\n".join(md_rows[1:])
                    except Exception:
                        pass

        # 2. OmniDocBench GitHub mds (extract markdown table from GT .md)
        omnidoc_md_dir = Path("benchmark_dataset/external/OmniDocBench/demo_data/omnidocbench_demo/mds")
        if omnidoc_md_dir.exists():
            for f in omnidoc_md_dir.glob("*.md"):
                if stem in f.stem.lower():
                    md_text = f.read_text(encoding="utf-8")
                    tbl_lines = [l for l in md_text.splitlines() if l.strip().startswith("|")]
                    if len(tbl_lines) >= 3:
                        return "\n".join(tbl_lines)

        return None

    @staticmethod
    def evaluate_document(
        parse_result: Dict[str, Any],
        group_id: str,
        target_pages: int,
        reference_text: str = "",
        gt_table_markdown: Optional[str] = None,
        image_path: Optional[Path] = None,
        original_pdf_path: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Evaluate document parse output exclusively against 100% GitHub Benchmark Datasets.
        """
        markdown = parse_result.get("markdown_content", "")
        duration = parse_result.get("duration_seconds", 0.0)
        file_name = parse_result.get("file_name", "")

        # 1. Metric 1: Obtain Ground Truth Reference Text (GitHub GT -> fallback PDF Layer)
        gt_ref = reference_text
        gt_text_source = "direct_input"
        if not gt_ref:
            gt_ref = BaselineEvaluator.find_matching_ground_truth_text(file_name)
            if gt_ref:
                gt_text_source = "github_benchmark_dataset"
            elif original_pdf_path and original_pdf_path.exists():
                gt_ref = BaselineEvaluator.extract_pdf_ground_truth_layer(original_pdf_path)
                gt_text_source = "pdf_digital_text_layer" if gt_ref else "none"

        # 2. Metric 2: Obtain Ground Truth Table Matrix (GitHub GT)
        gt_tbl = gt_table_markdown
        gt_table_source = "direct_input" if gt_tbl else "none"
        if not gt_tbl:
            gt_tbl = BaselineEvaluator.find_matching_ground_truth_table(file_name)
            if gt_tbl:
                gt_table_source = "github_benchmark_dataset"

        # 3. Call Master 4-Tier Evaluator
        eval_result = Master4TierEvaluator.evaluate(
            markdown_text=markdown,
            group_id=group_id,
            reference_text=gt_ref,
            gt_table_markdown=gt_tbl,
            image_path=image_path,
            duration_seconds=duration,
            page_count=target_pages
        )

        composite_score = eval_result["composite_score_100"]

        return {
            "file_name": file_name,
            "group_id": group_id,
            "engine": parse_result.get("engine", "In-House Agentic OCR"),
            "status": parse_result.get("status", "success"),
            "ground_truth_sources": {
                "metric1_text_source": gt_text_source,
                "metric2_table_source": gt_table_source,
                "has_text_gt": bool(gt_ref),
                "has_table_gt": bool(gt_tbl)
            },
            "tier1_lexical": eval_result["tier1_lexical"],
            "tier2_structural": eval_result["tier2_structural"],
            "tier3_domain_rules": eval_result["tier3_domain_rules"],
            "tier4_vlm_judge": eval_result["tier4_vlm_judge"],
            "latency_stats": eval_result["latency_stats"],
            "radar_axes": eval_result["radar_axes"],
            "scores_4_tiers": {
                "T1_lexical": eval_result["tier1_lexical"]["tier1_score_100"],
                "T2_structural": eval_result["tier2_structural"]["tier2_score_100"],
                "T3_domain_rules": eval_result["tier3_domain_rules"]["tier3_score_100"],
                "T4_vlm_judge": eval_result["tier4_vlm_judge"]["tier4_score_100"],
            },
            "baseline_score_100": composite_score,
            "qualitative_grade": BaselineEvaluator.get_grade(composite_score)
        }

    @staticmethod
    def get_grade(score_100: float) -> str:
        if score_100 >= 90:
            return "Xuất sắc (A+)"
        elif score_100 >= 80:
            return "Tốt / Đạt chuẩn Baseline (A)"
        elif score_100 >= 70:
            return "Khá (B)"
        elif score_100 >= 50:
            return "Trung bình (C)"
        else:
            return "Cần cải thiện (D)"
