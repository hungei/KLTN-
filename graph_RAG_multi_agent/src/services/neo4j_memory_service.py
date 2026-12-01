"""
Backward-compatibility facade for Graph Memory Service.
Toàn bộ bộ nhớ hội thoại & hồ sơ người dùng đã được chuẩn hóa lưu trên MongoDB
(xem `src.services.mongo_memory_service`) để giữ Neo4j tập trung 100% vào tri thức phần cứng.
"""
from __future__ import annotations

from src.services.mongo_memory_service import (
    GUEST_IDENTIFIERS,
    is_authenticated_user,
    detect_owned_components,
    check_owned_components_specs,
    save_mongo_conversation_memory,
    get_user_mongo_memory,
    format_user_mongo_memory_for_prompt,
)


def save_essential_graph_memory(*args, **kwargs):
    return save_mongo_conversation_memory(*args, **kwargs)


def get_user_graph_memory(*args, **kwargs):
    return get_user_mongo_memory(*args, **kwargs)


def format_user_graph_memory_for_prompt(*args, **kwargs):
    return format_user_mongo_memory_for_prompt(*args, **kwargs)


__all__ = [
    "GUEST_IDENTIFIERS",
    "is_authenticated_user",
    "detect_owned_components",
    "check_owned_components_specs",
    "save_mongo_conversation_memory",
    "get_user_mongo_memory",
    "format_user_mongo_memory_for_prompt",
    "save_essential_graph_memory",
    "get_user_graph_memory",
    "format_user_graph_memory_for_prompt",
]
