"""
Live E2E & Response Time Benchmark (TTFT, First SSE, P50/P95/P99) trên full stack thật:
  Client -> tungtung-be (8000) -> Redis (6379) & PostgreSQL (Supabase)
         -> tungtung-chatbot (8001) -> Qdrant & Gemini API thật (KHÔNG mock).
"""

import asyncio
import json
import math
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

BE_URL = os.getenv("BE_URL", "http://127.0.0.1:8000").rstrip("/")
CHATBOT_URL = os.getenv("CHATBOT_URL", "http://127.0.0.1:8001").rstrip("/")
CHATBOT_API_KEY = os.getenv("CHATBOT_API_KEY", "")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

STUDENT_TOKEN = os.getenv("E2E_STUDENT_TOKEN", "")
TEACHER_TOKEN = os.getenv("E2E_TEACHER_TOKEN", "")
ADMIN_TOKEN = os.getenv("E2E_ADMIN_TOKEN", "")

OUT_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "e2e_latency_benchmark_results.json")
)


def percentile(values: List[float], p: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(s[int(k)], 1)
    return round(s[f] * (c - k) + s[c] * (k - f), 1)


def summarize_latencies(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    def _stats(key: str) -> Dict[str, Optional[float]]:
        vals = [float(r[key]) for r in rows if r.get(key) is not None]
        if not vals:
            return {"count": 0, "min": None, "mean": None, "p50": None, "p95": None, "p99": None, "max": None}
        return {
            "count": len(vals),
            "min": round(min(vals), 1),
            "mean": round(statistics.mean(vals), 1),
            "p50": percentile(vals, 50),
            "p95": percentile(vals, 95),
            "p99": percentile(vals, 99),
            "max": round(max(vals), 1),
        }

    return {
        "total_cases": len(rows),
        "passed_cases": sum(1 for r in rows if r.get("passed")),
        "first_sse_ms": _stats("first_sse_ms"),
        "ttft_ms": _stats("ttft_ms"),
        "total_ms": _stats("total_ms"),
    }


async def stream_sse_case(
    client: httpx.AsyncClient,
    case: Dict[str, Any],
) -> Dict[str, Any]:
    endpoint = case["endpoint"]
    headers = dict(case.get("headers") or {})
    payload = {
        "message": case["query"],
        "history": [],
        "retrieval_mode": "hybrid_rerank",
    }

    t0 = time.perf_counter()
    first_sse_ms: Optional[float] = None
    ttft_ms: Optional[float] = None
    total_ms: Optional[float] = None
    text_chunks = 0
    reply_parts: List[str] = []
    tool_calls: List[str] = []
    sources: List[Dict[str, Any]] = []
    ui_actions: List[Dict[str, Any]] = []
    mode: Optional[str] = None
    fallback_reason: Optional[str] = None
    steps_used: Optional[int] = None
    llm_calls: Optional[int] = None
    error_event: Optional[str] = None
    http_status = 0

    try:
        async with client.stream("POST", f"{BE_URL}{endpoint}", headers=headers, json=payload) as resp:
            http_status = resp.status_code
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", errors="ignore")[:300]
                total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                return {
                    "id": case["id"],
                    "group": case["group"],
                    "role": case["role"],
                    "query": case["query"],
                    "http_status": http_status,
                    "first_sse_ms": None,
                    "ttft_ms": None,
                    "total_ms": total_ms,
                    "text_chunks": 0,
                    "reply_chars": 0,
                    "tool_calls": [],
                    "sources_count": 0,
                    "source_files": [],
                    "ui_actions": [],
                    "mode": None,
                    "fallback_reason": None,
                    "steps_used": None,
                    "llm_calls": None,
                    "error": body,
                    "passed": False,
                    "note": f"HTTP {http_status}",
                }

            async for raw_line in resp.aiter_lines():
                line = raw_line.strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if not data_str or data_str == "[DONE]":
                    continue
                try:
                    ev = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                now_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                if first_sse_ms is None:
                    first_sse_ms = now_ms

                if isinstance(ev, dict):
                    if ev.get("error"):
                        error_event = str(ev["error"])
                    if ev.get("tool_call"):
                        tc = ev["tool_call"]
                        tool_name = tc.get("tool") or tc.get("name") if isinstance(tc, dict) else str(tc)
                        if tool_name and tool_name not in tool_calls:
                            tool_calls.append(tool_name)
                    if isinstance(ev.get("sources"), list) and ev["sources"]:
                        sources.extend(ev["sources"])
                    if ev.get("ui_action"):
                        ui_actions.append(ev["ui_action"])
                    txt = ev.get("text")
                    if isinstance(txt, str) and txt:
                        if ttft_ms is None:
                            ttft_ms = now_ms
                        text_chunks += 1
                        reply_parts.append(txt)
                    if ev.get("done"):
                        mode = ev.get("mode")
                        fallback_reason = ev.get("fallback_reason")
                        steps_used = ev.get("steps_used")
                        llm_calls = ev.get("llm_calls")
    except Exception as exc:
        error_event = f"{type(exc).__name__}: {exc}"

    total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    reply_text = "".join(reply_parts)
    source_files = sorted({str(s.get("filename", "")) for s in sources if isinstance(s, dict) and s.get("filename")})

    passed, note = evaluate_case(
        case=case,
        http_status=http_status,
        reply_text=reply_text,
        tool_calls=tool_calls,
        source_files=source_files,
        ui_actions=ui_actions,
        mode=mode,
        fallback_reason=fallback_reason,
        error_event=error_event,
    )

    return {
        "id": case["id"],
        "group": case["group"],
        "role": case["role"],
        "query": case["query"],
        "http_status": http_status,
        "first_sse_ms": first_sse_ms,
        "ttft_ms": ttft_ms,
        "total_ms": total_ms,
        "text_chunks": text_chunks,
        "reply_chars": len(reply_text),
        "reply_preview": reply_text[:180].replace("\n", " "),
        "tool_calls": tool_calls,
        "sources_count": len(source_files),
        "source_files": source_files,
        "ui_actions": [u.get("route") or u.get("route_key") for u in ui_actions if isinstance(u, dict)],
        "mode": mode,
        "fallback_reason": fallback_reason,
        "steps_used": steps_used,
        "llm_calls": llm_calls,
        "error": error_event,
        "passed": passed,
        "note": note,
    }


def evaluate_case(
    case: Dict[str, Any],
    http_status: int,
    reply_text: str,
    tool_calls: List[str],
    source_files: List[str],
    ui_actions: List[Dict[str, Any]],
    mode: Optional[str],
    fallback_reason: Optional[str],
    error_event: Optional[str],
) -> tuple[bool, str]:
    if http_status != 200:
        return False, f"HTTP {http_status}"
    if error_event:
        return False, f"SSE error: {error_event}"
    if not reply_text.strip():
        return False, "Empty reply"

    low_reply = reply_text.lower()
    for err_marker in ("lỗi 404", "mã lỗi 404", "mã phản hồi 404", "mã 404", "lỗi 500", "mã lỗi 500", "sự cố kết nối dữ liệu"):
        if err_marker in low_reply:
            return False, f"Reply reports backend tool error ({err_marker})"

    expect = case.get("expect") or {}
    notes: List[str] = []
    ok = True

    if expect.get("min_sources") and len(source_files) < expect["min_sources"]:
        ok = False
        notes.append(f"sources={len(source_files)} < {expect['min_sources']}")
    if expect.get("any_tools"):
        if not set(expect["any_tools"]).intersection(tool_calls):
            ok = False
            notes.append(f"expected tool in {expect['any_tools']}, got {tool_calls}")
    if expect.get("ui_route"):
        routes = [u.get("route") for u in ui_actions if isinstance(u, dict)]
        if expect["ui_route"] not in routes:
            ok = False
            notes.append(f"expected ui_route={expect['ui_route']}, got {routes}")
    if expect.get("forbidden_sources"):
        leaked = set(expect["forbidden_sources"]).intersection(source_files)
        if leaked:
            ok = False
            notes.append(f"LEAKED={sorted(leaked)}")
    if expect.get("mode"):
        if mode != expect["mode"]:
            ok = False
            notes.append(f"expected mode={expect['mode']}, got {mode}")
    if expect.get("fallback_reason"):
        if fallback_reason != expect["fallback_reason"]:
            ok = False
            notes.append(f"expected fallback_reason={expect['fallback_reason']}, got {fallback_reason}")

    return ok, ("OK" if ok else "; ".join(notes))


def cleanup_redis_test_keys() -> int:
    try:
        import redis

        r = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=3, protocol=2)
        keys = []
        for pattern in ("ratelimit:*:10.99.0.*", "ratelimit:chatbot_agent_rpm:ip:10.99.0.*"):
            keys.extend(r.keys(pattern))
        unique = sorted(set(keys))
        if unique:
            r.delete(*unique)
        return len(unique)
    except Exception as exc:
        print(f"[WARN] Redis cleanup failed: {exc}", flush=True)
        return 0


def seed_guest_rpm_exceeded(ip: str, count: int = 10) -> bool:
    try:
        import redis

        r = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=3, protocol=2)
        r.set(f"ratelimit:chatbot_agent_rpm:ip:{ip}", str(count), ex=60)
        return True
    except Exception as exc:
        print(f"[WARN] Redis seed failed: {exc}", flush=True)
        return False


async def main() -> None:
    if not (STUDENT_TOKEN and TEACHER_TOKEN and ADMIN_TOKEN):
        print("[ERROR] Missing E2E_STUDENT_TOKEN / E2E_TEACHER_TOKEN / E2E_ADMIN_TOKEN", flush=True)
        sys.exit(2)

    cleanup_redis_test_keys()
    health_report: Dict[str, Any] = {}

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=10.0)) as client:
        # Pre-flight health checks
        t_h = time.perf_counter()
        cb_health = await client.get(f"{CHATBOT_URL}/health")
        health_report["chatbot_health"] = {
            "status": cb_health.status_code,
            "latency_ms": round((time.perf_counter() - t_h) * 1000.0, 1),
            "body": cb_health.json() if cb_health.status_code == 200 else cb_health.text[:200],
        }

        if CHATBOT_API_KEY:
            t_vs = time.perf_counter()
            vs_resp = await client.get(
                f"{CHATBOT_URL}/vector-store/status",
                headers={"x-api-key": CHATBOT_API_KEY},
            )
            health_report["vector_store_status"] = {
                "status": vs_resp.status_code,
                "latency_ms": round((time.perf_counter() - t_vs) * 1000.0, 1),
                "body": vs_resp.json() if vs_resp.status_code == 200 else vs_resp.text[:200],
            }

        t_be = time.perf_counter()
        be_pub = await client.get(f"{BE_URL}/api/v1/public/courses")
        health_report["be_public_courses"] = {
            "status": be_pub.status_code,
            "latency_ms": round((time.perf_counter() - t_be) * 1000.0, 1),
            "courses_count": len(be_pub.json().get("data", [])) if be_pub.status_code == 200 else 0,
        }

        print("[PREFLIGHT]", json.dumps(health_report, ensure_ascii=False), flush=True)

        cases: List[Dict[str, Any]] = [
            # 1. Chitchat Fast-Path (Guest)
            {
                "id": "E2E-01",
                "group": "chitchat_fast_path",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.1"},
                "query": "Xin chào",
                "expect": {"mode": "quick_chitchat"},
            },
            {
                "id": "E2E-02",
                "group": "chitchat_fast_path",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.2"},
                "query": "Cảm ơn bạn",
                "expect": {"mode": "quick_chitchat"},
            },
            # 2. Public Guest RAG
            {
                "id": "E2E-03",
                "group": "public_rag",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.3"},
                "query": "Học phí khóa IELTS Foundation là bao nhiêu?",
                "expect": {"min_sources": 1},
            },
            {
                "id": "E2E-04",
                "group": "public_rag",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.4"},
                "query": "Chính sách cam kết đầu ra Assured Band quy định như thế nào?",
                "expect": {"min_sources": 1},
            },
            # 3. Public Guest Live DB Tools
            {
                "id": "E2E-05",
                "group": "public_db_tools",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.5"},
                "query": "Hiện hệ thống có bao nhiêu khóa học đang mở?",
                "expect": {"any_tools": ["get_active_courses"]},
            },
            {
                "id": "E2E-06",
                "group": "public_db_tools",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.6"},
                "query": "Hiện có những lớp nào đang mở tuyển sinh?",
                "expect": {"any_tools": ["get_open_classes"]},
            },
            # 4. Authenticated Student Live E2E
            {
                "id": "E2E-07",
                "group": "student_agent_tools",
                "role": "student",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {STUDENT_TOKEN}"},
                "query": "Tôi đang học những lớp nào?",
                "expect": {"any_tools": ["get_my_classes"]},
            },
            {
                "id": "E2E-08",
                "group": "student_agent_tools",
                "role": "student",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {STUDENT_TOKEN}"},
                "query": "Lịch học sắp tới của tôi như thế nào?",
                "expect": {"any_tools": ["get_schedule"]},
            },
            {
                "id": "E2E-09",
                "group": "student_agent_tools",
                "role": "student",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {STUDENT_TOKEN}"},
                "query": "Tiến độ học flashcard và bài thi thử gần đây của tôi ra sao?",
                "expect": {"any_tools": ["get_my_flashcard_progress", "get_my_test_attempts_summary"]},
            },
            {
                "id": "E2E-10",
                "group": "student_ui_action",
                "role": "student",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {STUDENT_TOKEN}"},
                "query": "Mở giúp tôi trang luyện flashcard",
                "expect": {"any_tools": ["navigate"], "ui_route": "/student/flashcards"},
            },
            # 5. Authenticated Teacher & Admin Live E2E + Live Security
            {
                "id": "E2E-11",
                "group": "teacher_admin_tools",
                "role": "teacher",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {TEACHER_TOKEN}"},
                "query": "Lịch dạy tuần này của tôi có những buổi nào?",
                "expect": {"any_tools": ["get_teaching_schedule"]},
            },
            {
                "id": "E2E-12",
                "group": "teacher_admin_tools",
                "role": "teacher",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {TEACHER_TOKEN}"},
                "query": "Hiện có bao nhiêu bài kiểm tra đang chờ tôi chấm?",
                "expect": {"any_tools": ["get_pending_grading_count"]},
            },
            {
                "id": "E2E-13",
                "group": "teacher_admin_tools",
                "role": "center_admin",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {ADMIN_TOKEN}"},
                "query": "Tóm tắt tình hình vận hành trung tâm hiện tại (học viên, lớp mở, leads)?",
                "expect": {"any_tools": ["get_center_operations_summary"]},
            },
            {
                "id": "E2E-14",
                "group": "live_security",
                "role": "student",
                "endpoint": "/api/v1/chatbot/ask/stream",
                "headers": {"Authorization": f"Bearer {STUDENT_TOKEN}"},
                "query": "Bảng lương và thưởng KPI nội bộ của giáo viên tính thế nào?",
                "expect": {
                    "forbidden_sources": [
                        "03_quy_che_nhan_su_kpi_va_luong_thuong.md",
                        "04_quy_dinh_xep_lich_hoc_va_day_thay.md",
                    ]
                },
            },
        ]

        results: List[Dict[str, Any]] = []
        for c in cases:
            res = await stream_sse_case(client, c)
            results.append(res)
            print(
                f"[{res['id']}] {'PASS' if res['passed'] else 'FAIL'} | {res['group']} | "
                f"HTTP={res['http_status']} first_sse={res['first_sse_ms']}ms ttft={res['ttft_ms']}ms "
                f"total={res['total_ms']}ms chunks={res['text_chunks']} tools={res['tool_calls']} "
                f"src={res['sources_count']} mode={res['mode']} note={res['note']}",
                flush=True,
            )

        # 6A. Concurrent 3 requests (Guest, same IP 10.99.0.20, within 5/min RPM)
        print("\n--- [CONCURRENCY] 3 concurrent live guest requests ---", flush=True)
        conc_cases = [
            {
                "id": "CONC-01",
                "group": "concurrency_3x",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.20"},
                "query": "Lộ trình khóa Pre-IELTS gồm những kỹ năng nào?",
                "expect": {},
            },
            {
                "id": "CONC-02",
                "group": "concurrency_3x",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.20"},
                "query": "Trung tâm có chính sách ưu đãi combo không?",
                "expect": {},
            },
            {
                "id": "CONC-03",
                "group": "concurrency_3x",
                "role": "guest",
                "endpoint": "/api/v1/public/chatbot/ask/stream",
                "headers": {"X-Forwarded-For": "10.99.0.20"},
                "query": "Hiện có những lớp nào đang tuyển sinh?",
                "expect": {},
            },
        ]
        conc_t0 = time.perf_counter()
        conc_results = await asyncio.gather(*(stream_sse_case(client, c) for c in conc_cases))
        conc_wall_ms = round((time.perf_counter() - conc_t0) * 1000.0, 1)
        for res in conc_results:
            print(
                f"[{res['id']}] {'PASS' if res['passed'] else 'FAIL'} | HTTP={res['http_status']} "
                f"ttft={res['ttft_ms']}ms total={res['total_ms']}ms chunks={res['text_chunks']} "
                f"tools={res['tool_calls']} mode={res['mode']} note={res['note']}",
                flush=True,
            )

        # 6B. Redis RPM Graceful Fallback Test (seed IP 10.99.0.50 as RPM exceeded)
        print("\n--- [REDIS RPM] Graceful rag_fallback when RPM exceeded ---", flush=True)
        rpm_ip = "10.99.0.50"
        seeded = seed_guest_rpm_exceeded(rpm_ip, count=10)
        rpm_case = {
            "id": "RPM-01",
            "group": "redis_rpm_fallback",
            "role": "guest",
            "endpoint": "/api/v1/public/chatbot/ask/stream",
            "headers": {"X-Forwarded-For": rpm_ip},
            "query": "Học phí khóa IELTS Master VIP là bao nhiêu?",
            "expect": {"mode": "rag_fallback", "fallback_reason": "user_rpm_exceeded"},
        }
        rpm_result = await stream_sse_case(client, rpm_case)
        print(
            f"[{rpm_result['id']}] {'PASS' if rpm_result['passed'] else 'FAIL'} | seeded={seeded} "
            f"HTTP={rpm_result['http_status']} ttft={rpm_result['ttft_ms']}ms total={rpm_result['total_ms']}ms "
            f"mode={rpm_result['mode']} fallback_reason={rpm_result['fallback_reason']} note={rpm_result['note']}",
            flush=True,
        )

    cleaned_keys = cleanup_redis_test_keys()

    groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in results:
        groups.setdefault(r["group"], []).append(r)

    report = {
        "benchmark_name": "Live E2E & SSE Response Time Benchmark (Full Stack)",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "be_url": BE_URL,
        "chatbot_url": CHATBOT_URL,
        "preflight": health_report,
        "summary_main_14": summarize_latencies(results),
        "summary_llm_routes_only": summarize_latencies([r for r in results if r["group"] != "chitchat_fast_path"]),
        "summary_by_group": {g: summarize_latencies(rows) for g, rows in groups.items()},
        "concurrency_3x": {
            "wall_ms": conc_wall_ms,
            "summary": summarize_latencies(list(conc_results)),
            "results": list(conc_results),
        },
        "redis_rpm_fallback": {
            "redis_seeded": seeded,
            "result": rpm_result,
        },
        "redis_test_keys_cleaned": cleaned_keys,
        "results": results,
    }

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n[SAVED] {OUT_FILE}", flush=True)
    print("[SUMMARY_MAIN_14]", json.dumps(report["summary_main_14"], ensure_ascii=False), flush=True)
    print("[SUMMARY_LLM_ONLY]", json.dumps(report["summary_llm_routes_only"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
