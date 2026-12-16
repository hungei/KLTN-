"""
Advisor Intelligence Layer (v2.0):
Nâng cấp năng lực suy luận, tư vấn đa ý định, ước tính hiệu năng thực tế (FPS/Render/AI),
lộ trình nâng cấp phần cứng (Future-Proofing), tính trả góp 0% và gợi ý bước tiếp theo (Next Best Actions)
cho hệ thống GraphRAG Multi-Agent PC Advisor.
"""
from __future__ import annotations

import re
from typing import Dict, Any, List, Optional


# ---------------------------------------------------------------------------
# 1. Chuẩn hóa tiếng lóng & viết tắt phần cứng tiếng Việt
# ---------------------------------------------------------------------------

SLANG_NORMALIZATION_MAP = [
    (r"\b(\d+(?:[.,]\d+)?)\s*củ(?:\s*khoai)?\b", r"\1 triệu"),
    (r"\b(\d+(?:[.,]\d+)?)\s*tr\b", r"\1 triệu"),
    (r"\blol\b", "League of Legends (Esport 1080p)"),
    (r"\bval\b", "Valorant (Esport 1080p)"),
    (r"\bfco\b|\bfo4\b|\bfc\s*online\b", "FC Online (Esport 1080p)"),
    (r"\bcomfyui\b|\bstable\s*diffusion\b|\bllm\b|\bollama\b", "AI / Deep Learning (NVIDIA CUDA VRAM cao)"),
]


def normalize_hardware_slang(query: str) -> str:
    """Chuẩn hóa nhẹ tiếng lóng ngân sách & thuật ngữ phần cứng tiếng Việt (không làm hỏng tên model)."""
    if not query:
        return ""
    res = query
    for pat, repl in SLANG_NORMALIZATION_MAP[:2]:
        res = re.sub(pat, repl, res, flags=re.IGNORECASE)
    return res


# ---------------------------------------------------------------------------
# 2. Phát hiện ý định phụ trong câu hỏi đa ý (Multi-Intent Compound Queries)
# ---------------------------------------------------------------------------

def detect_secondary_intents(query: str, primary_intent: str) -> List[str]:
    """
    Phát hiện các câu hỏi phụ đi kèm trong câu hỏi chính (ví dụ: vừa build PC vừa hỏi trả góp 0% / bảo hành / giao hàng).
    Không kích hoạt nếu primary_intent đã là store_policy, greeting, out_of_scope, clarification_needed.
    """
    if primary_intent in ("store_policy", "conversational_rag", "greeting", "out_of_scope", "clarification_needed", "email_quote", "security_block"):
        return []
    q = (query or "").lower()
    secondary: List[str] = []

    if any(k in q for k in ["trả góp", "tra gop", "góp 0%", "gop 0%", "mỗi tháng đóng", "thẻ tín dụng"]):
        secondary.append("installment")
    if any(k in q for k in ["bảo hành", "bao hanh", "đổi trả", "doi tra", "1 đổi 1", "lỗi đổi"]):
        secondary.append("warranty")
    if any(k in q for k in ["giao hàng", "giao hang", "ship", "vận chuyển", "hỏa tốc", "freeship"]):
        secondary.append("shipping")
    if any(k in q for k in ["sepay", "vietqr", "chuyển khoản", "thanh toán"]):
        secondary.append("payment")

    return secondary


def format_secondary_policy_appendix(
    secondary_intents: List[str],
    total_price_vnd: int = 0
) -> str:
    """Sinh phụ lục giải đáp tức thì các câu hỏi phụ đi kèm (kèm bảng tính trả góp 0% chính xác nếu có tổng tiền)."""
    if not secondary_intents:
        return ""

    blocks: List[str] = ["\n---\n**Thông tin bổ sung bạn hỏi kèm:**"]

    if "installment" in secondary_intents:
        if total_price_vnd and total_price_vnd >= 3_000_000:
            m6 = int(round(total_price_vnd / 6))
            m12 = int(round(total_price_vnd / 12))
            blocks.append(
                f"- **Trả góp 0% lãi suất** *(ước tính theo mức {total_price_vnd:,} VNĐ)*: "
                f"Kỳ hạn **6 tháng** ≈ `{m6:,} VNĐ/tháng` | Kỳ hạn **12 tháng** ≈ `{m12:,} VNĐ/tháng` "
                f"(hỗ trợ thẻ tín dụng Visa/Mastercard/JCB hoặc CCCD duyệt nhanh trong 15 phút)."
            )
        else:
            blocks.append(
                "- **Trả góp 0% lãi suất**: Áp dụng cho đơn hàng từ **3.000.000 VNĐ** trở lên qua thẻ tín dụng (kỳ hạn 3/6/9/12 tháng) hoặc hồ sơ CCCD."
            )

    if "warranty" in secondary_intents:
        blocks.append(
            "- **Bảo hành chính hãng**: Lỗi **1 đổi 1 trong 30 ngày** đầu tiên, bảo hành linh kiện tiêu chuẩn **24–36 tháng** theo hãng, miễn phí vệ sinh & tra keo tản nhiệt trọn đời tại AI Build."
        )

    if "shipping" in secondary_intents:
        blocks.append(
            "- **Giao hàng & Lắp ráp**: Miễn phí lắp ráp + đi dây gọn + cài đặt cơ bản; **Freeship toàn quốc** cho đơn từ 2.000.000 VNĐ và giao hỏa tốc 2h nội thành HN/TP.HCM."
        )

    if "payment" in secondary_intents:
        blocks.append(
            "- **Thanh toán SePay VietQR**: Quét mã QR tự động xác nhận đơn trong **3–5 giây**, hỗ trợ xuất hóa đơn điện tử VAT đầy đủ."
        )

    return "\n".join(blocks)


# ---------------------------------------------------------------------------
# 3. Ước tính hiệu năng thực tế (FPS / Render / AI) & Lộ trình nâng cấp
# ---------------------------------------------------------------------------

def _estimate_gpu_tier(gpu_name: str) -> Dict[str, Any]:
    g = (gpu_name or "").lower()
    if any(k in g for k in ["4090", "5090", "5080"]):
        return {"tier": "Flagship 4K / AI Workstation", "fps_1080": "240–400+ FPS", "fps_2k": "160–240 FPS", "fps_4k": "90–140 FPS", "tdp": 450, "ai_note": "Chạy mượt LLM 14B–32B (Q4) & Render 3D/Blender cực nhanh"}
    if any(k in g for k in ["4080", "7900 xtx", "5070 ti"]):
        return {"tier": "Ultra 4K / Pro Render", "fps_1080": "220–360+ FPS", "fps_2k": "140–200 FPS", "fps_4k": "75–110 FPS", "tdp": 320, "ai_note": "16GB+ VRAM xử lý tốt Blender, Unreal 5 & Stable Diffusion XL"}
    if any(k in g for k in ["4070 ti", "4070 super", "7900 xt", "5070"]):
        return {"tier": "High-End 2K 1440p", "fps_1080": "180–300+ FPS", "fps_2k": "110–165 FPS", "fps_4k": "60–85 FPS", "tdp": 250, "ai_note": "Tối ưu gaming 2K Max Setting & AI/Render bán chuyên"}
    if any(k in g for k in ["4070", "7800 xt", "7700 xt", "3080"]):
        return {"tier": "Sweet-Spot 2K 1440p", "fps_1080": "160–260+ FPS", "fps_2k": "90–140 FPS", "fps_4k": "50–70 FPS", "tdp": 215, "ai_note": "12GB+ VRAM mượt mà gaming 2K & dựng phim 4K Premiere/DaVinci"}
    if any(k in g for k in ["4060 ti", "6750", "6700 xt", "3070"]):
        return {"tier": "Upper-Mid 1080p / 2K", "fps_1080": "130–240 FPS", "fps_2k": "75–110 FPS", "fps_4k": "40–55 FPS", "tdp": 165, "ai_note": "Hỗ trợ DLSS 3 Frame Gen / NVENC AV1 tối ưu livestream & edit"}
    if any(k in g for k in ["4060", "3060 ti", "7600", "6650"]):
        return {"tier": "Mainstream 1080p High/Ultra", "fps_1080": "110–220 FPS (Esport 250+)", "fps_2k": "60–85 FPS", "fps_4k": "30–45 FPS", "tdp": 130, "ai_note": "Cân tốt toàn bộ game 1080p AAA + stream OBS mượt"}
    if any(k in g for k in ["3060", "6600", "2060"]):
        return {"tier": "Entry-Mid 1080p", "fps_1080": "85–160 FPS (Esport 200+)", "fps_2k": "45–65 FPS", "fps_4k": "Không khuyến nghị", "tdp": 150, "ai_note": "Bản RTX 3060 12GB đặc biệt tốt cho AI/Blender phân khúc tiết kiệm"}
    if any(k in g for k in ["3050", "1660", "1650", "6500"]):
        return {"tier": "Esport / Entry 1080p", "fps_1080": "60–144 FPS (Esport)", "fps_2k": "Không khuyến nghị", "fps_4k": "Không khuyến nghị", "tdp": 115, "ai_note": "Đủ mượt LOL, Valorant, CS2, FC Online & Photoshop/CapCut"}
    return {"tier": "iGPU / Văn phòng & Đa nhiệm", "fps_1080": "60+ FPS game nhẹ (LOL/Valorant Low)", "fps_2k": "Hỗ trợ hiển thị 2K/4K văn phòng", "fps_4k": "Hiển thị 4K mượt", "tdp": 0, "ai_note": "Tiết kiệm điện, êm ái cho Word/Excel/Code/Kế toán"}


def _detect_upgrade_path(build_ctx: Dict[str, Any]) -> List[str]:
    notes: List[str] = []
    cpu = str(build_ctx.get("CPU") or "").lower()
    mb = str(build_ctx.get("Mainboard") or "").lower()
    ram = str(build_ctx.get("RAM") or "").lower()
    psu = str(build_ctx.get("PSU") or "").lower()

    if any(k in mb or k in cpu for k in ["am5", "b650", "x670", "7500f", "7600", "7700", "7800x3d", "9600", "9700"]):
        notes.append("**Nền tảng AM5 (Future-Proof)**: Dễ dàng nâng cấp lên các thế hệ Ryzen 9000 / X3D mà không cần thay Mainboard & RAM DDR5.")
    elif any(k in mb or k in cpu for k in ["lga1700", "b760", "z790", "h610", "12400", "13400", "14400", "14600", "14700"]):
        notes.append("**Nền tảng LGA1700**: Có thể nâng cấp lên Core i5-14600K / i7-14700K trong tương lai (khuyến nghị giữ tản tháp đôi/AIO khi lên dòng K).")
    elif any(k in mb or k in cpu for k in ["am4", "b550", "b450", "a520", "5600", "5700"]):
        notes.append("**Nền tảng AM4**: Có thể nâng tối đa lên Ryzen 7 5700X3D để kéo dài vòng đời gaming thêm 3–4 năm.")

    if "16gb" in ram and "32gb" not in ram:
        notes.append("**Nâng cấp RAM**: Còn dư dung lượng nâng lên 32GB Dual-Channel nếu sau này chạy thêm máy ảo, Premiere 4K hoặc mở nhiều tab Chrome.")

    m_psu = re.search(r"(\d{3,4})\s*w", psu)
    if m_psu:
        w = int(m_psu.group(1))
        if w >= 750:
            notes.append(f"**Dư địa Nguồn ({w}W)**: Đủ công suất nâng cấp lên tới RTX 4070 Ti Super / RTX 4080 Super trong tương lai.")
        elif w >= 650:
            notes.append(f"**Dư địa Nguồn ({w}W)**: Hỗ trợ nâng cấp thoải mái lên các dòng GPU tầm trung-cao như RTX 4070 / RTX 4070 Super.")

    return notes


def build_performance_and_upgrade_brief(build_ctx: Dict[str, Any], answer_text: str) -> str:
    """
    Tạo khối phân tích thông minh (Hiệu năng thực tế + Lộ trình nâng cấp 2-3 năm)
    nếu câu trả lời build PC chưa có sẵn mục này.
    """
    if not build_ctx or not isinstance(build_ctx, dict):
        return ""
    if "lộ trình nâng cấp" in answer_text.lower() or "ước tính hiệu năng thực tế" in answer_text.lower():
        return ""

    gpu_name = str(build_ctx.get("GPU") or "")
    cpu_name = str(build_ctx.get("CPU") or "")
    if not cpu_name and not gpu_name:
        return ""

    gpu_info = _estimate_gpu_tier(gpu_name)
    upgrade_notes = _detect_upgrade_path(build_ctx)

    lines = [
        "\n---",
        "**Hiệu năng ước tính & Lộ trình nâng cấp:**",
        f"- **Phân khúc sức mạnh**: {gpu_info['tier']}",
        f"- **Ước tính FPS thực tế**: 1080p: **{gpu_info['fps_1080']}** | 2K (1440p): **{gpu_info['fps_2k']}** | 4K: **{gpu_info['fps_4k']}**",
        f"- **Đánh giá tác vụ**: {gpu_info['ai_note']}.",
    ]
    for note in upgrade_notes[:3]:
        lines.append(f"- {note}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 4. Gợi ý bước tiếp theo thông minh theo ngữ cảnh (Next Best Actions)
# ---------------------------------------------------------------------------

def generate_smart_followups(intent: str, budget_vnd: int = 0, answer_text: str = "") -> str:
    """
    Nhịp 3 (Câu chốt mở hướng hội thoại tự nhiên):
    Chỉ bổ sung 1 câu gợi mở đúng ngữ cảnh nếu câu trả lời kết thúc cụt lủn (chưa có câu hỏi mở ở cuối).
    """
    if intent in ("greeting", "out_of_scope", "clarification_needed", "email_quote", "security_block", "deep_consultation"):
        return ""

    # Nếu 2 dòng cuối đã có câu hỏi mở tự nhiên ('?') thì giữ nguyên, không ghép đè câu mẫu cứng
    tail = "\n".join(line.strip() for line in (answer_text or "").strip().splitlines()[-2:])
    if "?" in tail:
        return ""

    if intent == "component_comparison":
        return "\n\nBạn muốn mình lên cấu hình PC quanh linh kiện phù hợp hơn ở trên không?"
    if intent in ("component_inquiry", "conversational_rag"):
        return "\n\nBạn đang nhắm tầm giá này để chơi game gì hay làm đồ họa để mình lọc tiếp phương án tối ưu giúp bạn?"
    if intent == "laptop_consultation":
        return "\n\nBạn muốn mình so sánh kỹ hơn 2 mẫu nổi bật nhất hay xem thêm phương án trả góp 0% không?"
    if intent == "upgrade_consultation":
        return "\n\nBạn muốn mình kiểm tra thêm xem bộ nguồn và vỏ case hiện tại có tương thích tốt sau khi nâng cấp không?"
    if intent == "basic_compatibility":
        return "\n\nBạn có muốn mình gợi ý thêm các linh kiện còn lại cho đồng bộ với bộ này không?"
    if intent == "troubleshoot":
        return "\n\nBạn thử kiểm tra bước đầu tiên xem tình trạng máy có thay đổi không rồi nhắn lại mình hỗ trợ tiếp nhé?"
    return ""


# ---------------------------------------------------------------------------
# 5. Hàm tổng hợp làm giàu phản hồi (Master Response Enricher)
# ---------------------------------------------------------------------------

def _normalize_vnd_prices(text: str) -> str:
    """Chuẩn hóa mọi giá tiền VND thiếu dấu ngăn cách hàng nghìn (VD: '29 990 000 VND' hoặc '29990000 VND' -> '29,990,000 VND')."""
    if not text:
        return text

    # 1. Số bị tách bằng khoảng trắng hoặc thin-space (\u00a0, \u202f, \u2009) đi kèm VND/VNĐ/đ/₫
    def _fmt_spaced(m: re.Match) -> str:
        digits = re.sub(r"[\u00a0\u202f\u2009 ]+", "", m.group(1))
        unit = m.group(2)
        try:
            return f"{int(digits):,} {unit}"
        except Exception:
            return m.group(0)

    text = re.sub(
        r"\b(\d{1,3}(?:[\u00a0\u202f\u2009 ]\d{3})+)\s*(VND|VNĐ|vnd|vnđ|đ|₫)\b",
        _fmt_spaced,
        text,
    )

    # 2. Số liền mạch >= 6 chữ số (VD: '7190000 VND' -> '7,190,000 VND')
    def _fmt_bare(m: re.Match) -> str:
        digits = m.group(1)
        unit = m.group(2)
        try:
            return f"{int(digits):,} {unit}"
        except Exception:
            return m.group(0)

    text = re.sub(
        r"\b(\d{6,10})\s*(VND|VNĐ|vnd|vnđ|đ|₫)\b",
        _fmt_bare,
        text,
    )
    return text


def enrich_advisor_response(
    user_query: str,
    answer: str,
    intent: str,
    budget_vnd: int = 0,
    build_context: Optional[Dict[str, Any]] = None,
    execution_route: Optional[str] = None,
) -> str:
    """
    Hợp nhất toàn bộ lớp trí tuệ bổ sung cho câu trả lời AI Advisor:
    1. Nếu là deep_consultation đã xuất cấu hình -> bổ sung ước tính FPS/Render & lộ trình nâng cấp 2-3 năm.
    2. Nếu người dùng hỏi đa ý định (VD: build PC + hỏi trả góp/bảo hành) -> trả lời luôn ý phụ.
    3. Gợi ý 2-3 bước tiếp theo thông minh theo đúng ngữ cảnh.
    """
    if not answer or not answer.strip():
        return answer

    # Không can thiệp vào các phản hồi làm rõ / ngân sách bất khả thi / lỗi hệ thống
    if execution_route in ("clarification_first", "budget_infeasible_advisory", "owned_component_clarification", "error_fallback"):
        return answer

    enriched = answer.rstrip()

    # 1. Phân tích hiệu năng & lộ trình nâng cấp cho cấu hình PC hoàn chỉnh
    if intent == "deep_consultation" and build_context and ("|" in enriched):
        perf_brief = build_performance_and_upgrade_brief(build_context, enriched)
        if perf_brief:
            enriched += "\n" + perf_brief

    # 2. Giải đáp ý phụ trong câu hỏi đa ý (Multi-Intent)
    secondary = detect_secondary_intents(user_query, intent)
    if secondary:
        # Cố gắng lấy tổng tiền thực tế từ bảng Markdown nếu có
        total_price = budget_vnd or 0
        m_tot = re.search(r"tổng\s*cộng[^\n]*?([\d.,]{7,})\s*(?:vnd|vnđ|đ)", enriched, re.IGNORECASE)
        if m_tot:
            try:
                total_price = int(re.sub(r"[.,]", "", m_tot.group(1)))
            except Exception:
                pass
        appendix = format_secondary_policy_appendix(secondary, total_price_vnd=total_price)
        if appendix:
            enriched += "\n" + appendix

    # 3. Gợi ý bước tiếp theo (Next Best Actions)
    followups = generate_smart_followups(intent, budget_vnd=budget_vnd or 0, answer_text=enriched)
    if followups:
        enriched += followups

    # 4. Chuẩn hóa khoảng trắng Unicode lạ & dấu ngăn cách hàng nghìn cho mọi giá VND trên toàn bộ các nhánh
    enriched = re.sub(r"[\u00a0\u202f\u2009]+", " ", enriched)
    enriched = _normalize_vnd_prices(enriched)

    # 5. Gợi mở thêm vào giỏ hàng khi AI vừa tư vấn sản phẩm có giá thực tế
    product_intents = {
        "deep_consultation",
        "component_inquiry",
        "conversational_rag",
        "laptop_consultation",
        "desktop_consultation",
        "upgrade_consultation",
        "component_comparison",
    }
    is_no_product_advisory = (
        execution_route == "budget_infeasible_advisory"
        or any(
            k in enriched.lower()
            for k in [
                "không tìm được cấu hình",
                "chưa thể tìm được cấu hình",
                "chưa tìm được cấu hình",
                "không còn trong kho",
                "không có mẫu",
                "chưa có mẫu",
                "không có sản phẩm nào",
                "không thể cung cấp giá",
                "hiện hết hàng",
            ]
        )
    )
    if (
        intent in product_intents
        and not is_no_product_advisory
        and re.search(r"\b\d{1,3}(?:[.,]\d{3})+\s*(?:VND|VNĐ|vnd|vnđ|đ|₫)\b", enriched)
        and "giỏ hàng" not in enriched.lower()
        and not enriched.rstrip().endswith("?")
    ):
        enriched += "\n\nBạn có muốn tôi thêm vào giỏ hàng giúp bạn không?"

    return enriched
