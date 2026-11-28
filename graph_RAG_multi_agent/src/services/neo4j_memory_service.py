"""
Neo4j Essential Graph Memory Service for Authenticated Customers.
Persists ONLY essential insights (Nodes: User, ChatSession; Relations: HAS_SESSION, RECOMMENDED, CONSULTED, OWNS_COMPONENT).
Never saves raw conversation transcripts into Neo4j.
Strictly ignores unauthenticated guest users.
"""
from __future__ import annotations

import re
import time
from typing import Dict, Any, List, Optional
from src.database.connection import neo4j_db
from src.database.cypher_queries import search_components_catalog, normalize_model_spacing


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


def is_authenticated_user(user_id: Optional[str]) -> bool:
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


def save_essential_graph_memory(
    user_id: Optional[str],
    session_id: Optional[str],
    query: str,
    answer: str,
    intent: Optional[str] = None,
    budget_vnd: Optional[int] = None,
    components: Optional[List[str]] = None,
    owned_components: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Lưu những thông tin THỰC SỰ CẦN THIẾT vào Neo4j Graph Database cho tài khoản đã đăng nhập:
    - Node (:User {id, last_active, preferred_budget, last_intent})
    - Node (:ChatSession {id, title, intent, budget_vnd, summary, updated_at})
    - Mối quan hệ (:User)-[:HAS_SESSION]->(:ChatSession)
    - Mối quan hệ (:ChatSession)-[:RECOMMENDED]->(:Product)
    - Mối quan hệ (:User)-[:CONSULTED]->(:Product)
    - Mối quan hệ (:User)-[:OWNS_COMPONENT]->(:Product / :CustomComponent)
    
    TUYỆT ĐỐI:
    - Bỏ qua hoàn toàn nếu là tài khoản chưa đăng nhập / khách vãng lai.
    - Không lưu toàn bộ lịch sử tin nhắn raw dài dòng làm phình Knowledge Graph.
    """
    if not is_authenticated_user(user_id):
        return {
            "status": "skipped",
            "reason": "unauthenticated_guest_or_empty_user_id",
            "user_id": user_id
        }

    uid = str(user_id).strip()
    sid = str(session_id).strip() if session_id else f"sess_{uid}_{int(time.time())}"

    # 1. Tạo tiêu đề và tóm tắt ngắn gọn (Essential Summary)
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
        # Cắt ngắn câu hỏi làm tiêu đề tối đa 40 ký tự
        clean_q = re.sub(r"[\r\n]+", " ", query).strip()
        title = clean_q[:40] + ("..." if len(clean_q) > 40 else "")

    # Tóm tắt linh kiện chính được tư vấn
    comps_to_save = [c.strip() for c in (components or []) if len(c.strip()) > 2][:8]
    summary = f"Đề xuất: {', '.join(comps_to_save[:4])}" if comps_to_save else (intent or "Tư vấn phần cứng")

    # Phát hiện thêm linh kiện người dùng có sẵn từ câu hỏi nếu chưa truyền vào
    owned_list = list(owned_components or [])
    auto_detected_owned = detect_owned_components(query)
    for oc in auto_detected_owned:
        if oc not in owned_list:
            owned_list.append(oc)

    try:
        # 2. Khởi tạo / Cập nhật User và ChatSession
        cypher_user_session = """
        MERGE (u:User {id: $user_id})
        ON CREATE SET u.created_at = timestamp()
        SET u.last_active = timestamp(),
            u.preferred_budget = CASE WHEN $budget_vnd > 0 THEN $budget_vnd ELSE u.preferred_budget END,
            u.last_intent = $intent

        MERGE (s:ChatSession {id: $session_id})
        ON CREATE SET s.created_at = timestamp()
        SET s.title = $title,
            s.intent = $intent,
            s.budget_vnd = $budget_vnd,
            s.summary = $summary,
            s.updated_at = timestamp()

        MERGE (u)-[:HAS_SESSION]->(s)
        RETURN u.id as uid, s.id as sid
        """
        neo4j_db.execute_query(cypher_user_session, {
            "user_id": uid,
            "session_id": sid,
            "title": title,
            "intent": intent or "general",
            "budget_vnd": budget_vnd or 0,
            "summary": summary
        })

        # 3. Liên kết các linh kiện được tư vấn/đề xuất (:ChatSession)-[:RECOMMENDED]->(:Product) và (:User)-[:CONSULTED]->(:Product)
        for comp_name in comps_to_save:
            clean_name = normalize_model_spacing(comp_name)
            cypher_link_product = """
            MATCH (p:Product)
            WHERE toLower(p.name) = toLower($comp_name) 
               OR toLower(p.name) CONTAINS toLower($comp_name)
               OR toLower($comp_name) CONTAINS toLower(p.name)
            WITH p LIMIT 1
            MATCH (s:ChatSession {id: $session_id})
            MATCH (u:User {id: $user_id})
            MERGE (s)-[:RECOMMENDED]->(p)
            MERGE (u)-[:CONSULTED]->(p)
            """
            neo4j_db.execute_query(cypher_link_product, {
                "comp_name": clean_name,
                "session_id": sid,
                "user_id": uid
            })

        # 4. Liên kết linh kiện khách hàng ĐÃ CÓ SẴN (:User)-[:OWNS_COMPONENT]->(Product / CustomComponent)
        for owned_name in owned_list:
            clean_owned = normalize_model_spacing(owned_name)
            # Thử map với Product trong catalog trước
            cypher_link_owned = """
            MATCH (p:Product)
            WHERE toLower(p.name) = toLower($owned_name) 
               OR toLower(p.name) CONTAINS toLower($owned_name)
               OR toLower($owned_name) CONTAINS toLower(p.name)
            WITH p LIMIT 1
            MATCH (u:User {id: $user_id})
            MERGE (u)-[r:OWNS_COMPONENT]->(p)
            ON CREATE SET r.noted_at = timestamp()
            RETURN p.name as mapped_name
            """
            res = neo4j_db.execute_query(cypher_link_owned, {
                "owned_name": clean_owned,
                "user_id": uid
            })

            # Nếu không tìm thấy sản phẩm chính xác trong catalog, tạo node CustomComponent để ghi nhớ cấu hình có sẵn
            if not res:
                cypher_custom_owned = """
                MERGE (c:CustomComponent {name: $owned_name})
                WITH c
                MATCH (u:User {id: $user_id})
                MERGE (u)-[r:OWNS_COMPONENT]->(c)
                ON CREATE SET r.noted_at = timestamp()
                """
                neo4j_db.execute_query(cypher_custom_owned, {
                    "owned_name": clean_owned,
                    "user_id": uid
                })

        return {
            "status": "success",
            "user_id": uid,
            "session_id": sid,
            "title": title,
            "recommended_count": len(comps_to_save),
            "owned_count": len(owned_list)
        }

    except Exception as e:
        print(f"[Neo4jMemoryService] Error saving essential graph memory: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


def get_user_graph_memory(user_id: Optional[str]) -> Dict[str, Any]:
    """
    Truy xuất các thông tin cốt lõi của khách hàng từ Neo4j Knowledge Graph:
    - Linh kiện đã có sẵn (OWNS_COMPONENT)
    - Các linh kiện đã được tư vấn gần đây (CONSULTED)
    - Lịch sử các phiên tư vấn đã chốt (ChatSession)
    - Ngân sách và nhu cầu thường gặp
    """
    if not is_authenticated_user(user_id):
        return {}

    uid = str(user_id).strip()

    cypher = """
    MATCH (u:User {id: $user_id})
    OPTIONAL MATCH (u)-[:OWNS_COMPONENT]->(owned)
    OPTIONAL MATCH (u)-[:HAS_SESSION]->(s:ChatSession)
    OPTIONAL MATCH (s)-[:RECOMMENDED]->(rec)
    RETURN u.id as user_id,
           u.preferred_budget as preferred_budget,
           u.last_intent as last_intent,
           u.last_active as last_active,
           collect(DISTINCT owned.name) as owned_components,
           collect(DISTINCT {
               id: s.id, 
               title: s.title, 
               intent: s.intent, 
               budget: s.budget_vnd, 
               summary: s.summary, 
               updated_at: s.updated_at
           }) as sessions,
           collect(DISTINCT rec.name) as consulted_components
    """
    try:
        records = neo4j_db.execute_query(cypher, {"user_id": uid})
        if not records or not records[0].get("user_id"):
            return {}

        rec = records[0]
        # Sắp xếp sessions theo thời gian gần nhất
        sessions = [s for s in rec.get("sessions", []) if s and s.get("id")]
        sessions.sort(key=lambda x: x.get("updated_at") or 0, reverse=True)

        return {
            "user_id": rec.get("user_id"),
            "preferred_budget": rec.get("preferred_budget"),
            "last_intent": rec.get("last_intent"),
            "last_active": rec.get("last_active"),
            "owned_components": [c for c in rec.get("owned_components", []) if c],
            "consulted_components": [c for c in rec.get("consulted_components", []) if c],
            "sessions": sessions[:10]
        }
    except Exception as e:
        print(f"[Neo4jMemoryService] Error retrieving user graph memory: {e}")
        return {}


def format_user_graph_memory_for_prompt(user_id: Optional[str]) -> str:
    """
    Định dạng thông tin bộ nhớ khách hàng từ Neo4j thành chỉ dẫn ngắn gọn cho AI Agent.
    Giúp AI:
    1. Nhận diện linh kiện khách hàng ĐÃ CÓ để không gợi ý mua trùng lặp.
    2. Đề xuất các linh kiện còn lại tương thích tuyệt đối với linh kiện có sẵn.
    3. Nếu linh kiện có sẵn thiếu thông số kỹ thuật (công suất nguồn, form factor mainboard, chiều dài VGA),
       chủ động đặt câu hỏi làm rõ với khách hàng trước khi chốt dàn PC.
    """
    mem = get_user_graph_memory(user_id)
    if not mem:
        return ""

    lines = [
        "### 🧠 THÔNG TIN KHÁCH HÀNG TỪ KNOWLEDGE GRAPH (NEO4J ESSENTIAL MEMORY):",
        f"- Mã khách hàng: `{mem.get('user_id')}`"
    ]

    owned = mem.get("owned_components", [])
    if owned:
        lines.append(f"- **Linh kiện khách hàng ĐÃ CÓ SẴN:** {', '.join(owned)}")
        lines.append("  * ⚠️ QUY TẮC BẮT BUỘC: Tuyệt đối KHÔNG tư vấn khách mua lại các linh kiện này.")
        lines.append("  * Hãy tư vấn các bộ phận còn lại của dàn PC sao cho TƯƠNG THÍCH HOÀN TOÀN với các linh kiện khách đã có.")
        lines.append("  * ❓ NẾU THIẾU DỮ KIỆN THÔNG SỐ (ví dụ: khách có nguồn nhưng chưa rõ công suất W, có main nhưng chưa rõ socket, có vỏ nhưng chưa rõ kích thước):")
        lines.append("    -> Hãy đưa ra câu hỏi ngắn gọn, lịch sự để khách hàng bổ sung thông tin chính xác trước khi đưa ra cấu hình cuối cùng.")

    budget = mem.get("preferred_budget")
    if budget and budget > 0:
        b_str = f"{budget // 1000000} triệu VNĐ" if budget >= 1000000 else f"{budget:,} VNĐ"
        lines.append(f"- Ngân sách quan tâm gần đây: {b_str}")

    consulted = mem.get("consulted_components", [])
    if consulted:
        lines.append(f"- Linh kiện từng được tư vấn trước đó: {', '.join(consulted[:5])}")

    return "\n".join(lines)


def check_owned_components_specs(query: str, owned_components: Optional[List[str]] = None) -> Optional[str]:
    """
    Kiểm tra xem các linh kiện khách hàng đã có sẵn có bị thiếu thông số cốt lõi hay không:
    - Nếu thiếu thông số quan trọng (ví dụ: có nguồn nhưng thiếu số Watt / chuẩn 80 Plus; có main nhưng chưa rõ socket / BIOS; có card nhưng chưa rõ tên model; có RAM nhưng chưa rõ DDR4/DDR5):
      -> Trả về câu hỏi làm rõ lịch sự, chi tiết để khách hàng cung cấp trước khi tư vấn.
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
                questions.append("Card đồ họa (VGA) bạn đang có sẵn là mã cụ thể nào (ví dụ: GTX 1660 Super, RTX 3060 12GB, RTX 4060 hay RX 6600)?")

        # 4. RAM
        elif "ram" in c_lower:
            has_ddr = any(d in c_lower or d in q_lower for d in ["ddr4", "ddr5", "d4", "d5"])
            has_capacity = bool(re.search(r"\d+\s*gb", c_lower)) or bool(re.search(r"\d+\s*gb", q_lower))
            if not has_ddr:
                questions.append("Thanh RAM của bạn là chuẩn **DDR4** hay **DDR5**, bus bao nhiêu MHz (ví dụ: 3200MHz hay 5600MHz) và bạn đang có 1 thanh hay 2 thanh?")

        # 5. Vỏ case
        elif any(k in c_lower for k in ["case", "vỏ"]):
            has_form = any(f in c_lower or f in q_lower for f in ["atx", "m-atx", "matx", "itx", "bể cá", "tháp"])
            if not has_form:
                questions.append("Vỏ case bạn có sẵn hỗ trợ cỡ bo mạch chủ nào (chuẩn ATX tiêu chuẩn hay M-ATX nhỏ gọn) và có kèm sẵn quạt tản nhiệt không?")

        # 6. Bộ vi xử lý (CPU)
        elif any(k in c_lower for k in ["cpu", "chip", "vi xử lý"]):
            has_cpu_model = any(m in c_lower or m in q_lower for m in ["i3", "i5", "i7", "i9", "ryzen 3", "ryzen 5", "ryzen 7", "ryzen 9", "12400", "13400", "14400", "12100", "5600", "7500", "5500", "3600", "core"])
            if not has_cpu_model:
                questions.append("Bộ vi xử lý (CPU) bạn đang có sẵn là mã cụ thể nào (ví dụ: Intel Core i5 12400F, Core i3 12100F hay AMD Ryzen 5 5600)?")

    if questions:
        formatted_q = "\n".join(f"{idx + 1}. {q}" for idx, q in enumerate(questions))
        return (
            "Chào bạn! Rất tuyệt khi bạn đã có sẵn một số linh kiện để tối ưu chi phí build PC.\n\n"
            "Để chuyên gia TechShop có thể tư vấn các linh kiện còn lại **tương thích 100% về kích cỡ, chân cắm và công suất điện**, bạn vui lòng bổ sung thêm một vài thông số sau nhé:\n\n"
            f"{formatted_q}\n\n"
            "👉 *Sau khi bạn cung cấp thông tin trên, mình sẽ lên ngay dàn PC hoàn chỉnh và chuẩn chỉ nhất cho bạn!*"
        )

    return None

