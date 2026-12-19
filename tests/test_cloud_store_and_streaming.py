import os
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agent.orchestrator import AgentOrchestrator, reset_agent_quota_for_user
from app.rag import store
from test_scrum93_agent_core import (
    DummyRAGProvider,
    FakeFunctionCall,
    FakeGenAIResponse,
    ScriptedGenAIClient,
)


def test_reconcile_registry_recovers_after_container_restart():
    """
    Giả lập container HF Space khởi động lại làm mất `registry.json` cục bộ
    nhưng Qdrant vẫn còn points: `reconcile_registry_from_qdrant()` phải khôi phục đủ
    tài liệu và `deterministic_corpus_doc_id()` không nhân đôi 22 file corpus.
    """
    store.ensure_knowledge_base_indexed()
    before_docs = store.get_active_documents()
    assert len(before_docs) >= 22

    id_a = store.deterministic_corpus_doc_id("05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md")
    id_b = store.deterministic_corpus_doc_id("05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md")
    assert id_a == id_b

    # Giả lập mất file registry.json sau khi container restart
    original_registry = list(store.load_registry())
    try:
        store.save_registry([])
        assert len(store.get_active_documents()) == 0

        rec = store.reconcile_registry_from_qdrant()
        assert rec["qdrant_documents"] >= 22
        assert rec["restored_documents"] >= 22

        after_docs = store.get_active_documents()
        assert len(after_docs) >= 22

        # Chạy lại ensure_knowledge_base_indexed không được nhân đôi số chunk hoặc số tài liệu
        before_chunks = store.get_total_chunk_count()
        after_chunks = store.ensure_knowledge_base_indexed()
        assert after_chunks == before_chunks
    finally:
        # Khôi phục trạng thái ban đầu nếu cần
        if original_registry:
            store.reconcile_registry_from_qdrant()


def test_get_vector_store_health_reports_metadata():
    health = store.get_vector_store_health()
    assert health["qdrant_connected"] is True
    assert health["chunker_version"].startswith("v2")
    assert health["total_chunks"] > 0
    assert health["active_documents"] >= 22


@pytest.mark.asyncio
async def test_true_token_streaming_on_final_synthesis_step():
    """
    Kiểm chứng khi đạt giới hạn bước công cụ (steps_used == effective_max_steps = 3),
    bước tổng hợp cuối cùng (`allow_tools=False`) thực hiện stream từng delta token
    trực tiếp qua `generate_content_stream`.
    """
    reset_agent_quota_for_user("stream-final-synth")
    client = ScriptedGenAIClient(
        [
            FakeGenAIResponse(
                function_calls=[FakeFunctionCall("get_active_courses", {})]
            ),
            FakeGenAIResponse(
                function_calls=[FakeFunctionCall("get_open_classes", {})]
            ),
            FakeGenAIResponse(
                function_calls=[FakeFunctionCall("navigate", {"route_key": "student_tests"})]
            ),
            FakeGenAIResponse(
                text="Hệ thống có 4 khóa học IELTS chuẩn và đang mở tuyển sinh 3 lớp mới. Mình đã mở Phòng luyện thi cho bạn."
            ),
        ]
    )
    orch = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=client)

    async def fake_exec(tool_name, tool_args, **kwargs):
        return {
            "tool_output": {"status": "ok", "tool": tool_name},
            "sources": [],
            "ui_action": {"action": "navigate", "route": "/student/tests", "label": "Phòng luyện thi"} if tool_name == "navigate" else None,
        }

    orch._tool_executor = fake_exec

    events = []
    async for ev in orch.stream_turn_events(
        message="Kiểm tra khóa học, lớp mở và đưa mình tới phòng luyện thi",
        user_role="student",
        user_id="stream-final-synth",
    ):
        events.append(ev)

    text_deltas = [ev["text"] for ev in events if "text" in ev]
    done_ev = [ev for ev in events if ev.get("done") is True]

    assert len(text_deltas) >= 5, f"Phải stream nhiều delta nhỏ hơn 48 ký tự: {text_deltas}"
    assert max(len(d) for d in text_deltas) <= 12
    assert "Phòng luyện thi" in "".join(text_deltas)
    assert len(done_ev) == 1
    assert done_ev[0]["steps_used"] == 3
    assert done_ev[0]["llm_calls"] == 4


@pytest.mark.asyncio
async def test_gateway_redis_rpm_exceeded_triggers_smooth_rag_fallback():
    """
    Khi gateway truyền `agent_rpm_exceeded=True`, AgentOrchestrator (cả JSON lẫn SSE)
    chuyển mượt sang `rag_fallback` với `fallback_reason='user_rpm_exceeded'` không văng lỗi 429.
    """
    orch = AgentOrchestrator(llm_provider=DummyRAGProvider(), genai_client=ScriptedGenAIClient([]))

    res = await orch.run_turn(
        message="Học phí khóa IELTS Foundation là bao nhiêu?",
        user_role="student",
        user_id="redis-rpm-user",
        agent_rpm_exceeded=True,
        gateway_rpm_checked=True,
    )
    assert res["mode"] == "rag_fallback"
    assert res["fallback_reason"] == "user_rpm_exceeded"
    assert "[RAG Fallback Answer]" in res["reply"]

    stream_events = []
    async for ev in orch.stream_turn_events(
        message="Học phí khóa IELTS Foundation là bao nhiêu?",
        user_role="student",
        user_id="redis-rpm-user",
        agent_rpm_exceeded=True,
        gateway_rpm_checked=True,
    ):
        stream_events.append(ev)

    done = [ev for ev in stream_events if ev.get("done") is True]
    assert len(done) == 1
    assert done[0]["mode"] == "rag_fallback"
    assert done[0]["fallback_reason"] == "user_rpm_exceeded"
