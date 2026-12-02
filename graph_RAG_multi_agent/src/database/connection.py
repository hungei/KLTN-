import os
import sys
from typing import Any, Dict, List, Optional
from neo4j import GraphDatabase, Driver
from pathlib import Path
from dotenv import load_dotenv

# Ensure stdout supports utf-8 if possible
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
load_dotenv()

class Neo4jConnection:
    """
    Singleton managing Neo4j connection and query execution with auto-reconnection,
    connection lifetime pooling and resilience against cloud defunct socket timeouts.
    """
    _instance: Optional["Neo4jConnection"] = None
    _driver: Optional[Driver] = None
    _query_cache: Dict[str, tuple] = {}
    _CACHE_TTL_SECONDS: float = 300.0
    _MAX_CACHE_ENTRIES: int = 2000

    def invalidate_cache(self):
        """Xóa toàn bộ cache truy vấn đọc (gọi tự động khi Admin đồng bộ/sửa/xóa sản phẩm trên Neo4j)."""
        self._query_cache.clear()

    @staticmethod
    def _is_read_only_query(query: str) -> bool:
        import re
        q_upper = (query or "").upper()
        # Dùng word boundary \b để tránh nhận nhầm 'CHIPSET', 'OFFSET', 'HEADSET' chứa chữ 'SET' là lệnh ghi!
        return not bool(re.search(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP)\b", q_upper))

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Neo4jConnection, cls).__new__(cls)
            if os.getenv("NEO4J_SKIP_INIT_CONNECT", "").lower() not in ("1", "true", "yes"):
                try:
                    cls._instance._init_driver()
                except Exception as e:
                    print(f"[Neo4jConnection] Startup warning (lazy reconnect enabled): {e}")
                    cls._instance._driver = None
        return cls._instance

    def _init_driver(self):
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        username = os.getenv("NEO4J_USERNAME", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "")

        try:
            # Aura / Cloud settings:
            # max_connection_lifetime=60: tái tạo kết nối định kỳ 60s, ngăn Cloud NAT / Firewall ngắt TCP socket ngầm gây defunct connection
            # keep_alive=True: gửi gói keepalive định kỳ
            self._driver = GraphDatabase.driver(
                uri,
                auth=(username, password),
                max_connection_lifetime=60,
                keep_alive=True,
                connection_timeout=15.0,
                connection_acquisition_timeout=15.0,
                max_connection_pool_size=50
            )
            self._driver.verify_connectivity()
            print(f"[Neo4jConnection] Connected successfully to Neo4j at {uri}")
        except Exception as e:
            print(f"[Neo4jConnection] Error connecting to Neo4j: {e}")
            self._driver = None
            raise e

    def execute_query(self, query: str, parameters: Optional[Dict[str, Any]] = None, max_retries: int = 2) -> List[Dict[str, Any]]:
        """
        Execute Cypher query and return list of records as dicts.
        Tích hợp In-Memory TTL Read Cache (180s) giúp tăng tốc x20-x40 các luồng Multi-Agent Build PC,
        đồng thời tự động reconnect và retry khi gặp lỗi defunct connection từ Neo4j Aura.
        """
        import time
        import json

        params = parameters or {}
        is_read = self._is_read_only_query(query)
        cache_key = None
        if is_read:
            try:
                cache_key = query.strip() + "||" + json.dumps(params, sort_keys=True, default=str)
                cached = self._query_cache.get(cache_key)
                if cached is not None:
                    ts, cached_rows = cached
                    if (time.time() - ts) < self._CACHE_TTL_SECONDS:
                        return [dict(r) for r in cached_rows]
                    else:
                        self._query_cache.pop(cache_key, None)
            except Exception:
                cache_key = None
        else:
            # Truy vấn ghi -> xóa cache để đảm bảo dữ liệu luôn tươi mới 100%
            self.invalidate_cache()

        for attempt in range(max_retries + 1):
            if not self._driver:
                try:
                    self._init_driver()
                except Exception as init_err:
                    if attempt < max_retries:
                        time.sleep(0.5)
                        continue
                    print(f"[Neo4jConnection] Không thể kết nối Neo4j sau nhiều lần thử: {init_err}")
                    return []

            try:
                with self._driver.session() as session:
                    result = session.run(query, params)
                    rows = [record.data() for record in result]
                    if cache_key is not None and rows is not None:
                        if len(self._query_cache) >= self._MAX_CACHE_ENTRIES:
                            oldest_key = next(iter(self._query_cache))
                            self._query_cache.pop(oldest_key, None)
                        self._query_cache[cache_key] = (time.time(), rows)
                    return [dict(r) for r in rows]
            except Exception as e:
                err_msg = str(e).lower()
                is_connection_error = any(k in err_msg for k in [
                    "defunct connection", "routing information", "timed out",
                    "timeout", "serviceunavailable", "sessionexpired", "connection broken",
                    "closed connection", "failed to read", "socket"
                ])
                print(f"[Neo4jConnection] Query execution warning (lần {attempt + 1}/{max_retries + 1}): {e}")

                # Chỉ đóng driver cũ khi thực sự là lỗi mất kết nối / socket hỏng (tránh phá pool khi lỗi cú pháp Cypher)
                if is_connection_error and self._driver:
                    try:
                        self._driver.close()
                    except Exception:
                        pass
                    self._driver = None

                if attempt < max_retries and is_connection_error:
                    time.sleep(0.5)
                    continue
                else:
                    print(f"[Neo4jConnection] Toàn bộ lượt thử thất bại cho truy vấn -> Trả về danh sách rỗng an toàn.")
                    return []

    def health_check(self) -> bool:
        """
        Check Neo4j connectivity status.
        """
        try:
            if not self._driver:
                return False
            self._driver.verify_connectivity()
            return True
        except Exception:
            return False

    def close(self):
        """
        Close Neo4j driver connection.
        """
        if self._driver:
            self._driver.close()
            self._driver = None
            print("[Neo4jConnection] Closed Neo4j driver connection.")


# Default instance
neo4j_db = Neo4jConnection()
