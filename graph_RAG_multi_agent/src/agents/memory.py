from typing import Dict, List, Any, Optional
from collections import OrderedDict
from datetime import datetime, timezone
import re
import threading
import time

class BuildContextMemory:
    """
    Quản lý bộ nhớ hội thoại và trạng thái cấu hình PC theo phiên (session).
    Giúp Multi-Agent ghi nhớ các linh kiện đang được thảo luận và các phản biện qua các lượt chat.
    """
    MAX_SESSIONS = 500
    SESSION_TTL_SECONDS = 6 * 3600
    MAX_HISTORY_PER_SESSION = 40
    MAX_INSIGHTS_PER_SESSION = 30
    GLOBAL_CACHE_MAX_ENTRIES = 256
    GLOBAL_CACHE_TTL_SECONDS = 300

    def __init__(self):
        # Khóa luồng cho Cross-Session Global Response Cache (an toàn khi nhiều phiên đồng thời)
        self._global_cache_lock = threading.RLock()
        self._global_response_cache: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self._global_cache_hits = 0
        self._global_cache_misses = 0
        # Lưu trữ lịch sử chat: session_id -> list of message dicts
        self._history: Dict[str, List[Dict[str, Any]]] = {}
        # Lưu trữ ngữ cảnh cấu hình đang build: session_id -> dict of component slots
        self._build_contexts: Dict[str, Dict[str, Any]] = {}
        # Lưu trữ các ý chính / kết quả tư vấn đã chốt: session_id -> list of insights
        self._insights: Dict[str, List[Dict[str, Any]]] = {}
        # Phân vùng quản lý chuỗi so sánh (Comparison Context): session_id -> comparison state
        self._comparison_contexts: Dict[str, Dict[str, Any]] = {}
        # Phân vùng quản lý sản phẩm vừa tra cứu (Inquiry Context — tách biệt hoàn toàn khỏi Build PC 8 món và So sánh)
        self._inquiry_contexts: Dict[str, List[Dict[str, Any]]] = {}
        # Lưu trữ ngân sách gần nhất đã trao đổi: session_id -> budget_vnd
        self._last_budgets: Dict[str, int] = {}
        # Lưu trữ yêu cầu build PC đang chờ người dùng bổ sung thông tin (Clarification First)
        self._pending_clarifications: Dict[str, Dict[str, Any]] = {}
        # Lưu trữ danh sách phương án có cấu trúc (1, 2, ...) đang chờ người dùng chọn ở lượt kế tiếp
        self._pending_options: Dict[str, Dict[str, Any]] = {}
        # Theo dõi thời gian truy cập gần nhất của mỗi session để tự động dọn dẹp (TTL + LRU)
        self._session_last_access: Dict[str, float] = {}

    def _touch_session(self, session_id: str):
        """Ghi nhận timestamp truy cập và dọn dẹp các phiên hết hạn / vượt ngưỡng bộ nhớ."""
        import time
        now = time.time()
        self._session_last_access[session_id] = now

        if len(self._session_last_access) > self.MAX_SESSIONS:
            # 1. Xóa các session quá hạn TTL
            expired = [
                sid for sid, ts in list(self._session_last_access.items())
                if (now - ts) > self.SESSION_TTL_SECONDS and sid != session_id
            ]
            for sid in expired:
                self.clear_session(sid)

            # 2. Nếu vẫn vượt MAX_SESSIONS, xóa các session cũ nhất (LRU)
            if len(self._session_last_access) > self.MAX_SESSIONS:
                oldest = sorted(
                    ((sid, ts) for sid, ts in self._session_last_access.items() if sid != session_id),
                    key=lambda x: x[1]
                )
                to_evict = len(self._session_last_access) - self.MAX_SESSIONS
                for sid, _ in oldest[:to_evict]:
                    self.clear_session(sid)

    def set_pending_clarification(self, session_id: str, query: str):
        """Lưu lại yêu cầu gốc khi AI hỏi làm rõ thông tin (ngân sách / mục đích) để nối mạch lượt sau."""
        if query and query.strip():
            self._touch_session(session_id)
            self._pending_clarifications[session_id] = {
                "query": query.strip(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def get_pending_clarification(self, session_id: str = "default_user") -> Optional[Dict[str, Any]]:
        """Truy xuất yêu cầu đang chờ làm rõ của phiên hội thoại."""
        return self._pending_clarifications.get(session_id)

    def clear_pending_clarification(self, session_id: str):
        """Xóa trạng thái chờ làm rõ sau khi đã đủ dữ kiện để tư vấn."""
        self._pending_clarifications.pop(session_id, None)

    def set_pending_options(
        self,
        session_id: str,
        prompt_summary: str,
        options: List[Dict[str, Any]],
    ):
        """
        Lưu danh sách phương án thực thi có cấu trúc (VD: Hướng 1 / Hướng 2 khi vượt ngân sách)
        để Router nối mạch chính xác khi người dùng chọn ở lượt tiếp theo.
        """
        if options:
            self._touch_session(session_id)
            self._pending_options[session_id] = {
                "prompt_summary": (prompt_summary or "").strip(),
                "options": list(options),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def get_pending_options(self, session_id: str = "default_user") -> Optional[Dict[str, Any]]:
        """Truy xuất danh sách phương án đang chờ người dùng lựa chọn của phiên hội thoại."""
        return self._pending_options.get(session_id)

    def clear_pending_options(self, session_id: str):
        """Xóa trạng thái chờ chọn phương án sau khi đã thực thi hoặc chuyển chủ đề."""
        self._pending_options.pop(session_id, None)

    def set_last_budget(self, session_id: str, budget: int):
        """Lưu ngân sách gần nhất của riêng phiên session_id (cô lập tuyệt đối giữa các người dùng)."""
        if budget and budget > 0:
            self._touch_session(session_id)
            self._last_budgets[session_id] = int(budget)

    def get_last_budget(self, session_id: str = "default_user") -> Optional[int]:
        """Truy xuất ngân sách gần nhất trong đúng phiên hội thoại session_id."""
        b = self._last_budgets.get(session_id)
        if not b:
            b = self._build_contexts.get(session_id, {}).get("budget_vnd")
        if not b:
            insights = self._insights.get(session_id, [])
            for ins in reversed(insights):
                if ins.get("budget_vnd") and ins["budget_vnd"] > 0:
                    return ins["budget_vnd"]
        return b

    def _default_comparison_context(self) -> Dict[str, Any]:
        """Cấu trúc mặc định cho phân vùng comparison_context của một session."""
        return {
            "base_component": None,     # Linh kiện mốc (Anchor), dùng làm đối tượng so sánh nền
            "target_component": None,   # Linh kiện vừa đem ra đối chiếu
            "candidate_pool": [],       # Danh sách toàn bộ các ứng viên đã tham gia chuỗi so sánh [A, B, C...]
            "history_pairs": [],        # Lưu vết các cặp đối đầu: [(A, B), (A, C)]
            "recommended_winner": None  # Linh kiện thắng cuộc / được AI khuyên dùng ở lượt so sánh gần nhất
        }

    def get_comparison_context(self, session_id: str = "default_user") -> Dict[str, Any]:
        """
        Lấy phân vùng quản lý so sánh (comparison_context) của phiên làm việc.
        Bao gồm base_component, target_component, candidate_pool và history_pairs.
        """
        ctx = self._comparison_contexts.get(session_id)
        if not ctx:
            ctx = self._default_comparison_context()
            self._comparison_contexts[session_id] = ctx

        # Đảm bảo có đầy đủ các key tiêu chuẩn
        for k, v in self._default_comparison_context().items():
            if k not in ctx:
                ctx[k] = list(v) if isinstance(v, list) else v
        return ctx

    def update_comparison_context(
        self,
        session_id: str,
        base_component: Optional[str] = None,
        target_component: Optional[str] = None,
        candidate_pool: Optional[List[str]] = None,
        pair: Optional[Any] = None,
        recommended_winner: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Cập nhật phân vùng comparison_context cho session_id:
        - base_component: Linh kiện mốc (Anchor), dùng làm đối tượng so sánh nền
        - target_component: Linh kiện vừa đem ra đối chiếu
        - candidate_pool: Danh sách toàn bộ các ứng viên đã tham gia chuỗi so sánh [A, B, C...]
        - pair: Cặp đối đầu vừa thực hiện: (base, target)
        - recommended_winner: Linh kiện thắng cuộc / được khuyên dùng ở lượt so sánh
        Đồng thời đồng bộ recent_components (tối đa 2 linh kiện của lượt gần nhất) phục vụ giải quyết đại từ.
        """
        ctx = self.get_comparison_context(session_id)

        if base_component:
            ctx["base_component"] = base_component
            if base_component not in ctx["candidate_pool"]:
                ctx["candidate_pool"].append(base_component)

        if target_component:
            ctx["target_component"] = target_component
            if target_component not in ctx["candidate_pool"]:
                ctx["candidate_pool"].append(target_component)

        if recommended_winner:
            ctx["recommended_winner"] = recommended_winner
            if recommended_winner not in ctx["candidate_pool"]:
                ctx["candidate_pool"].append(recommended_winner)

        if candidate_pool:
            for c in candidate_pool:
                if c and c not in ctx["candidate_pool"]:
                    ctx["candidate_pool"].append(c)

        if pair:
            p_tuple = tuple(pair) if isinstance(pair, (list, tuple)) and len(pair) == 2 else None
            if p_tuple and (not ctx["history_pairs"] or ctx["history_pairs"][-1] != p_tuple):
                ctx["history_pairs"].append(p_tuple)

        # Cập nhật recent_components: tối đa 2 linh kiện của lượt gần nhất phục vụ giải quyết đại từ
        recents = []
        if ctx.get("target_component"):
            recents.append(ctx["target_component"])
        if ctx.get("base_component") and ctx["base_component"] not in recents:
            recents.append(ctx["base_component"])
        if not recents and ctx.get("candidate_pool"):
            recents = ctx["candidate_pool"][-2:]

        recents = recents[:2]
        self.update_build_context(session_id, {"recent_components": recents})
        self._comparison_contexts[session_id] = ctx
        return ctx

    def set_inquiry_items(self, session_id: str, items: List[Dict[str, Any]]):
        """Lưu danh sách sản phẩm vừa tra cứu vào ngăn riêng `active_inquiry` (không làm ô nhiễm `active_build` 8 món)."""
        if items:
            self._touch_session(session_id)
            self._inquiry_contexts[session_id] = list(items[:8])

    def get_inquiry_items(self, session_id: str = "default_user") -> List[Dict[str, Any]]:
        """Lấy danh sách sản phẩm vừa tra cứu trong phiên."""
        return list(self._inquiry_contexts.get(session_id) or [])

    def get_candidate_pool(self, session_id: str = "default_user") -> List[str]:
        """Lấy danh sách ứng viên thuộc ngăn SO SÁNH (`comparison_context`) — KHÔNG bao giờ kéo 8 linh kiện Build PC vào so sánh."""
        ctx = self.get_comparison_context(session_id)
        pool = ctx.get("candidate_pool") or []
        return list(pool)

    def reset_comparison_context(self, session_id: str):
        """
        Xóa sạch phân vùng comparison_context của phiên làm việc (Context Flush).
        """
        self._comparison_contexts[session_id] = self._default_comparison_context()

    def clear_comparison_context(self, session_id: str):
        """
        Alias cho reset_comparison_context phục vụ tương thích ngược.
        """
        self.reset_comparison_context(session_id)

    def flush_on_intent_shift(self, session_id: str, new_intent: str) -> bool:
        """
        Xóa sạch ngữ cảnh so sánh (Context Flush) ngay khi người dùng chuyển dịch chủ đề (Intent Shift)
        sang hỏi bảo hành (store_policy), sự cố (troubleshoot), chào hỏi (greeting),
        câu hỏi ngoài phạm vi (out_of_scope), yêu cầu làm rõ (clarification_needed)
        hoặc build dàn PC 8 món (deep_consultation).
        Trả về True nếu có thực hiện flush.
        """
        flush_intents = {
            "store_policy",
            "troubleshoot",
            "deep_consultation",
            "greeting",
            "out_of_scope",
        }
        if new_intent in flush_intents:
            self.reset_comparison_context(session_id)
            if new_intent == "deep_consultation":
                # Tránh các linh kiện so sánh đơn lẻ làm ô nhiễm 8 slot linh kiện khi build dàn full
                if session_id in self._build_contexts:
                    self._build_contexts[session_id].pop("recent_components", None)
            return True
        return False

    def resolve_pronoun_reference(self, session_id: str, query: str) -> Optional[str]:
        """
        Duy trì tính kế thừa đại từ chỉ định ('con này', 'card đó', 'cấu hình trên', 'con ban đầu')
        mà không làm mất linh kiện mốc (Anchor Component).
        Trả về tên linh kiện tương ứng nếu phát hiện đại từ chỉ định.
        """
        ctx = self.get_comparison_context(session_id)
        base = ctx.get("base_component")
        target = ctx.get("target_component")
        recents = self.get_recent_components(session_id)

        q_lower = query.lower()

        # 1. Tham chiếu đến linh kiện mốc (Anchor): 'con ban đầu', 'con gốc', 'con trước', 'card ban đầu'...
        base_patterns = [
            "con ban đầu", "con gốc", "con trước", "con thứ nhất", "linh kiện mốc",
            "con mốc", "card ban đầu", "vga ban đầu", "cpu ban đầu", "cái ban đầu",
            "con cũ", "card trước", "con đầu tiên", "cái đầu tiên"
        ]
        if any(p in q_lower for p in base_patterns):
            if base:
                return base
            if recents:
                return recents[0]

        # 2. Tham chiếu đến linh kiện vừa đối chiếu / vừa nhắc tới (Target / Latest):
        # 'con này', 'cái này', 'món này', 'card này', 'con đó', 'card đó'...
        target_patterns = [
            "con này", "còn này", "con nay", "cái này", "món này", "sản phẩm này", "card này", "vga này",
            "cpu này", "thằng này", "con đó", "còn đó", "cái đó", "món đó", "card đó", "vga đó",
            "sản phẩm đó", "thằng đó", "nó"
        ]
        if any(p in q_lower for p in target_patterns):
            if target:
                return target
            if recents:
                return recents[0]
            if base:
                return base

        # 3. Tham chiếu đến linh kiện đối lập: 'con kia', 'cái kia', 'con còn lại'
        other_patterns = ["con kia", "cái kia", "con còn lại", "cái còn lại", "món kia"]
        if any(p in q_lower for p in other_patterns):
            if base and target:
                return base
            if len(recents) >= 2:
                return recents[1]

        return None

    def get_history(self, session_id: str = "default", limit: int = 10) -> List[Dict[str, Any]]:
        """
        Lấy danh sách các tin nhắn gần nhất trong phiên.
        """
        if session_id not in self._history:
            return []
        return self._history[session_id][-limit:]

    def add_message(self, session_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Ghi nhận một tin nhắn mới vào lịch sử hội thoại (có giới hạn bộ nhớ theo phiên).
        """
        self._touch_session(session_id)
        if session_id not in self._history:
            self._history[session_id] = []

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {}
        }
        self._history[session_id].append(message)
        if len(self._history[session_id]) > self.MAX_HISTORY_PER_SESSION:
            self._history[session_id] = self._history[session_id][-self.MAX_HISTORY_PER_SESSION:]

    def update_build_context(self, session_id: str, components: Dict[str, Any]):
        """
        Cập nhật hoặc ghi đè các linh kiện đang được chọn trong phiên làm việc.
        Ví dụ: components = {"CPU": "Ryzen 5 7500F", "GPU": "RTX 4060"}
        """
        self._touch_session(session_id)
        if session_id not in self._build_contexts:
            self._build_contexts[session_id] = {}
        self._build_contexts[session_id].update(components)

    def get_build_context(self, session_id: str = "default_user") -> Dict[str, Any]:
        """
        Lấy trạng thái cấu hình hiện tại của đúng phiên session_id.
        """
        return self._build_contexts.get(session_id, {})

    def clear_session(self, session_id: str):
        """
        Xóa toàn bộ lịch sử, ngữ cảnh, trạng thái làm rõ và ngân sách của một phiên.
        """
        self._history.pop(session_id, None)
        self._build_contexts.pop(session_id, None)
        self._insights.pop(session_id, None)
        self._comparison_contexts.pop(session_id, None)
        self._inquiry_contexts.pop(session_id, None)
        self._last_budgets.pop(session_id, None)
        self._pending_clarifications.pop(session_id, None)
        self._pending_options.pop(session_id, None)
        self._session_last_access.pop(session_id, None)

    def get_last_bot_message(self, session_id: str = "default_user") -> Optional[str]:
        """Lấy câu trả lời gần nhất của trợ lý trong đúng phiên."""
        history = self.get_history(session_id)
        for msg in reversed(history):
            if msg.get("role") in ("assistant", "bot"):
                return msg.get("content", "")
        return None

    def get_last_bot_metadata(self, session_id: str = "default_user") -> Dict[str, Any]:
        """Lấy metadata của câu trả lời gần nhất từ trợ lý trong đúng phiên."""
        history = self.get_history(session_id)
        for msg in reversed(history):
            if msg.get("role") in ("assistant", "bot"):
                return msg.get("metadata", {})
        return {}

    def get_conversation_context_str(self, session_id: str = "default_user", limit: int = 4, max_chars_per_msg: int = 3000) -> str:
        """
        Định dạng lịch sử chat gần nhất thành chuỗi ngữ cảnh cho LLM hoặc Router.
        Bảo toàn danh sách linh kiện và bảng đề xuất thay vì cắt cụt.
        """
        history = self.get_history(session_id, limit=limit)
        if not history:
            return ""
        lines = []
        for msg in history:
            role = "Người dùng" if msg.get("role") == "user" else "Trợ lý PC Advisor"
            content = msg.get("content", "").strip()
            if len(content) > max_chars_per_msg:
                content = content[:max_chars_per_msg] + "... [lược bớt chi tiết thừa]"
            lines.append(f"{role}: {content}")
        return "\n".join(lines)

    def extract_components_from_text(self, text: str) -> List[str]:
        """Trích xuất tên các linh kiện xuất hiện trong văn bản bot/user đa định dạng."""
        import re
        comps = []
        noise_words = {
            "tiêu chí so sánh", "tiêu chí", "linh kiện", "giá bán tham chiếu", "phân loại",
            "điểm chuyên gia", "thông số", "đặc điểm", "ưu điểm", "nhược điểm", "sản phẩm",
            "hiệu năng", "lưu ý", "lưu ý quan trọng", "kết luận", "tổng quan", "nhận xét",
            "gợi ý", "khuyến nghị", "đánh giá", "tương thích", "hỗ trợ", "hỗ trợ từ ai build",
            "hỗ trợ từ techshop", "thông tin báo giá", "email nhận", "tổng ngân sách",
            "bảo hành", "nhiệt độ", "điện năng", "nguồn điện", "tản nhiệt", "giá bán",
            "mục đích", "ngân sách", "tổng cộng", "lời khuyên", "phân tích", "điểm mạnh",
            "điểm yếu", "cấu hình đề xuất", "khả năng nâng cấp", "trải nghiệm thực tế",
            "so sánh", "tóm tắt", "thông số kỹ thuật", "tình trạng", "đơn giá",
        }
        hw_signal_re = re.compile(
            r"(?:intel|amd|ryzen|core\s*i[3579]|ultra\s*[579]|rtx|gtx|radeon|rx\s*\d|arc\s*[ab]\d|"
            r"asus|msi|gigabyte|asrock|corsair|kingston|g\.skill|crucial|samsung|western|wd\b|"
            r"seagate|lexar|kioxia|deepcool|thermalright|noctua|id-cooling|cooler\s*master|"
            r"nzxt|lian\s*li|montech|xigmatek|mik\b|seasonic|antec|segotep|thermaltake|super\s*flower|"
            r"ddr[345]|nvme|ssd|hdd|mainboard|vga|gpu|cpu|psu|case|aio|"
            r"\b[abzhx][45678]\d{2}[a-z]?\b|\b\d{3,4}w\b|\b\d+\s*(?:gb|tb)\b)",
            re.IGNORECASE,
        )

        # Pattern 0: Bảng 5 cột tiền định (| 1 | 🔲 Vi xử lý (CPU) | Intel Core i5-12400F | 2,790,000 | Sẵn hàng |)
        p0 = re.findall(r"\|\s*\d+\s*\|\s*[^|]+?\s*\|\s*([^|]+?)\s*\|\s*[\d,\.]+\s*\|", text)
        for c in p0:
            clean = c.strip()
            if len(clean) > 3 and clean.lower() not in noise_words and clean not in comps:
                comps.append(clean)

        # Pattern 1: Tiêu đề số thứ tự: #### 1. ASUS Dual GeForce RTX 4060...
        p1 = re.findall(r"#{2,4}\s*\d+\.\s*([^\n\(\:\-]+)", text)
        for c in p1:
            clean = c.strip()
            if len(clean) > 3 and clean.lower() not in noise_words and clean not in comps:
                comps.append(clean)

        # Pattern 2: Bảng linh kiện | **CPU** | Core i5-12400F |
        p2 = re.findall(r"\|\s*\*{0,2}(?:CPU|GPU|VGA|Mainboard|RAM|PSU|Nguồn|Case|Cooler|Storage|SSD)\*{0,2}\s*\|\s*\*{0,2}([^|\*]+?)\*{0,2}\s*\|", text, re.IGNORECASE)
        for c in p2:
            clean = c.strip()
            if len(clean) > 3 and not clean.lower().startswith("tên") and clean.lower() not in noise_words and clean not in comps:
                comps.append(clean)

        # Pattern 3: Header của Bảng so sánh trực diện (| Tiêu chí so sánh | **Comp A** | **Comp B** |)
        table_lines = [l for l in text.split("\n") if l.strip().startswith("|")]
        for tl in table_lines:
            if "tiêu chí" in tl.lower():
                headers = re.findall(r"\*\*([^*|]+?)\*\*", tl)
                for h in headers:
                    clean = h.strip()
                    if len(clean) > 3 and clean.lower() not in noise_words and clean not in comps:
                        comps.append(clean)

        # Pattern 4: Danh sách so sánh chi tiết (- **Tên linh kiện:**)
        # Chỉ nhận các mục thực sự giống tên linh kiện phần cứng, loại bỏ heading văn bản như "Hiệu năng", "Lưu ý".
        p4 = re.findall(r"^[\s\-\*]*\*\*([^*:\n]+?)\*\*\s*:", text, flags=re.MULTILINE)
        for c in p4:
            clean = c.strip()
            if (
                len(clean) > 3
                and clean.lower() not in noise_words
                and hw_signal_re.search(clean)
                and clean not in comps
            ):
                comps.append(clean)

        # Pattern 5: Chuỗi đối đầu giữa các linh kiện: "giữa **Comp A vs Comp B**"
        p5 = re.findall(r"giữa\s+\*\*([^*]+?)\*\*", text, re.IGNORECASE)
        for block in p5:
            parts = re.split(r"\s+vs\s+", block, flags=re.IGNORECASE)
            for part in parts:
                clean = part.strip()
                if len(clean) > 3 and clean.lower() not in noise_words and clean not in comps:
                    comps.append(clean)

        # Pattern 6: Quyết định chốt lựa chọn: "👉 **Comp Name**"
        p6 = re.findall(r"👉\s*\*\*([^*\n]+?)\*\*", text)
        for c in p6:
            clean = c.strip()
            if len(clean) > 3 and clean.lower() not in noise_words and clean not in comps:
                comps.append(clean)

        # Pattern 7: Khuyên dùng / Lựa chọn số 1: "**Comp Name** là lựa chọn"
        p7 = re.findall(r"\*\*([^*:\n]+?)\*\*\s+là lựa chọn", text, re.IGNORECASE)
        for c in p7:
            clean = c.strip()
            if len(clean) > 3 and clean.lower() not in noise_words and clean not in comps:
                comps.append(clean)

        return comps

    def get_recent_components(self, session_id: str = "default_user") -> List[Any]:
        """Lấy danh sách các linh kiện đã được thảo luận ở lượt chat gần nhất của đúng phiên."""
        # 1. Kiểm tra build context trực tiếp của phiên
        ctx = self.get_build_context(session_id)
        if ctx.get("components") and isinstance(ctx["components"], list) and len(ctx["components"]) > 0:
            return list(ctx["components"])
        ctx_comps = self._build_contexts.get(session_id, {}).get("recent_components")
        if ctx_comps and isinstance(ctx_comps, list) and len(ctx_comps) > 0:
            return list(ctx_comps)

        # 2. Kiểm tra metadata của tin nhắn bot gần nhất
        meta = self.get_last_bot_metadata(session_id)
        if meta and meta.get("components") and len(meta["components"]) > 0:
            return list(meta["components"])

        # 3. Trích xuất bằng regex từ nội dung trả lời gần nhất của bot
        last_bot_text = self.get_last_bot_message(session_id)
        if last_bot_text:
            extracted = self.extract_components_from_text(last_bot_text)
            if extracted:
                return extracted

        # 4. Quét ngược qua toàn bộ các tin nhắn bot trong lịch sử phiên
        history = self.get_history(session_id)
        for msg in reversed(history):
            if msg.get("role") in ("assistant", "bot"):
                c_list = self.extract_components_from_text(msg.get("content", ""))
                if c_list and len(c_list) >= 2:
                    return c_list

        return []

    def save_insight(
        self,
        session_id: str,
        query: str,
        answer: str,
        intent: Optional[str] = None,
        budget_vnd: Optional[int] = None,
        components: Optional[List[str]] = None
    ):
        """
        Lưu ý chính của câu hỏi và câu trả lời trong phiên (Conversation Summary & Insight Cache).
        """
        if session_id not in self._insights:
            self._insights[session_id] = []

        import re
        clean_q = re.sub(r"[^\w\s]", " ", query.lower()).strip()
        tokens = set(t for t in clean_q.split() if len(t) > 1)

        insight = {
            "query": query,
            "clean_query": clean_q,
            "tokens": list(tokens),
            "answer": answer,
            "intent": intent,
            "budget_vnd": budget_vnd,
            "components": components or self.extract_components_from_text(answer),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        self._touch_session(session_id)
        self._insights[session_id].append(insight)
        if len(self._insights[session_id]) > self.MAX_INSIGHTS_PER_SESSION:
            self._insights[session_id] = self._insights[session_id][-self.MAX_INSIGHTS_PER_SESSION:]

    def find_matching_insight(self, session_id: str, query: str) -> Optional[Dict[str, Any]]:
        """
        Tìm kiếm câu trả lời đã lưu trong cuộc hội thoại nếu người dùng hỏi lại câu tương tự
        hoặc yêu cầu nhắc lại kết quả trước đó.
        Giúp tiết kiệm thời gian xử lý và giảm lãng phí token LLM.
        """
        insights = self._insights.get(session_id, [])
        if not insights:
            return None

        import re
        q_lower = query.lower().strip()
        clean_q = re.sub(r"[^\w\s]", " ", q_lower).strip()
        query_tokens = set(t for t in clean_q.split() if len(t) > 1)

        # 0. Tuyệt đối KHÔNG dùng cache cho các câu hỏi nối tiếp phụ thuộc ngữ cảnh
        context_dependent_keywords = [
            "tốt nhất", "ngon nhất", "chọn cái", "chọn con", "chốt", "nên chọn", "nên mua", "nên lấy",
            "cái nào", "con nào", "trong số", "trong 3", "so sánh", "khác gì", "hơn hay kém",
            "lấy cái nào", "lấy con nào", "hợp lý nhất", "đáng mua nhất", "tối ưu nhất", "phù hợp nhất",
            "đáng tiền nhất", "chọn giúp", "chốt giúp", "con nào hơn", "cái nào hơn"
        ]
        if any(kw in q_lower for kw in context_dependent_keywords):
            return None

        # 0b. Nếu khách đang yêu cầu CHỈNH SỬA / ĐỔI linh kiện / XIN PHƯƠNG ÁN KHÁC -> không dùng cache cũ
        modify_keywords = [
            "đổi ", "thay ", "sửa ", "chỉnh ", "nâng ", "hạ ", "bỏ ", "cắt giảm",
            "phương án khác", "cấu hình khác", "hướng 1", "hướng 2", "cách 1", "cách 2", "tối ưu lại",
        ]
        if any(mk in q_lower for mk in modify_keywords):
            return None

        # 1. Phát hiện yêu cầu nhắc lại cấu hình / kết quả vừa tư vấn
        recall_keywords = [
            "nhắc lại", "nói lại", "xem lại", "gửi lại", "cấu hình lúc nãy", "cấu hình nãy", "dàn máy nãy",
            "dàn pc nãy", "dàn vừa tư vấn", "cấu hình vừa nãy", "cấu hình vừa tư vấn",
            "dàn máy vừa nãy", "tóm lại cấu hình nãy", "tóm lại dàn nãy"
        ]
        if any(kw in q_lower for kw in recall_keywords):
            # Trả về insight tư vấn cấu hình gần nhất (tiết kiệm 100% token tranh luận lại)
            for ins in reversed(insights):
                if ins.get("intent") in ("deep_consultation", "component_comparison", "general", None) or ins.get("components"):
                    return {
                        "answer": f"> 💡 *[Trích xuất nhanh từ lịch sử phiên tư vấn của bạn — không cần chạy lại quá trình tranh luận]:*\n\n{ins['answer']}",
                        "intent": ins.get("intent", "recalled_consultation"),
                        "matched_query": ins["query"]
                    }

        # 2. Phát hiện câu hỏi trùng khớp hoặc có độ tương đồng rất cao (tái sử dụng kết quả build PC / so sánh / Q&A cũ để tiết kiệm token)
        # Chỉ áp dụng cho các câu hỏi độc lập có độ dài đủ lớn (tránh câu ngắn cụt lặp lại gây nhầm lẫn)
        if len(query_tokens) < 3:
            return None

        # Tuyệt đối KHÔNG trả cache tĩnh cho các intent tra cứu tồn kho / giá / danh mục sản phẩm trực tiếp
        live_inventory_intents = {
            "conversational_rag",
            "component_inquiry",
            "laptop_consultation",
            "desktop_consultation",
            "add_to_cart",
        }

        # Trích xuất số tiền (nếu có) để tránh trả nhầm cấu hình khác ngân sách (VD: 20 triệu vs 30 triệu)
        q_nums = set(re.findall(r"\b\d+(?:[.,]\d+)?\b", q_lower))

        for ins in reversed(insights):
            if ins.get("intent") in live_inventory_intents:
                continue
            saved_clean = ins.get("clean_query", "")
            saved_nums = set(re.findall(r"\b\d+(?:[.,]\d+)?\b", saved_clean))
            if q_nums != saved_nums:
                continue

            # Trùng khớp tuyệt đối -> lấy thẳng từ lịch sử (0 token LLM)
            if clean_q == saved_clean:
                return ins

            # So khớp tập token (ngưỡng 0.85 cho build PC/so sánh để tránh khớp nhầm nhưng vẫn tái sử dụng tốt)
            saved_tokens = set(ins.get("tokens", []))
            if query_tokens and saved_tokens:
                intersection = query_tokens.intersection(saved_tokens)
                union = query_tokens.union(saved_tokens)
                similarity = len(intersection) / len(union) if union else 0.0
                min_sim = 0.85 if ins.get("intent") == "deep_consultation" else 0.80
                if similarity >= min_sim:
                    return ins

        return None

    def _is_global_cacheable_query(self, query: str) -> bool:
        """Kiểm tra câu hỏi có độc lập ngữ cảnh để dùng Cross-Session Global Response Cache hay không."""
        q_low = (query or "").lower().strip()
        clean_q = re.sub(r"[^\w\s]", " ", q_low).strip()
        tokens = [t for t in clean_q.split() if len(t) > 1]
        if len(tokens) < 3:
            return False
        followup_markers = (
            "còn này", "con này", "cái này", "cái đó", "bộ trên", "dàn trên", "cấu hình trên",
            "ở trên", "vừa rồi", "lúc nãy", "như trên", "tốt hơn ở trên", "con nào hơn", "cái nào hơn",
            "thay ", "đổi ", "nâng cấp", "giữ lại", "bỏ ", "thêm vào giỏ", "gửi mail", "gửi báo giá",
            "email", "nhắc lại", "xem lại", "nói lại", "tối ưu lại", "sửa lại", "chỉnh lại",
            "tận dụng", "đã có", "có sẵn", "ở nhà có", "đang có",
        )
        return not any(m in q_low for m in followup_markers)

    def _build_global_cache_key(self, query: str, budget_vnd: Optional[int] = None) -> str:
        clean_q = re.sub(r"[^\w\s]", " ", (query or "").lower()).strip()
        norm_q = re.sub(r"\s+", " ", clean_q)
        b_key = int(budget_vnd or 0)
        return f"{norm_q}|b={b_key}"

    def get_global_cached_response(
        self,
        query: str,
        budget_vnd: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Tra cứu Cross-Session Global Response Cache (LRU + TTL 300s, thread-safe bằng RLock).
        Chỉ áp dụng cho câu hỏi đơn lượt, độc lập ngữ cảnh giữa các phiên khác nhau.
        """
        if not self._is_global_cacheable_query(query):
            return None
        key = self._build_global_cache_key(query, budget_vnd)
        now = time.time()
        with self._global_cache_lock:
            entry = self._global_response_cache.get(key)
            if not entry:
                self._global_cache_misses += 1
                return None
            if (now - entry["created_at"]) > self.GLOBAL_CACHE_TTL_SECONDS:
                self._global_response_cache.pop(key, None)
                self._global_cache_misses += 1
                return None
            self._global_response_cache.move_to_end(key)
            self._global_cache_hits += 1
            return {
                "answer": entry["answer"],
                "intent": entry["intent"],
                "execution_route": entry["execution_route"],
                "components": list(entry.get("components", [])),
                "budget_vnd": entry.get("budget_vnd"),
                "cache_hit": True,
                "cache_layer": "global_response_cache",
            }

    def set_global_cached_response(
        self,
        query: str,
        intent: str,
        answer: str,
        components: Optional[List[Any]] = None,
        budget_vnd: Optional[int] = None,
        execution_route: str = "global_cache",
    ) -> bool:
        """Lưu phản hồi vào Cross-Session Global Response Cache nếu câu hỏi an toàn để tái sử dụng."""
        if not answer or not self._is_global_cacheable_query(query):
            return False
        non_cacheable_intents = {
            "add_to_cart",
            "email_quote",
            "security_block",
            "error",
            "system_recovery_fallback",
            "upgrade_consultation",
            "vision_error_fallback",
        }
        if intent in non_cacheable_intents:
            return False
        key = self._build_global_cache_key(query, budget_vnd)
        now = time.time()
        with self._global_cache_lock:
            self._global_response_cache[key] = {
                "query": query,
                "intent": intent,
                "execution_route": execution_route,
                "answer": answer,
                "components": list(components or []),
                "budget_vnd": budget_vnd,
                "created_at": now,
            }
            self._global_response_cache.move_to_end(key)
            while len(self._global_response_cache) > self.GLOBAL_CACHE_MAX_ENTRIES:
                self._global_response_cache.popitem(last=False)
        return True

    def get_global_cache_stats(self) -> Dict[str, Any]:
        with self._global_cache_lock:
            total = self._global_cache_hits + self._global_cache_misses
            return {
                "entries": len(self._global_response_cache),
                "hits": self._global_cache_hits,
                "misses": self._global_cache_misses,
                "hit_rate": round(self._global_cache_hits / total, 4) if total else 0.0,
                "ttl_seconds": self.GLOBAL_CACHE_TTL_SECONDS,
                "max_entries": self.GLOBAL_CACHE_MAX_ENTRIES,
            }

    def clear_global_cache(self) -> int:
        with self._global_cache_lock:
            n = len(self._global_response_cache)
            self._global_response_cache.clear()
            return n

    def invalidate_catalog_insights(self) -> int:
        """Xóa các insight cache liên quan đến sản phẩm/tồn kho trên toàn bộ phiên khi kho hàng thay đổi."""
        live_intents = {
            "conversational_rag",
            "component_inquiry",
            "laptop_consultation",
            "desktop_consultation",
            "deep_consultation",
            "add_to_cart",
        }
        removed = 0
        for sid, items in list(self._insights.items()):
            kept = [ins for ins in items if ins.get("intent") not in live_intents and not ins.get("components")]
            removed += len(items) - len(kept)
            self._insights[sid] = kept
        removed += self.clear_global_cache()
        return removed


# Global Memory instance
agent_memory = BuildContextMemory()
AgentMemory = BuildContextMemory

