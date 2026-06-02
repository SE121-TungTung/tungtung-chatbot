from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.llm.gemini import GeminiProvider
from app.rag.retriever import retrieve_documents
from typing import List, Optional

router = APIRouter()

llm_provider = GeminiProvider()

class ChatRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []
    user_role: str = "general"

class ChatResponse(BaseModel):
    reply: str

@router.post("/message", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        # 1. Phân loại câu hỏi (Query Routing)
        category = llm_provider.classify_query(request.message)
        print(f"Query Classify: '{request.message}' -> Category: '{category}'")

        # 2. Truy xuất tài liệu dựa trên phân loại (chỉ lấy khi là business hoặc learning)
        if category in ["business", "learning"]:
            search_query = f"Trả lời cho đối tượng {request.user_role}: {request.message}"
            context_docs = retrieve_documents(
                query=search_query,
                top_k=3,
                filter_category=category
            )
            context_data = context_docs if context_docs else []
        else:
            context_data = []
        
        reply_text = llm_provider.generate_response(
            context=context_data, 
            question=request.message, 
            history=request.history,
            user_role=request.user_role
        )

        return ChatResponse(reply=reply_text)

    except Exception as e:
        print(f"Error processing chat: {str(e)}")
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi xử lý tin nhắn")