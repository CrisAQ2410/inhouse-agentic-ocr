"""
Runner to evaluate In-House OCR Agent directly on 100% Official GitHub Benchmark Datasets (unstructured-eval-metrics & OmniDocBench).
"""
import sys
from pathlib import Path
from rich.console import Console
from rich.table import Table

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from src.ocr_agent import OCRAgentRunner
from src.evaluator import BaselineEvaluator

console = Console()

def run_github_benchmark_suite():
    console.print("\n[bold cyan]======================================================================[/bold cyan]")
    console.print("[bold cyan]CHẠY ĐÁNH GIÁ 100% TRÊN GITHUB BENCHMARK DATASET CHUẨN[/bold cyan]")
    console.print("[bold cyan]======================================================================[/bold cyan]\n")

    unstructured_src = Path("benchmark_dataset/external/unstructured-eval-metrics/simple-data/src")
    if not unstructured_src.exists():
        console.print("[red]Không tìm thấy thư mục benchmark_dataset/external/unstructured-eval-metrics/simple-data/src[/red]")
        return

    agent = OCRAgentRunner(gpu=False, dpi=200, verbose=False)
    pdf_files = sorted(list(unstructured_src.glob("*.pdf")))

    results = []
    for pdf_path in pdf_files:
        console.print(f"[bold green]→ Đang bóc tách & đánh giá file GitHub:[/bold green] {pdf_path.name}")
        parse_res = agent.parse_document(pdf_path)
        eval_res = BaselineEvaluator.evaluate_document(
            parse_result=parse_res,
            group_id="2",
            target_pages=parse_res.get("parsed_pages", 1),
            original_pdf_path=pdf_path
        )
        results.append(eval_res)
        console.print(f"  • Nguồn GT Ký tự (T1): [cyan]{eval_res['ground_truth_sources']['metric1_text_source']}[/cyan]")
        console.print(f"  • Nguồn GT Bảng biểu (T2): [cyan]{eval_res['ground_truth_sources']['metric2_table_source']}[/cyan]")
        console.print(f"  • Điểm Composite: [bold yellow]{eval_res['baseline_score_100']}/100[/bold yellow] ({eval_res['qualitative_grade']})\n")

    summary_table = Table(title="Bảng Điểm Benchmark 100% GitHub Dataset (Strict 4-Tier)", show_lines=True)
    summary_table.add_column("Tập tin Benchmark GitHub", style="cyan")
    summary_table.add_column("T1: Ký tự (CER/GT)", justify="center")
    summary_table.add_column("T2: Bảng (Table GT)", justify="center")
    summary_table.add_column("T3: Nghiệp vụ", justify="center")
    summary_table.add_column("T4: VLM Judge", justify="center")
    summary_table.add_column("Tổng Điểm", style="bold yellow", justify="center")
    summary_table.add_column("Xếp Loại", style="bold green", justify="center")

    for r in results:
        t_sc = r["scores_4_tiers"]
        summary_table.add_row(
            r["file_name"],
            f"{t_sc['T1_lexical']:.1f}",
            f"{t_sc['T2_structural']:.1f}",
            f"{t_sc['T3_domain_rules']:.1f}",
            f"{t_sc['T4_vlm_judge']:.1f}",
            f"{r['baseline_score_100']}",
            r["qualitative_grade"]
        )

    console.print(summary_table)

if __name__ == "__main__":
    run_github_benchmark_suite()