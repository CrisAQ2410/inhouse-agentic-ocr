"""
Tier 1: Lexical & Character-Level Evaluation (Cổ Điển).
Calculates Normalized CER, WER, Character Accuracy against Ground Truth.
When document is a Pure Scanned PDF (no digital text layer), evaluates Lexical Density & Vietnamese Dictionary Validity.
"""
from typing import Dict, Any, List
import re

COMMON_VIETNAMESE_SYLLABLES = set([
    "cộng", "hòa", "xã", "hội", "chủ", "nghĩa", "việt", "nam", "độc", "lập", "tự", "do", "hạnh", "phúc",
    "chính", "phủ", "bộ", "thủ", "tướng", "nghị", "định", "thông", "tư", "quyết", "định", "luật",
    "điều", "khoản", "điểm", "căn", "cứ", "quy", "định", "chi", "tiết", "hướng", "dẫn", "thi", "hành",
    "ngày", "tháng", "năm", "hà", "nội", "số", "ban", "hành", "hiệu", "lực", "tổ", "chức", "cá", "nhân",
    "áp", "dụng", "phạm", "vi", "đối", "tượng", "trách", "nhiệm", "cơ", "quan", "nhà", "nước", "thực", "hiện",
    "báo", "cáo", "tài", "chính", "tài", "sản", "nguồn", "vốn", "tiền", "ngân", "hàng", "doanh", "thu"
])

def compute_levenshtein_distance(str1: str, str2: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    m, n = len(str1), len(str2)
    if m == 0: return n
    if n == 0: return m

    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1): dp[i][0] = i
    for j in range(n + 1): dp[0][j] = j

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if str1[i - 1] == str2[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,      # Deletion
                dp[i][j - 1] + 1,      # Insertion
                dp[i - 1][j - 1] + cost # Substitution
            )
    return dp[m][n]

def compute_word_edit_distance(words1: List[str], words2: List[str]) -> int:
    """Return word-level Levenshtein distance for standard WER."""
    m, n = len(words1), len(words2)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            old = dp[j]
            cost = 0 if words1[i - 1] == words2[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = old
    return dp[n]

def normalize_text_for_ocr_eval(text: str) -> str:
    """
    Chuẩn hóa văn bản trước khi so sánh CER:
    - Loại bỏ các ký tự cú pháp Markdown (|, #, *, ---, PAGE BREAK).
    - Chuẩn hóa khoảng trắng liên tục.
    """
    t = re.sub(r"--- PAGE BREAK ---", " ", text)
    t = re.sub(r"[#\|\*`_~]", " ", t)
    t = re.sub(r"\s*-\s*-\s*-\s*", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()

def evaluate_tier1_lexical(
    hypothesis_text: str,
    reference_text: str = ""
) -> Dict[str, Any]:
    """
    Evaluate Tier 1 Lexical Metrics against Ground Truth.
    - If valid reference ground truth is provided: Computes Normalized CER, WER, Character Accuracy.
    - If scanned document without text layer: Computes Lexical Coherence & Dictionary Word Ratio.
    """
    hypo_clean = normalize_text_for_ocr_eval(hypothesis_text)
    total_chars = len(hypo_clean)
    words = hypo_clean.lower().split()
    total_words = len(words)

    # Check if reference text is real body text (not just a 100-char signature stamp)
    has_valid_gt = bool(reference_text and len(reference_text.strip()) > 250)

    if has_valid_gt:
        ref_clean = normalize_text_for_ocr_eval(reference_text)
        
        # Levenshtein character distance on normalized text
        dist = compute_levenshtein_distance(hypo_clean, ref_clean)
        cer = dist / max(1, len(ref_clean))
        
        # Character Edit Similarity (0 - 100)
        char_accuracy = max(0.0, 1.0 - min(1.0, cer)) * 100.0
        
        # Standard word-level WER
        wer = round(compute_word_edit_distance(ref_clean.lower().split(), words) / max(1, len(ref_clean.split())), 4)
        word_accuracy = max(0.0, 1.0 - min(1.0, wer)) * 100.0
        
        score_100 = round(char_accuracy * 0.6 + word_accuracy * 0.4, 2)
    else:
        # Document is a Pure Scanned PDF without text layer Ground Truth:
        # Evaluate Vietnamese Lexical Validity and Character Readability
        if total_words > 0:
            valid_vi_words = sum(1 for w in words if w in COMMON_VIETNAMESE_SYLLABLES or re.match(r"^[a-zà-ỹ0-9\.\,\:\-\(\)]+$", w))
            lexical_ratio = (valid_vi_words / total_words) * 100.0
            
            # Penalize garbage OCR strings (too many special chars)
            clean_char_ratio = len(re.findall(r"[a-zA-Z0-9à-ỹÀ-Ỹ\s\.\,\:\-]", hypo_clean)) / max(1, total_chars) * 100.0
            
            # Continuous score for scanned text readability (70 - 90%)
            score_100 = round(lexical_ratio * 0.6 + clean_char_ratio * 0.4, 2)
            cer = round(1.0 - (score_100 / 100.0), 4)
            wer = cer
            char_accuracy = score_100
        else:
            score_100 = 0.0
            cer = 1.0
            wer = 1.0
            char_accuracy = 0.0

    return {
        "tier": "Tier 1: Lexical & Character-Level",
        "has_valid_ground_truth": has_valid_gt,
        "total_characters": total_chars,
        "total_words": total_words,
        "cer": round(cer, 4),
        "wer": round(wer, 4),
        "char_accuracy_pct": round(char_accuracy, 2),
        "tier1_score_100": score_100
    }
