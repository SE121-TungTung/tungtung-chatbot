import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agent.orchestrator import (
    AgentOrchestrator,
    build_agent_system_instruction,
    reset_agent_quota_for_user,
)
from app.agent.tools import (
    GUEST_STUDENT_NAVIGATE_ROUTES,
    PUBLIC_TOOL_NAMES,
    STUDENT_NAVIGATE_ROUTES,
    STUDENT_ONLY_TOOL_NAMES,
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


def test_role_tool_declarations_guest_vs_guest_student_vs_student():
    guest_decls = get_allowed_tools_for_role("guest")
    assert tuple(d.name for d in guest_decls) == PUBLIC_TOOL_NAMES
    assert get_allowed_routes_for_role("guest") == {}

    gs_decls = get_allowed_tools_for_role("guest_student")
    expected_gs = PUBLIC_TOOL_NAMES + (
        "navigate",
        "get_my_quota_status",
        "get_my_test_attempts_summary",
        "get_my_flashcard_progress",
    )
    assert tuple(d.name for d in gs_decls) == expected_gs

    gs_nav = next(d for d in gs_decls if d.name == "navigate")
    gs_nav_enum = gs_nav.parameters_json_schema["properties"]["route_key"]["enum"]
    assert gs_nav_enum == list(GUEST_STUDENT_NAVIGATE_ROUTES.keys())
    assert "student_class" not in gs_nav_enum
    assert "student_invoices" not in gs_nav_enum

    st_decls = get_allowed_tools_for_role("student")
    expected_st = PUBLIC_TOOL_NAMES + STUDENT_ONLY_TOOL_NAMES + (
        "get_my_quota_status",
        "get_my_test_attempts_summary",
        "get_my_flashcard_progress",
        "get_my_invoices_summary",
        "get_my_roadmap_today",
    )
    assert tuple(d.name for d in st_decls) == expected_st

    st_nav = next(d for d in st_decls if d.name == "navigate")
    st_nav_enum = st_nav.parameters_json_schema["properties"]["route_key"]["enum"]
    assert st_nav_enum == list(STUDENT_NAVIGATE_ROUTES.keys())

    for tool_name in (
        "get_my_quota_status",
        "get_my_test_attempts_summary",
        "get_my_flashcard_progress",
        "get_my_invoices_summary",
        "get_my_roadmap_today",
    ):
        assert tool_name in TOOL_STATUS_LABELS


@pytest.mark.asyncio
async def test_guest_student_rbac_and_navigation_isolation():
    for forbidden_tool in (
        "get_my_invoices_summary",
        "get_my_roadmap_today",
        "get_my_classes",
        "set_target_band",
    ):
        args = {"target_band": 7.0} if forbidden_tool == "set_target_band" else {}
        res = await execute_agent_tool(
            forbidden_tool,
            args,
            user_role="guest_student",
            user_id="gs-user-1",
        )
        assert res["tool_output"]["status"] == "forbidden"
        assert res["ui_action"] is None

    for disallowed_route in ("student_invoices", "student_class", "student_roadmap"):
        res_nav = await execute_agent_tool(
            "navigate",
            {"route_key": disallowed_route},
            user_role="guest_student",
            user_id="gs-user-1",
        )
        assert res_nav["tool_output"]["status"] == "invalid_route_key"
        assert res_nav["tool_output"]["allowed_route_keys"] == list(GUEST_STUDENT_NAVIGATE_ROUTES.keys())
        assert res_nav["ui_action"] is None

    for route_key, meta in GUEST_STUDENT_NAVIGATE_ROUTES.items():
        res_ok = await execute_agent_tool(
            "navigate",
            {"route_key": route_key},
            user_role="guest_student",
            user_id="gs-user-1",
        )
        assert res_ok["tool_output"]["status"] == "ok"
        assert res_ok["ui_action"] == {
            "action": "navigate",
            "route_key": route_key,
            "route": meta["route"],
            "label": meta["label"],
        }

    # Guest (unauthenticated) cannot call Phase B personal tools
    for tool_name in (
        "get_my_quota_status",
        "get_my_test_attempts_summary",
        "get_my_flashcard_progress",
        "get_my_invoices_summary",
        "get_my_roadmap_today",
    ):
        res_guest = await execute_agent_tool(tool_name, {}, user_role="guest")
        assert res_guest["tool_output"]["status"] == "forbidden"


@pytest.mark.asyncio
async def test_phase_b_tool_executors_call_expected_backend_endpoints():
    captured_calls: List[Dict[str, Any]] = []

    async def fake_backend_call(
        tool_endpoint: str,
        params=None,
        json_body=None,
        method: str = "GET",
        user_id=None,
        auth_token=None,
        require_auth: bool = True,
    ):
        captured_calls.append(
            {
                "endpoint": tool_endpoint,
                "params": params,
                "method": method,
                "user_id": user_id,
                "require_auth": require_auth,
            }
        )
        return {"ok": True, "endpoint": tool_endpoint}

    with patch("app.agent.tools._call_backend_agent_tool", side_effect=fake_backend_call):
        r1 = await execute_agent_tool("get_my_quota_status", {}, user_role="guest_student", user_id="gs-1")
        r2 = await execute_agent_tool("get_my_test_attempts_summary", {"limit": 50}, user_role="guest_student", user_id="gs-1")
        r3 = await execute_agent_tool("get_my_flashcard_progress", {}, user_role="guest_student", user_id="gs-1")
        r4 = await execute_agent_tool("get_my_invoices_summary", {"limit": 0}, user_role="student", user_id="st-1")
        r5 = await execute_agent_tool("get_my_roadmap_today", {}, user_role="student", user_id="st-1")

    assert [c["endpoint"] for c in captured_calls] == [
        "me/quota-status",
        "me/test-attempts",
        "me/flashcard-progress",
        "me/invoices-summary",
        "me/roadmap-today",
    ]
    assert captured_calls[1]["params"] == {"limit": 10}
    assert captured_calls[3]["params"] == {"limit": 10}  # 0 or None -> default 10, clamped [1, 10]
    assert all(c["require_auth"] is True for c in captured_calls)
    assert r1["tool_output"]["endpoint"] == "me/quota-status"
    assert r2["tool_output"]["endpoint"] == "me/test-attempts"
    assert r3["tool_output"]["endpoint"] == "me/flashcard-progress"
    assert r4["tool_output"]["endpoint"] == "me/invoices-summary"
    assert r5["tool_output"]["endpoint"] == "me/roadmap-today"


@pytest.mark.asyncio
async def test_phase_b_tool_http_transport_and_orchestrator_scripted_turns():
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
            if url.endswith("/me/quota-status"):
                return MockResponse({"role": "guest_student", "chatbot": {"used": 3, "limit": 10, "remaining": 7}})
            if url.endswith("/me/test-attempts"):
                return MockResponse({"total_attempts": 1, "attempts": [{"test_title": "IELTS Mock 1", "band_score": 6.5}]})
            if url.endswith("/me/flashcard-progress"):
                return MockResponse({"deck_count": 2, "due_cards": 5})
            if url.endswith("/me/invoices-summary"):
                return MockResponse({"pending_count": 1, "pending_total_vnd": 8500000.0})
            if url.endswith("/me/roadmap-today"):
                return MockResponse({"has_roadmap": True, "target_band": 7.5, "weakest_skill": "writing"})
            return MockResponse({})

    with patch("app.agent.tools.httpx.AsyncClient", MockAsyncClient):
        gs_client = ScriptedGenAIClient(
            [
                FakeGenAIResponse(
                    function_calls=[
                        FakeFunctionCall("get_my_quota_status", {}),
                        FakeFunctionCall("navigate", {"route_key": "guest_flashcards"}),
                    ]
                ),
                FakeGenAIResponse(text="Bạn còn 7/10 lượt AI Chatbot hôm nay. Mình đã mở trang Flashcard FSRS cho bạn."),
            ]
        )
        orch_gs = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=gs_client)
        res_gs = await orch_gs.run_turn(
            message="Hôm nay mình còn bao nhiêu lượt AI và mở giúp mình Flashcard",
            user_role="guest_student",
            user_id="gs-99",
        )
        assert res_gs["mode"] == "agent"
        assert res_gs["steps_used"] == 2
        assert res_gs["ui_actions"][0]["route"] == "/student/flashcards"
        assert "7/10" in res_gs["reply"]

        st_client = ScriptedGenAIClient(
            [
                FakeGenAIResponse(
                    function_calls=[
                        FakeFunctionCall("get_my_invoices_summary", {"limit": 5}),
                        FakeFunctionCall("get_my_roadmap_today", {}),
                    ]
                ),
                FakeGenAIResponse(text="Bạn có 1 hóa đơn chờ thanh toán 8.500.000đ và mục tiêu lộ trình hôm nay là Writing 7.5."),
            ]
        )
        orch_st = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=st_client)
        res_st = await orch_st.run_turn(
            message="Xem giúp mình học phí còn nợ và lộ trình hôm nay",
            user_role="student",
            user_id="st-99",
        )
        assert res_st["mode"] == "agent"
        assert res_st["steps_used"] == 2
        assert "8.500.000đ" in res_st["reply"]

    assert len(http_requests) == 3
    assert http_requests[0]["url"].endswith("/chatbot/agent-tools/me/quota-status")
    assert http_requests[0]["headers"]["x-agent-user-id"] == "gs-99"
    assert http_requests[1]["url"].endswith("/chatbot/agent-tools/me/invoices-summary")
    assert http_requests[1]["params"] == {"limit": 5}
    assert http_requests[2]["url"].endswith("/chatbot/agent-tools/me/roadmap-today")

    gs_instr = build_agent_system_instruction("guest_student")
    assert "get_my_quota_status" in gs_instr
    assert "get_my_test_attempts_summary" in gs_instr
    assert "get_my_flashcard_progress" in gs_instr
    assert "guest_flashcards" in gs_instr

    st_instr = build_agent_system_instruction("student")
    assert "get_my_invoices_summary" in st_instr
    assert "get_my_roadmap_today" in st_instr
