from fastapi import APIRouter, HTTPException, Query, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.core.config import INTERNAL_API_KEY
from app.core.guardrails import check_out_of_domain_guard
from app.rag.retriever import retrieve_with_sources, RetrievalMode
from app.rag.store import resolve_allowed_audiences
from app.agent.orchestrator import agent_orchestrator
from app.agent.tools import format_rag_citations
from typing import Any, Dict, List, Optional
import json
import asyncio
import unicodedata

router = APIRouter()

llm_provider = agent_orchestrator.llm_provider


def _verify_api_key(x_api_key: Optional[str]):
    if not x_api_key or x_api_key != INTERNAL_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Truy cập trực tiếp bị từ chối: Thiếu hoặc sai khóa bảo mật nội bộ (x-api-key).",
        )


class SourceCitation(BaseModel):
    filename: str
    title: str
    doc_id: str
    doc_category: str = "business"
    score: float = 0.0
    snippet: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []
    user_role: str = "guest"
    user_id: Optional[str] = None
    allowed_audiences: Optional[List[str]] = None
    retrieval_mode: RetrievalMode = "hybrid_rerank"
    top_k: int = 4
    auth_token: Optional[str] = None
    simulate_429: bool = False
    client_key: Optional[str] = None
    catalog_snapshot: Optional[Dict[str, Any]] = None
    agent_rpm_exceeded: bool = False
    gateway_rpm_checked: bool = False
    page_context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    reply: str
    sources: List[SourceCitation] = []
    retrieval_mode: str = "hybrid_rerank"
    mode: str = "rag"
    fallback_reason: Optional[str] = None
    ui_actions: List[Dict[str, Any]] = []
    tool_calls: List[Dict[str, Any]] = []
    steps_used: int = 0
    llm_calls: int = 0


DOC_TITLE_MAP = {
    "01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md": "Quy chế Đào tạo, Kiểm tra Định kỳ & Xét Tốt nghiệp",
    "02_chinh_sach_cam_ket_dau_ra_assured_band.md": "Chính sách Cam kết Đầu ra & Học bổng Bright Stars",
    "03_quy_che_nhan_su_kpi_va_luong_thuong.md": "Quy chế Nhân sự, Đánh giá KPI & Lương thưởng",
    "04_quy_dinh_xep_lich_hoc_va_day_thay.md": "Quy định Xếp Thời khóa biểu, Sĩ số & Dạy thay",
    "05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md": "Biểu phí Khóa học IELTS 2026 & Thanh toán",
    "06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md": "Chính sách Bảo lưu, Chuyển lớp & Hoàn trả Học phí",
    "07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md": "Chính sách Ưu đãi Combo, Giới thiệu & Ví Nội bộ",
    "08_chinh_sach_tai_khoan_guest_va_freemium.md": "Chính sách Tài khoản Trải nghiệm (Guest & Freemium)",
    "09_lo_trinh_khoa_ielts_foundation_0_35.md": "Lộ trình Khóa IELTS Foundation (0.0 – 3.5+)",
    "10_lo_trinh_khoa_pre_ielts_35_45.md": "Lộ trình Khóa Pre-IELTS Chuẩn hóa (3.5 – 4.5+)",
    "11_lo_trinh_khoa_ielts_intensive_45_65.md": "Lộ trình Khóa IELTS Intensive & Fighter (4.5 – 6.5+)",
    "12_lo_trinh_khoa_ielts_master_65_75_plus.md": "Lộ trình Khóa IELTS Master VIP (6.5 – 7.5+) & 1-1",
    "13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md": "Nội quy Tác phong Học viên & 4 Mức Kỷ luật",
    "14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md": "Quy định Điểm danh QR, Đi muộn & Xin nghỉ phép",
    "15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md": "Quy định Nộp Bài tập LMS & Chế tài Nộp muộn",
    "16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md": "Hướng dẫn Lộ trình AI & Học Từ vựng Flashcard FSRS",
    "17_chien_thuat_ielts_reading_skimming_scanning.md": "Cẩm nang IELTS Reading: Skimming, Scanning & T/F/NG",
    "18_chien_thuat_ielts_listening_common_traps.md": "Cẩm nang IELTS Listening: 5 Bẫy Kinh điển",
    "19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md": "Cẩm nang IELTS Speaking: Phương pháp PPF & A.R.E.A",
    "20_chien_thuat_ielts_writing_task1_task2_rubric.md": "Cẩm nang IELTS Writing Task 1 & Task 2 Chuẩn Cambridge",
    "21_cam_nang_collocations_academic_vocabulary_ielts.md": "Bộ Sưu tập Academic Collocations Band 7.0+",
    "22_cam_nang_ngu_phap_dao_ngu_va_cau_truc_nang_cao.md": "Cẩm nang Ngữ pháp Nâng cao: Đảo ngữ Câu điều kiện",
}


def _format_citations(retrieved_items: list[dict]) -> list[dict]:
    return format_rag_citations(retrieved_items)


def _check_quick_chitchat(message: str) -> Optional[str]:
    q = unicodedata.normalize("NFC", message.strip()).lower()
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
        "tạm biệt", "bye", "goodbye", "tạm biệt ad", "tạm biệt chatbot", "tạm biệt nhé", "tạm biệt bạn"
    }

    if q in greetings:
        return "Xin chào! Tôi là trợ lý ảo TungTung AI. Tôi có thể giúp gì cho bạn hôm nay? Bạn có thể hỏi tôi các thông tin về lộ trình khóa học, quy chế, học phí hoặc nhờ tôi hướng dẫn chiến thuật IELTS nhé!"
    if q in thanks:
        return "Dạ, không có gì ạ! Rất vui được hỗ trợ bạn. Chúc bạn học tập tốt và gặt hái kết quả IELTS thật cao nhé!"
    if q in goodbyes:
        return "Tạm biệt bạn nhé! Chúc bạn một ngày học tập hiệu quả và hẹn gặp lại bạn!"
    return None


@router.post("/message", response_model=ChatResponse)
@router.post("/api/v1/chat/message", response_model=ChatResponse)
@router.post("/agent/message", response_model=ChatResponse)
@router.post("/api/v1/agent/message", response_model=ChatResponse)
async def chat(request: ChatRequest, x_api_key: Optional[str] = Header(None)):
    _verify_api_key(x_api_key)
    try:
        quick_reply = _check_quick_chitchat(request.message)
        if quick_reply:
            return ChatResponse(
                reply=quick_reply,
                sources=[],
                retrieval_mode=request.retrieval_mode,
                mode="quick_chitchat",
            )

        guard_reply = check_out_of_domain_guard(request.message)
        if guard_reply:
            return ChatResponse(
                reply=guard_reply,
                sources=[],
                retrieval_mode=request.retrieval_mode,
                mode="guardrail_refusal",
                steps_used=0,
                llm_calls=0,
            )

        # Kích hoạt Agent Orchestrator khi AGENT_ENABLED bật và vai trò có công cụ hợp lệ
        if agent_orchestrator.should_use_agent(request.user_role):
            agent_res = await agent_orchestrator.run_turn(
                message=request.message,
                history=request.history or [],
                user_role=request.user_role,
                user_id=request.user_id,
                allowed_audiences=request.allowed_audiences,
                retrieval_mode=request.retrieval_mode,
                top_k=request.top_k,
                auth_token=request.auth_token,
                simulate_429=request.simulate_429,
                client_key=request.client_key,
                catalog_snapshot=request.catalog_snapshot,
                agent_rpm_exceeded=request.agent_rpm_exceeded,
                gateway_rpm_checked=request.gateway_rpm_checked,
                page_context=request.page_context,
            )
            return ChatResponse(
                reply=agent_res["reply"],
                sources=agent_res.get("sources", []),
                retrieval_mode=agent_res.get("retrieval_mode", request.retrieval_mode),
                mode=agent_res.get("mode", "agent"),
                fallback_reason=agent_res.get("fallback_reason"),
                ui_actions=agent_res.get("ui_actions", []),
                tool_calls=agent_res.get("tool_calls", []),
                steps_used=agent_res.get("steps_used", 0),
                llm_calls=agent_res.get("llm_calls", 0),
            )

        effective_audiences = resolve_allowed_audiences(
            user_role=request.user_role,
            explicit_audiences=request.allowed_audiences,
        )

        # Truy xuất tài liệu với Hybrid Search (Dense + BM25 RRF) + Audience Filter
        # Bỏ qua classify_query LLM riêng lẻ để giảm 2-4s độ trễ
        retrieved_items = retrieve_with_sources(
            query=request.message,
            top_k=request.top_k,
            filter_category=None,
            retrieval_mode=request.retrieval_mode,
            user_role=request.user_role,
            allowed_audiences=effective_audiences,
        )
        context_data = [item["content"] for item in retrieved_items] if retrieved_items else []
        sources = _format_citations(retrieved_items) if retrieved_items else []

        rag_kwargs: Dict[str, Any] = {
            "context": context_data,
            "question": request.message,
            "history": request.history,
            "user_role": request.user_role,
        }
        if request.page_context:
            rag_kwargs["page_context"] = request.page_context
        reply_text = llm_provider.generate_response(**rag_kwargs)

        return ChatResponse(
            reply=reply_text,
            sources=sources,
            retrieval_mode=request.retrieval_mode,
            mode="rag",
            steps_used=0,
            llm_calls=1,
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error processing chat: {str(e)}")
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi xử lý tin nhắn")


async def _build_sse_response(
    message: str,
    history: list,
    user_role: str,
    user_id: Optional[str] = None,
    allowed_audiences: Optional[List[str]] = None,
    retrieval_mode: RetrievalMode = "hybrid_rerank",
    top_k: int = 4,
    auth_token: Optional[str] = None,
    simulate_429: bool = False,
    client_key: Optional[str] = None,
    catalog_snapshot: Optional[Dict[str, Any]] = None,
    agent_rpm_exceeded: bool = False,
    gateway_rpm_checked: bool = False,
    page_context: Optional[Dict[str, Any]] = None,
) -> StreamingResponse:
    quick_reply = _check_quick_chitchat(message)
    if quick_reply:
        async def quick_generator():
            yield f"data: {json.dumps({'text': quick_reply, 'sources': []}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True, 'mode': 'quick_chitchat', 'steps_used': 0, 'llm_calls': 0}, ensure_ascii=False)}\n\n"
        return StreamingResponse(quick_generator(), media_type="text/event-stream")

    guard_reply = check_out_of_domain_guard(message)
    if guard_reply:
        async def guard_generator():
            yield f"data: {json.dumps({'text': guard_reply, 'sources': []}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True, 'mode': 'guardrail_refusal', 'steps_used': 0, 'llm_calls': 0}, ensure_ascii=False)}\n\n"
        return StreamingResponse(guard_generator(), media_type="text/event-stream")

    # Luồng Agent SSE khi AGENT_ENABLED = true và vai trò có công cụ hợp lệ
    if agent_orchestrator.should_use_agent(user_role):
        async def agent_event_generator():
            try:
                async for event_payload in agent_orchestrator.stream_turn_events(
                    message=message,
                    history=history,
                    user_role=user_role,
                    user_id=user_id,
                    allowed_audiences=allowed_audiences,
                    retrieval_mode=retrieval_mode,
                    top_k=top_k,
                    auth_token=auth_token,
                    simulate_429=simulate_429,
                    client_key=client_key,
                    catalog_snapshot=catalog_snapshot,
                    agent_rpm_exceeded=agent_rpm_exceeded,
                    gateway_rpm_checked=gateway_rpm_checked,
                    page_context=page_context,
                ):
                    yield f"data: {json.dumps(event_payload, ensure_ascii=False)}\n\n"
            except Exception as stream_err:
                print(f"Agent stream generation error: {str(stream_err)}")
                yield f"data: {json.dumps({'error': 'Lỗi sinh chuỗi phản hồi Agent'}, ensure_ascii=False)}\n\n"

        return StreamingResponse(agent_event_generator(), media_type="text/event-stream")

    effective_audiences = resolve_allowed_audiences(
        user_role=user_role,
        explicit_audiences=allowed_audiences,
    )

    async def event_generator():
        try:
            # Truy xuất tài liệu với Hybrid Search (Dense + BM25 RRF) + Audience Filter
            # Bỏ qua classify_query LLM riêng lẻ để giảm 2-4s độ trễ
            retrieved_items = await asyncio.to_thread(
                retrieve_with_sources,
                query=message,
                top_k=top_k,
                filter_category=None,
                retrieval_mode=retrieval_mode,
                user_role=user_role,
                allowed_audiences=effective_audiences,
            )
            context_data = [item["content"] for item in retrieved_items] if retrieved_items else []
            sources = _format_citations(retrieved_items) if retrieved_items else []

            # Gửi gói metadata nguồn trích dẫn (Source Citations) đầu tiên
            if sources:
                yield f"data: {json.dumps({'sources': sources, 'retrieval_mode': retrieval_mode}, ensure_ascii=False)}\n\n"
            rag_stream_kwargs: Dict[str, Any] = {
                "context": context_data,
                "question": message,
                "history": history,
                "user_role": user_role,
            }
            if page_context:
                rag_stream_kwargs["page_context"] = page_context
            for text_chunk in llm_provider.generate_response_stream(**rag_stream_kwargs):
                yield f"data: {json.dumps({'text': text_chunk}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.005)
            yield f"data: {json.dumps({'done': True, 'mode': 'rag', 'steps_used': 0, 'llm_calls': 1}, ensure_ascii=False)}\n\n"
        except Exception as stream_err:
            print(f"Stream generation error: {str(stream_err)}")
            yield f"data: {json.dumps({'error': 'Lỗi sinh chuỗi phản hồi'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/message/stream")
@router.post("/agent/stream")
@router.post("/api/v1/agent/stream")
async def chat_stream(request: ChatRequest, x_api_key: Optional[str] = Header(None)):
    _verify_api_key(x_api_key)
    try:
        return await _build_sse_response(
            message=request.message,
            history=request.history or [],
            user_role=request.user_role,
            user_id=request.user_id,
            allowed_audiences=request.allowed_audiences,
            retrieval_mode=request.retrieval_mode,
            top_k=request.top_k,
            auth_token=request.auth_token,
            simulate_429=request.simulate_429,
            client_key=request.client_key,
            catalog_snapshot=request.catalog_snapshot,
            agent_rpm_exceeded=request.agent_rpm_exceeded,
            gateway_rpm_checked=request.gateway_rpm_checked,
            page_context=request.page_context,
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error processing chat stream: {str(e)}")
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi xử lý tin nhắn stream")


@router.get("/api/v1/chat/stream")
@router.get("/message/stream")
@router.get("/agent/stream")
@router.get("/api/v1/agent/stream")
async def chat_stream_get(
    message: str = Query(..., description="Nội dung câu hỏi"),
    user_role: str = Query("student", description="Vai trò người dùng"),
    user_id: Optional[str] = Query(None, description="ID người dùng để kiểm soát hạn mức Agent"),
    allowed_audiences: Optional[str] = Query(None, description="Danh sách audience cách nhau bởi dấu phẩy"),
    retrieval_mode: RetrievalMode = Query("hybrid_rerank", description="Chế độ truy xuất: standard | hybrid | hybrid_rerank"),
    top_k: int = Query(4, description="Số đoạn ngữ cảnh lấy sau Rerank"),
    simulate_429: bool = Query(False, description="Giả lập lỗi 429 để kiểm thử cơ chế fallback"),
    x_api_key: Optional[str] = Header(None),
):
    """
    Endpoint GET /api/v1/chat/stream theo chuẩn Server-Sent Events (SSE),
    truyền từng token câu trả lời kèm metadata tài liệu tham khảo (Source Citations) và sự kiện Agent.
    """
    _verify_api_key(x_api_key)
    try:
        parsed_aud = [a.strip() for a in allowed_audiences.split(",") if a.strip()] if allowed_audiences else None
        return await _build_sse_response(
            message=message,
            history=[],
            user_role=user_role,
            user_id=user_id,
            allowed_audiences=parsed_aud,
            retrieval_mode=retrieval_mode,
            top_k=top_k,
            simulate_429=simulate_429,
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error processing GET chat stream: {str(e)}")
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi xử lý tin nhắn stream")
