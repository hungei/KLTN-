from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.api.routes.auth import require_admin, get_current_user, get_optional_current_user
from app.services.chatbot import chat_engine
from app.services.data_store import store

router = APIRouter()


class TrainRequest(BaseModel):
    texts: list[str]


class AskRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    image: Optional[str] = None


class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    image: Optional[str] = None


class VisionRequest(BaseModel):
    image: str
    question: Optional[str] = None


class SaveSessionRequest(BaseModel):
    id: str
    title: Optional[str] = None
    messages: List[Dict[str, Any]]


@router.post("/train")
async def train(payload: TrainRequest, _admin=Depends(require_admin)):
    return await chat_engine.train(payload.texts)


@router.post("/ask")
async def ask(payload: AskRequest, current_user=Depends(get_optional_current_user)):
    user_id_str = str(current_user.id) if current_user else None
    return await chat_engine.ask(
        payload.question,
        session_id=payload.session_id,
        user_id=user_id_str,
        image=payload.image
    )


@router.post("/query")
async def query(payload: QueryRequest, current_user=Depends(get_optional_current_user)):
    user_id_str = str(current_user.id) if current_user else None

    async def stream():
        async for chunk in chat_engine.stream_answer(
            payload.question,
            session_id=payload.session_id,
            user_id=user_id_str,
            image=payload.image
        ):
            yield chunk

    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8")


@router.post("/vision/analyze")
async def analyze_vision(payload: VisionRequest):
    return await chat_engine.analyze_image(payload.image, payload.question)


# ── Quản lý phiên hội thoại & Memory của khách hàng ──
@router.get("/sessions")
async def get_sessions(current_user=Depends(get_current_user)):
    return store.get_user_chat_sessions(current_user.id)


@router.get("/sessions/{session_id}")
async def get_session(session_id: str, current_user=Depends(get_current_user)):
    s = store.get_chat_session(session_id, current_user.id)
    if not s:
        raise HTTPException(status_code=404, detail="Phiên hội thoại không tồn tại")
    return s


@router.post("/sessions")
async def save_session(payload: SaveSessionRequest, current_user=Depends(get_current_user)):
    return store.save_chat_session(
        session_id=payload.id,
        user_id=current_user.id,
        title=payload.title or "Tư vấn phần cứng",
        messages=payload.messages
    )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, current_user=Depends(get_current_user)):
    success = store.delete_chat_session(session_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên chat để xóa")
    return {"status": "deleted", "id": session_id}


@router.get("/user-memory")
async def get_user_memory_endpoint(current_user=Depends(get_current_user)):
    return store.get_user_memory(current_user.id)
