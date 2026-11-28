import json
from typing import Optional, Any
from crewai.tools import tool

from src.database.cypher_queries import (
    validate_pc_build_rules,
    check_mainboard_case_compatibility,
    check_cooler_case_compatibility,
    check_cooler_cpu_compatibility,
    check_psu_gpu_compatibility,
    check_physical_hardware_synergy,
    check_cpu_mainboard_compatibility,
    check_mainboard_ram_compatibility,
    get_components_by_category,
    get_critique_data,
    get_component_by_name,
    get_gpu_candidates_for_workload,
    get_cpu_candidates_for_workload,
    check_cpu_gpu_bottleneck,
    search_components_by_review_vector,
)


def _trim_component_payload(item: Any) -> Any:
    """
    Token Trimming Helper:
    - Giới hạn payload chỉ giữ lại các trường kỹ thuật cốt lõi (id, ten_san_pham, price_vnd,
      socket, loai_ram_ho_tro, tdp_w, vram_gb, cong_suat_danh_dinh_w, form_factor...).
    - Cắt ngắn các chuỗi đánh giá quá dài (review_summary, pros, cons) tối đa 100 ký tự đầu tiên
      để triệt tiêu việc phình to Context làm tràn hạn mức 250k TPM của Gemini Free Tier.
    """
    if isinstance(item, list):
        return [_trim_component_payload(x) for x in item]
    if not isinstance(item, dict):
        return item

    trimmed = {}
    core_fields = [
        "id", "name", "ten_san_pham", "model", "price_vnd", "category",
        "socket", "loai_ram_ho_tro", "ram_type", "tdp_w", "base_tdp", "max_tdp",
        "vram_gb", "cong_suat_danh_dinh_w", "wattage_w", "form_factor",
        "max_cpu_cooler_height_mm", "cooling_capacity_w", "height_mm", "efficiency_rating",
        "score", "expert_score", "p_p_ratio"
    ]
    for k in core_fields:
        if k in item and item[k] is not None:
            trimmed[k] = item[k]

    text_fields = ["review_summary", "pros", "cons", "technical_cons", "thermals", "pairing_advice", "description"]
    for tf in text_fields:
        if tf in item and item[tf]:
            val = str(item[tf]).strip()
            trimmed[tf] = (val[:100] + "...") if len(val) > 100 else val

    if not trimmed:
        for k, v in item.items():
            if isinstance(v, str) and len(v) > 100:
                trimmed[k] = v[:100] + "..."
            else:
                trimmed[k] = v

    return trimmed


@tool
def validate_pc_compatibility_tool(
    cpu_name: Optional[str] = None,
    main_name: Optional[str] = None,
    ram_name: Optional[str] = None,
    gpu_name: Optional[str] = None,
    psu_name: Optional[str] = None,
    cooler_name: Optional[str] = None,
    case_name: Optional[str] = None
) -> str:
    """
    Xác minh tính tương thích phần cứng 100% bằng Rule-based từ đồ thị Neo4j.
    Kiểm tra: Socket CPU và Mainboard, Chuẩn RAM DDR4/DDR5, Công suất nguồn PSU đối với TDP hệ thống, chân cắm Tản nhiệt, và kích thước Case.
    Dùng công cụ này để kiểm định tính hợp lệ của bất kỳ cấu hình PC nào trước khi tư vấn hoặc phản biện.
    """
    result = validate_pc_build_rules(
        cpu_name=cpu_name,
        main_name=main_name,
        ram_name=ram_name,
        gpu_name=gpu_name,
        psu_name=psu_name,
        cooler_name=cooler_name,
        case_name=case_name
    )
    return json.dumps(result, ensure_ascii=False, indent=2)


@tool
def check_hardware_compatibility_query_tool(
    component_a: str,
    component_b: str,
    check_type: str = "mainboard_case"
) -> str:
    """
    Neo4j Cypher Auditor & Self-Correction Engine:
    Kiểm tra tương thích trực tiếp 2 linh kiện qua truy vấn Cypher phòng thủ và các mối quan hệ đồ thị:
    check_type:
    - 'mainboard_case': Mainboard vs Case (Form Factor & quan hệ SUPPORTS_MAINBOARD)
    - 'cooler_case': Cooler vs Case (Chiều cao tản nhiệt & quan hệ FITS_COOLER_HEIGHT)
    - 'cooler_cpu': Cooler vs CPU (Khả năng giải nhiệt TDP & quan hệ CAN_COOL_CPU)
    - 'psu_gpu': PSU vs GPU (Công suất nguồn khuyến nghị & quan hệ SUFFICIENT_FOR)
    - 'cpu_mainboard': CPU vs Mainboard (Socket)
    - 'mainboard_ram': Mainboard vs RAM (Chuẩn DDR4/DDR5)
    """
    if check_type == "mainboard_case":
        res = check_mainboard_case_compatibility(component_a, component_b)
    elif check_type == "cooler_case":
        res = check_cooler_case_compatibility(component_a, component_b)
    elif check_type == "cooler_cpu":
        res = check_cooler_cpu_compatibility(component_a, component_b)
    elif check_type == "psu_gpu":
        res = check_psu_gpu_compatibility(component_a, component_b)
    elif check_type == "cpu_mainboard":
        res = check_cpu_mainboard_compatibility(component_a, component_b)
    elif check_type == "mainboard_ram":
        res = check_mainboard_ram_compatibility(component_a, component_b)
    else:
        res = {"status": "ERROR", "reason": f"Không hỗ trợ check_type: {check_type}"}
    return json.dumps(res, ensure_ascii=False, indent=2)


@tool
def check_physical_hardware_synergy_tool(
    case_name: str,
    mb_name: str,
    cooler_name: str,
    cpu_name: str,
    psu_name: Optional[str] = None,
    gpu_name: Optional[str] = None
) -> str:
    """
    Kiểm tra tính tương thích vật lý / nhiệt / điện toàn diện của bộ PC bằng đồ thị Neo4j O(1) Traversal:
    - Case SUPPORTS_MAINBOARD Bo mạch chủ
    - Case FITS_COOLER_HEIGHT Tản nhiệt
    - Cooler CAN_COOL_CPU Vi xử lý
    - PSU SUFFICIENT_FOR Card màn hình
    """
    res = check_physical_hardware_synergy(
        case_name=case_name,
        mb_name=mb_name,
        cooler_name=cooler_name,
        cpu_name=cpu_name,
        psu_name=psu_name,
        gpu_name=gpu_name,
    )
    return json.dumps(res, ensure_ascii=False, indent=2)


@tool
def search_hardware_candidates_tool(
    category: str,
    max_price: Optional[int] = None,
    sort_by: str = "performance",
    limit: int = 5
) -> str:
    """
    Tìm kiếm danh sách linh kiện trong cơ sở dữ liệu Neo4j theo danh mục, ngân sách tối đa và chiến lược sắp xếp.
    - category: 'CPU', 'GPU', 'Mainboard', 'RAM', 'PSU', 'Cooler', 'Case', 'Storage'
    - max_price: Số tiền tối đa (VND), ví dụ 15000000. Để trống nếu không giới hạn.
    - sort_by: 'performance' (hiệu năng cao nhất), 'value' (chỉ số P/P tốt nhất), 'expert_score' (điểm chuyên gia cao nhất), 'price_asc' (giá rẻ nhất).
    - limit: Số lượng linh kiện tối đa cần lấy (mặc định 5, tối đa 5 để tiết kiệm token).
    """
    safe_limit = min(limit or 5, 5)
    components = get_components_by_category(
        category=category,
        max_price=max_price,
        sort_by=sort_by,
        limit=safe_limit
    )
    trimmed = _trim_component_payload(components)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)


@tool
def get_hardware_critique_tool(component_names_str: str) -> str:
    """
    Trích xuất dữ liệu chuyên sâu phục vụ PHẢN BIỆN (Debate) và TINH CHỈNH (Refine) từ Knowledge Graph Neo4j.
    Trả về: Điểm số chuyên gia (expert_score), Nhược điểm kỹ thuật (technical_cons), Vấn đề nhiệt độ và điện năng (thermals), Ưu điểm (pros), và Lời khuyên phối ghép (pairing_advice).
    - component_names_str: Chuỗi tên các linh kiện phân cách bằng dấu phẩy, ví dụ 'RX 7800 XT, B650M, Corsair 750W'.
    """
    names = [n.strip() for n in component_names_str.split(",") if n.strip()]
    critique_info = get_critique_data(names)
    trimmed = _trim_component_payload(critique_info)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)


@tool
def get_product_detail_tool(product_name: str) -> str:
    """
    Tra cứu chi tiết toàn bộ thông số kỹ thuật và đánh giá của một sản phẩm bất kỳ trong Neo4j.
    - product_name: Tên sản phẩm cần tra cứu (ví dụ: 'RTX 4060', 'Ryzen 5 7500F').
    """
    product = get_component_by_name(product_name)
    if not product:
        return json.dumps({"status": "not_found", "message": f"Không tìm thấy sản phẩm có tên: {product_name}"}, ensure_ascii=False)
    trimmed = _trim_component_payload(product)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)


@tool
def search_gpu_for_workload_tool(
    workload_type: str,
    max_price_vnd: int,
    vram_min_gb: int = 0,
    strategy: str = "balanced",
    limit: int = 3
) -> str:
    """
    Tìm GPU phù hợp cho workload cụ thể, kết hợp lọc VRAM tối thiểu và sắp xếp thông minh.
    - workload_type: 'gaming_4k', 'gaming_2k', 'gaming_1080p', 'ai_ml', 'content_creation', 'office_productivity'
    - max_price_vnd: Ngân sách tối đa cho GPU (VND)
    - vram_min_gb: VRAM tối thiểu (GB). Gaming 2K: 8, Gaming 4K: 12, AI/ML: 8.
    - strategy: 'value' (tối ưu P/P), 'balanced' (cân bằng), 'performance' (hiệu năng cao nhất)
    - limit: Số lượng ứng viên trả về (mặc định 3, tối đa 5).
    """
    safe_limit = min(limit or 3, 5)
    results = get_gpu_candidates_for_workload(
        workload_type=workload_type,
        max_price=max_price_vnd,
        vram_min_gb=vram_min_gb,
        strategy=strategy,
        limit=safe_limit
    )
    if not results:
        return json.dumps({
            "status": "not_found",
            "message": (
                f"Không tìm thấy GPU phù hợp cho workload '{workload_type}' "
                f"trong ngân sách {max_price_vnd:,} VND với VRAM ≥ {vram_min_gb}GB."
            )
        }, ensure_ascii=False)
    trimmed = _trim_component_payload(results)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)


@tool
def search_cpu_for_workload_tool(
    workload_type: str,
    max_price_vnd: int,
    socket_required: Optional[str] = None,
    strategy: str = "balanced",
    require_igpu: bool = False,
    limit: int = 3
) -> str:
    """
    Tìm CPU phù hợp cho workload cụ thể với thứ tự ưu tiên đúng đắn.
    - workload_type: 'gaming_4k', 'gaming_2k', 'gaming_1080p', 'ai_ml', 'content_creation', 'office_productivity'
    - max_price_vnd: Ngân sách tối đa cho CPU (VND)
    - socket_required: Socket bắt buộc nếu đã chọn Mainboard trước (ví dụ: 'AM5', 'LGA1700'). Để trống nếu chưa biết.
    - strategy: 'value' (tối ưu P/P), 'balanced' (cân bằng), 'performance' (hiệu năng cao)
    - require_igpu: Bắt buộc CPU có card onboard iGPU (khi không dùng card đồ họa rời).
    - limit: Số lượng ứng viên (mặc định 3, tối đa 5).
    """
    safe_limit = min(limit or 3, 5)
    results = get_cpu_candidates_for_workload(
        workload_type=workload_type,
        max_price=max_price_vnd,
        socket_required=socket_required,
        strategy=strategy,
        require_igpu=require_igpu,
        limit=safe_limit
    )
    if not results:
        return json.dumps({
            "status": "not_found",
            "message": f"Không tìm thấy CPU phù hợp cho workload '{workload_type}' trong ngân sách {max_price_vnd:,} VND."
        }, ensure_ascii=False)
    trimmed = _trim_component_payload(results)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)


@tool
def check_bottleneck_tool(
    cpu_name: str,
    gpu_name: str,
    workload_type: str
) -> str:
    """
    Kiểm tra CPU-GPU bottleneck cho workload cụ thể dựa trên dữ liệu thực từ Neo4j.
    - cpu_name: Tên CPU (ví dụ: 'Ryzen 5 7600X')
    - gpu_name: Tên GPU (ví dụ: 'RTX 4070')
    - workload_type: 'gaming_4k', 'gaming_2k', 'gaming_1080p', 'ai_ml', 'content_creation', 'office_productivity'

    Trả về: mức độ bottleneck (none/mild/significant), linh kiện gây nghẽn, giải thích chi tiết.
    Chỉ báo is_critical=True nếu bottleneck ở mức 'significant' — không báo động với 'mild'.
    """
    result = check_cpu_gpu_bottleneck(
        cpu_name=cpu_name,
        gpu_name=gpu_name,
        workload_type=workload_type
    )
    return json.dumps(result, ensure_ascii=False, indent=2)


@tool
def search_hardware_by_review_vector_tool(
    query_text: str,
    category: Optional[str] = None,
    max_price_vnd: Optional[int] = None,
    limit: int = 3
) -> str:
    """
    Tìm kiếm linh kiện phần cứng theo ngữ nghĩa dựa trên 8 Neo4j Vector Index (đánh giá chuyên gia, ưu nhược điểm, độ ồn, nhiệt độ).
    - query_text: Nhu cầu hoặc đặc tính kỹ thuật cần tìm (ví dụ: 'tản nhiệt êm ái cho cpu 13400F', 'nguồn bền chuẩn gold 750w', 'vỏ case thoáng khí')
    - category: 'Cooler', 'Case', 'GPU', 'CPU', 'Mainboard', 'RAM', 'Storage', 'PSU' (hoặc để trống để tự suy luận)
    - max_price_vnd: Mức giá tối đa cho phép (VND). Để trống nếu không giới hạn.
    - limit: Số lượng sản phẩm phù hợp nhất cần lấy (mặc định 3, tối đa 5).
    """
    safe_limit = min(limit or 3, 5)
    results = search_components_by_review_vector(
        query_text=query_text,
        category=category,
        max_price=max_price_vnd,
        top_k=safe_limit
    )
    if not results:
        return json.dumps({
            "status": "not_found",
            "message": f"Không tìm thấy linh kiện phù hợp với yêu cầu: '{query_text}'"
        }, ensure_ascii=False)
    trimmed = _trim_component_payload(results)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)

