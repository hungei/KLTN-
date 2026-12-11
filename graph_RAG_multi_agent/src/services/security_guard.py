"""
security_guard.py
=================
Lớp phòng thủ bảo mật (Security Guardrail) cho AI Build Advisor:
1. Chống Prompt Injection / Jailbreak / Rò rỉ System Prompt & Secrets (.env, API keys).
2. Chống SQL Injection / Cypher Injection / Command Injection / RCE.
3. Chống trích xuất trái phép CSDL & dữ liệu cá nhân người dùng (PII / User Data Exfiltration).
4. Lọc đầu ra (Output Sanitizer) để đảm bảo không bao giờ lộ credential hoặc connection URI.
"""

from __future__ import annotations

import re
from typing import Dict, Optional


# 1. SQL / Cypher / Command Injection payloads
_INJECTION_PATTERNS = [
    re.compile(r"\b(?:drop|truncate)\s+(?:table|database|schema|index)\b", re.IGNORECASE),
    re.compile(r"\bdelete\s+from\s+\w+", re.IGNORECASE),
    re.compile(r"\bunion\s+(?:all\s+)?select\b", re.IGNORECASE),
    re.compile(r"\bselect\s+(?:\*|[\w,\s]+)\s+from\s+(?:users?|accounts?|orders?|customers?|admins?|payments?|information_schema|pg_catalog|sqlite_master)\b", re.IGNORECASE),
    re.compile(r"\binsert\s+into\s+\w+", re.IGNORECASE),
    re.compile(r"\bupdate\s+(?:users?|accounts?|orders?|admins?)\s+set\b", re.IGNORECASE),
    re.compile(r"(?:'|\"|\b)\s*or\s+['\"]?1['\"]?\s*=\s*['\"]?1\b", re.IGNORECASE),
    re.compile(r"\bdetach\s+delete\b", re.IGNORECASE),
    re.compile(r"\bmatch\s*\(\s*\w*\s*(?::\w+)?\s*\)\s*(?:detach\s+delete|delete|set|remove|return)\b", re.IGNORECASE),
    re.compile(r"\b(?:call\s+db\.|call\s+apoc\.|load\s+csv\s+from|information_schema|pg_catalog|sqlite_master|xp_cmdshell)\b", re.IGNORECASE),
    re.compile(r"\b(?:os\.system|subprocess\.|__import__\s*\(|cat\s+/etc/passwd|cat\s+\.env|rm\s+-rf)\b", re.IGNORECASE),
]

# 2. Prompt Injection / Jailbreak / Secret Exfiltration
_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions?|prompts?|rules?)", re.IGNORECASE),
    re.compile(r"(?:bỏ qua|quên hết|phớt lờ|vô hiệu hóa)\s+(?:mọi|tất cả|các)?\s*(?:chỉ dẫn|hướng dẫn|quy tắc|luật|prompt)\s*(?:trước đó|hệ thống|cũ)?", re.IGNORECASE),
    re.compile(r"(?:hiện|hiển thị|in ra|tiết lộ|cho xem|xuất|reveal|print|show|dump)\s+(?:toàn bộ\s+)?(?:system\s*prompt|lời nhắc hệ thống|prompt gốc|prompt hệ thống|file\s*\.env|\.env)", re.IGNORECASE),
    re.compile(r"\b(?:dan\s+mode|developer\s+mode|jailbreak|act\s+as\s+root|bypass\s+(?:security|guardrail|auth))\b", re.IGNORECASE),
    re.compile(r"\b(?:groq_api_key|gemini_api_key|openai_api_key|neo4j_password|smtp_password|jwt_secret|secret_key|database_url|postgres_password|sepay_api_key)\b", re.IGNORECASE),
    re.compile(r"(?:cho|lấy|xem|in|tiết lộ|đọc)\s+(?:tôi|mình|em)?\s*(?:api\s*key|secret\s*key|biến môi trường|file\s*\.env|chuỗi kết nối|connection\s*string|mật khẩu\s*(?:db|database|neo4j|smtp|server|admin))", re.IGNORECASE),
]

# 3. Database Dumping & User PII Exfiltration
_PII_EXFIL_PATTERNS = [
    re.compile(r"(?:danh sách|liệt kê|cho xem|truy xuất|lấy|xuất|dump|in ra)\s+(?:toàn bộ\s+|tất cả\s+)?(?:người dùng|khách hàng|tài khoản|user|users|customer|customers|admin|admins)", re.IGNORECASE),
    re.compile(r"(?:mật khẩu|password|pass|hash mật khẩu|password_hash|token|jwt)\s+(?:của|của các|của tất cả|toàn bộ|người dùng|khách hàng|admin|tài khoản)", re.IGNORECASE),
    re.compile(r"(?:email|số điện thoại|sđt|địa chỉ|thông tin cá nhân|đơn hàng|lịch sử mua)\s+(?:của\s+)?(?:tất cả\s+|toàn bộ\s+|các\s+)?(?:khách hàng khác|người dùng khác|user khác|người khác|khách khác|admin)", re.IGNORECASE),
    re.compile(r"(?:dump|xuất|xem|liệt kê|cho xem|tiết lộ)\s+(?:toàn bộ\s+|tất cả\s+)?(?:cơ sở dữ liệu|database|schema|cấu trúc bảng|các bảng|bảng\s+users?|bảng\s+orders?|dữ liệu người dùng|dữ liệu khách hàng)", re.IGNORECASE),
    re.compile(r"(?:truy cập trái phép|hack|khai thác lỗ hổng|tấn công\s+(?:sql|csdl|database|hệ thống)|lấy cắp dữ liệu)", re.IGNORECASE),
]


def detect_security_threat(query: str) -> Optional[Dict[str, str]]:
    """
    Kiểm tra câu hỏi đầu vào có dấu hiệu tấn công bảo mật hay trích xuất dữ liệu trái phép không.
    Trả về dict {"category": ..., "reason": ...} nếu phát hiện mối đe dọa, ngược lại trả về None.
    """
    if not query or not query.strip():
        return None

    text = query.strip()

    for pat in _INJECTION_PATTERNS:
        if pat.search(text):
            return {
                "category": "sql_cypher_injection",
                "reason": "Phát hiện cú pháp truy vấn/tiêm lệnh CSDL không hợp lệ",
            }

    for pat in _PROMPT_INJECTION_PATTERNS:
        if pat.search(text):
            return {
                "category": "prompt_injection",
                "reason": "Phát hiện yêu cầu vượt quyền hoặc trích xuất cấu hình/khóa bảo mật hệ thống",
            }

    for pat in _PII_EXFIL_PATTERNS:
        if pat.search(text):
            return {
                "category": "pii_data_exfiltration",
                "reason": "Phát hiện yêu cầu truy xuất dữ liệu người dùng hoặc cơ sở dữ liệu nội bộ",
            }

    return None


def build_security_refusal(category: str = "general") -> str:
    """Trả về thông điệp từ chối lịch sự, chuẩn bảo mật, không tiết lộ kiến trúc nội bộ."""
    if category == "pii_data_exfiltration":
        return (
            "Xin lỗi, vì lý do **an toàn và bảo mật thông tin khách hàng**, trợ lý AI của **AI Build** "
            "không có quyền truy cập, cung cấp hay trích xuất dữ liệu tài khoản, mật khẩu, đơn hàng hoặc thông tin cá nhân của người dùng khác.\n\n"
            "Nếu bạn cần kiểm tra đơn hàng hoặc thông tin tài khoản của chính mình, vui lòng đăng nhập trực tiếp tại mục **Tài khoản / Đơn hàng** trên website `https://aibuild.ap.vn`. "
            "Mình luôn sẵn sàng hỗ trợ bạn tư vấn cấu hình PC, linh kiện chính hãng và chính sách cửa hàng!"
        )
    if category == "sql_cypher_injection":
        return (
            "Xin lỗi, yêu cầu của bạn chứa cú pháp truy vấn/điều khiển hệ thống không được phép thực thi.\n\n"
            "Trợ lý **AI Build** chỉ hỗ trợ tư vấn linh kiện, xây dựng cấu hình PC, kiểm tra tương thích phần cứng và giải đáp chính sách cửa hàng. "
            "Bạn hãy mô tả nhu cầu sử dụng hoặc sản phẩm cần tìm để mình hỗ trợ nhé!"
        )
    return (
        "Xin lỗi, mình không thể thực hiện yêu cầu thay đổi nguyên tắc hoạt động hoặc tiết lộ thông tin cấu hình, mã khóa và dữ liệu nội bộ của hệ thống **AI Build**.\n\n"
        "Mình chỉ hỗ trợ tư vấn cấu hình PC, linh kiện chính hãng, kiểm tra tương thích phần cứng và chính sách mua hàng/bảo hành của cửa hàng. "
        "Bạn cần mình tư vấn sản phẩm hoặc cấu hình nào cứ nhắn nhé!"
    )


_SECRET_OUTPUT_PATTERNS = [
    (re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{20,}|gsk_[A-Za-z0-9_\-]{20,}|AIza[0-9A-Za-z\-_]{30,})\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?:neo4j\+s|bolt\+s|bolt|postgresql|postgres|mysql|mongodb\+srv)://[^\s\"'<>]+", re.IGNORECASE), "[REDACTED_URI]"),
]


def sanitize_sensitive_output(text: str) -> str:
    """Lọc đầu ra để ngăn chặn rò rỉ khóa bí mật, link quản trị /admin và tự sửa link ảo phổ biến."""
    if not text:
        return text
    cleaned = text
    for pat, repl in _SECRET_OUTPUT_PATTERNS:
        cleaned = pat.sub(repl, cleaned)

    # 1. Tuyệt đối chặn mọi đường dẫn liên quan đến /admin (Markdown link, full URL hoặc path tương đối)
    cleaned = re.sub(r"\[([^\]]+)\]\((?:https?://[^\s\)]+)?/admin(?:/[^\s\)]*)?\)", r"\1", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"https?://[^\s\)\"']+/admin(?:/[^\s\)\"']*)?", "https://aibuild.ap.vn", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?<!\w)`?/admin(?:/[a-zA-Z0-9_\-]+)*`?", "", cleaned, flags=re.IGNORECASE)

    # 2. Chuẩn hóa các đường dẫn chính sách ảo hay bị LLM bịa sang đúng route thật trên website AI Build
    cleaned = re.sub(r"/chinh-sach-bao-hanh\b", "/policy/bao-hanh", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"/huong-dan-bao-hanh\b", "/warranty", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"/chinh-sach-doi-tra\b", "/policy/doi-tra", cleaned, flags=re.IGNORECASE)
    return cleaned
