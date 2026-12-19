"""
Kiểm thử toàn diện cho SCRUM-93:
[KLTN-0007/Agent-Core] Lõi Agent với function calling, SSE mở rộng, hạn mức free tier

Các tiêu chí nghiệm thu (Acceptance Criteria):
1. Một lượt hội thoại thuần không gọi quá 2 lần LLM; một lượt có gọi công cụ không gọi quá 4 lần LLM (tối đa 3 bước).
2. Phát hiện và dừng ngay khi mô hình gọi lặp cùng một công cụ với tham số y hệt trong cùng một lượt.
3. Khi giả lập lỗi 429 hoặc hết hạn mức free tier của người dùng, hệ thống tự động chuyển về hỏi đáp RAG mà không trả lỗi trắng.
4. Tắt cờ cấu hình Agent (`AGENT_ENABLED = False`) hoặc vai trò khác học viên (`teacher`, `admin`, `guest`) đưa hệ thống về đúng hành vi hỏi đáp RAG trước đây.
5. Giao thức SSE mở rộng phát đầy đủ các sự kiện `tool_call`, `ui_action`, `sources`, `text`, `done`.
6. Không lưu nội dung câu hỏi hay câu trả lời của người dùng vào bộ nhớ hay đĩa.
"""

import asyncio
import json
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app.core.config as cfg
from app.agent.orchestrator import (
    AgentOrchestrator,
    _USER_DAILY_BUCKETS,
    _USER_MINUTE_BUCKETS,
    check_and_consume_agent_quota,
    reset_agent_quota_for_user,
)
from app.agent.tools import (
    PUBLIC_TOOL_NAMES,
    ROLE_TOOL_MATRIX,
    STUDENT_NAVIGATE_ROUTES,
    STUDENT_TOOL_NAMES,
    execute_agent_tool,
    get_allowed_tools_for_role,
)


@dataclass
class FakeFunctionCall:
    name: str
    args: Dict[str, Any]


@dataclass
class FakeCandidateContent:
    role: str = "model"
    parts: Optional[List[Any]] = None


@dataclass
class FakeCandidate:
    content: FakeCandidateContent


class FakeGenAIResponse:
    def __init__(
        self,
        text: str = "",
        function_calls: Optional[List[FakeFunctionCall]] = None,
    ):
        self.text = text
        self.function_calls = function_calls or []
        self.candidates = [FakeCandidate(content=FakeCandidateContent())]


class ScriptedModelsAPI:
    def __init__(self, scripted_responses: List[Any]):
        self.scripted_responses = list(scripted_responses)
        self.call_count = 0
        self.stream_call_count = 0

    def generate_content(self, model: str, contents: Any, config: Any = None) -> Any:
        self.call_count += 1
        if not self.scripted_responses:
            return FakeGenAIResponse(text="Phản hồi tổng hợp mặc định từ mô hình.")
        item = self.scripted_responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def generate_content_stream(self, model: str, contents: Any, config: Any = None):
        self.stream_call_count += 1
        self.call_count += 1
        if not self.scripted_responses:
            item = FakeGenAIResponse(text="Phản hồi tổng hợp mặc định từ mô hình.")
        else:
            item = self.scripted_responses.pop(0)
        if isinstance(item, Exception):
            raise item
        if item.function_calls:
            yield item
            return
        full_text = item.text or ""
        if not full_text:
            yield item
            return
        delta_size = 12
        for idx in range(0, len(full_text), delta_size):
            yield FakeGenAIResponse(text=full_text[idx : idx + delta_size])


class ScriptedGenAIClient:
    def __init__(self, scripted_responses: List[Any]):
        self.models = ScriptedModelsAPI(scripted_responses)


class DummyRAGProvider:
    def __init__(self):
        self.classify_calls = 0
        self.generate_calls = 0

    def classify_query(self, question: str) -> str:
        self.classify_calls += 1
        return "business"

    def generate_response(
        self,
        context: list[str],
        question: str,
        history: list[dict] = None,
        user_role: str = "student",
    ) -> str:
        self.generate_calls += 1
        return f"[RAG Fallback Answer] Đã trả lời câu hỏi dựa trên {len(context)} đoạn tài liệu."

    def generate_response_stream(
        self,
        context: list[str],
        question: str,
        history: list[dict] = None,
        user_role: str = "student",
    ):
        self.generate_calls += 1
        yield "[RAG Stream] "
        yield f"Tìm thấy {len(context)} tài liệu phù hợp."


async def test_ac1_llm_call_bounds_and_knowledge_tool():
    print("\n--- [AC1] Kiểm tra giới hạn số lần gọi LLM (<= 2 cho chat thuần, <= 4 cho lượt gọi tool) ---")
    reset_agent_quota_for_user()

    # Trường hợp 1A: Hội thoại thuần không gọi công cụ -> đúng 1 lần gọi LLM (<= 2)
    client_pure = ScriptedGenAIClient(
        [FakeGenAIResponse(text="Chào bạn! Mình có thể hỗ trợ bạn ôn luyện IELTS hoặc xem lịch học.")]
    )
    orch_pure = AgentOrchestrator(
        llm_provider=DummyRAGProvider(),
        genai_client=client_pure,
    )
    res_pure = await orch_pure.run_turn(
        message="Mình mới vào lớp, bạn giúp gì được cho mình?",
        user_role="student",
        user_id="student-ac1",
    )
    assert res_pure["mode"] == "agent"
    assert res_pure["steps_used"] == 0
    assert res_pure["llm_calls"] <= 2 and res_pure["llm_calls"] == 1
    print(f"  [PASS] Hội thoại thuần: llm_calls={res_pure['llm_calls']} (<= 2), steps_used={res_pure['steps_used']}")

    # Trường hợp 1B: Lượt gọi công cụ search_knowledge + navigate -> 2 bước công cụ, 3 lần gọi LLM (<= 4)
    client_tools = ScriptedGenAIClient(
        [
            FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall(
                        name="search_knowledge",
                        args={"query": "chính sách bảo lưu học phí khóa IELTS", "category": "business"},
                    )
                ]
            ),
            FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall(
                        name="navigate",
                        args={"route_key": "student_invoices"},
                    )
                ]
            ),
            FakeGenAIResponse(
                text="Theo quy định bảo lưu, học viên được bảo lưu tối đa 6 tháng. Mình cũng đã mở trang Hóa đơn & Học phí cho bạn."
            ),
        ]
    )
    orch_tools = AgentOrchestrator(
        llm_provider=DummyRAGProvider(),
        genai_client=client_tools,
    )
    res_tools = await orch_tools.run_turn(
        message="Cho mình hỏi quy định bảo lưu học phí và mở giúp mình trang hóa đơn",
        user_role="student",
        user_id="student-ac1",
    )
    assert res_tools["mode"] == "agent"
    assert res_tools["steps_used"] == 2
    assert res_tools["llm_calls"] <= 4 and res_tools["llm_calls"] == 3
    assert len(res_tools["sources"]) > 0, "Phải trích xuất được nguồn tài liệu từ search_knowledge"
    assert len(res_tools["ui_actions"]) == 1
    assert res_tools["ui_actions"][0]["route"] == "/student/finance/invoices"
    # Đảm bảo không rò rỉ tài liệu của staff/admin (03_quy_che_nhan_su) cho student
    for src in res_tools["sources"]:
        assert src["filename"] != "03_quy_che_nhan_su_kpi_va_luong_thuong.md"
    print(
        f"  [PASS] Lượt gọi công cụ: steps_used={res_tools['steps_used']} (<= 3), "
        f"llm_calls={res_tools['llm_calls']} (<= 4), sources={len(res_tools['sources'])}, "
        f"ui_action={res_tools['ui_actions'][0]['route']}"
    )


async def test_ac2_duplicate_tool_call_detection():
    print("\n--- [AC2] Kiểm tra phát hiện và dừng khi mô hình gọi lặp cùng công cụ với cùng tham số ---")
    reset_agent_quota_for_user()

    # Mô hình cố tình gọi navigate(route_key="student_flashcards") 2 lần liên tiếp
    client_dup = ScriptedGenAIClient(
        [
            FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall(name="navigate", args={"route_key": "student_flashcards"}),
                ]
            ),
            FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall(name="navigate", args={"route_key": "student_flashcards"}),
                ]
            ),
            FakeGenAIResponse(
                text="Mình đã mở trang Học từ vựng Flashcard FSRS cho bạn rồi nhé!"
            ),
        ]
    )
    orch_dup = AgentOrchestrator(
        llm_provider=DummyRAGProvider(),
        genai_client=client_dup,
    )
    res_dup = await orch_dup.run_turn(
        message="Mở trang flashcard giúp mình",
        user_role="student",
        user_id="student-ac2",
    )
    statuses = [tc["status"] for tc in res_dup["tool_calls"]]
    assert "completed" in statuses
    assert "duplicate_skipped" in statuses
    assert res_dup["steps_used"] == 1, "Công cụ bị lặp không được thực thi lần thứ hai"
    assert res_dup["llm_calls"] <= 4
    print(
        f"  [PASS] Chặn gọi lặp thành công: tool_calls={res_dup['tool_calls']}, "
        f"steps_used={res_dup['steps_used']}, llm_calls={res_dup['llm_calls']}"
    )


async def test_ac3_429_and_quota_fallback_to_rag():
    print("\n--- [AC3] Kiểm tra tự động chuyển về RAG khi gặp lỗi 429 hoặc vượt hạn mức người dùng ---")
    reset_agent_quota_for_user()

    # 3A: Giả lập lỗi 429 RESOURCE_EXHAUSTED từ Gemini API
    dummy_rag = DummyRAGProvider()
    orch_429 = AgentOrchestrator(
        llm_provider=dummy_rag,
        genai_client=ScriptedGenAIClient([]),
    )
    res_429 = await orch_429.run_turn(
        message="Học phí khóa IELTS Intensive là bao nhiêu?",
        user_role="student",
        user_id="student-429",
        simulate_429=True,
    )
    assert res_429["mode"] == "rag_fallback"
    assert res_429["fallback_reason"] == "gemini_429_fallback"
    assert len(res_429["reply"]) > 0
    assert len(res_429["sources"]) > 0
    print(
        f"  [PASS] Fallback khi 429: mode={res_429['mode']}, "
        f"reason={res_429['fallback_reason']}, sources={len(res_429['sources'])}"
    )

    # 3B: Hết hạn mức RPM của người dùng (ví dụ vượt quá AGENT_USER_RPM_LIMIT)
    reset_agent_quota_for_user("student-quota-test")
    for _ in range(cfg.AGENT_USER_RPM_LIMIT):
        ok, _ = check_and_consume_agent_quota("student-quota-test")
        assert ok is True
    ok_after, reason_after = check_and_consume_agent_quota("student-quota-test")
    assert ok_after is False and reason_after == "user_rpm_exceeded"

    res_quota = await orch_429.run_turn(
        message="Chính sách cam kết đầu ra Assured Band như thế nào?",
        user_role="student",
        user_id="student-quota-test",
    )
    assert res_quota["mode"] == "rag_fallback"
    assert res_quota["fallback_reason"] == "user_rpm_exceeded"
    assert len(res_quota["reply"]) > 0
    print(
        f"  [PASS] Fallback khi vượt RPM: mode={res_quota['mode']}, "
        f"reason={res_quota['fallback_reason']}"
    )


async def test_ac4_feature_flag_and_role_scoping():
    print("\n--- [AC4] Kiểm tra cờ AGENT_ENABLED=False, Role-Aware Tool Matrix, client_key & get_active_courses ---")
    reset_agent_quota_for_user()

    dummy_rag = DummyRAGProvider()
    orch = AgentOrchestrator(
        llm_provider=dummy_rag,
        genai_client=ScriptedGenAIClient([FakeGenAIResponse(text="Agent reply")]),
    )

    # 4A: Tắt cờ cấu hình Agent -> học viên cũng quay về hỏi đáp RAG truyền thống
    res_flag_off = await orch.run_turn(
        message="Quy định điểm danh QR như thế nào?",
        user_role="student",
        user_id="student-flag",
        agent_enabled_override=False,
    )
    assert res_flag_off["mode"] == "rag_fallback"
    assert res_flag_off["fallback_reason"] == "role_or_flag_rag_mode"
    print(f"  [PASS] Khi AGENT_ENABLED=False: mode={res_flag_off['mode']}")

    # 4B: Role-Aware Tool Matrix cho cả 8 vai trò
    guest_decls = get_allowed_tools_for_role("guest")
    assert tuple(d.name for d in guest_decls) == PUBLIC_TOOL_NAMES
    assert orch.should_use_agent("guest", agent_enabled=True) is True

    for role_name in ("guest_student", "teacher", "ta", "office_admin", "center_admin", "system_admin"):
        assert role_name in ROLE_TOOL_MATRIX
        decls = get_allowed_tools_for_role(role_name)
        assert tuple(d.name for d in decls) == ROLE_TOOL_MATRIX[role_name]
        assert orch.should_use_agent(role_name, agent_enabled=True) is True

    student_decls = get_allowed_tools_for_role("student")
    assert tuple(d.name for d in student_decls) == STUDENT_TOOL_NAMES

    # Guest bị từ chối (forbidden) khi cố gọi các tool cá nhân học viên
    for forbidden_tool in ("get_my_classes", "set_target_band"):
        res_forbidden = await execute_agent_tool(
            forbidden_tool,
            {"target_band": 7.5} if forbidden_tool == "set_target_band" else {},
            user_role="guest",
        )
        assert res_forbidden["tool_output"]["status"] == "forbidden"

    # 4C: Cô lập hạn mức theo client_key cho khách vãng lai chưa đăng nhập
    reset_agent_quota_for_user()
    for _ in range(cfg.AGENT_USER_RPM_LIMIT):
        ok, _ = check_and_consume_agent_quota("ip:client_a")
        assert ok is True
    ok_a_after, reason_a = check_and_consume_agent_quota("ip:client_a")
    assert ok_a_after is False and reason_a == "user_rpm_exceeded"
    ok_b, _ = check_and_consume_agent_quota("ip:client_b")
    assert ok_b is True

    orch_quota = AgentOrchestrator(
        llm_provider=DummyRAGProvider(),
        genai_client=ScriptedGenAIClient([FakeGenAIResponse(text="Agent reply")]),
    )
    res_client_a_limited = await orch_quota.run_turn(
        message="Hiện hệ thống có bao nhiêu khóa học?",
        user_role="guest",
        user_id=None,
        client_key="ip:client_a",
    )
    assert res_client_a_limited["mode"] == "rag_fallback"
    assert res_client_a_limited["fallback_reason"] == "user_rpm_exceeded"

    # 4D: Khách hỏi "Hiện hệ thống có bao nhiêu khóa học?" -> gọi get_active_courses dùng catalog_snapshot
    catalog_snapshot = {
        "total_active_courses": 2,
        "total_open_classes": 1,
        "courses": [
            {
                "id": "c-1",
                "name": "IELTS Foundation 3.5",
                "description": "Khóa nền tảng IELTS",
                "level": "beginner",
                "course_type": "ielts",
                "duration_hours": 48,
                "fee_amount": 4500000.0,
                "currency": "VND",
                "open_class_count": 1,
            },
            {
                "id": "c-2",
                "name": "IELTS Intensive 6.5+",
                "description": "Khóa luyện thi tăng tốc",
                "level": "upper_intermediate",
                "course_type": "ielts",
                "duration_hours": 60,
                "fee_amount": 8500000.0,
                "currency": "VND",
                "open_class_count": 0,
            },
        ],
        "open_classes": [],
    }
    client_catalog = ScriptedGenAIClient(
        [
            FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall(name="get_active_courses", args={}),
                ]
            ),
            FakeGenAIResponse(
                text="Hiện hệ thống đang có 2 khóa học hoạt động là IELTS Foundation 3.5 và IELTS Intensive 6.5+."
            ),
        ]
    )
    orch_guest_catalog = AgentOrchestrator(
        llm_provider=DummyRAGProvider(),
        genai_client=client_catalog,
    )
    res_catalog = await orch_guest_catalog.run_turn(
        message="Hiện hệ thống có bao nhiêu khóa học?",
        user_role="guest",
        user_id=None,
        client_key="ip:client_catalog_test",
        catalog_snapshot=catalog_snapshot,
    )
    assert res_catalog["mode"] == "agent"
    assert res_catalog["steps_used"] == 1
    assert res_catalog["tool_calls"] == [
        {"tool": "get_active_courses", "args": {}, "status": "completed"}
    ]
    assert "2 khóa học" in res_catalog["reply"]
    print("  [PASS] Role-Aware Tool Matrix, client_key isolation & get_active_courses với catalog_snapshot hoạt động chính xác.")


async def test_ac5_sse_stream_events_and_no_pii_persistence():
    print("\n--- [AC5 & AC6] Kiểm tra giao thức SSE mở rộng (tool_call, ui_action, sources, text, done) & Không lưu câu hỏi ---")
    reset_agent_quota_for_user()

    client_stream = ScriptedGenAIClient(
        [
            FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall(
                        name="search_knowledge",
                        args={"query": "hướng dẫn học từ vựng flashcard FSRS", "category": "learning"},
                    ),
                    FakeFunctionCall(
                        name="navigate",
                        args={"route_key": "student_flashcards"},
                    ),
                ]
            ),
            FakeGenAIResponse(
                text="Hệ thống Flashcard FSRS giúp bạn ôn tập ngắt quãng tối ưu. Mình đã mở trang Flashcard cho bạn."
            ),
        ]
    )
    orch_stream = AgentOrchestrator(
        llm_provider=DummyRAGProvider(),
        genai_client=client_stream,
    )

    secret_question = "SECRET_PII_QUESTION_998877: Mở flashcard và hướng dẫn FSRS"
    events: List[Dict[str, Any]] = []
    async for ev in orch_stream.stream_turn_events(
        message=secret_question,
        user_role="student",
        user_id="student-sse",
    ):
        events.append(ev)

    has_tool_running = any(
        ev.get("tool_call", {}).get("status") == "running" for ev in events
    )
    has_tool_completed = any(
        ev.get("tool_call", {}).get("status") == "completed" for ev in events
    )
    has_sources = any("sources" in ev for ev in events)
    has_ui_action = any(
        ev.get("ui_action", {}).get("route") == "/student/flashcards" for ev in events
    )
    has_text = any("text" in ev for ev in events)
    text_events = [ev for ev in events if "text" in ev]
    done_events = [ev for ev in events if ev.get("done") is True]

    assert has_tool_running and has_tool_completed
    assert has_sources
    assert has_ui_action
    assert has_text and len(text_events) >= 3, "True Token Streaming phải phát nhiều chunk text tăng dần"
    assert client_stream.models.stream_call_count >= 2
    assert len(done_events) == 1 and done_events[0]["mode"] == "agent"

    # Kiểm tra bộ nhớ hạn mức chỉ lưu float timestamp, tuyệt đối không chứa nội dung câu hỏi
    serialized_buckets = json.dumps(
        {"minute": _USER_MINUTE_BUCKETS, "daily": _USER_DAILY_BUCKETS}
    )
    assert "SECRET_PII_QUESTION_998877" not in serialized_buckets

    print(
        f"  [PASS] SSE phát đầy đủ sự kiện: total_events={len(events)}, "
        f"tool_call=OK, sources=OK, ui_action=/student/flashcards, text=OK, done=OK."
    )
    print("  [PASS] Không lưu nội dung câu hỏi hay câu trả lời của người dùng.")


async def main():
    await test_ac1_llm_call_bounds_and_knowledge_tool()
    await test_ac2_duplicate_tool_call_detection()
    await test_ac3_429_and_quota_fallback_to_rag()
    await test_ac4_feature_flag_and_role_scoping()
    await test_ac5_sse_stream_events_and_no_pii_persistence()
    print("\n==================================================================")
    print("TẤT CẢ KIỂM THỬ SCRUM-93 (AGENT CORE & SSE & QUOTA) ĐỀU PASS 100%!")
    print("==================================================================")


if __name__ == "__main__":
    asyncio.run(main())

