"""
Agent Tool Definitions & Executors (KLTN-0007 / SCRUM-93 & SCRUM-94).
- Danh sách công cụ cho học viên:
  1. search_knowledge: Tra cứu cơ sở tri thức RAG có lọc bắt buộc theo audience.
  2. navigate: Điều hướng học viên tới trang cụ thể trên Frontend theo bảng ánh xạ route_key cố định.
  3. get_my_classes: Lấy danh sách lớp học đang theo học của học viên.
  4. get_schedule: Lấy lịch học cá nhân theo khoảng ngày.
  5. get_current_homework: Lấy danh sách bài tập hiện tại và trạng thái nộp bài.
  6. get_unread_notifications: Lấy thông báo chưa đọc gần nhất.
  7. summarize_class_posts: Lấy các bài đăng / thông báo lớp gần đây để tóm tắt.
"""

import asyncio
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx
from google.genai import types

from app.core.config import BACKEND_GATEWAY_URL, INTERNAL_API_KEY
from app.rag.retriever import retrieve_with_sources, RetrievalMode
from app.rag.store import resolve_allowed_audiences

# Bảng ánh xạ route_key cố định -> đường dẫn FE của học viên (không sinh URL tự do)
STUDENT_NAVIGATE_ROUTES: Dict[str, Dict[str, str]] = {
    "student_dashboard": {
        "route": "/student/dashboard",
        "label": "Bảng điều khiển học viên",
    },
    "student_flashcards": {
        "route": "/student/flashcards",
        "label": "Học từ vựng Flashcard FSRS",
    },
    "student_roadmap": {
        "route": "/student/roadmap",
        "label": "Lộ trình học cá nhân hóa",
    },
    "student_tests": {
        "route": "/student/tests",
        "label": "Phòng luyện thi & Kiểm tra",
    },
    "student_class": {
        "route": "/student/class",
        "label": "Lớp học & Lịch học của tôi",
    },
    "student_invoices": {
        "route": "/student/finance/invoices",
        "label": "Hóa đơn & Học phí",
    },
    "student_notifications": {
        "route": "/student/notifications",
        "label": "Thông báo của tôi",
    },
    "student_messages": {
        "route": "/student/messages",
        "label": "Tin nhắn trao đổi",
    },
}

STUDENT_TOOL_NAMES: Tuple[str, ...] = (
    "search_knowledge",
    "navigate",
    "get_my_classes",
    "get_schedule",
    "get_current_homework",
    "get_unread_notifications",
    "summarize_class_posts",
    "set_target_band",
)

TOOL_STATUS_LABELS: Dict[str, str] = {
    "search_knowledge": "Đang tra cứu cẩm nang & quy chế trung tâm...",
    "navigate": "Đang chuẩn bị điều hướng trang...",
    "get_my_classes": "Đang tra cứu danh sách lớp học của bạn...",
    "get_schedule": "Đang kiểm tra lịch học cá nhân...",
    "get_current_homework": "Đang kiểm tra bài tập hiện tại...",
    "get_unread_notifications": "Đang kiểm tra thông báo chưa đọc...",
    "summarize_class_posts": "Đang tổng hợp bài đăng gần đây của lớp...",
    "set_target_band": "Đang cập nhật điểm IELTS mục tiêu của bạn...",
}

DOC_TITLE_MAP: Dict[str, str] = {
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


def clean_markdown_snippet(content: str) -> str:
    """Làm sạch cú pháp Markdown/bảng/LaTeX để snippet trích dẫn hiển thị gọn gàng dạng plain text."""
    text = (content or "").strip()
    if not text:
        return ""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\$\$?([^$\n]+?)\$\$?", r"\1", text)
    text = re.sub(r"\|[\s:\-]+(?:\|[\s:\-]+)+\|?", " ", text)
    text = re.sub(r"(?:^|\s)#{1,6}\s+", " ", text)
    text = re.sub(r"(?:^|\s)>\s+", " ", text)
    text = text.replace("**", "").replace("__", "").replace("~~", "").replace("`", "")
    text = re.sub(r"(^|\s)\*+(?=\S)", r"\1", text)
    text = re.sub(r"(\S)\*+(?=\s|$)", r"\1", text)
    text = re.sub(r"\s*\|\s*", " · ", text)
    text = re.sub(r"(?:^·\s*|\s*·$)", "", text)
    return " ".join(text.split())


def format_rag_citations(retrieved_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    citations: List[Dict[str, Any]] = []
    seen_files = set()
    for item in retrieved_items:
        fname = item.get("filename", "unknown")
        content = (item.get("content") or "").strip()
        if not content:
            continue
        clean_snippet = clean_markdown_snippet(content)
        if not clean_snippet:
            continue
        if len(clean_snippet) > 220:
            clean_snippet = clean_snippet[:217] + "..."
        title = DOC_TITLE_MAP.get(fname, fname.replace("_", " ").replace(".md", "").title())
        key = (fname, clean_snippet[:60])
        if key in seen_files:
            continue
        seen_files.add(key)
        citations.append(
            {
                "filename": fname,
                "title": title,
                "doc_id": item.get("doc_id", "unknown"),
                "doc_category": item.get("doc_category", "business"),
                "score": round(float(item.get("score", 0.0)), 4),
                "snippet": clean_snippet,
            }
        )
    return citations


def build_student_function_declarations() -> List[types.FunctionDeclaration]:
    """
    Khai báo schema công cụ (FunctionDeclaration) chuẩn Gemini SDK (`google-genai`).
    """
    return [
        types.FunctionDeclaration(
            name="search_knowledge",
            description=(
                "Tra cứu cơ sở tri thức của trung tâm IELTS TungTung (quy chế đào tạo, học phí, bảo lưu, "
                "lộ trình khóa học Foundation/Pre-IELTS/Intensive/Master, nội quy điểm danh QR, bài tập LMS, "
                "hướng dẫn Flashcard FSRS và chiến thuật làm bài IELTS Reading/Listening/Speaking/Writing)."
            ),
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Câu truy vấn tìm kiếm rõ ràng, đầy đủ ngữ cảnh từ hội thoại.",
                    },
                    "category": {
                        "type": "string",
                        "enum": ["business", "learning", "all"],
                        "description": (
                            "'business' cho quy chế, học phí, khóa học, điểm danh, bảo lưu; "
                            "'learning' cho kiến thức, chiến thuật IELTS, từ vựng, ngữ pháp; "
                            "'all' nếu cần tìm trên toàn bộ tài liệu được phép."
                        ),
                    },
                },
                "required": ["query"],
            },
        ),
        types.FunctionDeclaration(
            name="navigate",
            description=(
                "Điều hướng học viên sang một trang chức năng cụ thể trong cổng Học viên (Student Portal) "
                "khi học viên yêu cầu mở trang hoặc chuyển trang."
            ),
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "route_key": {
                        "type": "string",
                        "enum": list(STUDENT_NAVIGATE_ROUTES.keys()),
                        "description": (
                            "Mã định danh trang đích: "
                            "student_dashboard (trang chủ học viên), "
                            "student_flashcards (học từ vựng flashcard), "
                            "student_roadmap (lộ trình học), "
                            "student_tests (luyện thi & kiểm tra), "
                            "student_class (lớp học & lịch học), "
                            "student_invoices (hóa đơn & học phí), "
                            "student_notifications (thông báo), "
                            "student_messages (tin nhắn)."
                        ),
                    }
                },
                "required": ["route_key"],
            },
        ),
        types.FunctionDeclaration(
            name="get_my_classes",
            description="Lấy danh sách các lớp học hiện tại của học viên (tên lớp, mã lớp, khóa học, giáo viên, phòng học, trạng thái).",
            parameters_json_schema={
                "type": "object",
                "properties": {},
            },
        ),
        types.FunctionDeclaration(
            name="get_schedule",
            description="Lấy lịch học cá nhân của học viên trong khoảng thời gian (mặc định 7 ngày tới).",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "date_from": {
                        "type": "string",
                        "description": "Ngày bắt đầu định dạng YYYY-MM-DD (tùy chọn).",
                    },
                    "date_to": {
                        "type": "string",
                        "description": "Ngày kết thúc định dạng YYYY-MM-DD (tùy chọn).",
                    },
                },
            },
        ),
        types.FunctionDeclaration(
            name="get_current_homework",
            description="Lấy danh sách bài tập về nhà hiện tại của học viên, hạn nộp và trạng thái đã nộp/chưa nộp.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "class_id": {
                        "type": "string",
                        "description": "UUID lớp học nếu chỉ muốn lọc bài tập của một lớp cụ thể (tùy chọn).",
                    }
                },
            },
        ),
        types.FunctionDeclaration(
            name="get_unread_notifications",
            description="Lấy danh sách các thông báo chưa đọc mới nhất của học viên (tối đa 5 thông báo).",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Số lượng thông báo tối đa cần lấy (1 đến 5, mặc định 5).",
                    }
                },
            },
        ),
        types.FunctionDeclaration(
            name="summarize_class_posts",
            description="Lấy các bài đăng, thông báo lớp và tài liệu chia sẻ gần đây nhất trong lớp học của học viên để tóm tắt.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "class_id": {
                        "type": "string",
                        "description": "UUID lớp học cần xem bài đăng (nếu để trống sẽ lấy từ các lớp đang học).",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Số bài đăng gần đây cần lấy (1 đến 10, mặc định 5).",
                    },
                },
            },
        ),
        types.FunctionDeclaration(
            name="set_target_band",
            description="Đặt hoặc cập nhật điểm mục tiêu IELTS (target_band từ 0.0 đến 9.0, bước nhảy 0.5) cho học viên đang đăng nhập.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "target_band": {
                        "type": "number",
                        "description": "Điểm IELTS mục tiêu (ví dụ: 6.5, 7.0, 7.5).",
                    },
                    "target_cefr": {
                        "type": "string",
                        "description": "Khung tham chiếu CEFR tương ứng nếu có (ví dụ: B1, B2, C1).",
                    },
                },
                "required": ["target_band"],
            },
        ),
    ]


def get_allowed_tools_for_role(user_role: str) -> List[types.FunctionDeclaration]:
    """
    Phase 1 (Sprint 6): Chỉ cấp bộ công cụ Agent cho vai trò `student`.
    Các vai trò khác trả về danh sách rỗng để đi qua luồng RAG chat tiêu chuẩn.
    """
    normalized_role = (user_role or "guest").strip().lower()
    if normalized_role != "student":
        return []
    return build_student_function_declarations()


async def _call_backend_agent_tool(
    tool_endpoint: str,
    params: Optional[Dict[str, Any]] = None,
    json_body: Optional[Dict[str, Any]] = None,
    method: str = "GET",
    user_id: Optional[str] = None,
    auth_token: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Gọi sang cổng nội bộ của `tungtung-be` (`/api/v1/chatbot/agent-tools/{tool_endpoint}`)
    để truy vấn hoặc cập nhật dữ liệu học viên theo đúng `user_id` của phiên đăng nhập.
    """
    if not user_id and not auth_token:
        return {
            "status": "unauthorized",
            "message": "Vui lòng đăng nhập tài khoản học viên để tra cứu dữ liệu cá nhân.",
        }

    headers: Dict[str, str] = {"x-api-key": INTERNAL_API_KEY}
    if user_id:
        headers["x-agent-user-id"] = str(user_id)
    if auth_token:
        clean_token = auth_token.replace("Bearer ", "").strip()
        headers["Authorization"] = f"Bearer {clean_token}"

    url = f"{BACKEND_GATEWAY_URL.rstrip('/')}/chatbot/agent-tools/{tool_endpoint.lstrip('/')}"
    clean_params = {k: v for k, v in (params or {}).items() if v is not None and v != ""}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            if method.upper() == "PUT":
                resp = await client.put(url, params=clean_params, json=json_body or {}, headers=headers)
            elif method.upper() == "POST":
                resp = await client.post(url, params=clean_params, json=json_body or {}, headers=headers)
            else:
                resp = await client.get(url, params=clean_params, headers=headers)
            if resp.status_code == 200:
                body = resp.json()
                return body.get("data", body) if isinstance(body, dict) else {"items": body}
            return {
                "status": "error",
                "http_status": resp.status_code,
                "message": f"Không thể truy xuất dữ liệu từ hệ thống (mã {resp.status_code}).",
            }
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Kết nối tới dịch vụ dữ liệu học viên tạm thời gián đoạn: {str(exc)}",
        }


async def execute_agent_tool(
    tool_name: str,
    tool_args: Dict[str, Any],
    *,
    user_role: str = "student",
    user_id: Optional[str] = None,
    allowed_audiences: Optional[List[str]] = None,
    retrieval_mode: RetrievalMode = "hybrid_rerank",
    top_k: int = 4,
    auth_token: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Thực thi một công cụ Agent và trả về kết quả có cấu trúc:
    {
        "tool_output": dict (dữ liệu trả lại cho LLM qua FunctionResponse),
        "sources": list[dict] (nếu là search_knowledge),
        "ui_action": dict | None (nếu là navigate),
    }
    """
    normalized_role = (user_role or "guest").strip().lower()
    if normalized_role != "student" or tool_name not in STUDENT_TOOL_NAMES:
        return {
            "tool_output": {
                "status": "forbidden",
                "message": f"Công cụ '{tool_name}' không được cấp quyền cho vai trò '{user_role}'.",
            },
            "sources": [],
            "ui_action": None,
        }

    # 1. Công cụ tra cứu cơ sở tri thức RAG (search_knowledge)
    if tool_name == "search_knowledge":
        query = str(tool_args.get("query") or "").strip()
        raw_cat = str(tool_args.get("category") or "all").strip().lower()
        filter_cat = raw_cat if raw_cat in ("business", "learning") else None

        if not query:
            return {
                "tool_output": {"status": "empty_query", "documents": []},
                "sources": [],
                "ui_action": None,
            }

        effective_audiences = resolve_allowed_audiences(
            user_role=user_role,
            explicit_audiences=allowed_audiences,
        )
        retrieved_items = await asyncio.to_thread(
            retrieve_with_sources,
            query=query,
            top_k=top_k,
            filter_category=filter_cat,
            retrieval_mode=retrieval_mode,
            user_role=user_role,
            allowed_audiences=effective_audiences,
        )
        # Nếu lọc cứng category không ra kết quả, tự động mở rộng sang toàn bộ tài liệu được phép
        if not retrieved_items and filter_cat is not None:
            retrieved_items = await asyncio.to_thread(
                retrieve_with_sources,
                query=query,
                top_k=top_k,
                filter_category=None,
                retrieval_mode=retrieval_mode,
                user_role=user_role,
                allowed_audiences=effective_audiences,
            )

        citations = format_rag_citations(retrieved_items)
        passages = [
            {
                "title": DOC_TITLE_MAP.get(item.get("filename", ""), item.get("filename", "Tài liệu")),
                "filename": item.get("filename", ""),
                "category": item.get("doc_category", "business"),
                "content": item.get("content", ""),
            }
            for item in retrieved_items
        ]
        return {
            "tool_output": {
                "status": "ok",
                "query": query,
                "matched_Passages_count": len(passages),
                "passages": passages,
            },
            "sources": citations,
            "ui_action": None,
        }

    # 2. Công cụ điều hướng giao diện (navigate)
    if tool_name == "navigate":
        route_key = str(tool_args.get("route_key") or "").strip()
        target = STUDENT_NAVIGATE_ROUTES.get(route_key)
        if not target:
            return {
                "tool_output": {
                    "status": "invalid_route_key",
                    "allowed_route_keys": list(STUDENT_NAVIGATE_ROUTES.keys()),
                    "message": f"Mã trang '{route_key}' không hợp lệ.",
                },
                "sources": [],
                "ui_action": None,
            }
        ui_action = {
            "action": "navigate",
            "route_key": route_key,
            "route": target["route"],
            "label": target["label"],
        }
        return {
            "tool_output": {
                "status": "ok",
                "navigated_to": target["route"],
                "page_label": target["label"],
            },
            "sources": [],
            "ui_action": ui_action,
        }

    # 3. Các công cụ đọc dữ liệu cá nhân học viên (qua cổng nội bộ tungtung-be)
    if tool_name == "get_my_classes":
        data = await _call_backend_agent_tool(
            "my-classes",
            params={},
            user_id=user_id,
            auth_token=auth_token,
        )
        return {"tool_output": data, "sources": [], "ui_action": None}

    if tool_name == "get_schedule":
        data = await _call_backend_agent_tool(
            "schedule",
            params={
                "date_from": tool_args.get("date_from"),
                "date_to": tool_args.get("date_to"),
            },
            user_id=user_id,
            auth_token=auth_token,
        )
        return {"tool_output": data, "sources": [], "ui_action": None}

    if tool_name == "get_current_homework":
        data = await _call_backend_agent_tool(
            "current-homework",
            params={"class_id": tool_args.get("class_id")},
            user_id=user_id,
            auth_token=auth_token,
        )
        return {"tool_output": data, "sources": [], "ui_action": None}

    if tool_name == "get_unread_notifications":
        limit = min(max(int(tool_args.get("limit") or 5), 1), 5)
        data = await _call_backend_agent_tool(
            "unread-notifications",
            params={"limit": limit},
            user_id=user_id,
            auth_token=auth_token,
        )
        return {"tool_output": data, "sources": [], "ui_action": None}

    if tool_name == "summarize_class_posts":
        limit = min(max(int(tool_args.get("limit") or 5), 1), 10)
        data = await _call_backend_agent_tool(
            "class-posts",
            params={
                "class_id": tool_args.get("class_id"),
                "limit": limit,
            },
            user_id=user_id,
            auth_token=auth_token,
        )
        return {"tool_output": data, "sources": [], "ui_action": None}

    if tool_name == "set_target_band":
        try:
            band_val = float(tool_args.get("target_band"))
        except (TypeError, ValueError):
            return {
                "tool_output": {
                    "status": "invalid_target_band",
                    "message": "Giá trị target_band không hợp lệ.",
                },
                "sources": [],
                "ui_action": None,
            }
        if band_val < 0.0 or band_val > 9.0 or (round(band_val * 2) != band_val * 2):
            return {
                "tool_output": {
                    "status": "invalid_target_band",
                    "message": "Điểm mục tiêu IELTS phải nằm trong khoảng 0.0 – 9.0 với bước nhảy 0.5.",
                },
                "sources": [],
                "ui_action": None,
            }
        data = await _call_backend_agent_tool(
            "target-band",
            json_body={
                "target_band": band_val,
                "target_cefr": tool_args.get("target_cefr"),
            },
            method="PUT",
            user_id=user_id,
            auth_token=auth_token,
        )
        return {"tool_output": data, "sources": [], "ui_action": None}

    return {
        "tool_output": {"status": "unknown_tool", "message": f"Không hỗ trợ công cụ {tool_name}"},
        "sources": [],
        "ui_action": None,
    }

