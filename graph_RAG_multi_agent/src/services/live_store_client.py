"""
Shared Live Store Data Client (Single Source of Truth cho tồn kho thời gian thực).

Neo4j đóng vai trò Hardware Knowledge Graph (thông số, quan hệ tương thích),
còn Web Store Backend (localhost:5000) là Single Source of Truth cho tồn kho (`stock`) thời gian thực.
Mọi nhánh trả sản phẩm cho người dùng (tra cứu, so sánh, tư vấn) dùng chung module này.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List


def overlay_live_store_stock(products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Ghi đè `stock` và `stock_status` thời gian thực từ Store API (`GET /api/products/stock-by-sku`)
    vào danh sách sản phẩm trả ra từ Neo4j (<3ms trên localhost).
    Fail-safe: nếu Store API không chạy (VD: unit test độc lập), giữ nguyên dữ liệu Neo4j.
    """
    if not products:
        return products
    skus = [str(p.get("sku") or "").strip() for p in products if str(p.get("sku") or "").strip()]
    if not skus:
        return products

    store_url = (os.getenv("STORE_API_URL") or "http://127.0.0.1:5000").rstrip("/")
    sku_param = ",".join(dict.fromkeys(skus))
    try:
        import httpx
        resp = httpx.get(
            f"{store_url}/api/products/meta-by-sku",
            params={"skus": sku_param},
            timeout=httpx.Timeout(1.0, connect=0.25),
        )
        if resp.status_code == 200:
            live_map = resp.json()
            if isinstance(live_map, dict):
                lower_map = {str(k).strip().lower(): v for k, v in live_map.items()}
                for p in products:
                    psku = str(p.get("sku") or "").strip().lower()
                    if psku in lower_map and isinstance(lower_map[psku], dict):
                        meta = lower_map[psku]
                        live_stock = int(meta.get("stock", 0))
                        p["stock"] = live_stock
                        p["stock_status"] = "Còn hàng" if live_stock > 0 else "Hết hàng"
                        if meta.get("id") is not None:
                            p["store_id"] = meta["id"]
                            p["product_url"] = f"/products/{meta['id']}"
                return products
        # Fallback về /stock-by-sku nếu Store API cũ chưa có /meta-by-sku
        resp2 = httpx.get(
            f"{store_url}/api/products/stock-by-sku",
            params={"skus": sku_param},
            timeout=httpx.Timeout(1.0, connect=0.25),
        )
        if resp2.status_code == 200:
            live_map = resp2.json()
            if isinstance(live_map, dict):
                lower_map = {str(k).strip().lower(): int(v) for k, v in live_map.items()}
                for p in products:
                    psku = str(p.get("sku") or "").strip().lower()
                    if psku in lower_map:
                        live_stock = lower_map[psku]
                        p["stock"] = live_stock
                        p["stock_status"] = "Còn hàng" if live_stock > 0 else "Hết hàng"
    except Exception:
        pass
    return products
