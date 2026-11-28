from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.services.data_store import store
from app.api.routes.auth import get_current_user

router = APIRouter()

class PreOrderRequest(BaseModel):
    product_id: int
    phone: str

class AppointmentRequest(BaseModel):
    user_name: str
    phone: str
    store_location: str
    date: str
    time: str

@router.post("/preorder")
def create_preorder(request: PreOrderRequest, current_user = Depends(get_current_user)):
    if not store.get_product(request.product_id):
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")
    po = store.create_preorder(current_user.id, request.product_id, request.phone)
    return {"message": "Pre-order created successfully", "preorder": po}

@router.post("/appointments")
def create_appointment(request: AppointmentRequest):
    apt = store.create_appointment(
        request.user_name, request.phone, request.store_location, request.date, request.time
    )
    return {"message": "Appointment created successfully", "appointment": apt}

@router.get("/user-tier")
def get_user_tier(current_user = Depends(get_current_user)):
    tier = store.get_user_tier(current_user.id)
    return {"tier": tier}
