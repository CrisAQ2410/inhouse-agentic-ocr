# BỘ TIÊU CHÍ ĐÁNH GIÁ & HƯỚNG DẪN CHẤM ĐIỂM BASELINE PARSING TÀI LIỆU

Tài liệu này định nghĩa hệ thống chuẩn hóa để đánh giá chất lượng trích xuất (Document Parsing) của **LlamaParse API** và các giải pháp OCR/Document Parsing khác, lấy kết quả làm **mốc chuẩn (Baseline)** phục vụ việc xây dựng pipeline RAG, hỏi đáp văn bản hoặc trích xuất tri thức.

---

## I. Phân Loại 3 Nhóm Tài Liệu Thử Nghiệm

| Nhóm | Thư mục | Loại tài liệu | Đặc điểm cấu trúc & Thách thức parsing |
|---|---|---|---|
| **Nhóm 1** | `/1/` | **Văn bản QPPL & Hành chính** *(Nghị định, Nghị quyết, VBHN)* | Thể thức văn bản nhà nước chuẩn (Số hiệu, Ngày ban hành, Quốc hiệu - Tiêu ngữ, Điều/Khoản/Điểm, Chữ ký và dấu). Cần giữ đúng thứ tự phân cấp. |
| **Nhóm 2** | `/2/` | **Dự thảo, Đề án & Quy chế** *(Luật, Quyết định công bố thủ tục)* | Văn bản độ dài trung bình - lớn, kết hợp nội dung diễn giải với phụ lục bảng biểu danh mục nhiều cột, form mẫu hành chính. |
| **Nhóm 3** | `/3/` | **Báo cáo Tài chính Ngân hàng** *(BCTC MBB, VCB)* | Tài liệu dung lượng lớn (>50-80 trang), chứa bảng biểu số liệu phức tạp (Bảng CĐKT, KQKD, LCTT, Thuyết minh), số âm định dạng `(123)`, số lượng cột lớn, merge header. |

---

## II. 5 Tiêu Chí Đánh Giá Cốt Lõi (Core Criteria)

```
                       ┌────────────────────────────────────────────────────────┐
                       │           TỔNG ĐIỂM BASELINE (Thang 100)               │
                       └──────────────────────────┬─────────────────────────────┘
                                                  │
         ┌────────────────────┬───────────────────┼───────────────────┬────────────────────┐
         │                    │                   │                   │                    │
         ▼                    ▼                   ▼                   ▼                    ▼
   [C1: Cấu trúc]       [C2: Bảng biểu]     [C3: Toàn vẹn & OCR] [C4: Metadata & KV]  [C5: Hiệu năng]
   Trọng số: 20%        Trọng số: 30%       Trọng số: 25%        Trọng số: 15%        Trọng số: 10%
```

### 1. Tiêu chí C1: Cấu trúc & Phân cấp Văn bản (Structure & Hierarchy) - Trọng số 20%
- **Mục tiêu**: Giữ đúng tính toàn vẹn về mặt ngữ nghĩa và bố cục văn bản sau khi chuyển sang Markdown.
- **Yêu cầu kiểm tra**:
  - Nhận diện đúng các cấp tiêu đề: `# Tiêu đề chính`, `## Chương/Mục`, `### Điều`, `- Khoản/Điểm`.
  - Không làm xáo trộn thứ tự các đoạn văn khi trang có bố cục 2 cột hoặc có header/footer chèn ngang.
  - Phân tách trang (`--- PAGE BREAK ---`) rõ ràng, không nuốt trôi đoạn chuyển trang.

### 2. Tiêu chí C2: Độ chính xác & Toàn vẹn Bảng biểu (Table Extraction) - Trọng số 30%
- **Mục tiêu**: Đảm bảo bảng biểu được chuyển đổi sang chuẩn Markdown Table hoặc cấu trúc có thể truy vấn số liệu chính xác (đặc biệt quan trọng với Báo cáo Tài chính nhóm 3).
- **Yêu cầu kiểm tra**:
  - Số lượng cột và hàng khớp với bảng gốc trong PDF.
  - Xử lý đúng các ô gộp (merged cells / multi-level headers).
  - Không làm xê dịch số liệu sang cột khác; bảo toàn ký hiệu số âm `(xxx)` hoặc `-`.
  - Cột đơn vị tính (VND, triệu đồng, %) không bị mất.

### 3. Tiêu chí C3: Độ toàn vẹn Nội dung & OCR Tiếng Việt (Text Fidelity & Diacritics) - Trọng số 25%
- **Mục tiêu**: Đảm bảo văn bản trích xuất không bị mất từ, sai chữ, lỗi encoding tiếng Việt.
- **Yêu cầu kiểm tra**:
  - Giữ chuẩn Unicode tiếng Việt có dấu (hỏi, ngã, nặng, ư/ơ/ă/â/đ).
  - Không sinh ra "ký tự rác" (hallucinated OCR artifacts hoặc ký tự lạ ``).
  - Không bỏ sót đoạn văn, trích dẫn, hoặc ghi chú chân trang (footnotes).

### 4. Tiêu chí C4: Trích xuất Siêu dữ liệu & Thực thể Then chốt (Metadata & Key Entities) - Trọng số 15%
- **Mục tiêu**: Giữ lại các trường thông tin định danh phục vụ phân loại và trích xuất tự động.
- **Yêu cầu kiểm tra**:
  - *Văn bản pháp lý/hành chính*: Số ký hiệu (ví dụ `123/2026/VBHN-PL-VPQH`), ngày ký, nơi nhận, cơ quan ban hành, người ký.
  - *Báo cáo tài chính*: Niên độ/Quý kế toán, Tên công ty/ngân hàng, Tổng tài sản, Lợi nhuận sau thuế, Vốn chủ sở hữu.

### 5. Tiêu chí C5: Hiệu năng & Tối ưu Chi phí (Efficiency & Cost Optimization) - Trọng số 10%
- **Mục tiêu**: Đánh giá thời gian phản hồi và mức độ khả thi khi áp dụng ở quy mô lớn.
- **Yêu cầu kiểm tra**:
  - Thời gian xử lý trung bình trên mỗi trang (`seconds/page`).
  - Khả năng xử lý khi áp dụng cắt trang (slicing) để chỉ parse các trang mục tiêu.

---

## III. Rubric Chấm Điểm Chi Tiết (Thang điểm 1.0 - 5.0)

| Tiêu chí | 1 Điểm (Rất kém) | 3 Điểm (Trung bình) | 5 Điểm (Xuất sắc) |
|---|---|---|---|
| **C1: Cấu trúc** | Mất hoàn toàn cấu trúc, văn bản thành một khối text không ngắt dòng | Nhận diện được ngắt dòng nhưng mất cấp bậc Điều/Khoản, nhầm lẫn Header | Giữ hoàn hảo Markdown Heading (`#`, `##`, `###`), danh sách, phân đoạn chuẩn xác |
| **C2: Bảng biểu** | Bảng bị vỡ nát thành các dòng text rời rạc không đọc được | Bảng thành markdown table nhưng bị lệch một số cột hoặc mất header | Bảng Markdown hoàn chỉnh, chuẩn số cột/hàng, số liệu tài chính tuyệt đối chính xác |
| **C3: Tiếng Việt** | Lỗi font, mất dấu diện rộng, ký tự lạ xuất hiện nhiều | Nhận diện được tiếng Việt nhưng thỉnh thoảng lỗi ký tự đặc biệt hoặc sót từ | 100% tiếng Việt chuẩn Unicode, không mất chữ, không sai dấu |
| **C4: Metadata** | Không tìm thấy số hiệu văn bản / chỉ tiêu tài chính | Trích xuất được một phần siêu dữ liệu nhưng bị đứt đoạn | Trích xuất đầy đủ và chính xác toàn bộ siêu dữ liệu định danh |
| **C5: Hiệu năng** | Quá chậm (> 30s/trang) hoặc lỗi timeout | Tốc độ chấp nhận được (10 - 20s/trang) | Xử lý nhanh (< 5-8s/trang với LlamaParse cloud) |

---

## IV. Công Thức Tính Điểm Baseline (Thang 100)

$$\text{Điểm Baseline} = \left( C_1 \times 0.20 + C_2 \times 0.30 + C_3 \times 0.25 + C_4 \times 0.15 + C_5 \times 0.10 \right) \times 20$$

### Xếp loại Đánh giá:
- **`90 - 100 điểm`**: **Xuất sắc (A+)** - Vượt trội, sẵn sàng đưa vào Production RAG/Search.
- **`80 - 89 điểm`**: **Tốt / Đạt chuẩn Baseline (A)** - Đạt mốc chuẩn đáng tin cậy.
- **`70 - 79 điểm`**: **Khá (B)** - Cần bổ sung prompt hướng dẫn trích xuất (`parsing_instruction`).
- **`50 - 69 điểm`**: **Trung bình (C)** - Cần xử lý hậu kỳ (post-processing).
- **`< 50 điểm`**: **Không đạt (D)**.

---

## V. Chiến Lược Cắt Trang (Page Slicing) Cho Tài Liệu Dài

Để tối ưu hóa chi phí API và thời gian xử lý:
1. **Nhóm 1 (Văn bản QPPL)**: Chọn trang `1-5` (đầy đủ phần căn cứ, thẩm quyền và các điều khoản cốt lõi).
2. **Nhóm 2 (Đề án, Quyết định)**: Chọn trang `1-6` (thân quyết định + phụ lục bảng biểu mẫu đầu tiên).
3. **Nhóm 3 (BCTC Ngân hàng)**: Chọn trang `1-8` (bao gồm: Bảng Cân đối kế toán, Báo cáo KQKD, Báo cáo Lưu chuyển tiền tệ).

---

## VI. Hướng Dẫn So Sánh Với Các Giải Pháp Khác
Khi thử nghiệm các công cụ parsing khác trong tương lai (ví dụ: Docling, Nougat, Unstructured, Marker, PyPDF), chạy lại cùng bộ tiêu chí này trên cùng tập file đã cắt trang để so sánh độ chênh lệch so với **Baseline LlamaParse**.

## VII. Framework dang du?c th?c thi trong code

Phi�n b?n hi?n t?i c?a `src/metrics/master_evaluator.py` s? d?ng Master 4-Tier Framework:

- T1 Lexical: 15% � CER, word-level WER chu?n, character accuracy v� Word Jaccard ph? tr?.
- T2 Structural/Table: 30% � t�nh h?p l? Markdown, t�nh nh?t qu�n c?t; khi c� ground truth th� th�m row recall/precision, column recall v� positional cell exact accuracy.
- T3 Domain Rules: 25% � lu?t d?nh d?ng van b?n Vi?t Nam v� m?t s? ki?m tra nghi?p v? t�i ch�nh.
- T4 Visual/Semantic: 30% � `live_vlm` ch? khi c?u h�nh endpoint v� c� ?nh; n?u kh�ng, k?t qu? du?c d�nh d?u `heuristic` v� kh�ng du?c di?n gi?i l� VLM th?t.

Latency (`duration_seconds`, `seconds_per_page`) du?c b�o c�o ri�ng, chua c?ng v�o composite score. C�c m?c C1-C5 ? ph?n tr�n du?c gi? l?i nhu rubric d?nh hu?ng v� kh�ng ph?i c�ng th?c runtime hi?n t?i.
