"""Recommendation & Deep Lane Nodes for PC Building Consultation."""
from __future__ import annotations

import re
from typing import Dict, Any, List, Optional

from src.database.cypher_queries import (
    neo4j_db,
    get_components_by_category,
    validate_pc_build_rules,
    get_critique_data,
    get_component_by_name,
    get_compatible_mainboards,
    get_compatible_rams,
    get_gpu_candidates_for_workload,
    get_cpu_candidates_for_workload,
    check_cpu_mainboard_compatibility,
    check_cpu_gpu_bottleneck,
    check_mainboard_case_compatibility,
    check_cooler_case_compatibility,
    check_cooler_cpu_compatibility,
    check_psu_gpu_compatibility,
    check_physical_hardware_synergy,
    calculate_cpu_performance_index,
    is_ram_kit,
)
from src.services.workload_analyzer import analyze_workload, analyze_workload_dynamic
from src.agents.nodes.helpers import (
    get_component_price,
    _get_comp_price,
    _calculate_total_price,
    _calculate_holistic_score,
    _reconcile_markdown_prices,
    validate_and_repair_build,
    render_deterministic_markdown_table,
    categorize_owned_component,
)


def node_analyze_workload(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 0: Phân tích yêu cầu đa chiều từ user_query và xác định Adequacy Floor.
    Luôn tôn trọng ngân sách thật của khách hàng (không tự ý bịa ngân sách khi thiếu —
    việc hỏi làm rõ ngân sách đã được chốt chặn nhất quán ở Budget Gate của Router).
    """
    profile = analyze_workload(
        user_question=state["user_query"],
        budget_vnd=state.get("budget_vnd") or None
    )

    effective_budget = profile.budget_vnd

    # Tự động trích ngân sách Màn hình thật từ Neo4j nếu khách yêu cầu "bao gồm / kèm / cả màn hình"
    selected_monitor: Optional[Dict[str, Any]] = None
    total_budget_with_monitor: Optional[int] = None
    q_mon = f"{state.get('user_query', '')} {(state.get('metadata') or {}).get('original_query', '')}".lower()
    neg_mon = re.search(
        r"(?:không\s*(?:bao\s*)?gồm|chưa\s*(?:bao\s*)?gồm|chưa\s*tính|đã\s*có|có\s*sẵn|chỉ\s*(?:lấy|mua|build)?\s*(?:thùng\s*máy|case))\s*[^,\.\n]{0,20}màn\s*hình",
        q_mon,
    )
    want_mon = bool(
        re.search(
            r"(?:bao\s*gồm|gồm\s*luôn|gồm\s*cả|kèm\s*(?:luôn|theo)?|tính\s*luôn|có\s*luôn|mua\s*(?:kèm|thêm|luôn)|cả)\s*[^,\.\n]{0,20}màn\s*hình",
            q_mon,
        )
    ) and not neg_mon
    if want_mon and effective_budget and effective_budget >= 12_000_000:
        try:
            mon_cap = min(7_000_000, max(2_500_000, int(effective_budget * 0.20)))
            mons = get_components_by_category("Monitor", max_price=mon_cap, sort_by="price_desc", limit=3)
            if not mons:
                mons = get_components_by_category("Monitor", max_price=int(effective_budget * 0.28), sort_by="price_asc", limit=3)
            if mons:
                m_pick = mons[0]
                m_price = int(m_pick.get("price_vnd") or m_pick.get("price") or 0)
                if 1_000_000 <= m_price <= int(effective_budget * 0.35) and (effective_budget - m_price) >= 10_000_000:
                    total_budget_with_monitor = int(effective_budget)
                    selected_monitor = {
                        "name": m_pick.get("name"),
                        "price_vnd": m_price,
                        "sku": m_pick.get("sku") or "",
                    }
                    effective_budget = int(effective_budget - m_price)
                    print(
                        f"🖥️ [MONITOR RESERVATION] Trích {m_price:,} VND cho màn hình '{selected_monitor['name']}' "
                        f"-> Ngân sách thùng PC còn {effective_budget:,} VND / Tổng {total_budget_with_monitor:,} VND"
                    )
        except Exception as me:
            print(f"[node_analyze_workload] Monitor reservation warning: {me}")

    # Tạo Single Source of Truth `BuildConstraints` duy nhất cho toàn bộ pipeline (Proposer -> Critic -> Refiner -> Finalize)
    from src.services.build_constraints import BuildConstraints, detect_modify_target_categories
    u_prefs_init = extract_user_build_preferences(state.get("user_query", ""))
    owned_cats_init = {
        categorize_owned_component(c)
        for c in (state.get("owned_components") or [])
        if categorize_owned_component(c)
    }
    state_meta_w = state.get("metadata") or {}
    orig_q_w = str(state_meta_w.get("original_query") or state.get("user_query") or "")
    is_mod_prev = bool(state_meta_w.get("is_modifying_previous_build", False))
    bc = BuildConstraints(
        fixed_components=dict(u_prefs_init.get("fixed_components") or {}),
        brand_preferences=dict(u_prefs_init.get("brand_preferences") or {}),
        owned_categories=owned_cats_init,
        budget_ceiling=int(effective_budget or 0),
        total_budget_with_monitor=total_budget_with_monitor,
        selected_monitor=selected_monitor,
        workload_type=profile.workload_type,
        is_modifying_previous_build=is_mod_prev,
        target_modify_categories=detect_modify_target_categories(f"{orig_q_w} {state.get('user_query', '')}") if is_mod_prev else set(),
    )

    return {
        "workload_profile": {
            "workload_type": profile.workload_type,
            "workload_label": profile.workload_label,
            "budget_vnd": effective_budget,
            "total_budget_with_monitor": total_budget_with_monitor,
            "selected_monitor": selected_monitor,
            "build_constraints": bc.to_dict(),
            "has_explicit_budget": profile.has_explicit_budget,
            "parsed_req": {
                "raw_query": profile.parsed_req.raw_query,
                "primary_intent": profile.parsed_req.primary_intent,
                "target_resolution": profile.parsed_req.target_resolution,
                "target_fps": profile.parsed_req.target_fps,
                "target_apps": profile.parsed_req.target_apps,
                "multitasking_heavy": profile.parsed_req.multitasking_heavy,
                "storage_min_gb": profile.parsed_req.storage_min_gb,
                "future_upgrade_intent": profile.parsed_req.future_upgrade_intent,
                "special_notes": profile.parsed_req.special_notes,
            },
            "adequacy_floor": {
                "vram_min_gb": profile.adequacy_floor.vram_min_gb,
                "ram_min_gb": profile.adequacy_floor.ram_min_gb,
                "cpu_cores_min": profile.adequacy_floor.cpu_cores_min,
                "require_dedicated_gpu": profile.adequacy_floor.require_dedicated_gpu,
                "storage_min_gb": profile.adequacy_floor.storage_min_gb,
                "psu_min_w": profile.adequacy_floor.psu_min_w,
                "psu_headroom_pct": profile.adequacy_floor.psu_headroom_pct,
            },
            "sensitivities": {
                "gpu": profile.sensitivities.gpu,
                "cpu": profile.sensitivities.cpu,
                "ram": profile.sensitivities.ram,
                "storage": profile.sensitivities.storage,
                "mainboard": profile.sensitivities.mainboard,
                "psu": profile.sensitivities.psu,
                "cooler": profile.sensitivities.cooler,
            },
            "archetypes": [
                {
                    "name": a.name,
                    "label": a.label,
                    "description": a.description,
                    "target_spending_ratio": a.target_spending_ratio,
                    "component_weights": a.component_weights,
                }
                for a in profile.archetypes
            ],
            "allocation": {
                "gpu": profile.allocation.gpu,
                "cpu": profile.allocation.cpu,
                "mainboard": profile.allocation.mainboard,
                "ram": profile.allocation.ram,
                "psu": profile.allocation.psu,
                "storage": profile.allocation.storage,
                "cooler": profile.allocation.cooler,
                "case": profile.allocation.case,
            },
            "constraints": {
                "vram_min_gb": profile.constraints.vram_min_gb,
                "ram_min_gb": profile.constraints.ram_min_gb,
                "cpu_cores_min": profile.constraints.cpu_cores_min,
                "psu_headroom_pct": profile.constraints.psu_headroom_pct,
                "require_dedicated_gpu": profile.constraints.require_dedicated_gpu,
                "storage_min_gb": profile.constraints.storage_min_gb,
            },
            "scoring": {
                "gpu_performance": profile.scoring.gpu_performance,
                "cpu_performance": profile.scoring.cpu_performance,
                "ram_capacity": profile.scoring.ram_capacity,
                "storage_speed": profile.scoring.storage_speed,
                "system_balance": profile.scoring.system_balance,
                "value_for_money": profile.scoring.value_for_money,
            },
            "primary_bottleneck_component": profile.primary_bottleneck_component,
            "rationale": profile.rationale,
            "dynamic_profile": profile.dynamic_profile or analyze_workload_dynamic(state["user_query"], state.get("budget_vnd")),
        },
        "budget_vnd": effective_budget,
    }


# ---------------------------------------------------------------------------
# Node 1: Candidate Generation (Multi-Archetype) & User Preference Extractor
# ---------------------------------------------------------------------------

def solve_verified_minimum_build(
    fixed_components: Dict[str, str],
    workload_type: str = "gaming_1080p",
) -> Optional[Dict[str, Any]]:
    """
    Graph-Verified Minimum Viable Build (MVB) Solver — Nguồn sự thật duy nhất thay thế mọi hệ số nhân cứng.
    Truy vấn trực tiếp đồ thị Neo4j qua các cạnh ràng buộc vật lý thật (USES_SOCKET, REQUIRES_RAM_TYPE,
    CAN_COOL_CPU, SUFFICIENT_FOR, SUPPORTS_MAINBOARD, FITS_COOLER_HEIGHT) để tìm bộ 8 linh kiện RẺ NHẤT
    nhưng AN TOÀN 100% (đủ tản nhiệt, bắt buộc SSD NVMe, nguồn đủ tải, không nghẽn cổ chai CRITICAL)
    quanh các linh kiện cố định khách yêu cầu.

    Trả về:
        {
            "components": {...},
            "total_price": int,
            "min_budget_rounded": int,  # làm tròn lên bội 1,000,000 VND (chắc chắn build được 100%)
            "is_valid": True,
        }
    """
    import math

    if not fixed_components:
        return None

    fixed_clean = {k: v for k, v in fixed_components.items() if v}
    if not fixed_clean:
        return None

    try:
        build: Dict[str, str] = {}

        # 1. Xác định CPU & GPU (giữ cứng linh kiện khách yêu cầu, chọn đối tác rẻ nhất không bị nghẽn CRITICAL)
        cpu_name = fixed_clean.get("CPU")
        gpu_name = fixed_clean.get("GPU")
        mb_name = fixed_clean.get("Mainboard")

        if cpu_name:
            build["CPU"] = cpu_name
            cpu_obj = get_component_by_name(cpu_name, category="CPU") or {}
            cpu_price = _get_comp_price(cpu_name)
        else:
            cpu_obj = {}
            cpu_price = 0

        if gpu_name:
            build["GPU"] = gpu_name
            gpu_obj = get_component_by_name(gpu_name, category="GPU") or {}
            gpu_price = _get_comp_price(gpu_name)
        else:
            gpu_obj = {}
            gpu_price = 0

        # Nếu có GPU cố định nhưng chưa có CPU -> tìm CPU rẻ nhất không gây nghẽn CRITICAL với GPU đó
        if gpu_name and not cpu_name:
            min_cpu_p = 4_000_000 if gpu_price >= 15_000_000 else 2_000_000
            cpu_recs = neo4j_db.execute_query(
                """
                MATCH (c:CPU)
                WHERE c.name IS NOT NULL AND coalesce(c.price_vnd, c.price, 0) >= $min_p
                  AND NOT (toLower(c.name) CONTAINS 'xeon' OR toLower(c.name) CONTAINS 'threadripper')
                RETURN c.name AS name, coalesce(c.price_vnd, c.price, 0) AS price
                ORDER BY price ASC
                LIMIT 15
                """,
                {"min_p": min_cpu_p},
            ) or []
            for cr in cpu_recs:
                bn = check_cpu_gpu_bottleneck(cr["name"], gpu_name, workload_type=workload_type)
                if str(bn.get("severity") or "").upper() != "CRITICAL":
                    cpu_name = cr["name"]
                    build["CPU"] = cpu_name
                    cpu_obj = get_component_by_name(cpu_name, category="CPU") or {}
                    cpu_price = int(cr.get("price") or 0)
                    break
            if not cpu_name and cpu_recs:
                cpu_name = cpu_recs[0]["name"]
                build["CPU"] = cpu_name
                cpu_obj = get_component_by_name(cpu_name, category="CPU") or {}
                cpu_price = int(cpu_recs[0].get("price") or 0)

        # Nếu có CPU cố định nhưng chưa có GPU (và không phải văn phòng thuần túy) -> tìm GPU rẻ nhất không gây nghẽn CRITICAL
        if cpu_name and not gpu_name and workload_type != "office_productivity":
            min_gpu_p = 7_000_000 if cpu_price >= 12_000_000 else 4_500_000
            gpu_recs = neo4j_db.execute_query(
                """
                MATCH (g:GPU)
                WHERE g.name IS NOT NULL AND coalesce(g.price_vnd, g.price, 0) >= $min_p
                  AND coalesce(g.vram_gb, 8) >= 8
                RETURN g.name AS name, coalesce(g.price_vnd, g.price, 0) AS price
                ORDER BY price ASC
                LIMIT 15
                """,
                {"min_p": min_gpu_p},
            ) or []
            for gr in gpu_recs:
                bn = check_cpu_gpu_bottleneck(cpu_name, gr["name"], workload_type=workload_type)
                if str(bn.get("severity") or "").upper() != "CRITICAL":
                    gpu_name = gr["name"]
                    build["GPU"] = gpu_name
                    gpu_obj = get_component_by_name(gpu_name, category="GPU") or {}
                    gpu_price = int(gr.get("price") or 0)
                    break
            if not gpu_name and gpu_recs:
                gpu_name = gpu_recs[0]["name"]
                build["GPU"] = gpu_name
                gpu_obj = get_component_by_name(gpu_name, category="GPU") or {}
                gpu_price = int(gpu_recs[0].get("price") or 0)

        if not cpu_name:
            return None

        # 2. Mainboard tương thích Socket (nếu CPU tải nặng >= 10M hoặc TDP >= 125W thì loại bỏ main H610/A520/entry không có VRM tốt)
        cpu_tdp = int(cpu_obj.get("base_tdp") or cpu_obj.get("tdp_w") or 65)
        is_heavy_cpu = (cpu_price >= 10_000_000) or (cpu_tdp >= 125) or any(
            k in cpu_name.lower() for k in ["i9", "i7-13700", "i7-14700", "ultra 9", "ultra 7", "ryzen 9"]
        )
        if mb_name:
            build["Mainboard"] = mb_name
        else:
            mbs = get_compatible_mainboards(cpu_name, max_price=None, sort_by="price_asc", limit=12) or []
            chosen_mb = None
            if is_heavy_cpu:
                entry_tokens = ("h610", "h510", "a520", "a620", "b760m-k", "b760m-e", "prime b760m", "h-hdv")
                good_mbs = [m for m in mbs if not any(et in (m.get("name") or "").lower() for et in entry_tokens)]
                chosen_mb = good_mbs[0] if good_mbs else (mbs[0] if mbs else None)
            else:
                chosen_mb = mbs[0] if mbs else None
            if not chosen_mb:
                return None
            mb_name = chosen_mb["name"]
            build["Mainboard"] = mb_name

        # 3. RAM tương thích Mainboard (Dual-channel >= 16GB)
        rams = get_compatible_rams(mb_name, max_price=None, sort_by="price_asc", limit=8) or []
        if not rams:
            return None
        r_pick = rams[0]
        build["RAM"] = r_pick["name"] if is_ram_kit(r_pick) else f"2 x {r_pick['name']}"

        # 4. Storage: BẮT BUỘC SSD >= 500GB (tuyệt đối không dùng HDD làm ổ duy nhất hay SSD 128/256GB quá chật)
        ssd_recs = neo4j_db.execute_query(
            """
            MATCH (s:Storage)
            WHERE s.name IS NOT NULL AND coalesce(s.price_vnd, s.price, 0) >= 600000
              AND (toLower(s.name) CONTAINS 'ssd' OR toLower(s.name) CONTAINS 'nvme')
              AND NOT toLower(s.name) CONTAINS 'hdd'
              AND NOT (toLower(s.name) CONTAINS '128g' OR toLower(s.name) CONTAINS '240g' OR toLower(s.name) CONTAINS '250g' OR toLower(s.name) CONTAINS '256g')
            RETURN s.name AS name, coalesce(s.price_vnd, s.price, 0) AS price
            ORDER BY price ASC
            LIMIT 1
            """
        ) or []
        if ssd_recs:
            build["Storage"] = ssd_recs[0]["name"]

        # 5. Cooler: BẮT BUỘC thỏa mãn cạnh CAN_COOL_CPU; riêng CPU tải nặng (i9/Ultra 9/Ryzen 9/K-series PL2 > 200W)
        # bắt buộc dùng tản nước AIO 240/360mm hoặc tản khí tháp đôi cao cấp (tuyệt đối không lấy tản 199k!)
        cool_recs = neo4j_db.execute_query(
            """
            MATCH (cool:Cooler)-[:CAN_COOL_CPU]->(c:CPU {name: $cpu_name})
            WHERE cool.name IS NOT NULL AND coalesce(cool.price_vnd, cool.price, 0) > 0
            RETURN cool.name AS name, coalesce(cool.price_vnd, cool.price, 0) AS price
            ORDER BY price ASC
            LIMIT 25
            """,
            {"cpu_name": cpu_name},
        ) or []
        chosen_cooler = None
        for cr in cool_recs:
            cn_low = (cr["name"] or "").lower()
            cp = int(cr.get("price") or 0)
            if is_heavy_cpu and not (
                any(k in cn_low for k in ["nước", "aio", "liquid", "360", "240", "ak620", "620s", "peerless", "phantom", "noctua"])
                or cp >= 1_200_000
            ):
                continue
            if check_cooler_cpu_compatibility(cr["name"], cpu_name).get("status") != "INCOMPATIBLE_COOLING_CAPACITY":
                chosen_cooler = cr["name"]
                break
        if not chosen_cooler and cool_recs:
            chosen_cooler = cool_recs[-1]["name"] if is_heavy_cpu else cool_recs[0]["name"]
        if chosen_cooler:
            build["Cooler"] = chosen_cooler

        # 6. PSU: BẮT BUỘC thỏa mãn cạnh SUFFICIENT_FOR GPU (nếu có GPU) & công suất an toàn
        if gpu_name:
            psu_recs = neo4j_db.execute_query(
                """
                MATCH (p:PSU)-[:SUFFICIENT_FOR]->(g:GPU {name: $gpu_name})
                WHERE p.name IS NOT NULL AND coalesce(p.price_vnd, p.price, 0) > 0
                RETURN p.name AS name, coalesce(p.price_vnd, p.price, 0) AS price, coalesce(p.wattage_w, p.wattage, 0) AS w
                ORDER BY price ASC
                LIMIT 10
                """,
                {"gpu_name": gpu_name},
            ) or []
            min_w = 750 if (is_heavy_cpu and gpu_price >= 15_000_000) else (650 if is_heavy_cpu or gpu_price >= 10_000_000 else 550)
            chosen_psu = next((p["name"] for p in psu_recs if int(p.get("w") or 0) >= min_w), None)
            if not chosen_psu and psu_recs:
                chosen_psu = psu_recs[-1]["name"]
            if chosen_psu:
                build["PSU"] = chosen_psu
        else:
            psu_recs = neo4j_db.execute_query(
                "MATCH (p:PSU) WHERE coalesce(p.price_vnd, p.price, 0) > 0 AND coalesce(p.wattage_w, p.wattage, 0) >= 500 RETURN p.name AS name ORDER BY coalesce(p.price_vnd, p.price, 0) ASC LIMIT 1"
            ) or []
            if psu_recs:
                build["PSU"] = psu_recs[0]["name"]

        # 7. Case: BẮT BUỘC thỏa mãn SUPPORTS_MAINBOARD và FITS_COOLER_HEIGHT (nếu có cooler)
        if chosen_cooler:
            case_recs = neo4j_db.execute_query(
                """
                MATCH (ca:Case)-[:SUPPORTS_MAINBOARD]->(m:Mainboard {name: $mb_name})
                MATCH (ca)-[:FITS_COOLER_HEIGHT]->(co:Cooler {name: $cool_name})
                WHERE ca.name IS NOT NULL AND coalesce(ca.price_vnd, ca.price, 0) > 0
                RETURN ca.name AS name, coalesce(ca.price_vnd, ca.price, 0) AS price
                ORDER BY price ASC
                LIMIT 1
                """,
                {"mb_name": mb_name, "cool_name": chosen_cooler},
            ) or []
        else:
            case_recs = []
        if not case_recs:
            case_recs = neo4j_db.execute_query(
                """
                MATCH (ca:Case)-[:SUPPORTS_MAINBOARD]->(m:Mainboard {name: $mb_name})
                WHERE ca.name IS NOT NULL AND coalesce(ca.price_vnd, ca.price, 0) > 0
                RETURN ca.name AS name, coalesce(ca.price_vnd, ca.price, 0) AS price
                ORDER BY price ASC
                LIMIT 1
                """,
                {"mb_name": mb_name},
            ) or []
        if case_recs:
            build["Case"] = case_recs[0]["name"]

        total_price = _calculate_total_price(build)
        if total_price <= 0:
            return None

        return {
            "components": build,
            "total_price": total_price,
            "min_budget_rounded": int(math.ceil(total_price / 1_000_000)) * 1_000_000,
            "is_valid": True,
        }
    except Exception as e:
        print(f"[solve_verified_minimum_build] warning: {e}")
        return None


_NEGATED_COMP_RE = re.compile(
    r"(?:không\s+(?:dùng|lấy|cần|chọn|mua|muốn)|"
    r"bỏ(?:\s+ràng\s+buộc|\s+đi|\s+con|\s+linh\s+kiện)?|"
    r"loại\s+bỏ|thay\s+vì|thay\s+thế|đổi\s+từ|trừ(?:\s+con)?|"
    r"instead\s+of|without|drop|remove|replace)\s*$",
    re.IGNORECASE,
)


def _is_negated_component_mention(q_low: str, match_start: int) -> bool:
    """
    Kiểm tra ngữ cảnh ngay trước vị trí nhắc tới linh kiện xem người dùng đang muốn
    BỎ / THAY THẾ / TRÁNH linh kiện đó hay không (VD: 'bỏ i9-13900K', 'thay vì RTX 4090').
    """
    if match_start <= 0:
        return False
    prefix = q_low[max(0, match_start - 48):match_start]
    # Chỉ xét trong cùng mệnh đề (sau dấu phẩy/chấm/chấm phẩy gần nhất)
    clause = re.split(r"[,.;!?\n]", prefix)[-1]
    # Loại bỏ danh từ phân loại / dòng sản phẩm ngay sát trước mã linh kiện (VD: 'bỏ cpu intel core i9-13900k', 'thay vì card rtx 4090')
    clause_core = re.sub(
        r"(?:\b(?:bộ\s+vi\s+xử\s+lý|cpu|gpu|vga|card(?:\s+đồ\s+họa)?|chip|mainboard|main|ram|ssd|psu|nguồn|tản(?:\s+nhiệt)?|case|intel|amd|nvidia|geforce|radeon|core|ryzen(?:\s*[3579])?|ultra(?:\s*[579])?|rtx|gtx|rx|arc|i[3579]|r[3579]|con|cái)\b|[/\-:\s])+$",
        " ",
        clause,
        flags=re.IGNORECASE,
    ).strip()
    return bool(_NEGATED_COMP_RE.search(clause_core))


from src.services.build_constraints import (
    is_entry_mainboard,
    is_high_tdp_cpu,
    strip_replaced_clauses,
)


def resolve_fixed_components_from_neo4j(
    user_query: str,
    brand_prefs: Optional[Dict[str, str]] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Bộ giải mã linh kiện tổng quát dựa trực tiếp vào Neo4j Knowledge Graph (không hardcode danh sách mã đời máy).
    Hoạt động đồng nhất cho mọi dòng linh kiện hiện tại và tương lai (RTX 40/50, RX 6000/7000/9000,
    Core i / Core Ultra, Ryzen 5/7/9 X3D, Mainboard B/Z/X, RAM, SSD, PSU, Cooler, Case).
    Trả về: {category: {"name": str, "price_vnd": int}}
    """
    if not user_query:
        return {}

    brand_prefs = brand_prefs or {}
    # Loại bỏ linh kiện cũ bị thay thế/bỏ để không bao giờ khóa nhầm linh kiện khách muốn bỏ!
    effective_query = strip_replaced_clauses(user_query)
    q_low = effective_query.lower()
    valid_8 = {"CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Cooler", "Case"}
    resolved: Dict[str, Dict[str, Any]] = {}

    # Bước 1: Khớp trực tiếp tên đầy đủ của sản phẩm trong Neo4j (nếu khách dán nguyên tên từ kho / lượt trước)
    try:
        exact_q = """
        MATCH (n)
        WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:Storage OR n:PSU OR n:Cooler OR n:Case)
          AND n.name IS NOT NULL AND size(n.name) >= 6
          AND toLower($q) CONTAINS toLower(n.name)
        WITH n, coalesce(n.price_vnd, n.price, 0) AS price
        RETURN labels(n) AS lbls, n.name AS name, price
        ORDER BY size(n.name) DESC
        LIMIT 8
        """
        exact_recs = neo4j_db.execute_query(exact_q, {"q": effective_query})
        for rec in (exact_recs or []):
            lbls = rec.get("lbls") or []
            matched_cat = next((l for l in lbls if l in valid_8), None)
            rec_name = rec.get("name") or ""
            idx_exact = q_low.find(rec_name.lower()) if rec_name else -1
            if idx_exact != -1 and _is_negated_component_mention(q_low, idx_exact):
                continue
            if matched_cat and matched_cat not in resolved:
                resolved[matched_cat] = {
                    "name": rec_name,
                    "price_vnd": int(rec.get("price") or 0),
                }
    except Exception:
        pass

    # Bước 2: Bóc tách token mã model tổng quát (bất kỳ token chữ-số nào giống mã phần cứng, loại trừ giá tiền/độ phân giải/dung lượng chung)
    cleaned_q = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:triệu|trieu|tr|củ|cu|m|vnd|vnđ|đ|đồng)\b", " ", q_low)
    cleaned_q = re.sub(r"\b(?:1080p|1440p|2160p|720p|2k|4k|8k|\d+fps|\d+hz)\b", " ", cleaned_q)
    raw_words = re.findall(r"[a-z0-9]+", cleaned_q)

    # Bỏ qua các token chỉ dung lượng/công suất phổ thông không định danh được model cụ thể
    generic_spec_re = re.compile(r"^(?:\d{1,2}|\d+gb|\d+tb|\d+w|\d+mhz|ddr[345]|pcie\d?)$")
    modifier_words = {"ti", "super", "xt", "xtx", "gre", "pro", "ultra", "max", "plus", "mini", "slim", "oc", "wifi", "x3d"}
    # Nhận diện thêm cấp dòng CPU ngắn gọn khi khách chưa nêu đủ mã 4-5 số (VD: "chip i9", "cpu i7", "ryzen 9")
    cpu_tier_aliases = {
        "i3": "corei3", "i5": "corei5", "i7": "corei7", "i9": "corei9",
        "r3": "ryzen3", "r5": "ryzen5", "r7": "ryzen7", "r9": "ryzen9",
    }

    # Xác định gợi ý danh mục cục bộ từ từ khóa đứng gần mã model
    cat_cues = {
        "GPU": {"gpu", "vga", "card", "rtx", "gtx", "rx", "radeon", "geforce", "arc"},
        "CPU": {"cpu", "chip", "intel", "core", "ryzen", "ultra", "i3", "i5", "i7", "i9", "r3", "r5", "r7", "r9"},
        "Mainboard": {"main", "mainboard", "bo", "mạch"},
        "RAM": {"ram"},
        "Storage": {"ssd", "hdd", "nvme", "ổ"},
        "PSU": {"psu", "nguồn"},
        "Cooler": {"tản", "cooler", "aio"},
        "Case": {"case", "vỏ", "thùng"},
    }

    model_queries: List[Dict[str, Any]] = []
    seen_anchors = set()
    for idx, tok in enumerate(raw_words):
        if not any(ch.isdigit() for ch in tok):
            continue
        tok_match = re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", q_low)
        if tok_match and _is_negated_component_mention(q_low, tok_match.start()):
            continue
        # Hỗ trợ dòng CPU viết gọn 2 ký tự ('i9', 'i7', 'r9'...) nếu KHÔNG đi liền sau bởi mã chi tiết (như 'i5 13400f')
        if tok in cpu_tier_aliases:
            next_tok = raw_words[idx + 1] if idx + 1 < len(raw_words) else ""
            if next_tok and any(ch.isdigit() for ch in next_tok) and len(next_tok) >= 4:
                continue
            tier_anchor = cpu_tier_aliases[tok]
            if tier_anchor not in seen_anchors:
                seen_anchors.add(tier_anchor)
                model_queries.append({
                    "anchor": tier_anchor,
                    "tokens": [tier_anchor],
                    "hint_cats": ["CPU"],
                    "prev_words": raw_words[max(0, idx - 3):idx],
                })
            continue
        if len(tok) < 3 or generic_spec_re.match(tok):
            continue
        # Loại bỏ số thuần ngắn không phải mã 4-5 chữ số phần cứng (VD: "100", "2024", "16");
        # hỗ trợ đầy đủ cả mã GPU/AMD 4 số (4070, 7600) lẫn mã CPU Intel 5 số (12400, 13900, 14900)!
        if tok.isdigit() and not (len(tok) in (4, 5) and int(tok) >= 1000 and not (2020 <= int(tok) <= 2030)):
            continue

        # Gom thêm hậu tố phân hạng đi liền sau (VD: 4070 + ti + super, 7700 + xt)
        phrase_tokens = [tok]
        j = idx + 1
        while j < len(raw_words) and raw_words[j] in modifier_words and len(phrase_tokens) < 3:
            phrase_tokens.append(raw_words[j])
            j += 1

        # Gom tiền tố dòng sản phẩm đi liền trước nếu có (VD: i5 + 13400f, ryzen + 5 + 7600)
        window_prev = raw_words[max(0, idx - 3):idx]
        window_ctx = set(raw_words[max(0, idx - 3):min(len(raw_words), idx + 4)])
        hint_cats = [cat for cat, kws in cat_cues.items() if window_ctx & kws]

        anchor_key = "".join(phrase_tokens)
        if anchor_key in seen_anchors:
            continue
        seen_anchors.add(anchor_key)
        model_queries.append({
            "anchor": anchor_key,
            "tokens": phrase_tokens,
            "hint_cats": hint_cats,
            "prev_words": window_prev,
        })

    # Bước 3: Truy vấn Neo4j trực tiếp theo từng mã model trích được và xếp hạng tự nhiên trên dữ liệu thật
    for mq in model_queries:
        anchor = mq["anchor"]
        tokens = mq["tokens"]
        hint_cats = mq["hint_cats"]
        want_ti = "ti" in tokens
        want_super = "super" in tokens
        want_xt = "xt" in tokens or "xtx" in tokens

        try:
            cypher = """
            MATCH (n)
            WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:Storage OR n:PSU OR n:Cooler OR n:Case)
              AND n.name IS NOT NULL
              AND toLower(replace(replace(n.name, '-', ''), ' ', '')) CONTAINS $anchor
            WITH n, labels(n) AS lbls, coalesce(n.price_vnd, n.price, 0) AS price
            RETURN lbls, n.name AS name, price
            LIMIT 25
            """
            recs = neo4j_db.execute_query(cypher, {"anchor": anchor})
            if not recs:
                continue

            # Xếp hạng ứng viên từ Neo4j theo độ khớp ngữ cảnh + phân hạng + giá hợp lệ
            scored = []
            for r in recs:
                lbls = r.get("lbls") or []
                cat = next((l for l in lbls if l in valid_8), None)
                if not cat or cat in resolved:
                    continue
                name_low = (r.get("name") or "").lower()
                price = int(r.get("price") or 0)
                vendor_pref = brand_prefs.get(f"{cat}_vendor") or brand_prefs.get(cat) or ""

                # Phạt nếu khách không hỏi Ti/Super/XT nhưng tên sản phẩm là bản Ti/Super/XT
                extra_tier_penalty = 0
                if not want_ti and re.search(r"\bti\b", name_low):
                    extra_tier_penalty += 2
                if not want_super and "super" in name_low:
                    extra_tier_penalty += 2
                if not want_xt and re.search(r"\bxt(?:x)?\b", name_low):
                    extra_tier_penalty += 2

                # Ưu tiên đúng danh mục khách nhắc tới (VD: 'gpu 4070' -> GPU) và khớp ranh giới từ chính xác ('14900' -> 'i9-14900', không nhầm '14900K')
                cat_match = 1 if (not hint_cats or cat in hint_cats) else 0
                exact_tok_match = 1 if re.search(rf"(?<![a-z0-9]){re.escape(anchor)}(?![a-z0-9])", name_low) else 0
                vendor_match = 1 if (vendor_pref and vendor_pref in name_low) else 0
                has_price = 1 if price > 0 else 0

                scored.append((
                    cat_match,
                    exact_tok_match,
                    vendor_match,
                    -extra_tier_penalty,
                    has_price,
                    -price if price > 0 else -10**12,
                    -len(name_low),
                    cat,
                    r["name"],
                    price,
                ))

            if scored:
                scored.sort(reverse=True)
                best = scored[0]
                if best[0] == 1 or not hint_cats:
                    resolved[best[7]] = {"name": best[8], "price_vnd": best[9]}
        except Exception:
            continue

    return resolved


def extract_user_build_preferences(user_query: str) -> Dict[str, Any]:
    """
    Trích xuất các yêu cầu linh kiện cố định và ưu tiên hãng từ câu hỏi của khách hàng:
    - fixed_components: {category: component_name_in_db} (giải mã trực tiếp từ Neo4j, không hardcode regex đời máy)
    - brand_preferences: {category: brand_name}
    """
    if not user_query:
        return {"fixed_components": {}, "brand_preferences": {}}

    effective_pref_query = strip_replaced_clauses(user_query)
    q_low = effective_pref_query.lower()
    brand_prefs: Dict[str, str] = {}

    # 1. Nhận diện ưu tiên HÃNG (Brand Preferences)
    # Hỗ trợ tiếng lóng "đội Đỏ" (AMD), "đội Xanh" (Intel + NVIDIA)
    has_doi_do = any(k in q_low for k in ["đội đỏ", "doi do", "team đỏ", "team do", "full amd", "ưu tiên đội đỏ"])
    has_doi_xanh = any(k in q_low for k in ["đội xanh", "doi xanh", "team xanh", "đội xanh lá", "đội xanh dương", "full intel", "ưu tiên đội xanh"])
    if has_doi_do:
        brand_prefs["CPU"] = "amd"
        brand_prefs["GPU"] = "amd"
    elif has_doi_xanh:
        brand_prefs["CPU"] = "intel"
        brand_prefs["GPU"] = "nvidia"

    # CPU: Intel vs AMD
    has_intel_kw = any(k in q_low for k in ["intel", "core i", "core ultra", "i3", "i5", "i7", "i9"])
    has_amd_kw = any(k in q_low for k in ["amd", "ryzen", "r3", "r5", "r7", "r9"])
    if not has_doi_do and not has_doi_xanh:
        if has_intel_kw and not has_amd_kw:
            brand_prefs["CPU"] = "intel"
        elif has_amd_kw and not has_intel_kw:
            brand_prefs["CPU"] = "amd"

    # GPU vendor / maker:
    if any(k in q_low for k in ["asus", "rog", "tuf"]):
        brand_prefs["GPU_vendor"] = "asus"
    elif any(k in q_low for k in ["msi", "ventus", "gaming x"]):
        brand_prefs["GPU_vendor"] = "msi"
    elif any(k in q_low for k in ["gigabyte", "aorus", "windforce", "eagle"]):
        brand_prefs["GPU_vendor"] = "gigabyte"
    elif any(k in q_low for k in ["colorful", "igame", "battle-ax", "battleax"]):
        brand_prefs["GPU_vendor"] = "colorful"
    elif any(k in q_low for k in ["inno3d", "twin x2"]):
        brand_prefs["GPU_vendor"] = "inno3d"
    elif any(k in q_low for k in ["galax"]):
        brand_prefs["GPU_vendor"] = "galax"
    elif any(k in q_low for k in ["asrock", "challenger"]):
        brand_prefs["GPU_vendor"] = "asrock"
    elif any(k in q_low for k in ["zotac"]):
        brand_prefs["GPU_vendor"] = "zotac"

    if any(k in q_low for k in ["nvidia", "geforce", "rtx", "gtx"]):
        brand_prefs["GPU"] = "nvidia"
    elif any(k in q_low for k in ["radeon", "rx 6", "rx 7", "rx 9"]):
        brand_prefs["GPU"] = "amd"

    # Mainboard brand:
    if any(k in q_low for k in ["main asus", "mainboard asus", "bo mạch asus", "tuf b", "rog b", "prime b"]):
        brand_prefs["Mainboard"] = "asus"
    elif any(k in q_low for k in ["main msi", "mainboard msi", "bo mạch msi", "mortar", "tomahawk"]):
        brand_prefs["Mainboard"] = "msi"
    elif any(k in q_low for k in ["main gigabyte", "mainboard gigabyte", "bo mạch gigabyte", "aorus"]):
        brand_prefs["Mainboard"] = "gigabyte"
    elif any(k in q_low for k in ["main asrock", "mainboard asrock", "bo mạch asrock", "steel legend"]):
        brand_prefs["Mainboard"] = "asrock"

    # RAM brand:
    if any(k in q_low for k in ["corsair", "vengeance"]):
        brand_prefs["RAM"] = "corsair"
    elif any(k in q_low for k in ["kingston", "fury"]):
        brand_prefs["RAM"] = "kingston"
    elif any(k in q_low for k in ["g.skill", "gskill", "trident"]):
        brand_prefs["RAM"] = "gskill"
    elif any(k in q_low for k in ["adata", "xpg"]):
        brand_prefs["RAM"] = "adata"
    elif any(k in q_low for k in ["teamgroup", "t-force", "tforce"]):
        brand_prefs["RAM"] = "teamgroup"
    elif any(k in q_low for k in ["crucial"]):
        brand_prefs["RAM"] = "crucial"

    # Storage brand:
    if any(k in q_low for k in ["samsung", "980 pro", "990 pro"]):
        brand_prefs["Storage"] = "samsung"
    elif any(k in q_low for k in ["kingston nv", "kc3000"]):
        brand_prefs["Storage"] = "kingston"
    elif any(k in q_low for k in ["wd", "western digital", "sn580", "sn770"]):
        brand_prefs["Storage"] = "wd"

    # PSU brand:
    if any(k in q_low for k in ["nguồn corsair", "psu corsair"]):
        brand_prefs["PSU"] = "corsair"
    elif any(k in q_low for k in ["nguồn msi", "psu msi"]):
        brand_prefs["PSU"] = "msi"
    elif any(k in q_low for k in ["nguồn deepcool", "psu deepcool"]):
        brand_prefs["PSU"] = "deepcool"
    elif any(k in q_low for k in ["nguồn cooler master", "psu cooler master"]):
        brand_prefs["PSU"] = "cooler master"

    # Cooler brand:
    if any(k in q_low for k in ["thermalright", "peerless assassin", "phantom spirit"]):
        brand_prefs["Cooler"] = "thermalright"
    elif any(k in q_low for k in ["tản deepcool", "cooler deepcool", "ak400", "ak620", "ag400"]):
        brand_prefs["Cooler"] = "deepcool"
    elif any(k in q_low for k in ["tản cooler master", "hyper 620s"]):
        brand_prefs["Cooler"] = "cooler master"

    # Case brand:
    if any(k in q_low for k in ["case nzxt", "vỏ nzxt", "h5 flow", "h6 flow"]):
        brand_prefs["Case"] = "nzxt"
    elif any(k in q_low for k in ["case montech", "vỏ montech", "air 903"]):
        brand_prefs["Case"] = "montech"
    elif any(k in q_low for k in ["case xigmatek", "vỏ xigmatek", "gaming x"]):
        brand_prefs["Case"] = "xigmatek"

    # 2. Giải mã LINH KIỆN CỐ ĐỊNH tổng quát trực tiếp từ Neo4j (bao phủ cả 8 danh mục, không hardcode đời máy)
    resolved_map = resolve_fixed_components_from_neo4j(user_query, brand_prefs=brand_prefs)
    fixed_comps = {cat: info["name"] for cat, info in resolved_map.items()}

    return {
        "fixed_components": fixed_comps,
        "brand_preferences": brand_prefs
    }


def _build_archetype_candidate(
    strategy_name: str,
    target_budget: int,
    workload_type: str,
    constraints: Dict[str, Any],
    weights: Dict[str, float],
    user_query: str = "",
    owned_components: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Sinh 1 cấu hình hoàn chỉnh theo triết lý Archetype cụ thể."""
    user_prefs = extract_user_build_preferences(user_query)
    fixed_comps = dict(user_prefs.get("fixed_components", {}))
    brand_prefs = user_prefs.get("brand_preferences", {})

    # Nhận diện danh mục linh kiện khách hàng ĐÃ CÓ SẴN
    owned_categories: Set[str] = set()
    for oc in (owned_components or []):
        cat = categorize_owned_component(oc)
        if cat:
            owned_categories.add(cat)
            fixed_comps[cat] = oc

    if not isinstance(constraints, dict):
        constraints = vars(constraints) if hasattr(constraints, "__dict__") else {}
    vram_min = constraints.get("vram_min_gb", 0)
    ram_min = constraints.get("ram_min_gb", 16)
    require_gpu = constraints.get("require_dedicated_gpu", True)
    if "GPU" in owned_categories:
        require_gpu = False
    elif workload_type == "office_productivity" or "office" in str(workload_type).lower():
        require_gpu = False
    elif target_budget < 14_000_000 and "gaming" not in str(workload_type).lower():
        require_gpu = False
    storage_min = constraints.get("storage_min_gb", 500)
    min_cores = constraints.get("cpu_cores_min", 6 if workload_type in ("gaming_2k", "gaming_4k") else 0)

    # ĐIỀU CHỈNH ĐẶC TẢ CHO CÁC TRƯỜNG HỢP CHUYÊN BIỆT:
    if workload_type == "emulator_multitab":
        # Giả lập Android nhiều tab (NoxPlayer, LDPlayer, Memu):
        # Nhân/luồng CPU và RAM là quan trọng nhất; GPU chỉ cần tầm trung (6-8GB/12GB VRAM).
        # 8-15 tab: >= 8-10 cores, RAM >= 32GB.
        # 20-30+ tab: >= 12-16 cores, RAM >= 64GB.
        is_heavy_emu = (target_budget >= 28_000_000) or (constraints.get("cpu_cores_min", 0) >= 12)
        if is_heavy_emu:
            min_cores = max(min_cores, 12)
            ram_min = max(ram_min, 64)
        else:
            min_cores = max(min_cores, 8)
            ram_min = max(ram_min, 32)
        storage_min = max(storage_min, 1000)
    elif workload_type == "ai_ml":
        # AI / Deep Learning / LLM / Stable Diffusion: BẮT BUỘC GPU NVIDIA
        # Card 16GB VRAM (RTX 4070 Ti Super 16G) có giá từ 25tr, chỉ khả thi khi tổng ngân sách >= 42tr.
        # Với ngân sách 22tr - 40tr: 12GB VRAM (RTX 4070 Super 12G hoặc RTX 3060 12G) là nòng cốt tối ưu.
        vram_min = max(vram_min, 16 if target_budget >= 42_000_000 else (12 if target_budget >= 22_000_000 else 8))
        require_gpu = True
    elif workload_type == "content_creation":
        ram_min = max(ram_min, 32)
        storage_min = max(storage_min, 1000)

    # XÁC ĐỊNH TIER NGÂN SÁCH ĐỘNG (DYNAMIC BUDGET TIERS):
    is_budget_low = target_budget < 15_000_000
    is_budget_mid = 15_000_000 <= target_budget <= 35_000_000
    is_budget_high = target_budget > 35_000_000

    if workload_type == "emulator_multitab":
        # Giả lập Android: Card tầm trung 6GB - 8GB (RTX 3050 / RX 6600), dồn ngân sách cho CPU >= 8-12 nhân và RAM 32-64GB
        gpu_budget = min(max(int(target_budget * 0.30), 5_500_000), 7_500_000)
        effective_cpu_budget = max(int(target_budget * 0.35), target_budget - gpu_budget - 7_500_000)
    elif is_budget_low:
        # Phân khúc thấp (< 15 triệu VNĐ):
        # Trừ trước khoản sàn cứng cho 6 linh kiện phụ dựa trên giá thấp nhất CSDL:
        # Mainboard (~1.49M), Nguồn (~0.89M), Case (~0.83M), Tản khí (~0.32M), RAM (~1.89M), SSD (~1.59M)
        fixed_aux_floor = 5_500_000
        avail_for_core = max(target_budget - fixed_aux_floor, 4_500_000)
        if require_gpu:
            gpu_budget = max(3_500_000, int(avail_for_core * 0.55))
            effective_cpu_budget = max(1_800_000, int(avail_for_core * 0.45))
        else:
            gpu_budget = 0
            effective_cpu_budget = min(2_200_000, avail_for_core)
    elif is_budget_mid:
        # Phân khúc tầm trung (15 - 35 triệu VNĐ): Dồn 40% - 55% cho GPU nếu có, ngược lại dồn cho CPU
        if require_gpu:
            # Đối với AI/ML hoặc Gaming 2K/4K ở ngưỡng 28-35M: Ưu tiên GPU lên 50-52% để chạm tới RTX 4070 Super (17.5M)
            default_gpu_pct = 0.52 if (workload_type in ("ai_ml", "gaming_2k", "gaming_4k") and target_budget >= 28_000_000) else 0.45
            gpu_pct = min(0.55, max(0.40, weights.get("gpu", default_gpu_pct)))
            cpu_pct = min(0.28, max(0.18, weights.get("cpu", 0.20)))
            gpu_budget = int(target_budget * gpu_pct)
            effective_cpu_budget = int(target_budget * cpu_pct)
        else:
            gpu_budget = 0
            effective_cpu_budget = int(target_budget * weights.get("cpu", 0.40))
    else:
        # Phân khúc cao cấp (> 35 triệu VNĐ): Dồn sức mạnh cho GPU/CPU đầu bảng
        if require_gpu:
            default_gpu_pct = 0.52 if workload_type in ("ai_ml", "gaming_4k") else 0.48
            gpu_budget = int(target_budget * weights.get("gpu", default_gpu_pct))
            effective_cpu_budget = int(target_budget * weights.get("cpu", 0.18))
        else:
            gpu_budget = 0
            effective_cpu_budget = int(target_budget * weights.get("cpu", 0.40))

    # Đảm bảo ngưỡng sàn VRAM: Tầm giá >= 15 triệu chơi game hoặc AI bắt buộc tối thiểu 8GB VRAM (cấm tụt xuống 4GB)
    if target_budget >= 15_000_000 and workload_type in ("gaming_1080p", "gaming_2k", "gaming_4k", "ai_ml"):
        vram_min = max(vram_min, 8)

    # 1. Chọn GPU
    gpu_name = None
    if "GPU" in fixed_comps:
        gpu_name = fixed_comps["GPU"]
    else:
        user_q_lower = (user_query or "").lower()
        is_3d_render_task = (
            any(k in workload_type for k in ["render", "creation"])
            or any(k in user_q_lower for k in ["render", "blender", "3d", "cinema4d", "vray", "maya"])
            or any(k in str(constraints).lower() for k in ["blender", "render 3d", "3d render"])
        )
        require_nvidia_gpu = (workload_type == "ai_ml") or is_3d_render_task or (brand_prefs.get("GPU") == "nvidia")
        if is_3d_render_task and target_budget >= 28_000_000:
            vram_min = max(vram_min, 12)
        effective_gpu_budget = max(gpu_budget, 3_500_000) if (target_budget < 15_000_000 and "office" not in workload_type and require_gpu) else gpu_budget

        if require_gpu and effective_gpu_budget > 0:
            gpus = get_gpu_candidates_for_workload(
                workload_type,
                max_price=effective_gpu_budget,
                vram_min_gb=vram_min,
                strategy=strategy_name,
                require_nvidia=require_nvidia_gpu,
                limit=6
            )
            if not gpus and vram_min > 0:
                # Nới lỏng budget GPU nếu cần đạt vram_min
                gpus = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=int(effective_gpu_budget * 1.3),
                    vram_min_gb=vram_min,
                    strategy=strategy_name,
                    require_nvidia=require_nvidia_gpu,
                    limit=3
                )
            if not gpus and vram_min > 8:
                # Thử lại với 8GB VRAM (ngưỡng tối thiểu học tập / gaming)
                gpus = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=int(effective_gpu_budget * 1.25),
                    vram_min_gb=8,
                    strategy=strategy_name,
                    require_nvidia=require_nvidia_gpu,
                    limit=5
                )
            if not gpus:
                # Fallback mọi GPU tương thích trong ngân sách (với ngân sách >= 15M giữ tối thiểu 8GB VRAM)
                fallback_vram = 8 if (target_budget >= 15_000_000 and "office" not in workload_type) else 0
                gpus = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=int(gpu_budget * 1.25),
                    vram_min_gb=fallback_vram,
                    strategy=strategy_name,
                    require_nvidia=require_nvidia_gpu,
                    limit=5
                )
            if not gpus and require_nvidia_gpu:
                # Đối với tác vụ AI: Bắt buộc chọn card NVIDIA
                gpus = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=int(target_budget * 0.60),
                    vram_min_gb=8,
                    strategy="value",
                    require_nvidia=True,
                    limit=3
                )
            if gpus:
                # Ưu tiên GPU theo brand_preferences
                target_maker = brand_prefs.get("GPU_vendor")  # asus, msi, gigabyte, zotac, colorful, galax
                target_ven = brand_prefs.get("GPU")           # nvidia, amd, intel
                if target_maker:
                    matched_maker = [g for g in gpus if target_maker in (g.get("name") or "").lower()]
                    if matched_maker:
                        gpus = matched_maker
                if target_ven:
                    if target_ven == "nvidia":
                        matched_ven = [
                            g for g in gpus
                            if any(k in (g.get("name") or "").lower() for k in ("nvidia", "geforce", "rtx", "gtx"))
                        ]
                    elif target_ven == "amd":
                        matched_ven = [
                            g for g in gpus
                            if any(k in (g.get("name") or "").lower() for k in ("amd", "radeon", "rx "))
                        ]
                    else:
                        matched_ven = [g for g in gpus if target_ven in (g.get("name") or "").lower()]
                    if matched_ven:
                        gpus = matched_ven
                gpu_name = gpus[0]["name"]

    gpu_comp = get_component_by_name(gpu_name) if gpu_name else None
    if workload_type == "ai_ml" and gpu_comp:
        # Quy tắc AI: RAM hệ thống tối thiểu phải gấp đôi dung lượng VRAM của GPU
        chosen_vram = (gpu_comp.get("vram_gb") or 0)
        if chosen_vram > 0:
            ram_min = max(ram_min, chosen_vram * 2)

    gpu_price = 0 if "GPU" in owned_categories else (_get_comp_price(gpu_name) if gpu_name else 0)
    rem_after_gpu = target_budget - gpu_price

    # 2. Chọn CPU (tính toán ngân sách CPU linh hoạt từ ngân sách còn lại)
    if "CPU" in fixed_comps:
        cpu_name = fixed_comps["CPU"]
    else:
        require_igpu = (gpu_name is None)
        prefer_igpu = (workload_type == "content_creation")
        if require_igpu and not is_budget_low:
            reserve_for_others = 6_500_000
            effective_cpu_budget = max(4_500_000, target_budget - reserve_for_others)
        elif not is_budget_low and workload_type != "emulator_multitab":
            reserve_for_others = 8_200_000 if target_budget >= 18_000_000 else 5_500_000
            effective_cpu_budget = min(effective_cpu_budget, max(2_200_000, rem_after_gpu - reserve_for_others))
            # Với ngân sách <= 26 triệu đơn thuần gaming 1080p, khống chế CPU budget <= 5.5 triệu để tránh chọn CPU K-series
            if target_budget <= 26_000_000 and min_cores < 8:
                effective_cpu_budget = min(effective_cpu_budget, 5_500_000)

            # Tác vụ lai (Hybrid: Game 4K/2K + Render 3D / Stream) yêu cầu tối thiểu 8 nhân thực:
            # BẢO ĐẢM CPU >= 8 NHÂN THỰC, không để GPU chiếm hết ngân sách ép hạ CPU xuống i5 6 nhân
            if min_cores >= 8:
                effective_cpu_budget = max(effective_cpu_budget, min(int(target_budget * 0.28), 7_500_000 if target_budget >= 28_000_000 else 4_800_000))

        cpus = get_cpu_candidates_for_workload(
            workload_type,
            max_price=effective_cpu_budget,
            strategy=strategy_name,
            require_igpu=require_igpu,
            prefer_igpu=prefer_igpu,
            min_cores=min_cores,
            limit=5
        )
        if require_gpu and cpus and target_budget >= 15_000_000:
            # Nếu dàn máy đã có card rời chuyên dụng: TUYỆT ĐỐI KHÔNG chọn các CPU APU dòng G bị cắt giảm PCIe lane
            clean_cpus = [
                c for c in cpus
                if not any(k in (c.get("name") or "").lower() for k in ["8500g", "3200g", "3400g", "5500gt"])
            ]
            if clean_cpus:
                cpus = clean_cpus

        if not cpus and min_cores > 4:
            # Fallback nới lỏng nhẹ về 6 cores trước khi về 4 cores để tránh tụt xung nhịp
            fallback_cores = 6 if min_cores >= 8 else 4
            cpus = get_cpu_candidates_for_workload(
                workload_type,
                max_price=max(effective_cpu_budget, 4_500_000),
                strategy=strategy_name,
                require_igpu=require_igpu,
                prefer_igpu=prefer_igpu,
                min_cores=fallback_cores,
                limit=5
            )
            if require_gpu and cpus and target_budget >= 15_000_000:
                clean_cpus = [
                    c for c in cpus
                    if not any(k in (c.get("name") or "").lower() for k in ["8500g", "3200g", "3400g", "5500gt"])
                ]
                if clean_cpus:
                    cpus = clean_cpus
        if not cpus and require_igpu:
            cpus = get_cpu_candidates_for_workload(
                workload_type,
                max_price=target_budget // 2,
                strategy=strategy_name,
                require_igpu=True,
                prefer_igpu=prefer_igpu,
                limit=5
            )
        # Ưu tiên CPU theo brand_prefs ("intel" hoặc "amd")
        target_cpu_brand = brand_prefs.get("CPU")
        if target_cpu_brand and cpus:
            matched_cpu = [c for c in cpus if target_cpu_brand in (c.get("name") or "").lower()]
            if matched_cpu:
                cpus = matched_cpu
        cpu_name = cpus[0]["name"] if cpus else None

    cpu_price = 0 if "CPU" in owned_categories else (_get_comp_price(cpu_name) if cpu_name else 0)
    rem_after_cpu = rem_after_gpu - cpu_price

    # 3. Chọn Mainboard (Traversal từ CPU Socket)
    main_name = None
    if "Mainboard" in fixed_comps and cpu_name:
        cand_mb = fixed_comps["Mainboard"]
        chk = check_cpu_mainboard_compatibility(cpu_name, cand_mb)
        if chk.get("status") != "INCOMPATIBLE_SOCKET":
            main_name = cand_mb

    if not main_name and cpu_name:
        c_low = cpu_name.lower()
        is_k_series_cpu = any(k in c_low for k in ["12600k", "13600k", "14600k", "13700k", "14700k", "12900k", "13900k", "14900k", "13900ks"])
        is_high_tier_cpu = is_k_series_cpu or any(k in c_low for k in ["i7", "i9", "ryzen 7", "ryzen 9", "7700", "7800", "7900", "7950", "5900", "5950"])

        is_upgrade_or_ddr5 = (strategy_name == "upgrade") or (ram_min >= 32)
        max_main_avail = max(int(target_budget * weights.get("mainboard", 0.12)), rem_after_cpu - 3_200_000, 1_500_000)
        compat_mains = get_compatible_mainboards(
            cpu_name,
            max_price=max_main_avail,
            sort_by="performance" if (strategy_name == "performance" and max_main_avail > 4_000_000) else "value",
            limit=10
        )
        if is_high_tier_cpu and compat_mains:
            # Loại bỏ hoàn toàn H610/H510/A520 và B-series entry không tản VRM (như b760m-k) cho CPU dòng K hoặc i7/i9/R7/R9
            quality_mains = [
                m for m in compat_mains
                if not any(c in (m.get("model") or m.get("name") or "").lower() for c in ["h610", "h510", "h410", "a520", "a320", "b760m-k", "b660m-k", "prime b760m-k"])
            ]
            if quality_mains:
                compat_mains = quality_mains

        if is_high_tier_cpu and not compat_mains:
            all_m = get_compatible_mainboards(cpu_name, max_price=None, sort_by="price_asc", limit=10)
            compat_mains = [
                m for m in all_m
                if not any(c in (m.get("model") or m.get("name") or "").lower() for c in ["h610", "h510", "h410", "a520", "a320", "b760m-k", "b660m-k", "prime b760m-k"])
            ]

        if brand_prefs.get("Mainboard") and compat_mains:
            mb_brand = brand_prefs["Mainboard"]
            b_brand_mains = [m for m in compat_mains if mb_brand in (m.get("name") or "").lower()]
            if b_brand_mains:
                compat_mains = b_brand_mains + [m for m in compat_mains if m not in b_brand_mains]

        if is_budget_mid and compat_mains:
            # Tầm trung ưu tiên chuẩn B760 / B650
            b_mains = [m for m in compat_mains if any(k in (m.get("model") or m.get("name") or "").lower() for k in ["b760", "b650"])]
            if b_mains:
                main_name = b_mains[0]["name"]
        if is_upgrade_or_ddr5 and compat_mains and not main_name:
            ddr5_mains = [m for m in compat_mains if "ddr5" in (m.get("name") or "").lower()]
            if ddr5_mains:
                main_name = ddr5_mains[0]["name"]
        if not main_name and compat_mains:
            main_name = compat_mains[0]["name"]

        if not main_name:
            fallback_mains = get_compatible_mainboards(
                cpu_name,
                max_price=max(rem_after_cpu - 2_800_000, 1_800_000),
                sort_by="price_asc",
                limit=5
            )
            if is_high_tier_cpu and fallback_mains:
                q_fb = [m for m in fallback_mains if not any(c in (m.get("model") or m.get("name") or "").lower() for c in ["h610", "h510", "h410", "a520", "a320"])]
                if q_fb:
                    fallback_mains = q_fb
            if fallback_mains:
                main_name = fallback_mains[0]["name"]

        if not main_name:
            alt_cpus = get_cpu_candidates_for_workload(
                workload_type,
                max_price=min(effective_cpu_budget, 4_500_000),
                strategy="value",
                min_cores=min_cores,
                limit=5
            )
            for ac in alt_cpus:
                ac_name = ac["name"]
                ac_price = ac.get("price_vnd", 0)
                ac_mains = get_compatible_mainboards(
                    ac_name,
                    max_price=rem_after_gpu - ac_price - 2_800_000,
                    sort_by="price_asc",
                    limit=2
                )
                if ac_mains:
                    cpu_name = ac_name
                    cpu_price = ac_price
                    rem_after_cpu = rem_after_gpu - cpu_price
                    main_name = ac_mains[0]["name"]
                    break

    main_price = 0 if "Mainboard" in owned_categories else (_get_comp_price(main_name) if main_name else 0)
    rem_after_main = rem_after_cpu - main_price

    # 4. Chọn RAM
    ram_name = None
    if "RAM" in fixed_comps:
        ram_name = fixed_comps["RAM"]
    elif main_name:
        max_ram_budget = max(int(target_budget * weights.get("ram", 0.08)), rem_after_main - 2_000_000, 1_900_000)
        compat_rams = get_compatible_rams(
            main_name,
            max_price=max_ram_budget,
            sort_by="value",
            limit=12
        )
        if not compat_rams:
            compat_rams = get_compatible_rams(main_name, max_price=None, sort_by="price_asc", limit=12)

        # Lọc ưu tiên tuyệt đối theo thương hiệu RAM mong muốn
        if brand_prefs.get("RAM") and compat_rams:
            target_ram_brand = brand_prefs["RAM"].lower()
            b_rams = [r for r in compat_rams if target_ram_brand in (r.get("name") or "").lower()]
            if b_rams:
                compat_rams = b_rams
            else:
                all_brand_rams = get_compatible_rams(main_name, max_price=None, sort_by="price_asc", limit=20)
                b_all = [r for r in all_brand_rams if target_ram_brand in (r.get("name") or "").lower()]
                if b_all:
                    compat_rams = b_all

        if compat_rams:
            # Uu tien cac phuong an thoa man ram_min:
            # Ngan sach thap (< 15 trieu): Cho phep dung 1 thanh RAM don le de tiet kiem cho CPU/GPU.
            # Ngan sach >= 15 trieu + gaming/do hoa: Uu tien Dual Channel (kit doi hoac 2 thanh don le).
            # Nguon phan loai Kit: field num_sticks tu CSDL (uu tien) hoac regex tren ten (fallback).
            # - is_ram_kit(r) = True  -> san pham la Kit doi san (2 thanh vat ly), gia = gia ca bo -> khong nhan doi gia.
            # - is_ram_kit(r) = False -> san pham la thanh don le -> can "2 x" neu muon dual channel -> gia x2.
            # Ngân sách dưới 15 triệu (hoặc văn phòng): Cho phép dùng 1 thanh RAM để tiết kiệm chi phí
            is_low_budget_ram = target_budget < 15_000_000
            must_dual = (not is_low_budget_ram) and (
                any(w in workload_type for w in ["gaming", "content", "creation", "ai", "render", "design"])
                or (target_budget >= 15_000_000 and "office" not in workload_type)
            )

            def _ram_total_cap(r):
                """Tinh tong dung luong thuc te cua san pham RAM (tinh theo ca bo neu la kit)."""
                return (r.get("capacity_gb") or 0)

            def _ram_single_cap(r):
                """Dung luong 1 thanh vat ly (dung cho logic ghep doi thanh don le)."""
                if r.get("capacity_per_stick_gb") is not None:
                    return int(r["capacity_per_stick_gb"])
                # Fallback: neu la kit thi chia doi, nguoc lai la tong
                cap = r.get("capacity_gb") or 0
                if is_ram_kit(r):
                    n = r.get("num_sticks") or 2
                    return cap // n
                return cap

            # Phan loai tat ca RAM theo kha nang dap ung ram_min
            # - Kit doi san: capacity_gb >= ram_min -> thoa man ngay (1 san pham, gia = gia ca bo)
            # - Thanh don le: capacity_gb >= ram_min -> co the dung don (single channel)
            # - Thanh don le: capacity_per_stick_gb >= ram_min/2 -> co the ghep doi (dual channel)
            options = []
            for r in compat_rams:
                p = r.get("price_vnd") or 0
                total_cap = _ram_total_cap(r)
                single_cap = _ram_single_cap(r)
                kit = is_ram_kit(r)

                if kit:
                    # Kit doi san: chi dung khi tong dung luong >= ram_min
                    if total_cap >= ram_min:
                        options.append((r["name"], p, True))
                else:
                    # Thanh don le
                    if total_cap >= ram_min:
                        # Thanh don le du dung luong: dung single hoac dual
                        if not must_dual:
                            options.append((r["name"], p, False))
                        else:
                            options.append((f"2 x {r['name']}", p * 2, True))
                    elif must_dual and single_cap * 2 >= ram_min:
                        # Ghep 2 thanh don le de dat ram_min (dual channel)
                        options.append((f"2 x {r['name']}", p * 2, True))

            if options:
                if brand_prefs.get("RAM"):
                    ram_brand = brand_prefs["RAM"].lower()
                    brand_opts = [opt for opt in options if ram_brand in opt[0].lower()]
                    if brand_opts:
                        options = brand_opts
                if must_dual and any(opt[2] for opt in options):
                    dual_opts = [opt for opt in options if opt[2]]
                    dual_opts.sort(key=lambda x: x[1])
                    ram_name = dual_opts[0][0]
                else:
                    options.sort(key=lambda x: x[1])
                    ram_name = options[0][0]
            else:
                chosen = compat_rams[0]
                c_name = chosen["name"]
                if must_dual and not is_ram_kit(chosen):
                    ram_name = f"2 x {c_name}"
                else:
                    ram_name = c_name

    ram_price = 0 if "RAM" in owned_categories else (_get_comp_price(ram_name) if ram_name else 0)
    rem_after_ram = rem_after_main - ram_price

    # 5. Chọn PSU cân đối: Công thức PSU >= (TDP CPU + TDP GPU + 120W) * 1.25
    cpu_comp = get_component_by_name(cpu_name) if cpu_name else None
    gpu_comp = get_component_by_name(gpu_name) if gpu_name else None
    cpu_tdp = (cpu_comp.get("max_tdp") or cpu_comp.get("base_tdp") or 65) if cpu_comp else 65
    gpu_power = (gpu_comp.get("power_consumption_w") or 150) if gpu_comp else 0
    rec_psu_w = (gpu_comp.get("recommended_psu_w") or 0) if gpu_comp else 0

    c_name_lower = (cpu_name or "").lower()
    is_k_series_cpu = any(k in c_name_lower for k in ["12600k", "13600k", "14600k", "13700k", "14700k", "12900k", "13900k", "14900k", "13900ks"])
    is_high_tier_cpu = is_k_series_cpu or any(k in c_name_lower for k in ["i7", "i9", "ryzen 7", "ryzen 9", "7700", "7800", "7900", "7950", "5900", "5950"])

    cpu_peak_w = max(cpu_tdp, 180) if is_k_series_cpu else cpu_tdp
    g_name_lower = (gpu_name or "").lower()
    if gpu_name:
        if any(k in g_name_lower for k in ["4070", "7700", "7800", "4080", "4090", "7900", "3080", "3090"]):
            rec_psu_w = max(rec_psu_w, 700)
        elif any(k in g_name_lower for k in ["4060 ti", "3070", "6700", "6750", "a750", "a770"]):
            rec_psu_w = max(rec_psu_w, 650)
        else:
            rec_psu_w = max(rec_psu_w, 550)

    total_load = cpu_peak_w + gpu_power + 120
    formula_psu_w = int(total_load * 1.25)
    safe_wattage = max(rec_psu_w, formula_psu_w)
    if is_high_tier_cpu and gpu_name:
        safe_wattage = max(safe_wattage, 650)

    psu_price_cap = 3_800_000 if target_budget >= 45_000_000 else (2_200_000 if target_budget >= 28_000_000 else 1_400_000)
    psus = get_components_by_category("PSU", max_price=psu_price_cap, sort_by="price_asc", limit=20)
    if not psus:
        psus = get_components_by_category("PSU", max_price=None, sort_by="price_asc", limit=20)
    if total_load < 300 and not is_high_tier_cpu:
        adequate_psus = [p for p in psus if safe_wattage <= (p.get("wattage_w") or 0) <= 600]
        if not adequate_psus:
            adequate_psus = [p for p in psus if (p.get("wattage_w") or 0) >= safe_wattage]
    else:
        adequate_psus = [p for p in psus if (p.get("wattage_w") or 0) >= safe_wattage]

    if target_budget >= 18_000_000 and adequate_psus:
        # Với ngân sách >= 18 triệu, ưu tiên nguồn có chứng chỉ 80 Plus Bronze/Gold đảm bảo an toàn linh kiện
        plus_psus = [
            p for p in adequate_psus
            if any(k in f"{p.get('name', '')} {p.get('certification', '')}".lower() for k in ["80 plus", "80plus", "bronze", "gold", "pk", "a650bn", "c650b", "mwe"])
        ]
        if plus_psus:
            adequate_psus = plus_psus

    if brand_prefs.get("PSU") and adequate_psus:
        psu_brand = brand_prefs["PSU"]
        p_matches = [p for p in adequate_psus if psu_brand in (p.get("name") or "").lower()]
        if p_matches:
            adequate_psus = p_matches

    if "PSU" in fixed_comps:
        psu_name = fixed_comps["PSU"]
    else:
        psu_name = adequate_psus[0]["name"] if adequate_psus else (psus[0]["name"] if psus else None)
    psu_price = 0 if "PSU" in owned_categories else (_get_comp_price(psu_name) if psu_name else 0)
    rem_after_psu = rem_after_ram - psu_price

    # 6. Chọn Tản nhiệt (Cooler) - Bắt buộc 1 trong 8 linh kiện
    cooler_name = None
    if "Cooler" in fixed_comps:
        cooler_name = fixed_comps["Cooler"]
    elif brand_prefs.get("Cooler"):
        cl_brand = brand_prefs["Cooler"]
        all_cl = get_components_by_category("Cooler", max_price=None, sort_by="performance", limit=20)
        brand_cl = [c for c in all_cl if cl_brand in (c.get("name") or "").lower()]
        if brand_cl:
            cooler_name = brand_cl[0]["name"]

    c_name_lower = (cpu_name or "").lower()
    is_k_series_cpu = any(k in c_name_lower for k in ["12600k", "13600k", "14600k", "13700k", "14700k", "12900k", "13900k", "14900k"])
    is_heavy_cpu = (cpu_tdp >= 125) or is_k_series_cpu

    if not cooler_name and (is_heavy_cpu or target_budget >= 30_000_000):
        # CPU dòng K / TDP >= 125W hoặc Ngân sách cao (>= 30 triệu): Ưu tiên tản AIO nước 240/360 hoặc tháp đôi 6 ống đồng
        aio_coolers = [
            c for c in get_components_by_category("Cooler", max_price=min(2_500_000, max(1_000_000, rem_after_psu - 1_500_000)), sort_by="performance", limit=10)
            if any(k in c.get("name", "").lower() for k in ["360", "240", "liquid", "aio", "nước", "620s", "se-207"])
        ]
        if aio_coolers:
            cooler_name = aio_coolers[0]["name"]
        if not cooler_name:
            dual_tower = get_component_by_name("Cooler Master Hyper 620S")
            cooler_name = dual_tower["name"] if dual_tower else "Tản nhiệt CPU Cooler Master Hyper 620S"
    elif not cooler_name and (target_budget >= 18_000_000 and strategy_name != "value"):
        # Phân khúc tầm trung - cận cao cấp (18M - 30M): Ưu tiên tản khí cao cấp (Cooler Master Hyper 620S, Deepcool AK400/AG400)
        mid_coolers = [
            c for c in get_components_by_category("Cooler", max_price=min(1_500_000, max(750_000, rem_after_psu - 1_600_000)), sort_by="performance", limit=15)
            if (c.get("price_vnd") or 0) >= 400_000 and "ice200" not in c.get("name", "").lower()
        ]
        if mid_coolers:
            mid_coolers.sort(key=lambda x: (float(x.get("expert_score") or 0), int(x.get("price_vnd") or 0)), reverse=True)
            cooler_name = mid_coolers[0]["name"]
    elif not cooler_name and strategy_name == "value":
        # Proposer B: Tối ưu chi phí, chọn tản khí quốc dân 4 ống đồng (ID-Cooling SE-214-XT ARGB hoặc Deepcool AG400)
        val_coolers = [
            c for c in get_components_by_category("Cooler", max_price=600_000, sort_by="value", limit=10)
            if (c.get("price_vnd") or 0) >= 340_000 and "ice200" not in c.get("name", "").lower()
        ]
        if val_coolers:
            cooler_name = val_coolers[0]["name"]
        else:
            cooler_name = "Tản Nhiệt Khí CPU ID-Cooling SE-214-XT ARGB"

    if not cooler_name:
        # Mặc định theo ngân sách: Ngân sách khá (>20M) ưu tiên tản tốt hơn thay vì luôn chọn rẻ nhất
        min_p = 400_000 if target_budget >= 20_000_000 else 300_000
        std_coolers = [
            c for c in get_components_by_category("Cooler", max_price=min(1_500_000, max(500_000, rem_after_psu - 1_500_000)), sort_by="performance" if target_budget >= 20_000_000 else "price_asc", limit=10)
            if (c.get("price_vnd") or 0) >= min_p and "ice200" not in c.get("name", "").lower()
        ]
        cooler_name = std_coolers[0]["name"] if std_coolers else "Tản Nhiệt Khí CPU ID-Cooling SE-214-XT ARGB"

    cooler_price = 0 if "Cooler" in owned_categories else (_get_comp_price(cooler_name) if cooler_name else 0)
    rem_after_cooler = rem_after_psu - cooler_price

    # 7. Chọn Ổ cứng (Ưu tiên SSD M.2 NVMe người dùng phổ thông, loại trừ SSD NAS/Server và thiết bị ngoài USB/Portable)
    is_design_workload = any(k in workload_type for k in ["content", "creation", "render", "design", "ai_ml"])
    effective_storage_min = 250 if is_budget_low else (max(storage_min, 1000) if is_design_workload else storage_min)

    all_storages = get_components_by_category("Storage", max_price=None, sort_by="price_asc", limit=50)
    nas_keywords = ["wd red", "sn700", "ironwolf", "nas", "enterprise", "synology", "exos", "wd purple"]
    external_keywords = [
        "usb 3.2", "usb 3.0", "usb 3", "usb type-c", "portable", "my passport",
        "one touch", "expansion", "thunderbolt", "rugged", "xs1000", "t7 shield",
        "t7 touch", "sandisk extreme", "lacie", "hv320"
    ]

    def _is_internal_storage(s: dict) -> bool:
        """Kiểm tra ổ lưu trữ có phải dạng gắn trong (non-external, non-NAS) không."""
        if s.get("is_external") is True:
            return False
        name_low = (s.get("name") or "").lower()
        if any(nk in name_low for nk in nas_keywords):
            return False
        if s.get("is_external") is None and any(ek in name_low for ek in external_keywords):
            return False
        return True

    desktop_ssds = [
        s for s in all_storages
        if _is_internal_storage(s)
        and (s.get("capacity_gb") or 0) >= effective_storage_min
    ]
    if not desktop_ssds:
        desktop_ssds = [
            s for s in all_storages
            if _is_internal_storage(s)
            and (s.get("capacity_gb") or 0) >= storage_min
        ]
    if not desktop_ssds:
        desktop_ssds = [s for s in all_storages if _is_internal_storage(s)] or all_storages

    # BẮT BUỘC ƯU TIÊN SSD NVME M.2 TỐC ĐỘ CAO (Tránh chọn SSD SATA III cổ điển khi có NVMe giá tốt)
    nvme_ssds = [
        s for s in desktop_ssds
        if any(k in (s.get("name") or "").lower() for k in ["nvme", "m.2", "m2", "pcie", "sn350", "sn5000", "nv3", "wave", "p300", "p320", "p400", "exceria"])
        or "nvme" in (s.get("interface") or "").lower()
    ]
    if nvme_ssds:
        desktop_ssds = nvme_ssds

    if is_design_workload and target_budget >= 35_000_000:
        gen4_candidates = [s for s in desktop_ssds if any(g in (s.get("name") or "").lower() for g in ["gen4", "gen 4", "nm800", "kc3000", "980 pro", "990 pro"])]
        if gen4_candidates:
            desktop_ssds = gen4_candidates

    if "Storage" in fixed_comps:
        storage_name = fixed_comps["Storage"]
    elif brand_prefs.get("Storage") and desktop_ssds:
        st_brand = brand_prefs["Storage"]
        st_matches = [s for s in desktop_ssds if st_brand in (s.get("name") or "").lower()]
        if st_matches:
            desktop_ssds = st_matches
        storage_name = desktop_ssds[0]["name"] if desktop_ssds else None
    else:
        storage_name = desktop_ssds[0]["name"] if desktop_ssds else None

    # 8. Chọn Vỏ Case - Bắt buộc 1 trong 8 linh kiện và khớp Form Factor
    case_name = None
    if "Case" in fixed_comps:
        case_name = fixed_comps["Case"]
    elif brand_prefs.get("Case"):
        cs_brand = brand_prefs["Case"]
        all_cs = get_components_by_category("Case", max_price=None, sort_by="value", limit=20)
        brand_cs = [c for c in all_cs if cs_brand in (c.get("name") or "").lower()]
        if brand_cs:
            case_name = brand_cs[0]["name"]

    is_atx_main = False
    if main_name:
        m_low = main_name.lower()
        is_atx_main = ("atx" in m_low or "tomahawk" in m_low or "z790-a" in m_low or "prime z" in m_low) and not any(m in m_low for m in ["m-", "m ", "matx", "micro", "mortar"])
    is_360_cooler = cooler_name and any(k in cooler_name.lower() for k in ["360", "aio 360"])

    all_cases = get_components_by_category("Case", max_price=None, sort_by="price_asc", limit=20)
    if not case_name and (is_atx_main or is_360_cooler):
        atx_fit_cases = [
            c for c in all_cases
            if not any(k in c.get("name", "").lower() for k in ["m100a", "m100r", "lv12"])
            and any(k in c.get("name", "").lower() for k in ["cc560", "gaming x", "h5", "903", "4000d", "gt502", "atx"])
        ]
        if atx_fit_cases:
            if is_budget_high:
                high_c = [c for c in atx_fit_cases if (c.get("price_vnd") or 0) >= 1_200_000]
                case_name = high_c[0]["name"] if high_c else atx_fit_cases[0]["name"]
            else:
                case_name = atx_fit_cases[0]["name"]

    if not case_name:
        if strategy_name == "value":
            val_cases = [c for c in get_components_by_category("Case", max_price=1_400_000, sort_by="value", limit=5)]
            if val_cases:
                case_name = val_cases[0]["name"]
            else:
                case_name = "Case MSI MAG FORGE M100A"
        elif is_budget_high:
            prem_cases = [c for c in get_components_by_category("Case", max_price=4_500_000, sort_by="performance", limit=10) if (c.get("price_vnd") or 0) >= 1_400_000]
            if prem_cases:
                case_name = prem_cases[0]["name"]
        elif is_budget_mid:
            mid_cases = [c for c in get_components_by_category("Case", max_price=1_800_000, sort_by="value", limit=10) if (c.get("price_vnd") or 0) >= 890_000]
            if mid_cases:
                case_name = mid_cases[0]["name"]
    if not case_name:
        cases = get_components_by_category("Case", max_price=None, sort_by="price_asc", limit=5)
        case_name = cases[0]["name"] if cases else None

    def _sanitize_singleton(s: Optional[str]) -> Optional[str]:
        if not s:
            return s
        return re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', s).strip()

    build = {
        "CPU": _sanitize_singleton(cpu_name),
        "GPU": _sanitize_singleton(gpu_name),
        "Mainboard": _sanitize_singleton(main_name),
        "RAM": ram_name,
        "Storage": storage_name,
        "PSU": _sanitize_singleton(psu_name),
        "Case": _sanitize_singleton(case_name),
        "Cooler": _sanitize_singleton(cooler_name),
    }

    # BẢO ĐẢM TRẦN NGÂN SÁCH VÀ TRIỆT TIÊU 100% XUNG ĐỘT VẬT LÝ / KỸ THUẬT:
    # validate_and_repair_build tự động giải quyết tất cả 4 ràng buộc đồ thị Neo4j:
    # SUPPORTS_MAINBOARD, FITS_COOLER_HEIGHT, CAN_COOL_CPU, SUFFICIENT_FOR
    build = validate_and_repair_build(
        build,
        target_budget,
        workload_type=workload_type,
        strategy=strategy_name,
        fixed_categories=set(fixed_comps.keys()) | owned_categories,
        brand_preferences=brand_prefs,
        owned_categories=owned_categories
    )
    rule_check = validate_pc_build_rules(
        cpu_name=build.get("CPU"),
        main_name=build.get("Mainboard"),
        ram_name=build.get("RAM"),
        gpu_name=build.get("GPU"),
        psu_name=build.get("PSU"),
        cooler_name=build.get("Cooler"),
        case_name=build.get("Case")
    )
    total_price = _calculate_total_price(build, owned_categories=owned_categories)

    return {
        "strategy": strategy_name,
        "components": build,
        "rule_check": rule_check,
        "total_price": total_price,
        "owned_categories": list(owned_categories)
    }


def node_parallel_propose(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 1: Sinh 3-4 bộ cấu hình ứng viên đa dạng theo 4 Archetypes:
    - Balanced (cân bằng tối ưu, không nghẽn)
    - Value (tối ưu chi phí, đáp ứng đủ dùng, tiết kiệm ngân sách)
    - Performance (hiệu năng tối đa cho thành phần nòng cốt)
    - Upgrade (định hướng nền tảng nâng cấp lâu dài)
    """
    wp = state.get("workload_profile", {})
    workload_type = wp.get("workload_type", "gaming_1080p")
    constraints = wp.get("constraints", {})
    budget = state.get("budget_vnd", 25_000_000)
    archetypes = wp.get("archetypes", [])

    proposals: Dict[str, Any] = {}

    # LUỒNG SỬA CẤU HÌNH THẬT SỰ (Modify Previous Build):
    # Khi khách yêu cầu sửa cấu hình vừa tư vấn (VD: "sửa cấu hình vừa rồi thay thành VGA nvidia"),
    # lấy chính 8 linh kiện cũ làm nền, CHỈ thay đúng danh mục khách yêu cầu và giữ nguyên các linh kiện khác!
    from src.services.build_constraints import BuildConstraints, matches_brand_preference
    from src.agents.memory import agent_memory as _am_mod
    bc = BuildConstraints.from_dict(wp.get("build_constraints"))
    session_id_mod = state.get("session_id", "default_user")
    prev_build_ctx = _am_mod.get_build_context(session_id_mod) or {}
    prev_raw = prev_build_ctx.get("raw_components") or {}
    if bc.is_modifying_previous_build and bc.target_modify_categories and prev_raw.get("CPU") and prev_raw.get("Mainboard"):
        mod_build = {
            k: v for k, v in prev_raw.items()
            if k in ("CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler") and v
        }
        effective_mod_budget = int(wp.get("budget_vnd") or budget or 25_000_000)
        untouched_cats = {k for k in mod_build.keys() if k not in bc.target_modify_categories}
        # Áp dụng thay đổi đúng vào các danh mục đích
        for t_cat in bc.target_modify_categories:
            if t_cat in bc.fixed_components:
                mod_build[t_cat] = bc.fixed_components[t_cat]
            elif t_cat == "GPU":
                other_cost = sum(_get_comp_price(mod_build.get(c)) for c in mod_build if c != "GPU")
                max_gpu_p = max(4_500_000, effective_mod_budget - other_cost + 2_000_000)
                cands = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=max_gpu_p,
                    vram_min_gb=constraints.get("vram_min_gb", 8),
                    strategy="performance",
                    require_nvidia=bc.require_nvidia_gpu,
                    limit=8,
                )
                if bc.require_amd_gpu:
                    cands = [g for g in cands if matches_brand_preference("GPU", g.get("name") or "", "amd")]
                elif bc.require_nvidia_gpu:
                    cands = [g for g in cands if matches_brand_preference("GPU", g.get("name") or "", "nvidia")]
                if cands:
                    # Ưu tiên card vừa khít ngân sách hiện tại trước, sau đó mới nới rộng
                    within = [g for g in cands if (g.get("price_vnd") or 0) <= max(4_500_000, effective_mod_budget - other_cost)]
                    chosen = within[0] if within else cands[0]
                    mod_build["GPU"] = chosen.get("ten_san_pham") or chosen.get("name")
        # Khóa các linh kiện không bị yêu cầu đổi + linh kiện cố định, chạy 1 lượt repair chuẩn hóa tương thích & trần ngân sách
        mod_fixed_cats = untouched_cats | bc.locked_categories
        mod_build = validate_and_repair_build(
            mod_build,
            effective_mod_budget,
            workload_type=workload_type,
            strategy="performance",
            fixed_categories=mod_fixed_cats,
            brand_preferences=bc.brand_preferences,
            owned_categories=bc.owned_categories,
        )
        bc.enforce_hard_locks(mod_build)
        mod_rule_check = validate_pc_build_rules(
            cpu_name=mod_build.get("CPU"),
            main_name=mod_build.get("Mainboard"),
            ram_name=mod_build.get("RAM"),
            gpu_name=mod_build.get("GPU"),
            psu_name=mod_build.get("PSU"),
            cooler_name=mod_build.get("Cooler"),
            case_name=mod_build.get("Case"),
        )
        mod_total = _calculate_total_price(mod_build, owned_categories=bc.owned_categories)
        print(
            f"   🔧 [MODIFY PREVIOUS BUILD] Giữ nguyên {sorted(untouched_cats)}, "
            f"cập nhật {sorted(bc.target_modify_categories)} -> GPU={mod_build.get('GPU')} | Tổng: {mod_total:,} VND"
        )
        proposals["performance"] = {
            "strategy": "performance",
            "components": mod_build,
            "rule_check": mod_rule_check,
            "total_price": mod_total,
            "owned_categories": list(bc.owned_categories),
        }
        proposals["value"] = {
            "strategy": "value",
            "components": dict(mod_build),
            "rule_check": mod_rule_check,
            "total_price": mod_total,
            "owned_categories": list(bc.owned_categories),
        }
        return {"proposals": proposals}

    # Tối ưu hóa: Chỉ sinh 2 phương án đối đầu đại diện (Performance A vs Value B)
    # giúp tăng tốc 50% thời gian truy vấn đồ thị Neo4j mà vẫn bảo đảm 100% chất lượng phản biện
    target_archs = [a for a in archetypes if (a["name"] if isinstance(a, dict) else a.name) in ("performance", "value")]
    if len(target_archs) < 2:
        target_archs = archetypes[:2]

    # Thực thi SONG SONG thật sự (ThreadPoolExecutor) cho Proposer A (Performance) và Proposer B (Value)
    from concurrent.futures import ThreadPoolExecutor

    def _run_arch(arch_obj):
        strat_name = arch_obj["name"] if isinstance(arch_obj, dict) else arch_obj.name
        spending_ratio = arch_obj.get("target_spending_ratio", 1.0) if isinstance(arch_obj, dict) else getattr(arch_obj, "target_spending_ratio", 1.0)
        target_budget = int(budget * spending_ratio)
        weights = arch_obj.get("component_weights", {}) if isinstance(arch_obj, dict) else getattr(arch_obj, "component_weights", {})
        cand = _build_archetype_candidate(
            strategy_name=strat_name,
            target_budget=target_budget,
            workload_type=workload_type,
            constraints=constraints,
            weights=weights,
            user_query=state.get("user_query", ""),
            owned_components=state.get("owned_components", [])
        )
        return strat_name, cand

    if len(target_archs) > 1:
        with ThreadPoolExecutor(max_workers=len(target_archs)) as executor:
            for strat_name, cand in executor.map(_run_arch, target_archs):
                proposals[strat_name] = cand
    else:
        for arch in target_archs:
            strat_name, cand = _run_arch(arch)
            proposals[strat_name] = cand

    # Giữ tương thích ngược với khóa "performance" và "value"
    if "balanced" in proposals and "performance" not in proposals:
        proposals["performance"] = proposals["balanced"]

    return {"proposals": proposals}


# ---------------------------------------------------------------------------
# Node 2: Critic Debate (Independent Technical Audit)
# ---------------------------------------------------------------------------

def node_critic_debate(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2: Đánh giá độc lập toàn bộ các ứng viên.
    Phân loại issue thành CRITICAL / WARNING / NOTE.
    KHÔNG tự ý sửa chữa hoặc thay đổi linh kiện tại node này.
    """
    proposals = state["proposals"]
    wp = state.get("workload_profile", {})
    workload_type = wp.get("workload_type", "gaming_1080p")
    constraints = wp.get("constraints", {})
    if not isinstance(constraints, dict):
        constraints = vars(constraints) if hasattr(constraints, "__dict__") else {}
    budget_ceiling = wp.get("budget_vnd") or state.get("budget_vnd") or 25_000_000
    vram_min = constraints.get("vram_min_gb", 0)
    ram_min = constraints.get("ram_min_gb", 16)

    issue_report: Dict[str, Any] = {}
    any_critical_exists = False

    for build_key, cand in proposals.items():
        components = cand.get("components", {})
        rule_check = cand.get("rule_check", {})
        total_price = cand.get("total_price", 0)

        criticals: List[str] = []
        warnings: List[str] = []
        notes: List[str] = []

        # 1. Hard compatibility rules
        for failed_rule in rule_check.get("failed_rules", []):
            criticals.append(f"[COMPAT] {failed_rule}")

        for warn in rule_check.get("warnings", []):
            warnings.append(f"[COMPAT] {warn}")

        # 2. Ngân sách trần (Hard Ceiling)
        if total_price > budget_ceiling:
            if budget_ceiling < 12_000_000 and total_price <= 13_000_000 and components.get("GPU"):
                notes.append(
                    f"[BUDGET SÀN KHO] Ngân sách ({budget_ceiling:,} VND) chạm sàn vật lý kho linh kiện: "
                    f"Cấu hình card đồ họa rời giá niêm yết tối thiểu là {total_price:,} VND (vượt nhẹ {total_price - budget_ceiling:,} VND). "
                    f"Nếu bắt buộc giữ nghiêm ngặt trần ngân sách, quý khách có thể chọn cấu hình Value dùng APU Vega mượt mà (8.89 triệu VND)."
                )
            else:
                criticals.append(
                    f"[BUDGET] Tổng giá ({total_price:,} VND) vượt quá trần ngân sách ({budget_ceiling:,} VND)."
                )
        elif budget_ceiling > 0 and total_price < budget_ceiling * 0.85:
            notes.append(
                f"[SAVINGS] Cấu hình tiết kiệm được {budget_ceiling - total_price:,} VND so với ngân sách trần."
            )

        # Resolve components
        cpu_name = components.get("CPU")
        gpu_name = components.get("GPU")
        psu_name = components.get("PSU")
        ram_name = components.get("RAM")

        cpu_comp = get_component_by_name(cpu_name, category="CPU") if cpu_name else None
        gpu_comp = get_component_by_name(gpu_name, category="GPU") if gpu_name else None
        psu_comp = get_component_by_name(psu_name, category="PSU") if psu_name else None
        ram_comp = get_component_by_name(ram_name, category="RAM") if ram_name else None

        tdp_cpu = (cpu_comp.get("base_tdp") or cpu_comp.get("tdp_w") or 65) if cpu_comp else 65
        tdp_gpu = (gpu_comp.get("power_consumption_w") or gpu_comp.get("tdp_w") or 150) if gpu_comp else 0
        def _safe_int(val: Any, default: int = 0) -> int:
            if val is None or val == "":
                return default
            if isinstance(val, (int, float)):
                return int(val)
            m = re.search(r"\d+", str(val))
            return int(m.group(0)) if m else default

        psu_w = _safe_int(psu_comp.get("wattage_w") or psu_comp.get("wattage") or psu_comp.get("power_w"), 0) if psu_comp else 0
        if psu_w == 0 and psu_name:
            w_match = re.search(r'(\d{3,4})\s*w\b', psu_name, re.IGNORECASE)
            if w_match:
                psu_w = int(w_match.group(1))
        if psu_w == 0:
            psu_w = 500
        rec_psu_w = _safe_int(gpu_comp.get("recommended_psu_w"), 0) if gpu_comp else 0
        actual_vram = _safe_int(gpu_comp.get("vram_gb"), 0) if gpu_comp else 0
        if actual_vram == 0 and gpu_name:
            v_match = re.search(r'(\d+)\s*(?:gb|g)\b', gpu_name, re.IGNORECASE)
            if v_match:
                actual_vram = int(v_match.group(1))

        actual_ram = _safe_int(ram_comp.get("capacity_gb"), 0) if ram_comp else 0
        if actual_ram == 0 and ram_name:
            r_match = re.search(r'(\d+)\s*(?:gb|g)\b', ram_name, re.IGNORECASE)
            if r_match:
                actual_ram = int(r_match.group(1))
        if ram_name and ram_name.strip().lower().startswith(("2 x ", "2x ", "2*")):
            actual_ram *= 2

        cpu_cores = _safe_int(cpu_comp.get("cores"), 4) if cpu_comp else 4
        if cpu_cores <= 4 and cpu_name:
            if "i3" in cpu_name.lower():
                cpu_cores = 4
            elif "i5" in cpu_name.lower():
                cpu_cores = 10 if any(g in cpu_name for g in ["13400", "14400"]) else 6

        cpu_score = calculate_cpu_performance_index(cpu_comp) if cpu_comp else 7.0
        gpu_score = (gpu_comp.get("expert_score") or 7.5) if gpu_comp else 5.0

        # 3. KIỂM TOÁN CÔNG SUẤT VÀ CHẤT LƯỢNG NGUỒN (POWER & PSU QUALITY AUDIT)
        if gpu_name or psu_name:
            p_base = tdp_cpu + tdp_gpu + 100
            p_headroom_20 = int(p_base * 1.20)
            if tdp_gpu >= 300:
                he_so = 1.40
            elif tdp_gpu >= 200:
                he_so = 1.35
            else:
                he_so = 1.25
            p_chuan = max(rec_psu_w, int(p_base * he_so), p_headroom_20)

            # Ràng buộc: GPU có TDP >= 200W thì PSU tối thiểu phải từ 650W - 750W
            if tdp_gpu >= 200 and psu_w < 650:
                criticals.append(
                    f"[POWER] Nguy cơ sập nguồn: GPU '{gpu_name}' tiêu thụ {tdp_gpu}W (>= 200W) "
                    f"nhưng bộ nguồn '{psu_name}' chỉ có {psu_w}W (< 650W tối thiểu cho phân khúc tải cao)."
                )
            elif psu_w < p_headroom_20 or (tdp_gpu >= 300 and psu_w < p_chuan):
                criticals.append(
                    f"[POWER & TRANSIENT SPIKES] Nguồn '{psu_name}' ({psu_w}W) không an toàn cho tải đỉnh "
                    f"(yêu cầu Headroom >= 20%: P_PSU >= {p_chuan}W). Nguy cơ sập nguồn / sụt áp dòng đỉnh."
                )
            elif psu_w < p_chuan or (rec_psu_w > 0 and psu_w < rec_psu_w):
                deficit = max(p_chuan, rec_psu_w) - psu_w
                criticals.append(
                    f"[POWER & PSU DEFICIT] 🔴 Thiếu công suất nguồn: Nguồn '{psu_name}' ({psu_w}W) "
                    f"thấp hơn mức chuẩn an toàn ({max(p_chuan, rec_psu_w)}W, thiếu {deficit}W) cho cấu hình "
                    f"CPU ({tdp_cpu}W) + GPU ({tdp_gpu}W, hãng khuyến nghị: {rec_psu_w}W). "
                    f"Nguy cơ sập nguồn / sụt áp tức thì khi tải đỉnh. Bắt buộc phải nâng cấp nguồn!"
                )
            else:
                notes.append(
                    f"[POWER] Nguồn '{psu_name}' ({psu_w}W >= {int(p_chuan)}W, Headroom >= 20%) đáp ứng an toàn tuyệt đối."
                )

            # PSU QUALITY AUDIT: Ngân sách >= 20tr hoặc tải nặng (>=400W) dùng nguồn non-80 Plus
            psu_str = f"{psu_name or ''} {psu_comp.get('efficiency_rating', '') if psu_comp else ''}".lower()
            is_80_plus = any(cert in psu_str for cert in ["80 plus", "80plus", "bronze", "gold", "platinum", "titanium"])
            if (budget_ceiling >= 20_000_000 or (tdp_cpu + tdp_gpu) >= 300) and not is_80_plus:
                criticals.append(
                    f"[PSU QUALITY AUDIT] 🔴 Nguồn không an toàn: Cấu hình ngân sách cao ({budget_ceiling:,} VND) "
                    f"hoặc công suất tải nặng nhưng bộ nguồn '{psu_name}' không đạt chuẩn chứng nhận 80 Plus (Bronze/Gold). "
                    f"Nguy cơ sụt áp, gợn sóng điện (ripple) cao gây hỏng linh kiện đắt tiền!"
                )

        # 3A2. KIỂM TOÁN NGUỒN vs GPU (QUAN HỆ SUFFICIENT_FOR)
        if psu_name and gpu_name:
            psu_gpu_synergy = check_psu_gpu_compatibility(psu_name, gpu_name)
            if psu_gpu_synergy.get("status") == "INSUFFICIENT_CRITICAL":
                criticals.append(
                    f"[PSU SUFFICIENCY] 🔴 Thiếu công suất nguồn nghiêm trọng (Đồ thị SUFFICIENT_FOR): {psu_gpu_synergy.get('reason')}"
                )
            elif psu_gpu_synergy.get("status") == "INSUFFICIENT_WARNING":
                warnings.append(
                    f"[PSU SUFFICIENCY] ⚠️ Cảnh báo công suất nguồn (Đồ thị SUFFICIENT_FOR): {psu_gpu_synergy.get('reason')}"
                )

        # 3B. KIỂM TOÁN TẢN NHIỆT & HÀM MỤC TIÊU ĐA TIÊU CHÍ (PL2 THỰC TẾ, TỶ TRỌNG NGÂN SÁCH, VRAM, RAM 32GB, CPU-F)
        from src.services.build_optimizer import evaluate_build_objective
        cooler_name = components.get("Cooler")
        cooler_comp = get_component_by_name(cooler_name) if cooler_name else None
        c_name_lower = (cpu_name or "").lower()
        is_k_series = any(k in c_name_lower for k in ["13600k", "14600k", "13700k", "14700k", "13900k", "14900k", "12600k", "12700k", "12900k"])

        if cooler_name and cpu_name:
            cool_synergy = check_cooler_cpu_compatibility(cooler_name, cpu_name)
            if cool_synergy.get("status") == "INCOMPATIBLE_COOLING_CAPACITY":
                criticals.append(
                    f"[THERMAL AUDIT] 🔴 Quá nhiệt CPU nghiêm trọng (Đồ thị CAN_COOL_CPU): {cool_synergy.get('reason')}"
                )
            elif cool_synergy.get("status") == "INCOMPATIBLE_SOCKET":
                criticals.append(
                    f"[THERMAL SOCKET] 🔴 Lỗi chân Socket tản nhiệt: {cool_synergy.get('reason')}"
                )
            elif cool_synergy.get("direct_can_cool"):
                notes.append(f"[THERMAL] Đồ thị CAN_COOL_CPU xác nhận: Tản nhiệt '{cooler_name}' đáp ứng tốt CPU '{cpu_name}'.")

        comp_prices_map = {k: _get_comp_price(v) for k, v in components.items() if v}
        u_prefs_crit = extract_user_build_preferences(state.get("user_query", ""))
        fixed_crit_cats = set((u_prefs_crit.get("fixed_components") or {}).keys())
        obj_eval = evaluate_build_objective(
            components=components,
            prices=comp_prices_map,
            budget_vnd=budget_ceiling,
            workload_type=workload_type,
            user_query=state.get("user_query", ""),
            workload_profile=wp,
            fixed_cats=fixed_crit_cats,
            cpu_node=cpu_comp,
            gpu_node=gpu_comp,
            ram_node=ram_comp,
        )
        cand["objective_score"] = obj_eval["score"]
        cand["objective_metrics"] = obj_eval["metrics"]
        for oc in obj_eval.get("criticals", []):
            if oc not in criticals:
                criticals.append(oc)
        for ow in obj_eval.get("warnings", []):
            if ow not in warnings:
                warnings.append(ow)

        # 3C. KIỂM TOÁN BO MẠCH CHỦ vs CPU (VRM POWER PHASE) - 🔴 CRITICAL
        main_name = components.get("Mainboard")
        main_comp = get_component_by_name(main_name) if main_name else None
        m_name_lower = (main_name or "").lower()
        is_heavy_workload_cpu = (
            is_k_series
            or tdp_cpu >= 125
            or any(heavy in c_name_lower for heavy in ["13500", "13600", "14500", "14600", "13700", "14700", "13900", "14900", "7700", "7900", "7950", "5900", "5950"])
        )
        if is_heavy_workload_cpu:
            # Mainboard H-series hoặc B-series cấp thấp không heatsink VRM
            is_entry_main = (
                any(h in m_name_lower for h in ["h610", "h510", "h410", "a520", "a320", "a620"])
                or any(b_low in m_name_lower for b_low in ["b760m-k", "b760m-e", "b660m-k", "b660m-e", "prime b760m-k", "b650m-k", "h-hdv", "prime b650m-k"])
            )
            if is_entry_main:
                criticals.append(
                    f"[VRM POWER PHASE] 🔴 VRM Throttling: Dàn phase nguồn của bo mạch chủ '{main_name}' không có giáp tản nhiệt nhôm che phase nguồn, "
                    f"bị quá nhiệt khi gánh CPU công suất lớn '{cpu_name}', dẫn đến hạ xung nhịp CPU liên tục."
                )

        # 3C2. SURPLUS AUDIT (BẪY TIẾT KIỆM NGHẼN NGÂN SÁCH GIẢ TẠO) - 🔴 CRITICAL
        surplus = budget_ceiling - total_price
        surplus_ratio = (surplus / budget_ceiling) if budget_ceiling > 0 else 0
        if budget_ceiling >= 25_000_000 and surplus_ratio > 0.15:
            # Kiểm tra xem GPU hoặc Mainboard/PSU có đang ở mức lỗi thời hoặc dưới tầm không
            g_name_l = (gpu_name or "").lower()
            is_old_or_entry_gpu = any(old in g_name_l for old in ["1650", "1660", "2060", "3050", "3060", "6600"]) and not any(newer in g_name_l for newer in ["4060", "4070", "7600", "7700", "6750"])
            if is_old_or_entry_gpu:
                criticals.append(
                    f"[SURPLUS AUDIT] 🔴 Lãng phí ngân sách khách hàng: Ngân sách lớn ({budget_ceiling:,} VND) nhưng để dư tới {surplus:,} VND ({surplus_ratio*100:.1f}%) "
                    f"trong khi GPU chỉ dừng ở '{gpu_name}'. Cần tái phân bổ ngân sách dôi dư vào GPU thế hệ mới hoặc linh kiện nền tảng tối ưu hơn!"
                )

        # 3D. KIỂM TOÁN QUY TẮC ĐỘC NHẤT (CARDINALITY AUDIT) - 🔴 CRITICAL
        for s_cat in ["Mainboard", "CPU", "GPU", "PSU", "Case", "Cooler"]:
            val = components.get(s_cat, "")
            if val and val.strip().lower().startswith(("2 x ", "2x ", "2*", "2 * ")):
                criticals.append(
                    f"[CARDINALITY AUDIT] 🔴 Vi phạm giới hạn linh kiện độc nhất: '{s_cat}' bị chỉ định số lượng > 1 ('{val}'). "
                    f"Một dàn PC chỉ được phép có DUY NHẤT 1 {s_cat}!"
                )

        # 3E. KIỂM TOÁN ĐÓNG GÓI RAM & KÊNH BỘ NHỚ (RAM PACKAGING & CHANNEL AUDIT) - 🔴 CRITICAL
        if ram_name:
            is_kit = is_ram_kit(ram_name)
            has_2x_pfx = ram_name.strip().lower().startswith(("2 x ", "2x ", "2*", "2 * "))
            if is_kit and has_2x_pfx:
                criticals.append(
                    f"[RAM PACKAGING AUDIT] 🔴 Lỗi Anti-Double Multiplier: RAM '{ram_name}' là Kit đôi đóng gói sẵn từ nhà sản xuất (đã có 2 thanh vật lý). "
                    f"TUYỆT ĐỐI KHÔNG thêm tiền tố '2 x ' làm nhân đôi giá và đội số lượng lên 4 thanh sai thực tế!"
                )
            elif not is_kit and not has_2x_pfx:
                # PC Gaming hoặc Đồ họa phân khúc từ 15 triệu trở lên: BẮT BUỘC sử dụng Dual Channel (2 thanh).
                # Phân khúc tiết kiệm (< 15 triệu): Chấp nhận 1 thanh 16GB đơn lẻ để tối ưu ngân sách cho CPU và GPU rời.
                is_gaming_or_graphics = any(w in workload_type for w in ["gaming", "content", "creation", "ai", "render", "design"])
                if is_gaming_or_graphics and budget_ceiling >= 15_000_000:
                    criticals.append(
                        f"[RAM CHANNEL AUDIT] 🔴 Vi phạm kênh bộ nhớ: Tác vụ Gaming/Đồ họa phân khúc từ 15 triệu trở lên BẮT BUỘC sử dụng Dual-Channel (2 hoặc 4 thanh). "
                        f"Linh kiện '{ram_name}' là 1 thanh đơn lẻ (Single Channel), làm bóp 50% băng thông bộ nhớ và sụt giảm nghiêm trọng FPS 1% Low!"
                    )
                elif is_gaming_or_graphics and budget_ceiling < 15_000_000:
                    notes.append(
                        f"[RAM CHANNEL NOTE] Dàn máy tiết kiệm (< 15 triệu) trang bị 1 thanh RAM 16GB đơn lẻ để bảo toàn ngân sách cho CPU & GPU rời. "
                        f"Người dùng có thể nâng cấp thêm 1 thanh 16GB tương tự sau này để kích hoạt Dual Channel."
                    )
                else:
                    notes.append(f"[RAM] Cấu hình văn phòng/phổ thông sử dụng 1 thanh RAM '{ram_name}' tối ưu chi phí.")

        # 3E2. KIỂM TOÁN PHÂN LOẠI Ổ CỨNG (STORAGE NAS vs DESKTOP vs EXTERNAL AUDIT)
        storage_name = components.get("Storage")
        if storage_name:
            s_name_lower = storage_name.lower()
            if any(k in s_name_lower for k in ["wd red", "sn700", "ironwolf", "exos", "wd purple"]):
                warnings.append(
                    f"[STORAGE CLASSIFICATION] Ổ cứng '{storage_name}' là dòng chuyên dụng cho hệ thống lưu trữ mạng NAS/Server, "
                    f"không phù hợp tối ưu P/P cho máy tính cá nhân người dùng phổ thông. Khuyến nghị dùng SSD Desktop phổ thông (WD Blue SN580, Kingston NV2, Lexar, Samsung)."
                )
            elif any(k in s_name_lower for k in ["usb 3.2", "usb 3.0", "usb 3", "usb type-c", "portable", "my passport", "one touch", "expansion", "thunderbolt", "rugged", "xs1000", "t7 shield", "t7 touch", "sandisk extreme", "lacie", "hv320"]):
                warnings.append(
                    f"[STORAGE CLASSIFICATION] ⚠️ Ổ cứng '{storage_name}' là thiết bị lưu trữ ngoài cắm USB/Portable, "
                    f"KHÔNG thể lắp bên trong thùng máy PC Desktop. Khuyến nghị thay thế bằng SSD M.2 NVMe hoặc HDD SATA 3.5\" gắn trong."
                )

        # 3E3. KIỂM TOÁN CÂN ĐỐI NGUỒN CHO DÀN TIÊU THỤ THẤP (< 300W)
        if (tdp_cpu + tdp_gpu + 100) < 300 and psu_w >= 750:
            warnings.append(
                f"[PSU BALANCE] Dàn máy tiêu thụ điện thấp (< 300W) nhưng sử dụng nguồn công suất quá lớn '{psu_name}' ({psu_w}W), "
                f"lãng phí chi phí đầu tư. Khuyến nghị dùng nguồn 500W-600W hợp lý hơn."
            )
        for comp_cat, comp_val in components.items():
            if comp_val:
                clean_val = comp_val[4:].strip() if comp_val.strip().lower().startswith("2 x ") else comp_val.strip()
                c_db = get_component_by_name(clean_val)
                if not c_db:
                    warnings.append(f"[DATA INTEGRITY] Linh kiện '{comp_val}' ({comp_cat}) không tìm thấy bản ghi tương ứng trong Neo4j.")

        # 4. KIỂM TOÁN FORM FACTOR & KÍCH THƯỚC (CASE, MAINBOARD, COOLER)
        case_name = components.get("Case")
        if main_name and case_name:
            ff_res = check_mainboard_case_compatibility(main_name, case_name)
            if ff_res.get("status") == "INCOMPATIBLE_FORM_FACTOR":
                criticals.append(
                    f"[FORM FACTOR] Xung đột kích thước: Bo mạch '{main_name}' ({ff_res.get('mainboard_form_factor')}) "
                    f"không vừa Case '{case_name}' (chỉ hỗ trợ: {ff_res.get('case_supported_form_factors')})."
                )
            elif ff_res.get("status") == "MISSING_DATA":
                warnings.append(
                    f"[MISSING_DATA] Không đủ thông số Form Factor trong CSDL giữa Bo mạch '{main_name}' và Case '{case_name}'."
                )

        if cooler_name and case_name:
            cooler_res = check_cooler_case_compatibility(cooler_name, case_name)
            if cooler_res.get("status") == "INCOMPATIBLE_COOLER_HEIGHT":
                criticals.append(
                    f"[COOLER CLEARANCE] Xung đột chiều cao: Tản nhiệt '{cooler_name}' "
                    f"cao {cooler_res.get('cooler_height_mm')}mm vượt quá giới hạn "
                    f"{cooler_res.get('case_max_cooler_height_mm')}mm của Case '{case_name}'."
                )
            elif cooler_res.get("status") == "MISSING_DATA":
                warnings.append(
                    f"[MISSING_DATA] Không đủ thông số chiều cao tản nhiệt hoặc case trong CSDL."
                )

        # 4B. TỔNG HỢP KIỂM ĐỊNH VẬT LÝ TOÀN BỘ (PHYSICAL SYNERGY GRAPH TRAVERSAL O(1))
        if case_name and main_name and cooler_name and cpu_name:
            phys_res = check_physical_hardware_synergy(
                case_name=case_name,
                mb_name=main_name,
                cooler_name=cooler_name,
                cpu_name=cpu_name,
                psu_name=psu_name,
                gpu_name=gpu_name,
            )
            if not phys_res.get("is_all_synergistic") and phys_res.get("status") == "INCOMPATIBLE":
                for r_msg in phys_res.get("reasons", []):
                    if r_msg.startswith("❌"):
                        criticals.append(f"[PHYSICAL SYNERGY] {r_msg}")

        # 5. KIỂM TOÁN NGHẼN CỔ CHAI THEO TÁC VỤ (CONTEXTUAL BOTTLENECK AUDIT)
        dyn_prof = wp.get("dynamic_profile") or {}
        wp_data = dyn_prof.get("workload_profile") or {}
        is_hybrid = wp_data.get("is_hybrid", False)
        target_res = wp_data.get("target_resolution") or wp.get("parsed_req", {}).get("target_resolution") or "1080p"
        detected_apps = wp_data.get("detected_apps") or wp.get("parsed_req", {}).get("target_apps") or []
        user_q = state.get("user_query", "").lower()

        # a) Game Esport (CS2, Valorant, LMHT)
        is_esport = any(a in detected_apps for a in ["cs2", "valorant", "lol"]) or "esport" in user_q
        if is_esport and cpu_score < 8.0 and gpu_score >= 7.5:
            warnings.append(
                f"[CONTEXTUAL BOTTLENECK] Game Esport đòi hỏi CPU đơn nhân và L3 cache mạnh. "
                f"CPU '{cpu_name}' (Score: {cpu_score:.1f} < 8.0) có thể gây nghẽn FPS 1% Low khi phối cùng GPU '{gpu_name}'."
            )

        # b) Game AAA ở độ phân giải 2K / 4K / Ultrawide
        is_high_res_aaa = target_res in ("2K_1440p", "4K_UHD", "ultrawide_21_9", "4k", "2k") or workload_type in ("gaming_4k", "gaming_2k")
        if is_high_res_aaa and gpu_name:
            if (target_res in ("4K_UHD", "ultrawide_21_9", "4k") or workload_type == "gaming_4k") and actual_vram < 12:
                criticals.append(
                    f"[CONTEXTUAL BOTTLENECK] Tràn bộ nhớ VRAM: Game AAA ở độ phân giải cao yêu cầu VRAM >= 12GB. "
                    f"GPU '{gpu_name}' chỉ có {actual_vram}GB VRAM."
                )
            if cpu_score < gpu_score - 1.8:
                criticals.append(
                    f"[CONTEXTUAL BOTTLENECK] Significant Bottleneck: CPU '{cpu_name}' (Score: {cpu_score:.1f}) "
                    f"quá yếu so với GPU '{gpu_name}' (Score: {gpu_score:.1f}, chênh lệch > 1.8 điểm ở độ phân giải cao)."
                )

        # c) Tác vụ Hybrid (Stream + Game / Giả lập / Dựng phim)
        is_hybrid_task = (
            is_hybrid
            or wp_data.get("secondary_workload") in ("streaming", "virtualization")
            or workload_type in ("ai_ml", "content_creation")
            or wp.get("parsed_req", {}).get("multitasking_heavy", False)
        )
        if is_hybrid_task:
            if cpu_cores < 6:
                criticals.append(
                    f"[CONTEXTUAL BOTTLENECK] Thiếu tài nguyên đa nhiệm nền: Tác vụ Hybrid yêu cầu tối thiểu 6 Cores / 12 Threads. "
                    f"CPU '{cpu_name}' chỉ có {cpu_cores} nhân."
                )
            elif cpu_cores < 8 and budget_ceiling >= 30_000_000:
                criticals.append(
                    f"[CONTEXTUAL BOTTLENECK] Thiếu tài nguyên đa nhiệm nền: Tác vụ Hybrid cao cấp yêu cầu tối thiểu 8 Cores. "
                    f"CPU '{cpu_name}' chỉ có {cpu_cores} nhân."
                )
            elif cpu_cores < 8:
                notes.append(
                    f"[CONTEXTUAL NOTE] CPU '{cpu_name}' ({cpu_cores} nhân) đáp ứng tốt tác vụ dựng video/stream ở ngân sách này; có thể cân nhắc nâng lên 8 nhân nếu làm việc chuyên nghiệp cao cấp hơn."
                )
            if actual_ram < 32 and budget_ceiling >= 20_000_000:
                criticals.append(
                    f"[CONTEXTUAL BOTTLENECK] Thiếu tài nguyên đa nhiệm nền: Tác vụ Hybrid yêu cầu tối thiểu 32GB RAM. "
                    f"RAM '{ram_name}' chỉ có {actual_ram}GB."
                )

        # d) Hard constraints cơ bản (VRAM / RAM sàn nếu chưa vi phạm ở trên)
        if vram_min > 0 and actual_vram < vram_min and not any("Tràn bộ nhớ VRAM" in c for c in criticals):
            if actual_vram >= 8 and budget_ceiling < 35_000_000:
                warnings.append(
                    f"[VRAM] GPU '{gpu_name}' có {actual_vram}GB VRAM (khuyến nghị {vram_min}GB cho tác vụ {workload_type} chuyên nghiệp, nhưng 8GB vẫn vận hành ổn định trong phân khúc giá này)."
                )
            else:
                criticals.append(
                    f"[VRAM] GPU '{gpu_name}' có {actual_vram}GB VRAM < {vram_min}GB tối thiểu cho workload {workload_type}."
                )
        if ram_min > 0 and actual_ram < ram_min and not any("Tác vụ Hybrid yêu cầu tối thiểu 32GB RAM" in c for c in criticals):
            criticals.append(
                f"[RAM] RAM '{ram_name}' có {actual_ram}GB < {ram_min}GB tối thiểu cho workload {workload_type}."
            )

        # e) Bổ sung kết quả từ check_cpu_gpu_bottleneck nếu chưa được ghi nhận
        if cpu_name and gpu_name:
            bottleneck = check_cpu_gpu_bottleneck(cpu_name, gpu_name, workload_type)
            if bottleneck.get("is_critical") and not any("Significant Bottleneck" in c for c in criticals):
                criticals.append(f"[BOTTLENECK] {bottleneck['explanation']}")
            elif bottleneck.get("bottleneck_risk") == "mild" and not any("FPS 1% Low" in w for w in warnings):
                warnings.append(f"[BOTTLENECK] {bottleneck['explanation']}")
            elif not bottleneck.get("is_critical") and bottleneck.get("bottleneck_risk") != "mild":
                notes.append(f"[BALANCE] {bottleneck['explanation']}")

        # f) KIỂM TOÁN CÁC TRƯỜNG HỢP CHUYÊN BIỆT (SPECIALIZED WORKLOAD AUDIT):
        # 1. Giả lập Android nhiều tab (NoxPlayer, LDPlayer, Memu)
        is_emulator_workload = (
            workload_type == "emulator_multitab"
            or any(a in detected_apps for a in ["nox", "noxplayer", "ldplayer", "memu", "bluestacks", "emulator"])
            or any(k in user_q for k in ["giả lập", "gia lap", "nox", "ldplayer", "memu", "tab"])
        )
        if is_emulator_workload:
            if cpu_cores < 8:
                criticals.append(
                    f"[EMULATOR CPU CORES] Máy chạy giả lập Android nhiều tab yêu cầu tối thiểu 8-10 nhân CPU "
                    f"(như Core i5 13400/14400 hoặc Ryzen 7 5700X). CPU '{cpu_name}' chỉ có {cpu_cores} nhân."
                )
            if actual_ram < 32:
                criticals.append(
                    f"[EMULATOR RAM CAPACITY] Máy chạy giả lập Android nhiều tab yêu cầu tối thiểu 32GB RAM "
                    f"(mỗi tab tốn 2GB-3GB RAM). RAM '{ram_name}' chỉ có {actual_ram}GB."
                )
            if budget_ceiling >= 28_000_000 and actual_ram < 64:
                warnings.append(
                    f"[EMULATOR 64GB RAM] Với ngân sách cao ({budget_ceiling:,} VND) cho 20-30+ tab giả lập, "
                    f"khuyến nghị nâng cấp lên 64GB RAM (và bo mạch chủ có 4 khe để nâng cấp lên 128GB)."
                )
            gpu_price_cand = _get_comp_price(gpu_name)
            if budget_ceiling > 0 and gpu_price_cand > budget_ceiling * 0.38 and (cpu_cores <= 8 or actual_ram < 32):
                criticals.append(
                    f"[EMULATOR GPU IMBALANCE] Cấu hình dồn quá nhiều ngân sách vào GPU cao cấp ({gpu_price_cand:,} VND) "
                    f"trong khi CPU/RAM bị thiếu hụt. Giả lập Android chỉ cần GPU tầm trung (6GB-8GB VRAM) và ưu tiên dồn tiền vào CPU nhiều nhân và RAM lớn."
                )

        # 2. Máy chạy Trí tuệ nhân tạo (AI / Deep Learning / LLM / Stable Diffusion)
        is_ai_workload = (
            workload_type == "ai_ml"
            or any(a in detected_apps for a in ["stable_diffusion", "ollama", "pytorch", "tensorflow", "comfyui"])
            or any(k in user_q for k in ["ai", "deep learning", "llm", "stable diffusion", "train model", "huấn luyện"])
        )
        if is_ai_workload and (gpu_comp or gpu_name):
            gpu_full_text = f"{gpu_comp.get('name', '') if gpu_comp else ''} {gpu_comp.get('chipset', '') if gpu_comp else ''} {gpu_comp.get('brand', '') if gpu_comp else ''} {gpu_name or ''}".lower()
            is_nvidia = any(k in gpu_full_text for k in ["geforce", "rtx", "gtx", "nvidia"])
            is_non_nvidia = any(k in gpu_full_text for k in ["radeon", "amd", "arc", "intel arc"])
            if is_non_nvidia or not is_nvidia:
                criticals.append(
                    f"[AI GPU VENDOR] 🔴 Sai hệ sinh thái GPU: Tác vụ AI / Deep Learning / LLM / Stable Diffusion "
                    f"BẮT BUỘC dùng GPU của NVIDIA (để tận dụng CUDA Core và Tensor Core). GPU '{gpu_name}' không được hỗ trợ tối ưu!"
                )
            if actual_vram < 12:
                criticals.append(
                    f"[AI VRAM MIN] 🔴 Tràn bộ nhớ VRAM đồ họa: Chạy mô hình AI / Deep Learning yêu cầu tối thiểu 12GB VRAM "
                    f"(như RTX 3060 12GB hoặc RTX 4060 Ti 16GB cho cơ bản; 16GB-24GB cho huấn luyện). GPU '{gpu_name}' chỉ có {actual_vram}GB VRAM."
                )
            if actual_vram > 0 and actual_ram < actual_vram * 2:
                criticals.append(
                    f"[AI RAM RATIO] 🔴 Thiếu tỷ lệ RAM hệ thống: Tác vụ AI yêu cầu RAM hệ thống tối thiểu phải gấp đôi VRAM GPU "
                    f"(GPU {actual_vram}GB VRAM -> RAM hệ thống tối thiểu {actual_vram * 2}GB, khuyến nghị 64GB) để nạp dữ liệu và trọng số model!"
                )

        # 3. Máy Thiết kế Đồ họa & Dựng hình (Graphic Design / 3D / Video Editing)
        is_content_workload = (
            workload_type == "content_creation"
            or any(a in detected_apps for a in ["premiere", "after_effects", "photoshop", "blender", "c4d", "vray", "unreal"])
            or any(k in user_q for k in ["đồ họa", "do hoa", "dựng phim", "dung phim", "edit video", "render", "blender", "photoshop", "premiere"])
        )
        if is_content_workload:
            is_video_edit = any(a in detected_apps for a in ["premiere", "after_effects"]) or any(k in user_q for k in ["premiere", "after effects", "edit video", "dựng video"])
            is_3d_render = any(a in detected_apps for a in ["blender", "c4d", "vray", "unreal"]) or any(k in user_q for k in ["3d", "blender", "cinema4d", "v-ray", "unreal"])
            if is_video_edit and (cpu_comp or cpu_name):
                c_name_l = f"{cpu_comp.get('name', '') if cpu_comp else ''} {cpu_name or ''}".lower()
                if "intel" in c_name_l and (" f" in c_name_l or c_name_l.endswith("f") or "kf" in c_name_l):
                    warnings.append(
                        f"[QUICKSYNC] CPU '{cpu_name}' thuộc dòng F (không có iGPU). Dựng video Premiere Pro / After Effects "
                        f"ưu tiên chọn CPU Intel dòng non-F (có iGPU) để tận dụng công nghệ Intel QuickSync tăng tốc render và timeline preview mượt mà."
                    )
            if is_3d_render and (gpu_comp or gpu_name):
                gpu_full_text = f"{gpu_comp.get('name', '') if gpu_comp else ''} {gpu_comp.get('chipset', '') if gpu_comp else ''} {gpu_name or ''}".lower()
                if "rtx" not in gpu_full_text or actual_vram < 12:
                    criticals.append(
                        f"[3D GPU VRAM] Render 3D kiến trúc / hoạt hình ưu tiên GPU NVIDIA dòng RTX có nhiều nhân RT Core "
                        f"và VRAM tối thiểu 12GB để tránh lỗi thiếu bộ nhớ (Out-Of-Memory) khi nạp khung cảnh chi tiết. GPU '{gpu_name}' ({actual_vram}GB) không đủ đáp ứng an toàn."
                    )

        # 6. Technical pros, cons, thermals từ Neo4j
        all_comp_names = [v for v in components.values() if v]
        critique_data = get_critique_data(all_comp_names)
        for item in critique_data:
            c_name = item.get("name", "")
            cons = item.get("cons")
            thermals = item.get("thermals")
            if cons:
                notes.append(f"[CONS] {c_name}: {cons}")
            if thermals:
                notes.append(f"[THERMAL] {c_name}: {thermals}")

        if criticals:
            any_critical_exists = True

        issue_report[build_key] = {
            "critical": criticals,
            "warning": warnings,
            "note": notes,
        }

    issue_report["summary"] = {
        "has_any_critical": any_critical_exists,
    }

    return {
        "issue_report": issue_report,
        "critique_report": issue_report,
        "is_approved_by_critic": not any_critical_exists,
    }


# ---------------------------------------------------------------------------
# Node 3: Refiner Adjust (Controlled Rebalance for CRITICAL only)
# ---------------------------------------------------------------------------

def node_refiner_adjust(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 3: Chỉ sửa chữa các lỗi kỹ thuật CRITICAL thực sự (socket mismatch, RAM type, PSU quá tải).
    Tuân thủ quy trình cân nhắc chi phí kinh tế kỹ thuật.
    """
    refine_count = state.get("refinement_count", 0) + 1
    proposals = state["proposals"]
    issue_report = state.get("issue_report", {})
    wp = state.get("workload_profile", {})
    workload_type = wp.get("workload_type", "gaming_1080p")
    budget_ceiling = wp.get("budget_vnd") or state.get("budget_vnd") or 25_000_000
    u_query = state.get("user_query", "")
    u_prefs = extract_user_build_preferences(u_query)
    brand_prefs = u_prefs.get("brand_preferences", {})
    user_fixed_comps = u_prefs.get("fixed_components", {})

    for build_key, cand in proposals.items():
        criticals = issue_report.get(build_key, {}).get("critical", [])
        if not criticals:
            continue

        build = cand["components"]

        for issue in criticals:
            # 0. Khắc phục lỗi Form Factor & Kích thước (Mainboard ATX vs Case mATX hoặc Cooler Height)
            if "[FORM FACTOR]" in issue:
                # Đổi Case sang mã hỗ trợ chuẩn ATX (như case_004 Deepcool CC560 hoặc case_017 Xigmatek Gaming X)
                atx_cases = [
                    "Vỏ máy tính Xigmatek Gaming X 3FX 3 fan LED",
                    "Vỏ máy tính Deepcool CC560 ARGB Black",
                    "Vỏ máy tính Corsair 4000D AIRFLOW Black",
                    "Vỏ máy tính ASUS TUF Gaming GT502 White"
                ]
                found_case = None
                for c_name in atx_cases:
                    c_obj = get_component_by_name(c_name)
                    if c_obj:
                        found_case = c_obj["name"]
                        break
                if found_case:
                    build["Case"] = found_case
                else:
                    # Nếu không đổi được Case, hạ bo mạch chủ xuống chuẩn Micro-ATX tương đương
                    cpu_name = build.get("CPU")
                    if cpu_name:
                        matx_m = get_compatible_mainboards(cpu_name, max_price=None, sort_by="value", limit=5)
                        for m in matx_m:
                            if "M" in m.get("model", "") or "M" in m.get("name", ""):
                                build["Mainboard"] = m["name"]
                                break

            elif "[COOLER CLEARANCE]" in issue:
                # Hạ tản nhiệt xuống mã phổ thông gọn gàng (như ID-Cooling SE-214-XT cao 150mm) hoặc đổi Case rộng hơn
                lower_cooler = get_component_by_name("ID-Cooling SE-214-XT")
                if lower_cooler:
                    build["Cooler"] = lower_cooler["name"]
                else:
                    wide_case = get_component_by_name("Deepcool CC560")
                    if wide_case:
                        build["Case"] = wide_case["name"]

            # 0b. Khắc phục lỗi Tản nhiệt & VRM cho CPU ngốn điện cao (dòng K / TDP >= 125W)
            elif "[THERMAL AUDIT]" in issue or "[VRM POWER PHASE]" in issue:
                cpu_name = build.get("CPU")
                curr_tot = _calculate_total_price(build)
                is_high_tier = budget_ceiling >= 35_000_000

                if is_high_tier:
                    # Với phân khúc Tier 3 (> 35M) hoặc tác vụ Render 3D / Đồ họa:
                    # BẢO VỆ CPU ĐẦU BẢNG (KHÔNG HẠ CPU XUỐNG 6 NHÂN), trang bị tản nước AIO 360mm và Mainboard VRM dày
                    aio_coolers = [
                        "Tản nhiệt nước Cooler Master MasterLiquid 360 Core II ARGB",
                        "Tản nhiệt nước MSI MAG CORELIQUID A13 360 Đen",
                        "Tản nhiệt nước AIO Deepcool LE360 V2"
                    ]
                    for cl_name in aio_coolers:
                        cl_obj = get_component_by_name(cl_name)
                        if cl_obj:
                            build["Cooler"] = cl_obj["name"]
                            break

                    # Đảm bảo Case đủ rộng cho Rad 360mm
                    wide_cases = [
                        "Case Deepcool CC560 V2 Black",
                        "Vỏ Case NZXT H5 Flow Black",
                        "Case Montech AIR 903 MAX Black"
                    ]
                    for wc in wide_cases:
                        wc_obj = get_component_by_name(wc)
                        if wc_obj:
                            build["Case"] = wc_obj["name"]
                            break

                elif curr_tot + 2_500_000 <= budget_ceiling:
                    # Nâng Mainboard lên B760 Mortar / Tomahawk / TUF Gaming có heatsink VRM dày
                    heavy_vrm_mains = [
                        "Mainboard MSI MAG B760 TOMAHAWK WIFI",
                        "Mainboard ASUS TUF GAMING B760M-PLUS WIFI D4",
                        "Mainboard ASUS TUF GAMING B650M-PLUS WIFI"
                    ]
                    for m_name in heavy_vrm_mains:
                        m_obj = get_component_by_name(m_name)
                        if m_obj:
                            build["Mainboard"] = m_obj["name"]
                            # ĐỒNG BỘ LẠI RAM KHỚP 100% CHUẨN VỚI BO MẠCH MỚI
                            new_r = get_compatible_rams(build["Mainboard"], max_price=None, sort_by="value", limit=10)
                            if new_r:
                                req_r = wp.get("constraints", {}).get("ram_min_gb", 16)
                                if req_r >= 32:
                                    p16 = [r for r in new_r if (r.get("capacity_gb") or 0) == 16]
                                    if p16:
                                        build["RAM"] = f"2 x {p16[0]['name']}"
                                    else:
                                        build["RAM"] = new_r[0]["name"] if is_ram_kit(new_r[0]) else f"2 x {new_r[0]['name']}"
                                else:
                                    build["RAM"] = new_r[0]["name"] if is_ram_kit(new_r[0]) else f"2 x {new_r[0]['name']}"
                            break
                    # Nâng Tản nhiệt lên tản tháp đôi 6 ống đồng hoặc tản nước AIO
                    better_coolers = [
                        "Tản Nhiệt Khí CPU Cooler Master Hyper 620S ARGB",
                        "Tản nhiệt nước Cooler Master MasterLiquid 360 Core II ARGB",
                        "Tản Nhiệt Khí CPU Deepcool AK620 Digital"
                    ]
                    for cl_name in better_coolers:
                        cl_obj = get_component_by_name(cl_name)
                        if cl_obj:
                            build["Cooler"] = cl_obj["name"]
                            break
                else:
                    # Phương án B (Chỉ áp dụng cho dàn tầm trung/thấp < 25M khi ngân sách thực sự eo hẹp):
                    # HẠ CPU từ dòng K (i5-14600K/KF) xuống dòng thường mát hơn (TDP 65W)
                    has_disc_gpu = bool(build.get("GPU") and str(build.get("GPU")).strip().lower() not in ("", "none", "n/a") and not any(k in str(build.get("GPU")).lower() for k in ["tích hợp", "igpu"]))
                    if not has_disc_gpu:
                        safer_cpus = [
                            "CPU Intel Core i5-13400",
                            "CPU Intel Core i5-12400",
                            "CPU AMD Ryzen 5 5600GT",
                            "CPU AMD Ryzen 5 7600"
                        ]
                    else:
                        safer_cpus = [
                            "CPU Intel Core i5-13400F",
                            "CPU Intel Core i5-14400F",
                            "CPU AMD Ryzen 5 7600"
                        ]
                    for sc_name in safer_cpus:
                        sc_obj = get_component_by_name(sc_name)
                        if sc_obj:
                            build["CPU"] = sc_obj["name"]
                            break

                    curr_mb = build.get("Mainboard", "")
                    mb_compat = check_cpu_mainboard_compatibility(build.get("CPU", ""), curr_mb).get("status") == "COMPATIBLE" if curr_mb else False
                    if not mb_compat:
                        better_mains = [
                            "Mainboard MSI MAG B760M MORTAR WIFI DDR4",
                            "Mainboard Gigabyte B760M AORUS ELITE AX DDR4",
                            "Mainboard ASUS TUF GAMING B760M-PLUS WIFI D4",
                            "Mainboard ASRock B760M Pro RS DDR4"
                        ]
                        for bm in better_mains:
                            bm_obj = get_component_by_name(bm)
                            if bm_obj and check_cpu_mainboard_compatibility(build.get("CPU", ""), bm_obj["name"]).get("status") == "COMPATIBLE":
                                build["Mainboard"] = bm_obj["name"]
                                # ĐỒNG BỘ LẠI RAM KHỚP 100% CHUẨN VỚI BO MẠCH MỚI
                                new_r = get_compatible_rams(build["Mainboard"], max_price=None, sort_by="value", limit=10)
                                if new_r:
                                    req_r = wp.get("constraints", {}).get("ram_min_gb", 16)
                                    if req_r >= 32:
                                        p16 = [r for r in new_r if (r.get("capacity_gb") or 0) == 16]
                                        if p16:
                                            build["RAM"] = f"2 x {p16[0]['name']}"
                                        else:
                                            build["RAM"] = new_r[0]["name"] if is_ram_kit(new_r[0]) else f"2 x {new_r[0]['name']}"
                                    else:
                                        if budget_ceiling < 15_000_000:
                                            build["RAM"] = new_r[0]["name"]
                                        else:
                                            build["RAM"] = new_r[0]["name"] if is_ram_kit(new_r[0]) else f"2 x {new_r[0]['name']}"
                                break
                    better_air_coolers = [
                        "Tản Nhiệt Khí CPU Cooler Master Hyper 620S ARGB",
                        "Tản Nhiệt Khí CPU ID-Cooling SE-214-XT ARGB"
                    ]
                    for bac in better_air_coolers:
                        bac_obj = get_component_by_name(bac)
                        if bac_obj:
                            build["Cooler"] = bac_obj["name"]
                            break

            # 0b1. Khắc phục lỗi Cardinality Audit (xóa tiền tố 2 x khỏi các linh kiện độc nhất)
            elif "[CARDINALITY AUDIT]" in issue:
                for s_cat in ["Mainboard", "CPU", "GPU", "PSU", "Case", "Cooler"]:
                    if build.get(s_cat):
                        build[s_cat] = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', str(build[s_cat])).strip()

            # 0b2. Khắc phục lỗi Anti-Double Multiplier (Kit đôi sẵn bị gắn 2 x)
            elif "[RAM PACKAGING AUDIT]" in issue:
                if build.get("RAM"):
                    build["RAM"] = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', str(build["RAM"])).strip()

            # 0c. Khắc phục lỗi RAM Single-Channel (Dual-Channel Enforcement)
            elif "[RAM CHANNEL AUDIT]" in issue:
                ram_name = build.get("RAM", "")
                clean_ram = ram_name.replace("2 x ", "").replace("2x ", "").strip()
                main_name = build.get("Mainboard", "")
                c_ram = get_component_by_name(clean_ram)
                cap = (c_ram.get("capacity_gb") or 16) if c_ram else 16
                # Với phân khúc tiết kiệm (< 15 triệu), giữ 1 thanh 16GB để bảo vệ ngân sách CPU & GPU
                if budget_ceiling < 15_000_000:
                    build["RAM"] = clean_ram
                elif cap == 16 and budget_ceiling <= 22_000_000 and main_name:
                    compat_rams = get_compatible_rams(main_name, max_price=None, sort_by="value", limit=10)
                    if brand_prefs.get("RAM") and compat_rams:
                        b_ram = brand_prefs["RAM"].lower()
                        b_matched = [r for r in compat_rams if b_ram in (r.get("name") or "").lower()]
                        if b_matched:
                            compat_rams = b_matched
                    r8 = [r for r in compat_rams if (r.get("capacity_gb") or 0) == 8]
                    if r8 and (_get_comp_price(f"2 x {r8[0]['name']}") < _get_comp_price(f"2 x {clean_ram}")):
                        build["RAM"] = f"2 x {r8[0]['name']}"
                    else:
                        build["RAM"] = f"2 x {clean_ram}"
                else:
                    build["RAM"] = f"2 x {clean_ram}"

            # 0d. Khắc phục xung đột vật lý chuẩn RAM (DDR4 vs DDR5 - Physical Notch Conflict)
            elif ("xung đột" in issue.lower() and "ram" in issue.lower()) or ("ddr4" in issue.lower() and "ddr5" in issue.lower()):
                mb_name = build.get("Mainboard", "")
                if mb_name:
                    compat_rams = get_compatible_rams(mb_name, max_price=None, sort_by="value", limit=10)
                    if brand_prefs.get("RAM") and compat_rams:
                        b_ram = brand_prefs["RAM"].lower()
                        b_matched = [r for r in compat_rams if b_ram in (r.get("name") or "").lower()]
                        if b_matched:
                            compat_rams = b_matched
                    if compat_rams:
                        req_r = wp.get("constraints", {}).get("ram_min_gb", 16)
                        if req_r >= 32:
                            single_32 = [r for r in compat_rams if (r.get("capacity_gb") or 0) >= 32]
                            if single_32:
                                build["RAM"] = single_32[0]["name"]
                            else:
                                pair_16 = [r for r in compat_rams if (r.get("capacity_gb") or 0) == 16]
                                if pair_16:
                                    build["RAM"] = f"2 x {pair_16[0]['name']}"
                                else:
                                    build["RAM"] = f"2 x {compat_rams[0]['name']}"
                        else:
                            c_r = compat_rams[0]
                            if budget_ceiling < 15_000_000:
                                build["RAM"] = c_r["name"]
                            else:
                                build["RAM"] = c_r["name"] if is_ram_kit(c_r) else f"2 x {c_r['name']}"

            # 0e. Khắc phục nghẽn CPU trong tác vụ Đồ họa 3D Render & 4K Gaming
            elif "nghẽn cổ chai cpu" in issue.lower() or "cpu bottleneck" in issue.lower():
                high_core_cpus = [
                    "CPU Intel Core i7-14700KF",
                    "CPU Intel Core i7-14700K",
                    "CPU AMD Ryzen 9 7900X",
                    "CPU AMD Ryzen 7 7800X3D"
                ]
                for hc in high_core_cpus:
                    hc_obj = get_component_by_name(hc)
                    if hc_obj:
                        build["CPU"] = hc_obj["name"]
                        break

            # 1. Khắc phục lỗi nguồn quá tải hoặc thiếu hụt công suất (PSU Deficit Correction)
            elif "[COMPAT] Lỗi nguồn" in issue or "[POWER" in issue or "thiếu công suất nguồn" in issue.lower() or "quá tải" in issue.lower():
                cpu_comp = get_component_by_name(build.get("CPU"))
                gpu_comp = get_component_by_name(build.get("GPU"))
                cpu_tdp = (cpu_comp.get("max_tdp") or cpu_comp.get("base_tdp") or 65) if cpu_comp else 65
                gpu_power = (gpu_comp.get("power_consumption_w") or 150) if gpu_comp else 0

                p_base = cpu_tdp + gpu_power + 100
                he_so = 1.40 if gpu_power >= 300 else (1.35 if gpu_power >= 200 else 1.25)
                rec_w = (gpu_comp.get("recommended_psu_w") or 0) if gpu_comp else 0
                target_w = int(max(rec_w, p_base * he_so, 850 if gpu_power >= 300 else (750 if gpu_power >= 200 else 650)))

                # Ưu tiên nguồn đạt chuẩn công suất thực và có chứng nhận an toàn (phân tầng theo công suất yêu cầu)
                if target_w <= 650:
                    preferred_psus = [
                        "Nguồn máy tính Mik C650B 650W 80 Plus Bronze",
                        "Nguồn máy tính MSI MAG A650BN 650W 80 Plus Bronze",
                        "Nguồn máy tính Deepcool PK650D 650W 80 Plus Bronze",
                        "Nguồn máy tính ASUS TUF Gaming 750W 80 Plus Gold",
                        "Nguồn máy tính Corsair RM850e 850W 80 Plus Gold ATX 3.0 Fully Modular"
                    ]
                elif target_w <= 750:
                    preferred_psus = [
                        "Nguồn máy tính ASUS TUF Gaming 750W 80 Plus Gold",
                        "Nguồn máy tính Gigabyte UD850GM 850W 80 Plus Gold PG5",
                        "Nguồn máy tính Corsair RM850e 850W 80 Plus Gold ATX 3.0 Fully Modular"
                    ]
                else:
                    preferred_psus = [
                        "Nguồn máy tính Gigabyte UD850GM 850W 80 Plus Gold PG5",
                        "Nguồn máy tính Corsair RM850e 850W 80 Plus Gold ATX 3.0 Fully Modular"
                    ]
                selected_psu = None
                for p_name in preferred_psus:
                    p_obj = get_component_by_name(p_name)
                    if p_obj and (p_obj.get("wattage_w") or 0) >= target_w:
                        selected_psu = p_obj["name"]
                        break
                if not selected_psu:
                    psus = get_components_by_category("PSU", max_price=4_500_000, sort_by="value", limit=20)
                    safe_psus = [p for p in psus if (p.get("wattage_w") or 0) >= target_w]
                    if safe_psus:
                        selected_psu = safe_psus[0]["name"]
                if selected_psu:
                    build["PSU"] = selected_psu

            # 2. Khắc phục lỗi VRAM thiếu hụt hoặc tràn VRAM ở 2K Ultrawide / 4K hoặc 3D Render
            elif ("[VRAM]" in issue or "Tràn bộ nhớ VRAM" in issue or "[3D GPU VRAM]" in issue) and "GPU" not in user_fixed_comps:
                user_q_l = (state.get("user_query") or "").lower()
                req_nvidia = (
                    "[3D GPU VRAM]" in issue
                    or "[AI GPU VENDOR]" in issue
                    or brand_prefs.get("GPU") == "nvidia"
                    or any(k in user_q_l for k in ["render", "blender", "3d", "ai", "deep learning"])
                    or workload_type in ("content_creation", "ai_ml")
                )
                vram_target = 12 if ("4K" in issue or "Ultrawide" in issue or "3D" in issue or "[3D GPU VRAM]" in issue or workload_type in ("gaming_4k", "gaming_2k", "content_creation", "ai_ml")) else wp.get("constraints", {}).get("vram_min_gb", 8)
                curr_gpu_price = _get_comp_price(build.get("GPU"))
                safer_gpus = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=max(curr_gpu_price + 2_000_000, int(budget_ceiling * 0.55)),
                    vram_min_gb=vram_target,
                    strategy="value",
                    require_nvidia=req_nvidia,
                    limit=3
                )
                if safer_gpus:
                    build["GPU"] = safer_gpus[0]["name"]

            # 3. Khắc phục lỗi RAM thiếu dung lượng (Hybrid / Multitasking)
            elif "[RAM]" in issue or "Thiếu tài nguyên đa nhiệm nền: Tác vụ Hybrid yêu cầu tối thiểu 32GB RAM" in issue:
                ram_min = 32 if ("32GB" in issue or "Hybrid" in issue) else wp.get("constraints", {}).get("ram_min_gb", 16)
                main_name = build.get("Mainboard")
                if main_name:
                    compat_rams = get_compatible_rams(main_name, max_price=4_500_000, sort_by="value", limit=10)
                    if compat_rams:
                        if ram_min >= 32:
                            single_32 = [r for r in compat_rams if (r.get("capacity_gb") or 0) >= 32]
                            if single_32:
                                build["RAM"] = single_32[0]["name"]
                            else:
                                pair_16 = [r for r in compat_rams if (r.get("capacity_gb") or 0) == 16]
                                if pair_16:
                                    build["RAM"] = f"2 x {pair_16[0]['name']}"
                                else:
                                    build["RAM"] = f"2 x {compat_rams[0]['name']}"
                        else:
                            build["RAM"] = compat_rams[0]["name"] if is_ram_kit(compat_rams[0]) else f"2 x {compat_rams[0]['name']}"

            # 3b. Khắc phục lỗi sai hãng GPU cho AI (AI GPU VENDOR)
            elif "[AI GPU VENDOR]" in issue:
                ai_gpus = get_gpu_candidates_for_workload(
                    workload_type="ai_ml",
                    max_price=int(budget_ceiling * 0.55),
                    vram_min_gb=12,
                    strategy="performance",
                    require_nvidia=True,
                    limit=3
                )
                if ai_gpus:
                    build["GPU"] = ai_gpus[0]["name"]

            # 3c. Khắc phục lỗi tỷ lệ RAM cho AI hoặc RAM giả lập Android
            elif "[AI RAM RATIO]" in issue or "[EMULATOR RAM CAPACITY]" in issue:
                req_ram = 32
                if "[AI RAM RATIO]" in issue:
                    gpu_ref = get_component_by_name(build.get("GPU"))
                    if gpu_ref:
                        req_ram = max(32, (gpu_ref.get("vram_gb") or 0) * 2)
                main_name = build.get("Mainboard")
                if main_name:
                    compat_rams = get_compatible_rams(main_name, max_price=None, sort_by="value", limit=12)
                    target_rams = [r for r in compat_rams if (r.get("capacity_gb") or 0) >= req_ram]
                    if target_rams:
                        build["RAM"] = target_rams[0]["name"] if is_ram_kit(target_rams[0]) else f"2 x {target_rams[0]['name']}"

            # 3d. Khắc phục lỗi CPU & GPU cho giả lập Android
            elif "[EMULATOR CPU CORES]" in issue or "[EMULATOR GPU IMBALANCE]" in issue:
                emu_cpus = get_cpu_candidates_for_workload(
                    workload_type="emulator_multitab",
                    max_price=int(budget_ceiling * 0.40),
                    strategy="performance",
                    min_cores=8,
                    limit=3
                )
                if emu_cpus:
                    build["CPU"] = emu_cpus[0]["name"]
                emu_gpus = get_gpu_candidates_for_workload(
                    workload_type="emulator_multitab",
                    max_price=min(8_500_000, int(budget_ceiling * 0.28)),
                    vram_min_gb=6,
                    strategy="value",
                    limit=3
                )
                if emu_gpus:
                    build["GPU"] = emu_gpus[0]["name"]

            # 4. Khắc phục lỗi CPU Bottleneck (nghẽn đơn nhân Esport hoặc thiếu nhân đa nhiệm)
            elif "[BOTTLENECK]" in issue or "[CONTEXTUAL BOTTLENECK]" in issue:
                min_c = 8 if ("8 nhân" in issue or "8 Cores" in issue or "Hybrid" in issue) else wp.get("constraints", {}).get("cpu_cores_min", 6)
                better_cpus = get_cpu_candidates_for_workload(
                    workload_type,
                    max_price=int(budget_ceiling * 0.32),
                    strategy="balanced",
                    min_cores=min_c,
                    limit=3
                )
                if better_cpus:
                    build["CPU"] = better_cpus[0]["name"]
                    new_m = get_compatible_mainboards(build["CPU"], max_price=None, sort_by="price_asc", limit=1)
                    if new_m:
                        build["Mainboard"] = new_m[0]["name"]
                        new_r = get_compatible_rams(build["Mainboard"], max_price=None, sort_by="price_asc", limit=5)
                        if new_r:
                            if wp.get("constraints", {}).get("ram_min_gb", 16) >= 32:
                                p16 = [r for r in new_r if (r.get("capacity_gb") or 0) == 16]
                                if p16:
                                    build["RAM"] = f"2 x {p16[0]['name']}"
                                else:
                                    build["RAM"] = new_r[0]["name"] if is_ram_kit(new_r[0]) else f"2 x {new_r[0]['name']}"
                            else:
                                chosen_r = new_r[0]
                                if budget_ceiling < 15_000_000:
                                    build["RAM"] = chosen_r["name"]
                                else:
                                    build["RAM"] = chosen_r["name"] if is_ram_kit(chosen_r) else f"2 x {chosen_r['name']}"

            # 4b. Khắc phục lỗi Tản nhiệt quá thừa cho CPU non-K ([COOLER OVERKILL]) và dồn tiền nâng cấp GPU/CPU
            elif "[COOLER OVERKILL]" in issue and "Cooler" not in user_fixed_comps:
                _aio_kw_ref = ("360", "240", "liquid", "aio", "nước", "nuoc", "water", "nautilus", "masterliquid", "coreliquid")
                air_coolers = [
                    c for c in get_components_by_category("Cooler", max_price=850_000, sort_by="value", limit=15)
                    if (c.get("price_vnd") or 0) >= 340_000
                    and "ice200" not in (c.get("name") or "").lower()
                    and not any(ak in (c.get("name") or "").lower() for ak in _aio_kw_ref)
                ]
                if air_coolers:
                    build["Cooler"] = air_coolers[0]["name"]
                else:
                    bc = get_component_by_name("ID-Cooling SE-214-XT")
                    if bc:
                        build["Cooler"] = bc["name"]

                # Tái đầu tư phần tiền vừa tiết kiệm vào GPU cho các tác vụ ưu tiên GPU (Gaming / 3D / AI)
                _is_gpu_centric_ref = any(w in workload_type for w in ["gaming", "content", "creation", "render", "design", "ai_ml"])
                if _is_gpu_centric_ref and budget_ceiling >= 20_000_000 and "GPU" not in user_fixed_comps and build.get("GPU"):
                    _curr_tot_after_cl = _calculate_total_price(build)
                    _headroom = budget_ceiling - _curr_tot_after_cl
                    if _headroom >= 1_200_000:
                        _curr_gpu_p = _get_comp_price(build["GPU"])
                        _req_nv = workload_type in ("content_creation", "ai_ml") or any(
                            k in (state.get("user_query") or "").lower() for k in ["render", "blender", "3d", "ai", "cuda"]
                        )
                        _up_gpus = get_gpu_candidates_for_workload(
                            workload_type,
                            max_price=_curr_gpu_p + _headroom,
                            vram_min_gb=wp.get("constraints", {}).get("vram_min_gb", 8),
                            strategy="performance",
                            require_nvidia=_req_nv,
                            limit=5,
                        )
                        for _ug in _up_gpus:
                            if (_ug.get("price_vnd") or 0) > _curr_gpu_p and (_curr_tot_after_cl - _curr_gpu_p + (_ug.get("price_vnd") or 0)) <= budget_ceiling:
                                build["GPU"] = _ug["name"]
                                break

            # 4c. Khắc phục lỗi chọn SSD SATA III cũ ([SATA SSD OVERPRICED]) -> đổi sang NVMe PCIe thực thụ
            elif "[SATA SSD OVERPRICED]" in issue and "Storage" not in user_fixed_comps:
                _min_gb_ref = 1000 if budget_ceiling >= 20_000_000 else 500
                _all_st_ref = get_components_by_category("Storage", max_price=None, sort_by="price_asc", limit=50)
                _sata_bad = ("sata", "2.5\"", "2.5 inch", "860 evo", "870 evo", "bx500", "a400", "su650")
                _ext_bad = ("usb", "portable", "my passport", "nas", "wd red", "ironwolf", "enterprise")
                def _cap_gb_ref(s: dict) -> int:
                    cap = s.get("capacity_gb")
                    if cap and int(cap) > 0:
                        return int(cap)
                    nl = (s.get("name") or "").lower()
                    mt = re.search(r"(\d+)\s*tb\b", nl)
                    if mt:
                        return int(mt.group(1)) * 1000
                    mg = re.search(r"(\d+)\s*g(?:b)?\b", nl)
                    return int(mg.group(1)) if mg else 0

                _nvme_opts = [
                    s for s in _all_st_ref
                    if not s.get("is_external")
                    and _cap_gb_ref(s) >= _min_gb_ref
                    and not any(eb in (s.get("name") or "").lower() for eb in _ext_bad)
                    and (
                        "nvme" in (s.get("name") or "").lower()
                        or "pcie" in (s.get("name") or "").lower()
                        or "nvme" in (s.get("interface") or "").lower()
                        or ("m.2" in (s.get("name") or "").lower() and not any(sb in (s.get("name") or "").lower() for sb in _sata_bad))
                    )
                ]
                if _nvme_opts:
                    build["Storage"] = _nvme_opts[0]["name"]

            # 4d. Khắc phục lỗi VRM Throttling & Lệch pha CPU vs GPU ([VRM THROTTLING] / [CPU_GPU_SKEW])
            elif ("[VRM THROTTLING]" in issue or "[CPU_GPU_SKEW]" in issue) and "CPU" not in user_fixed_comps:
                # 1. Cân bằng lại CPU về phân khúc hợp lý (<= 26% ngân sách, tối đa ~8.5M ở tầm 30-38M) tránh ngốn tiền của GPU và quá tải VRM
                _target_cpu_cap = min(int(budget_ceiling * 0.26), 8_500_000) if budget_ceiling < 42_000_000 else int(budget_ceiling * 0.30)
                _bal_cpus = get_cpu_candidates_for_workload(
                    workload_type,
                    max_price=_target_cpu_cap,
                    strategy="balanced",
                    min_cores=6,
                    limit=5,
                )
                if _bal_cpus:
                    build["CPU"] = _bal_cpus[0]["name"]
                    # Đảm bảo Mainboard tương thích với CPU mới và có giá hợp lý (<= 16% ngân sách)
                    _compat_mbs = get_compatible_mainboards(
                        build["CPU"],
                        max_price=min(4_500_000, int(budget_ceiling * 0.16)),
                        sort_by="value",
                        limit=5,
                    )
                    if _compat_mbs:
                        _is_hot_mb_cpu = is_high_tdp_cpu(build.get("CPU") or "")
                        _safe_mbs = [m for m in _compat_mbs if not (_is_hot_mb_cpu and is_entry_mainboard(m.get("name") or ""))]
                        build["Mainboard"] = (_safe_mbs[0] if _safe_mbs else _compat_mbs[0])["name"]
                        _compat_rs = get_compatible_rams(build["Mainboard"], max_price=None, sort_by="value", limit=8)
                        if _compat_rs:
                            _need_32 = wp.get("constraints", {}).get("ram_min_gb", 16) >= 32 or budget_ceiling >= 28_000_000
                            if _need_32:
                                _p16 = [r for r in _compat_rs if (r.get("capacity_gb") or 0) == 16]
                                build["RAM"] = f"2 x {_p16[0]['name']}" if _p16 else (_compat_rs[0]["name"] if is_ram_kit(_compat_rs[0]) else f"2 x {_compat_rs[0]['name']}")
                            else:
                                build["RAM"] = _compat_rs[0]["name"] if is_ram_kit(_compat_rs[0]) else f"2 x {_compat_rs[0]['name']}"

                # 2. Nếu CPU mới là non-K 65W thì đảm bảo dùng tản khí hợp lý (<= 890k)
                _new_cpu_l = (build.get("CPU") or "").lower()
                if not any(k in _new_cpu_l for k in ("12600k", "13600k", "14600k", "13700k", "14700k", "14900k", "7800x", "7900x", "7950x")):
                    if _get_comp_price(build.get("Cooler")) > 950_000 and "Cooler" not in user_fixed_comps:
                        _hc = get_component_by_name("Cooler Master Hyper 620S") or get_component_by_name("ID-Cooling SE-214-XT")
                        if _hc:
                            build["Cooler"] = _hc["name"]

                # 3. Dồn toàn bộ ngân sách dư sang nâng cấp GPU mạnh nhất còn hàng trong kho (giữ <= budget_ceiling)
                if "GPU" not in user_fixed_comps and build.get("GPU"):
                    _tot_now = _calculate_total_price(build)
                    _curr_gpu_p = _get_comp_price(build["GPU"])
                    _max_gpu_p = _curr_gpu_p + max(0, budget_ceiling - _tot_now)
                    _req_nv_skew = (
                        brand_prefs.get("GPU") == "nvidia"
                        or workload_type in ("content_creation", "ai_ml")
                        or any(k in (state.get("user_query") or "").lower() for k in ["render", "blender", "3d", "ai", "cuda"])
                    )
                    _top_gpus = get_gpu_candidates_for_workload(
                        workload_type,
                        max_price=_max_gpu_p,
                        vram_min_gb=wp.get("constraints", {}).get("vram_min_gb", 8),
                        strategy="performance",
                        require_nvidia=_req_nv_skew,
                        limit=5,
                    )
                    if brand_prefs.get("GPU") == "amd":
                        _top_gpus = [g for g in _top_gpus if any(k in (g.get("name") or "").lower() for k in ("radeon", "rx ", "amd"))]
                    for _tg in _top_gpus:
                        _tp = _tg.get("price_vnd") or 0
                        if _tp > _curr_gpu_p and (_tot_now - _curr_gpu_p + _tp) <= budget_ceiling:
                            build["GPU"] = _tg["name"]
                            break

            # 5. Khắc phục lỗi vượt trần ngân sách (Hard Ceiling)
            elif "[BUDGET]" in issue:
                # Giảm tiền ở các món phụ: giữ Case và Cooler ở mức cơ bản, đổi RAM nếu có lựa chọn rẻ hơn thực sự
                # a. Hạ Case xuống bản cơ bản như case_017 (Xigmatek Gaming X 890k)
                curr_case = build.get("Case")
                if curr_case and _get_comp_price(curr_case) > 900_000:
                    budget_case = get_component_by_name("Xigmatek Gaming X")
                    if budget_case:
                        build["Case"] = budget_case["name"]

                # b. Hạ Cooler xuống tản khí quốc dân tiết kiệm
                curr_cooler = build.get("Cooler")
                if curr_cooler and _get_comp_price(curr_cooler) > 500_000:
                    budget_cooler = get_component_by_name("ID-Cooling SE-214-XT")
                    if budget_cooler:
                        build["Cooler"] = budget_cooler["name"]

                # c. Đổi RAM sang tùy chọn rẻ hơn: Nếu dàn < 15M và RAM đang là '2 x ', chuyển về 1 thanh đơn lẻ
                curr_ram = build.get("RAM")
                main_name = build.get("Mainboard")
                if curr_ram and budget_ceiling < 15_000_000 and curr_ram.strip().lower().startswith(("2 x ", "2x ", "2*")):
                    single_ram = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', curr_ram).strip()
                    build["RAM"] = single_ram
                elif curr_ram and main_name:
                    avail_rams = get_compatible_rams(main_name, max_price=None, sort_by="price_asc", limit=5)
                    for r_opt in avail_rams:
                        new_ram_name = r_opt["name"] if (budget_ceiling < 15_000_000 or is_ram_kit(r_opt)) else f"2 x {r_opt['name']}"
                        if _get_comp_price(new_ram_name) < _get_comp_price(curr_ram):
                            build["RAM"] = new_ram_name
                            break

                # d. Nếu vẫn vượt trần ngân sách, hạ bo mạch chủ hoặc GPU một nấc
                cpu_name = build.get("CPU")
                if _calculate_total_price(build) > budget_ceiling and main_name and cpu_name:
                    _is_hot_bud_cpu = is_high_tdp_cpu(cpu_name)
                    cheap_ms = get_compatible_mainboards(cpu_name, max_price=None, sort_by="price_asc", limit=5)
                    cheap_ms = [m for m in (cheap_ms or []) if not (_is_hot_bud_cpu and is_entry_mainboard(m.get("name") or ""))]
                    if cheap_ms and _get_comp_price(cheap_ms[0]["name"]) < _get_comp_price(main_name):
                        build["Mainboard"] = cheap_ms[0]["name"]
                if _calculate_total_price(build) > budget_ceiling and build.get("GPU") and "GPU" not in user_fixed_comps:
                    overage = _calculate_total_price(build) - budget_ceiling
                    curr_gpu_price = _get_comp_price(build["GPU"])
                    safer_gpus = get_gpu_candidates_for_workload(
                        workload_type,
                        max_price=max(curr_gpu_price - overage, 2_000_000),
                        vram_min_gb=wp.get("constraints", {}).get("vram_min_gb", 0),
                        strategy="value",
                        require_nvidia=(workload_type == "ai_ml" or brand_prefs.get("GPU") == "nvidia"),
                        limit=1
                    )
                    if safer_gpus:
                        build["GPU"] = safer_gpus[0]["name"]

            # 6. Khắc phục xung đột kích thước Case vs Bo mạch chủ / Tản nhiệt (Form Factor & Clearance)
            elif "[FORM FACTOR]" in issue or "Xung đột kích thước" in issue or "[COOLER CLEARANCE]" in issue or "không vừa case" in issue.lower():
                atx_cases = [
                    "Vỏ máy tính Xigmatek Gaming X 3FX 3 fan LED",
                    "Vỏ máy tính Deepcool CC560 ARGB Black",
                    "Vỏ máy tính Xigmatek Endorphin Ultra W White"
                ]
                for ac_name in atx_cases:
                    ac_obj = get_component_by_name(ac_name, category="Case")
                    if ac_obj:
                        build["Case"] = ac_obj["name"]
                        break

            # 7. Khắc phục lỗi thừa ngân sách bóp nghẽn hiệu năng (Surplus Audit)
            elif "[SURPLUS AUDIT]" in issue:
                pass  # Sẽ được xử lý toàn diện qua REINVESTMENT PROTOCOL bên dưới

        # REINVESTMENT PROTOCOL (TÁI ĐẦU TƯ TIỀN DÔI DƯ VÀO DÀN MÁY):
        # Nếu cấu hình để dư > 10% ngân sách và không vi phạm trần ngân sách:
        curr_price = _calculate_total_price(build)
        remaining_budget = budget_ceiling - curr_price
        allow_reinvest = (build_key not in ("value", "upgrade")) and (remaining_budget > budget_ceiling * 0.10) and (budget_ceiling >= 20_000_000)
        if allow_reinvest:
            # 1. Nâng cấp Bo mạch chủ lên dòng có giáp tản nhôm VRM dày dặn
            m_curr = build.get("Mainboard", "")
            cpu_curr = build.get("CPU", "")
            if cpu_curr and m_curr:
                vrm_mains = [
                    "Mainboard MSI MAG B760M MORTAR WIFI DDR4",
                    "Mainboard ASUS TUF GAMING B760M-PLUS WIFI D4",
                    "Mainboard Gigabyte B760M AORUS ELITE AX DDR4",
                    "Mainboard MSI MAG B760 TOMAHAWK WIFI",
                    "Mainboard ASUS TUF GAMING B650M-PLUS WIFI"
                ]
                for vm in vrm_mains:
                    vm_obj = get_component_by_name(vm)
                    if vm_obj:
                        price_diff = _get_comp_price(vm_obj["name"]) - _get_comp_price(m_curr)
                        if 0 < price_diff <= remaining_budget:
                            build["Mainboard"] = vm_obj["name"]
                            remaining_budget -= price_diff
                            # Đồng bộ RAM
                            new_r = get_compatible_rams(build["Mainboard"], max_price=None, sort_by="value", limit=5)
                            if new_r:
                                c_r = new_r[0]
                                build["RAM"] = c_r["name"] if is_ram_kit(c_r) else f"2 x {c_r['name']}"
                            break

            # 2. Nâng cấp Bộ nguồn lên chuẩn 80 Plus Bronze/Gold công suất lớn
            psu_curr = build.get("PSU", "")
            if psu_curr and remaining_budget > 300_000:
                high_tier_psus = [
                    "Nguồn máy tính Cooler Master MWE 750W Bronze V2",
                    "Nguồn máy tính ASUS TUF Gaming 750W 80 Plus Gold",
                    "Nguồn máy tính MSI MAG A650BN 650W 80 Plus Bronze",
                    "Nguồn máy tính Corsair RM850e 850W 80 Plus Gold ATX 3.0 Fully Modular"
                ]
                for hp in high_tier_psus:
                    hp_obj = get_component_by_name(hp)
                    if hp_obj:
                        price_diff = _get_comp_price(hp_obj["name"]) - _get_comp_price(psu_curr)
                        if 0 < price_diff <= remaining_budget:
                            build["PSU"] = hp_obj["name"]
                            remaining_budget -= price_diff
                            break

            # 3. Nâng cấp GPU lên phân khúc cao hơn từ CSDL Neo4j (không nâng cấp cho emulator_multitab hoặc khi khách đã khóa cứng GPU)
            gpu_curr = build.get("GPU", "")
            if gpu_curr and "GPU" not in user_fixed_comps and remaining_budget > 1_000_000 and workload_type != "emulator_multitab":
                curr_gpu_p = _get_comp_price(gpu_curr)
                better_gpus = get_gpu_candidates_for_workload(
                    workload_type,
                    max_price=curr_gpu_p + remaining_budget,
                    vram_min_gb=wp.get("constraints", {}).get("vram_min_gb", 0),
                    strategy="performance",
                    require_nvidia=(workload_type == "ai_ml" or brand_prefs.get("GPU") == "nvidia"),
                    limit=5
                )
                for cand_g in better_gpus:
                    g_p = cand_g.get("price_vnd", 0)
                    if g_p > curr_gpu_p and (g_p - curr_gpu_p) <= remaining_budget:
                        build["GPU"] = cand_g.get("ten_san_pham") or cand_g.get("name")
                        remaining_budget -= (g_p - curr_gpu_p)
                        break

            # 4. Nâng cấp Tản nhiệt tháp đôi 6 ống đồng lớn nếu còn dư (không ghi đè nếu khách đã khóa cứng Cooler)
            cooler_curr = build.get("Cooler", "")
            if cooler_curr and "Cooler" not in user_fixed_comps and remaining_budget > 300_000:
                twin_coolers = [
                    "Tản Nhiệt Khí CPU Cooler Master Hyper 620S ARGB",
                    "Tản Nhiệt Khí CPU Deepcool AK620 Digital",
                ]
                if budget_ceiling >= 35_000_000:
                    twin_coolers.append("Tản nhiệt nước Cooler Master MasterLiquid 360 Core II ARGB")
                for tc in twin_coolers:
                    tc_obj = get_component_by_name(tc)
                    if tc_obj:
                        price_diff = _get_comp_price(tc_obj["name"]) - _get_comp_price(cooler_curr)
                        if 0 < price_diff <= remaining_budget:
                            build["Cooler"] = tc_obj["name"]
                            remaining_budget -= price_diff
                            break

        # Tự động tối ưu hóa theo Vector nhu cầu 4 chiều + Bộ tái phân bổ ngân sách cho ràng buộc tường minh (RAM 32GB, SSD 1TB...)
        owned_cats_ref = {categorize_owned_component(c) for c in (state.get("owned_components") or []) if categorize_owned_component(c)}
        fixed_cats_ref = set(user_fixed_comps.keys()) | owned_cats_ref
        opt_report: Dict[str, Any] = {"locked_cats": set(), "tradeoffs": [], "unmet_constraints": []}
        try:
            from src.services.build_optimizer import apply_objective_refinements
            apply_objective_refinements(
                build=build,
                budget_vnd=budget_ceiling,
                workload_type=workload_type,
                user_query=u_query,
                workload_profile=wp,
                fixed_cats=fixed_cats_ref,
                get_price_fn=_get_comp_price,
                get_component_fn=get_component_by_name,
                neo4j_query_fn=neo4j_db.execute_query,
                report_out=opt_report,
            )
            # Khóa các danh mục vừa nâng cấp theo yêu cầu khách để bước repair không hạ ngược lại
            fixed_cats_ref = fixed_cats_ref | set(opt_report.get("locked_cats") or set())
        except Exception as _opt_err:
            print(f"[Refiner] Objective refinement warning: {_opt_err}")
        cand["optimization_report"] = {
            "tradeoffs": list(opt_report.get("tradeoffs") or []),
            "unmet_constraints": list(opt_report.get("unmet_constraints") or []),
        }

        # Tự động đồng bộ và sửa chữa toàn bộ xung đột phần cứng (4 quan hệ Neo4j) và ngân sách (1 lượt duy nhất)
        build = validate_and_repair_build(
            build,
            budget_ceiling,
            workload_type=workload_type,
            strategy=build_key,
            fixed_categories=fixed_cats_ref,
            brand_preferences=brand_prefs,
            owned_categories=owned_cats_ref,
        )
        # Khóa cứng tuyệt đối các linh kiện khách đã chỉ định sau mọi bước repair
        re_imposed = False
        for fc_cat, fc_name in user_fixed_comps.items():
            if fc_name and fc_cat not in owned_cats_ref and build.get(fc_cat) != fc_name:
                build[fc_cat] = fc_name
                re_imposed = True
        re_check = validate_pc_build_rules(
            cpu_name=build.get("CPU"),
            main_name=build.get("Mainboard"),
            ram_name=build.get("RAM"),
            gpu_name=build.get("GPU"),
            psu_name=build.get("PSU"),
            cooler_name=build.get("Cooler"),
            case_name=build.get("Case")
        )
        # Nếu việc ghi đè CPU/Mainboard khách chỉ định tạo ra xung đột Socket/DDR (VD: CPU Intel LGA1700 vs Main AMD AM4),
        # chạy lại 1 lượt repair với tập khóa bao gồm linh kiện khách chỉ định để đồng bộ lại 100% tương thích!
        if re_imposed and not re_check.get("is_compatible"):
            build = validate_and_repair_build(
                build,
                budget_ceiling,
                workload_type=workload_type,
                strategy=build_key,
                fixed_categories=fixed_cats_ref | {k for k, v in user_fixed_comps.items() if v},
                brand_preferences=brand_prefs,
                owned_categories=owned_cats_ref,
            )
            re_check = validate_pc_build_rules(
                cpu_name=build.get("CPU"),
                main_name=build.get("Mainboard"),
                ram_name=build.get("RAM"),
                gpu_name=build.get("GPU"),
                psu_name=build.get("PSU"),
                cooler_name=build.get("Cooler"),
                case_name=build.get("Case")
            )
        cand["components"] = build
        cand["rule_check"] = re_check
        cand["total_price"] = _calculate_total_price(build)
        proposals[build_key] = cand

    # Kiểm tra xem còn lỗi critical nào không
    remaining_critical = any(
        not cand["rule_check"].get("is_compatible") or cand["total_price"] > budget_ceiling
        for cand in proposals.values()
    )

    return {
        "proposals": proposals,
        "refinement_count": refine_count,
        "is_approved_by_critic": not remaining_critical,
    }


def node_finalize_verdict(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 4: Chọn Winner bằng chấm điểm toàn diện và xuất báo cáo trung thực,
    giải thích rõ ràng phân bổ ngân sách, trade-off, và phân tích phần tiền dôi dư.
    """
    proposals = state["proposals"]
    wp = state.get("workload_profile", {})
    workload_label = wp.get("workload_label", "Cấu hình PC")
    budget_ceiling = wp.get("budget_vnd") or state.get("budget_vnd") or 25_000_000
    rationale = wp.get("rationale", "")
    primary = wp.get("primary_bottleneck_component", "GPU")
    issue_report = state.get("issue_report", {})

    # Chấm điểm tất cả các ứng viên
    scores: Dict[str, float] = {}
    for key, cand in proposals.items():
        scores[key] = _calculate_holistic_score(cand, wp, budget_ceiling)

    # Sắp xếp chọn Winner và Runner-up thuần theo điểm Holistic Score thống nhất
    sorted_candidates = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    winner_key = sorted_candidates[0][0]
    runner_key = sorted_candidates[1][0] if len(sorted_candidates) > 1 else winner_key

    winner = proposals[winner_key]
    runner = proposals[runner_key]

    # BẢO VỆ CHỐT CHẶN TIỀN ĐỊNH: BẮT BUỘC truyền dictionary qua validate_and_repair_build kèm workload_type và strategy
    w_type = wp.get("workload_type", "gaming")
    u_query = state.get("user_query", "")
    u_prefs = extract_user_build_preferences(u_query)
    owned_comps_list = state.get("owned_components") or []
    owned_cats = set(categorize_owned_component(oc) for oc in owned_comps_list if categorize_owned_component(oc))
    fixed_categories = set(u_prefs.get("fixed_components", {}).keys()) | owned_cats
    brand_prefs = u_prefs.get("brand_preferences", {})

    winner_comps = validate_and_repair_build(
        winner.get("components", {}),
        budget_ceiling,
        workload_type=w_type,
        strategy=winner_key,
        fixed_categories=fixed_categories,
        brand_preferences=brand_prefs,
        owned_categories=owned_cats
    )
    for fc_cat, fc_name in (u_prefs.get("fixed_components") or {}).items():
        if fc_name and fc_cat not in owned_cats:
            winner_comps[fc_cat] = fc_name
    runner_comps = validate_and_repair_build(
        runner.get("components", {}),
        budget_ceiling,
        workload_type=w_type,
        strategy=runner_key,
        fixed_categories=fixed_categories,
        brand_preferences=brand_prefs,
        owned_categories=owned_cats
    )

    # Chuẩn hóa RAM trong winner_comps và runner_comps trước khi tính tổng chi phí
    for comps in [winner_comps, runner_comps]:
        if comps.get("RAM"):
            raw_r = str(comps["RAM"]).strip()
            clean_ram = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', raw_r).strip()
            c_obj = get_component_by_name(clean_ram, category="RAM")
            official_name = (c_obj.get("ten_san_pham") or c_obj.get("name") or clean_ram) if c_obj else clean_ram
            has_2x = raw_r.lower().startswith(("2 x ", "2x ", "2*", "2 * "))
            if is_ram_kit(c_obj or official_name):
                comps["RAM"] = official_name
            elif has_2x:
                comps["RAM"] = f"2 x {official_name}"
            else:
                comps["RAM"] = official_name

    # CHỐT CHẶN AN TOÀN THỰC TẾ (Post-Build Disaster Guard):
    # Không bao giờ xuất cấu hình "đúng lý thuyết nhưng thảm họa thực tế" (quá nhiệt do tản yếu, nghẽn cổ chai nặng,
    # hoặc máy >= 15 triệu mà chỉ có ổ cứng cơ HDD không có SSD).
    disaster_reasons = []
    if winner_comps.get("Cooler") and winner_comps.get("CPU"):
        c_cool_check = check_cooler_cpu_compatibility(str(winner_comps["Cooler"]), str(winner_comps["CPU"]))
        if c_cool_check.get("status") == "INCOMPATIBLE_COOLING_CAPACITY":
            disaster_reasons.append(f"tản nhiệt ({winner_comps['Cooler']}) không đủ công suất làm mát cho {winner_comps['CPU']}")
    storage_low = str(winner_comps.get("Storage") or "").lower()
    if budget_ceiling >= 15_000_000 and storage_low and ("hdd" in storage_low and "ssd" not in storage_low and "nvme" not in storage_low):
        disaster_reasons.append("không đủ ngân sách cho ổ cứng SSD NVMe (bị hạ xuống ổ HDD cơ rất chậm)")
    if winner_comps.get("CPU") and winner_comps.get("GPU"):
        bn_check = check_cpu_gpu_bottleneck(str(winner_comps["CPU"]), str(winner_comps["GPU"]), workload_type=w_type)
        if str(bn_check.get("severity") or "").upper() == "CRITICAL":
            disaster_reasons.append(f"nghẽn cổ chai nặng giữa {winner_comps['CPU']} và {winner_comps['GPU']}")

    if disaster_reasons and budget_ceiling > 0:
        # Tính mức ngân sách tối thiểu THẬT đã kiểm chứng qua Graph-Verified MVB Solver (không nhân cứng * 1.35!)
        mvb_fixed = dict(u_prefs.get("fixed_components") or {})
        if not mvb_fixed and winner_comps.get("CPU"):
            mvb_fixed["CPU"] = winner_comps["CPU"]
        mvb = solve_verified_minimum_build(mvb_fixed, workload_type=w_type) if mvb_fixed else None
        mvb_min = int(mvb["min_budget_rounded"]) if (mvb and mvb.get("min_budget_rounded")) else 0
        suggested_up = mvb_min if mvb_min > budget_ceiling else (budget_ceiling + 5_000_000)
        reasons_str = "; ".join(disaster_reasons)
        refusal_msg = (
            f"Hiện tại AI Build **không tìm được cấu hình phù hợp và an toàn** trong tầm ngân sách **{budget_ceiling:,} VND** với các yêu cầu linh kiện hiện tại.\n\n"
            f"- **Lý do kỹ thuật:** Nếu cố ép đủ 8 món trong mức giá này sẽ phát sinh lỗi thực tế nghiêm trọng ({reasons_str}), khiến máy chạy kém ổn định và lãng phí tiền đầu tư.\n"
            f"- **Đề xuất đã kiểm định từ kho:** Mức ngân sách tối thiểu thực tế để lắp trọn bộ 8 linh kiện an toàn, mát và không nghẽn cổ chai là từ **{suggested_up:,} VND**. Bạn có muốn nâng lên mức này (hoặc giữ nguyên **{budget_ceiling:,} VND** để mình đổi sang linh kiện cân bằng hơn) không?"
        )
        return {"final_output": refusal_msg}

    # Sinh bảng Markdown tiền định bằng Python thuần
    deterministic_table, winner_price = render_deterministic_markdown_table(winner_comps, budget_ceiling, owned_categories=owned_cats)
    runner_price = _calculate_total_price(runner_comps, owned_categories=owned_cats)

    selected_monitor = wp.get("selected_monitor")
    total_with_mon_budget = wp.get("total_budget_with_monitor")
    if selected_monitor and selected_monitor.get("name"):
        mon_name = selected_monitor["name"]
        mon_price = int(selected_monitor.get("price_vnd") or 0)
        grand_total = winner_price + mon_price
        deterministic_table = (
            f"{deterministic_table}\n\n"
            f"**Màn hình đề xuất đi kèm (đã tính trong tổng ngân sách {int(total_with_mon_budget or grand_total):,} VND):**\n"
            f"- **{mon_name}** — **{mon_price:,} VND**\n"
            f"- **Tổng chi phí trọn bộ (Thùng PC + Màn hình):** **{grand_total:,} VND** "
            f"(Ngân sách tổng: **{int(total_with_mon_budget or grand_total):,} VND**)"
        )

    # LLM viết câu mở đầu + nhận xét + câu kết tự nhiên, đa dạng theo đúng câu hỏi của khách,
    # chèn {{BUILD_TABLE}} để Python điền bảng giá thật từ Neo4j (0% ảo giác, 100% đúng số học).
    llm_full_wrapper = None
    orig_user_q = (state.get("metadata") or {}).get("original_query") or state.get("user_query", "")
    try:
        from src.agents.nodes.conversational_rag_agent import _call_groq_fast_text
        config_lines = []
        for c_cat, c_name in winner_comps.items():
            if c_name:
                config_lines.append(f"- {c_cat}: {c_name}")
        config_text = "\n".join(config_lines)

        req_notes = []
        if u_prefs.get("fixed_components"):
            for fc_k, fc_v in u_prefs["fixed_components"].items():
                req_notes.append(f"- Linh kiện khách chỉ định: {fc_k} = {fc_v}")
        if u_prefs.get("brand_preferences"):
            for bp_k, bp_v in u_prefs["brand_preferences"].items():
                req_notes.append(f"- Hãng ưu tiên: {bp_k} = {bp_v.upper()}")
        winner_opt_rep = (winner.get("optimization_report") or {}) if isinstance(winner, dict) else {}
        for tr_note in (winner_opt_rep.get("tradeoffs") or []):
            req_notes.append(f"- ĐÃ TÁI PHÂN BỔ NGÂN SÁCH THÀNH CÔNG: {tr_note} (hãy nêu rõ sự đánh đổi này cho khách).")
        for unmet_note in (winner_opt_rep.get("unmet_constraints") or []):
            req_notes.append(
                f"- RÀNG BUỘC CHƯA ĐẠT ĐƯỢC (BẮT BUỘC BÁO TRUNG THỰC, TUYỆT ĐỐI KHÔNG NÓI 'ĐÃ CẬP NHẬT'): {unmet_note}"
            )
        req_str = "\n".join(req_notes) if req_notes else "Không có yêu cầu linh kiện/hãng cố định."

        owned_note = (
            f"Khách đã có sẵn: {', '.join(state.get('owned_components') or [])} (đã trừ 0 VND)."
            if state.get("owned_components")
            else "Khách mua MỚI trọn bộ (chưa có linh kiện nào sẵn — TUYỆT ĐỐI KHÔNG nói 'Bạn đã có một bộ/lộ trình...')."
        )
        if budget_ceiling > 0:
            diff_vnd = budget_ceiling - winner_price
            if diff_vnd >= 0:
                budget_status_note = (
                    f"Tình trạng ngân sách: Tổng giá {winner_price:,} VND nằm gọn trong ngân sách {budget_ceiling:,} VND "
                    f"(còn DƯ / TIẾT KIỆM được {diff_vnd:,} VND — TUYỆT ĐỐI KHÔNG nói là 'thiếu' {diff_vnd:,} VND!)."
                )
            else:
                budget_status_note = (
                    f"Tình trạng ngân sách: Tổng giá {winner_price:,} VND vượt nhẹ {-diff_vnd:,} VND so với ngân sách {budget_ceiling:,} VND."
                )
        else:
            budget_status_note = f"Tổng giá cấu hình: {winner_price:,} VND."

        is_mod_prev = bool((state.get("metadata") or {}).get("is_modifying_previous_build", False))
        context_mode_note = (
            "Bối cảnh: Khách vừa yêu cầu CHỈNH SỬA cấu hình trước đó -> mở đầu tự nhiên kiểu 'Mình đã cập nhật lại cấu hình theo yêu cầu của bạn...'."
            if is_mod_prev
            else "Bối cảnh: Khách yêu cầu ĐỀ XUẤT CẤU HÌNH MỚI -> mở đầu tự nhiên kiểu 'Với ngân sách ..., mình gợi ý bạn bộ cấu hình tối ưu cho nhu cầu ... dưới đây:'."
        )
        monitor_note = (
            f"Khách yêu cầu tổng ngân sách {int(total_with_mon_budget or 0):,} VND BAO GỒM CẢ MÀN HÌNH. "
            f"Hệ thống đã trích riêng màn hình '{selected_monitor['name']}' ({int(selected_monitor.get('price_vnd') or 0):,} VND) "
            f"nên ngân sách thùng PC là {budget_ceiling:,} VND (tổng PC + Màn hình = {winner_price + int(selected_monitor.get('price_vnd') or 0):,} VND). "
            f"KHÔNG nói là thiếu màn hình!"
            if selected_monitor and selected_monitor.get("name")
            else ""
        )

        sys_msg = (
            "Bạn là kỹ thuật viên tư vấn PC thân thiện, giàu kinh nghiệm của AI Build — viết tự nhiên như người thật trò chuyện, ngắn gọn, sắc sảo, không khuôn mẫu máy móc.\n"
            "BỐ CỤC PHẢN HỒI:\n"
            "1. Mở đầu 1–2 câu tự nhiên, đúng bối cảnh (đề xuất mới hay cập nhật cấu hình cũ), đi thẳng vào nhu cầu của khách. "
            "Nếu tổng giá thấp hơn ngân sách thì nói là 'nằm gọn trong ngân sách / còn dư ...đ', TUYỆT ĐỐI KHÔNG bao giờ nhầm thành 'thiếu tiền'.\n"
            "2. Dòng tiếp theo ghi chính xác token: {{BUILD_TABLE}} (hệ thống sẽ chèn bảng linh kiện thật).\n"
            "3. Bên dưới bảng, viết phần phân tích ngắn gọn (~90–140 từ, 2–3 ý tự nhiên theo đúng điểm đáng chú ý của bộ máy này):\n"
            "   - Giải thích vì sao cặp CPU + GPU này hợp với nhu cầu khách hỏi (game ở độ phân giải nào, làm đồ họa/AI/văn phòng ra sao).\n"
            "   - Xác nhận nhanh độ tương thích (Socket, DDR, nguồn đủ tải, tản nhiệt ổn) và dư địa nâng cấp sau này (thêm RAM/SSD hoặc nâng VGA).\n"
            "4. Kết bằng 1 câu hỏi mở thân thiện, ngắn gọn (hỏi khách có muốn đổi linh kiện nào, xem mô hình 3D hoặc thêm vào giỏ hàng không).\n"
            "QUY TẮC BẮT BUỘC:\n"
            "- KHÔNG dùng emoji/icon; KHÔNG tự vẽ bảng Markdown (|...|); KHÔNG tự cộng lại tiền.\n"
            "- KHÔNG dùng các câu máy móc như 'Bạn đã có một lộ trình...', 'Bạn muốn ..., đúng không?'.\n"
            "- KHÔNG bịa lời khuyên phi logic (VD: cấm nói 'thay SSD 512GB bằng ổ 2TB để tiết kiệm chi phí', cấm bịa số FPS cụ thể hoặc tự nhắc tên linh kiện không có trong bảng).\n"
            "- BẮT BUỘC gọi đúng tên CPU, GPU, Mainboard, RAM, Nguồn có trong danh sách 8 linh kiện đã chốt bên dưới.\n"
            "- KHÔNG dùng thuật ngữ hàn lâm (P_Chuan, Headroom, Transient Spikes, lợi ích cận biên, P/P)."
        )
        user_msg = (
            f"Câu hỏi gốc của khách: \"{orig_user_q}\"\n"
            f"{context_mode_note}\n"
            f"{budget_status_note}\n"
            f"{req_str}\n"
            f"{owned_note}\n"
            f"{monitor_note}\n"
            f"Cấu hình 8 linh kiện đã chốt:\n{config_text}\n\n"
            "Hãy viết câu trả lời tự nhiên, đúng ngữ cảnh, chứa {{BUILD_TABLE}} và phần nhận xét thực tế, dễ hiểu bên dưới."
        )
        resp = _call_groq_fast_text(
            sys_msg,
            user_msg,
            max_tokens=950,
            temperature=0.45,
            json_mode=False,
            timeout_seconds=10.0,
        )
        if not resp:
            from src.agents.definition import get_fast_llm
            llm = get_fast_llm()
            if llm:
                resp = llm.call([
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": user_msg},
                ])
        if resp and resp.strip():
            cleaned_lines = [
                l for l in resp.strip().split("\n")
                if not (l.strip().startswith("|") and l.strip().endswith("|"))
            ]
            cleaned_text = "\n".join(cleaned_lines).strip()
            if cleaned_text:
                llm_full_wrapper = cleaned_text
    except Exception as e:
        print(f"[node_finalize_verdict] LLM wrapper notice: {e}")

    if llm_full_wrapper:
        if "{{BUILD_TABLE}}" in llm_full_wrapper:
            final_text = llm_full_wrapper.replace("{{BUILD_TABLE}}", f"\n{deterministic_table}\n")
        else:
            # Nếu LLM quên chèn placeholder -> đặt bảng ngay sau dòng mở đầu
            parts_split = llm_full_wrapper.split("\n", 1)
            if len(parts_split) == 2:
                final_text = f"{parts_split[0].strip()}\n\n{deterministic_table}\n\n{parts_split[1].strip()}"
            else:
                final_text = f"{llm_full_wrapper}\n\n{deterministic_table}"
        output_parts = [final_text.strip(), ""]
    else:
        clean_win_psu = winner_comps.get("PSU")
        win_psu = get_component_by_name(clean_win_psu) if clean_win_psu else None
        psu_wat = (win_psu.get("wattage_w") or win_psu.get("wattage") or win_psu.get("power_w") or 650) if win_psu else 650
        cpu_lbl = winner_comps.get("CPU") or "CPU đã chọn"
        gpu_lbl = winner_comps.get("GPU") or "đồ họa tích hợp"
        ram_lbl = winner_comps.get("RAM") or "RAM tiêu chuẩn"
        mb_lbl = winner_comps.get("Mainboard") or "Mainboard tương thích"
        output_parts = [
            f"Mình đã lên sẵn cấu hình phù hợp trong tầm **{winner_price:,} VND**:\n",
            deterministic_table,
            "",
            "**Nhận xét cấu hình:**",
            f"- **Hiệu năng & Cân bằng:** Sự kết hợp giữa **{cpu_lbl}** và **{gpu_lbl}** đi kèm **{ram_lbl}** đảm bảo xử lý mượt các tác vụ nặng, hạn chế tối đa nghẽn cổ chai.",
            f"- **Tương thích & Nguồn điện:** Toàn bộ linh kiện trên nền tảng **{mb_lbl}** đã được kiểm tra tương thích 100%, đi kèm nguồn **{psu_wat}W** đủ dư tải để hệ thống vận hành êm và bền bỉ.",
            f"- **Nâng cấp & Điều chỉnh:** Bạn vẫn còn dư địa nâng cấp thêm RAM/ổ cứng về sau; nếu muốn tối ưu giá thấp hơn hoặc đổi sang hãng linh kiện khác, cứ nhắn mình để tinh chỉnh ngay nhé.",
            "",
            "Bạn có muốn mình điều chỉnh thêm linh kiện nào hay thêm cấu hình này vào giỏ hàng giúp bạn không?",
            "",
        ]

    # Lưu vết cấu hình chuẩn 8 món vào agent_memory để email quote và các lượt chat kế tiếp đọc được ngay lập tức
    try:
        from src.agents.memory import agent_memory
        active_session = state.get("session_id", "default_user")
        structured_comps = []
        cat_order = ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"]
        for cat in cat_order:
            comp_name = winner_comps.get(cat)
            if comp_name:
                p = get_component_price(comp_name, category=cat)
                structured_comps.append({
                    "name": comp_name,
                    "category": cat,
                    "price_vnd": p
                })
        agent_memory.update_build_context(active_session, {
            "components": structured_comps,
            "raw_components": winner_comps,
            "total_price": winner_price,
            "budget_vnd": budget_ceiling,
            "owned_components": list(owned_comps_list),
            "owned_categories": sorted(owned_cats),
            "workload_label": workload_label,
            "technical_notes": (llm_full_wrapper or "").replace("{{BUILD_TABLE}}", "").strip() or f"Cấu hình tối ưu cho {workload_label}, tương thích 100%."
        })
    except Exception as mem_err:
        print(f"[node_finalize_verdict] Warning: Failed to update build context: {mem_err}")

    final_text = "\n".join(output_parts)
    final_text = _reconcile_markdown_prices(final_text, budget_vnd=budget_ceiling)
    return {"final_output": final_text}
