"""
Stub LLM chỉ phục vụ kiểm thử tải hạ tầng (Track A Load Test).
CHỈ kích hoạt khi đồng thời:
  ENV=loadtest  AND  LOADTEST_LLM_MODE=simulated_stream
Trong chế độ này, 0 request được gửi tới Gemini API thật, nhưng TOÀN BỘ
Backend (PostgreSQL Supabase, Redis, SQLAlchemy pool), Chatbot SSE, Qdrant,
BM25 và CrossEncoder Reranker vẫn chạy thật 100%.
"""

import os
import time
from types import SimpleNamespace
from typing import Any, Iterator, List


def is_loadtest_simulated_llm_enabled() -> bool:
    env = os.getenv("ENV", "").strip().lower()
    mode = os.getenv("LOADTEST_LLM_MODE", "").strip().lower()
    return env == "loadtest" and mode == "simulated_stream"


def _extract_last_user_text(contents: Any) -> str:
    if isinstance(contents, str):
        return contents
    if isinstance(contents, list):
        for item in reversed(contents):
            role = getattr(item, "role", None) or (item.get("role") if isinstance(item, dict) else None)
            if role == "user":
                parts = getattr(item, "parts", None) or (item.get("parts") if isinstance(item, dict) else [])
                for p in parts:
                    t = getattr(p, "text", None) or (p.get("text") if isinstance(p, dict) else None)
                    if t:
                        return str(t)
    return ""


def _has_function_response(contents: Any) -> bool:
    if not isinstance(contents, list) or not contents:
        return False
    last = contents[-1]
    parts = getattr(last, "parts", None) or []
    for p in parts:
        if getattr(p, "function_response", None) is not None:
            return True
    return False


def _declared_tool_names(config: Any) -> set[str]:
    names: set[str] = set()
    if config is None:
        return names
    for t_wrap in getattr(config, "tools", None) or []:
        for decl in getattr(t_wrap, "function_declarations", None) or []:
            nm = getattr(decl, "name", "")
            if nm:
                names.add(nm)
    return names


def _pick_tool_call(user_text: str, declared: set[str]):
    q = (user_text or "").lower()
    if any(k in q for k in ("mở ", "trang flashcard", "flashcards")) and "navigate" in declared:
        return SimpleNamespace(name="navigate", args={"route_key": "student_flashcards"})
    if any(k in q for k in ("lớp đang học", "tôi đang học", "danh sách lớp của tôi")) and "get_my_classes" in declared:
        return SimpleNamespace(name="get_my_classes", args={})
    if any(k in q for k in ("lịch học", "buổi học sắp tới")) and "get_schedule" in declared:
        return SimpleNamespace(name="get_schedule", args={})
    if any(k in q for k in ("lịch dạy", "giảng dạy")) and "get_teaching_schedule" in declared:
        return SimpleNamespace(name="get_teaching_schedule", args={})
    if any(k in q for k in ("chờ chấm", "chấm điểm")) and "get_pending_grading_count" in declared:
        return SimpleNamespace(name="get_pending_grading_count", args={})
    if any(k in q for k in ("vận hành", "tình hình trung tâm", "tổng quan trung tâm")) and "get_center_operations_summary" in declared:
        return SimpleNamespace(name="get_center_operations_summary", args={})
    if any(k in q for k in ("lớp nào đang mở", "đang tuyển sinh", "lớp mở")) and "get_open_classes" in declared:
        return SimpleNamespace(name="get_open_classes", args={})
    if any(k in q for k in ("bao nhiêu khóa", "các khóa học đang mở", "khóa học hiện có")) and "get_active_courses" in declared:
        return SimpleNamespace(name="get_active_courses", args={})
    if "search_knowledge" in declared:
        return SimpleNamespace(name="search_knowledge", args={"query": user_text[:200], "category": "all"})
    return None


def _make_response(text: str = "", function_calls: List[Any] | None = None) -> Any:
    fc_list = function_calls or []
    parts = []
    if text:
        parts.append(SimpleNamespace(text=text, function_call=None))
    for fc in fc_list:
        parts.append(SimpleNamespace(text=None, function_call=fc))
    content = SimpleNamespace(role="model", parts=parts)
    return SimpleNamespace(
        text=text,
        function_calls=fc_list,
        candidates=[SimpleNamespace(content=content)],
    )


class _SimulatedModels:
    _STREAM_CHUNKS = [
        "[LOADTEST] ",
        "Hệ thống đã truy xuất dữ liệu thật ",
        "từ backend và kho tri thức TungTung ",
        "thành công qua luồng SSE ",
        "(chế độ mô phỏng LLM, ",
        "không tiêu tốn quota Gemini).",
    ]

    def generate_content(self, model: str, contents: Any, config: Any = None) -> Any:
        declared = _declared_tool_names(config)
        if declared and not _has_function_response(contents):
            time.sleep(0.12)
            user_text = _extract_last_user_text(contents)
            fc = _pick_tool_call(user_text, declared)
            if fc is not None:
                return _make_response(function_calls=[fc])
        time.sleep(0.22)
        return _make_response(text="".join(self._STREAM_CHUNKS))

    def generate_content_stream(self, model: str, contents: Any, config: Any = None) -> Iterator[Any]:
        time.sleep(0.18)
        for chunk in self._STREAM_CHUNKS:
            yield _make_response(text=chunk)
            time.sleep(0.05)


class SimulatedStreamGenAIClient:
    def __init__(self):
        self.models = _SimulatedModels()
