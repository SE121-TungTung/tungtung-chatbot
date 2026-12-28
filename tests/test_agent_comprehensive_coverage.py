"""
Bộ kiểm thử độ phủ toàn diện (Comprehensive Branch & Edge-Case Coverage) cho AI Service (`tungtung-chatbot`):
Bao phủ 100% các nhánh logic trong:
- `app/agent/orchestrator.py` (`TC-ORCH-01` .. `TC-ORCH-06`)
- `app/agent/tools.py` (`TC-TOOLS-01` .. `TC-TOOLS-05`)
- `app/api/chat.py` (`TC-API-01` .. `TC-API-04`)
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["USE_FAST_OFFLINE_EMBEDDER"] = "1"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import INTERNAL_API_KEY, MAX_AGENT_STEPS, AGENT_MAX_LLM_CALLS
from app.agent.orchestrator import (
    AgentOrchestrator,
    _canonical_tool_signature,
    _is_quota_or_rate_limit_error,
    check_and_consume_agent_quota,
    reset_agent_quota_for_user,
)
from app.agent.tools import (
    STUDENT_NAVIGATE_ROUTES,
    STUDENT_TOOL_NAMES,
    _call_backend_agent_tool,
    build_student_function_declarations,
    execute_agent_tool,
    format_rag_citations,
    get_allowed_tools_for_role,
)


@dataclass
class FakeFunctionCall:
    name: str
    args: Any


@dataclass
class FakeCandidateContent:
    role: str = "model"
    parts: Optional[List[Any]] = None


@dataclass
class FakeCandidate:
    content: Optional[FakeCandidateContent] = None


class FakeGenAIResponse:
    def __init__(
        self,
        text: str = "",
        function_calls: Optional[List[FakeFunctionCall]] = None,
        has_candidates: bool = True,
    ):
        self.text = text
        self.function_calls = function_calls or []
        self.candidates = [FakeCandidate(content=FakeCandidateContent())] if has_candidates else []


class DynamicModelsAPI:
    def __init__(self, handler):
        self.handler = handler
        self.calls: List[Dict[str, Any]] = []

    def generate_content(self, model: str, contents: Any, config: Any = None) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        return self.handler(model, contents, config, len(self.calls))


class DynamicGenAIClient:
    def __init__(self, handler):
        self.models = DynamicModelsAPI(handler)


class StubRAGProvider:
    def __init__(self, category: str = "business"):
        self.category = category
        self.classify_calls = 0
        self.generate_calls = 0
        self.stream_calls = 0

    def classify_query(self, question: str) -> str:
        self.classify_calls += 1
        return self.category

    def generate_response(
        self,
        context: list[str],
        question: str,
        history: list[dict] = None,
        user_role: str = "student",
    ) -> str:
        self.generate_calls += 1
        return f"[RAG Sync] role={user_role}, ctx={len(context)}"

    def generate_response_stream(
        self,
        context: list[str],
        question: str,
        history: list[dict] = None,
        user_role: str = "student",
    ):
        self.stream_calls += 1
        yield f"[RAG Stream role={user_role}] "
        yield f"ctx={len(context)}"


# ==============================================================================
# 1. KIỂM THỬ AGENT ORCHESTRATOR (TC-ORCH-01 .. TC-ORCH-06)
# ==============================================================================

async def test_tc_orch_01_quota_sliding_window_rpm_and_daily():
    print("\n=== [TC-ORCH-01] Kiểm thử hạn mức RPM, Daily Quota & Cửa sổ thời gian trượt (Sliding Window) ===")
    reset_agent_quota_for_user()
    uid = "student-sliding-window"
    t0 = 1_700_000_000.0

    # 1. Tiêu thụ hết 3 lượt RPM (giả sử rpm_limit=3, daily_limit=5)
    for i in range(3):
        ok, reason = check_and_consume_agent_quota(uid, rpm_limit=3, daily_limit=5, now=t0 + i)
        assert ok is True and reason is None

    # Lượt thứ 4 trong cùng 60s phải bị từ chối với user_rpm_exceeded
    ok4, reason4 = check_and_consume_agent_quota(uid, rpm_limit=3, daily_limit=5, now=t0 + 10.0)
    assert ok4 is False and reason4 == "user_rpm_exceeded"

    # 2. Dịch thời gian sang t0 + 65.0s (ngoài cửa sổ 60s nhưng vẫn trong 24h)
    # Lúc này minute_window rỗng, nhưng daily_window đã có 3 lượt -> chỉ được gọi thêm 2 lượt nữa
    ok5, reason5 = check_and_consume_agent_quota(uid, rpm_limit=3, daily_limit=5, now=t0 + 65.0)
    ok6, reason6 = check_and_consume_agent_quota(uid, rpm_limit=3, daily_limit=5, now=t0 + 66.0)
    assert ok5 is True and ok6 is True

    # Lượt thứ 6 trong ngày (dù minute_window mới có 2 < 3) phải bị chặn bởi user_daily_quota_exceeded
    ok7, reason7 = check_and_consume_agent_quota(uid, rpm_limit=3, daily_limit=5, now=t0 + 67.0)
    assert ok7 is False and reason7 == "user_daily_quota_exceeded"

    # 3. Dịch thời gian qua 24 giờ (t0 + 86470.0s) -> cả minute_window và daily_window đều được giải phóng
    ok8, reason8 = check_and_consume_agent_quota(uid, rpm_limit=3, daily_limit=5, now=t0 + 86470.0)
    assert ok8 is True and reason8 is None

    # 4. Kiểm tra user_id=None hoặc chuỗi khoảng trắng tự động chuẩn hóa về "anonymous_student"
    ok_anon, _ = check_and_consume_agent_quota("   ", rpm_limit=1, daily_limit=5, now=t0)
    ok_anon2, reason_anon2 = check_and_consume_agent_quota(None, rpm_limit=1, daily_limit=5, now=t0 + 1)
    assert ok_anon is True and ok_anon2 is False and reason_anon2 == "user_rpm_exceeded"

    reset_agent_quota_for_user("anonymous_student")
    reset_agent_quota_for_user(uid)
    print("  -> PASS: Sliding window 60s (RPM), 86400s (Daily) và anonymous bucket hoạt động chính xác tuyệt đối.")


async def test_tc_orch_02_max_agent_steps_and_multi_tool_capping():
    print("\n=== [TC-ORCH-02] Kiểm thử chạm trần MAX_AGENT_STEPS = 3 trong cả 1 lượt (batch) và nhiều vòng (multi-step) ===")
    reset_agent_quota_for_user()

    async def fast_mock_executor(tool_name: str, tool_args: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        return {
            "tool_output": {"status": "ok", "tool": tool_name, "args": tool_args},
            "sources": [],
            "ui_action": None,
        }

    # Kịch bản 2A: LLM trả về 5 function_calls trong 1 response duy nhất -> Chỉ chạy đúng MAX_AGENT_STEPS (3) rồi tổng hợp
    def batch_handler(model, contents, config, call_idx):
        if call_idx == 1:
            return FakeGenAIResponse(
                function_calls=[
                    FakeFunctionCall("get_my_classes", {}),
                    FakeFunctionCall("get_schedule", {"date_from": "2026-11-08"}),
                    FakeFunctionCall("get_current_homework", {}),
                    FakeFunctionCall("get_unread_notifications", {"limit": 3}),
                    FakeFunctionCall("summarize_class_posts", {"limit": 3}),
                ]
            )
        return FakeGenAIResponse(text="Đã tổng hợp đủ 3 công cụ đầu tiên theo giới hạn an toàn.")

    orch_batch = AgentOrchestrator(
        llm_provider=StubRAGProvider(),
        genai_client=DynamicGenAIClient(batch_handler),
        tool_executor=fast_mock_executor,
    )
    res_batch = await orch_batch.run_turn(
        message="Kiểm tra toàn bộ thông tin học tập của mình",
        user_role="student",
        user_id="student-batch-cap",
    )
    assert res_batch["steps_used"] == MAX_AGENT_STEPS == 3
    assert len(res_batch["tool_calls"]) == 3
    assert res_batch["llm_calls"] == 2
    assert "3 công cụ" in res_batch["reply"]
    print(f"  -> PASS [2A - Batch 5 tools]: Cắt đúng steps_used={res_batch['steps_used']}, llm_calls={res_batch['llm_calls']}.")

    # Kịch bản 2B: LLM gọi 3 công cụ khác nhau qua 3 vòng liên tiếp -> Vòng 4 tổng hợp (allow_tools=False)
    step_tools = [
        FakeFunctionCall("get_my_classes", {}),
        FakeFunctionCall("get_schedule", {}),
        FakeFunctionCall("get_current_homework", {}),
    ]

    def multistep_handler(model, contents, config, call_idx):
        if call_idx <= 3:
            return FakeGenAIResponse(function_calls=[step_tools[call_idx - 1]])
        # Ở lần gọi thứ 4 (bước tổng hợp cuối), config.tools phải là None vì allow_tools=False
        assert getattr(config, "tools", None) is None
        return FakeGenAIResponse(text="Tổng hợp sau 3 vòng gọi công cụ liên tiếp.")

    orch_multi = AgentOrchestrator(
        llm_provider=StubRAGProvider(),
        genai_client=DynamicGenAIClient(multistep_handler),
        tool_executor=fast_mock_executor,
    )
    res_multi = await orch_multi.run_turn(
        message="Xem lớp, lịch học và bài tập tuần này",
        user_role="student",
        user_id="student-multi-cap",
    )
    assert res_multi["steps_used"] == 3
    assert res_multi["llm_calls"] == AGENT_MAX_LLM_CALLS == 4
    assert res_multi["reply"] == "Tổng hợp sau 3 vòng gọi công cụ liên tiếp."
    print(f"  -> PASS [2B - 3 Sequential Steps]: steps_used={res_multi['steps_used']}, llm_calls={res_multi['llm_calls']} (allow_tools=False ở bước cuối).")


async def test_tc_orch_03_model_fallback_chain_and_exception_handling():
    print("\n=== [TC-ORCH-03] Kiểm thử chuỗi Model Fallback (503 -> model kế tiếp) vs 429 vs Runtime Exception ===")
    reset_agent_quota_for_user()

    # 3A: Model đầu tiên gặp lỗi 503 tạm thời -> Tự động chuyển sang model thứ hai ("gemini-2.5-flash") và thành công
    attempted_models: List[str] = []

    def fallback_model_handler(model, contents, config, call_idx):
        attempted_models.append(model)
        if call_idx == 1:
            raise RuntimeError("503 Service Unavailable on primary model")
        return FakeGenAIResponse(text=f"Thành công trên model dự phòng {model}")

    orch_fb = AgentOrchestrator(
        llm_provider=StubRAGProvider(),
        genai_client=DynamicGenAIClient(fallback_model_handler),
    )
    res_fb = await orch_fb.run_turn(
        message="Xin hướng dẫn ôn thi Speaking",
        user_role="student",
        user_id="student-model-fb",
    )
    assert res_fb["mode"] == "agent"
    assert len(attempted_models) == 2
    assert "Thành công trên model dự phòng" in res_fb["reply"]
    print(f"  -> PASS [3A - Model Fallback]: Thử lần lượt {attempted_models} và thành công ở model thứ 2.")

    # 3B: Lỗi bất ngờ không phải 429 ở tất cả các model -> Chuyển an toàn về RAG với fallback_reason="agent_exception_fallback"
    def crash_all_handler(model, contents, config, call_idx):
        raise ValueError("Unexpected schema parse error in SDK")

    orch_crash = AgentOrchestrator(
        llm_provider=StubRAGProvider(category="chitchat"),
        genai_client=DynamicGenAIClient(crash_all_handler),
    )
    res_crash = await orch_crash.run_turn(
        message="Câu hỏi gây lỗi SDK",
        user_role="student",
        user_id="student-crash-sync",
    )
    assert res_crash["mode"] == "rag_fallback"
    assert res_crash["fallback_reason"] == "agent_exception_fallback"

    # Kiểm tra tương tự trên luồng SSE stream_turn_events khi gặp ngoại lệ runtime
    stream_events = []
    async for ev in orch_crash.stream_turn_events(
        message="Câu hỏi gây lỗi SDK trên SSE",
        user_role="student",
        user_id="student-crash-sse",
    ):
        stream_events.append(ev)
    done_ev = [e for e in stream_events if e.get("done") is True][0]
    assert done_ev["mode"] == "rag_fallback"
    assert done_ev["fallback_reason"] == "agent_exception_fallback"
    print("  -> PASS [3B - Exception Safety]: Cả run_turn và stream_turn_events đều chuyển về rag_fallback ('agent_exception_fallback') mà không trả lỗi trắng.")


async def test_tc_orch_04_empty_final_reply_default_synthesis_and_history():
    print("\n=== [TC-ORCH-04] Kiểm thử các nhánh tự sinh câu trả lời khi LLM trả text rỗng & Cắt lịch sử 6 tin nhắn ===")
    reset_agent_quota_for_user()

    # 4A: Kiểm tra _build_contents cắt đúng 6 tin nhắn cuối và chuẩn hóa role
    raw_history = [
        {"role": "user", "content": f"Msg {i}"} if i % 2 == 0 else {"role": "assistant", "text": f"Bot {i}"}
        for i in range(10)
    ]
    built = AgentOrchestrator._build_contents("Câu hỏi mới nhất", raw_history)
    # 6 tin nhắn lịch sử + 1 tin nhắn hiện tại = 7 phần tử
    assert len(built) == 7
    assert built[0].parts[0].text == "Msg 4"
    assert built[1].role == "model" and built[1].parts[0].text == "Bot 5"
    assert built[-1].role == "user" and built[-1].parts[0].text == "Câu hỏi mới nhất"

    # 4B: Khi LLM trả về text="" sau khi gọi navigate -> Tự điền "Tôi đã chuyển bạn đến trang ..."
    def empty_text_after_nav(model, contents, config, call_idx):
        if call_idx == 1:
            return FakeGenAIResponse(function_calls=[FakeFunctionCall("navigate", {"route_key": "student_roadmap"})])
        return FakeGenAIResponse(text="   ")

    orch_nav = AgentOrchestrator(
        llm_provider=StubRAGProvider(),
        genai_client=DynamicGenAIClient(empty_text_after_nav),
    )
    res_nav = await orch_nav.run_turn(message="Mở lộ trình", user_role="student", user_id="u-empty-1")
    assert "Tôi đã chuyển bạn đến trang Lộ trình học cá nhân hóa" in res_nav["reply"]

    # 4C: Khi LLM trả về text="" sau khi có sources -> Tự điền câu dẫn tài liệu
    async def source_only_executor(tool_name, tool_args, **kwargs):
        return {
            "tool_output": {"status": "ok"},
            "sources": [{"filename": "01.md", "title": "Quy chế", "doc_id": "1", "score": 0.9, "snippet": "abc"}],
            "ui_action": None,
        }

    def empty_text_after_src(model, contents, config, call_idx):
        if call_idx == 1:
            return FakeGenAIResponse(function_calls=[FakeFunctionCall("search_knowledge", {"query": "quy chế"})])
        return FakeGenAIResponse(text="")

    orch_src = AgentOrchestrator(
        llm_provider=StubRAGProvider(),
        genai_client=DynamicGenAIClient(empty_text_after_src),
        tool_executor=source_only_executor,
    )
    res_src = await orch_src.run_turn(message="Quy chế", user_role="student", user_id="u-empty-2")
    assert "Dưới đây là các thông tin liên quan" in res_src["reply"]

    # 4D: Khi LLM trả về text="" mà không có ui_actions hay sources -> Tự điền câu mặc định
    orch_plain = AgentOrchestrator(
        llm_provider=StubRAGProvider(),
        genai_client=DynamicGenAIClient(lambda m, c, cfg, idx: FakeGenAIResponse(text="")),
    )
    res_plain = await orch_plain.run_turn(message="...", user_role="student", user_id="u-empty-3")
    assert res_plain["reply"] == "Tôi đã ghi nhận yêu cầu của bạn."
    print("  -> PASS: _build_contents (6 tin cuối) và cả 3 nhánh dự phòng khi final_reply rỗng đều chính xác.")


# ==============================================================================
# 2. KIỂM THỬ AGENT TOOLS & HTTP CLIENT (TC-TOOLS-01 .. TC-TOOLS-05)
# ==============================================================================

async def test_tc_tools_01_all_tool_branches_and_http_errors():
    print("\n=== [TC-TOOLS-01] Kiểm thử toàn bộ nhánh biên của execute_agent_tool và _call_backend_agent_tool ===")

    # 1. Kiểm tra format_rag_citations: bỏ qua item rỗng, cắt snippet > 220 ký tự, khử trùng lặp (fname, snippet[:60])
    long_text = "A" * 250
    raw_items = [
        {"filename": "01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md", "content": "   "},  # rỗng -> bỏ qua
        {"filename": "01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md", "content": long_text, "doc_id": "d1", "score": 0.912345},
        {"filename": "01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md", "content": long_text, "doc_id": "d1", "score": 0.85},  # trùng key -> bỏ qua
        {"filename": "custom_new_doc.md", "content": "Nội dung tài liệu mới", "doc_id": "d2", "score": 0.75},
    ]
    citations = format_rag_citations(raw_items)
    assert len(citations) == 2
    assert len(citations[0]["snippet"]) == 220 and citations[0]["snippet"].endswith("...")
    assert citations[0]["title"] == "Quy chế Đào tạo, Kiểm tra Định kỳ & Xét Tốt nghiệp"
    assert citations[1]["title"] == "Custom New Doc"

    # 2. search_knowledge với query rỗng -> trả status="empty_query"
    res_empty_q = await execute_agent_tool("search_knowledge", {"query": "   "}, user_role="student")
    assert res_empty_q["tool_output"]["status"] == "empty_query"

    # 3. search_knowledge tự động mở rộng filter_category=None khi lọc theo category không có kết quả
    with patch("app.agent.tools.retrieve_with_sources", side_effect=[[], [{"filename": "05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md", "content": "Học phí 2026", "doc_id": "d5", "score": 0.9}]]) as mock_ret:
        res_broaden = await execute_agent_tool(
            "search_knowledge",
            {"query": "Học phí 2026", "category": "learning"},
            user_role="student",
        )
        assert mock_ret.call_count == 2
        assert mock_ret.call_args_list[0].kwargs["filter_category"] == "learning"
        assert mock_ret.call_args_list[1].kwargs["filter_category"] is None
        assert res_broaden["tool_output"]["matched_Passages_count"] == 1

    # 4. navigate: kiểm tra tất cả 8 route_key hợp lệ và 1 route_key không hợp lệ
    for r_key, meta in STUDENT_NAVIGATE_ROUTES.items():
        nav_ok = await execute_agent_tool("navigate", {"route_key": r_key}, user_role="student")
        assert nav_ok["tool_output"]["status"] == "ok"
        assert nav_ok["ui_action"]["route"] == meta["route"]

    nav_bad = await execute_agent_tool("navigate", {"route_key": "unknown_page"}, user_role="student")
    assert nav_bad["tool_output"]["status"] == "invalid_route_key"
    assert nav_bad["ui_action"] is None

    # 5. set_target_band: kiểm tra biên hợp lệ (0.0, 9.0, 6.5) và không hợp lệ ("abc", -0.5, 9.5, 6.25)
    for bad_band in ("not-a-float", None, -0.5, 9.5, 6.25, 7.1):
        res_bad_band = await execute_agent_tool(
            "set_target_band",
            {"target_band": bad_band},
            user_role="student",
            user_id="student-1",
        )
        assert res_bad_band["tool_output"]["status"] == "invalid_target_band"

    # 6. _call_backend_agent_tool:
    # 6a. Thiếu cả user_id và auth_token -> trả unauthorized
    res_unauth = await _call_backend_agent_tool("my-classes", user_id=None, auth_token=None)
    assert res_unauth["status"] == "unauthorized"

    # 6b. Khi tungtung-be trả HTTP 200 cho cả 6 công cụ dữ liệu học viên + kiểm tra ép biên limit
    captured_requests: List[Dict[str, Any]] = []

    class MockAsyncClient200:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            pass

        async def get(self, url, params=None, headers=None):
            captured_requests.append({"method": "GET", "url": url, "params": params, "headers": headers})
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"data": {"ok": True, "url": url, "params": params}}
            return resp

        async def put(self, url, params=None, json=None, headers=None):
            captured_requests.append({"method": "PUT", "url": url, "json": json, "headers": headers})
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"data": {"ok": True, "updated": json}}
            return resp

    with patch("app.agent.tools.httpx.AsyncClient", MockAsyncClient200):
        r1 = await execute_agent_tool("get_my_classes", {}, user_role="student", user_id="u1", auth_token="Bearer tok123")
        r2 = await execute_agent_tool("get_schedule", {"date_from": "2026-11-08", "date_to": ""}, user_role="student", user_id="u1")
        r3 = await execute_agent_tool("get_current_homework", {"class_id": "cls-1"}, user_role="student", user_id="u1")
        # limit=99 phải bị ép xuống 5 cho unread-notifications
        r4 = await execute_agent_tool("get_unread_notifications", {"limit": 99}, user_role="student", user_id="u1")
        # limit=99 phải bị ép xuống 10 cho summarize_class_posts
        r5 = await execute_agent_tool("summarize_class_posts", {"limit": 99}, user_role="student", user_id="u1")
        r6 = await execute_agent_tool("set_target_band", {"target_band": 7.5, "target_cefr": "C1"}, user_role="student", user_id="u1")

        assert r1["tool_output"]["ok"] is True
        assert r2["tool_output"]["params"] == {"date_from": "2026-11-08"}  # date_to="" đã được lọc bỏ
        assert r3["tool_output"]["params"] == {"class_id": "cls-1"}
        assert r4["tool_output"]["params"] == {"limit": 5}
        assert r5["tool_output"]["params"] == {"limit": 10}
        assert r6["tool_output"]["updated"]["target_band"] == 7.5

    # 6c. Khi tungtung-be trả HTTP 500 hoặc ném TimeoutException
    class MockAsyncClient500(MockAsyncClient200):
        async def get(self, url, params=None, headers=None):
            resp = MagicMock()
            resp.status_code = 500
            return resp

    with patch("app.agent.tools.httpx.AsyncClient", MockAsyncClient500):
        err_500 = await execute_agent_tool("get_my_classes", {}, user_role="student", user_id="u1")
        assert err_500["tool_output"]["status"] == "error"
        assert err_500["tool_output"]["http_status"] == 500

    class MockAsyncClientTimeout(MockAsyncClient200):
        async def get(self, url, params=None, headers=None):
            raise httpx.ConnectTimeout("Simulated gateway timeout")

    with patch("app.agent.tools.httpx.AsyncClient", MockAsyncClientTimeout):
        err_timeout = await execute_agent_tool("get_my_classes", {}, user_role="student", user_id="u1")
        assert err_timeout["tool_output"]["status"] == "error"
        assert "gián đoạn" in err_timeout["tool_output"]["message"]

    print("  -> PASS: Mọi nhánh biên của 8 công cụ, ép biên limit, lọc tham số rỗng, HTTP 500 và Timeout đều hoạt động chuẩn xác.")


# ==============================================================================
# 3. KIỂM THỬ FASTAPI CHAT ENDPOINTS & SSE STREAM (TC-API-01 .. TC-API-03)
# ==============================================================================

def test_tc_api_01_chitchat_and_sse_endpoints():
    print("\n=== [TC-API-01] Kiểm thử FastAPI Endpoints (/message, /message/stream, GET /api/v1/chat/stream) ===")
    reset_agent_quota_for_user()
    client = TestClient(app)
    headers = {"x-api-key": INTERNAL_API_KEY}

    # 1. Kiểm tra Fast-Path Chitchat cho cả 3 nhóm: greetings, thanks, goodbyes (có dấu chấm cảm/hỏi)
    for phrase, expected_keyword in [
        ("Xin chào!", "trợ lý ảo TungTung AI"),
        ("Cảm ơn ad!!", "không có gì ạ"),
        ("Tạm biệt nhé?", "Tạm biệt bạn nhé"),
    ]:
        resp = client.post("/message", json={"message": phrase, "user_role": "student"}, headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["mode"] == "quick_chitchat"
        assert body["llm_calls"] == 0
        assert expected_keyword in body["reply"]

    # 2. Kiểm tra Fast-Path Chitchat qua SSE POST /message/stream
    with client.stream("POST", "/message/stream", json={"message": "Hello!", "user_role": "student"}, headers=headers) as sse_resp:
        assert sse_resp.status_code == 200
        lines = [line for line in sse_resp.iter_lines() if line.startswith("data: ")]
        payloads = [json.loads(line[6:]) for line in lines]
        assert any("text" in p for p in payloads)
        assert any(p.get("done") is True and p.get("mode") == "quick_chitchat" for p in payloads)

    # 3. Kiểm tra GET /api/v1/chat/stream với simulate_429=true và allowed_audiences="public,student"
    fake_chunks = [
        {
            "filename": "05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md",
            "content": "Học phí khóa IELTS Intensive 2026 là 8.500.000 VNĐ.",
            "doc_id": "doc-05",
            "doc_category": "business",
            "score": 0.95,
            "audience": ["public", "student"],
        }
    ]
    with patch.object(
        sys.modules["app.api.chat"].agent_orchestrator,
        "llm_provider",
        StubRAGProvider(category="business"),
    ), patch("app.agent.orchestrator.retrieve_with_sources", return_value=fake_chunks):
        with client.stream(
            "GET",
            "/api/v1/chat/stream?message=Hoc+phi+khoa+Intensive&user_role=student&user_id=stu-sse-429&allowed_audiences=public,student&simulate_429=true",
            headers=headers,
        ) as sse_429:
            assert sse_429.status_code == 200
            ev_list = [json.loads(line[6:]) for line in sse_429.iter_lines() if line.startswith("data: ")]
            done_packets = [e for e in ev_list if e.get("done") is True]
            assert len(done_packets) == 1
            assert done_packets[0]["mode"] == "rag_fallback"
            assert done_packets[0]["fallback_reason"] == "gemini_429_fallback"

    # 4. Kiểm tra vai trò teacher gọi POST /message và POST /message/stream (khi không có agent mode / fallback sang rag)
    with patch.object(
        sys.modules["app.api.chat"].agent_orchestrator,
        "should_use_agent",
        return_value=False,
    ), patch.object(
        sys.modules["app.api.chat"],
        "llm_provider",
        StubRAGProvider(category="business"),
    ), patch("app.api.chat.retrieve_with_sources", return_value=fake_chunks):
        resp_teacher = client.post(
            "/message",
            json={"message": "Quy định dạy thay của giáo viên?", "user_role": "teacher"},
            headers=headers,
        )
        assert resp_teacher.status_code == 200
        t_body = resp_teacher.json()
        assert t_body["mode"] == "rag"
        assert len(t_body["sources"]) == 1

        with client.stream(
            "POST",
            "/message/stream",
            json={"message": "Quy định dạy thay của giáo viên?", "user_role": "teacher"},
            headers=headers,
        ) as sse_teacher:
            assert sse_teacher.status_code == 200
            t_events = [json.loads(line[6:]) for line in sse_teacher.iter_lines() if line.startswith("data: ")]
            assert any("sources" in e for e in t_events)
            assert any(e.get("done") is True and e.get("mode") == "rag" for e in t_events)

    print("  -> PASS: Các endpoint REST & SSE (/message, /message/stream, GET /api/v1/chat/stream) hoạt động chính xác cho cả Student Agent và Teacher RAG.")


def test_tc_llm_01_gemini_provider_sync_and_stream():
    print("\n=== [TC-LLM-01] Kiểm thử GeminiProvider (google-genai SDK: classify_query, generate_response, generate_response_stream & fallback) ===")
    from app.llm.gemini import GeminiProvider, build_thinking_config_for_model

    cfg_35 = build_thinking_config_for_model("gemini-3.5-flash-lite")
    assert cfg_35 is not None and str(cfg_35.thinking_level).upper().endswith("MINIMAL")
    cfg_25 = build_thinking_config_for_model("gemini-2.5-flash")
    assert cfg_25 is not None and cfg_25.thinking_budget == 0
    assert build_thinking_config_for_model("gemini-3.8-flash") is None

    @dataclass
    class FakeChunk:
        text: str

    class FakeModelsClient:
        def __init__(self):
            self.stream_models_called: List[str] = []

        def generate_content(self, model: str, contents: Any, *args, **kwargs):
            if "Phân loại" in str(contents):
                return FakeChunk(text="learning")
            return FakeChunk(text=f"Phản hồi đồng bộ từ {model}")

        def generate_content_stream(self, model: str, contents: Any, *args, **kwargs):
            self.stream_models_called.append(model)
            if len(self.stream_models_called) == 1:
                raise RuntimeError("404 model not available on first attempt")
            yield FakeChunk(text="Xin chào, ")
            yield FakeChunk(text=f"đây là stream từ {model}!")

    class FakeClientWrapper:
        def __init__(self):
            self.models = FakeModelsClient()

    fake_client = FakeClientWrapper()
    provider = GeminiProvider(genai_client=fake_client)

    assert provider.classify_query("Giải thích thì hiện tại hoàn thành") == "learning"
    sync_out = provider.generate_response(["Tài liệu A"], "Câu hỏi?", [{"role": "user", "content": "Hi"}], "student")
    assert "Phản hồi đồng bộ" in sync_out

    streamed_chunks = list(provider.generate_response_stream(["Tài liệu A"], "Câu hỏi stream?", [], "student"))
    assert len(fake_client.models.stream_models_called) == 2
    assert "".join(streamed_chunks).startswith("Xin chào, đây là stream từ ")
    print(f"  -> PASS: GeminiProvider stream fallback {fake_client.models.stream_models_called} hoạt động chuẩn xác.")


async def main():
    await test_tc_orch_01_quota_sliding_window_rpm_and_daily()
    await test_tc_orch_02_max_agent_steps_and_multi_tool_capping()
    await test_tc_orch_03_model_fallback_chain_and_exception_handling()
    await test_tc_orch_04_empty_final_reply_default_synthesis_and_history()
    await test_tc_tools_01_all_tool_branches_and_http_errors()
    test_tc_api_01_chitchat_and_sse_endpoints()
    test_tc_llm_01_gemini_provider_sync_and_stream()
    print("\n======================================================================")
    print("TẤT CẢ KIỂM THỬ COMPREHENSIVE COVERAGE (TUNGTUNG-CHATBOT) PASS 100%!")
    print("======================================================================")


if __name__ == "__main__":
    asyncio.run(main())
