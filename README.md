# LlamaParse Baseline Benchmark & Document Evaluation Suite

Dự án đánh giá chất lượng trích xuất tài liệu (Document Parsing) bằng **LlamaParse API**, phục vụ làm mốc chuẩn (**Baseline**) cho 3 nhóm tài liệu mẫu trong các thư mục `1/`, `2/`, `3/`.

---

## 📂 Cấu Trúc Dự Án

```
llama/
├── 1/                        # Thư mục chứa tài liệu Nhóm 1 (Văn bản QPPL & Hành chính)
├── 2/                        # Thư mục chứa tài liệu Nhóm 2 (Dự thảo, Đề án, Luật)
├── 3/                        # Thư mục chứa tài liệu Nhóm 3 (Báo cáo Tài chính MBB, VCB)
├── src/
│   ├── splitter.py           # Module cắt trang (Page Slicing & Chunking)
│   ├── parser.py             # Client kết nối LlamaParse API + Fallback
│   ├── evaluator.py          # Động cơ đánh giá theo 5 tiêu chí Baseline
│   ├── metrics.py            # Hàm tính toán chỉ số định lượng
│   └── reporter.py           # Xuất báo cáo tổng hợp Markdown & JSON
├── docs/
│   └── EVALUATION_CRITERIA.md# Tài liệu chi tiết Bộ Tiêu chí & Hướng dẫn Chấm điểm
├── config.py                 # Cấu hình dự án (đường dẫn, nhóm tài liệu)
├── run_pipeline.py           # CLI runner chính
├── requirements.txt          # Danh sách thư viện phụ thuộc
├── .env.example              # Mẫu cấu hình API key
└── outputs/                  # Thư mục lưu kết quả parse & báo cáo
    ├── 1/                    # Kết quả parse nhóm 1
    ├── 2/                    # Kết quả parse nhóm 2
    ├── 3/                    # Kết quả parse nhóm 3
    ├── split_cache/          # Các file PDF đã được cắt trang
    └── reports/
        ├── baseline_report.md# Báo cáo đánh giá tổng hợp Baseline
        └── baseline_report.json
```

---

## 🚀 Hướng Dẫn Nhanh

### 1. Thiết lập API Key
Tạo file `.env` từ `.env.example` và điền API key Llama Cloud của bạn:
```bash
# Trong file .env
LLAMA_CLOUD_API_KEY=llx-your-actual-api-key
```
*(Nếu chưa có key, hệ thống sẽ tự động chuyển sang chế độ Local Fallback để bạn kiểm thử luồng cắt trang và chấm điểm).*

### 2. Chạy Đánh Giá Baseline

#### Chạy toàn bộ 3 nhóm tài liệu mẫu:
```bash
python run_pipeline.py
```

#### Chạy thử nghiệm chỉ với Nhóm 3 (BCTC) và cắt 5 trang đầu:
```bash
python run_pipeline.py --groups 3 --pages 1-5 --max-files 1
```

#### Chạy với API key trực tiếp qua CLI:
```bash
python run_pipeline.py --api-key llx-xxxxxx --max-files 2
```

---

## 📊 5 Tiêu Chí Đánh Giá Baseline

| STT | Tiêu chí | Trọng số | Trọng tâm kiểm tra |
|---|---|---|---|
| **C1** | **Cấu trúc & Phân cấp (Structure & Hierarchy)** | **20%** | Nhận diện Heading Điều/Khoản, Mục, ngắt dòng, phân trang |
| **C2** | **Độ chính xác Bảng biểu (Table Extraction)** | **30%** | Bảng Markdown đầy đủ số hàng/cột, không xô lệch số liệu BCTC |
| **C3** | **Độ toàn vẹn & Tiếng Việt (Text Fidelity)** | **25%** | Giữ chuẩn Unicode tiếng Việt có dấu, không sinh ký tự rác |
| **C4** | **Trích xuất Metadata & KV (Key Entities)** | **15%** | Nhận diện số hiệu văn bản, ngày ban hành, chỉ tiêu tài chính |
| **C5** | **Hiệu năng & Tối ưu (Efficiency & Latency)** | **10%** | Thời gian xử lý / trang (`seconds/page`) |

> Chi tiết công thức tính điểm và rubric 1-5 sao xem tại: [`docs/EVALUATION_CRITERIA.md`](docs/EVALUATION_CRITERIA.md).

---

## ✂️ Tính Năng Cắt Trang (Page Slicing)
Vì tài liệu có thể dài hàng chục trang (ví dụ BCTC MBB 61 trang, Luật KH&CN 52 trang):
- **Cắt theo dải trang linh hoạt**: ví dụ `--pages 1-3`, `--pages 1-8`, `--pages 1,3,5`.
- **Tự động lưu cache file PDF đã cắt**: tại `outputs/split_cache/` để tái sử dụng và tiết kiệm quota gọi API.

## ��nh gi� Ground Truth t? GitHub

Ch?y benchmark demo v?i ground truth v� prediction du?c cung c?p b?i MORE/OmniDocBench:

```powershell
python run_external_benchmark.py --dataset all
```

K?t qu? du?c luu t?i `outputs/reports/external_dataset_report.json`. Runner t�nh NED d?a tr�n Levenshtein cho text v� b? metric b?ng g?m HTML normalized edit similarity, cell exact accuracy, row precision/recall v� column recall. `teds_compatible_score_pct` l� di?m tuong th�ch d? ki?m tra cell/structure; chua ph?i tri?n khai TEDS tree-edit-distance ch�nh th?c.
