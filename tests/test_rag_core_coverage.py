"""Targeted unit tests for tungtung-chatbot RAG chunker, retriever helpers, API, and ingest."""
from __future__ import annotations

import io
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import INTERNAL_API_KEY
from app.main import app
from app.rag.chunker import _extract_h1_title, _split_markdown_sections, chunk_text
from app.rag import retriever


def test_chunker_full_paths():
    assert chunk_text("") == []
    assert chunk_text("   \n  ") == []

    md = """# Quy Chế Đào Tạo
Giới thiệu chung.

## Mục 1: Điểm danh
Học viên phải điểm danh QR đúng giờ mỗi buổi học.

## Mục 2: Thi cuối kỳ
Điều kiện dự thi là đạt tối thiểu 80% chuyên cần.
"""
    assert _extract_h1_title(md) == "Quy Chế Đào Tạo"
    assert _extract_h1_title("## Chỉ có H2") == ""

    secs = _split_markdown_sections(md)
    assert len(secs) >= 3

    chunks = chunk_text(md, chunk_size=120, overlap=20)
    assert len(chunks) >= 2
    assert any("[Tài liệu: Quy Chế Đào Tạo]" in c for c in chunks)

    # Very long single section triggers splitter / manual fallback
    long_md = "# Long Doc\n\n## Big\n" + ("Đây là một câu dài về quy định học tập. " * 60)
    chunks_long = chunk_text(long_md, chunk_size=200, overlap=30)
    assert len(chunks_long) >= 5

    # Simulate missing langchain_text_splitters to test pure-python fallback
    with patch.dict("sys.modules", {"langchain_text_splitters": None}):
        fb_chunks = chunk_text(long_md, chunk_size=200, overlap=30)
        assert len(fb_chunks) >= 5


def test_api_ingest_and_evaluation_routes():
    client = TestClient(app)
    headers = {"x-api-key": INTERNAL_API_KEY}

    # Missing/wrong key -> 403
    assert client.get("/documents", headers={"x-api-key": "wrong"}).status_code == 403

    # Upload validation & happy path (mock store)
    with (
        patch("app.api.ingest.add_to_vector_store", return_value=3),
        patch("app.api.ingest.register_document"),
        patch("app.api.ingest.get_active_documents", return_value=[{"doc_id": "d1", "filename": "a.md"}]),
        patch("app.api.ingest.get_total_chunk_count", return_value=3),
        patch("app.api.ingest.get_vector_store_health", return_value={"status": "ok"}),
        patch("app.api.ingest.remove_document_chunks", return_value=3),
        patch("app.api.ingest.unregister_document", return_value=True),
    ):
        r_bad = client.post(
            "/upload",
            headers=headers,
            files={"file": ("bad.exe", io.BytesIO(b"123"), "application/octet-stream")},
        )
        assert r_bad.status_code == 200
        assert r_bad.json().get("status") == "error"

        r_ok = client.post(
            "/upload",
            headers=headers,
            files={"file": ("policy.md", io.BytesIO("# Policy\n\nNội dung quy chế đủ dài để cắt chunk.".encode("utf-8")), "text/markdown")},
            params={"doc_category": "business"},
        )
        assert r_ok.status_code in (200, 201)

        r_list = client.get("/documents", headers=headers)
        assert r_list.status_code == 200

        r_del = client.delete("/documents/d1", headers=headers)
        assert r_del.status_code in (200, 204, 404)

    # Evaluation health / unauthorized check
    r_eval = client.get("/evaluation/results", headers={"x-api-key": "wrong"})
    assert r_eval.status_code == 403


def test_retriever_helpers_smoke():
    sample = [
        {"doc_id": "a", "filename": "a.md", "content": "Học phí 8.500.000", "score": 0.9},
        {"doc_id": "b", "filename": "b.md", "content": "Lịch học thứ 2 4 6", "score": 0.7},
    ]
    if hasattr(retriever, "_reciprocal_rank_fusion"):
        fused = retriever._reciprocal_rank_fusion([sample, list(reversed(sample))], k=60)
        assert len(fused) == 2
    if hasattr(retriever, "_normalize_query"):
        assert retriever._normalize_query("  Xin  chào  ")
