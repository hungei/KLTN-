import os
import sys
from typing import Optional
from pymongo import MongoClient
from dotenv import load_dotenv

# Ensure stdout supports utf-8 if possible
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

load_dotenv()


class MongoConnection:
    """
    Singleton quản lý kết nối MongoDB cho hệ thống Multi-Agent và Conversation Memory.
    Phục vụ lưu trữ lịch sử hội thoại (chat_sessions), ngữ cảnh phiên (turn context) 
    và hồ sơ bộ nhớ người dùng (user_memories) với tốc độ cao và cấu trúc linh hoạt.
    """
    _instance: Optional["MongoConnection"] = None
    _client: Optional[MongoClient] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MongoConnection, cls).__new__(cls)
            cls._instance._init_client()
        return cls._instance

    def _init_client(self):
        uri = os.getenv("MONGO_URI", os.getenv("MONGO_URL", "mongodb://localhost:27017"))
        try:
            self._client = MongoClient(uri, serverSelectionTimeoutMS=2500)
            # Kiểm tra ping thực tế
            self._client.admin.command("ping")
            print(f"[MongoConnection] Kết nối thành công tới MongoDB tại: {uri}")
        except Exception as e:
            print(f"[MongoConnection] Cảnh báo kết nối MongoDB ({uri}): {e}")
            self._client = None

    @property
    def client(self) -> Optional[MongoClient]:
        if self._client is None:
            self._init_client()
        return self._client

    @property
    def db(self):
        c = self.client
        if c is not None:
            db_name = os.getenv("MONGO_DB_NAME", "techshop")
            return c[db_name]
        return None

    def health_check(self) -> bool:
        """Kiểm tra trạng thái kết nối MongoDB."""
        try:
            if not self.client:
                return False
            self.client.admin.command("ping")
            return True
        except Exception:
            return False

    def close(self):
        """Đóng kết nối MongoDB Client."""
        if self._client:
            self._client.close()
            self._client = None
            print("[MongoConnection] Đã đóng kết nối MongoDB.")


# Instance mặc định
mongo_db = MongoConnection()
