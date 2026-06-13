from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.llm.gemini import GeminiProvider
from app.rag.retriever import retrieve_documents
from typing import List, Optional
import json
import asyncio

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
        # Fast path for greetings/chitchat (local rule-based detection to bypass LLM latency)
        q = request.message.strip().lower()
        for char in [".", ",", "?", "!", "\"", "'"]:
            q = q.replace(char, "")
        
        greetings = {
            "xin chào", "hello", "hi", "chào", "chào bạn", "chào ad", "chào chatbot",
            "hey", "alo", "ê", "hello ad", "hello chatbot", "hi ad", "chào buổi sáng",
            "chào buổi chiều", "chào buổi tối", "good morning", "good afternoon", "good evening"
        }
        thanks = {
            "cảm ơn", "cám ơn", "thank you", "thanks", "tks", "cảm ơn bạn", "cảm ơn ad"
        }
        goodbyes = {
            "tạm biệt", "bye", "goodbye", "tạm biệt ad", "tạm biệt chatbot"
        }
        
        if q in greetings:
            return ChatResponse(reply="Xin chào! Tôi là trợ lý ảo TungTung AI. Tôi có thể giúp gì cho bạn hôm nay? Bạn có thể hỏi tôi các thông tin về lớp học, học phí hoặc nhờ tôi giải thích kiến thức tiếng Anh nhé!")
        elif q in thanks:
            return ChatResponse(reply="Dạ, không có gì ạ! Rất vui được hỗ trợ bạn. Chúc bạn học tập tốt và gặt hái nhiều kết quả cao nhé!")
        elif q in goodbyes:
            return ChatResponse(reply="Tạm biệt bạn nhé! Chúc bạn một ngày vui vẻ và hẹn gặp lại bạn trong những buổi học tới!")

        # 1. Phân loại câu hỏi (Query Routing)
        category = llm_provider.classify_query(request.message)
        print(f"Query Classify: '{request.message}' -> Category: '{category}'")

        # 2. Truy xuất tài liệu dựa trên phân loại (chỉ lấy khi là business hoặc learning)
        if category in ["business", "learning"]:
            context_docs = retrieve_documents(
                query=request.message,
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

@router.post("/message/stream")
async def chat_stream(request: ChatRequest):
    try:
        # Fast path for greetings/chitchat (local rule-based detection to bypass LLM latency)
        q = request.message.strip().lower()
        for char in [".", ",", "?", "!", "\"", "'"]:
            q = q.replace(char, "")
        
        greetings = {
            "xin chào", "hello", "hi", "chào", "chào bạn", "chào ad", "chào chatbot",
            "hey", "alo", "ê", "hello ad", "hello chatbot", "hi ad", "chào buổi sáng",
            "chào buổi chiều", "chào buổi tối", "good morning", "good afternoon", "good evening"
        }
        thanks = {
            "cảm ơn", "cám ơn", "thank you", "thanks", "tks", "cảm ơn bạn", "cảm ơn ad"
        }
        goodbyes = {
            "tạm biệt", "bye", "goodbye", "tạm biệt ad", "tạm biệt chatbot"
        }
        
        quick_reply = None
        if q in greetings:
            quick_reply = "Xin chào! Tôi là trợ lý ảo TungTung AI. Tôi có thể giúp gì cho bạn hôm nay? Bạn có thể hỏi tôi các thông tin về lớp học, học phí hoặc nhờ tôi giải thích kiến thức tiếng Anh nhé!"
        elif q in thanks:
            quick_reply = "Dạ, không có gì ạ! Rất vui được hỗ trợ bạn. Chúc bạn học tập tốt và gặt hái nhiều kết quả cao nhé!"
        elif q in goodbyes:
            quick_reply = "Tạm biệt bạn nhé! Chúc bạn một ngày vui vẻ và hẹn gặp lại bạn trong những buổi học tới!"

        if quick_reply:
            async def quick_generator():
                yield f"data: {json.dumps({'text': quick_reply}, ensure_ascii=False)}\n\n"
            return StreamingResponse(quick_generator(), media_type="text/event-stream")

        # 1. Phân loại câu hỏi (Query Routing)
        category = llm_provider.classify_query(request.message)
        print(f"Query Classify: '{request.message}' -> Category: '{category}'")

        # 2. Truy xuất tài liệu dựa trên phân loại (chỉ lấy khi là business hoặc learning)
        if category in ["business", "learning"]:
            context_docs = retrieve_documents(
                query=request.message,
                top_k=3,
                filter_category=category
            )
            context_data = context_docs if context_docs else []
        else:
            context_data = []

        async def event_generator():
            try:
                for text_chunk in llm_provider.generate_response_stream(
                    context=context_data, 
                    question=request.message, 
                    history=request.history,
                    user_role=request.user_role
                ):
                    yield f"data: {json.dumps({'text': text_chunk}, ensure_ascii=False)}\n\n"
                    await asyncio.sleep(0.01)
            except Exception as stream_err:
                print(f"Stream generation error: {str(stream_err)}")
                yield f"data: {json.dumps({'error': 'Lỗi sinh chuỗi phản hồi'}, ensure_ascii=False)}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    except Exception as e:
        print(f"Error processing chat stream: {str(e)}")
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi xử lý tin nhắn stream")