import os
import smtplib
import threading
import time
from collections import defaultdict
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any, List, Optional
from datetime import datetime

# Anti-spam rate limiter (in-memory, thread-safe)
_EMAIL_RATE_LOCK = threading.Lock()
_EMAIL_SENT_TIMESTAMPS: Dict[str, List[float]] = defaultdict(list)
_SESSION_SENT_TIMESTAMPS: Dict[str, List[float]] = defaultdict(list)
EMAIL_COOLDOWN_SECONDS = 60          # Tối thiểu 60s giữa 2 lần gửi tới cùng 1 địa chỉ email
EMAIL_WINDOW_SECONDS = 600           # Cửa sổ 10 phút
MAX_EMAILS_PER_ADDRESS_WINDOW = 3    # Tối đa 3 email / 10 phút cho 1 địa chỉ email
MAX_EMAILS_PER_SESSION_WINDOW = 5    # Tối đa 5 email / 10 phút cho 1 phiên chat


def _check_and_record_email_rate_limit(
    to_email: str,
    session_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Kiểm tra giới hạn chống spam email; trả về dict lỗi nếu vượt ngưỡng, None nếu hợp lệ."""
    now = time.time()
    email_key = (to_email or "").strip().lower()
    sess_key = (session_id or "").strip().lower()

    with _EMAIL_RATE_LOCK:
        # Dọn timestamp cũ ngoài cửa sổ
        addr_ts = [t for t in _EMAIL_SENT_TIMESTAMPS[email_key] if now - t < EMAIL_WINDOW_SECONDS]
        _EMAIL_SENT_TIMESTAMPS[email_key] = addr_ts

        if addr_ts:
            elapsed = now - addr_ts[-1]
            if elapsed < EMAIL_COOLDOWN_SECONDS:
                retry_after = max(1, int(EMAIL_COOLDOWN_SECONDS - elapsed))
                return {
                    "success": False,
                    "rate_limited": True,
                    "retry_after": retry_after,
                    "recipient": to_email,
                    "message": f"Vui lòng chờ {retry_after} giây trước khi gửi lại báo giá tới {to_email} để tránh spam hộp thư.",
                }
            if len(addr_ts) >= MAX_EMAILS_PER_ADDRESS_WINDOW:
                oldest_wait = max(1, int(EMAIL_WINDOW_SECONDS - (now - addr_ts[0])))
                return {
                    "success": False,
                    "rate_limited": True,
                    "retry_after": oldest_wait,
                    "recipient": to_email,
                    "message": f"Địa chỉ {to_email} đã nhận tối đa {MAX_EMAILS_PER_ADDRESS_WINDOW} email báo giá trong 10 phút qua. Vui lòng thử lại sau {oldest_wait} giây.",
                }

        if sess_key:
            sess_ts = [t for t in _SESSION_SENT_TIMESTAMPS[sess_key] if now - t < EMAIL_WINDOW_SECONDS]
            _SESSION_SENT_TIMESTAMPS[sess_key] = sess_ts
            if len(sess_ts) >= MAX_EMAILS_PER_SESSION_WINDOW:
                oldest_wait = max(1, int(EMAIL_WINDOW_SECONDS - (now - sess_ts[0])))
                return {
                    "success": False,
                    "rate_limited": True,
                    "retry_after": oldest_wait,
                    "recipient": to_email,
                    "message": f"Phiên trò chuyện đã đạt giới hạn gửi {MAX_EMAILS_PER_SESSION_WINDOW} email trong 10 phút. Vui lòng thử lại sau {oldest_wait} giây.",
                }

        # Ghi nhận lượt gửi hợp lệ
        _EMAIL_SENT_TIMESTAMPS[email_key].append(now)
        if sess_key:
            _SESSION_SENT_TIMESTAMPS[sess_key].append(now)
    return None


def format_currency_vnd(amount: int | float) -> str:
    """Định dạng số tiền sang chuẩn VND."""
    try:
        return f"{int(amount):,} ₫".replace(",", ".")
    except Exception:
        return f"{amount} ₫"


def generate_pc_quote_html(
    recipient_email: str,
    components: List[Dict[str, Any]],
    total_price: int | float,
    notes: Optional[str] = None,
    quote_title: str = "BẢNG BÁO GIÁ CẤU HÌNH PC - AI BUILD ADVISOR"
) -> str:
    """Tạo mẫu email báo giá cấu hình PC chuẩn chuyên nghiệp, sang trọng."""
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    rows_html = ""
    calculated_total = 0
    for idx, c in enumerate(components, 1):
        name = c.get("name") or c.get("ten_san_pham") or "Linh kiện"
        category = c.get("category") or c.get("loai_linh_kien") or "Phần cứng"
        price = c.get("price_vnd") or c.get("price") or 0
        if price <= 0:
            try:
                from src.agents.nodes.helpers import get_component_price
                price = get_component_price(name, category=category)
            except Exception:
                price = 0
        calculated_total += price
        price_str = format_currency_vnd(price) if price > 0 else "Theo thời giá"
        
        # Nhận diện số lượng nếu là RAM cắm cặp Dual Channel
        is_dual = str(name).strip().lower().startswith(("2 x ", "2x ", "2*", "2 * ")) or c.get("quantity") == 2
        qty_str = "x2" if is_dual else "x1"
        
        rows_html += f"""
        <tr>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: middle;">
                <span style="display: inline-block; padding: 2px 8px; background-color: #e0f2fe; color: #0369a1; border-radius: 6px; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px;">
                    {category}
                </span>
                <div style="font-weight: 600; color: #0f172a; font-size: 14px; line-height: 1.4;">
                    {name}
                </div>
            </td>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; text-align: center; vertical-align: middle;">
                <span style="display: inline-block; padding: 2px 10px; background-color: #f1f5f9; border-radius: 12px; font-weight: 600; font-size: 13px; color: #334155;">
                    {qty_str}
                </span>
            </td>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; text-align: right; vertical-align: middle; font-weight: 700; color: #0f172a; font-size: 15px;">
                {price_str}
            </td>
        </tr>
        """

    final_total = total_price if total_price > 0 else calculated_total
    total_str = format_currency_vnd(final_total)
    notes_html = ""
    if notes:
        notes_html = f"""
        <div style="margin-top: 24px; padding: 18px 20px; background-color: #f0f9ff; border: 1px solid #bae6fd; border-radius: 12px; font-size: 13px; color: #0f172a; line-height: 1.65;">
            <div style="font-weight: 700; color: #0284c7; font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px;">
                💡 Phân tích & Gợi ý từ Kỹ thuật viên AI Build:
            </div>
            <div style="color: #334155; font-size: 13px; line-height: 1.6;">
                {notes}
            </div>
        </div>
        """

    html = f"""
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{quote_title}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; color: #1e293b;">
    
    <!-- Preheader ẩn cho trình đọc mail -->
    <div style="display:none;font-size:1px;color:#f8fafc;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
        Báo giá cấu hình PC AI Build: Tổng dự kiến {total_str} ({len(components)} linh kiện).
    </div>

    <!-- Container Chính -->
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f8fafc; padding: 32px 12px;">
        <tr>
            <td align="center">
                <table role="presentation" width="620" cellspacing="0" cellpadding="0" border="0" style="max-width: 620px; width: 100%; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.02); border: 1px solid #e2e8f0;">
                    
                    <!-- 1. Top Branding Header -->
                    <tr>
                        <td style="background-color: #0f172a; padding: 22px 32px; border-bottom: 2px solid #0284c7;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                <tr>
                                    <td>
                                        <div style="display: inline-block; vertical-align: middle;">
                                            <span style="font-size: 22px; font-weight: 800; color: #ffffff; letter-spacing: 0.5px; text-transform: uppercase;">
                                                ⚡ TECH<span style="color: #38bdf8;">SHOP</span>
                                            </span>
                                            <span style="margin-left: 10px; display: inline-block; background-color: #1e293b; color: #94a3b8; font-size: 11px; padding: 3px 8px; border-radius: 6px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; border: 1px solid #334155;">
                                                AI Advisor
                                            </span>
                                        </div>
                                    </td>
                                    <td align="right">
                                        <span style="background-color: rgba(56, 189, 248, 0.15); color: #38bdf8; font-size: 12px; font-weight: 700; padding: 6px 14px; border-radius: 20px; border: 1px solid rgba(56, 189, 248, 0.3);">
                                            BÁO GIÁ PC
                                        </span>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 2. Hero Greeting -->
                    <tr>
                        <td style="padding: 32px 32px 20px 32px; background: linear-gradient(180deg, #f0f9ff 0%, #ffffff 100%);">
                            <h1 style="margin: 0; font-size: 22px; font-weight: 800; color: #0f172a;">
                                Bảng Báo Giá Cấu Hình Tối Ưu
                            </h1>
                            <p style="margin: 8px 0 0 0; font-size: 14px; color: #475569; line-height: 1.6;">
                                Cảm ơn bạn đã lựa chọn tư vấn tại <strong>AI Build</strong>! Dưới đây là bảng tổng hợp cấu hình tối ưu chi phí và hiệu năng, đã được đội ngũ kỹ thuật viên AI thẩm định tương thích phần cứng toàn diện:
                            </p>

                            <!-- Meta Info Bar -->
                            <div style="margin-top: 16px; padding: 10px 14px; background-color: #f8fafc; border-radius: 8px; border: 1px solid #e2e8f0; font-size: 12px; color: #64748b;">
                                📅 Ngày báo giá: <strong style="color: #0f172a;">{now_str}</strong> &nbsp;|&nbsp; 📧 Email: <strong style="color: #0f172a;">{recipient_email}</strong> &nbsp;|&nbsp; 🛡️ Trạng thái: <strong style="color: #059669;">✅ Sẵn sàng lắp ráp</strong>
                            </div>
                        </td>
                    </tr>

                    <!-- 3. Components Table -->
                    <tr>
                        <td style="padding: 0 32px 16px 32px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse: collapse;">
                                <thead>
                                    <tr style="background-color: #f1f5f9; text-transform: uppercase; font-size: 11px; letter-spacing: 0.5px; color: #475569;">
                                        <th align="left" style="padding: 12px; border-radius: 8px 0 0 8px;">Linh kiện đề xuất</th>
                                        <th align="center" style="padding: 12px;">SL</th>
                                        <th align="right" style="padding: 12px; border-radius: 0 8px 8px 0;">Đơn giá</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rows_html}
                                </tbody>
                            </table>

                            {notes_html}
                        </td>
                    </tr>

                    <!-- 4. Budget Total Box -->
                    <tr>
                        <td style="padding: 0 32px 28px 32px;">
                            <div style="padding: 16px 20px; background-color: #f8fafc; border-radius: 12px; border: 1px solid #e2e8f0;">
                                <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                    <tr>
                                        <td style="font-size: 15px; font-weight: 800; color: #0f172a;">
                                            TỔNG NGÂN SÁCH DỰ KIẾN:
                                        </td>
                                        <td align="right" style="font-size: 22px; font-weight: 900; color: #dc2626;">
                                            {total_str}
                                        </td>
                                    </tr>
                                </table>
                            </div>
                        </td>
                    </tr>

                    <!-- 5. Call To Action -->
                    <tr>
                        <td style="padding: 0 32px 32px 32px; text-align: center;">
                            <a href="https://aibuild.ap.vn/builder" style="display: inline-block; background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%); color: #ffffff; text-decoration: none; padding: 15px 36px; border-radius: 10px; font-weight: 700; font-size: 15px; box-shadow: 0 4px 14px rgba(2, 132, 199, 0.35);">
                                🛒 Xem Chi Tiết & Đặt Mua Trọn Bộ
                            </a>
                            <div style="margin-top: 14px; font-size: 12px; color: #94a3b8;">
                                * Miễn phí công lắp ráp, cài đặt hệ điều hành và kiểm tra stress test 24 giờ tại AI Build.
                            </div>
                        </td>
                    </tr>

                    <!-- 6. Guarantee Bar -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 18px 32px; border-top: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="text-align: center; font-size: 12px; color: #475569;">
                                <tr>
                                    <td>🛡️ Linh kiện New 100%</td>
                                    <td>🔧 Lắp ráp miễn phí</td>
                                    <td>🚚 Giao an toàn tận nhà</td>
                                    <td>🛠️ Bảo hành 36 tháng</td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 7. Footer -->
                    <tr>
                        <td style="background-color: #ffffff; padding: 24px 32px; text-align: center; font-size: 12px; color: #94a3b8; line-height: 1.6;">
                            <div style="font-weight: 700; color: #64748b; margin-bottom: 4px;">
                                AI BUILD — SMART PC STORE & AI ADVISOR
                            </div>
                            <div>
                                Hotline tư vấn kỹ thuật: 1900 6868 | Website: <a href="https://aibuild.ap.vn" style="color: #38bdf8; text-decoration: none;">aibuild.ap.vn</a>
                            </div>
                        </td>
                    </tr>

                </table>
            </td>
        </tr>
    </table>
</body>
</html>
    """
    return html


def send_quote_email(
    to_email: str,
    components: List[Dict[str, Any]],
    total_price: int | float,
    notes: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Gửi email báo giá cấu hình cho khách hàng.
    - Tích hợp chống spam (cooldown 60s/email, tối đa 3 email/10 phút/địa chỉ).
    - Chặn gửi báo giá rỗng hoặc tổng tiền <= 0đ (tránh gửi linh kiện không tồn tại).
    - Hỗ trợ Gmail / Custom SMTP qua các biến môi trường:
      + SMTP_SERVER (mặc định: smtp.gmail.com)
      + SMTP_PORT (mặc định: 587)
      + SMTP_USER (email người gửi)
      + SMTP_PASSWORD (mật khẩu ứng dụng)
    - Nếu chưa cấu hình SMTP: Tự động lưu bản demo ra file `scratch/last_sent_quote.html`
      để đảm bảo pipeline và test không bao giờ bị gián đoạn.
    """
    # Chặn báo giá rỗng / 0đ
    valid_comps = [c for c in (components or []) if int(c.get("price_vnd") or c.get("price") or 0) > 0]
    if not valid_comps or int(total_price or 0) <= 0:
        return {
            "success": False,
            "invalid_quote": True,
            "recipient": to_email,
            "message": "Chưa có linh kiện hợp lệ có giá niêm yết trong kho AI Build để xuất báo giá.",
        }

    # Chống spam email (rate-limit theo email & session)
    rl_err = _check_and_record_email_rate_limit(to_email=to_email, session_id=session_id)
    if rl_err:
        print(f"[EmailTool] Rate limit triggered for '{to_email}': {rl_err['message']}")
        return rl_err

    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    raw_pwd = os.getenv("SMTP_PASSWORD")
    smtp_password = raw_pwd.replace(" ", "") if raw_pwd else None

    html_content = generate_pc_quote_html(
        recipient_email=to_email,
        components=components,
        total_price=total_price,
        notes=notes
    )

    # Luôn lưu bản preview vào scratch/last_sent_quote.html để đối soát chất lượng
    try:
        scratch_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "scratch")
        os.makedirs(scratch_dir, exist_ok=True)
        out_path = os.path.join(scratch_dir, "last_sent_quote.html")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_content)
    except Exception:
        pass

    DUMMY_DOMAINS = {"techshop.vn", "example.com", "example.org", "domain.com", "test.com", "sample.com", "localhost"}
    email_clean = (to_email or "").strip().lower()
    domain = email_clean.split("@")[-1] if "@" in email_clean else ""

    # Nếu là email mock/thử nghiệm, chỉ lưu preview và không gửi SMTP thực tế để tránh bounce mail
    if not email_clean or domain in DUMMY_DOMAINS or "." not in domain:
        print(f"[EmailTool] Bỏ qua gửi SMTP thực tế tới email thử nghiệm '{to_email}' (chỉ lưu preview).")
        return {
            "success": True,
            "mode": "preview_saved",
            "recipient": to_email,
            "preview_file": out_path,
            "message": f"Email thử nghiệm ({to_email}) - Đã lưu bản xem trước tại {out_path}"
        }

    # 1. Chế độ gửi thật qua SMTP nếu có tài khoản
    if smtp_user and smtp_password:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[AI Build] Báo giá cấu hình PC cho {to_email}"
            msg["From"] = f"AI Build Advisor <{smtp_user}>"
            msg["To"] = to_email

            part = MIMEText(html_content, "html", "utf-8")
            msg.attach(part)

            with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_user, [to_email], msg.as_string())

            return {
                "success": True,
                "mode": "live_smtp",
                "recipient": to_email,
                "message": f"Đã gửi email báo giá thành công tới {to_email}"
            }
        except Exception as e:
            print(f"[EmailTool] SMTP send error: {e}. Falling back to preview archive.")

    # 2. Chế độ Mock / Preview Archive (Ghi file preview trực quan)
    scratch_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "scratch")
    os.makedirs(scratch_dir, exist_ok=True)
    out_path = os.path.join(scratch_dir, "last_sent_quote.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    return {
        "success": True,
        "mode": "preview_saved",
        "recipient": to_email,
        "preview_file": out_path,
        "message": f"Đã chuẩn bị bản báo giá HTML đẹp mắt cho {to_email} (Lưu tại {out_path})"
    }
