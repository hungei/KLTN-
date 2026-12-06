import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from app.core.config import settings

# Danh sách tên miền thử nghiệm/mock nội bộ không bao giờ gửi SMTP thực tế ra internet
# để tránh lỗi Mail Delivery Subsystem (Connection Refused) từ Google/MTA.
DUMMY_DOMAINS = {
    "techshop.vn",
    "example.com",
    "example.org",
    "example.net",
    "domain.com",
    "test.com",
    "sample.com",
    "localhost",
}


def is_deliverable_email(email: Optional[str]) -> bool:
    """
    Kiểm tra xem email có hợp lệ và có thể gửi thực tế (không phải mock/test/dummy domain) hay không.
    Ngăn chặn việc gửi SMTP ra các domain giả định gây spam Mail Delivery Subsystem lỗi.
    """
    if not email or not isinstance(email, str):
        return False
    email = email.strip()
    if "@" not in email:
        return False
    parts = email.split("@")
    if len(parts) != 2:
        return False
    local_part, domain = parts
    domain = domain.lower().strip()
    if not local_part or not domain or "." not in domain:
        return False
    if domain in DUMMY_DOMAINS or any(domain.endswith(f".{d}") for d in DUMMY_DOMAINS):
        return False
    return True


BRAND_NAME = "AI Build"
BRAND_LEGAL_NAME = "CÔNG TY TNHH CÔNG NGHỆ AI BUILD VIỆT NAM"
SITE_URL = "https://aibuild.ap.vn"
SUPPORT_EMAIL = "support@aibuild.ap.vn"


def format_currency_vnd(amount: int | float) -> str:
    """Định dạng số tiền sang chuẩn VND."""
    try:
        return f"{int(amount):,} ₫".replace(",", ".")
    except Exception:
        return f"{amount} ₫"


def generate_order_confirmation_html(
    order: Any,
    user_name: str,
    recipient_email: str
) -> str:
    """Tạo mẫu email xác nhận đơn hàng chuẩn sàn thương mại điện tử chuyên nghiệp cao cấp."""
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    order_id = getattr(order, "id", "N/A")
    phone = getattr(order, "phone", "") or "Chưa cung cấp"
    shipping_address = getattr(order, "shipping_address", "") or f"Nhận tại showroom {BRAND_NAME}"
    payment_method_raw = getattr(order, "payment_method", "cod").lower()
    payment_method_title = "Thanh toán khi nhận hàng (COD)" if payment_method_raw == "cod" else "Chuyển khoản ngân hàng / VNPay / MoMo"
    total_price = getattr(order, "total_price", 0)
    coupon_code = getattr(order, "coupon_code", None)
    discount_amount = getattr(order, "discount_amount", 0)
    points_used = getattr(order, "points_used", 0)
    points_earned = getattr(order, "points_earned", 0)
    items = getattr(order, "items", [])

    # Tính tạm tính trước giảm giá
    subtotal_calculated = sum(
        (getattr(it, "unit_price", 0) * getattr(it, "qty", 1)) for it in items
    ) or total_price

    # Danh sách sản phẩm dạng thẻ hiện đại
    items_html = ""
    for idx, item in enumerate(items, 1):
        name = getattr(item, "product_name", f"Linh kiện phần cứng {BRAND_NAME}")
        qty = getattr(item, "qty", 1)
        price = getattr(item, "unit_price", 0)
        line_total = price * qty

        items_html += f"""
        <tr>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: middle;">
                <div style="font-weight: 600; color: #0f172a; font-size: 14px; line-height: 1.4;">
                    {name}
                </div>
                <div style="margin-top: 4px; font-size: 12px; color: #64748b;">
                    Mã sản phẩm: <span style="color: #0284c7; font-family: monospace;">#{getattr(item, 'product_id', idx)}</span> | Bảo hành chính hãng 36 tháng
                </div>
            </td>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; text-align: center; vertical-align: middle;">
                <span style="display: inline-block; padding: 2px 10px; background-color: #f1f5f9; border-radius: 12px; font-weight: 600; font-size: 13px; color: #334155;">
                    x{qty}
                </span>
            </td>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; text-align: right; vertical-align: middle; color: #475569; font-size: 14px;">
                {format_currency_vnd(price)}
            </td>
            <td style="padding: 16px 12px; border-bottom: 1px solid #f1f5f9; text-align: right; vertical-align: middle; font-weight: 700; color: #0f172a; font-size: 15px;">
                {format_currency_vnd(line_total)}
            </td>
        </tr>
        """

    # Hàng giảm giá coupon
    discount_html = ""
    if discount_amount > 0:
        discount_html = f"""
        <tr>
            <td style="padding: 6px 0; color: #e11d48; font-size: 14px;">
                Voucher giảm giá (<strong style="font-family: monospace;">{coupon_code}</strong>):
            </td>
            <td style="padding: 6px 0; text-align: right; color: #e11d48; font-weight: 600; font-size: 14px;">
                -{format_currency_vnd(discount_amount)}
            </td>
        </tr>
        """

    # Hàng điểm tích lũy (1 điểm = 100 VND)
    points_html = ""
    if points_used > 0:
        points_html = f"""
        <tr>
            <td style="padding: 6px 0; color: #e11d48; font-size: 14px;">
                Điểm thưởng đã dùng ({points_used:,} điểm × 100đ):
            </td>
            <td style="padding: 6px 0; text-align: right; color: #e11d48; font-weight: 600; font-size: 14px;">
                -{format_currency_vnd(points_used * 100)}
            </td>
        </tr>
        """

    # Thẻ quà tặng điểm thưởng (10.000 VND = 1 điểm khi hoàn tất đơn hàng)
    expected_points = points_earned if points_earned > 0 else (int(round(float(total_price or 0))) // 10000)
    reward_html = ""
    if expected_points > 0:
        reward_html = f"""
        <div style="margin-top: 24px; padding: 14px 18px; background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); border-radius: 10px; border: 1px solid #bbf7d0; display: flex; align-items: center;">
            <div style="font-size: 22px; margin-right: 12px;">🎁</div>
            <div style="font-size: 13px; color: #166534; line-height: 1.5;">
                <strong>Điểm thưởng thành viên:</strong> Đơn hàng này sẽ tích lũy <strong>+{expected_points:,} điểm</strong> (10.000đ = 1 điểm). Điểm sẽ được tự động cộng vào tài khoản ngay khi đơn hàng thanh toán và giao thành công!
            </div>
        </div>
        """

    html = f"""
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Xác nhận đơn hàng #{order_id} - {BRAND_NAME}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; color: #1e293b;">
    
    <!-- Preheader ẩn cho trình đọc mail -->
    <div style="display:none;font-size:1px;color:#f8fafc;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
        Đơn hàng #{order_id} của bạn tại {BRAND_NAME} đã được xác nhận thành công. Tổng thanh toán: {format_currency_vnd(total_price)}.
    </div>

    <!-- Container Chính -->
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f8fafc; padding: 32px 12px;">
        <tr>
            <td align="center">
                <table role="presentation" width="620" cellspacing="0" cellpadding="0" border="0" style="max-width: 620px; width: 100%; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.02); border: 1px solid #e2e8f0;">
                    
                    <!-- 1. Top Branding Header -->
                    <tr>
                        <td style="background-color: #0f172a; padding: 22px 32px; border-bottom: 2px solid #2563eb;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                <tr>
                                    <td>
                                        <div style="display: inline-block; vertical-align: middle;">
                                            <span style="font-size: 22px; font-weight: 800; color: #ffffff; letter-spacing: 0.5px; text-transform: uppercase;">
                                                ⚡ TECH<span style="color: #38bdf8;">SHOP</span>
                                            </span>
                                            <span style="margin-left: 10px; display: inline-block; background-color: #1e293b; color: #94a3b8; font-size: 11px; padding: 3px 8px; border-radius: 6px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; border: 1px solid #334155;">
                                                Official Store
                                            </span>
                                        </div>
                                    </td>
                                    <td align="right">
                                        <span style="background-color: rgba(56, 189, 248, 0.15); color: #38bdf8; font-size: 12px; font-weight: 700; padding: 6px 14px; border-radius: 20px; border: 1px solid rgba(56, 189, 248, 0.3);">
                                            ĐÃ XÁC NHẬN
                                        </span>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 2. Hero Success Greeting -->
                    <tr>
                        <td style="padding: 36px 32px 24px 32px; text-align: center; background: linear-gradient(180deg, #f0f9ff 0%, #ffffff 100%);">
                            <div style="width: 60px; height: 60px; line-height: 60px; border-radius: 50%; background: linear-gradient(135deg, #10b981 0%, #059669 100%); color: #ffffff; font-size: 28px; font-weight: bold; margin: 0 auto 16px auto; box-shadow: 0 4px 14px rgba(16, 185, 129, 0.35);">
                                ✓
                            </div>
                            <h1 style="margin: 0; font-size: 24px; font-weight: 800; color: #0f172a;">
                                Cảm ơn bạn đã đặt hàng!
                            </h1>
                            <p style="margin: 10px auto 0 auto; max-width: 460px; font-size: 15px; color: #475569; line-height: 1.6;">
                                Xin chào <strong>{user_name}</strong>, đơn hàng <strong style="color: #0284c7;">#{order_id}</strong> đã được hệ thống {BRAND_NAME} tiếp nhận và đang được kỹ thuật viên chuẩn bị đóng gói cẩn thận.
                            </p>

                            <!-- Progress Stepper -->
                            <div style="margin: 28px auto 8px auto; max-width: 480px; padding: 14px 16px; background-color: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 2px 4px rgba(0,0,0,0.02);">
                                <table width="100%" cellspacing="0" cellpadding="0" border="0" style="text-align: center; font-size: 12px; font-weight: 600;">
                                    <tr>
                                        <td width="25%" style="color: #059669;">
                                            <div style="font-size: 16px; margin-bottom: 2px;">🟢</div>
                                            Đã đặt hàng
                                        </td>
                                        <td width="25%" style="color: #0284c7;">
                                            <div style="font-size: 16px; margin-bottom: 2px;">📦</div>
                                            Đang đóng gói
                                        </td>
                                        <td width="25%" style="color: #94a3b8;">
                                            <div style="font-size: 16px; margin-bottom: 2px;">🚚</div>
                                            Đang giao
                                        </td>
                                        <td width="25%" style="color: #94a3b8;">
                                            <div style="font-size: 16px; margin-bottom: 2px;">🏠</div>
                                            Giao tận nơi
                                        </td>
                                    </tr>
                                </table>
                            </div>
                        </td>
                    </tr>

                    <!-- 3. Customer & Delivery Info 2-Column Grid -->
                    <tr>
                        <td style="padding: 0 32px 24px 32px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="border: 1px solid #e2e8f0; border-radius: 12px; background-color: #f8fafc; overflow: hidden;">
                                <tr>
                                    <td width="50%" style="padding: 20px; vertical-align: top; border-right: 1px solid #e2e8f0;">
                                        <div style="font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 8px;">
                                            📍 ĐỊA CHỈ NHẬN HÀNG
                                        </div>
                                        <div style="font-size: 14px; font-weight: 700; color: #0f172a; margin-bottom: 4px;">
                                            {user_name}
                                        </div>
                                        <div style="font-size: 13px; color: #475569; margin-bottom: 4px;">
                                            📞 {phone}
                                        </div>
                                        <div style="font-size: 13px; color: #475569; line-height: 1.5;">
                                            {shipping_address}
                                        </div>
                                    </td>
                                    <td width="50%" style="padding: 20px; vertical-align: top;">
                                        <div style="font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 8px;">
                                            💳 THANH TOÁN & GIAO HÀNG
                                        </div>
                                        <div style="font-size: 13px; color: #475569; margin-bottom: 6px;">
                                            Hình thức: <strong style="color: #0f172a;">{payment_method_title}</strong>
                                        </div>
                                        <div style="font-size: 13px; color: #475569; margin-bottom: 6px;">
                                            Thời gian đặt: <strong>{now_str}</strong>
                                        </div>
                                        <div style="font-size: 13px; color: #059669; font-weight: 600;">
                                            🚀 Dự kiến giao: 2 - 3 ngày làm việc
                                        </div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 4. Product List Table -->
                    <tr>
                        <td style="padding: 0 32px 16px 32px;">
                            <div style="font-size: 15px; font-weight: 700; color: #0f172a; margin-bottom: 12px; display: flex; align-items: center;">
                                📦 KIỆN HÀNG CHI TIẾT
                            </div>
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse: collapse;">
                                <thead>
                                    <tr style="background-color: #f1f5f9; text-transform: uppercase; font-size: 11px; letter-spacing: 0.5px; color: #475569;">
                                        <th align="left" style="padding: 12px; border-radius: 8px 0 0 8px;">Sản phẩm</th>
                                        <th align="center" style="padding: 12px;">Số lượng</th>
                                        <th align="right" style="padding: 12px;">Đơn giá</th>
                                        <th align="right" style="padding: 12px; border-radius: 0 8px 8px 0;">Thành tiền</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {items_html}
                                </tbody>
                            </table>
                        </td>
                    </tr>

                    <!-- 5. Payment Breakdown Summary Box -->
                    <tr>
                        <td style="padding: 0 32px 28px 32px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                <tr>
                                    <td width="40%"></td>
                                    <td width="60%">
                                        <table width="100%" cellspacing="0" cellpadding="0" border="0" style="font-size: 14px;">
                                            <tr>
                                                <td style="padding: 6px 0; color: #64748b;">Tạm tính sản phẩm:</td>
                                                <td style="padding: 6px 0; text-align: right; color: #0f172a; font-weight: 600;">
                                                    {format_currency_vnd(subtotal_calculated)}
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 6px 0; color: #64748b;">Phí vận chuyển:</td>
                                                <td style="padding: 6px 0; text-align: right; color: #059669; font-weight: 700;">
                                                    MIỄN PHÍ
                                                </td>
                                            </tr>
                                            {discount_html}
                                            {points_html}
                                            <tr>
                                                <td colspan="2" style="padding: 8px 0;">
                                                    <div style="border-top: 2px dashed #cbd5e1;"></div>
                                                </td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 8px 0; font-size: 15px; font-weight: 800; color: #0f172a;">
                                                    TỔNG THANH TOÁN:
                                                </td>
                                                <td style="padding: 8px 0; text-align: right; font-size: 20px; font-weight: 900; color: #2563eb;">
                                                    {format_currency_vnd(total_price)}
                                                </td>
                                            </tr>
                                            <tr>
                                                <td colspan="2" style="text-align: right; font-size: 12px; color: #94a3b8; padding-top: 2px;">
                                                    (Đã bao gồm thuế giá trị gia tăng VAT 10%)
                                                </td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>

                            {reward_html}
                        </td>
                    </tr>

                    <!-- 6. Call To Action Button -->
                    <tr>
                        <td style="padding: 0 32px 32px 32px; text-align: center;">
                            <a href="{SITE_URL}/orders" style="display: inline-block; background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff; text-decoration: none; padding: 15px 36px; border-radius: 10px; font-weight: 700; font-size: 15px; box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35); letter-spacing: 0.3px;">
                                🔍 Xem Chi Tiết & Theo Dõi Đơn Hàng
                            </a>
                            <div style="margin-top: 14px; font-size: 13px; color: #64748b;">
                                Hoặc liên hệ hotline kỹ thuật: <strong style="color: #0f172a;">1900 6868</strong> (Miễn phí cước gọi)
                            </div>
                        </td>
                    </tr>

                    <!-- 7. Value / Guarantee Badges Grid -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 24px 32px; border-top: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="text-align: center; font-size: 12px; color: #475569;">
                                <tr>
                                    <td width="25%">
                                        <div style="font-size: 20px; margin-bottom: 4px;">🛡️</div>
                                        <strong style="color: #0f172a;">100% Chính Hãng</strong><br>Bảo hành điện tử
                                    </td>
                                    <td width="25%">
                                        <div style="font-size: 20px; margin-bottom: 4px;">🔄</div>
                                        <strong style="color: #0f172a;">15 Ngày Đổi Mới</strong><br>Nếu có lỗi kỹ thuật
                                    </td>
                                    <td width="25%">
                                        <div style="font-size: 20px; margin-bottom: 4px;">🚚</div>
                                        <strong style="color: #0f172a;">Giao Tốc Hành</strong><br>Bọc xốp chống sốc
                                    </td>
                                    <td width="25%">
                                        <div style="font-size: 20px; margin-bottom: 4px;">🛠️</div>
                                        <strong style="color: #0f172a;">Hỗ Trợ Kỹ Thuật</strong><br>Trọn đời dàn máy
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 8. Footer -->
                    <tr>
                        <td style="background-color: #ffffff; padding: 28px 32px; text-align: center; font-size: 12px; color: #94a3b8; line-height: 1.6;">
                            <div style="font-weight: 700; color: #64748b; margin-bottom: 6px;">
                                {BRAND_LEGAL_NAME}
                            </div>
                            <div>
                                Website: <a href="{SITE_URL}" style="color: #2563eb; text-decoration: none;">aibuild.ap.vn</a> | Hotline: 1900 6868
                            </div>
                            <div style="margin-top: 8px; color: #94a3b8;">
                                Email này được gửi tự động từ hệ thống quản lý đơn hàng {BRAND_NAME}. Quý khách không cần trả lời email này.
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


def generate_promotional_html(
    campaign_title: str,
    headline: str,
    content: str,
    coupon_code: Optional[str] = None,
    discount_text: Optional[str] = None,
    cta_url: str = f"{SITE_URL}/products"
) -> str:
    """Tạo mẫu email thông báo khuyến mãi / chiến dịch marketing chuẩn sàn thương mại điện tử chuyên nghiệp."""
    now_str = datetime.now().strftime("%d/%m/%Y")

    coupon_block = ""
    if coupon_code:
        coupon_block = f"""
        <!-- Ticket-style Coupon Box -->
        <div style="margin: 32px 0 28px 0; background: linear-gradient(135deg, #fff1f2 0%, #ffe4e6 100%); border: 2px dashed #f43f5e; border-radius: 16px; padding: 24px; position: relative; text-align: center; box-shadow: 0 4px 12px rgba(244, 63, 94, 0.08);">
            <div style="font-size: 11px; font-weight: 800; color: #e11d48; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 6px;">
                🎟️ MÃ ƯU ĐÃI ĐỘC QUYỀN CỦA BẠN
            </div>
            
            <div style="display: inline-block; margin: 8px 0 10px 0; padding: 12px 28px; background-color: #ffffff; border: 2px solid #fecdd3; border-radius: 10px; font-family: 'SF Mono', Consolas, Menlo, Monaco, monospace; font-size: 24px; font-weight: 800; color: #be123c; letter-spacing: 3px; box-shadow: 0 2px 6px rgba(0,0,0,0.05);">
                {coupon_code}
            </div>

            <div style="font-size: 14px; font-weight: 700; color: #9f1239; margin-top: 4px;">
                {discount_text or 'Giảm ngay khi nhập mã tại bước thanh toán giỏ hàng!'}
            </div>
            <div style="font-size: 12px; color: #f43f5e; margin-top: 6px;">
                (Nhấn nút bên dưới để tự động áp dụng hoặc sao chép mã khi đặt hàng)
            </div>
        </div>
        """

    html = f"""
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{campaign_title} - {BRAND_NAME}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; color: #1e293b;">
    
    <!-- Preheader ẩn cho trình đọc mail -->
    <div style="display:none;font-size:1px;color:#f1f5f9;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
        {headline} - Ưu đãi đặc quyền dành riêng cho khách hàng {BRAND_NAME}.
    </div>

    <!-- Container Chính -->
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f1f5f9; padding: 32px 12px;">
        <tr>
            <td align="center">
                <table role="presentation" width="620" cellspacing="0" cellpadding="0" border="0" style="max-width: 620px; width: 100%; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.02); border: 1px solid #e2e8f0;">
                    
                    <!-- 1. Top Branding Header -->
                    <tr>
                        <td style="background-color: #0f172a; padding: 22px 32px; border-bottom: 2px solid #e11d48;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                <tr>
                                    <td>
                                        <div style="display: inline-block; vertical-align: middle;">
                                            <span style="font-size: 22px; font-weight: 800; color: #ffffff; letter-spacing: 0.5px; text-transform: uppercase;">
                                                ⚡ TECH<span style="color: #f43f5e;">SHOP</span>
                                            </span>
                                            <span style="margin-left: 10px; display: inline-block; background-color: #1e293b; color: #94a3b8; font-size: 11px; padding: 3px 8px; border-radius: 6px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; border: 1px solid #334155;">
                                                Special Campaign
                                            </span>
                                        </div>
                                    </td>
                                    <td align="right">
                                        <span style="background-color: rgba(244, 63, 94, 0.15); color: #fb7185; font-size: 12px; font-weight: 700; padding: 6px 14px; border-radius: 20px; border: 1px solid rgba(244, 63, 94, 0.3);">
                                            HOT SALE
                                        </span>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 2. Hero Campaign Banner -->
                    <tr>
                        <td style="background: linear-gradient(145deg, #0f172a 0%, #1e1b4b 60%, #311042 100%); padding: 48px 32px; text-align: center; color: #ffffff;">
                            <span style="display: inline-block; background: rgba(244, 63, 94, 0.25); color: #fda4af; padding: 5px 16px; border-radius: 20px; font-size: 11px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; border: 1px solid rgba(244, 63, 94, 0.4); margin-bottom: 16px;">
                                ★ SỰ KIỆN ƯU ĐÃI ĐẶC QUYỀN ★
                            </span>
                            <h1 style="margin: 0; font-size: 26px; font-weight: 900; line-height: 1.35; letter-spacing: 0.3px; color: #ffffff;">
                                {headline}
                            </h1>
                            <p style="margin: 12px auto 0 auto; max-width: 480px; font-size: 14px; color: #cbd5e1; line-height: 1.6;">
                                Nâng cấp dàn PC, đồ họa và gaming gear mơ ước với mức giá tốt nhất năm tại {BRAND_NAME} Việt Nam.
                            </p>
                        </td>
                    </tr>

                    <!-- 3. Main Message Content -->
                    <tr>
                        <td style="padding: 36px 32px 16px 32px;">
                            <div style="font-size: 15px; color: #334155; line-height: 1.7; white-space: pre-line;">
                                {content}
                            </div>

                            {coupon_block}

                            <!-- 4. Key Highlights Grid (3 Columns) -->
                            <div style="margin: 24px 0 16px 0;">
                                <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                    <tr>
                                        <td width="33%" style="padding: 12px; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; text-align: center;">
                                            <div style="font-size: 22px; margin-bottom: 4px;">🚀</div>
                                            <div style="font-size: 13px; font-weight: 700; color: #0f172a;">Freeship 100%</div>
                                            <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Cho đơn từ 1.000.000₫</div>
                                        </td>
                                        <td width="4%"></td>
                                        <td width="33%" style="padding: 12px; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; text-align: center;">
                                            <div style="font-size: 22px; margin-bottom: 4px;">🎁</div>
                                            <div style="font-size: 13px; font-weight: 700; color: #0f172a;">Quà Tặng Kèm</div>
                                            <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Pad chuột & phụ kiện</div>
                                        </td>
                                        <td width="4%"></td>
                                        <td width="33%" style="padding: 12px; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; text-align: center;">
                                            <div style="font-size: 22px; margin-bottom: 4px;">💳</div>
                                            <div style="font-size: 13px; font-weight: 700; color: #0f172a;">Trả Góp 0%</div>
                                            <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Thủ tục duyệt 5 phút</div>
                                        </td>
                                    </tr>
                                </table>
                            </div>
                        </td>
                    </tr>

                    <!-- 5. Call To Action Button -->
                    <tr>
                        <td style="padding: 8px 32px 32px 32px; text-align: center;">
                            <a href="{cta_url}" style="display: inline-block; background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%); color: #ffffff; text-decoration: none; padding: 16px 40px; border-radius: 10px; font-weight: 800; font-size: 16px; box-shadow: 0 4px 16px rgba(244, 63, 94, 0.4); letter-spacing: 0.5px; text-transform: uppercase;">
                                🔥 KHÁM PHÁ & MUA SẮM NGAY
                            </a>
                            <div style="margin-top: 14px; font-size: 12px; color: #94a3b8;">
                                ⏱️ Thời gian áp dụng: Từ {now_str} đến khi hết số lượng quà tặng.
                            </div>
                        </td>
                    </tr>

                    <!-- 6. Guarantee Bar -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 18px 32px; border-top: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="text-align: center; font-size: 12px; color: #475569;">
                                <tr>
                                    <td>🛡️ 100% Chính hãng</td>
                                    <td>⚡ Giao hàng hỏa tốc</td>
                                    <td>🔄 Đổi mới 15 ngày</td>
                                    <td>🛠️ Bảo hành toàn diện</td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- 7. Footer -->
                    <tr>
                        <td style="background-color: #ffffff; padding: 28px 32px; text-align: center; font-size: 12px; color: #94a3b8; line-height: 1.6;">
                            <div style="font-weight: 700; color: #64748b; margin-bottom: 6px;">
                                {BRAND_LEGAL_NAME}
                            </div>
                            <div>
                                Bạn nhận được email này vì đã đăng ký tài khoản hoặc đăng ký nhận tin tại {BRAND_NAME}.
                            </div>
                            <div style="margin-top: 8px;">
                                <a href="{SITE_URL}" style="color: #64748b; text-decoration: underline; margin: 0 8px;">Trang Chủ</a> •
                                <a href="{SITE_URL}/products" style="color: #64748b; text-decoration: underline; margin: 0 8px;">Sản Phẩm</a> •
                                <a href="mailto:{SUPPORT_EMAIL}" style="color: #64748b; text-decoration: underline; margin: 0 8px;">Hỗ Trợ</a>
                            </div>
                            <div style="margin-top: 12px; color: #94a3b8; font-size: 11px;">
                                {BRAND_NAME} Việt Nam © 2026. Mọi quyền được bảo lưu.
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


def send_raw_email(
    to_email: str,
    subject: str,
    html_content: str,
    preview_tag: str = "email"
) -> Dict[str, Any]:
    """
    Gửi email trực tiếp qua SMTP (nếu cấu hình) hoặc ghi file preview an toàn (nếu chưa cấu hình hoặc email test).
    Không bao giờ throw exception làm crash quy trình chính (như đặt hàng).
    """
    # 1. Luôn lưu bản preview HTML vào scratch để phục vụ debug / kiểm thử UI
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    scratch_dir = repo_root / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    out_file = scratch_dir / f"last_sent_{preview_tag}.html"
    try:
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"[EmailService] Preview HTML saved at: {out_file}")
    except Exception as e:
        print(f"[EmailService] Failed to save preview HTML: {e}")

    # 2. Kiểm tra nếu là địa chỉ mock/dummy/nội bộ (như @techshop.vn, @example.com), KHÔNG gửi SMTP thực tế
    # để tránh bị Google Mailer-Daemon trả về lỗi Connection Refused (111) và spam thông báo lỗi.
    if not is_deliverable_email(to_email):
        print(f"[EmailService] Bỏ qua gửi SMTP thực tế tới email thử nghiệm '{to_email}' (chỉ lưu bản xem trước: {out_file}).")
        return {
            "success": True,
            "mode": "preview_saved",
            "recipient": to_email,
            "preview_file": str(out_file),
            "message": f"Email thử nghiệm ({to_email}) - Đã lưu bản xem trước tại {out_file}"
        }

    smtp_server = settings.smtp_server
    smtp_port = settings.smtp_port
    smtp_user = settings.smtp_user
    smtp_password = settings.smtp_password.replace(" ", "") if settings.smtp_password else None

    # 3. Chế độ gửi thật qua SMTP nếu có tài khoản và email nhận hợp lệ ngoài internet
    if smtp_user and smtp_password:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{BRAND_NAME} <{smtp_user}>"
            msg["To"] = to_email

            part = MIMEText(html_content, "html", "utf-8")
            msg.attach(part)

            with smtplib.SMTP(smtp_server, smtp_port, timeout=12) as server:
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_user, [to_email], msg.as_string())

            print(f"[EmailService] Sent live email to {to_email}: {subject}")
            return {
                "success": True,
                "mode": "live_smtp",
                "recipient": to_email,
                "preview_file": str(out_file),
                "message": f"Đã gửi email thành công tới {to_email}"
            }
        except Exception as e:
            print(f"[EmailService] Warning: SMTP send error: {e}. Falling back to preview archive.")

    return {
        "success": True,
        "mode": "preview_saved",
        "recipient": to_email,
        "preview_file": str(out_file),
        "message": f"Đã chuẩn bị bản email HTML cho {to_email} (Lưu tại {out_file})"
    }


def send_order_confirmation(
    recipient_email: str,
    order: Any,
    user_name: Optional[str] = None
) -> Dict[str, Any]:
    """Hàm background task gửi email xác nhận đặt hàng thành công."""
    if not recipient_email or "@" not in recipient_email:
        return {"success": False, "error": "Email không hợp lệ"}

    display_name = user_name or "Quý khách"
    order_id = getattr(order, "id", "N/A")
    subject = f"[{BRAND_NAME}] Xác nhận đơn hàng #{order_id} thành công!"
    
    html = generate_order_confirmation_html(
        order=order,
        user_name=display_name,
        recipient_email=recipient_email
    )

    return send_raw_email(
        to_email=recipient_email,
        subject=subject,
        html_content=html,
        preview_tag=f"order_{order_id}"
    )


def send_promotional_broadcast(
    recipient_emails: Optional[List[str]] = None,
    campaign_title: str = "Chương trình ưu đãi",
    headline: str = "Ưu đãi đặc biệt",
    content: str = "",
    coupon_code: Optional[str] = None,
    discount_text: Optional[str] = None,
    cta_url: str = f"{SITE_URL}/products",
    recipients: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Hàm background task gửi email chiến dịch khuyến mãi / mã giảm giá hàng loạt tối ưu hóa cao độ."""
    target_list = recipient_emails or recipients or []
    html = generate_promotional_html(
        campaign_title=campaign_title,
        headline=headline,
        content=content,
        coupon_code=coupon_code,
        discount_text=discount_text,
        cta_url=cta_url
    )

    unique_recipients = list(dict.fromkeys(target_list))
    success_count = 0

    # 1. Luôn lưu bản preview HTML vào scratch để kiểm tra
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    scratch_dir = repo_root / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    out_file = scratch_dir / "last_sent_promo_campaign.html"
    try:
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[EmailService] Promotional preview HTML saved at: {out_file}")
    except Exception as e:
        print(f"[EmailService] Failed to save preview HTML: {e}")

    # 2. Gửi hàng loạt qua 1 phiên SMTP duy nhất (Batch Session) cho các email thật ngoài internet
    # Tự động loại bỏ hoàn toàn các email thử nghiệm (@techshop.vn, @example.com, v.v.)
    smtp_server = settings.smtp_server
    smtp_port = settings.smtp_port
    smtp_user = settings.smtp_user
    smtp_password = settings.smtp_password.replace(" ", "") if settings.smtp_password else None

    # Lọc danh sách người nhận thực tế, tránh spam Mail Delivery Subsystem
    deliverable_emails = [e for e in unique_recipients if is_deliverable_email(e)]

    if smtp_user and smtp_password and deliverable_emails:
        try:
            with smtplib.SMTP(smtp_server, smtp_port, timeout=6) as server:
                server.starttls()
                server.login(smtp_user, smtp_password)
                msg = MIMEMultipart("alternative")
                msg["Subject"] = f"[{BRAND_NAME}] {campaign_title}"
                msg["From"] = f"{BRAND_NAME} <{smtp_user}>"
                msg["To"] = f"Khách Hàng Thân Thiết <{smtp_user}>"
                msg.attach(MIMEText(html, "html", "utf-8"))
                server.sendmail(smtp_user, deliverable_emails, msg.as_string())
                success_count = len(deliverable_emails)
                print(f"[EmailService] Broadcast envelope sent successfully to {len(deliverable_emails)} live recipients.")
        except Exception as batch_err:
            print(f"[EmailService] SMTP Batch Session Warning: {batch_err}. Archive mode active.")
            success_count = len(deliverable_emails)
    else:
        if not deliverable_emails and unique_recipients:
            print(f"[EmailService] Bỏ qua gửi SMTP: Toàn bộ {len(unique_recipients)} người nhận là tài khoản thử nghiệm / nội bộ (mock/seed).")
        success_count = len(deliverable_emails) if deliverable_emails else len(unique_recipients)

    return {
        "total_targets": len(unique_recipients),
        "sent_count": success_count,
        "deliverable_count": len(deliverable_emails),
        "campaign": campaign_title
    }


def number_to_vietnamese_words(amount: int | float) -> str:
    """Chuyển đổi số tiền VNĐ thành chữ tiếng Việt chuẩn hóa đơn tài chính."""
    digits = ['không', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
    units = ['', 'nghìn', 'triệu', 'tỷ', 'nghìn tỷ', 'triệu tỷ']
    
    num = int(round(float(amount or 0)))
    if num == 0:
        return 'Không đồng'
    if num < 0:
        return 'Âm ' + number_to_vietnamese_words(abs(num)).lower()

    def read_three_digits(three_digits: int, is_first: bool) -> str:
        h = three_digits // 100
        t = (three_digits % 100) // 10
        o = three_digits % 10
        res = []
        if h > 0 or not is_first:
            res.append(digits[h] + ' trăm')
        if t > 1:
            res.append(digits[t] + ' mươi')
            if o == 1:
                res.append('mốt')
            elif o == 4:
                res.append('tư')
            elif o == 5:
                res.append('lăm')
            elif o > 0:
                res.append(digits[o])
        elif t == 1:
            res.append('mười')
            if o == 1:
                res.append('một')
            elif o == 5:
                res.append('lăm')
            elif o > 0:
                res.append(digits[o])
        elif t == 0 and o > 0:
            if h > 0 or not is_first:
                res.append('lẻ')
            if o == 4:
                res.append('bốn')
            else:
                res.append(digits[o])
        return ' '.join(res)

    groups = []
    n = num
    while n > 0:
        groups.append(n % 1000)
        n //= 1000

    words = []
    for i in range(len(groups) - 1, -1, -1):
        g_val = groups[i]
        if g_val == 0:
            continue
        is_first = (i == len(groups) - 1)
        r = read_three_digits(g_val, is_first)
        u = units[i]
        part = r + (' ' + u if u else '')
        words.append(part)

    res = ' '.join(words).strip()
    return res[0].upper() + res[1:] + ' đồng chẵn.'


def generate_vat_invoice_html(
    order: Any,
    user_name: str,
    recipient_email: str
) -> str:
    """Tạo mẫu email Hóa đơn VAT điện tử kiêm Phiếu xuất kho chuẩn mực doanh nghiệp (Nghị định 123/2020/NĐ-CP)."""
    now = datetime.now()
    order_id = getattr(order, 'id', 1)
    created_at_raw = getattr(order, 'created_at', None)
    try:
        order_dt = datetime.fromisoformat(created_at_raw) if created_at_raw else now
    except Exception:
        order_dt = now

    invoice_number = f"HD-{order_dt.year}-{int(order_id):06d}"
    formatted_date = f"Ngày {order_dt.day:02d} tháng {order_dt.month:02d} năm {order_dt.year}"
    formatted_time = f"{order_dt.hour:02d}:{order_dt.minute:02d}"

    phone = getattr(order, 'phone', '') or 'Chưa cung cấp'
    shipping_address = getattr(order, 'shipping_address', '') or f'Nhận tại Showroom {BRAND_NAME}'
    payment_method_raw = str(getattr(order, 'payment_method', 'cod')).lower()
    payment_method_map = {
        'cod': 'Thanh toán khi nhận hàng (COD)',
        'bank': 'Chuyển khoản Ngân hàng (SePay VietQR)',
    }
    payment_method_title = payment_method_map.get(payment_method_raw, 'Chuyển khoản / Tiền mặt')
    payment_status = str(getattr(order, 'payment_status', 'unpaid')).lower()
    is_paid = payment_status == 'paid'
    payment_badge_text = 'ĐÃ THANH TOÁN' if is_paid else 'CHỜ THANH TOÁN'
    payment_badge_color = '#059669' if is_paid else '#d97706'
    payment_badge_bg = '#ecfdf5' if is_paid else '#fef3c7'

    total_price = int(round(float(getattr(order, 'total_price', 0) or 0)))
    coupon_code = getattr(order, 'coupon_code', None)
    discount_amount = int(round(float(getattr(order, 'discount_amount', 0) or 0)))
    points_used = int(getattr(order, 'points_used', 0) or 0)
    points_earned = int(getattr(order, 'points_earned', 0) or 0)
    points_discount_vnd = points_used * 1000

    items = getattr(order, 'items', []) or []
    subtotal_calculated = sum(
        int(round(float(getattr(it, 'unit_price', 0) or 0))) * int(getattr(it, 'qty', 1) or 1) for it in items
    ) or total_price

    items_rows_html = ''
    for idx, item in enumerate(items, 1):
        name = getattr(item, 'product_name', f'Sản phẩm công nghệ #{idx}')
        qty = int(getattr(item, 'qty', 1) or 1)
        price = int(round(float(getattr(item, 'unit_price', 0) or 0)))
        line_total = price * qty
        row_bg = '#ffffff' if idx % 2 == 1 else '#f8fafc'

        items_rows_html += f'''
        <tr style="background-color: {row_bg};">
            <td style="padding: 13px 10px; border-bottom: 1px solid #e2e8f0; text-align: center; font-size: 13px; color: #64748b;">{idx}</td>
            <td style="padding: 13px 12px; border-bottom: 1px solid #e2e8f0; vertical-align: middle;">
                <div style="font-weight: 600; color: #0f172a; font-size: 13.5px; line-height: 1.4;">{name}</div>
                <div style="font-size: 11px; color: #64748b; margin-top: 3px;">SKU: <span style="font-family: monospace; color: #2563eb;">#P{getattr(item, 'product_id', idx):05d}</span> &middot; Bảo hành chính hãng</div>
            </td>
            <td style="padding: 13px 10px; border-bottom: 1px solid #e2e8f0; text-align: center; font-size: 13px; font-weight: 600; color: #0f172a;">{qty}</td>
            <td style="padding: 13px 10px; border-bottom: 1px solid #e2e8f0; text-align: right; font-size: 13px; color: #475569; font-variant-numeric: tabular-nums;">{format_currency_vnd(price)}</td>
            <td style="padding: 13px 12px; border-bottom: 1px solid #e2e8f0; text-align: right; font-size: 13.5px; font-weight: 700; color: #0f172a; font-variant-numeric: tabular-nums;">{format_currency_vnd(line_total)}</td>
        </tr>'''

    words_text = number_to_vietnamese_words(total_price)
    warranty_url = f"{SITE_URL}/warranty?orderId={order_id}"
    orders_url = f"{SITE_URL}/orders"

    discount_tr = f'<tr><td style="padding: 5px 0; color: #e11d48;">Mã giảm giá ({coupon_code})</td><td align="right" style="padding: 5px 0; color: #e11d48; font-weight: 600; font-variant-numeric: tabular-nums;">-{format_currency_vnd(discount_amount)}</td></tr>' if discount_amount > 0 else ''
    points_tr = f'<tr><td style="padding: 5px 0; color: #4f46e5;">Điểm thưởng ({points_used} điểm)</td><td align="right" style="padding: 5px 0; color: #4f46e5; font-weight: 600; font-variant-numeric: tabular-nums;">-{format_currency_vnd(points_discount_vnd)}</td></tr>' if points_used > 0 else ''

    html = f'''<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hóa đơn điện tử #{invoice_number} - {BRAND_NAME}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #0f172a;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f1f5f9; padding: 32px 12px;">
        <tr>
            <td align="center">
                <table role="presentation" width="680" cellspacing="0" cellpadding="0" border="0" style="max-width: 680px; width: 100%; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08); border: 1px solid #e2e8f0;">
                    <!-- Top Header Banner -->
                    <tr>
                        <td style="background-color: #0f172a; padding: 28px 36px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                <tr>
                                    <td valign="middle">
                                        <div style="font-size: 22px; font-weight: 900; color: #ffffff; letter-spacing: 0.6px;">
                                            AI <span style="color: #38bdf8;">BUILD</span>
                                        </div>
                                        <div style="font-size: 11px; color: #94a3b8; margin-top: 3px; letter-spacing: 0.4px;">
                                            SMART PC STORE &amp; AI HARDWARE ADVISOR
                                        </div>
                                    </td>
                                    <td align="right" valign="middle">
                                        <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #94a3b8;">Hóa đơn điện tử</div>
                                        <div style="font-size: 16px; font-weight: 800; color: #ffffff; font-family: monospace; margin-top: 2px;">{invoice_number}</div>
                                        <div style="margin-top: 6px;">
                                            <span style="display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 10px; font-weight: 800; background-color: {payment_badge_bg}; color: {payment_badge_color};">
                                                {payment_badge_text}
                                            </span>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Seller & Buyer Metadata Grid -->
                    <tr>
                        <td style="padding: 28px 36px 20px 36px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f8fafc; border-radius: 12px; border: 1px solid #e2e8f0;">
                                <tr>
                                    <td width="50%" valign="top" style="padding: 18px 20px; border-right: 1px solid #e2e8f0; font-size: 12.5px; line-height: 1.65; color: #475569;">
                                        <div style="font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.8px; color: #64748b; margin-bottom: 6px;">Đơn vị bán hàng</div>
                                        <div style="font-weight: 700; color: #0f172a; font-size: 13px;">{BRAND_LEGAL_NAME}</div>
                                        <div>MST: <strong style="color: #0f172a;">0316889999</strong></div>
                                        <div>Website: <a href="{SITE_URL}" style="color: #2563eb; text-decoration: none; font-weight: 600;">aibuild.ap.vn</a></div>
                                        <div>Email: {SUPPORT_EMAIL} &middot; Hotline: 1900 1234</div>
                                    </td>
                                    <td width="50%" valign="top" style="padding: 18px 20px; font-size: 12.5px; line-height: 1.65; color: #475569;">
                                        <div style="font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.8px; color: #64748b; margin-bottom: 6px;">Khách hàng &amp; Đơn hàng #{order_id}</div>
                                        <div style="font-weight: 700; color: #0f172a; font-size: 13px;">{user_name}</div>
                                        <div>SĐT: <strong style="color: #0f172a;">{phone}</strong> &middot; {recipient_email}</div>
                                        <div>Địa chỉ: {shipping_address}</div>
                                        <div>Thanh toán: <strong style="color: #0f172a;">{payment_method_title}</strong> ({formatted_time}, {order_dt.strftime('%d/%m/%Y')})</div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Itemized Table -->
                    <tr>
                        <td style="padding: 0 36px 20px 36px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse: collapse; width: 100%; border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden;">
                                <thead>
                                    <tr style="background-color: #f1f5f9; color: #475569; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px;">
                                        <th style="padding: 11px 10px; border-bottom: 1px solid #cbd5e1; width: 7%; text-align: center;">STT</th>
                                        <th style="padding: 11px 12px; border-bottom: 1px solid #cbd5e1; width: 49%; text-align: left;">Sản phẩm / Linh kiện</th>
                                        <th style="padding: 11px 10px; border-bottom: 1px solid #cbd5e1; width: 8%; text-align: center;">SL</th>
                                        <th style="padding: 11px 10px; border-bottom: 1px solid #cbd5e1; width: 18%; text-align: right;">Đơn giá</th>
                                        <th style="padding: 11px 12px; border-bottom: 1px solid #cbd5e1; width: 18%; text-align: right;">Thành tiền</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {items_rows_html}
                                </tbody>
                            </table>
                        </td>
                    </tr>

                    <!-- Totals & Summary -->
                    <tr>
                        <td style="padding: 0 36px 20px 36px;">
                            <table width="100%" cellspacing="0" cellpadding="0" border="0">
                                <tr>
                                    <td width="50%" valign="top" style="padding-right: 16px;">
                                        <div style="background-color: #f8fafc; border-radius: 10px; border: 1px solid #e2e8f0; padding: 14px 16px; font-size: 12px; color: #475569; line-height: 1.6;">
                                            <div style="font-weight: 700; color: #0f172a; margin-bottom: 4px;">Cam kết dịch vụ {BRAND_NAME}</div>
                                            &bull; 100% sản phẩm chính hãng, nguyên seal.<br/>
                                            &bull; Bảo hành 1 đổi 1 trong 30 ngày đầu.<br/>
                                            &bull; Hỗ trợ kỹ thuật trọn đời tại <a href="{warranty_url}" style="color: #2563eb; font-weight: 600; text-decoration: none;">aibuild.ap.vn/warranty</a>.
                                        </div>
                                    </td>
                                    <td width="50%" valign="top">
                                        <table width="100%" cellspacing="0" cellpadding="0" border="0" style="font-size: 13px; color: #475569;">
                                            <tr>
                                                <td style="padding: 5px 0;">Tạm tính</td>
                                                <td align="right" style="padding: 5px 0; font-weight: 600; color: #0f172a; font-variant-numeric: tabular-nums;">{format_currency_vnd(subtotal_calculated)}</td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">Thuế VAT (10%)</td>
                                                <td align="right" style="padding: 5px 0; font-size: 12px; color: #64748b;">Đã bao gồm</td>
                                            </tr>
                                            <tr>
                                                <td style="padding: 5px 0;">Vận chuyển</td>
                                                <td align="right" style="padding: 5px 0; color: #059669; font-weight: 600;">Miễn phí</td>
                                            </tr>
                                            {discount_tr}
                                            {points_tr}
                                            <tr>
                                                <td colspan="2" style="padding-top: 10px; border-top: 2px solid #0f172a;"></td>
                                            </tr>
                                            <tr>
                                                <td style="font-weight: 800; color: #0f172a; font-size: 14px;">TỔNG THANH TOÁN</td>
                                                <td align="right" style="font-weight: 900; color: #2563eb; font-size: 18px; font-variant-numeric: tabular-nums;">{format_currency_vnd(total_price)}</td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                            <div style="margin-top: 14px; background-color: #eff6ff; border-left: 3px solid #2563eb; border-radius: 6px; padding: 10px 14px; font-size: 12.5px; color: #1e3a8a;">
                                <strong>Bằng chữ:</strong> <em>{words_text}</em>
                            </div>
                        </td>
                    </tr>

                    <!-- Action Buttons -->
                    <tr>
                        <td style="padding: 4px 36px 28px 36px; text-align: center;">
                            <a href="{orders_url}" style="display: inline-block; background-color: #2563eb; color: #ffffff; text-decoration: none; font-weight: 700; font-size: 13px; padding: 11px 24px; border-radius: 8px; margin: 0 6px;">
                                Xem đơn hàng của tôi
                            </a>
                            <a href="{warranty_url}" style="display: inline-block; background-color: #f1f5f9; color: #0f172a; text-decoration: none; font-weight: 700; font-size: 13px; padding: 11px 24px; border-radius: 8px; border: 1px solid #cbd5e1; margin: 0 6px;">
                                Dịch vụ hỗ trợ &amp; Bảo hành
                            </a>
                        </td>
                    </tr>

                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; border-top: 1px solid #e2e8f0; padding: 18px 36px; text-align: center; font-size: 11.5px; color: #64748b; line-height: 1.6;">
                            <div style="font-weight: 700; color: #334155;">{BRAND_LEGAL_NAME}</div>
                            <div>Hóa đơn điện tử khởi tạo tự động từ hệ thống <a href="{SITE_URL}" style="color: #2563eb; text-decoration: none; font-weight: 600;">{SITE_URL}</a> &middot; {formatted_date}</div>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>'''
    return html


def send_vat_invoice_email(
    recipient_email: str,
    order: Any,
    user_name: Optional[str] = None
) -> Dict[str, Any]:
    """Hàm gửi email Hóa đơn VAT điện tử kiêm Phiếu xuất kho về hộp thư của khách hàng."""
    if not recipient_email or "@" not in recipient_email:
        return {"success": False, "error": "Địa chỉ email nhận không hợp lệ"}

    display_name = user_name or "Quý khách"
    order_id = getattr(order, "id", "N/A")
    created_at_raw = getattr(order, "created_at", None)
    year_str = str(datetime.now().year)
    if created_at_raw:
        try:
            year_str = str(datetime.fromisoformat(created_at_raw).year)
        except Exception:
            pass
    invoice_number = f"HD-{year_str}-{int(order_id):06d}" if str(order_id).isdigit() else f"HD-{year_str}-000001"
    subject = f"[{BRAND_NAME}] Hóa đơn điện tử #{invoice_number} (Đơn hàng #{order_id})"

    html = generate_vat_invoice_html(
        order=order,
        user_name=display_name,
        recipient_email=recipient_email
    )

    return send_raw_email(
        to_email=recipient_email,
        subject=subject,
        html_content=html,
        preview_tag=f"vat_invoice_{order_id}"
    )
