"""
MongoDB Conversation Memory & User Profile Memory Service.
Quản lý bộ nhớ hội thoại, phiên chat (chat_sessions) và hồ sơ người dùng (user_memories) trên MongoDB (techshop DB).
Thay thế hoàn toàn việc lưu trữ phiên chat trên Neo4j Graph, giúp Knowledge Graph giữ đúng vai trò tri thức phần cứng,
đồng thời tăng tốc độ truy xuất $O(1)$ và cấu trúc JSON tự nhiên, thân thiện với MongoDB Compass.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from src.database.mongo_connection import mongo_db
from src.database.cypher_queries import normalize_model_spacing

# Danh sách các định danh đại diện cho khách vãng lai / chưa đăng nhập
GUEST_IDENTIFIERS = {
    "default_user",
    "techshop_client",
    "guest",
    "anonymous",
    "none",
    "null",
    "",
    "unknown"
}


def is_authenticated_user(user_id: Optional[str | int]) -> bool:
    """
    Kiểm tra xem user_id có phải là tài khoản khách hàng đã đăng nhập hay không.
    Trả về False nếu là khách vãng lai, anonymous, techshop_client, guest_xxx hoặc rỗng.
    """
    if not user_id:
        return False
    clean_id = str(user_id).strip().lower()
    if clean_id in GUEST_IDENTIFIERS:
        return False
    if clean_id.startswith("guest_") or clean_id.startswith("anon_"):
        return False
    return True


def detect_owned_components(text: str) -> List[str]:
    """
    Trích xuất các linh kiện mà người dùng tự đề cập rằng đã có sẵn trong câu hỏi hoặc ngữ cảnh.
    Ví dụ: 'tôi có sẵn rtx 3060', 'đã có nguồn 650w', 'mình đang dùng i5 12400f', 'có sẵn ram 16gb', 'đã có vỏ case'
    """
    if not text:
        return []

    owned_patterns = [
        r"(?:tôi|mình|nhà|em)\s*(?:đã\s*)?(?:có\s*sẵn|có|sở\s*hữu|đang\s*dùng|đang\s*xài|tận\s*dụng)\s*([^\,\.\n\?]+)",
        r"(?:đã\s*có\s*sẵn|đã\s*có|có\s*sẵn)\s*([^\,\.\n\?]+)",
        r"(?:tận\s*dụng\s*lại)\s*([^\,\.\n\?]+)",
        r"(?:đang\s*chạy|đang\s*cắm)\s*([^\,\.\n\?]+)",
    ]

    detected: List[str] = []
    text_lower = text.lower()

    # Bỏ qua nếu là câu hỏi nghi vấn "bên shop có sẵn ... không?", "bạn có ... không?"
    if any(q in text_lower for q in ["bên shop có", "shop có", "bạn có", "có hàng không", "có bán không", "có sẵn không"]):
        return []

    # Danh sách các từ khóa lỗi / sự cố / triệu chứng để tuyệt đối không nhận diện nhầm thành linh kiện sở hữu
    symptom_noise = [
        "lỗi", "hỏng", "sự cố", "rác hình", "sọc", "cháy", "nổ", "không lên", "dump",
        "bsod", "màn hình xanh", "màn hình đen", "kêu to", "nhiệt độ cao", "bị đơ", "bị treo",
        "quạt kêu", "khởi động lại", "reset", "chậm", "lag", "giật", "drop", "bị", "gặp"
    ]
    intent_noise = [
        "muốn", "cần", "mua", "tư vấn", "chọn", "build", "thay", "lắp", "nâng cấp", "tìm", "tham khảo"
    ]

    for pattern in owned_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            clean = m.strip()
            # Lọc bỏ các từ nối / trạng từ / tiền bạc
            clean = re.sub(r"^(là|được|con|cái|chiếc|thanh|bộ|dàn)\s+", "", clean, flags=re.IGNORECASE).strip()
            clean = re.sub(r"\s+(rồi|nhé|nha|ạ|được\s*không|thì\s*sao|nhưng|và|cần|muốn).*$", "", clean, flags=re.IGNORECASE).strip()

            # Bỏ qua nếu quá ngắn hoặc chứa từ khóa ngân sách / câu hỏi
            clean_l = clean.lower()
            if len(clean) < 3 or any(w in clean_l for w in ["triệu", "vnd", "tiền", "bao nhiêu", "tư vấn", "build"]):
                continue

            # Bỏ qua các triệu chứng lỗi máy hoặc từ chỉ ý định mua sắm
            if any(s in clean_l for s in symptom_noise) or any(i in clean_l for i in intent_noise):
                continue

            # Kiểm tra xem có chứa từ khóa phần cứng quen thuộc không
            hw_keywords = ["cpu", "core", "ryzen", "intel", "amd", "card", "vga", "rtx", "gtx", "rx", "main", "mainboard",
                           "bo mạch", "b450", "b550", "b650", "b660", "b760", "z690", "z790", "ram", "ddr4", "ddr5",
                           "nguồn", "psu", "case", "vỏ", "ssd", "nvme", "hdd", "tản", "cooler"]
            if any(k in clean.lower() for k in hw_keywords):
                if clean not in detected:
                    detected.append(clean)

    return detected


def check_owned_components_specs(query: str, owned_components: Optional[List[str]] = None) -> Optional[str]:
    """
    Kiểm tra xem các linh kiện khách hàng đã có sẵn có bị thiếu thông số cốt lõi hay không:
    - Nếu thiếu thông số quan trọng: Trả về câu hỏi làm rõ lịch sự, chi tiết để khách hàng cung cấp.
    - Nếu đã đủ dữ kiện hoặc không có linh kiện nào thiếu thông số: Trả về None.
    """
    all_owned = list(owned_components or [])
    for c in detect_owned_components(query):
        if c not in all_owned:
            all_owned.append(c)

    if not all_owned:
        return None

    q_lower = query.lower()
    questions: List[str] = []

    for comp in all_owned:
        c_lower = comp.lower()

        # 1. Nguồn máy tính (PSU)
        if any(k in c_lower for k in ["nguồn", "psu", "power"]):
            has_wattage = bool(re.search(r"\d{3,4}\s*(?:w|watt)", c_lower)) or bool(re.search(r"\d{3,4}\s*(?:w|watt)", q_lower))
            has_rating = any(r in c_lower or r in q_lower for r in ["80 plus", "bronze", "gold", "platinum", "white", "chuẩn 80"])
            has_brand = any(b in c_lower or b in q_lower for b in ["corsair", "cooler master", "deepcool", "seasonic", "antec", "msi", "asus", "xigmatek", "silverstone", "super flower", "mik", "aigo"])
            if not has_wattage:
                questions.append("Bộ nguồn (PSU) bạn đang có công suất bao nhiêu **Watt** (ví dụ: 500W, 650W, 750W)?")
            elif not has_rating and not has_brand:
                questions.append(f"Bộ nguồn ({comp}) của bạn thuộc thương hiệu/model cụ thể nào và có đạt chuẩn **80 Plus (Bronze/Gold)** không để đảm bảo cấp điện an toàn cho dàn máy?")

        # 2. Bo mạch chủ (Mainboard)
        elif any(k in c_lower for k in ["main", "mainboard", "bo mạch"]):
            has_model = any(m in c_lower or m in q_lower for m in ["h610", "b660", "b760", "z690", "z790", "b450", "b550", "a520", "b650", "x670", "h510", "h410", "b365"])
            if not has_model:
                questions.append("Bo mạch chủ (Mainboard) của bạn là dòng chipset nào (ví dụ: B760, B450, B650, H610) và của hãng nào (ASUS, MSI, Gigabyte, ASRock)?")

        # 3. Card màn hình (VGA/GPU)
        elif any(k in c_lower for k in ["card", "vga", "gpu"]):
            has_vga_model = any(v in c_lower or v in q_lower for v in ["rtx", "gtx", "rx", "gt ", "radeon", "intel arc", "3060", "4060", "3070", "4070", "2060", "1660", "1650", "6600", "7600"])
            if not has_vga_model:
                questions.append("Card đồ họa (VGA) bạn đang sở hữu chính xác là mã nào (ví dụ: RTX 3060 12GB, RTX 4060 8GB, RX 6600)?")

        # 4. Bộ nhớ RAM
        elif any(k in c_lower for k in ["ram"]):
            has_gen = any(g in c_lower or g in q_lower for g in ["ddr4", "ddr5", "d4", "d5"])
            if not has_gen:
                questions.append("Thanh RAM của bạn là chuẩn **DDR4** hay **DDR5** để em chọn Mainboard và CPU tương thích chân cắm?")

    if questions:
        return "Để tư vấn cấu hình chuẩn xác và tương thích 100% với linh kiện bạn đã có sẵn, bạn vui lòng bổ sung giúp em thông tin sau nhé:\n- " + "\n- ".join(questions)

    return None


def save_mongo_conversation_memory(
    user_id: Optional[str | int],
    session_id: Optional[str],
    query: str,
    answer: str,
    intent: Optional[str] = None,
    budget_vnd: Optional[int] = None,
    components: Optional[List[str]] = None,
    owned_components: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Lưu trữ phiên hội thoại (chat_sessions) và cập nhật bộ nhớ người dùng (user_memories) vào MongoDB.
    Được thiết kế chuẩn cấu trúc Document Store:
    - Collection `chat_sessions`: Lưu trữ toàn bộ tin nhắn, tiêu đề, thời gian cập nhật, linh kiện đề xuất.
    - Collection `user_memories`: Lưu trữ hồ sơ thói quen, ngân sách và linh kiện sở hữu của khách hàng.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    uid = str(user_id).strip() if user_id else "guest"
    sid = str(session_id).strip() if session_id else f"sess_{uid}_{int(time.time())}"

    # 1. Tạo tiêu đề thông minh
    if budget_vnd and budget_vnd > 0:
        budget_str = f"{budget_vnd // 1000000}tr" if budget_vnd >= 1000000 else f"{budget_vnd:,}đ"
        title = f"Tư vấn cấu hình {budget_str}"
    elif intent == "upgrade_consultation":
        title = "Tư vấn nâng cấp linh kiện"
    elif intent == "troubleshoot":
        title = "Chẩn đoán & xử lý sự cố"
    elif intent == "component_inquiry":
        title = "Tra cứu thông số linh kiện"
    elif intent == "component_comparison":
        title = "So sánh linh kiện"
    else:
        clean_q = re.sub(r"[\r\n]+", " ", query).strip()
        title = clean_q[:40] + ("..." if len(clean_q) > 40 else "")

    def _format_comp_name(item: Any) -> str:
        if isinstance(item, dict):
            return str(item.get("name") or item.get("product_name") or item.get("title") or item.get("id") or "").strip()
        return str(item).strip()

    comps_to_save = [_format_comp_name(c) for c in (components or []) if len(_format_comp_name(c)) > 2][:8]
    summary = f"Đề xuất: {', '.join(comps_to_save[:4])}" if comps_to_save else (intent or "Tư vấn phần cứng")

    # Phát hiện thêm linh kiện khách hàng có sẵn
    owned_list = [_format_comp_name(oc) for oc in (owned_components or []) if _format_comp_name(oc)]
    for oc in detect_owned_components(query):
        clean_oc = oc.strip()
        if clean_oc and clean_oc not in owned_list:
            owned_list.append(clean_oc)

    db = mongo_db.db
    if db is None:
        print("[MongoMemoryService] Warning: MongoDB is currently offline. Skipping DB write.")
        return {
            "status": "offline_fallback",
            "user_id": uid,
            "session_id": sid,
            "title": title
        }

    try:
        # ── 1. CẬP NHẬT HOẶC TẠO MỚI PHIÊN HỘI THOẠI TRONG `chat_sessions` ──
        sessions_col = db["chat_sessions"]
        existing_session = sessions_col.find_one({"_id": sid})

        user_msg = {"role": "user", "text": query, "timestamp": now_iso}
        bot_msg = {"role": "assistant", "text": answer, "timestamp": now_iso, "recommended_components": comps_to_save}

        if existing_session:
            # Append 2 messages mới và cập nhật metadata
            sessions_col.update_one(
                {"_id": sid},
                {
                    "$set": {
                        "user_id": uid,
                        "title": existing_session.get("title") or title,
                        "intent": intent or existing_session.get("intent", "general"),
                        "budget_vnd": budget_vnd or existing_session.get("budget_vnd", 0),
                        "summary": summary,
                        "updated_at": now_iso
                    },
                    "$push": {
                        "messages": {"$each": [user_msg, bot_msg]}
                    },
                    "$addToSet": {
                        "recommended_components": {"$each": comps_to_save},
                        "owned_components": {"$each": owned_list}
                    }
                }
            )
        else:
            new_session_doc = {
                "_id": sid,
                "id": sid,
                "session_id": sid,
                "user_id": uid,
                "title": title,
                "intent": intent or "general",
                "budget_vnd": budget_vnd or 0,
                "summary": summary,
                "recommended_components": comps_to_save,
                "owned_components": owned_list,
                "messages": [user_msg, bot_msg],
                "created_at": now_iso,
                "updated_at": now_iso
            }
            sessions_col.insert_one(new_session_doc)

        # ── 2. CẬP NHẬT HỒ SƠ BỘ NHỚ NGƯỜI DÙNG `user_memories` (NẾU ĐÃ ĐĂNG NHẬP) ──
        if is_authenticated_user(uid):
            user_mem_col = db["user_memories"]
            user_doc = user_mem_col.find_one({"_id": uid})

            new_insight = {
                "query": query,
                "intent": intent or "general",
                "budget_vnd": budget_vnd or 0,
                "components": comps_to_save[:4],
                "time": now_iso
            }

            if user_doc:
                # Hợp nhất các linh kiện đã tư vấn và linh kiện sở hữu
                existing_insights = user_doc.get("key_insights", [])
                user_mem_col.update_one(
                    {"_id": uid},
                    {
                        "$set": {
                            "last_active": now_iso,
                            "last_intent": intent or user_doc.get("last_intent"),
                            "preferred_budget": budget_vnd if (budget_vnd and budget_vnd > 0) else user_doc.get("preferred_budget"),
                            "key_insights": (existing_insights + [new_insight])[-10:],
                            "updated_at": now_iso
                        },
                        "$addToSet": {
                            "owned_components": {"$each": owned_list},
                            "consulted_components": {"$each": comps_to_save}
                        }
                    }
                )
            else:
                user_mem_col.insert_one({
                    "_id": uid,
                    "user_id": uid,
                    "owned_components": owned_list,
                    "preferred_budget": budget_vnd if (budget_vnd and budget_vnd > 0) else None,
                    "last_intent": intent or "general",
                    "consulted_components": comps_to_save,
                    "key_insights": [new_insight],
                    "created_at": now_iso,
                    "updated_at": now_iso,
                    "last_active": now_iso
                })

        return {
            "status": "success",
            "storage": "MongoDB",
            "user_id": uid,
            "session_id": sid,
            "title": title,
            "recommended_count": len(comps_to_save),
            "owned_count": len(owned_list)
        }

    except Exception as e:
        print(f"[MongoMemoryService] Error saving conversation memory: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


def get_user_mongo_memory(user_id: Optional[str | int]) -> Dict[str, Any]:
    """
    Truy xuất bộ nhớ khách hàng từ MongoDB collection `user_memories` và `chat_sessions`:
    - Linh kiện đã có sẵn (owned_components)
    - Linh kiện đã được tư vấn gần đây (consulted_components)
    - Ngân sách ưa thích (preferred_budget)
    - Lịch sử các phiên tư vấn gần nhất (sessions)
    """
    if not is_authenticated_user(user_id):
        return {}

    uid = str(user_id).strip()
    db = mongo_db.db
    if db is None:
        return {}

    try:
        user_doc = db["user_memories"].find_one({"_id": uid}) or {}
        # Lấy 10 phiên chat gần nhất của user
        sessions_cursor = db["chat_sessions"].find(
            {"user_id": uid},
            {"_id": 1, "id": 1, "title": 1, "intent": 1, "budget_vnd": 1, "summary": 1, "updated_at": 1}
        ).sort("updated_at", -1).limit(10)

        sessions_list = []
        for s in sessions_cursor:
            sessions_list.append({
                "id": s.get("id") or str(s.get("_id")),
                "title": s.get("title") or "Tư vấn cấu hình",
                "intent": s.get("intent"),
                "budget": s.get("budget_vnd"),
                "summary": s.get("summary"),
                "updated_at": s.get("updated_at")
            })

        return {
            "user_id": uid,
            "preferred_budget": user_doc.get("preferred_budget"),
            "last_intent": user_doc.get("last_intent"),
            "last_active": user_doc.get("last_active"),
            "owned_components": user_doc.get("owned_components", []),
            "consulted_components": user_doc.get("consulted_components", []),
            "key_insights": user_doc.get("key_insights", []),
            "sessions": sessions_list
        }
    except Exception as e:
        print(f"[MongoMemoryService] Error retrieving user mongo memory: {e}")
        return {}


def format_user_mongo_memory_for_prompt(user_id: Optional[str | int]) -> str:
    """
    Định dạng thông tin bộ nhớ khách hàng từ MongoDB thành chỉ dẫn ngắn gọn cho AI Agent:
    1. Nhận diện linh kiện khách hàng ĐÃ CÓ để không gợi ý mua trùng lặp.
    2. Đề xuất các linh kiện còn lại tương thích tuyệt đối với linh kiện có sẵn.
    3. Nếu linh kiện có sẵn thiếu thông số kỹ thuật cốt lõi, chủ động đặt câu hỏi làm rõ.
    """
    mem = get_user_mongo_memory(user_id)
    if not mem:
        return ""

    lines = [
        "### 🧠 THÔNG TIN KHÁCH HÀNG TỪ MONGODB CONVERSATION MEMORY:",
        f"- Mã khách hàng: `{mem.get('user_id')}`"
    ]

    owned = mem.get("owned_components", [])
    if owned:
        lines.append(f"- **Linh kiện khách hàng ĐÃ CÓ SẴN:** {', '.join(owned)}")
        lines.append("  * ⚠️ QUY TẮC BẮT BUỘC: Tuyệt đối KHÔNG tư vấn khách mua lại các linh kiện này.")
        lines.append("  * Hãy tư vấn các bộ phận còn lại của dàn PC sao cho TƯƠNG THÍCH HOÀN TOÀN với các linh kiện khách đã có.")
        lines.append("  * ❓ NẾU THIẾU DỮ KIỆN THÔNG SỐ (ví dụ: có nguồn nhưng thiếu số Watt, có main nhưng thiếu socket):")
        lines.append("    -> Hãy đưa ra câu hỏi ngắn gọn, lịch sự để khách hàng bổ sung trước khi chốt dàn PC.")

    budget = mem.get("preferred_budget")
    if budget and budget > 0:
        b_str = f"{budget // 1000000} triệu VNĐ" if budget >= 1000000 else f"{budget:,} VNĐ"
        lines.append(f"- Ngân sách quan tâm gần đây: {b_str}")

    consulted = mem.get("consulted_components", [])
    if consulted:
        lines.append(f"- Linh kiện từng được tư vấn trước đó: {', '.join(consulted[:5])}")

    return "\n".join(lines)


def get_session_chat_history(session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Lấy danh sách tin nhắn của một phiên chat từ MongoDB."""
    db = mongo_db.db
    if db is None or not session_id:
        return []
    try:
        s = db["chat_sessions"].find_one({"_id": str(session_id).strip()})
        if s and "messages" in s:
            return s["messages"][-limit:]
        return []
    except Exception as e:
        print(f"[MongoMemoryService] Error loading session chat history: {e}")
        return []


def clear_user_chat_history(session_id: str) -> bool:
    """Xóa một phiên chat khỏi MongoDB."""
    db = mongo_db.db
    if db is None or not session_id:
        return False
    try:
        res = db["chat_sessions"].delete_one({"_id": str(session_id).strip()})
        return res.deleted_count > 0
    except Exception as e:
        print(f"[MongoMemoryService] Error deleting chat session from MongoDB: {e}")
        return False


# ── Backward-compatible Aliases cho các module cũ ──
save_essential_graph_memory = save_mongo_conversation_memory
get_user_graph_memory = get_user_mongo_memory
format_user_graph_memory_for_prompt = format_user_mongo_memory_for_prompt
