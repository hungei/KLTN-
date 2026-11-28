"""
TechShop Advisor MCP (Model Context Protocol) Server.

Cung cấp chuẩn giao tiếp MCP cho các tác vụ:
1. Gửi email báo giá cấu hình PC cho khách hàng (Email Tool)
2. Kiểm tra tương thích phần cứng theo luật Knowledge Graph Neo4j
3. Tra cứu nhanh thông tin và tình trạng linh kiện máy tính
"""

import json
from typing import Optional
from mcp.server.fastmcp import FastMCP

from src.tools.email_tool import send_quote_email
from src.database.cypher_queries import (
    check_cpu_mainboard_compatibility,
    get_component_by_name,
)

mcp = FastMCP("TechShop-Advisor-MCP")


@mcp.tool()
def send_customer_quote_email(
    to_email: str,
    components_json: str,
    total_price: float,
    notes: str = ""
) -> str:
    """
    Gửi email báo giá cấu hình PC chi tiết cho khách hàng qua email.
    
    Args:
        to_email: Địa chỉ email người nhận (ví dụ: khachhang@gmail.com)
        components_json: Chuỗi JSON danh sách các linh kiện [{'name': '...', 'category': '...', 'price_vnd': ...}]
        total_price: Tổng số tiền cấu hình PC (VNĐ)
        notes: Ghi chú đánh giá độ tương thích hoặc lời dặn kỹ thuật
    """
    try:
        if isinstance(components_json, str):
            components = json.loads(components_json)
        else:
            components = components_json
    except Exception as e:
        return f"Lỗi định dạng danh sách linh kiện: {e}"

    res = send_quote_email(
        to_email=to_email,
        components=components,
        total_price=total_price,
        notes=notes
    )
    return json.dumps(res, ensure_ascii=False)


@mcp.tool()
def verify_cpu_mainboard(cpu_name: str, mainboard_name: str) -> str:
    """
    Kiểm tra tính tương thích socket và chipset giữa CPU và Mainboard thông qua Neo4j Knowledge Graph.
    
    Args:
        cpu_name: Tên bộ vi xử lý (ví dụ: 'Intel Core i5-13400' hoặc 'AMD Ryzen 5 7600')
        mainboard_name: Tên bo mạch chủ (ví dụ: 'B760M' hoặc 'B650')
    """
    result = check_cpu_mainboard_compatibility(cpu_name, mainboard_name)
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def search_component_specs(component_name: str) -> str:
    """
    Tra cứu thông số kỹ thuật, giá tham khảo và các đánh giá chuyên gia của một linh kiện.
    
    Args:
        component_name: Tên linh kiện cần tra cứu
    """
    comp = get_component_by_name(component_name)
    if not comp:
        return f"Không tìm thấy linh kiện '{component_name}' trong cơ sở tri thức."
    return json.dumps(comp, ensure_ascii=False)


if __name__ == "__main__":
    # Khởi chạy MCP Server qua standard I/O (hoặc SSE)
    mcp.run()
