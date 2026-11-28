from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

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


@router.post("/cart-reserve")
async def reserve_or_release_cart_stock(payload: CartReserveRequest):
    """
    Đồng bộ trừ/hoàn số lượng tồn kho sản phẩm theo thời gian thực ngay khi khách bỏ vào giỏ hàng hoặc chỉnh sửa giỏ hàng:
    - delta < 0: Trừ tồn kho sản phẩm tương ứng với số lượng bỏ vào giỏ. Khi về 0 sản phẩm tự động chuyển sang Hết hàng.
    - delta > 0: Hoàn lại tồn kho khi khách giảm số lượng hoặc xóa sản phẩm khỏi giỏ hàng.
    - Tự động commit xuống PostgreSQL (DBeaver) và MongoDB (MongoDB Compass).
    """
    product = store.get_product(payload.productId)
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")

    delta = int(payload.delta or 0)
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
    return [serialize_product(item) for item in items]


@router.post("/check-compatibility")
async def check_compatibility(payload: CompatibilityRequest):
    return build_compatibility_report(payload.selected_product_ids)


@router.get("/{product_id}")
async def get_product(product_id: str):
    item = store.get_product(product_id)
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    return serialize_product(item)
