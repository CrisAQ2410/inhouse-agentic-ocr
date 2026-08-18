"""
Master 4-Tier Document AI Evaluator.
Unifies Tier 1 (Lexical - 30%), Tier 2 (Structural/Tables - 35%), Tier 3 (Domain Rules - 15%), and Tier 4 (VLM Judge - 20%).
"""
from typing import Dict, Any, Optional
from pathlib import Path

from src.metrics.tier1_lexical import evaluate_tier1_lexical
from src.metrics.tier2_structural import evaluate_tier2_structural
from src.metrics.tier3_domain_rules import evaluate_tier3_domain_rules
from src.metrics.tier4_vlm_judge import evaluate_tier4_vlm

# Trọng số Chuẩn của 4 Tầng Đánh Giá (Khắt khe & Tập trung vào Ground Truth thực tế)
DEFAULT_TIER_WEIGHTS = {
    "tier1_lexical": 0.30,      # 30% - Ký tự & Từ vựng (CER / WER thực tế)
    "tier2_structural": 0.35,   # 35% - Bảng biểu & Số liệu kế toán thực tế
    "tier3_domain_rules": 0.15, # 15% - Ràng buộc thể thức VN & Cân đối BCTC
    "tier4_vlm_judge": 0.20     # 20% - Thị giác ngữ nghĩa VLM Judge
}

# Alias backwards compatibility
TIER_WEIGHTS = DEFAULT_TIER_WEIGHTS

# Trọng số Chuyên Biệt cho Nhóm 1 (Văn bản QPPL thuần text)
LEGAL_TEXT_WEIGHTS = {
    "tier1_lexical": 0.45,      # 45% - Độ chính xác từng ký tự pháp lý
    "tier2_structural": 0.15,   # 15% - Bố cục văn bản
    "tier3_domain_rules": 0.20, # 20% - Thể thức Quốc hiệu, Điều khoản
    "tier4_vlm_judge": 0.20     # 20% - Thứ tự đọc tự nhiên
}

class Master4TierEvaluator:
    """
    Evaluates document parsing across all 4 tiers with balanced strict weights.
    """

    @staticmethod
    def evaluate(
        markdown_text: str,
        group_id: str = "1",
        reference_text: str = "",
        gt_table_markdown: Optional[str] = None,
        image_path: Optional[Path] = None,
        duration_seconds: float = 0.0,
        page_count: int = 1
    ) -> Dict[str, Any]:
        # 1. Tier 1: Lexical (Normalized CER/WER vs Ground Truth Text)
        t1 = evaluate_tier1_lexical(markdown_text, reference_text=reference_text)
        
        # 2. Tier 2: Structural / Tables (vs Ground Truth Table Matrix)
        t2 = evaluate_tier2_structural(markdown_text, group_id=group_id, gt_table_markdown=gt_table_markdown)
        
        # 3. Tier 3: Domain Rules
        t3 = evaluate_tier3_domain_rules(markdown_text, group_id=group_id)
        
        # 4. Tier 4: VLM Judge
        t4 = evaluate_tier4_vlm(markdown_text, image_path=image_path, group_id=group_id)

        # Dynamic Weights based on Document Group
        weights = LEGAL_TEXT_WEIGHTS if group_id == "1" else DEFAULT_TIER_WEIGHTS

        # Composite Score (0 - 100)
        composite_score = (
            t1["tier1_score_100"] * weights["tier1_lexical"] +
            t2["tier2_score_100"] * weights["tier2_structural"] +
            t3["tier3_score_100"] * weights["tier3_domain_rules"] +
            t4["tier4_score_100"] * weights["tier4_vlm_judge"]
        )

        sec_per_page = round(duration_seconds / max(1, page_count), 2)

        return {
            "composite_score_100": round(composite_score, 2),
            "tier1_lexical": t1,
            "tier2_structural": t2,
            "tier3_domain_rules": t3,
            "tier4_vlm_judge": t4,
            "applied_weights": weights,
            "latency_stats": {
                "duration_seconds": duration_seconds,
                "seconds_per_page": sec_per_page
            },
            "radar_axes": {
                "Lexical_Fidelity": t1["tier1_score_100"],
                "Structural_Tables": t2["tier2_score_100"],
                "Domain_Compliance": t3["tier3_score_100"],
                "Visual_Semantic": t4["tier4_score_100"]
            }
        }
