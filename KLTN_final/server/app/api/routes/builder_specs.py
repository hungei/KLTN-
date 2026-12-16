"""
builder_specs.py — API routes for 3D PC Builder

Serves normalized spec data and Neo4j Knowledge Graph compatibility checking (with local fallback).
"""

import httpx
from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Any

from app.core.config import settings
from app.services.builder_data import load_all_builder_specs, check_builder_compatibility

router = APIRouter()


class BuilderCompatibilityRequest(BaseModel):
    selections: dict[str, dict[str, Any]] = Field(
        ...,
        description="Dict keyed by componentType, value is the full product dict with specs"
    )


def _extract_part_name(selections: dict[str, dict[str, Any]], *keys: str) -> str | None:
    for k in keys:
        item = selections.get(k)
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
            if name:
                return name
    return None


@router.get("/specs")
async def get_builder_specs():
    """Return all builder-ready specs from normalized data + prices."""
    return load_all_builder_specs()


@router.post("/check-compatibility")
async def check_compatibility(payload: BuilderCompatibilityRequest):
    """
    Kiểm tra tương thích phần cứng cho PC Builder 3D:
    - Ưu tiên truy vấn trực tiếp Neo4j Knowledge Graph qua AI Advisor (`POST /api/v1/validate-build`)
      để đồng bộ 100% nguồn tri thức với AI Chatbot (Single Source of Truth).
    - Tự động fallback sang `check_builder_compatibility()` cục bộ nếu AI Advisor/Neo4j tạm bận.
    """
    local_report = check_builder_compatibility(payload.selections)

    neo4j_payload = {
        "cpu": _extract_part_name(payload.selections, "cpu"),
        "mainboard": _extract_part_name(payload.selections, "motherboard", "mainboard"),
        "ram": _extract_part_name(payload.selections, "ram"),
        "gpu": _extract_part_name(payload.selections, "gpu", "vga"),
        "psu": _extract_part_name(payload.selections, "psu"),
        "cooler": _extract_part_name(payload.selections, "cpu_cooler", "cooler"),
        "case": _extract_part_name(payload.selections, "case"),
        "storage": _extract_part_name(payload.selections, "storage"),
    }
    selected_count = sum(1 for v in neo4j_payload.values() if v)
    if selected_count < 2:
        local_report["engine"] = "local_spec_check"
        local_report["passedRules"] = []
        return local_report

    advisor_base = (settings.ai_advisor_url or "http://127.0.0.1:8000").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.post(f"{advisor_base}/api/v1/validate-build", json=neo4j_payload)
        if resp.status_code == 200:
            kg = resp.json()
            # Lọc bỏ các cảnh báo nội bộ CSDL / gợi ý RAM đơn kênh gây nhiễu trên giao diện 3D
            # (cảnh báo thiếu dữ liệu CSDL tuyệt đối không được coi là lỗi xung đột phần cứng)
            _noisy_warn_kw = (
                "chưa đủ thông số xác thực trong csdl",
                "không tìm thấy bản ghi tương ứng",
                "cấu hình ram đơn kênh",
            )
            kg_errors = [
                e for e in (kg.get("errors") or [])
                if not any(k in str(e).lower() for k in _noisy_warn_kw)
            ]
            kg_warnings = [
                w for w in (kg.get("warnings") or [])
                if not any(k in str(w).lower() for k in _noisy_warn_kw)
            ]
            # Giữ thêm cảnh báo khe M.2 từ kiểm tra cục bộ nếu có
            for lw in local_report.get("warnings") or []:
                if "M.2" in lw and lw not in kg_warnings:
                    kg_warnings.append(lw)
            kg_details = kg.get("details") or {}
            tdp_val = int(kg_details.get("total_tdp_w") or local_report.get("estimatedTdp") or 0)
            return {
                "compatible": len(kg_errors) == 0,
                "errors": kg_errors,
                "warnings": kg_warnings,
                "passedRules": list(kg.get("passedRules") or []),
                "totalPrice": local_report.get("totalPrice", 0),
                "estimatedTdp": tdp_val,
                "engine": "neo4j_knowledge_graph",
            }
    except Exception:
        pass

    local_report["engine"] = "local_spec_fallback"
    local_report["passedRules"] = []
    return local_report
