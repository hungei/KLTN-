from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.api.routes.auth import get_current_user, require_admin
from app.services.data_store import store

router = APIRouter()

@router.get('/admin/reviews')
async def list_all_reviews_admin(_=Depends(require_admin)):
    reviews = store.list_all_reviews()
    res = []
    for r in reviews:
        p = store.get_product(r.product_id)
        res.append({
            'id': r.id,
            'productId': r.product_id,
            'productName': p.name if p else f"Sản phẩm #{r.product_id}",
            'productCategory': p.category if p else "",
            'userId': r.user_id,
            'userName': r.user_name,
            'rating': r.rating,
            'comment': r.comment,
            'createdAt': r.created_at,
        })
    return res

@router.delete('/admin/reviews/{review_id}')
async def delete_review_admin(review_id: int, _=Depends(require_admin)):
    if store.delete_review(review_id):
        return {'message': 'Đã xóa đánh giá thành công'}
    raise HTTPException(status_code=404, detail='Không tìm thấy đánh giá')

class ReviewRequest(BaseModel):
    rating: int  # 1-5
    comment: str

@router.get('/products/{product_id}/reviews')
async def get_reviews(product_id: int):
    reviews = store.get_reviews_for_product(product_id)
    return [
        {
            'id': r.id,
            'userId': r.user_id,
            'userName': r.user_name,
            'rating': r.rating,
            'comment': r.comment,
            'createdAt': r.created_at,
        }
        for r in reviews
    ]

@router.post('/products/{product_id}/reviews')
async def create_review(product_id: int, payload: ReviewRequest, current_user=Depends(get_current_user)):
    if not (1 <= payload.rating <= 5):
        raise HTTPException(status_code=400, detail='Điểm đánh giá phải từ 1 đến 5')
    if not payload.comment.strip():
        raise HTTPException(status_code=400, detail='Nội dung đánh giá không được trống')
    product = store.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail='Không tìm thấy sản phẩm')
    existing = store.get_review_by_user_product(current_user.id, product_id)
    if existing:
        raise HTTPException(status_code=400, detail='Bạn đã đánh giá sản phẩm này rồi')
    review = store.create_review(
        product_id=product_id,
        user_id=current_user.id,
        user_name=current_user.full_name or current_user.email,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    return {
        'id': review.id,
        'userId': review.user_id,
        'userName': review.user_name,
        'rating': review.rating,
        'comment': review.comment,
        'createdAt': review.created_at,
    }

@router.delete('/reviews/{review_id}')
async def delete_review(review_id: int, current_user=Depends(get_current_user)):
    review = store.reviews.get(review_id)
    if not review:
        raise HTTPException(status_code=404, detail='Không tìm thấy đánh giá')
    if review.user_id != current_user.id and current_user.role != 'admin':
        raise HTTPException(status_code=403, detail='Bạn không có quyền xóa đánh giá này')
    store.delete_review(review_id)
    return {'message': 'Đã xóa đánh giá'}
