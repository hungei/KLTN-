from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Literal, Optional

from app.services.data_store import store
from app.api.routes.auth import get_current_user, require_admin

router = APIRouter()

def serialize_ticket(t):
    return {
        "id": t.id,
        "userId": t.user_id,
        "userName": t.user_name,
        "orderId": t.order_id,
        "subject": t.subject,
        "message": t.message,
        "status": t.status,
        "createdAt": t.created_at,
        "user_id": t.user_id,
        "user_name": t.user_name,
        "order_id": t.order_id,
        "created_at": t.created_at,
    }

class CreateTicketRequest(BaseModel):
    orderId: int
    subject: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=5000)

class UpdateStatusRequest(BaseModel):
    status: Literal["pending", "processing", "resolved", "rejected"]

@router.post("")
async def create_ticket(payload: CreateTicketRequest, current_user=Depends(get_current_user)):
    order = store.get_order(payload.orderId)
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng tương ứng")
    if order.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Bạn không có quyền gửi yêu cầu hỗ trợ cho đơn hàng này")
    ticket = store.create_support_ticket(
        user_id=current_user.id,
        user_name=current_user.full_name,
        order_id=payload.orderId,
        subject=payload.subject,
        message=payload.message
    )
    return serialize_ticket(ticket)

@router.get("/my")
async def get_my_tickets(current_user=Depends(get_current_user)):
    tickets = store.list_support_tickets()
    return [serialize_ticket(t) for t in tickets if t.user_id == current_user.id]

@router.get("/admin")
async def get_all_tickets(_=Depends(require_admin)):
    return [serialize_ticket(t) for t in store.list_support_tickets()]

@router.put("/admin/{ticket_id}/status")
async def update_ticket_status(ticket_id: int, payload: UpdateStatusRequest, _=Depends(require_admin)):
    ticket = store.update_ticket_status(ticket_id, payload.status)
    if not ticket:
        raise HTTPException(status_code=404, detail="Không tìm thấy yêu cầu hỗ trợ")
    return serialize_ticket(ticket)

