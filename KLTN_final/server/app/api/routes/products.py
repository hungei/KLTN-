import math
import re
from collections import defaultdict
from typing import Any
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, Field

from app.api.routes.admin import _notify_ai_advisor_product_sync
from app.services.hardware import build_compatibility_report, list_categories, list_technical_attributes, serialize_product
from app.services.data_store import store

router = APIRouter()


class CompatibilityRequest(BaseModel):
    selected_product_ids: list[int] = Field(alias="selectedProductIds")


class CartReserveRequest(BaseModel):
    productId: Any
    delta: int  # Âm (-qty) khi bỏ vào giỏ hàng; Dương (+qty) khi giảm/xóa khỏi giỏ hàng


@router.get("/stock-map")
async def get_live_stock_map():
    """Trả về bản đồ tồn kho thời gian thực {product_id: stock} của toàn bộ sản phẩm để đồng bộ tức thì với Frontend."""
    return {str(p.id): max(0, int(p.stock or 0)) for p in store.products.values()}


@router.get("/stock-by-sku")
async def get_live_stock_by_sku(skus: str | None = None):
    """Trả về tồn kho thời gian thực theo mã SKU ({sku: stock}) để AI Advisor đọc trực tiếp (<2ms, không lệch kho)."""
    if skus:
        wanted = {s.strip().lower() for s in skus.split(",") if s.strip()}
        return {
            str(p.sku).strip(): max(0, int(p.stock or 0))
            for p in store.products.values()
            if getattr(p, "sku", None) and str(p.sku).strip().lower() in wanted
        }
    return {
        str(p.sku).strip(): max(0, int(p.stock or 0))
        for p in store.products.values()
        if getattr(p, "sku", None)
    }


@router.get("/meta-by-sku")
async def get_live_meta_by_sku(skus: str | None = None):
    """Trả về tồn kho + ID sản phẩm thật ({sku: {id, stock}}) để AI Advisor gắn hyperlink /products/{id} chính xác."""
    wanted = {s.strip().lower() for s in (skus or "").split(",") if s.strip()} if skus else None
    out = {}
    for p in store.products.values():
        psku = str(getattr(p, "sku", "") or "").strip()
        if not psku:
            continue
        if wanted is not None and psku.lower() not in wanted:
            continue
        out[psku] = {"id": p.id, "stock": max(0, int(p.stock or 0))}
    return out


_CART_RESERVE_HITS: dict[str, list[float]] = {}


@router.post("/cart-reserve")
async def reserve_or_release_cart_stock(
    payload: CartReserveRequest,
    request: Request,
    background_tasks: BackgroundTasks,
):
    """
    Đồng bộ trừ/hoàn số lượng tồn kho sản phẩm theo thời gian thực ngay khi khách bỏ vào giỏ hàng hoặc chỉnh sửa giỏ hàng:
    - Giới hạn tốc độ theo IP (tối đa 30 yêu cầu/phút) và biên độ |delta| <= 10 để chống tấn công cạn kho (Inventory DoS).
    """
    import time
    client_ip = request.client.host if request.client else "unknown"
    now_ts = time.time()
    recent = [t for t in _CART_RESERVE_HITS.get(client_ip, []) if now_ts - t < 60]
    if len(recent) >= 30:
        raise HTTPException(status_code=429, detail="Thao tác giỏ hàng quá nhanh, vui lòng thử lại sau ít giây.")
    recent.append(now_ts)
    _CART_RESERVE_HITS[client_ip] = recent

    delta = int(payload.delta or 0)
    if abs(delta) > 10:
        raise HTTPException(status_code=400, detail="Số lượng cập nhật mỗi lần không hợp lệ (tối đa 10 sản phẩm/lần)")

    product = store.get_product(payload.productId)
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")

    if delta < 0:
        need = abs(delta)
        current_stock = max(0, int(product.stock or 0))
        if current_stock <= 0:
            raise HTTPException(status_code=400, detail=f"Sản phẩm '{product.name}' đã hết hàng")
        if current_stock < need:
            raise HTTPException(
                status_code=400,
                detail=f"Sản phẩm '{product.name}' chỉ còn {current_stock} sản phẩm trong kho",
            )
        product.stock = current_stock - need
    elif delta > 0:
        product.stock = max(0, int(product.stock or 0)) + delta

    store.persist()

    # Đồng bộ tức thì tồn kho mới sang AI Advisor (Neo4j) và xóa cache tồn kho cũ
    prod_dict = {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "price": product.price,
        "category": product.category,
        "stock": int(product.stock),
        "description": product.description,
        "productType": product.product_type,
        "component_type": getattr(product, "component_type", None),
        "technical_attributes": getattr(product, "technical_attributes", {}),
        "stock_only": True,
    }
    background_tasks.add_task(_notify_ai_advisor_product_sync, prod_dict)

    return {
        "productId": product.id,
        "stock": int(product.stock),
        "inStock": int(product.stock) > 0,
    }


@router.get("/categories")
async def get_categories():
    return list_categories()


@router.get("/technical-attributes")
async def get_technical_attributes():
    return list_technical_attributes()


def _is_valid_showcase_product(p: Any) -> bool:
    name = str(getattr(p, "name", "") or "").strip()
    if len(name) < 4:
        return False
    low = name.lower()
    if "test" in low or low in ("hung", "hungne", "demo", "abc") or re.fullmatch(r"\d+", name):
        return False
    price = float(getattr(p, "price", 0) or 0)
    stock = int(getattr(p, "stock", 0) or 0)
    return price >= 50_000 and stock > 0


@router.get("/featured")
async def get_featured_products(limit: int = 4):
    """
    Thuật toán xếp hạng Sản phẩm Nổi bật & Bán chạy (Weighted Popularity Score):
    Score = 4.0 * ln(1 + sold_qty) + 1.5 * avg_rating * ln(1 + review_count)
          + 0.15 * discount_pct + 1.2 * has_3d + 0.5 * (stock >= 5)
    - Chỉ chọn sản phẩm còn hàng (stock > 0), có giá hợp lệ (>= 50,000đ), loại bỏ bản ghi test.
    - Nhóm Phần cứng đảm bảo đa dạng danh mục linh kiện (CPU, GPU, Mainboard, RAM, Case...).
    """
    limit = max(1, min(limit, 12))

    # 1. Tổng hợp lượt bán thực tế từ đơn hàng (loại đơn đã hủy)
    sold_by_pid: dict[str, int] = defaultdict(int)
    for order in store.list_orders():
        status_low = str(getattr(order, "status", "") or "").lower()
        if status_low in ("cancelled", "canceled", "rejected"):
            continue
        for item in (getattr(order, "items", None) or []):
            pid = str(getattr(item, "product_id", "") or "")
            qty = int(getattr(item, "quantity", 1) or 1)
            if pid:
                sold_by_pid[pid] += max(0, qty)

    # 2. Tổng hợp điểm đánh giá trung bình và số lượt đánh giá từ reviews
    rating_sum: dict[str, float] = defaultdict(float)
    rating_cnt: dict[str, int] = defaultdict(int)
    for rev in store.reviews.values():
        pid = str(getattr(rev, "product_id", "") or "")
        val = float(getattr(rev, "rating", 0) or 0)
        if pid and val > 0:
            rating_sum[pid] += val
            rating_cnt[pid] += 1

    # 3. Chấm điểm từng sản phẩm hợp lệ
    scored_items = []
    for p in store.products.values():
        if not _is_valid_showcase_product(p):
            continue
        pid = str(p.id)
        sold = sold_by_pid.get(pid, 0)
        rcnt = rating_cnt.get(pid, 0)
        avg_r = (rating_sum[pid] / rcnt) if rcnt > 0 else float(getattr(p, "rating", 0) or 0)

        price = float(getattr(p, "price", 0) or 0)
        orig_price = float(getattr(p, "original_price", 0) or 0)
        disc_pct = float(getattr(p, "discount", 0) or 0)
        if disc_pct <= 0 and orig_price > price > 0:
            disc_pct = ((orig_price - price) / orig_price) * 100.0

        tech = getattr(p, "technical_attributes", None) or {}
        has_3d = 1.0 if (isinstance(tech, dict) and tech.get("model3d")) else 0.0
        has_img = 1.0 if (getattr(p, "image_urls", None) or getattr(p, "image", None)) else 0.0
        stock = int(getattr(p, "stock", 0) or 0)

        # Xếp hạng đơn giản, minh bạch theo đánh giá thực tế của khách hàng (điểm sao trung bình & số lượt đánh giá thật),
        # kết hợp lượt bán thực tế làm tiêu chí phụ khi bằng điểm.
        score = round(avg_r * 10.0 + min(rcnt, 50) * 1.5 + min(sold, 50) * 0.5, 3)

        ser = serialize_product(p)
        ser["soldCount"] = sold
        ser["reviewCount"] = rcnt
        ser["rating"] = round(avg_r, 1) if rcnt > 0 else 0.0
        ser["avgRating"] = round(avg_r, 1) if rcnt > 0 else 0.0
        ser["featuredScore"] = score
        ser["discountPercent"] = round(disc_pct, 1)
        scored_items.append((rcnt > 0, avg_r, rcnt, sold, stock, ser))

    scored_items.sort(key=lambda x: (x[0], x[1], x[2], x[3], x[4]), reverse=True)

    laptops = [x[5] for x in scored_items if str(x[5].get("category", "")).lower() == "laptop"][:limit]

    # Phần cứng nổi bật: ưu tiên đa dạng loại linh kiện (CPU, GPU, Mainboard, RAM...)
    hw_pool = [x[5] for x in scored_items if str(x[5].get("category", "")).lower() in ("linhkien", "pc")]
    components = []
    seen_types = set()
    for item in hw_pool:
        ctype = str(item.get("componentType") or item.get("component_type") or "").lower()
        if ctype and ctype not in seen_types:
            components.append(item)
            seen_types.add(ctype)
            if len(components) >= limit:
                break
    if len(components) < limit:
        picked_ids = {c.get("id") for c in components}
        for item in hw_pool:
            if item.get("id") not in picked_ids:
                components.append(item)
                if len(components) >= limit:
                    break

    # Ưu đãi trong tuần: ưu tiên giảm giá sâu nhất (còn hàng)
    deals_pool = [x[5] for x in scored_items if (x[5].get("discountPercent") or 0) > 0]
    deals_pool.sort(key=lambda d: (d.get("discountPercent", 0), d.get("featuredScore", 0)), reverse=True)
    weekly_deals = deals_pool[:2]

    # Mặt hàng bán chạy tổng hợp (20 sản phẩm top đầu đa dạng nhóm cho carousel Mặt hàng bán chạy)
    bestsellers_all = []
    seen_bs_ids = set()
    # Lấy cân đối từ các nhóm: laptop, monitor/pc, linhkien (đa dạng), phụ kiện
    def _pick_group(pred, max_n):
        picked = 0
        for _, _, _, _, _, ser in scored_items:
            if ser.get("id") in seen_bs_ids:
                continue
            if pred(ser):
                bestsellers_all.append(ser)
                seen_bs_ids.add(ser.get("id"))
                picked += 1
                if picked >= max_n:
                    break

    _pick_group(lambda s: str(s.get("category", "")).lower() == "laptop", 6)
    _pick_group(lambda s: str(s.get("category", "")).lower() in ("monitor", "pc") or str(s.get("componentType") or "").lower() == "monitor", 5)
    _pick_group(lambda s: str(s.get("category", "")).lower() == "linhkien" and str(s.get("componentType") or "").lower() not in ("mouse", "keyboard", "audio", "accessory"), 6)
    _pick_group(lambda s: str(s.get("category", "")).lower() in ("accessory", "phukien", "mouse", "keyboard", "audio") or str(s.get("componentType") or "").lower() in ("mouse", "keyboard", "audio", "accessory"), 5)
    bestsellers_all.sort(key=lambda d: (d.get("reviewCount", 0) > 0, d.get("rating", 0), d.get("reviewCount", 0), d.get("soldCount", 0)), reverse=True)

    return {
        "laptops": laptops,
        "components": components,
        "weeklyDeals": weekly_deals,
        "bestsellers": bestsellers_all,
        "algorithm": "CustomerRatingFirst(avg_rating, review_count, sold_count)",
    }


@router.get("")
async def list_products(
    q: str | None = None,
    type: str | None = None,
    category: str | None = None,
    component_type: str | None = None,
    product_type: str | None = None,
):
    items = store.list_products(
        query=q,
        category=category or type,
        component_type=component_type,
        product_type=product_type,
    )
    items_sorted = sorted(items, key=lambda x: int(getattr(x, "id", 0) or 0), reverse=True)
    return [serialize_product(item) for item in items_sorted]


@router.post("/check-compatibility")
async def check_compatibility(payload: CompatibilityRequest):
    return build_compatibility_report(payload.selected_product_ids)


@router.get("/{product_id}")
async def get_product(product_id: str):
    item = store.get_product(product_id)
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    return serialize_product(item)
