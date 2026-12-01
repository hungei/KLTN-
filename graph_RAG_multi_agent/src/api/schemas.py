from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class ChatRequest(BaseModel):
    user_question: Optional[str] = Field(
        None, 
        description="Câu hỏi hoặc yêu cầu tư vấn cấu hình PC từ người dùng",
        examples=["Tôi có khoảng 25 triệu, cần build PC chơi game 2K mượt mà."]
    )
    question: Optional[str] = Field(
        None,
        description="Alias cho user_question nếu client gửi key 'question'"
    )
    product_name: Optional[str] = Field(
        None, 
        description="Tên sản phẩm cụ thể nếu có (giúp Agent thu hẹp phạm vi)",
        examples=["RTX 4060 Ti"]
    )
    budget_vnd: Optional[Any] = Field(
        None,
        description="Ngân sách tối đa tính bằng VND (ví dụ: 25000000)",
        examples=[25000000]
    )
    user_id: Optional[Any] = Field(
        None, 
        description="ID của người dùng đã đăng nhập",
        examples=["user_001"]
    )
    session_id: Optional[str] = Field(
        None,
        description="ID phiên hội thoại cụ thể",
        examples=["session_1732536849"]
    )
    image_base64: Optional[str] = Field(
        None,
        description="Dữ liệu ảnh linh kiện đính kèm dạng Base64 (nếu có)",
        examples=["data:image/jpeg;base64,..."]
    )
    framework: Optional[str] = Field(
        "hybrid",
        description="Framework điều phối Multi-Agent: 'hybrid', 'crewai' hoặc 'langgraph'",
        examples=["hybrid"]
    )

    model_config = {"extra": "ignore"}

class ChatResponse(BaseModel):
    answer: str = Field(
        ..., 
        description="Báo cáo tư vấn cấu hình PC hoàn chỉnh theo mô hình Ranked Debate & Refine"
    )
    status: str = Field(
        "success", 
        description="Trạng thái phản hồi của hệ thống (success hoặc error)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, 
        description="Thông tin chi tiết về thời gian xử lý, framework, và trạng thái tương thích đồ thị"
    )
