# GraphRAG Multi-Agent PC Advisor System
> **Hệ thống tư vấn cấu hình & Hỗ trợ kỹ thuật PC thông minh theo mô hình Hybrid Multi-Agent: LangGraph (Master Orchestrator & Fast Lane) kết hợp CrewAI (Deep Reasoning Specialist Council) và Knowledge Graph Neo4j.**

---

## 📌 1. Giới thiệu Tổng quan & Nguyên tắc Tư vấn (PC Advisor Philosophy)

Hệ thống được thiết kế theo chuẩn mực **Chuyên viên tư vấn cấu hình máy tính (PC Advisor) chuyên nghiệp, trung thực và tối ưu chi phí**, kết hợp tối ưu giữa **tốc độ phản hồi tức thì (< 1 giây)** của các truy vấn có cấu trúc và **khả năng suy luận đa chiều chuyên sâu** của hội đồng chuyên gia AI.

### 1.1. Nguyên tắc Quản trị Ý định & Phạm vi (Intent & Domain Scope)
- ❌ **Tuyệt đối KHÔNG tự suy diễn ngoài phạm vi (Out-of-Scope Guardrail):** Khi người dùng hỏi các chủ đề không liên quan đến máy tính và thiết bị công nghệ (du lịch, thời trang, ẩm thực, xe cộ, đời sống...):
  - Tuyệt đối không tự suy diễn hoặc bẻ lái câu hỏi sang sản phẩm phần cứng (ví dụ: không tư vấn ổ cứng SSD khi người dùng chỉ nói *"tôi muốn đi du lịch"*).
  - Từ chối lịch sự và định hướng rõ phạm vi chuyên môn: *"Tôi là trợ lý ảo chuyên tư vấn cấu hình và phần cứng PC. Tôi không thể hỗ trợ các thông tin ngoài lĩnh vực máy tính/công nghệ. Nếu bạn cần xây dựng cấu hình máy tính hoặc kiểm tra linh kiện, hãy chia sẻ nhu cầu nhé!"*
- 🎯 **Chủ động hỏi làm rõ khi dữ liệu mơ hồ (Clarification First):** Khi câu hỏi quá ngắn hoặc thiếu thông tin cốt lõi (ví dụ: *"tư vấn máy tính"*, *"build pc"*):
  - Luôn hỏi làm rõ các tiêu chí sau trước khi lên cấu hình cụ thể:
    1. *Mức ngân sách dự kiến (hoặc khoảng ngân sách tối đa)?*
    2. *Mục đích sử dụng chính (Văn phòng, Gaming 1080p/2K/4K, Đồ họa 2D/3D, Dựng video, Giả lập hay AI)?*
    3. *Ngân sách trên đã bao gồm màn hình và thiết bị ngoại vi (bàn phím, chuột, tai nghe) hay chỉ riêng case máy tính?*

### 1.2. Logic Phần cứng & Quy tắc Số lượng Bắt buộc (Hardware Rules)
- 🔌 **Bo mạch chủ (Mainboard):** Mỗi dàn PC tiêu chuẩn chỉ dùng **ĐÚNG 1 bo mạch chủ**. Tuyệt đối không nhân bản số lượng (như lỗi `2 x Mainboard`).
- 🧠 **Vi xử lý (CPU):** Mỗi dàn PC tiêu chuẩn chỉ dùng **ĐÚNG 1 vi xử lý**.
- 🖲️ **Bộ nhớ RAM & Kênh bộ nhớ (Channel):**
  - **PC Gaming hoặc Đồ họa:** BẮT BUỘC dùng **Dual-Channel** (2 hoặc 4 thanh, ví dụ $2 \times 8\text{GB}$, $2 \times 16\text{GB}$) để tối ưu băng thông và chống tụt FPS 1% Low. Tuyệt đối không chọn 1 thanh đơn lẻ (Single-Channel).
  - **PC Văn phòng ngân sách hẹp (< 8 triệu):** Có thể chấp nhận 1 thanh 8GB hoặc 16GB để tiết kiệm chi phí.
  - **Chuẩn RAM khớp Mainboard:** Mainboard DDR4 chỉ nhận RAM DDR4; Mainboard DDR5 chỉ nhận RAM DDR5. Lệch rãnh khóa vật lý (notch) bị gắn cờ 🔴 CRITICAL.
- ⚡ **Bộ nguồn (PSU) & Cân đối công suất:**
  - Công thức chuẩn: $\mathbf{P_{PSU} \ge (TDP_{CPU} + TDP_{GPU} + 100\text{W}) \times 1.25}$ (đảm bảo Headroom $\ge 20\%$).
  - Đảm bảo cân đối P/P: Không dùng nguồn công suất quá lớn (750W–850W Gold) cho dàn máy tiêu thụ điện thấp dưới 300W (như i3/i5 non-K + RTX 3050/4060).
- 💾 **Ổ cứng lưu trữ (Storage):**
  - Dùng **SSD M.2 NVMe người dùng phổ thông** (Kingston NV2, Lexar NM790/NM800, Samsung, WD Blue SN580) để cài hệ điều hành và phần mềm.
  - Tuyệt đối không chọn nhầm dòng **SSD chuyên dụng cho thiết bị mạng NAS/Server** (WD Red SN700, Seagate IronWolf) cho cấu hình người dùng cá nhân phổ thông.

### 1.3. Phân loại 2 Luồng Xử lý Hệ thống
1. **Fast Lane (LangGraph Direct Execution):** Xử lý tức thì (< 1 giây) các tác vụ tra cứu, kiểm tra quy tắc cứng và hỗ trợ người dùng:
   - **Out-of-Scope Guardrail:** Từ chối lịch sự các chủ đề ngoài ngành máy tính.
   - **Clarification Advisory:** Khảo sát 3 câu hỏi cốt lõi khi yêu cầu quá vắn tắt.
   - **Chào hỏi & Giới thiệu năng lực:** Tiếp đón người dùng, định hướng câu hỏi tự nhiên.
   - **Chẩn đoán sự cố & Bắt bệnh phần cứng/phần mềm:** Đọc hiện tượng (màn hình đen, sập nguồn, boot loop, đèn Debug LED, màn hình xanh BSOD) và đưa ra các bước cô lập sự cố từng bước.
   - **Kiểm tra tương thích cơ bản (Hardware Rules):** Kiểm tra ràng buộc vật lý (Socket, chuẩn RAM DDR4/DDR5, nguồn PSU, kích thước Case/Cooler) qua Knowledge Graph Neo4j.
   - **Tra cứu chính sách cửa hàng & FAQ:** Giờ mở cửa, bảo hành 1 đổi 1 30 ngày, đổi trả 7 ngày, hỗ trợ trả góp 0%.
   - **Tra cứu thông số & Giá linh kiện lẻ:** Lấy thông số, đơn giá niêm yết, ưu/nhược điểm từ Neo4j.
   - **So sánh 2 linh kiện đối đầu trực diện:** Bảng so sánh thông số, điện năng tiêu thụ, P/P.
   - **Tư vấn nâng cấp linh kiện lẻ:** Gợi ý nâng cấp riêng VGA, CPU, RAM hoặc SSD theo ngân sách.
   - **Quyết định chốt 1 sản phẩm (Single Pick Decision):** Đưa ra phán quyết dứt khoát 1 lựa chọn hợp lý nhất kèm lý do kỹ thuật.
   - **Hỏi đáp tự nhiên (General Q&A):** Giải đáp thắc mắc công nghệ liên kết ngữ cảnh lịch sử hội thoại.
2. **Deep Lane (CrewAI Specialist Council & LangGraph Recommendation Pipeline):** Xử lý tác vụ nặng khi người dùng yêu cầu **tư vấn build trọn bộ dàn PC hoàn chỉnh (đầy đủ 8 linh kiện)**:
   - Hội đồng 4 Agent chuyên trách tranh biện (Debate & Refine), cân đối nghẽn cổ chai (CPU-GPU Bottleneck), chống sốc điện transient spikes, kiểm toán phase điện VRM bo mạch chủ và tối ưu hóa chi phí theo nguyên tắc Lợi ích cận biên (Marginal Benefit).
   - Đặc trị chuyên sâu 3 trường hợp chuyên biệt: Giả lập Android nhiều tab, Máy chạy AI/Deep Learning, Máy Thiết kế Đồ họa 2D/3D & Video Editing.

---

## 🏗️ 2. Kiến trúc Điều phối Hybrid Multi-Agent

Hệ thống áp dụng mô hình kiến trúc **Hierarchical Multi-Agent**: **LangGraph** giữ vai trò làm *Tổng đạo diễn (Master Orchestrator)* kiêm bộ định tuyến phân loại (*Triage Router*), còn **CrewAI** đóng vai trò là *Hội đồng chuyên gia phân tích sâu (Deep Reasoning Specialist Council)*.

### 2.1. Sơ đồ Luồng Hoạt động Tổng thể

```mermaid
flowchart TD
    UserQuery(["Khách hàng gửi yêu cầu"]) --> Entrypoint["FastAPI Endpoint (/api/v1/chat)"]
    Entrypoint --> Router["LangGraph Master Orchestrator (node_triage_router)"]
    
    subgraph Guardrails ["🛡️ Tầng Kiểm Soát An Toàn & Định Tuyến Ý Định"]
        Router -->|"out_of_scope"| NodeOutOfScope["Từ chối lịch sự chủ đề ngoài ngành (Du lịch, Thời trang...)"]
        Router -->|"clarification"| NodeClarify["Khảo sát 3 câu hỏi làm rõ (Ngân sách, Nhu cầu, Màn hình)"]
    end

    subgraph Fast_Lane ["⚡ Luồng 1: Fast Lane — LangGraph Direct Execution (Tức thì < 1s)"]
        Router -->|"greeting"| NodeGreet["node_greeting_handler"]
        Router -->|"troubleshoot"| NodeDiag["node_troubleshoot_handler (BSOD, Debug LED, Không lên hình)"]
        Router -->|"basic_compatibility"| NodeCompat["node_basic_compatibility_handler (Socket, DDR, Nguồn)"]
        Router -->|"store_policy"| NodePolicy["node_store_policy_handler (Bảo hành 1 đổi 1, Trả góp 0%)"]
        Router -->|"component_inquiry"| NodeInquiry["node_component_inquiry_handler (Giá lẻ, Thông số)"]
        Router -->|"component_comparison"| NodeCompare["node_component_comparison_handler (So sánh 2 món / Single Pick)"]
        Router -->|"upgrade_consultation"| NodeUpgrade["node_upgrade_consultation_handler (Nâng cấp VGA, CPU, RAM)"]
        Router -->|"general_qa"| NodeQA["node_general_qa_handler (Hỏi đáp ngữ cảnh)"]
    end
    
    subgraph Deep_Lane ["🧠 Luồng 2: Deep Lane — CrewAI Specialist Council (Build Trọn Bộ 8 Món)"]
        Router -->|"deep_consultation"| NodeCrewHandler["node_crewai_deep_consultation_handler"]
        
        subgraph Workload_Analysis ["Phân tích Tác vụ & Ngưỡng Sàn Đủ Dùng (WorkloadAnalyzer)"]
            NodeCrewHandler --> WorkloadProfile["WorkloadProfile Matrix\n(Gaming, Giả lập Android, AI/ML, 3D Render, Office)"]
        end

        subgraph CrewAI_Council ["Hội đồng 4 Agent Tranh Biện (Debate & Refine)"]
            WorkloadProfile --> ProposerA["Agent 1: Proposer A (Raw Performance Tối đa)"]
            WorkloadProfile --> ProposerB["Agent 2: Proposer B (Tối ưu P/P & Adequacy Floor)"]
            ProposerA & ProposerB --> Critic["Agent 3: System Critic (Kiểm toán VRM, Thermal, Bottleneck, Kênh RAM, PSU)"]
            Critic --> Refiner["Agent 4: Workload Refiner (Auto-Remediation, Đổi linh kiện & Phán quyết 8 món)"]
        end
        
        Refiner --> ReconcilePrice["_reconcile_markdown_prices (Khớp chính xác 100% số học Neo4j)"]
        ReconcilePrice --> CrewReport["Báo cáo phân tích chuyên sâu & Bảng cấu hình hoàn thiện"]
        
        NodeCrewHandler -.->|"Fallback khi CrewAI lỗi"| InternalFallback["LangGraph Standalone Recommendation Pipeline"]
    end
    
    NodeOutOfScope --> Finalizer["LangGraph Finalizer (node_hybrid_finalize)"]
    NodeClarify --> Finalizer
    NodeGreet --> Finalizer
    NodeDiag --> Finalizer
    NodeCompat --> Finalizer
    NodePolicy --> Finalizer
    NodeInquiry --> Finalizer
    NodeCompare --> Finalizer
    NodeUpgrade --> Finalizer
    NodeQA --> Finalizer
    CrewReport --> Finalizer
    InternalFallback --> Finalizer
    
    Finalizer --> Output(["Phản hồi Markdown/HTML chuẩn gửi Web Client"])
```

---

## 📂 3. Bản đồ Cấu trúc Thư mục & Tác dụng Chi tiết Từng File

Dự án được tổ chức theo cấu trúc module hóa phân tầng rõ rệt:

```text
graph_RAG_multi_agent/
│
├── src/                                  # Mã nguồn chính của dự án
│   ├── agents/                           # Tầng điều phối Multi-Agent & StateGraph
│   │   ├── __init__.py                   # Khởi tạo package agents
│   │   ├── langgraph_workflow.py         # [Master Orchestrator] Khởi tạo StateGraph, Compile pipeline độc lập & Hybrid
│   │   ├── definition.py                 # [Agent Personas] Định nghĩa 4 Agent, prompt, instructions và luật kiểm toán
│   │   ├── crew.py                       # [CrewAI Pipeline] Điều hành quy trình 4 Task (Propose A/B -> Critique -> Refine)
│   │   ├── memory.py                     # [Session Memory] Quản lý bộ nhớ hội thoại đa lượt và giải quyết đại từ ngữ cảnh
│   │   │
│   │   └── nodes/                        # Các Node chuyên biệt của LangGraph (Đã module hóa sạch sẽ)
│   │       ├── __init__.py               # Export các node, helpers, state và routers
│   │       ├── state.py                  # Định nghĩa PCBuildState TypedDict chia sẻ xuyên suốt đồ thị
│   │       ├── helpers.py                # Hàm phụ trợ tính toán số học giá tiền (2x RAM) và chấm điểm Holistic
│   │       ├── deep_lane_nodes.py        # Các node luồng tư vấn cấu hình sâu (Workload, Proposals, Critic, Refine)
│   │       ├── fast_lane_nodes.py        # 9 Handler xử lý nhanh các tác vụ Fast Lane
│   │       └── router.py                 # Triage router phân loại ý định & các hàm rẽ nhánh có điều kiện
│   │
│   ├── api/                              # Giao thức truyền thông API
│   │   ├── __init__.py                   # Khởi tạo package api
│   │   └── schemas.py                    # Định nghĩa dữ liệu Pydantic (ChatRequest, ChatResponse)
│   │
│   ├── database/                         # Tầng dữ liệu đồ thị Knowledge Graph
│   │   ├── __init__.py                   # Khởi tạo package database
│   │   ├── connection.py                 # Quản lý kết nối Driver Neo4j, connection pool và Health check
│   │   └── cypher_queries.py             # 20+ hàm Cypher phòng thủ, tính CPU index, GPU capability, bottleneck & tương thích
│   │
│   ├── services/                         # Tầng dịch vụ phân tích & tri thức
│   │   ├── __init__.py                   # Khởi tạo package services
│   │   ├── store_knowledge.py            # Tri thức chính sách cửa hàng, cẩm nang sự cố & intent classifier (Keyword + LLM)
│   │   └── workload_analyzer.py          # Bóc tách yêu cầu đa chiều, Adequacy Floor, ma trận độ nhạy & Dynamic profile
│   │
│   ├── tools/                            # Bộ công cụ Agent sử dụng (ReAct Tools)
│   │   ├── __init__.py                   # Khởi tạo package tools
│   │   └── graph_tools.py                # 7 công cụ đóng gói @tool tương tác trực tiếp với Knowledge Graph Neo4j
│   │
│   ├── templates/                        # Giao diện Web Client
│   │   └── index.html                    # Giao diện Chat Web UI với marked.js, bảng cuộn độc lập và custom dark scrollbars
│   │
│   └── main.py                           # Điểm khởi chạy FastAPI Server, route API và Swagger Docs
│
├── tests/                                # Bộ kiểm thử tự động toàn diện (121+ Tests)
│   ├── test_specialized_workloads.py     # [Mới] Kiểm tra 3 trường hợp chuyên biệt (Giả lập Nox/LDPlayer, AI/LLM, 2D/3D & QuickSync)
│   ├── test_multi_turn_memory.py         # Kiểm tra bộ nhớ đa lượt thoại và phán quyết Single Pick Decision
│   ├── test_hybrid_orchestrator.py       # Kiểm tra phân luồng Hybrid (Sự cố, Chính sách, Tương thích, Out-of-scope, Clarification, CrewAI)
│   ├── test_all_scenarios.py             # Kiểm tra toàn bộ 52 kịch bản nâng cấp, so sánh, chẩn đoán
│   ├── test_pipeline_e2e.py              # Kiểm tra E2E luồng đề xuất linh kiện qua Neo4j (55 tests)
│   ├── test_compatibility.py             # Kiểm tra kết nối Neo4j và các luật tương thích phần cứng
│   └── test_recommendation_logic.py      # Kiểm tra 15 nguyên lý tư vấn cấu hình
│
├── dockerfile                            # Dockerfile đóng gói ứng dụng containerized
├── requirements.txt                      # Danh sách thư viện phụ thuộc của dự án
└── README.md                             # Tài liệu kỹ thuật chi tiết
```

### 3.1. Bảng Chi tiết Chức năng & Nhiệm vụ Từng File

| File | Tác dụng cốt lõi | Dữ liệu Đầu vào (Input) | Dữ liệu Đầu ra (Output) | Vai trò & Phối hợp |
| :--- | :--- | :--- | :--- | :--- |
| [`src/agents/langgraph_workflow.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/langgraph_workflow.py) | **Master Orchestrator:** Khởi tạo, biên dịch và thực thi 2 luồng StateGraph: `build_langgraph_pipeline()` (Tư vấn độc lập) và `build_hybrid_orchestrator()` (Điều phối Hybrid 11 intents). | `user_query`, `budget_vnd`, `session_id` | `Dict[str, Any]` gồm `answer`, `intent`, `execution_route`, `state` | Nhập toàn bộ State, Nodes, Routers từ `src/agents/nodes/`, điều hướng câu hỏi đến Fast Lane hoặc CrewAI Deep Lane. |
| [`src/agents/nodes/state.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/state.py) | **State Schema:** Định nghĩa `PCBuildState` (TypedDict) lưu giữ toàn bộ dữ liệu trạng thái phiên làm việc. | N/A | Class `PCBuildState` | Là "huyết mạch" dữ liệu được truyền qua lại giữa các Node trong đồ thị LangGraph. |
| [`src/agents/nodes/helpers.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/helpers.py) | **Tính toán số học & Chấm điểm:** Cung cấp hàm lấy giá `_get_comp_price` (nhận diện tiền tố `2 x ` để nhân đôi giá RAM), `_calculate_total_price` và `_calculate_holistic_score`. | Tên linh kiện, danh sách components, `WorkloadProfile`, ngân sách trần | Giá tiền (int), Tổng giá (int), Điểm toàn diện (float) | Được gọi bởi các node đề xuất và refiner để đảm bảo không bị ảo giác giá tiền và chấm điểm khách quan. |
| [`src/agents/nodes/deep_lane_nodes.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/deep_lane_nodes.py) | **Nodes Tư vấn Cấu hình Sâu:** Gồm 6 hàm node cốt lõi: Phân tích Workload, Tạo cấu hình theo Archetype, Tranh biện Critic (kiểm toán cả luật chuyên biệt Giả lập, AI, Video/3D), Khắc phục lỗi Refiner và Xuất phán quyết tối hậu. | `PCBuildState` | Cập nhật `proposals`, `issue_report`, `final_output` vào State | Vận hành luồng khuyến nghị nội bộ của LangGraph (dùng khi chạy chế độ LangGraph thuần hoặc Fallback của CrewAI). |
| [`src/agents/nodes/fast_lane_nodes.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/fast_lane_nodes.py) | **11 Handlers Luồng Nhanh:** Xử lý trực tiếp các tác vụ chẩn đoán sự cố, tương thích, chào hỏi, chính sách, tra cứu giá lẻ, so sánh đối đầu, tư vấn nâng cấp, Single Pick, Q&A ngữ cảnh, **Từ chối ngoài phạm vi (Out-of-Scope Guardrail)** và **Hỏi làm rõ trước (Clarification First)**. | `PCBuildState` | `Dict[str, Any]` cập nhật kết quả từng intent và format phản hồi cuối | Trả lời tức thì (< 1s) cho các câu hỏi không cần xây dựng toàn bộ dàn máy 8 món hoặc cần sàng lọc định hướng trước. |
| [`src/agents/nodes/router.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/router.py) | **Triage Router & Rẽ nhánh:** Phân loại câu hỏi thành 11 intent (`node_triage_router`), điều hướng cạnh (`route_hybrid_intent`) và kiểm tra vòng lặp sửa lỗi (`should_refine_loop`). | `PCBuildState` | Intent đã phân loại, điều kiện rẽ nhánh | Cửa ngõ định tuyến đầu tiên sau khi người dùng gửi tin nhắn, chặn đứng câu hỏi lạc đề hoặc quá mơ hồ. |
| [`src/agents/definition.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/definition.py) | **Định nghĩa 4 Agent CrewAI:** Thiết lập Role, Goal, Backstory, Instructions, Dynamic Budget Tiers, Quy tắc Số lượng (1 Mainboard, 1 CPU, 2x RAM), Quy tắc Chuyên biệt (Giả lập, AI NVIDIA CUDA, QuickSync) và gắn Tools đồ thị cho Proposer A, Proposer B, Critic và Refiner. | Model LLM (`ChatOpenAI`/`ChatGoogleGenerativeAI`) | 4 đối tượng `Agent` của CrewAI | Quyết định phong cách, tư duy tranh biện và luật kiểm toán kỹ thuật của từng Agent. |
| [`src/agents/crew.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/crew.py) | **CrewAI Sequential Execution:** Quản lý quy trình 4 Task tuần tự, tích hợp `analyze_workload` trước khi chạy task và thực hiện đồng bộ số học Markdown `_reconcile_markdown_prices`. | `user_question`, `budget_vnd`, `session_id` | Báo cáo Markdown hoàn chỉnh của Refiner | Cầu nối giữa giao diện API và năng lực suy luận chuyên sâu của CrewAI. |
| [`src/agents/memory.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/memory.py) | **Multi-Turn Session Memory:** Lưu lịch sử hội thoại, bóc tách và lưu trữ các linh kiện vừa được nhắc tới (`recent_components`), hỗ trợ giải quyết đại từ chỉ định ("con này", "cấu hình trên"). | `session_id`, `role`, `content` | Chuỗi ngữ cảnh, danh sách tên linh kiện | Duy trì trạng thái trao đổi tự nhiên qua nhiều lượt hỏi đáp liên tiếp. |
| [`src/services/workload_analyzer.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/services/workload_analyzer.py) | **Phân tích Tác vụ & Phân khúc:** Regex trích xuất ngân sách, nhận diện 100+ ứng dụng/game (Nox, LDPlayer, Memu, Stable Diffusion, Blender, Premiere, v.v.), ước tính số tab giả lập, Adequacy Floor, ma trận độ nhạy, 4 Archetypes và Dynamic profile. | Câu hỏi thô của người dùng | `WorkloadProfile` và `DynamicHardwareConstraints` | Cung cấp toàn bộ chỉ số định lượng đầu vào cho các Agent hoạt động chính xác. |
| [`src/services/store_knowledge.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/services/store_knowledge.py) | **Tri thức Cửa hàng & Chẩn đoán Sự cố:** Lưu dữ liệu chính sách cửa hàng (bảo hành, đổi trả, trả góp 0%), cẩm nang mã lỗi BSOD, đèn Debug LED; phân loại Intent bằng LLM và Regex hỗ trợ cả Out-of-Scope và Clarification. | Câu hỏi người dùng, ngữ cảnh | Intent, thông tin sự cố, nội dung chính sách | Cung cấp tri thức chuyên ngành cho các Node thuộc Fast Lane. |
| [`src/database/connection.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/database/connection.py) | **Neo4j Connection Driver:** Khởi tạo `GraphDatabase.driver`, cơ chế retry, health check và hàm tiện ích `execute_query`. | Thông tin `.env` (`NEO4J_URI`, `USER`, `PASSWORD`) | Kết quả truy vấn Neo4j dạng Dict | Đảm bảo kết nối ổn định và an toàn đến cơ sở dữ liệu đồ thị. |
| [`src/database/cypher_queries.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/database/cypher_queries.py) | **Truy vấn Cypher Phòng thủ:** Chứa hơn 20 hàm Cypher với `coalesce` chống rỗng, tính CPU Index, GPU capability, lọc GPU NVIDIA cho AI, lọc CPU iGPU cho QuickSync, kiểm tra Socket, DDR, Form factor, Chiều cao tản và Headroom nguồn. | Tên linh kiện, danh mục, ngân sách | Dữ liệu phần cứng, trạng thái tương thích (`COMPATIBLE`, `INCOMPATIBLE`, `MISSING_DATA`) | Tầng truy cập dữ liệu trực tiếp vào Knowledge Graph Neo4j. |
| [`src/tools/graph_tools.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/tools/graph_tools.py) | **ReAct Tools cho Agent:** Đóng gói 7 công cụ `@tool` của CrewAI/LangChain kết nối các hàm từ `cypher_queries.py`. | Tham số từ LLM (chuỗi JSON / tên linh kiện) | Chuỗi kết quả định dạng JSON / Text | Cho phép Agent chủ động truy vấn cơ sở dữ liệu trong quá trình suy luận. |
| [`src/api/schemas.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/api/schemas.py) | **Pydantic Schemas:** Định nghĩa cấu trúc `ChatRequest` (câu hỏi, ngân sách, session_id, framework) và `ChatResponse` (answer, status, metadata). | JSON Body từ Client | Dữ liệu đã validate kiểu | Kiểm soát chặt chẽ hợp đồng dữ liệu đầu vào và đầu ra của API. |
| [`src/main.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/main.py) | **FastAPI Server Entrypoint:** Thiết lập ứng dụng FastAPI, middleware CORS, mount thư mục static, phục vụ file `index.html` và route `/api/v1/chat`. | HTTP Request | HTTP Response (JSON/HTML) | Cổng giao tiếp chính của toàn bộ hệ thống với thế giới bên ngoài. |
| [`src/templates/index.html`](file:///d:/KLTN/graph_RAG_multi_agent/src/templates/index.html) | **Giao diện Chat Web:** Ứng dụng Web đơn trang (SPA) với thư viện `marked.js`, giao diện Dark Mode cao cấp, bảng Markdown có thanh cuộn riêng biệt `.table-responsive`. | Thao tác nhập liệu của người dùng | Render trực quan câu trả lời, bảng so sánh và bảng cấu hình | Trải nghiệm người dùng tương tác thời gian thực với hệ thống AI. |

---

## 📐 4. Hệ thống Tính toán, Công thức Số học & Thuật toán Định lượng

Mọi quyết định phần cứng trong hệ thống đều được định lượng hóa bằng các công thức toán học và nguyên lý vật lý chính xác, loại bỏ hoàn toàn hiện tượng suy đoán mơ hồ (hallucination).

```
========================================================================================
                          HỆ THỐNG CÔNG THỨC & THUẬT TOÁN ĐỊNH LƯỢNG
========================================================================================

  [1. Công suất & Headroom Nguồn (PSU)]
      P_Base = TDP_CPU + TDP_GPU + 100W
      P_Chuan = MAX( P_GPU_rec,  P_Base * Multiplier )
          * Multiplier: 1.40 (GPU >= 300W) | 1.35 (GPU 200-299W) | 1.25 (GPU < 200W)
      Headroom = ( P_PSU - (TDP_CPU + TDP_GPU) ) / P_PSU >= 20%

  [2. Phân tầng Ngân sách Động & Sàn Cứng (Dynamic Budget Tiers)]
      * Phân khúc < 15tr : Sàn vật lý 6 món phụ ~ 5.928.000 VND
                           Ngân sách còn lại dồn 100% cho CPU + GPU
      * Phân khúc 15 - 35tr : GPU (40-50%), CPU (18-22%), Main B760/B650, RAM >= 16-32GB
      * Phân khúc > 35tr : Mở rộng ngân sách phụ: AIO 360mm (2-5tr), Case rộng, PSU ATX 3.0 >= 850W

  [3. Giá RAM Kênh Đôi (Dual-Channel Multiplier)]
      comp_name bắt đầu bằng "2 x " hoặc "2x " --> Multiplier = 2
      Price_RAM = Unit_Price_Neo4j * 2

  [4. Chỉ số Sức mạnh CPU (CPU Performance Index - Thang 1.0 đến 10.0)]
      ClockScore = 6.2 + MAX(0, (BoostClock_MHz - 3200) / 600)
      CoreScore  = 6.0 + MIN(3.8, (Cores * 0.30) + (Threads * 0.04))
      RawScore   = (ClockScore * 0.55) + (CoreScore * 0.45) + Bonus_X3D (0.4)

  [5. Năng lực Thực tế GPU (GPU Workload Capability)]
      4K Gaming : RTX 4090 (9.8đ) | RTX 4080 (9.3đ) | RTX 4070 (8.2đ) | VRAM < 8GB (4.5đ)
      2K Gaming : RTX 4070 Ti (9.7đ) | RTX 4070 (9.3đ) | RTX 4060 Ti (8.9đ) | RTX 4060 (8.2đ)

  [6. Chấm điểm Toàn diện Dàn máy (Holistic 8-Pillar Scoring)]
      Score = (S_Workload * 0.45) + (S_Balance * w_bal * 1.5) + (S_Value * w_val * 1.5) + (S_Reliability * 0.10)
========================================================================================
```

---

### 4.1. Công thức Kiểm toán Công suất Nguồn & Sốc điện Đỉnh (PSU & Transient Spikes)

Nguồn máy tính (PSU) không chỉ cần đáp ứng công suất danh định lúc tải tĩnh mà phải chịu được dòng quá tải tức thời (Microsecond Transient Power Spikes) từ các dòng card đồ họa kiến trúc mới (Ada Lovelace, RDNA 3).

1. **Công thức Tính Công suất Nền (Baseline Power Consumption):**
   $$\mathbf{P_{Base} = TDP_{CPU} + TDP_{GPU} + 100\text{W}}$$
   *(Trong đó 100W là công suất tiêu thụ định mức của Bo mạch chủ, Quạt làm mát, Ổ cứng SSD/NVMe và RAM).*

2. **Hệ số Chống Sốc Điện (Transient Spike Multiplier $\mathbf{M}$):**
   - Với GPU ngốn điện nặng ($\text{TDP}_{GPU} \ge 300\text{W}$ như RTX 4080 Super, RTX 4090, RX 7900 XTX): $\mathbf{M = 1.40}$. Bắt buộc trang bị nguồn chuẩn **ATX 3.0 / PCIe 5.0 12VHPWR**.
   - Với GPU tầm trung cao ($200\text{W} \le \text{TDP}_{GPU} < 300\text{W}$ như RTX 4070 Ti Super, RTX 4070 Super, RX 7800 XT): $\mathbf{M = 1.35}$.
   - Với GPU phổ thông ($\text{TDP}_{GPU} < 200\text{W}$ như RTX 4060, RTX 3060, RX 6600): $\mathbf{M = 1.25}$.

3. **Công suất Tiêu chuẩn Bắt buộc ($\mathbf{P_{Chuan}}$):**
   $$\mathbf{P_{Chuan} = \max\left(\text{Công suất Khuyến nghị Nhà sản xuất (GPU)}, P_{Base} \times M\right)}$$

4. **Đánh giá Headroom An toàn (Safety Headroom):**
   $$\mathbf{Headroom = \frac{P_{PSU} - (TDP_{CPU} + TDP_{GPU})}{P_{PSU}} \ge 20\%}$$
   - 🔴 **CRITICAL:** Khi $P_{PSU} < (TDP_{CPU} + TDP_{GPU}) \times 1.15$ hoặc GPU $> 300\text{W}$ ghép với nguồn $< 750\text{W}$ (Nguy cơ sập nguồn đột ngột khi tải đỉnh).
   - 🟡 **WARNING:** Khi $P_{PSU} < P_{Chuan}$ (Nguồn chạy sát tải 85-90%, gây nóng và quạt ồn).
   - 🟢 **PASS:** Khi $P_{PSU} \ge P_{Chuan}$ và $\text{Headroom} \ge 20\%$.

---

### 4.2. Phân tầng Ngân sách Động & Sàn Cứng Linh Kiện Phụ (Dynamic Budget Tiers)

Khác với các hệ thống tư vấn áp dụng tỷ lệ phần trăm cứng nhắc gây phi thực tế (ví dụ: gán 1% ngân sách cho Vỏ case ở mức giá 10 triệu = 100.000 VND — không tồn tại trong thực tế), hệ thống áp dụng **Cơ chế Phân tầng Động (Dynamic Budget Tiers)**:

#### 1. Phân khúc Thấp (< 15 triệu VND) — Quy tắc Trừ Sàn Cứng (Auxiliary Physical Floor):
Trong CSDL Neo4j thực tế của cửa hàng:
- Vỏ Case rẻ nhất: `case_011` (829.000 VND).
- Mainboard rẻ nhất: `mb_001` (1.690.000 VND) hoặc `mb_011` (1.490.000 VND).
- Tản nhiệt khí rẻ nhất: `cooler_009` (349.000 VND).
- Nguồn 550W rẻ nhất: `psu_001` (990.000 VND).
- RAM 8GB/16GB & SSD 500GB: ~ 1.500.000 VND.
- **Tổng sàn cứng 6 linh kiện phụ:** $\approx \mathbf{5.928.000\text{ VND}}$.

$$\mathbf{\text{Ngân sách khả dụng cho (CPU + GPU)} = \text{Tổng Ngân Sách} - \text{Sàn Cứng (5.928.000 VND)}}$$
Toàn bộ phần tiền còn lại được dồn 100% cho cặp CPU và GPU để tối đa hóa số khung hình (FPS) trên từng đồng chi tiêu.

#### 2. Phân khúc Tầm trung (15 đến 35 triệu VND):
Áp dụng phân bổ cân bằng: GPU (40% - 50%), CPU (18% - 22%), Mainboard chipset B (B760 / B650 có heatsink tản nhiệt VRM), RAM tối thiểu 16GB - 32GB Dual-Channel, Nguồn $\ge 650\text{W}$ chuẩn Bronze/Gold.

#### 3. Phân khúc Cao cấp (> 35 triệu VND):
Nới lỏng ngân sách linh kiện phụ để đảm bảo tính an toàn kỹ thuật và thẩm mỹ tương xứng: Cho phép trang bị Tản nhiệt nước AIO 240mm/360mm (2.000.000 - 5.000.000 VND), Vỏ case kính cường lực thoáng khí cao cấp (1.500.000 - 4.500.000 VND) và Nguồn ATX 3.0 công suất $\ge 850\text{W}$.

---

### 4.3. Định giá RAM Kênh Đôi & Khớp Số học Markdown Chống Ảo giác

#### 1. Xử lý Nhân đôi Đơn giá RAM Kênh Đôi (`helpers._get_comp_price`):
Khi cấu hình chọn lắp 2 thanh RAM để chạy Dual-Channel (ví dụ: `2 x RAM DDR4 8GB Kingston Fury Beast`), hệ thống tự động bóc tách tiền tố:
```python
clean_name = comp_name.strip()
multiplier = 2 if clean_name.lower().startswith(("2 x ", "2x ")) else 1
if multiplier == 2:
    clean_name = clean_name[4:].strip() if clean_name.lower().startswith("2 x ") else clean_name[3:].strip()
price_vnd = int(neo4j_record["price_vnd"]) * multiplier
```
Điều này đảm bảo tổng chi phí của cặp RAM được tính đúng gấp đôi đơn giá 1 thanh niêm yết trong cơ sở dữ liệu.

#### 2. Khớp Số học Bảng Báo cáo (`crew._reconcile_markdown_prices`):
Để loại trừ hiện tượng mô hình ngôn ngữ lớn (LLM) cộng nhẩm sai tổng tiền, hàm lọc lại toàn bộ 8 dòng linh kiện trong bảng Markdown, trích xuất số tiền thực tế theo regex `\d{1,3}(?:[.,]\d{3})+` và viết lại dòng `| **TỔNG CỘNG** |` bằng đúng tổng số học của 8 dòng phía trên.

---

### 4.4. Công thức Chỉ số Hiệu năng CPU (CPU Performance Index)

Được cài đặt trong [`cypher_queries.calculate_cpu_performance_index`](file:///d:/KLTN/graph_RAG_multi_agent/src/database/cypher_queries.py):
$$ClockScore = 6.2 + \max\left(0, \frac{\text{BoostClock (MHz)} - 3200}{600}\right)$$
$$CoreScore = 6.0 + \min\left(3.8, \text{Cores} \times 0.30 + \text{Threads} \times 0.04\right)$$
$$RawScore = (ClockScore \times 0.55) + (CoreScore \times 0.45) + Bonus_{X3D}$$
- $Bonus_{X3D} = 0.4$ nếu CPU sở hữu bộ nhớ đệm 3D V-Cache (ví dụ: Ryzen 7 7800X3D).
- Điểm số được giới hạn trong đoạn $[6.0, 9.9]$ và làm tròn 1 chữ số thập phân.

---

### 4.5. Năng lực Thực tế của GPU theo Tác vụ (GPU Workload Capability)

Được cài đặt trong [`cypher_queries.calculate_gpu_workload_capability`](file:///d:/KLTN/graph_RAG_multi_agent/src/database/cypher_queries.py):
- **Gaming 4K UHD:**
  - VRAM $\ge 24\text{GB}$ hoặc RTX 4090: **9.8 điểm**
  - VRAM $\ge 16\text{GB}$ hoặc RTX 4080 / RX 7900 XTX: **9.3 điểm**
  - VRAM $\ge 12\text{GB}$ hoặc RTX 4070 Ti / 4070: **8.2 điểm**
  - VRAM $\ge 8\text{GB}$: **6.5 điểm**; VRAM $< 8\text{GB}$: **4.5 điểm**.
- **Gaming 2K (1440p):**
  - RTX 4070 Ti / 4080 / RX 7800 XT: **9.7 điểm**
  - RTX 4070 / RX 7700 XT: **9.3 điểm**
  - RTX 4060 Ti: **8.9 điểm**
  - RTX 4060 / RTX 3060 12GB: **8.2 điểm**

---

### 4.6. Thuật toán Đánh giá Nghẽn Cổ Chai (CPU-GPU Bottleneck Check)

Độ lệch hiệu năng: $\mathbf{\Delta = |Score_{CPU} - Score_{GPU}|}$.
- **Gaming 1080p:** Đòi hỏi CPU gánh frame. Nếu $Score_{CPU} < Score_{GPU} - 1.2 \rightarrow$ Cảnh báo nghẽn CPU (Nếu chênh $> 1.8 \rightarrow$ 🔴 **CRITICAL Significant Bottleneck**).
- **Gaming 2K:** Bắt buộc CPU $\ge 6$ nhân. Nếu $Score_{CPU} < Score_{GPU} - 1.8 \rightarrow$ Cảnh báo nghẽn CPU.
- **Gaming 4K:** GPU chiếm 90% tải. CPU chỉ báo nghẽn khi $Score_{CPU} < 7.2$.
- **AI / Deep Learning:** Bắt buộc VRAM $\ge 8\text{GB}$ (Khuyến nghị $\ge 12\text{GB}$ NVIDIA CUDA). Nếu VRAM $< 8\text{GB} \rightarrow$ 🔴 **CRITICAL**.
- **Content Creation / Render 3D:** Bắt buộc CPU $\ge 6$ nhân và RAM $\ge 16\text{GB}$ (Khuyến nghị 32GB).

---

### 4.7. Thuật toán Chấm điểm Toàn diện 8 Trụ cột (Holistic Scoring Engine)

Được cài đặt trong [`helpers._calculate_holistic_score`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/helpers.py):
$$\mathbf{TotalScore = (S_{Workload} \times 0.45) + (S_{Balance} \times w_{bal} \times 1.5) + (S_{Value} \times w_{val} \times 1.5) + (S_{Reliability} \times 0.10)}$$

Trong đó:
1. $S_{Workload} = (S_{GPU} \times w_{gpu}) + (S_{CPU} \times w_{cpu})$.
2. $S_{Balance} = \max\left(5.0, 10.0 - \max(0.0, (\Delta - 1.2) \times 0.7)\right)$.
3. $S_{Value}$ (Tránh bẫy tiết kiệm mù quáng - Budget Under-Shooting):
   - Nếu chi phí vượt trần: $S_{Value} = 3.0$.
   - Nếu $S_{Workload} \ge 8.3$ (đạt chuẩn mượt mà) và tiết kiệm ngân sách: $S_{Value} = \min(10.0, 8.5 + \text{Tỷ lệ tiết kiệm} \times 3.0)$.
   - Nếu $S_{Workload} < 7.8$ (không đủ sức gánh độ phân giải yêu cầu): $S_{Value} = \max(4.0, S_{Workload} \times 0.9)$ (Phạt nặng vì mua đồ rẻ nhưng không dùng được).
4. $S_{Reliability} = 9.0$ nếu thỏa mãn mọi luật tương thích phần cứng (+0.5 điểm nếu có tản nhiệt rời chất lượng).

---

### 4.8. Ma trận Đặc tả & Công thức Định lượng cho 3 Trường hợp Chuyên biệt

Hệ thống thiết lập bộ quy chuẩn tính toán và công thức phân bổ tài nguyên riêng biệt cho 3 tác vụ chuyên sâu:

```
========================================================================================
             MA TRẬN ĐỊNH LƯỢNG CHO 3 TRƯỜNG HỢP CHUYÊN BIỆT
========================================================================================

  [1. Giả Lập Android Nhiều Tab (Nox, LDPlayer, Memu, BlueStacks)]
      - Tài nguyên/Tab : 1 - 2 Nhân CPU | 2GB - 3GB RAM
      - Mức 8 - 15 Tab : CPU >= 8-10 Nhân (i5-13400 / Ryzen 7 5700X) | RAM >= 32GB
      - Mức 20 - 30+ Tab: CPU >= 12-16 Nhân (i7 / Ryzen 9) | RAM >= 64GB (Main 4 khe)
      - Trọng số GPU   : Tối đa 22% - 25% ngân sách (VRAM 6-8GB: GTX 1660S, RTX 3060 12GB)
      - Ổ cứng         : NVMe IOPS cao, TBW lớn (chống suy hao khi ghi cache liên tục)

  [2. Trí Tuệ Nhân Tạo (AI), Deep Learning, LLM & Stable Diffusion]
      - Nhà cung cấp   : BẮT BUỘC NVIDIA (CUDA & Tensor Cores). TUYỆT ĐỐI KHÔNG AMD/Intel Arc.
      - VRAM Ngưỡng Sàn: >= 12GB (Cơ bản/Học tập) | >= 16GB - 24GB (Train/Fine-tune/LLM FP16)
      - Tỷ lệ Bộ nhớ   : RAM Hệ Thống >= 2 x VRAM GPU (Load Dataset vào RAM trước khi nạp VRAM)
      - Nguồn & Tải    : PSU Dư tải >= 25% - 30% (Chạy Full Load CUDA 100% trong nhiều giờ)

  [3. Đồ Họa 2D, Dựng Video (Premiere/AE) & Render 3D (Blender/Cinema4D)]
      - 2D & Video     : Ưu tiên Đơn nhân cao | CPU Intel Non-F (iGPU Intel QuickSync) | RAM >= 32GB
      - 3D & VFX       : Ưu tiên Đa nhân thực | GPU NVIDIA RTX (RT Cores, OptiX) | VRAM >= 12GB
========================================================================================
```

#### 4.8.1. Dàn Máy Chạy Giả Lập Android Nhiều Tab (NoxPlayer, LDPlayer, Memu, BlueStacks):
- **Ưu tiên phần cứng:** Số lượng nhân/luồng CPU và Dung lượng RAM là quan trọng nhất; GPU chỉ cần ở mức vừa đủ.
- **Ước tính tài nguyên định lượng:**
  $$\text{Số Tab Khả dụng} \approx \min\left(\frac{\text{Số Luồng CPU}}{1.5}, \frac{\text{Dung Lượng RAM (GB)}}{2.5}\right)$$
  + **Mức 8 – 15 tab:** CPU tối thiểu 8–10 nhân (Core i5 13400/14400 hoặc Ryzen 7 5700X), RAM tối thiểu 32GB.
  + **Mức 20 – 30+ tab:** CPU tối thiểu 12–16 nhân (Core i7 hoặc Ryzen 9 5900X/7900X), RAM tối thiểu 64GB (khuyến nghị bo mạch chủ 4 khe cắm để nâng cấp lên 128GB).
  + **GPU:** Chọn card đồ họa tầm trung có VRAM từ 6GB–8GB (GTX 1660 Super, RTX 3060 12GB, RTX 4060). **Giới hạn ngân sách cho GPU:** $\mathbf{\text{Ngân sách GPU} \le 22\% - 25\% \times \text{Tổng Ngân Sách}}$. Tuyệt đối không dồn tiền mua card đồ họa cao cấp mà để thiếu hụt RAM hoặc CPU.
  + **Lưu trữ:** Bắt buộc dùng SSD NVMe có tốc độ đọc/ghi ngẫu nhiên (IOPS) cao và độ bền TBW lớn để chịu tải đọc/ghi cache dữ liệu liên tục của nhiều máy ảo cùng lúc.

#### 4.8.2. Dàn Máy AI, Deep Learning, Huấn Luyện Mô Hình & Stable Diffusion:
- **Ưu tiên phần cứng:** GPU là linh kiện quan trọng nhất và **BẮT BUỘC PHẢI DÙNG CARD NVIDIA** để tận dụng hệ sinh thái CUDA, cuDNN và Tensor Cores.
  $$\mathbf{Vendor_{GPU} \equiv \text{"NVIDIA"}} \quad (\text{TUYỆT ĐỐI LOẠI BỎ AMD Radeon và Intel Arc})$$
- **Dung lượng VRAM (Bộ nhớ đồ họa):**
  + Tối thiểu 12GB VRAM (như RTX 3060 12GB, RTX 4070 12GB) cho nhu cầu học tập, chạy suy luận (inference), fine-tune mô hình nhỏ hoặc tạo ảnh Stable Diffusion ở độ phân giải tiêu chuẩn.
  + Từ 16GB–24GB VRAM trở lên (RTX 4060 Ti 16GB, RTX 4080 Super 16GB, RTX 3090 / RTX 4090 24GB) cho nhu cầu huấn luyện (training), fine-tune mô hình ngôn ngữ lớn (LLM 7B/13B parameters với FP16/LoRA).
- **Quy tắc Tỷ lệ RAM Hệ thống:**
  $$\mathbf{\text{RAM Hệ Thống}} \ge 2 \times \mathbf{\text{VRAM GPU}}$$
  *(Ví dụ: GPU có 16GB VRAM $\rightarrow$ RAM hệ thống tối thiểu phải là 32GB; GPU 24GB VRAM $\rightarrow$ RAM hệ thống tối thiểu 64GB để xử lý và nạp dataset trước khi đẩy vào VRAM).*
- **Bộ nguồn (PSU):** Phải có công suất thực dồi dào, đạt chuẩn 80 Plus Gold trở lên và dư tải tối thiểu 25%–30% vì card đồ họa sẽ hoạt động 100% công suất liên tục trong nhiều giờ/nhiều ngày huấn luyện.

#### 4.8.3. Dàn Máy Thiết Kế Đồ Họa 2D, Dựng Phim & Render 3D:
- **Đồ họa 2D & Dựng Video (Photoshop, Illustrator, Premiere Pro, After Effects):**
  + **CPU:** Ưu tiên hiệu năng đơn nhân cao (Single-core Clock). Khuyến nghị CPU **Intel dòng non-F** có nhân đồ họa tích hợp (iGPU) để tận dụng công nghệ **Intel QuickSync Video** giúp tăng tốc render timeline, giải mã H.264/HEVC mượt mà.
  + **RAM:** Tối thiểu 32GB (làm việc đa nhiệm mở cùng lúc nhiều app Adobe). Với After Effects và Premiere dựng 4K nhiều lớp layer, khuyến nghị 64GB.
- **Render 3D & Mô Phỏng (Blender, Cinema4D, V-Ray, 3ds Max, Maya, Unreal Engine):**
  + **CPU:** Cần CPU có số lượng nhân thực lớn (tối thiểu 8-16 nhân thực) phục vụ tính toán lưới (geometry), vật lý và render CPU.
  + **GPU:** Bắt buộc dùng NVIDIA RTX có nhân Ray Tracing (RT Cores) và Tensor Cores để tăng tốc render thời gian thực qua OptiX/CUDA (nhanh gấp 3-5 lần render bằng CPU thuần hoặc OpenCL AMD). Dung lượng VRAM tối thiểu 12GB để tránh bị văng ứng dụng (Out-of-Memory) khi tải các scene nhiều texture phức tạp.

---

## ⚙️ 5. Chi tiết Logic Vận hành Của Hệ Thống

### 5.1. Logic Luồng Nhanh (Fast Lane — 11 Intents)

Cài đặt tại [`src/agents/nodes/fast_lane_nodes.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/fast_lane_nodes.py) và [`src/agents/nodes/router.py`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/nodes/router.py):
1. **`out_of_scope` (`node_out_of_scope_guardrail`):**
   - **Nguyên tắc bảo vệ phạm vi (Scope Guardrail):** Khi người dùng hỏi các chủ đề phi công nghệ (du lịch, thời trang, đời sống, ẩm thực, xe cộ, v.v.), hệ thống **TUYỆT ĐỐI KHÔNG tự suy diễn hoặc bẻ lái khiên cưỡng** (ví dụ: không tư vấn ổ cứng SSD khi người dùng nói "tôi muốn đi du lịch").
   - Trả về lời từ chối lịch sự, nêu rõ chuyên môn tư vấn PC và mời người dùng đặt câu hỏi về phần cứng/dàn máy.
2. **`clarification` (`node_clarification_handler`):**
   - **Nguyên tắc làm rõ trước (Clarification First):** Khi câu hỏi quá ngắn hoặc mơ hồ (ví dụ: "tư vấn build PC", "mua máy tính cho em", "cần 1 bộ máy"), hệ thống **TUYỆT ĐỐI KHÔNG tự phỏng đoán ngân sách để vội vã đưa ra cấu hình**.
   - Chủ động kích hoạt bộ 3 câu hỏi làm rõ cốt lõi:
     + 💰 **Mức ngân sách dự kiến** của bạn là bao nhiêu (ví dụ: 10 triệu, 15 triệu, 25 triệu...)?
     + 🎯 **Mục đích chính** là gì (Văn phòng, Gaming 1080p/2K/4K, Giả lập Android cày game, AI/Deep Learning, hay Đồ họa dựng video)?
     + 🖥️ **Đã có sẵn màn hình và phụ kiện** (chuột, phím, tai nghe) chưa, hay cần gói gọn tất cả trong tầm giá?
3. **`greeting` (`node_greeting_handler`):** Tiếp nhận lời chào hỏi, giới thiệu nhanh các tính năng và gợi ý câu hỏi mẫu.
4. **`troubleshoot` (`node_troubleshoot_handler`):** So khớp hiện tượng với Cẩm nang sự cố trong `store_knowledge.py` (Màn hình đen, No Post, BSOD, Quạt quay ngắt, Đèn Debug LED CPU/DRAM/VGA/BOOT) và trả về cẩm nang xử lý 3 bước chi tiết.
5. **`basic_compatibility` (`node_basic_compatibility_handler`):** Gọi trực tiếp hàm Cypher kiểm tra Socket, DDR, Nguồn hoặc Kích thước Case/Cooler trong đồ thị Neo4j.
6. **`store_policy` (`node_store_policy_handler`):** Tra cứu chính sách bảo hành 1 đổi 1 30 ngày, đổi trả 7 ngày, hỗ trợ trả góp 0% mPos/FE Credit, địa chỉ và giờ mở cửa.
7. **`component_inquiry` (`node_component_inquiry_handler`):** Truy vấn thông số kỹ thuật, giá niêm yết và đánh giá ưu/nhược điểm chuyên nghiệp từ đồ thị Neo4j.
8. **`component_comparison` (`node_component_comparison_handler`):** Nhận diện 2 linh kiện đối đầu hoặc phát hiện yêu cầu **Single Pick Decision** ("nên chọn cái nào", "chốt con nào"), gọi hàm `generate_single_pick_decision` để đưa ra câu trả lời dứt khoát 1 lựa chọn tốt nhất kèm lý do kỹ thuật.
9. **`upgrade_consultation` (`node_upgrade_consultation_handler`):** Bóc tách linh kiện cần nâng cấp lẻ (VGA, CPU, RAM, SSD), phân tích nguy cơ nghẽn với dàn máy cũ và đề xuất linh kiện đáng mua nhất trong tầm giá.
10. **`general_qa` (`node_general_qa_handler`):** Giải đáp thắc mắc công nghệ phần cứng có kết nối lịch sử hội thoại gần nhất.
11. **`deep_consultation` (`node_crewai_deep_consultation_handler`):** Chuyển tiếp câu hỏi build PC trọn bộ sang Hội đồng CrewAI Deep Lane.

---

### 5.2. Logic Luồng Sâu (Deep Lane — Hội Đồng 4 Agent & Auto-Remediation)

Hội đồng vận hành theo quy trình **Tranh biện Độc lập và Tự động Khắc phục Lỗi**:

```
[Workload Profile & Dynamic Constraints]
               │
       ┌───────┴───────┐
       ▼               ▼
 [Proposer A]     [Proposer B]
 (Raw Performance) (Value P/P)
       └───────┬───────┘
               ▼
     [System Critic Auditor]
     (Kiểm toán Thermal, VRM, RAM, PSU & Chuyên biệt)
               │
               ▼
   [Chief Refiner Arbiter]
   (Auto-Remediation & 100% Neo4j Verification)
               │
               ▼
    [Reconcile Markdown Prices]
```

#### 5.2.1. Phân tích Tác vụ Lai (Hybrid Workload Protocol) & Ngưỡng Sàn Động (Hàm MAX) (`src/services/workload_analyzer.py`):
1. **Nhận diện Tác vụ Lai (Hybrid Detection):**
   - Quét truy vấn nhận diện các cặp tác vụ đa nhiệm:
     + *Game 4K / Đồ họa nặng + Render 3D (Blender / Maya / 3ds Max / Cinema4D)*: `4k_gaming_and_3d_render`
     + *Game (1080p / 2K / 4K) + Livestream (OBS / TikTok / Youtube)*: `gaming_and_streaming`
     + *Lập trình phần mềm + Chạy Máy ảo (Docker / VMware / WSL2 / Kubernetes)*: `coding_and_virtualization`
     + *Đồ họa Video (Premiere / After Effects / DaVinci) + Đa nhiệm nhiều ứng dụng nền*: `video_editing_and_multitasking`
2. **Thiết lập Ngưỡng Sàn Động theo Nguyên tắc Hàm MAX (Dynamic Adequacy Floor):**
   - **Sàn nhân CPU (`min_cpu_cores`):** Game 4K đơn thuần cần 6 nhân, nhưng nếu kết hợp Render 3D hoặc Stream OBS: **BẮT BUỘC nâng sàn lên TỐI THIỂU 8 Cores / 16 Threads** (Intel Core i7 / AMD Ryzen 7/9). Tuyệt đối không hạ CPU xuống dòng 6 nhân (như i5).
   - **Sàn bộ nhớ RAM (`min_ram_gb`):** Với tác vụ Render 3D, Stream OBS, Đồ họa chuyên nghiệp: Sàn BẮT BUỘC là 32GB (ép buộc chạy Dual-Channel $2 \times 16\text{GB}$).
   - **Sàn GPU VRAM (`min_vram_gb`):** Game 4K hoặc Scene 3D nặng: BẮT BUỘC VRAM $\ge 16\text{GB}$ (RTX 4070 Ti Super, RTX 4080 Super).
3. **Điều chỉnh Trọng số Chấm điểm Động (Dynamic Weights):**
   - Với tác vụ lai *Game 4K + Render 3D*: `w_gpu: 0.45`, `w_cpu: 0.25`, `w_ram: 0.15`, `w_bal: 0.15` (phạt nặng nếu CPU và GPU chênh lệch hiệu năng quá mức, gây nghẽn dựng hình 3D).

#### 5.2.2. Quy tắc Kiểm toán Bắt buộc của Critic (`src/agents/definition.py` & `deep_lane_nodes.py`):
1. **Kiểm toán Tương thích Vật lý Khe cắm RAM (Physical Notch Audit) — 🔴 CRITICAL:**
   - Đối chiếu chuẩn RAM của Bo mạch chủ và RAM: Tuyệt đối gắn cờ 🔴 CRITICAL nếu Mainboard hỗ trợ DDR4 (như **MSI MAG B760M MORTAR WIFI DDR4**) nhưng cấu hình lại chọn thanh RAM DDR5 (hoặc ngược lại). RAM DDR5 và khe DDR4 lệch hoàn toàn rãnh khóa (notch), không thể cắm vừa về mặt cơ học.
2. **Kiểm toán Quy tắc Số lượng (Hardware Cardinality) — 🔴 CRITICAL:**
   - Mỗi dàn PC tiêu chuẩn chỉ dùng **duy nhất 1 Bo mạch chủ** và **duy nhất 1 CPU**.
   - Cấm liệt kê 2 CPU hoặc 2 Mainboard trong bảng cấu hình (trừ hệ thống Server Dual-Socket chuyên dụng).
3. **Kiểm toán Dàn Máy Chuyên Biệt Giả Lập Android:**
   - `[EMULATOR CPU CORES]` — 🔴 CRITICAL: Chạy $\ge 8$ tab mà CPU $< 8$ nhân thực (như i3 hoặc i5 4-6 nhân).
   - `[EMULATOR RAM CAPACITY]` — 🔴 CRITICAL: Chạy $\ge 8$ tab mà RAM $< 32\text{GB}$, hoặc chạy $\ge 20$ tab mà RAM $< 64\text{GB}$.
   - `[EMULATOR GPU IMBALANCE]` — 🟡 WARNING: GPU chiếm $> 25\%$ ngân sách dàn máy chạy giả lập (lãng phí tiền vào GPU làm hụt RAM/CPU).
4. **Kiểm toán Dàn Máy AI & Deep Learning:**
   - `[AI GPU VENDOR]` — 🔴 CRITICAL: Tác vụ AI/Machine Learning mà chọn GPU AMD Radeon hoặc Intel Arc thay vì NVIDIA CUDA.
   - `[AI VRAM MIN]` — 🔴 CRITICAL: Tác vụ AI/Deep Learning mà GPU có VRAM $< 12\text{GB}$.
   - `[AI RAM RATIO]` — 🔴 CRITICAL: Tác vụ AI mà RAM hệ thống $< 2 \times \text{VRAM GPU}$ (ví dụ GPU 16GB VRAM nhưng chỉ lắp 16GB RAM hệ thống).
5. **Kiểm toán Dàn Máy Video Editing & Render 3D:**
   - `[QUICKSYNC]` — 🟡 WARNING: Dựng phim Premiere Pro / After Effects mà chọn CPU Intel đuôi F (thiếu iGPU QuickSync).
   - `[3D GPU VRAM]` — 🔴 CRITICAL: Render 3D chuyên nghiệp (Blender, Cinema4D, V-Ray) mà GPU có VRAM $< 12\text{GB}$.
6. **Kiểm toán Nghẽn Cổ Chai CPU khi Render 3D & 4K (Workload Bottleneck) — 🔴 CRITICAL:**
   - Trong tác vụ dựng hình 3D hoặc dàn máy cao cấp ($\ge 35\text{ triệu VND}$): Tuyệt đối báo 🔴 CRITICAL nếu ép CPU xuống dòng tầm trung 6 nhân P-Core (như i5-13400F, i5-14400F) để gánh GPU đầu bảng (RTX 4070 Ti Super 16GB). Bắt buộc CPU phải có tối thiểu 8-20 nhân thực để xử lý lưới hình học (mesh), physics, nén texture và draw call.
7. **Kiểm toán Tản nhiệt & Phân khúc Tier 3 (Thermal & Cooling Audit) — 🔴 CRITICAL / 🟡 WARNING:**
   - CPU dòng K/KF hoặc TDP $\ge 125\text{W}$: Bắt buộc trang bị tản tháp đôi 6 ống đồng hoặc tản nước AIO 240/360mm. Cấm dùng tản mini 2 ống đồng.
   - Ở phân khúc Tier 3 ($> 35\text{--}40\text{ triệu VND}$): Bắt buộc trang bị **Tản nhiệt nước AIO 360mm** và vỏ Case thoáng rộng để phục vụ render đường dài liên tục.
8. **Kiểm toán Bo mạch chủ vs CPU (VRM Power Phase Audit) — 🔴 CRITICAL:**
   - CPU dòng K ghép với bo mạch chủ giá rẻ không có giáp tản nhiệt VRM sẽ quá nhiệt dàn phase điện, tụt công suất CPU.
9. **Kiểm toán Kênh RAM (Memory Channel Audit) — 🔴 CRITICAL:**
   - Ngân sách $\ge 15\text{ triệu}$: Bắt buộc cắm cặp Dual-Channel ($2 \times 8\text{GB}$ hoặc $2 \times 16\text{GB}$).
10. **Kiểm toán Công suất & Sốc điện Nguồn (PSU Transient Audit) — 🔴 CRITICAL / 🟡 WARNING:**
    - Đối chiếu theo công thức $P_{Chuan}$ và Headroom $\ge 20\%$. Cân đối hợp lý: Cấu hình ăn $< 300\text{W}$ chỉ cần nguồn 550W–650W Bronze chất lượng tốt, không ép khách dùng nguồn 850W–1000W đắt đỏ gây thâm hụt linh kiện khác.
11. **Kiểm toán Ổ Cứng Lưu Trữ (Storage Audit):**
    - Phân biệt rõ ràng mục đích: PC cá nhân/chơi game dùng ổ cứng SSD M.2 NVMe tốc độ cao. Tuyệt đối không tư vấn ổ cứng NAS/Server hay HDD tốc độ chậm làm ổ cài đặt hệ điều hành chính.

#### 5.2.3. Quy tắc Tự động Sửa lỗi của Refiner (Auto-Remediation Rules):
1. **Khắc phục Lỗi Chuyên Biệt AI/Deep Learning:**
   - Nếu phát hiện GPU không phải NVIDIA hoặc VRAM $< 12\text{GB}$, tự động trích xuất GPU NVIDIA RTX có VRAM $\ge 12\text{GB}$ (RTX 3060 12GB, RTX 4060 Ti 16GB, RTX 4070 12GB).
   - Nếu RAM hệ thống $< 2 \times \text{VRAM}$, tự động nâng cấp dung lượng RAM lên tối thiểu $2 \times$ VRAM (ví dụ VRAM 16GB $\rightarrow$ nâng RAM lên $2 \times 16\text{GB} = 32\text{GB}$).
2. **Khắc phục Lỗi Giả Lập Android:**
   - Nâng cấp CPU lên dòng đa nhân ($\ge 8-12$ cores) và RAM lên tối thiểu 32GB - 64GB; hoán đổi GPU đắt tiền xuống dòng GPU tầm trung vừa đủ (VRAM 6-8GB) để giải phóng ngân sách cho CPU và RAM.
3. **Khắc phục Lỗi Video Editing (QuickSync):**
   - Đổi CPU Intel đuôi F sang dòng Non-F (như i5-13400/i5-14400) để kích hoạt iGPU Intel QuickSync.
4. **Sửa lỗi Tương thích Khe cắm RAM (DDR4 vs DDR5):**
   - Tự động hoán đổi thanh RAM tương thích chuẩn với Mainboard (nếu Mainboard DDR4 thì RAM chuyển về $2 \times$ DDR4 chuẩn CSDL như `2 x Apacer DDR4 16G 3200 NOX RGB WHITE`).
5. **Sửa lỗi Nghẽn CPU & Phân khúc Tản nhiệt Tier 3:**
   - Với dàn máy phân khúc cao ($\ge 35\text{ triệu}$): Tuyệt đối KHÔNG hạ CPU xuống dòng 6 nhân (i5-14400F). Giữ vững CPU đa nhân cao cấp (**Intel Core i7-14700KF / Ryzen 9 7900X**) và nâng cấp lên Tản nhiệt nước AIO 360mm cùng vỏ Case airflow rộng rãi.
   - Chỉ ở phân khúc tầm trung/thấp ($< 25\text{ triệu}$) và chạm trần ngân sách mới hạ CPU dòng K xuống dòng thường (i5-13400F/i5-14400F) để bù tiền cho Mainboard VRM và tản khí tháp đôi.
6. **Khắc phục lỗi RAM Đơn (Single-Channel):**
   - Tự động chuyển đổi thành cặp 2 thanh RAM giống nhau và nhân đôi đơn giá tương ứng.
7. **Bảo đảm Tính Nhất quán & Neo CSDL 100% (Grounding in Knowledge Graph):**
   - Trích xuất và thay thế các giá tiền ảo giác ngoài thị trường bằng đơn giá niêm yết thực tế trong kho Neo4j. Tính tổng số học chính xác từng dòng cho dòng TỔNG CỘNG.

---

### 5.3. Logic Bộ Nhớ Đa Lượt & Xử Lý Đại Từ Ngữ Cảnh (`src/agents/memory.py`)

Hệ thống cài đặt lớp [`AgentMemory`](file:///d:/KLTN/graph_RAG_multi_agent/src/agents/memory.py) với các cơ chế:
1. **Quản lý Bộ nhớ theo Session ID:** Lưu trữ lịch sử hội thoại riêng biệt cho từng người dùng (`session_id`).
2. **Theo dõi Linh kiện Gần nhất (`recent_components`):** Tự động phát hiện và trích xuất các mã linh kiện vừa được nhắc đến trong 2 lượt thoại gần nhất.
3. **Giải quyết Đại từ Ngữ cảnh (Context Pronoun Resolution):** Khi người dùng đặt các câu hỏi ngắn mang tính kế thừa như:
   - *"Con này có đi được với i5-13400F không?"*
   - *"So sánh card đó với RTX 4060"*
   - *"Cấu hình trên có nguồn đủ gánh không?"*
   - Router tự động trích xuất các linh kiện từ `recent_components` truyền vào câu truy vấn hiện tại để phân tích chính xác mà không yêu cầu khách hàng phải gõ lại tên sản phẩm.

---

### 5.4. Quy Chuẩn Trình Bày Phản Hồi & Văn Phong Tư Vấn (Response Formatting Standards)

Để đảm bảo trải nghiệm khách hàng ở mức cao cấp nhất, hệ thống chuẩn hóa văn phong và khuôn mẫu (template) phản hồi cho từng tình huống:

#### 5.4.1. Quy chuẩn Bảng Cấu Hình 8 Linh Kiện (Markdown Table Standards):
- **Cấu trúc cột bắt buộc:**
  `| STT | Linh kiện | Tên sản phẩm chính xác (Neo4j) | Thông số then chốt | SL | Đơn giá (VND) | Thành tiền (VND) |`
- **Quy tắc hiển thị:**
  1. Tên sản phẩm phải là tên định danh thực tế trong kho Neo4j, không dùng tên chung chung.
  2. Mainboard: Luôn chỉ rõ chipset, chuẩn RAM (DDR4/DDR5), form factor và giáp tản nhiệt VRM.
  3. CPU: Ghi rõ số nhân, số luồng và xung nhịp boost.
  4. RAM: Nếu chạy kênh đôi (Dual-Channel), ghi rõ `2 x [Tên thanh RAM]`, số lượng `2`, đơn giá 1 thanh và thành tiền nhân đôi.
  5. Dòng `TỔNG CỘNG`: Phải khớp số học 100% với tổng các dòng thành tiền phía trên.

#### 5.4.2. Mẫu Phản Hồi Tư Vấn Cấu Hình Trọn Bộ (Full PC Recommendation Template):
```markdown
Xin chào bạn! Dưới đây là phân tích và cấu hình tối ưu chi phí cho nhu cầu [Tóm tắt nhu cầu & Ngân sách]:

### 1. Phân Tích Kỹ Thuật & Định Lượng Tác Vụ
- **Nhu cầu chính:** [Gaming / AI / Giả lập / Đồ họa / Văn phòng]
- **Ngưỡng sàn đề xuất:** CPU tối thiểu [X] nhân, RAM tối thiểu [Y]GB kênh đôi, GPU [Z]GB VRAM.
- **Trọng số phân bổ:** CPU ([A]%), GPU ([B]%), Nền tảng linh kiện phụ ([C]%).

### 2. Bảng Cấu Hình Chi Tiết (8 Linh Kiện Chuẩn CSDL)
| STT | Linh kiện | Tên sản phẩm chính xác | Thông số then chốt | SL | Đơn giá (VND) | Thành tiền (VND) |
| :---: | :--- | :--- | :--- | :---: | ---: | ---: |
| 1 | Bo mạch chủ | [Tên Mainboard Neo4j] | [Chipset, Socket, DDR4/5, VRM] | 1 | ... | ... |
| 2 | Bộ vi xử lý | [Tên CPU Neo4j] | [Số Cores/Threads, Boost Clock] | 1 | ... | ... |
| 3 | Bộ nhớ RAM | 2 x [Tên RAM Neo4j] | [Bus Speed, Dual-Channel] | 2 | ... | ... |
| 4 | Card đồ họa | [Tên GPU Neo4j] | [VRAM, Kiến trúc, Cổng xuất] | 1 | ... | ... |
| 5 | Ổ cứng SSD | [Tên SSD Neo4j] | [NVMe PCIe, Tốc độ R/W] | 1 | ... | ... |
| 6 | Nguồn máy tính | [Tên PSU Neo4j] | [Công suất thực, Chuẩn 80 Plus] | 1 | ... | ... |
| 7 | Tản nhiệt | [Tên Cooler Neo4j] | [Tháp khí / AIO, TDP hỗ trợ] | 1 | ... | ... |
| 8 | Vỏ máy tính | [Tên Case Neo4j] | [Airflow thoáng mát, Kích thước] | 1 | ... | ... |
| | **TỔNG CỘNG** | | | | | **[Tổng chính xác] VND** |

### 3. Đánh Giá & Điểm Nhấn Kỹ Thuật
- **CPU & Mainboard:** [Lý do chọn, độ ổn định dàn phase VRM]
- **Card đồ họa (GPU):** [Hiệu năng khung hình FPS thực tế hoặc khả năng tải VRAM/CUDA]
- **Bộ nhớ & Lưu trữ:** [Lợi thế RAM Dual-Channel và tốc độ đọc ghi SSD]
- **Nguồn điện & Tản nhiệt:** [Độ an toàn Headroom công suất và nhiệt độ duy trì ổn định]

### 4. Tiềm Năng Nâng Cấp Trong 2–3 Năm Tới
- [Khả năng gắn thêm RAM, nâng cấp GPU, gắn thêm ổ cứng M.2]
```

#### 5.4.3. Mẫu Phản Hồi Hỏi Làm Rõ Trước (Clarification First Template):
Áp dụng khi câu hỏi quá ngắn hoặc mơ hồ:
```markdown
Dạ chào bạn! Để tư vấn chính xác và tối ưu chi phí nhất cho dàn PC phù hợp với bạn, bạn vui lòng chia sẻ thêm một vài thông tin nhé:

1. 💰 **Mức ngân sách dự kiến** của bạn là bao nhiêu (ví dụ: 10 triệu, 15 triệu, 25 triệu...)?
2. 🎯 **Mục đích sử dụng chính** của bạn là gì (Chơi game gì, làm đồ họa 2D/3D, dựng phim, chạy giả lập bao nhiêu tab, hay học AI/Deep Learning)?
3. 🖥️ **Bạn đã có sẵn màn hình và phụ kiện** (chuột, bàn phím) chưa, hay ngân sách trên cần bao gồm trọn bộ cả màn hình?

Sau khi có các thông tin này, mình sẽ lên cấu hình chi tiết chuẩn từng linh kiện và tối ưu hiệu năng/giá thành tốt nhất cho bạn!
```

#### 5.4.4. Mẫu Phản Hồi Từ Chối Ngoài Phạm Vi (Out-of-Scope Guardrail Template):
Áp dụng khi người dùng hỏi các chủ đề phi công nghệ:
```markdown
Xin chào bạn! Tôi là trợ lý ảo chuyên tư vấn cấu hình, phần cứng và kỹ thuật máy tính (PC Advisor).

Chủ đề bạn vừa hỏi nằm ngoài phạm vi chuyên môn của tôi. Tôi chỉ có thể hỗ trợ tốt nhất các vấn đề liên quan đến:
- Tư vấn xây dựng cấu hình PC theo ngân sách và nhu cầu (Gaming, Đồ họa, AI, Giả lập, Văn phòng).
- Kiểm tra độ tương thích giữa các linh kiện phần cứng (CPU, Mainboard, RAM, GPU, Nguồn).
- So sánh hiệu năng và tư vấn nâng cấp linh kiện máy tính.
- Hướng dẫn chẩn đoán và khắc phục sự cố phần cứng PC.

Nếu bạn có bất kỳ thắc mắc nào về máy tính hoặc linh kiện, xin vui lòng cho tôi biết nhé!
```

#### 5.4.5. Mẫu Phản Hồi So Sánh Đối Đầu & Single Pick Decision Template:
```markdown
### ⚖️ So Sánh Trực Diện: [Linh kiện A] vs [Linh kiện B]

| Tiêu chí | [Linh kiện A] | [Linh kiện B] | Đánh giá chênh lệch |
| :--- | :--- | :--- | :--- |
| Thông số cốt lõi | ... | ... | ... |
| Hiệu năng thực tế | ... | ... | ... |
| Mức tiêu thụ điện / Nhiệt độ | ... | ... | ... |
| Giá niêm yết | [Giá A] VND | [Giá B] VND | ... |
| Tỷ lệ Hiệu năng / Giá (P/P) | ... | ... | ... |

### 🎯 Phán Quyết Dứt Khoát (Single Pick Decision):
👉 **LỰA CHỌN TỐI ƯU:** **[Tên linh kiện chiến thắng]**
- **Lý do kỹ thuật then chốt:** [Trình bày rõ 2-3 điểm vượt trội về hiệu năng, công nghệ mới, hoặc mức giá chênh lệch không đáng để đánh đổi].
```

#### 5.4.6. Mẫu Phản Hồi Tư Vấn Nâng Cấp Lẻ (Upgrade Consultation Template):
```markdown
### 🚀 Tư Vấn Nâng Cấp: [Linh kiện cần nâng cấp]

1. **Khảo sát cấu hình hiện tại:** [Đánh giá CPU/Main/Nguồn cũ của khách].
2. **Kiểm tra rào cản tương thích & Nghẽn cổ chai:**
   - Socket bo mạch chủ: [Có gắn vừa không?]
   - Công suất nguồn (PSU): [Nguồn cũ có đủ tải không?]
   - Nguy cơ nghẽn CPU: [CPU cũ có gánh được GPU mới không?]
3. **Đề xuất nâng cấp tối ưu trong tầm giá:**
   - 🥇 **Lựa chọn số 1:** [Tên linh kiện đề xuất] — Giá: [Giá niêm yết] VND
   - **Ưu điểm:** [Mức tăng hiệu năng cụ thể, % cải thiện FPS].
```

#### 5.4.7. Mẫu Phản Hồi Hướng Dẫn Khắc Phục Sự Cố (Troubleshooting 3-Step Guide Template):
```markdown
### 🛠️ Cẩm Nang Chẩn Đoán Sự Cố: [Tên hiện tượng / Mã lỗi]

#### Bước 1: Xác Định Nguyên Nhân Khả Dĩ
- [Nguyên nhân phổ biến nhất: lỏng chân RAM, chân nguồn phụ GPU, lỗi driver, v.v.]

#### Bước 2: Hướng Dẫn Thao Tác Xử Lý An Toàn Tại Nhà
1. Ngắt hoàn toàn dây nguồn và xả điện tĩnh.
2. [Thao tác vệ sinh chân đồng RAM / tháo pin CMOS / cắm lại cáp tín hiệu].
3. Quan sát đèn Debug LED trên mainboard (nếu có): Đèn đỏ ở vị trí nào (CPU/DRAM/VGA/BOOT).

#### Bước 3: Hướng Xử Lý Tiếp Theo
- Nếu vẫn không khắc phục được sau 2 bước trên, bạn hãy mang linh kiện qua chi nhánh gần nhất để được kỹ thuật viên hỗ trợ kiểm tra và áp dụng chính sách bảo hành 1 đổi 1 trong 30 ngày!
```

---

## 🛠️ 6. Hướng dẫn Cài đặt, Khởi chạy & Kiểm thử Tự động

### 6.1. Yêu cầu Tiên quyết
- **Python:** Phiên bản 3.10 trở lên.
- **Neo4j Database:** Phiên bản 5.x (Chạy cục bộ qua Docker hoặc Neo4j Desktop với Bolt port 7687).
- **API Key:** Khóa API của Google Gemini (`gemini-1.5-flash` / `gemini-1.5-pro`) hoặc OpenAI.

### 6.2. Cấu hình Biến Môi trường
Tạo file `.env` tại thư mục gốc của dự án:
```env
# Kết nối Cơ sở dữ liệu Đồ thị Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_secure_password

# Cấu hình Mô hình Ngôn ngữ Lớn (LLM)
OPENAI_API_KEY=your_gemini_or_openai_api_key
OPENAI_MODEL_NAME=gemini-1.5-flash
```

### 6.3. Cài đặt Gói Thư viện
```bash
pip install -r requirements.txt
```

### 6.4. Khởi chạy Ứng dụng
Khởi chạy máy chủ FastAPI với chế độ tự động tải lại (hot-reload):
```bash
uvicorn src.main:app --reload --port 8000
```
- **Giao diện Chat Web UI:** Mở trình duyệt và truy cập `http://localhost:8000/`
- **Tài liệu Swagger API Interactive:** Truy cập `http://localhost:8000/docs`

### 6.5. Chạy Toàn bộ Bộ Kiểm thử Tự động (Regression Test Suites)

Hệ thống được trang bị bộ kiểm thử hồi quy tự động toàn diện với hơn 121 tests:

```bash
# 1. Kiểm thử 3 Trường hợp Chuyên biệt (Giả lập Android, AI/LLM, 2D/3D & QuickSync)
python -m unittest tests/test_specialized_workloads.py

# 2. Kiểm thử Bộ nhớ đa lượt thoại & Quyết định Single Pick
python -m unittest tests/test_multi_turn_memory.py

# 3. Kiểm thử Điều phối Hybrid Orchestrator (11 intents Fast Lane + CrewAI)
python -m unittest tests/test_hybrid_orchestrator.py

# 4. Kiểm thử Toàn bộ 52 kịch bản Nâng cấp, So sánh & Chẩn đoán
python -m unittest tests/test_all_scenarios.py

# 5. Kiểm thử Toàn diện Luồng E2E Đề xuất Cấu hình qua Neo4j (55 tests)
python -m unittest tests/test_pipeline_e2e.py

# 6. Kiểm thử Các Ràng buộc Tương thích Phần cứng Đồ thị
python -m unittest tests/test_compatibility.py

# 7. Kiểm thử 15 Nguyên lý Tư vấn & Cân bằng Cấu hình
python -m unittest tests/test_recommendation_logic.py
```

---

## 🎯 7. Ví dụ Trực Quan: Các Vòng Lặp Xử Lý Hoàn Chỉnh

### Ví dụ 1: Tư Vấn Dàn Máy Gaming Kết Hợp Livestream OBS (Hybrid Workload)

**Yêu cầu của khách hàng:**  
> *"Tôi có ngân sách 20 triệu, cần build PC vừa chơi game vừa livestream OBS mượt mà."*

1. **Giai đoạn 1 — Triage Router (`node_triage_router`):**
   - Nhận diện intent: `deep_consultation`.
   - Điều hướng yêu cầu vào luồng Deep Lane `node_crewai_deep_consultation_handler`.
2. **Giai đoạn 2 — Bóc tách Workload (`WorkloadAnalyzer`):**
   - `budget_vnd`: 20.000.000 VND (Phân khúc tầm trung).
   - `workload_type`: `gaming` kết hợp tác vụ thứ cấp `streaming` (Hybrid Workload).
   - `bottleneck_vulnerability`: `ram_capacity` và `cpu_multi_core`.
   - `dynamic_adequacy_floor`: CPU tối thiểu 8 nhân 16 luồng, RAM tối thiểu 32GB Dual-Channel, GPU ưu tiên hỗ trợ phần cứng NVENC (NVIDIA), PSU $\ge 650\text{W}$.
3. **Giai đoạn 3 — Tranh biện Độc lập (Proposer A vs Proposer B):**
   - **Proposer A (Raw Performance):** Đề xuất CPU i5-14600K + GPU RTX 4060 + Mainboard H610M + 1 thanh RAM 16GB + Tản khí AIGO ICE200 + Nguồn 550W. Tổng giá: ~19.800.000 VND.
   - **Proposer B (Value P/P):** Đề xuất CPU i5-13400F + GPU RTX 4060 + Mainboard B760M + 2 x 16GB RAM (32GB) + Tản khí Hyper 620S + Nguồn 650W Bronze. Tổng giá: ~18.900.000 VND.
4. **Giai đoạn 4 — Kiểm toán Độc lập (Critic Auditor):**
   - Đánh giá Bộ A:
     + 🔴 **CRITICAL:** CPU i5-14600K (PL2 > 180W) dùng tản nhiệt mini AIGO ICE200 chắc chắn gây Thermal Throttling.
     + 🔴 **CRITICAL:** Bo mạch chủ H610M không có tản nhiệt VRM sẽ bị quá nhiệt khi gánh i5-14600K tải nặng.
     + 🔴 **CRITICAL:** Cấu hình Livestream chỉ trang bị 1 thanh RAM 16GB (Single-Channel) gây nghẽn RAM và tụt FPS nghiêm trọng khi vừa bật OBS vừa chơi game.
     + 🟡 **WARNING:** Nguồn 550W có headroom thấp hơn 20%.
   - Đánh giá Bộ B:
     + 🟢 **PASS:** Cấu hình đạt chuẩn mượt mà, CPU 10 nhân mát mẻ (65W), Main B760M tản VRM tốt, 32GB RAM Dual-Channel và Nguồn 650W chuẩn an toàn.
5. **Giai đoạn 5 — Phán quyết & Tự động Khắc phục (Refiner Arbiter):**
   - Áp dụng **Quy tắc Tự động Sửa lỗi (Auto-Remediation):** Đồng thuận với phản biện của Critic, loại bỏ phương án quá nhiệt của Bộ A, phán quyết lựa chọn Bộ B làm khung nền tảng.
   - Kiểm tra đối chiếu 100% tên và giá niêm yết trong Neo4j.
   - Bảng 8 linh kiện chuẩn được thiết lập hoàn chỉnh.
6. **Giai đoạn 6 — Đồng bộ Số học (`_reconcile_markdown_prices`):**
   - Tính tổng giá trị 8 linh kiện: $18.940.000\text{ VND}$. Cập nhật dòng `TỔNG CỘNG` khớp số học tuyệt đối.
7. **Giai đoạn 7 — Trả kết quả & Render Web Client:**
   - Trả lời qua giao diện Web UI, render thành bảng Markdown đẹp mắt, chuẩn font Inter và container cuộn độc lập.

---

### Ví dụ 2: Tư Vấn Dàn Máy Chuyên Biệt AI / Deep Learning & Huấn Luyện Mô Hình

**Yêu cầu của khách hàng:**  
> *"Tư vấn giúp mình dàn máy khoảng 30 - 35 triệu chuyên để học Deep Learning và chạy suy luận Stable Diffusion/LLM."*

1. **Bóc tách Tác vụ (`WorkloadAnalyzer`):**
   - Nhận diện ứng dụng AI: `deep_learning`, `stable_diffusion`, `llm`.
   - **Ràng buộc cứng:** `require_nvidia = True`, `min_vram_gb = 16`, `min_ram_ratio = 2.0` (RAM hệ thống $\ge 32\text{GB}$).
2. **Tranh biện & Kiểm toán (Debate & Audit):**
   - Nếu một phương án đưa ra GPU AMD RX 7800 XT (16GB VRAM) vì giá rẻ $\rightarrow$ Critic lập tức gắn cờ 🔴 `[AI GPU VENDOR]`: Bắt buộc dùng NVIDIA do các framework PyTorch/TensorFlow tối ưu CUDA Cores và Tensor Cores.
   - Nếu phương án đưa ra RTX 4060 Ti 16GB nhưng chỉ lắp 16GB RAM hệ thống $\rightarrow$ Critic gắn cờ 🔴 `[AI RAM RATIO]`: Dataset nạp vào bộ nhớ sẽ gây tràn RAM hệ thống.
3. **Phán quyết Refiner:**
   - Hoán đổi sang card đồ họa **NVIDIA RTX 4060 Ti 16GB**.
   - Nâng cấp bộ nhớ lên **32GB RAM Dual-Channel (2 x 16GB)**.
   - Trang bị nguồn **750W 80 Plus Gold** chịu tải nặng liên tục trong nhiều giờ train model.

---

### Ví dụ 3: Tư Vấn Dàn Máy Chuyên Biệt Cày Giả Lập Android 25–30 Tab

**Yêu cầu của khách hàng:**  
> *"Mình cần dàn PC cày giả lập NoxPlayer và LDPlayer tầm 25 đến 30 tab, tài chính khoảng 25 triệu."*

1. **Bóc tách Tác vụ (`WorkloadAnalyzer`):**
   - Nhận diện ứng dụng: `nox`, `ldplayer` và bóc tách định lượng: 25–30 tab.
   - **Công thức định lượng sàn:**
     + CPU $\ge 12-16$ nhân (AMD Ryzen 9 hoặc Intel Core i7).
     + RAM $\ge 64\text{GB}$ (chạy 4 khe RAM hoặc $2 \times 32\text{GB}$).
     + GPU: Card tầm trung VRAM 8–12GB (như RTX 3060 12GB), giới hạn ngân sách GPU $\le 25\%$.
2. **Kiểm toán Critic:**
   - Ngăn chặn triệt để phương án dồn tiền mua RTX 4070 đắt tiền nhưng lại hạ CPU xuống 6 nhân và RAM 16GB (gây sập giả lập hoặc giật lag đơ máy từ tab thứ 8).
3. **Phán quyết Refiner:**
   - Lựa chọn CPU **AMD Ryzen 9** hoặc **Core i7** (nhiều nhân thực xử lý đồng thời 25 luồng máy ảo).
   - Trang bị **64GB RAM**, bo mạch chủ 4 khe nâng cấp được lên 128GB.
   - Ổ cứng SSD **NVMe 1TB có chỉ số IOPS ngẫu nhiên cao và TBW lớn** để chịu chu kỳ ghi cache liên tục từ hàng chục máy ảo.

