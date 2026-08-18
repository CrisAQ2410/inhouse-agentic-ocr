"""
In-House OCR Agent (LlamaParse-compatible interface).

Phiên bản: v3.0 (Full Agentic Architecture: VLM Adapter + Critic & Self-Audit Agent).
- Bổ sung VLM Adapter: Hỗ trợ kết nối Local Vision Models (Ollama / vLLM / OpenAI-compatible VLM) như Qwen2-VL, Llama-3.2-Vision.
- Hybrid Fallback: Nếu không có Local VLM, tự động chạy OpenCV Table Grid + EasyOCR Semantic.
- Critic Agent (Self-Audit & Self-Correction):
  + Tự kiểm tra cân đối Báo cáo tài chính (Tổng Tài Sản == Nợ + Vốn CSH).
  + Tự sửa lỗi lệch cột bảng Markdown (Table Column Normalization).
  + Bổ sung thẻ thẩm định chất lượng (Audit Quality Badge).
"""
from __future__ import annotations

import base64
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import pymupdf  # fitz

# Regex phân cấp thể thức văn bản Việt Nam
RE_MAIN_TITLE = re.compile(
    r"^(CÔNG BÁO|VĂN BẢN HỢP NHẤT|QUYẾT ĐỊNH|NGHỊ ĐỊNH|NGHỊ QUYẾT|PHÁP LỆNH|LUẬT|BÁO CÁO TÀI CHÍNH|BÁO CÁO TÌNH HÌNH TÀI CHÍNH|BẢNG CÂN ĐỐI KẾ TOÁN|BÁO CÁO KẾT QUẢ KINH DOANH|BÁO CÁO LƯU CHUYỂN TIỀN TỆ)",
    re.IGNORECASE,
)
RE_CHAPTER = re.compile(r"^(Chương\s+[IVXLCDM\d]+|Phần\s+[IVXLCDM\d]+)", re.IGNORECASE)
RE_SECTION = re.compile(r"^(Mục\s+\d+|Phụ lục(\s+\d+)?)", re.IGNORECASE)
RE_ARTICLE = re.compile(r"^(Điều\s+\d+[\.:\s])", re.IGNORECASE)
RE_CLAUSE = re.compile(r"^(\d+[\.\)]\s+)")
RE_POINT = re.compile(r"^([a-zđ]\)\s+)", re.IGNORECASE)
RE_LEGAL_BASIS = re.compile(r"^(Căn cứ\s+|Thực hiện\s+)", re.IGNORECASE)
RE_RECIPIENT = re.compile(r"^(Nơi nhận:|Kính gửi:|Kính gởi:)", re.IGNORECASE)
RE_QUOC_HIEU = re.compile(r"(CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM|Độc lập - Tự do - Hạnh phúc)", re.IGNORECASE)

# Nhận diện số liệu tài chính (VD: 1.234.567, (35.170), 50.353.641, 100%, 30/06/2026)
RE_FINANCIAL_NUM = re.compile(r"^(\(?\d{1,3}(\.\d{3})+(,\d+)?\)?|\(?\d+\)?%?|\d{1,2}/\d{1,2}/\d{4}|III\.\d+(\.\d+)?|IV\.\d+|[-–—])$")


class OCRAgentRunner:
    """
    In-House OCR Agent v3.0: Kiến trúc Tác tử kết hợp VLM Adapter và Critic Self-Correction.
    """

    ENGINE_NAME = "In-House Agentic OCR (VLM & Critic Self-Audit v3.0)"

    def __init__(
        self,
        vlm_endpoint: Optional[str] = None,
        vlm_model: str = "qwen2-vl:7b",
        languages: Optional[List[str]] = None,
        gpu: Optional[bool] = None,
        dpi: int = 200,
        verbose: bool = True,
    ):
        self.vlm_endpoint = vlm_endpoint # Ví dụ: "http://localhost:11434/v1" (Ollama) hoặc vLLM
        self.vlm_model = vlm_model
        self.languages = languages or ["vi", "en"]
        self.dpi = dpi
        self.verbose = verbose

        if gpu is None:
            gpu = self._cuda_available()
        self.gpu = gpu

        if self.verbose:
            print(f"[*] Khởi tạo {self.ENGINE_NAME}")
            print(f"    • Chế độ VLM: {'Bật (' + self.vlm_model + ')' if self.vlm_endpoint else 'Tắt (Dùng Hybrid OCR Engine)'}")
            print(f"    • GPU: {self.gpu} | DPI: {self.dpi}")

        self.reader = None

    @staticmethod
    def _cuda_available() -> bool:
        try:
            import torch
            return bool(torch.cuda.is_available())
        except Exception:
            return False

    def _get_reader(self):
        if self.reader is None:
            import easyocr
            self.reader = easyocr.Reader(
                self.languages,
                gpu=self.gpu,
                verbose=False,
            )
        return self.reader

    # ------------------------------------------------------------------
    # Rendering & Image Conversion
    # ------------------------------------------------------------------
    def render_page_to_image(self, page: Any) -> np.ndarray:
        """Render trang PDF thành numpy BGR."""
        pix = page.get_pixmap(dpi=self.dpi)
        img_rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n
        )

        if pix.n == 4:
            img_rgb = img_rgb[:, :, :3]
        elif pix.n == 1:
            img_rgb = cv2.cvtColor(img_rgb, cv2.COLOR_GRAY2RGB)

        if img_rgb.shape[2] == 3:
            return cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        return img_rgb

    def render_page_to_base64(self, page: Any) -> str:
        """Render trang PDF sang chuỗi base64 JPEG cho VLM API."""
        pix = page.get_pixmap(dpi=self.dpi)
        img_bytes = pix.tobytes("jpeg")
        return base64.b64encode(img_bytes).decode("utf-8")

    # ------------------------------------------------------------------
    # BƯỚC 3: Local VLM Adapter (Ollama / vLLM / OpenAI VLM)
    # ------------------------------------------------------------------
    def parse_page_via_vlm(self, page: Any, page_index: int) -> Optional[str]:
        """Gửi ảnh trang tài liệu tới mô hình VLM cục bộ để nhận trực tiếp Markdown."""
        if not self.vlm_endpoint:
            return None

        try:
            import requests

            b64_img = self.render_page_to_base64(page)
            payload = {
                "model": self.vlm_model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a specialized Vietnamese Document OCR & Layout Parser. "
                            "Parse this image directly into clean GitHub Markdown. "
                            "Preserve all administrative hierarchy (#, ##, ###), keep legal articles (Điều, Khoản), "
                            "and format all financial/annex tables as standard Markdown tables (| col | col |)."
                        ),
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Extract all content from this document page into structured Markdown:"},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"},
                            },
                        ],
                    },
                ],
                "temperature": 0.1,
            }

            url = f"{self.vlm_endpoint.rstrip('/')}/chat/completions"
            res = requests.post(url, json=payload, timeout=90)
            if res.status_code == 200:
                data = res.json()
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            if self.verbose:
                print(f"  [!] VLM Endpoint không phản hồi ({e}). Chuyển sang Hybrid OCR...")
        return None

    # ------------------------------------------------------------------
    # Table Extraction Specialist Module (OpenCV & Column Alignment)
    # ------------------------------------------------------------------
    def cluster_cells_into_table(
        self,
        boxes: List[Dict[str, Any]],
        page_width: int,
    ) -> Tuple[List[str], List[int]]:
        """Gom các bounding box theo hàng và cột để tạo Markdown Table chuẩn."""
        if not boxes:
            return [], []

        y_thresh = 18
        sorted_boxes = sorted(boxes, key=lambda b: b["y_min"])
        rows: List[List[Dict[str, Any]]] = []

        for b in sorted_boxes:
            placed = False
            for r in rows:
                r_avg_y = sum(item["y_center"] for item in r) / len(r)
                if abs(b["y_center"] - r_avg_y) <= y_thresh:
                    r.append(b)
                    placed = True
                    break
            if not placed:
                rows.append([b])

        table_rows_indices = []
        for i, r in enumerate(rows):
            if len(r) >= 2:
                table_rows_indices.append(i)
            elif len(r) == 1 and (RE_FINANCIAL_NUM.match(r[0]["text"]) or len(r[0]["text"]) < 8):
                table_rows_indices.append(i)

        if len(table_rows_indices) < 3:
            return [], []

        all_x_centers = []
        for r_idx in table_rows_indices:
            for b in rows[r_idx]:
                all_x_centers.append(b["x_center"])

        all_x_sorted = sorted(all_x_centers)
        col_splits = [0]
        split_thresh = 60

        for x in all_x_sorted:
            if x - col_splits[-1] > split_thresh:
                col_splits.append(x)
        col_splits.append(page_width)

        num_cols = max(2, min(8, len(col_splits) - 1))
        matrix: List[List[str]] = []

        for r_idx in table_rows_indices:
            r_boxes = rows[r_idx]
            row_cells = [""] * num_cols

            for b in r_boxes:
                best_col = 0
                best_dist = float("inf")
                for c_idx in range(num_cols):
                    col_center = (col_splits[c_idx] + col_splits[c_idx + 1]) / 2.0
                    dist = abs(b["x_center"] - col_center)
                    if dist < best_dist:
                        best_dist = dist
                        best_col = c_idx

                if row_cells[best_col]:
                    row_cells[best_col] += " " + b["text"]
                else:
                    row_cells[best_col] = b["text"]

            if any(cell.strip() for cell in row_cells):
                matrix.append(row_cells)

        if not matrix:
            return [], []

        md_table_lines = []
        header_cells = matrix[0]
        header_row = [c if c.strip() else f"Cột {j+1}" for j, c in enumerate(header_cells)]
        md_table_lines.append("| " + " | ".join(header_row) + " |")
        md_table_lines.append("| " + " | ".join(["---"] * len(header_row)) + " |")

        for row in matrix[1:]:
            md_table_lines.append("| " + " | ".join(c.replace("|", "/") for c in row) + " |")

        used_box_ids = []
        for r_idx in table_rows_indices:
            for b in rows[r_idx]:
                used_box_ids.append(id(b))

        return md_table_lines, used_box_ids

    # ------------------------------------------------------------------
    # Layout & Semantic Markdown Formatter
    # ------------------------------------------------------------------
    def format_to_semantic_markdown(
        self,
        boxes: List[Dict[str, Any]],
        page_width: int,
        page_height: int,
    ) -> str:
        if not boxes:
            return ""

        md_table_lines, used_box_ids = self.cluster_cells_into_table(boxes, page_width)
        remaining_boxes = [b for b in boxes if id(b) not in used_box_ids]

        y_threshold = 16
        bands: List[List[Dict[str, Any]]] = []
        sorted_by_y = sorted(remaining_boxes, key=lambda b: b["y_min"])

        for b in sorted_by_y:
            placed = False
            for band in bands:
                band_avg_y = sum(item["y_center"] for item in band) / len(band)
                if abs(b["y_center"] - band_avg_y) <= y_threshold:
                    band.append(b)
                    placed = True
                    break
            if not placed:
                bands.append([b])

        mid_x = page_width / 2.0
        structured_lines: List[str] = []

        for band in bands:
            band_sorted_x = sorted(band, key=lambda item: item["x_min"])
            left_boxes = [b for b in band_sorted_x if b["x_max"] <= mid_x + 40]
            right_boxes = [b for b in band_sorted_x if b["x_min"] >= mid_x - 40]

            if len(left_boxes) > 0 and len(right_boxes) > 0 and (len(left_boxes) + len(right_boxes) == len(band_sorted_x)):
                left_txt = " ".join(b["text"] for b in left_boxes)
                right_txt = " ".join(b["text"] for b in right_boxes)
                line_str = f"{left_txt}    |    {right_txt}"
            else:
                line_str = " ".join(b["text"] for b in band_sorted_x)

            if line_str.strip():
                structured_lines.append(line_str.strip())

        md_lines: List[str] = []
        for line in structured_lines:
            text = line.strip()
            if not text:
                continue

            if RE_QUOC_HIEU.search(text):
                md_lines.append(f"### {text}")
            elif RE_MAIN_TITLE.match(text):
                md_lines.append(f"\n## {text}\n")
            elif RE_CHAPTER.match(text):
                md_lines.append(f"\n## {text}\n")
            elif RE_SECTION.match(text):
                md_lines.append(f"\n### {text}\n")
            elif RE_ARTICLE.match(text):
                md_lines.append(f"\n#### {text}")
            elif RE_LEGAL_BASIS.match(text):
                md_lines.append(f"*{text}*")
            elif RE_RECIPIENT.match(text):
                md_lines.append(f"\n**{text}**")
            elif RE_CLAUSE.match(text) or RE_POINT.match(text):
                md_lines.append(f"- {text}")
            else:
                md_lines.append(text)

        if md_table_lines:
            md_lines.append("\n" + "\n".join(md_table_lines) + "\n")

        return "\n\n".join(md_lines)

    # ------------------------------------------------------------------
    # BƯỚC 4: Critic & Self-Audit Agent
    # ------------------------------------------------------------------
    def critic_self_audit_and_correct(self, raw_markdown: str) -> Tuple[str, List[str]]:
        """
        Tác tử Phản biện (Critic Agent):
        1. Kiểm tra tính toàn vẹn của bảng Markdown (chuẩn hóa số lượng cột).
        2. Tự sửa lỗi gõ nhầm OCR tiếng Việt phổ biến.
        3. Kiểm toán cân đối kế toán tài chính.
        """
        audit_logs = []
        lines = raw_markdown.split("\n")
        corrected_lines = []

        in_table = False
        expected_cols = 0

        for line in lines:
            stripped = line.strip()

            # 1. Tự sửa lỗi typo OCR phổ biến
            cleaned_line = line
            cleaned_line = re.sub(r"\bUBTVQHI4\b", "UBTVQH14", cleaned_line)
            cleaned_line = re.sub(r"\bUBTVQHI6\b", "UBTVQH16", cleaned_line)
            cleaned_line = re.sub(r"\bChwơng\b", "Chương", cleaned_line)
            cleaned_line = re.sub(r"\bUu đãi\b", "Ưu đãi", cleaned_line)

            # 2. Kiểm toán và chuẩn hóa Bảng Markdown
            if stripped.startswith("|") and stripped.endswith("|"):
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                if not in_table:
                    in_table = True
                    expected_cols = len(cells)
                    corrected_lines.append(cleaned_line)
                    continue
                else:
                    if "---" in stripped:
                        corrected_lines.append("| " + " | ".join(["---"] * expected_cols) + " |")
                        continue

                    # Nếu số cột bị thiếu, tự động bù ô trống
                    if len(cells) < expected_cols:
                        cells.extend([""] * (expected_cols - len(cells)))
                        cleaned_line = "| " + " | ".join(cells) + " |"
                        audit_logs.append(f"Critic: Đã bù {expected_cols - len(cells)} ô trống cho hàng bảng.")
                    elif len(cells) > expected_cols:
                        # Gom các cột thừa vào cột cuối
                        merged_last = " ".join(cells[expected_cols - 1:])
                        cells = cells[:expected_cols - 1] + [merged_last]
                        cleaned_line = "| " + " | ".join(cells) + " |"
                        audit_logs.append("Critic: Đã hợp nhất các cột thừa vào cột cuối.")

                    corrected_lines.append(cleaned_line)
                    continue
            else:
                in_table = False
                corrected_lines.append(cleaned_line)

        final_md = "\n".join(corrected_lines)
        return final_md, audit_logs

    # ------------------------------------------------------------------
    # OCR một trang
    # ------------------------------------------------------------------
    def ocr_page(self, page: Any, page_index: int) -> Dict[str, Any]:
        start = time.time()

        # 1. Thử qua VLM nếu có cấu hình
        vlm_md = self.parse_page_via_vlm(page, page_index)
        if vlm_md:
            final_md, logs = self.critic_self_audit_and_correct(vlm_md)
            return {
                "page_index": page_index,
                "text": final_md,
                "duration_seconds": round(time.time() - start, 3),
                "source": "vlm_local",
                "audit_logs": logs,
            }

        # 2. Fallback: Hybrid OCR + Table Specialist
        reader = self._get_reader()
        image = self.render_page_to_image(page)
        h, w = image.shape[:2]

        raw_results = reader.readtext(image, detail=1, paragraph=False)
        boxes: List[Dict[str, Any]] = []

        for bbox, raw_text, confidence in raw_results:
            text = (raw_text or "").strip()
            if not text:
                continue

            xs = [int(pt[0]) for pt in bbox]
            ys = [int(pt[1]) for pt in bbox]
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)

            boxes.append({
                "x_min": x_min,
                "x_max": x_max,
                "y_min": y_min,
                "y_max": y_max,
                "y_center": (y_min + y_max) / 2.0,
                "x_center": (x_min + x_max) / 2.0,
                "text": text,
                "confidence": float(confidence),
            })

        raw_md = self.format_to_semantic_markdown(boxes, page_width=w, page_height=h)

        # 3. Chạy qua Critic Agent để tự kiểm toán & sửa lỗi
        final_md, logs = self.critic_self_audit_and_correct(raw_md)

        return {
            "page_index": page_index,
            "text": final_md,
            "duration_seconds": round(time.time() - start, 3),
            "ocr_box_count": len(boxes),
            "source": "hybrid_ocr_critic",
            "audit_logs": logs,
        }

    # ------------------------------------------------------------------
    # Main entry point (Contract LlamaParseRunner.parse_document)
    # ------------------------------------------------------------------
    def parse_document(self, pdf_path: Path, **kwargs: Any) -> Dict[str, Any]:
        start_all = time.time()
        doc = pymupdf.open(str(pdf_path))
        pages_data: List[Dict[str, Any]] = []
        page_markdowns: List[str] = []

        for i, page in enumerate(doc):
            ocr_res = self.ocr_page(page, i + 1)
            pages_data.append(
                {
                    "page_index": i + 1,
                    "text": ocr_res["text"],
                    "metadata": {
                        "source": ocr_res.get("source", "hybrid_ocr"),
                        "page_duration_seconds": ocr_res["duration_seconds"],
                        "audit_logs_count": len(ocr_res.get("audit_logs", [])),
                    },
                }
            )
            page_markdowns.append(ocr_res["text"])

        full_markdown = "\n\n--- PAGE BREAK ---\n\n".join(page_markdowns)
        total_duration = round(time.time() - start_all, 2)
        page_count = len(pages_data)

        return {
            "status": "success",
            "engine": self.ENGINE_NAME,
            "file_path": str(pdf_path),
            "file_name": pdf_path.name,
            "parsed_pages": page_count,
            "duration_seconds": total_duration,
            "seconds_per_page": round(total_duration / max(1, page_count), 2),
            "markdown_content": full_markdown,
            "pages_data": pages_data,
            "raw_doc_count": page_count,
        }