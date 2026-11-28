"""
Script: embed_reviews_to_neo4j.py
====================================
Sinh vector embedding từ các trường review của 8 loại linh kiện PC
và nạp embedding vào thuộc tính `embedding` của từng node trên Neo4j.
Sau đó tạo Vector Index cho tất cả 8 label trên Neo4j 5.x.

Hỗ trợ:
  - Gemini (text-embedding-004, 768 chiều)  -> nếu GEMINI_API_KEY hoặc GOOGLE_API_KEY có trong .env
  - Gemini qua OpenAI-compat endpoint       -> nếu OPENAI_API_KEY bắt đầu bằng "AQ."
  - OpenAI (text-embedding-3-small, 1536 chiều) -> nếu OPENAI_API_KEY bắt đầu bằng "sk-"

Cách chạy:
  python scripts/embed_reviews_to_neo4j.py
"""

import os
import sys
import time
import traceback
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Đảm bảo UTF-8 trên Windows console
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# Load biến môi trường từ .env
# ---------------------------------------------------------------------------
from dotenv import load_dotenv

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_ROOT, ".env"))

# ---------------------------------------------------------------------------
# Thêm src/ vào sys.path để import từ src/database/connection.py
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(_ROOT, "src"))

# ===========================================================================
# CẤU HÌNH
# ===========================================================================

LABELS = ["Cooler", "Case", "GPU", "CPU", "Mainboard", "RAM", "Storage", "PSU"]

# Gemini free tier: 100 embed requests/phút -> batch nhỏ + delay đủ dài
BATCH_SIZE = 5          # Số node mỗi batch (mỗi batch = 1 API call)
BATCH_DELAY_SEC = 35.0  # Chờ 35s giữa các batch (an toàn < 100 req/phút)
MAX_RETRIES = 4
RETRY_DELAY_SEC = 30.0  # Chờ 30s khi gặp 429 (theo gợi ý retryDelay của API)


# ===========================================================================
# PHÁT HIỆN VÀ KHỞI TẠO EMBEDDING CLIENT
# ===========================================================================

def _detect_api_provider() -> str:
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY", "")

    if gemini_key:
        return "gemini_native"
    if openai_key.startswith("AQ."):
        return "gemini_openai_compat"
    if openai_key.startswith("sk-"):
        return "openai"
    raise EnvironmentError(
        "Không tìm thấy API key hợp lệ!\n"
        "Cần: GEMINI_API_KEY, GOOGLE_API_KEY hoặc OPENAI_API_KEY"
    )


class EmbeddingClient:
    def __init__(self):
        self.provider = _detect_api_provider()
        self.dimension: int = 768
        self._client = None
        self._model_name: str = ""

        if self.provider == "gemini_native":
            self._init_gemini_native()
        elif self.provider == "gemini_openai_compat":
            self._init_gemini_openai_compat()
        elif self.provider == "openai":
            self._init_openai()

        print(f"[EmbeddingClient] Provider : {self.provider}")
        print(f"[EmbeddingClient] Model    : {self._model_name}")
        print(f"[EmbeddingClient] Dimension: {self.dimension}")

    def _init_gemini_native(self):
        try:
            import google.generativeai as genai
            api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            genai.configure(api_key=api_key)
            self._client = genai
            self._model_name = "models/text-embedding-004"
            self.dimension = 768
        except ImportError:
            raise ImportError("pip install google-generativeai")

    def _init_gemini_openai_compat(self):
        try:
            from openai import OpenAI
            openai_key = os.getenv("OPENAI_API_KEY", "")
            self._client = OpenAI(
                api_key=openai_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
            )
            # Model embedding có sẵn trên OpenAI-compat endpoint của Gemini:
            #   models/gemini-embedding-001   -> 768 chiều
            #   models/gemini-embedding-2     -> 3072 chiều
            self._model_name = "models/gemini-embedding-001"
            self.dimension = 768
        except ImportError:
            raise ImportError("pip install openai")

    def _init_openai(self):
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            self._model_name = "text-embedding-3-small"
            self.dimension = 1536
        except ImportError:
            raise ImportError("pip install openai")

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                if self.provider == "gemini_native":
                    return self._embed_gemini_native(texts)
                else:
                    return self._embed_openai_sdk(texts)
            except Exception as e:
                err_str = str(e)
                if attempt < MAX_RETRIES and ("429" in err_str or "rate" in err_str.lower() or "quota" in err_str.lower()):
                    wait = RETRY_DELAY_SEC * attempt
                    print(f"\n  [Retry {attempt}/{MAX_RETRIES}] Rate limit, chờ {wait:.0f}s...")
                    time.sleep(wait)
                else:
                    raise

    def _embed_gemini_native(self, texts: List[str]) -> List[List[float]]:
        import google.generativeai as genai
        results = []
        for text in texts:
            resp = genai.embed_content(
                model=self._model_name,
                content=text,
                task_type="RETRIEVAL_DOCUMENT"
            )
            results.append(resp["embedding"])
        return results

    def _embed_openai_sdk(self, texts: List[str]) -> List[List[float]]:
        response = self._client.embeddings.create(
            model=self._model_name,
            input=texts,
        )
        # Gemini OpenAI-compat có thể trả về x.index = None -> sort an toàn
        sorted_data = sorted(response.data, key=lambda x: (x.index if x.index is not None else 0))
        return [item.embedding for item in sorted_data]


# ===========================================================================
# KẾT NỐI NEO4J
# ===========================================================================

def get_neo4j_driver():
    try:
        from database.connection import neo4j_db
        print("[Neo4j] Dùng Neo4jConnection singleton từ src/database/connection.py")
        return neo4j_db
    except Exception as e:
        print(f"[Neo4j] Import Neo4jConnection thất bại: {e}")
        print("[Neo4j] Khởi tạo driver trực tiếp...")
        from neo4j import GraphDatabase
        uri      = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        username = os.getenv("NEO4J_USERNAME", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "")
        driver   = GraphDatabase.driver(uri, auth=(username, password))
        driver.verify_connectivity()
        print(f"[Neo4j] Kết nối thành công tới {uri}")
        return driver


class DirectNeo4jWrapper:
    def __init__(self, driver):
        self._driver = driver

    def execute_query(self, query: str, parameters: Optional[Dict] = None) -> List[Dict]:
        with self._driver.session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]

    def close(self):
        self._driver.close()


# ===========================================================================
# XÂY DỰNG TEXT CHUNK
# ===========================================================================

def build_text_chunk(record: Dict[str, Any]) -> str:
    name      = record.get("name") or record.get("model") or ""
    review    = record.get("review_summary") or ""
    pros      = record.get("pros") or ""
    cons      = record.get("cons") or ""
    thermals  = record.get("thermals") or ""
    pairing   = record.get("pairing_advice") or ""
    benchmark = record.get("benchmark") or ""
    verdict   = record.get("verdict") or ""

    parts = [name]
    if review:
        parts.append(f"Đánh giá: {review}")
    if pros:
        parts.append(f"Ưu điểm: {pros}")
    if cons:
        parts.append(f"Nhược điểm: {cons}")
    if thermals:
        parts.append(f"Vận hành nhiệt/điện: {thermals}")
    if pairing:
        parts.append(f"Khuyên dùng: {pairing}")
    if benchmark:
        parts.append(f"Benchmark: {benchmark}")
    if verdict:
        parts.append(f"Kết luận: {verdict}")

    return ". ".join(p for p in parts if p).strip()


# ===========================================================================
# TRUY VẤN VÀ CẬP NHẬT NEO4J
# ===========================================================================

QUERY_TEMPLATE = """
MATCH (n:{label})
RETURN
    elementId(n)                          AS node_id,
    n.id                                  AS id,
    n.ten_san_pham                        AS ten_san_pham,
    n.name                                AS name,
    n.model                               AS model,
    n.review_summary                      AS review_summary,
    n.professional_pros                   AS pros,
    n.technical_cons                      AS cons,
    n.thermals_and_power_efficiency       AS thermals,
    n.compatibility_and_pairing_advice    AS pairing_advice,
    n.performance_benchmark_analysis      AS benchmark,
    n.expert_verdict                      AS verdict
ORDER BY n.id
"""

UPDATE_QUERY = """
UNWIND $batch_data AS item
MATCH (n)
WHERE elementId(n) = item.node_id
SET n.embedding = item.embedding
"""


def fetch_nodes(db, label: str) -> List[Dict[str, Any]]:
    return db.execute_query(QUERY_TEMPLATE.format(label=label))


def update_embeddings(db, batch_data: List[Dict[str, Any]]):
    db.execute_query(UPDATE_QUERY, {"batch_data": batch_data})


# ===========================================================================
# XỬ LÝ TỪNG NHÃN
# ===========================================================================

def process_label(label: str, db, embed_client: EmbeddingClient) -> Dict[str, int]:
    print(f"\n{'='*60}")
    print(f"[{label}] Bắt đầu xử lý...")

    nodes   = fetch_nodes(db, label)
    total   = len(nodes)
    print(f"[{label}] Tìm thấy {total} node")

    if total == 0:
        return {"total": 0, "success": 0, "skipped": 0, "error": 0}

    success = skipped = error = 0

    for batch_start in range(0, total, BATCH_SIZE):
        batch_nodes = nodes[batch_start: batch_start + BATCH_SIZE]
        batch_end   = batch_start + len(batch_nodes)

        print(f"  [{label}] Batch {batch_start + 1}-{batch_end}/{total}...", end=" ", flush=True)

        texts    = []
        node_ids = []
        for node in batch_nodes:
            chunk = build_text_chunk(node)
            if not chunk:
                print(f"\n  [WARN] node_id={node.get('node_id')} không có text, bỏ qua.")
                skipped += 1
                continue
            texts.append(chunk)
            node_ids.append(node["node_id"])

        if not texts:
            print("(không có text, skip batch)")
            continue

        try:
            embeddings = embed_client.embed_batch(texts)
        except Exception as e:
            print(f"\n  [ERROR] Sinh embedding thất bại: {e}")
            traceback.print_exc()
            error += len(texts)
            continue

        batch_data = [
            {"node_id": nid, "embedding": emb}
            for nid, emb in zip(node_ids, embeddings)
        ]

        try:
            update_embeddings(db, batch_data)
            success += len(batch_data)
            print(f"OK ({len(batch_data)} node)")
        except Exception as e:
            print(f"\n  [ERROR] Cập nhật Neo4j thất bại: {e}")
            traceback.print_exc()
            error += len(batch_data)

        if batch_end < total:
            time.sleep(BATCH_DELAY_SEC)

    print(f"[{label}] Xong: success={success}, skipped={skipped}, error={error}")
    return {"total": total, "success": success, "skipped": skipped, "error": error}


# ===========================================================================
# TẠO VECTOR INDEX
# ===========================================================================

VECTOR_INDEX_CONFIGS = [
    ("cooler_review_index",    "Cooler",    "c",  "c.embedding"),
    ("case_review_index",      "Case",      "cs", "cs.embedding"),
    ("gpu_review_index",       "GPU",       "g",  "g.embedding"),
    ("cpu_review_index",       "CPU",       "cp", "cp.embedding"),
    ("mainboard_review_index", "Mainboard", "m",  "m.embedding"),
    ("ram_review_index",       "RAM",       "r",  "r.embedding"),
    ("storage_review_index",   "Storage",   "s",  "s.embedding"),
    ("psu_review_index",       "PSU",       "p",  "p.embedding"),
]


def create_vector_indexes(db, dimension: int):
    print(f"\n{'='*60}")
    print(f"[VectorIndex] Tạo vector index (dimension={dimension})...")

    for idx_name, label, var, prop in VECTOR_INDEX_CONFIGS:
        cypher = (
            f"CREATE VECTOR INDEX {idx_name} IF NOT EXISTS\n"
            f"FOR ({var}:{label}) ON ({prop})\n"
            f"OPTIONS {{indexConfig: {{`vector.dimensions`: {dimension}, "
            f"`vector.similarity_function`: 'cosine'}}}}"
        )
        try:
            db.execute_query(cypher)
            print(f"  [OK] {idx_name}  ({label})")
        except Exception as e:
            err = str(e)
            if "already exists" in err.lower() or "equivalent" in err.lower():
                print(f"  [~~] {idx_name}  (đã tồn tại)")
            else:
                print(f"  [!!] {idx_name}  LỖI: {e}")


def verify_indexes(db):
    try:
        rows = db.execute_query(
            "SHOW INDEXES YIELD name, type, labelsOrTypes, properties, state "
            "WHERE type = 'VECTOR' RETURN name, labelsOrTypes, properties, state"
        )
        if rows:
            print("\n[VectorIndex] Danh sách vector index hiện có:")
            for row in rows:
                print(f"  - {str(row.get('name')):30s}  "
                      f"labels={row.get('labelsOrTypes')}  "
                      f"state={row.get('state')}")
        else:
            print("[VectorIndex] Chưa có vector index nào.")
    except Exception as e:
        print(f"[VectorIndex] Không thể liệt kê index: {e}")


# ===========================================================================
# MAIN
# ===========================================================================

def main():
    print("=" * 60)
    print("  EMBED REVIEWS -> NEO4J  (graph_RAG_multi_agent)")
    print("=" * 60)

    # Step 1: Kết nối Neo4j
    print("\n[Step 1] Khởi tạo kết nối Neo4j...")
    try:
        _db_raw = get_neo4j_driver()
        from neo4j import Driver as _Neo4jDriver
        if isinstance(_db_raw, _Neo4jDriver):
            db = DirectNeo4jWrapper(_db_raw)
        else:
            db = _db_raw
    except Exception as e:
        print(f"[FATAL] Không kết nối được Neo4j: {e}")
        traceback.print_exc()
        sys.exit(1)

    # Step 2: Khởi tạo Embedding Client
    print("\n[Step 2] Khởi tạo Embedding Client...")
    try:
        embed_client = EmbeddingClient()
    except Exception as e:
        print(f"[FATAL] Không khởi tạo được EmbeddingClient: {e}")
        traceback.print_exc()
        sys.exit(1)

    # Step 3: Test embedding
    print("\n[Step 3] Test embedding mẫu...")
    try:
        sample_emb = embed_client.embed_batch(["Kiểm tra embedding thử nghiệm."])
        assert len(sample_emb) == 1
        actual_dim = len(sample_emb[0])
        print(f"  -> Vector length = {actual_dim}")
        if actual_dim != embed_client.dimension:
            print(f"  [WARN] Dimension thực tế ({actual_dim}) != dự kiến ({embed_client.dimension}), cập nhật...")
            embed_client.dimension = actual_dim
    except Exception as e:
        print(f"[FATAL] Test embedding thất bại: {e}")
        traceback.print_exc()
        sys.exit(1)

    # Step 4: Nạp embedding cho từng nhãn
    print(f"\n[Step 4] Nạp embedding cho {len(LABELS)} nhãn linh kiện...")
    t_start = time.time()
    grand   = {"total": 0, "success": 0, "skipped": 0, "error": 0}

    for label in LABELS:
        stats = process_label(label, db, embed_client)
        for k in grand:
            grand[k] += stats[k]

    t_elapsed = time.time() - t_start

    print(f"\n{'='*60}")
    print("[Tổng kết nạp embedding]")
    print(f"  Tổng node  : {grand['total']}")
    print(f"  Thành công : {grand['success']}")
    print(f"  Bỏ qua     : {grand['skipped']}")
    print(f"  Lỗi        : {grand['error']}")
    print(f"  Thời gian  : {t_elapsed:.1f}s")

    # Step 5: Tạo Vector Index
    print(f"\n[Step 5] Tạo Vector Index...")
    create_vector_indexes(db, embed_client.dimension)

    # Step 6: Xác nhận
    print(f"\n[Step 6] Xác nhận Vector Index...")
    verify_indexes(db)

    print(f"\n{'='*60}")
    print("[DONE] Hoàn thành nạp embedding + tạo vector index!")
    print("=" * 60)


if __name__ == "__main__":
    main()
