"""
Master CLI & Runner for LlamaParse Baseline Evaluation.
Supports page slicing, batch parsing across groups 1, 2, 3, and automated report generation.
"""
import os
import sys
import argparse
from pathlib import Path

# Ensure UTF-8 output on Windows terminal
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from config import DOCUMENT_GROUPS, OUTPUT_DIR, SPLIT_CACHE_DIR, REPORTS_DIR, LLAMA_CLOUD_API_KEY
from src.splitter import get_pdf_info, get_sliced_pdf
from src.parser import LlamaParseRunner, save_parse_results
from src.ocr_agent import OCRAgentRunner
from src.evaluator import BaselineEvaluator
from src.reporter import generate_baseline_markdown_report

console = Console(highlight=False, legacy_windows=False)


def parse_args():
    parser = argparse.ArgumentParser(
        description="LlamaParse & In-House OCR Document Evaluation & Baseline Benchmark Suite"
    )
    parser.add_argument(
        "--engine",
        type=str,
        default="llamaparse",
        choices=["llamaparse", "inhouse"],
        help="Engine parser: 'llamaparse' (Cloud API) hoặc 'inhouse' (Local OCR Agent) (default: llamaparse)"
    )
    parser.add_argument(
        "--groups",
        nargs="+",
        default=["1", "2", "3"],
        choices=list(DOCUMENT_GROUPS.keys()),
        help="Specific document groups to process (default: 1 2 3)"
    )
    parser.add_argument(
        "--pages",
        type=str,
        default=None,
        help="Global page range (e.g. '1-3', '1-5'). If omitted, uses group recommended ranges."
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=None,
        help="Max sample files per group to parse (default: None = all files in group)"
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="Llama Cloud API Key (or set LLAMA_CLOUD_API_KEY in .env)"
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="balanced",
        choices=["cost_effective", "balanced", "premium"],
        help="Parsing mode (default: balanced)"
    )
    return parser.parse_args()

def display_welcome_banner():
    console.print(Panel(
        "[bold cyan]Document OCR & Parsing Evaluation Benchmark[/bold cyan]\n"
        "[dim]Phân tích, cắt trang và đánh giá baseline tài liệu nhóm 1, 2, 3 (LlamaParse & In-House OCR Agent)[/dim]",
        border_style="cyan"
    ))

def run_evaluation_pipeline():
    args = parse_args()
    display_welcome_banner()

    if args.engine == "inhouse":
        console.print("[bold green][*] Chạy chế độ: IN-HOUSE OCR AGENT (Local EasyOCR + Semantic Layout v1.1)[/bold green]\n")
        parser_runner = OCRAgentRunner(verbose=True)
    else:
        api_key = args.api_key or LLAMA_CLOUD_API_KEY
        parser_runner = LlamaParseRunner(api_key=api_key, parse_mode=args.mode)
        
        if not parser_runner.is_api_key_configured():
            console.print(
                "[yellow][!] Thông báo: Chưa cấu hình LLAMA_CLOUD_API_KEY hoặc đang dùng key mẫu trong .env.[/yellow]\n"
                "[yellow][*] Pipeline sẽ tự động chuyển sang chế độ Local Fallback Baseline để kiểm thử toàn bộ luồng cắt trang và chấm điểm.[/yellow]\n"
                "[green][i] Để kết nối trực tiếp LlamaParse Cloud API: cập nhật key vào file .env hoặc truyền tham số --api-key <key>[/green]\n"
            )
        else:
            console.print("[green][✓] Đã phát hiện LLAMA_CLOUD_API_KEY. Sẵn sàng gọi LlamaParse API.[/green]\n")

    all_evaluations = []
    processed_count = 0

    for group_id in args.groups:
        group_info = DOCUMENT_GROUPS.get(group_id)
        if not group_info:
            continue

        folder_path = group_info["path"]
        pdf_files = sorted(list(folder_path.glob("*.pdf")))
        if not pdf_files:
            console.print(f"[yellow][!] Không tìm thấy file PDF trong thư mục {folder_path}[/yellow]")
            continue

        # Limit files per group
        sample_files = pdf_files[:args.max_files]
        page_range = args.pages or group_info["recommended_pages"]

        console.print(f"[bold blue]=== Đang xử lý {group_info['name']} (Folder {group_id}) ===[/bold blue]")
        console.print(f"[dim]Tập tin chọn mẫu: {len(sample_files)}/{len(pdf_files)} files | Cắt trang mục tiêu: {page_range}[/dim]\n")

        for pdf_file in sample_files:
            console.print(f"[bold cyan]→ File:[/bold cyan] {pdf_file.name}")
            
            # 1. Inspect & Slice PDF
            doc_info = get_pdf_info(pdf_file)
            target_pdf, slice_meta = get_sliced_pdf(
                pdf_file,
                page_range=page_range,
                cache_dir=SPLIT_CACHE_DIR
            )

            console.print(
                f"  • Tổng số trang gốc: [bold]{doc_info['total_pages']}[/bold] trang ({doc_info['file_size_mb']} MB)\n"
                f"  • Số trang sau khi cắt: [bold green]{slice_meta['selected_page_count']}[/bold green] trang "
                f"(Trang {slice_meta['page_range_expr']})"
            )

            # 2. Parse via LlamaParse / Fallback
            parse_result = parser_runner.parse_document(target_pdf)
            
            if parse_result["status"] == "error":
                console.print(f"  [bold red]✗ Lỗi khi parse:[/bold red] {parse_result.get('error_message')}")
                continue

            console.print(
                f"  [bold green]✓ Parse thành công[/bold green] ({parse_result['duration_seconds']}s, "
                f"{parse_result['seconds_per_page']}s/trang)"
            )

            # 3. Save Artifacts
            saved_dir = save_parse_results(parse_result, group_id, OUTPUT_DIR)
            console.print(f"  • Đã lưu kết quả tại: [dim]{saved_dir}[/dim]")

            # 4. Evaluate against 4-Tier Master Framework with Real Ground Truth
            eval_res = BaselineEvaluator.evaluate_document(
                parse_result,
                group_id=group_id,
                target_pages=slice_meta['selected_page_count'],
                original_pdf_path=target_pdf
            )
            all_evaluations.append(eval_res)
            processed_count += 1

            console.print(
                f"  • [bold yellow]Điểm Baseline:[/bold yellow] [bold]{eval_res['baseline_score_100']}/100[/bold] "
                f"({eval_res['qualitative_grade']})\n"
            )

    if not all_evaluations:
        console.print("[red]Không có tài liệu nào được đánh giá thành công.[/red]")
        return

    # 5. Generate Markdown & JSON Report
    report_file = REPORTS_DIR / f"baseline_{args.engine}_report.md"
    summary_stats = {
        "total_documents": processed_count,
        "groups_processed": args.groups,
        "engine": args.engine
    }
    generate_baseline_markdown_report(all_evaluations, report_file, summary_stats)
    # Đồng thời lưu vào file baseline_report.md chính
    generate_baseline_markdown_report(all_evaluations, REPORTS_DIR / "baseline_report.md", summary_stats)

    # 6. Display Summary Table in Console
    console.print("\n" + "="*70)
    console.print("[bold green]TỔNG KẾT KẾT QUẢ ĐÁNH GIÁ BASELINE[/bold green]")
    console.print("="*70)

    summary_table = Table(title="Bảng Điểm Baseline Đa Tầng Thực Tế (Strict 4-Tier Framework)", show_lines=True)
    summary_table.add_column("Tài liệu", style="cyan", no_wrap=False)
    summary_table.add_column("Nhóm", style="magenta", justify="center")
    summary_table.add_column("T1: Ký tự (30-45%)", justify="center")
    summary_table.add_column("T2: Bảng GT (15-35%)", justify="center")
    summary_table.add_column("T3: Nghiệp vụ (15-20%)", justify="center")
    summary_table.add_column("T4: VLM Judge (20%)", justify="center")
    summary_table.add_column("Tổng Điểm", style="bold yellow", justify="center")
    summary_table.add_column("Xếp Loại", style="bold green", justify="center")

    for ev in all_evaluations:
        t_sc = ev.get("scores_4_tiers", {})
        summary_table.add_row(
            ev["file_name"][:30] + ("..." if len(ev["file_name"]) > 30 else ""),
            ev["group_id"],
            f"{t_sc.get('T1_lexical', 0.0):.1f}",
            f"{t_sc.get('T2_structural', 0.0):.1f}",
            f"{t_sc.get('T3_domain_rules', 0.0):.1f}",
            f"{t_sc.get('T4_vlm_judge', 0.0):.1f}",
            f"{ev['baseline_score_100']}",
            ev["qualitative_grade"]
        )

    console.print(summary_table)
    console.print(f"\n[bold green]✓ Báo cáo chi tiết đã được xuất ra:[/bold green] [underline]{report_file}[/underline]")
    console.print(f"[bold green]✓ Tài liệu bộ tiêu chí và cách chấm:[/bold green] [underline]docs/EVALUATION_CRITERIA.md[/underline]\n")

if __name__ == "__main__":
    run_evaluation_pipeline()
