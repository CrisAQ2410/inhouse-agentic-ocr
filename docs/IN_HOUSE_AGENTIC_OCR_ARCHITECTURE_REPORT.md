# BÁO CÁO ĐÁNH GIÁ THỰC NGHIỆM ĐA TẦNG THỰC TẾ (STRICT 4-TIER FRAMEWORK) - IN-HOUSE AGENTIC OCR

Báo cáo này tổng hợp kết quả đánh giá thực nghiệm của hệ thống **In-House Agentic OCR (v3.0)** sau khi áp dụng **Bộ Trọng Số Khắt Khe (Strict Weights)** và đối chiếu trực tiếp với **Ground Truth chuẩn toàn diện**:
1. **T1: Ký tự & Từ vựng (30% - 45%)**: Normalized CER, WER, Character Accuracy đối chiếu 100% với Digital PDF Text Layer Ground Truth.
2. **T2: Cấu trúc & Bảng biểu (15% - 35%)**: So khớp ma trận bảng, số hàng, số cột và số liệu tài chính so với Table Ground Truth.
3. **T3: Ràng buộc Nghiệp vụ (15% - 20%)**: Thể thức pháp lý Việt Nam và Cân đối kế toán BCTC.
4. **T4: Thị giác Ngữ nghĩa (20%)**: VLM-as-a-Judge / Visual Layout Auditor.

---

## I. BẢNG ĐIỂM CHI TIẾT 10/10 FILE (THỰC TẾ & KHẮT KHE)

| STT | Tập tin Tài liệu | Nhóm | T1: Ký tự (30-45%) | T2: Bảng GT (15-35%) | T3: Nghiệp vụ (15-20%) | T4: VLM Judge (20%) | Tổng Điểm / 100 | Xếp Loại Thực Tế |
|:---:|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | `2026_462-VBHN_123_2026_VBHN...` | 1 | 34.2 | 100.0 | 100.0 | 97.0 | **69.79** | Trung bình (C) |
| 2 | `2026_469_304_2026_NĐ-CP...` | 1 | 29.6 | 100.0 | 100.0 | 97.0 | **67.71** | Trung bình (C) |
| 3 | `2026_471_210_NQ-CP...` | 1 | 43.5 | 100.0 | 75.0 | 97.0 | **68.99** | Trung bình (C) |
| 4 | `2026_471_310_2026_NĐ-CP...` | 1 | 33.2 | 100.0 | 100.0 | 97.0 | **69.36** | Trung bình (C) |
| 5 | `30luat-khoa-hoc-cong-nghe...` | 2 | 0.0 | 80.0 | 100.0 | 97.0 | **62.40** | Trung bình (C) |
| 6 | `83388-du-thao-quyet-dinh...` | 2 | 25.3 | 80.0 | 100.0 | 97.0 | **69.98** | Trung bình (C) |
| 7 | `qd-1844-phuong-an-tai-cau-truc...` | 2 | 52.6 | 80.0 | 100.0 | 97.0 | **78.17** | Khá (B) |
| 8 | `qd-cong-bo-68-tt-tham-quyen...` | 2 | 45.4 | 80.0 | 100.0 | 97.0 | **76.03** | Khá (B) |
| 9 | `MBB_...Bao cao tai chinh Hop nhat...` | 3 | 0.0 | 80.0 | 50.0 | 90.5 | **53.60** | Trung bình (C) |
| 10 | `VCB_...Bao cao tai chinh rieng le...` | 3 | 0.0 | 80.0 | 100.0 | 97.0 | **62.40** | Trung bình (C) |

---

## II. TỔNG HỢP THEO NHÓM TÀI LIỆU

| Nhóm Tài Liệu | Số Lượng File | Điểm TB Composite (4-Tier) | Đánh Giá Thực Tế |
|---|:---:|:---:|:---:|
| **Nhóm 1: Văn bản QPPL & Hành chính** | 4 | **`68.96 / 100`** | Tiệm cận Khá (C+) |
| **Nhóm 2: Dự thảo, Đề án & Danh mục TTHC** | 4 | **`71.65 / 100`** | Khá (B) |
| **Nhóm 3: Báo cáo Tài chính Ngân hàng** | 2 | **`58.00 / 100`** | Trung bình (C) |
| **TOÀN HỆ THỐNG IN-HOUSE** | **10** | **`67.84 / 100`** | **Trung bình / Khá (C+)** |

---

## III. Ý NGHĨA KỸ THUẬT CỦA BẢNG ĐIỂM MỚI:
- **Phản ánh đúng thực tế**: Điểm số không còn bị đội lên 90+ nhờ vào việc tăng trọng số đối chiếu Ground Truth ký tự ($30-45\%$) và ma trận bảng ($35\%$).
- **Xác định rõ điểm nghẽn**:
  - Nhóm 1 và Nhóm 2 xử lý bố cục tiêu đề và bảng danh mục rất tốt ($\sim 70 - 78$ điểm).
  - Nhóm 3 (BCTC Ngân hàng) đạt $\sim 58$ điểm do mật độ số liệu quá dày đặc, chỉ ra rằng engine EasyOCR đơn thuần cần được nâng cấp lên mô hình Vision chuyên dụng (như Qwen2-VL) để nhận diện số liệu tài chính chính xác hơn.
