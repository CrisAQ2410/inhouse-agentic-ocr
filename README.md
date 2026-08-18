# 🦙 In-House Agentic OCR & Document AI Studio

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Architecture: Agentic OCR](https://img.shields.io/badge/Architecture-Agentic%20OCR%20v3.0-purple.svg)]()

Hệ thống **In-House Agentic OCR & Document Intelligence** xây dựng theo kiến trúc tác tử đa tầng (Agentic OCR Workflow) kế thừa nguyên lý của **LlamaParse**, tích hợp **Web Studio Side-by-Side Dual-Pane UI** và bộ khung đánh giá độc lập **Master 4-Tier Evaluation Suite** trên các bộ dữ liệu benchmark chuẩn quốc tế từ GitHub.

---

## 🌟 Tính Năng Nổi Bật

### 1. 🖥️ LlamaParse Web Studio (Giao diện Side-by-Side 1:1)
- **Split-Screen Studio**: Khung bên trái hiển thị trang PDF gốc chất lượng cao; Khung bên phải hiển thị kết quả bóc tách đa chế độ (**Markdown**, **Plaintext**, **JSON Structure**, **Tables-Only**, **Code**).
- **Trình điều khiển trang trực quan**: Lật trang `< 1 of N >`, nhập trang trực tiếp, thanh **Page Thumbnails** xem trước danh sách tất cả các trang, bộ công cụ thu phóng Zoom ($40\% - 250\%$), xoay trang $90^\circ$.
- **Kéo thả / Upload linh hoạt**: Hỗ trợ mọi định dạng PDF, PNG, JPG, WEBP trực tiếp từ máy tính.
- **Chuyển đổi Engine**: Linh hoạt chuyển giữa `⚡ In-House Agentic OCR v3.0 (Local Offline)` và `☁️ LlamaParse Cloud API`.
- **Xuất dữ liệu 1-Click**: Nút Copy to Clipboard và Download file `.md`, `.json`.

### 2. 🧠 Kiến Trúc In-House Agentic OCR (v3.0)
Hệ thống xử lý tài liệu 5 tầng tối ưu chuyên biệt cho văn bản tiếng Việt & Báo cáo tài chính:
1. **Hybrid Router**: Tự động chuyển đổi giữa VLM API (Qwen2-VL, vLLM) và Local OCR Engine (CPU/GPU Offline).
2. **2-Column Reading Order**: Nhận diện bố cục 2 cột (Quốc hiệu / Tiêu ngữ vs Cơ quan ban hành), tự động sắp xếp lại trật tự đọc tự nhiên.
3. **Table Specialist**: OpenCV Morphology phát hiện ma trận ô bảng biểu, bảo toàn số âm kế toán trong ngoặc `(16.662.881)` và mã chỉ tiêu tài chính.
4. **Semantic Legal Parser**: Phân cấp cấu trúc Markdown `# TÊN VĂN BẢN`, `## CHƯƠNG`, `#### Điều`, `Khoản`, `Điểm` phục vụ tối ưu cho RAG / Vector Embedding.
5. **Critic & Self-Audit Agent**: Tác tử tự động kiểm toán, chuẩn hóa số cột của bảng biểu và sửa lỗi chính tả OCR tiếng Việt phổ biến.

### 3. 📊 Khung Đánh Giá Chuẩn Hóa (Master 4-Tier Evaluation Suite)
Hệ thống đo lường chất lượng OCR độc lập qua 4 tầng chỉ số:
- **Tier 1 (Lexical Accuracy - 30-45%)**: Đo lường độ chính xác ký tự qua khoảng cách Levenshtein (CER) và từ (WER) đối chiếu trực tiếp với Ground Truth.
- **Tier 2 (Structural & Table TEDS - 15-35%)**: So khớp cấu trúc cây bảng HTML/Markdown và ma trận ô số liệu thực tế.
- **Tier 3 (Domain Rules - 15-20%)**: Kiểm tra tính hợp thức của văn bản pháp luật Việt Nam (Quốc hiệu, Tiêu ngữ, Điều, Khoản, Điểm) hoặc tính cân bằng của Báo cáo tài chính ($A = P + E$).
- **Tier 4 (Multimodal VLM Judge - 20%)**: Sử dụng mô hình thị giác đánh giá độ trung thực và trật tự đọc trực quan.

---

## 📂 Cấu Trúc Dự Án

```
inhouse-agentic-ocr/
├── app.py                       # FastAPI Web Server phục vụ Web Studio
├── static/                      # Giao diện LlamaParse Studio UI
│   ├── index.html               # Trang giao diện chính (Dark Luxury)
│   ├── css/
│   │   └── style.css            # Stylesheet Dual-Pane, Thumbnails, Glassmorphism
│   └── js/
│       └── app.js               # Client controller điều khiển upload & render
├── src/                         # Mã nguồn cốt lõi
│   ├── ocr_agent.py             # In-House Agentic OCR Core v3.0
│   ├── parser.py                # LlamaParse Cloud API Client + Fallback
│   ├── evaluator.py             # Bộ đánh giá nạp Ground Truth GitHub
│   ├── splitter.py              # Xử lý & cắt trang PDF
│   ├── reporter.py              # Xuất báo cáo Markdown & JSON
│   └── metrics/                 # Bộ khung đánh giá 4 tầng (Master 4-Tier)
│       ├── tier1_lexical.py     # CER, WER, Character Accuracy
│       ├── tier2_structural.py  # Table TEDS & Numerical Cell Match
│       ├── tier3_domain_rules.py# Thể thức QPPL & BCTC Balance
│       ├── tier4_vlm_judge.py   # Visual LLM-as-a-Judge
│       └── master_evaluator.py  # Bộ tổng hợp điểm Composite Radar
├── docs/                        # Tài liệu kiến trúc & tiêu chí đánh giá
├── config.py                    # Cấu hình tập trung
├── run_pipeline.py              # CLI runner đánh giá tổng thể
├── run_external_benchmark.py    # Script chạy benchmark 100% trên GitHub GT
├── requirements.txt             # Danh sách thư viện phụ thuộc
├── .env.example                 # File mẫu cấu hình biến môi trường
└── .gitignore                   # Loại trừ các file dữ liệu nặng & cache
```

---

## 🚀 Hướng Dẫn Cài Đặt & Chạy Ứng Dụng

### 1. Cài Đặt Môi Trường

```bash
# Clone repository
git clone https://github.com/CrisAQ2410/inhouse-agentic-ocr.git
cd inhouse-agentic-ocr

# Cài đặt các thư viện phụ thuộc
pip install -r requirements.txt
```

### 2. Cấu Hình API Key (Tùy Chọn)
Tạo file `.env` từ `.env.example` nếu bạn muốn sử dụng thêm LlamaParse Cloud API:
```bash
cp .env.example .env
```
*(Nếu không có API Key, hệ thống mặc định chạy 100% Offline trên In-House Agentic OCR v3.0 hoàn toàn miễn phí).*

---

## 🖥️ Khởi Chạy Web Studio

Chạy lệnh sau để khởi động ứng dụng Web Studio trên máy tính:
```bash
python app.py
```
Mở trình duyệt web và truy cập vào: **`http://localhost:8000`**

---

## 💻 Chạy Đánh Giá Qua Dòng Lệnh (CLI)

### 1. Chạy đánh giá trên dữ liệu benchmark chuẩn GitHub:
```bash
python run_external_benchmark.py
```

### 2. Chạy pipeline đánh giá theo từng nhóm tài liệu:
```bash
# Chạy đánh giá bằng In-House Agentic OCR
python run_pipeline.py --engine inhouse --groups 1 2 3

# Chạy đánh giá bằng LlamaParse Cloud API
python run_pipeline.py --engine llamaparse --groups 1 2 3
```

---

## 📄 Giấy Phép
Dự án được phân phối dưới giấy phép **MIT License**.
