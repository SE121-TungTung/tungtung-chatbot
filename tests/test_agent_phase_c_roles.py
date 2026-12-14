import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agent.orchestrator import (
    AgentOrchestrator,
    build_agent_system_instruction,
    reset_agent_quota_for_user,
)
from app.agent.tools import (
    ADMIN_NAVIGATE_ROUTES,
    GUEST_STUDENT_NAVIGATE_ROUTES,
    PUBLIC_TOOL_NAMES,
    ROLE_TOOL_MATRIX,
    STUDENT_NAVIGATE_ROUTES,
    STUDENT_ONLY_TOOL_NAMES,
    TEACHER_NAVIGATE_ROUTES,
    TOOL_STATUS_LABELS,
    execute_agent_tool,
    get_allowed_routes_for_role,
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
    def __init__(self, text: str = "", function_calls: Optional[List[FakeFunctionCall]] = None):
        self.text = text
        self.function_calls = function_calls or []
        self.candidates = [FakeCandidate(content=FakeCandidateContent())]


class ScriptedModelsAPI:
    def __init__(self, scripted_responses: List[Any]):
        self.scripted_responses = list(scripted_responses)

    def generate_content(self, model: str, contents: Any, config: Any = None) -> Any:
        if not self.scripted_responses:
            return FakeGenAIResponse(text="Phản hồi mặc định.")
        return self.scripted_responses.pop(0)


class ScriptedGenAIClient:
    def __init__(self, scripted_responses: List[Any]):
        self.models = ScriptedModelsAPI(scripted_responses)


class DummyRAGProvider:
    def generate_response(self, context, question, history=None, user_role="student") -> str:
        return "RAG fallback"

    def generate_response_stream(self, context, question, history=None, user_role="student"):
        yield "RAG fallback"


def test_full_8_role_tool_matrix_and_navigation_routes():
    expected_matrix = {
        "guest": PUBLIC_TOOL_NAMES,
        "guest_student": PUBLIC_TOOL_NAMES
        + (
            "navigate",
            "get_my_quota_status",
            "get_my_test_attempts_summary",
            "get_my_flashcard_progress",
        ),
        "student": PUBLIC_TOOL_NAMES
        + STUDENT_ONLY_TOOL_NAMES
        + (
            "get_my_quota_status",
            "get_my_test_attempts_summary",
            "get_my_flashcard_progress",
            "get_my_invoices_summary",
            "get_my_roadmap_today",
        ),
        "teacher": PUBLIC_TOOL_NAMES
        + (
            "navigate",
            "get_teaching_schedule",
            "get_pending_grading_count",
        ),
        "ta": PUBLIC_TOOL_NAMES
        + (
            "navigate",
            "get_teaching_schedule",
            "get_pending_grading_count",
        ),
        "office_admin": PUBLIC_TOOL_NAMES
        + (
            "navigate",
            "get_center_operations_summary",
        ),
        "center_admin": PUBLIC_TOOL_NAMES
        + (
            "navigate",
            "get_center_operations_summary",
        ),
        "system_admin": PUBLIC_TOOL_NAMES
        + (
            "navigate",
            "get_center_operations_summary",
        ),
    }

    assert set(ROLE_TOOL_MATRIX.keys()) == set(expected_matrix.keys())
    assert len(ROLE_TOOL_MATRIX) == 8

    for role, expected_tools in expected_matrix.items():
        decls = get_allowed_tools_for_role(role)
        assert tuple(d.name for d in decls) == expected_tools

    # Verify navigate routes per role
    assert get_allowed_routes_for_role("guest") == {}
    assert get_allowed_routes_for_role("guest_student") == GUEST_STUDENT_NAVIGATE_ROUTES
    assert get_allowed_routes_for_role("student") == STUDENT_NAVIGATE_ROUTES
    assert get_allowed_routes_for_role("teacher") == TEACHER_NAVIGATE_ROUTES
    assert get_allowed_routes_for_role("ta") == TEACHER_NAVIGATE_ROUTES
    for admin_role in ("office_admin", "center_admin", "system_admin"):
        assert get_allowed_routes_for_role(admin_role) == ADMIN_NAVIGATE_ROUTES

    # Verify verified FE routes in TEACHER_NAVIGATE_ROUTES and ADMIN_NAVIGATE_ROUTES
    assert {v["route"] for v in TEACHER_NAVIGATE_ROUTES.values()} == {
        "/dashboard",
        "/teacher/classes",
        "/teacher/schedule",
        "/teacher/tests",
        "/messages",
    }
    assert {v["route"] for v in ADMIN_NAVIGATE_ROUTES.values()} == {
        "/dashboard",
        "/admin/leads",
        "/admin/courses",
        "/admin/classes",
        "/admin/users",
        "/admin/system/chatbot-documents",
        "/messages",
    }

    # Verify FunctionDeclaration navigate enums match role routes
    teacher_nav = next(d for d in get_allowed_tools_for_role("teacher") if d.name == "navigate")
    assert teacher_nav.parameters_json_schema["properties"]["route_key"]["enum"] == list(
        TEACHER_NAVIGATE_ROUTES.keys()
    )
    admin_nav = next(d for d in get_allowed_tools_for_role("center_admin") if d.name == "navigate")
    assert admin_nav.parameters_json_schema["properties"]["route_key"]["enum"] == list(
        ADMIN_NAVIGATE_ROUTES.keys()
    )

    for tool_name in (
        "get_teaching_schedule",
        "get_pending_grading_count",
        "get_center_operations_summary",
    ):
        assert tool_name in TOOL_STATUS_LABELS


@pytest.mark.asyncio
async def test_phase_c_rbac_and_route_isolation():
    # 1. Teacher & TA cannot access admin or student tools/routes
    for staff_role in ("teacher", "ta"):
        for forbidden_tool in (
            "get_center_operations_summary",
            "get_my_classes",
            "get_my_invoices_summary",
            "get_my_quota_status",
            "set_target_band",
        ):
            args = {"target_band": 7.0} if forbidden_tool == "set_target_band" else {}
            res = await execute_agent_tool(forbidden_tool, args, user_role=staff_role, user_id="staff-1")
            assert res["tool_output"]["status"] == "forbidden"
            assert res["ui_action"] is None

        for bad_route in ("admin_leads", "admin_users", "student_invoices", "guest_tests"):
            res_nav = await execute_agent_tool(
                "navigate",
                {"route_key": bad_route},
                user_role=staff_role,
                user_id="staff-1",
            )
            assert res_nav["tool_output"]["status"] == "invalid_route_key"
            assert res_nav["tool_output"]["allowed_route_keys"] == list(TEACHER_NAVIGATE_ROUTES.keys())

        res_ok = await execute_agent_tool(
            "navigate",
            {"route_key": "teacher_schedule"},
            user_role=staff_role,
            user_id="staff-1",
        )
        assert res_ok["tool_output"]["status"] == "ok"
        assert res_ok["ui_action"]["route"] == "/teacher/schedule"

    # 2. Admins cannot access teacher or student personal tools/routes
    for admin_role in ("office_admin", "center_admin", "system_admin"):
        for forbidden_tool in (
            "get_teaching_schedule",
            "get_pending_grading_count",
            "get_my_classes",
            "get_my_invoices_summary",
            "get_my_roadmap_today",
            "set_target_band",
        ):
            args = {"target_band": 7.0} if forbidden_tool == "set_target_band" else {}
            res = await execute_agent_tool(forbidden_tool, args, user_role=admin_role, user_id="admin-1")
            assert res["tool_output"]["status"] == "forbidden"
            assert res["ui_action"] is None

        for bad_route in ("teacher_schedule", "teacher_classes", "student_class", "guest_flashcards"):
            res_nav = await execute_agent_tool(
                "navigate",
                {"route_key": bad_route},
                user_role=admin_role,
                user_id="admin-1",
            )
            assert res_nav["tool_output"]["status"] == "invalid_route_key"
            assert res_nav["tool_output"]["allowed_route_keys"] == list(ADMIN_NAVIGATE_ROUTES.keys())

        res_ok = await execute_agent_tool(
            "navigate",
            {"route_key": "admin_leads"},
            user_role=admin_role,
            user_id="admin-1",
        )
        assert res_ok["tool_output"]["status"] == "ok"
        assert res_ok["ui_action"]["route"] == "/admin/leads"

    # 3. Learners & guests cannot access teacher/admin operational tools
    for non_staff_role in ("guest", "guest_student", "student"):
        for op_tool in (
            "get_teaching_schedule",
            "get_pending_grading_count",
            "get_center_operations_summary",
        ):
            res = await execute_agent_tool(op_tool, {}, user_role=non_staff_role, user_id="u-1")
            assert res["tool_output"]["status"] == "forbidden"


@pytest.mark.asyncio
async def test_phase_c_tool_executors_and_orchestrator_scripted_turns():
    reset_agent_quota_for_user()

    class MockResponse:
        def __init__(self, payload: Dict[str, Any]):
            self.status_code = 200
            self._payload = payload

        def json(self):
            return {"data": self._payload}

    http_requests: List[Dict[str, Any]] = []

    class MockAsyncClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url: str, params=None, headers=None):
            http_requests.append({"url": url, "params": params, "headers": headers})
            if url.endswith("/teacher/schedule"):
                return MockResponse(
                    {
                        "date_from": "2026-12-14",
                        "date_to": "2026-12-21",
                        "total_sessions": 2,
                        "sessions": [{"class_name": "IELTS Fighter K10", "date": "2026-12-15"}],
                    }
                )
            if url.endswith("/teacher/pending-grading"):
                return MockResponse({"pending_count": 4, "pending_attempts": []})
            if url.endswith("/admin/operations-summary"):
                return MockResponse(
                    {
                        "active_courses_count": 5,
                        "open_classes_count": 3,
                        "ongoing_classes_count": 8,
                        "average_class_fill_rate_percent": 81.2,
                        "new_leads_count": 14,
                        "active_students_count": 150,
                        "guest_students_count": 42,
                    }
                )
            return MockResponse({})

    with patch("app.agent.tools.httpx.AsyncClient", MockAsyncClient):
        # Teacher scripted turn: schedule + pending grading + navigate
        teacher_client = ScriptedGenAIClient(
            [
                FakeGenAIResponse(
                    function_calls=[
                        FakeFunctionCall(
                            "get_teaching_schedule",
                            {"date_from": "2026-12-14", "date_to": "2026-12-21"},
                        ),
                        FakeFunctionCall("get_pending_grading_count", {}),
                        FakeFunctionCall("navigate", {"route_key": "teacher_tests"}),
                    ]
                ),
                FakeGenAIResponse(
                    text="Thầy/cô có 2 buổi dạy trong tuần và 4 bài tự luận đang chờ chấm. Em đã mở trang Quản lý đề thi & Chấm bài."
                ),
            ]
        )
        orch_teacher = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=teacher_client)
        res_teacher = await orch_teacher.run_turn(
            message="Tuần này tôi có lịch dạy nào và còn bao nhiêu bài chờ chấm? Mở trang đề thi giúp tôi",
            user_role="teacher",
            user_id="teacher-1",
        )
        assert res_teacher["mode"] == "agent"
        assert res_teacher["steps_used"] == 3
        assert res_teacher["ui_actions"][0]["route"] == "/teacher/tests"
        assert "4 bài tự luận" in res_teacher["reply"]

        # TA scripted turn: pending grading
        ta_client = ScriptedGenAIClient(
            [
                FakeGenAIResponse(
                    function_calls=[FakeFunctionCall("get_pending_grading_count", {})]
                ),
                FakeGenAIResponse(text="Hiện lớp anh/chị hỗ trợ có 4 bài thi tự luận chờ chấm."),
            ]
        )
        orch_ta = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=ta_client)
        res_ta = await orch_ta.run_turn(
            message="Lớp tôi trợ giảng còn bài nào chờ chấm không?",
            user_role="ta",
            user_id="ta-1",
        )
        assert res_ta["mode"] == "agent"
        assert res_ta["steps_used"] == 1

        # Admin scripted turn: center operations summary + navigate
        admin_client = ScriptedGenAIClient(
            [
                FakeGenAIResponse(
                    function_calls=[
                        FakeFunctionCall("get_center_operations_summary", {}),
                        FakeFunctionCall("navigate", {"route_key": "admin_leads"}),
                    ]
                ),
                FakeGenAIResponse(
                    text="Trung tâm hiện có 5 khóa học hoạt động, 8 lớp đang dạy (tỷ lệ lấp đầy 81.2%) và 14 leads mới. Tôi đã mở trang Quản lý Leads."
                ),
            ]
        )
        orch_admin = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=admin_client)
        res_admin = await orch_admin.run_turn(
            message="Tổng hợp vận hành trung tâm hôm nay và mở trang Leads",
            user_role="center_admin",
            user_id="admin-99",
        )
        assert res_admin["mode"] == "agent"
        assert res_admin["steps_used"] == 2
        assert res_admin["ui_actions"][0]["route"] == "/admin/leads"
        assert "81.2%" in res_admin["reply"]

    assert [req["url"].split("/agent-tools/")[-1] for req in http_requests] == [
        "teacher/schedule",
        "teacher/pending-grading",
        "teacher/pending-grading",
        "admin/operations-summary",
    ]
    assert http_requests[0]["params"] == {"date_from": "2026-12-14", "date_to": "2026-12-21"}
    assert http_requests[0]["headers"]["x-agent-user-id"] == "teacher-1"
    assert http_requests[2]["headers"]["x-agent-user-id"] == "ta-1"
    assert http_requests[3]["headers"]["x-agent-user-id"] == "admin-99"

    for staff_role in ("teacher", "ta"):
        instr = build_agent_system_instruction(staff_role)
        assert "get_teaching_schedule" in instr
        assert "get_pending_grading_count" in instr
        assert "teacher_schedule" in instr

    for admin_role in ("office_admin", "center_admin", "system_admin"):
        instr = build_agent_system_instruction(admin_role)
        assert "get_center_operations_summary" in instr
        assert "admin_leads" in instr
        assert "PII" in instr
