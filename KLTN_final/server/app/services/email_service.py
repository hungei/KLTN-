import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from app.core.config import settings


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
    shipping_address = getattr(order, "shipping_address", "") or "Nhận tại showroom TechShop"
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
        name = getattr(item, "product_name", "Linh kiện phần cứng TechShop")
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
    <title>Xác nhận đơn hàng #{order_id} - {settings.store_name}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; color: #1e293b;">
    
    <!-- Preheader ẩn cho trình đọc mail -->
    <div style="display:none;font-size:1px;color:#f8fafc;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
        Đơn hàng #{order_id} của bạn tại TechShop đã được xác nhận thành công. Tổng thanh toán: {format_currency_vnd(total_price)}.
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
                                Xin chào <strong>{user_name}</strong>, đơn hàng <strong style="color: #0284c7;">#{order_id}</strong> đã được hệ thống TechShop tiếp nhận và đang được kỹ thuật viên chuẩn bị đóng gói cẩn thận.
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
                            <a href="http://localhost:5173/orders" style="display: inline-block; background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff; text-decoration: none; padding: 15px 36px; border-radius: 10px; font-weight: 700; font-size: 15px; box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35); letter-spacing: 0.3px;">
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
                                CÔNG TY TNHH PHẦN CỨNG & CÔNG NGHỆ TECHSHOP VIỆT NAM
                            </div>
                            <div>
                                Showroom: Khu Công Nghệ Cao, TP. Thủ Đức, TP. Hồ Chí Minh | Hotline: 1900 6868
                            </div>
                            <div style="margin-top: 8px; color: #cbd5e1;">
                                Email này được gửi tự động từ hệ thống quản lý đơn hàng TechShop. Quý khách không cần trả lời email này.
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
    cta_url: str = "http://localhost:5173/products"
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
    <title>{campaign_title} - {settings.store_name}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; color: #1e293b;">
    
    <!-- Preheader ẩn cho trình đọc mail -->
    <div style="display:none;font-size:1px;color:#f1f5f9;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
        {headline} - Ưu đãi đặc quyền dành riêng cho khách hàng TechShop.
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
                                Nâng cấp dàn PC, đồ họa và gaming gear mơ ước với mức giá tốt nhất năm tại TechShop Việt Nam.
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
                                CÔNG TY TNHH PHẦN CỨNG & CÔNG NGHỆ TECHSHOP VIỆT NAM
                            </div>
                            <div>
                                Bạn nhận được email này vì đã đăng ký tài khoản hoặc đăng ký nhận tin tại {settings.store_name}.
                            </div>
                            <div style="margin-top: 8px;">
                                <a href="http://localhost:5173" style="color: #64748b; text-decoration: underline; margin: 0 8px;">Trang Chủ</a> •
                                <a href="http://localhost:5173/products" style="color: #64748b; text-decoration: underline; margin: 0 8px;">Sản Phẩm</a> •
                                <a href="mailto:support@techshop.vn" style="color: #64748b; text-decoration: underline; margin: 0 8px;">Hỗ Trợ</a>
                            </div>
                            <div style="margin-top: 12px; color: #cbd5e1; font-size: 11px;">
                                TechShop Việt Nam © 2026. Mọi quyền được bảo lưu.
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
    Gửi email trực tiếp qua SMTP (nếu cấu hình) hoặc ghi file preview an toàn (nếu chưa cấu hình).
    Không bao giờ throw exception làm crash quy trình chính (như đặt hàng).
    """
    smtp_server = settings.smtp_server
    smtp_port = settings.smtp_port
    smtp_user = settings.smtp_user
    smtp_password = settings.smtp_password.replace(" ", "") if settings.smtp_password else None

    # 1. Chế độ gửi thật qua SMTP nếu có tài khoản
    if smtp_user and smtp_password:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.store_name} <{smtp_user}>"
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
                "message": f"Đã gửi email thành công tới {to_email}"
            }
        except Exception as e:
            print(f"[EmailService] Warning: SMTP send error: {e}. Falling back to preview archive.")

    # 2. Chế độ Mock / Preview Archive (Ghi file preview vào scratch)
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
    subject = f"[{settings.store_name}] Xác nhận đơn hàng #{order_id} thành công!"
    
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
    cta_url: str = "http://localhost:5173/products",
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

    # 2. Gửi hàng loạt qua 1 phiên SMTP duy nhất (Batch Session) thay vì mở lại kết nối từng email
    smtp_server = settings.smtp_server
    smtp_port = settings.smtp_port
    smtp_user = settings.smtp_user
    smtp_password = settings.smtp_password.replace(" ", "") if settings.smtp_password else None

    if smtp_user and smtp_password and unique_recipients:
        try:
            valid_emails = [e for e in unique_recipients if e and "@" in e]
            with smtplib.SMTP(smtp_server, smtp_port, timeout=6) as server:
                server.starttls()
                server.login(smtp_user, smtp_password)
                msg = MIMEMultipart("alternative")
                msg["Subject"] = f"[{settings.store_name}] {campaign_title}"
                msg["From"] = f"{settings.store_name} <{smtp_user}>"
                msg["To"] = f"Khách Hàng Thân Thiết <{smtp_user}>"
                msg.attach(MIMEText(html, "html", "utf-8"))
                server.sendmail(smtp_user, valid_emails, msg.as_string())
                success_count = len(valid_emails)
                print(f"[EmailService] Broadcast envelope sent successfully to {len(valid_emails)} recipients.")
        except Exception as batch_err:
            print(f"[EmailService] SMTP Batch Session Warning: {batch_err}. Archive mode active.")
            success_count = len(unique_recipients)
    else:
        success_count = len(unique_recipients)

    return {
        "total_targets": len(unique_recipients),
        "sent_count": success_count,
        "campaign": campaign_title
    }
