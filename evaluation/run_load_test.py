"""
Track A — System & Infrastructure Load Test (10 -> 25 -> 50 Concurrent Users)
Chạy trên full stack thật:
  Client -> tungtung-be (8000) -> PostgreSQL (Supabase) & Redis (6379)
         -> tungtung-chatbot (8001) -> Qdrant / BM25 / CrossEncoder -> SSE
Ở chế độ ENV=loadtest + LOADTEST_LLM_MODE=simulated_stream, bước LLM được mô phỏng
streaming (~480ms, 0 quota Gemini API bị tiêu thụ) để đo chính xác tải hạ tầng.
"""

import asyncio
import json
import math
import os
import random
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

BE_URL = os.getenv("BE_URL", "http://127.0.0.1:8000").rstrip("/")
CHATBOT_URL = os.getenv("CHATBOT_URL", "http://127.0.0.1:8001").rstrip("/")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

STUDENT_TOKENS: List[str] = json.loads(os.getenv("E2E_STUDENT_TOKENS", "[]"))
TEACHER_TOKEN = os.getenv("E2E_TEACHER_TOKEN", "")
ADMIN_TOKEN = os.getenv("E2E_ADMIN_TOKEN", "")

BE_PID = os.getenv("BE_PID", "").strip()
CHATBOT_PID = os.getenv("CHATBOT_PID", "").strip()

STAGE_VUS = [int(x.strip()) for x in os.getenv("LOADTEST_STAGES", "10,25,50").split(",") if x.strip()]
STAGE_DURATION_SEC = float(os.getenv("LOADTEST_DURATION_SEC", "60"))
STAGE_RAMP_SEC = float(os.getenv("LOADTEST_RAMP_SEC", "10"))

OUT_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "load_test_track_a_results.json")
)

RAG_QUERIES = [
    "Học phí khóa IELTS Foundation là bao nhiêu?",
    "Chính sách cam kết đầu ra Assured Band quy định như thế nào?",
    "Trung tâm có chính sách ưu đãi combo không?",
    "Lộ trình khóa Pre-IELTS gồm những kỹ năng nào?",
]

STUDENT_QUERIES = [
    "Tôi đang học những lớp nào?",
    "Lịch học sắp tới của tôi như thế nào?",
    "Mở giúp tôi trang luyện flashcard",
]

TEACHER_ADMIN_QUERIES = [
    ("teacher", "Lịch dạy tuần này của tôi có những buổi nào?"),
    ("teacher", "Hiện có bao nhiêu bài kiểm tra đang chờ tôi chấm?"),
    ("admin", "Tóm tắt tình hình vận hành trung tâm hiện tại?"),
]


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


def stats(vals: List[float]) -> Dict[str, Optional[float]]:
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


def cleanup_redis_loadtest_keys() -> int:
    try:
        import redis

        r = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=3, protocol=2)
        keys = set()
        for pat in (
            "ratelimit:*:10.98.*",
            "ratelimit:chatbot_ask:user:*",
            "ratelimit:chatbot_agent_rpm:user:*",
            "ratelimit:chatbot_agent:*",
        ):
            for k in r.scan_iter(pat, count=500):
                keys.add(k)
        if keys:
            key_list = list(keys)
            for i in range(0, len(key_list), 200):
                r.delete(*key_list[i : i + 200])
        return len(keys)
    except Exception as exc:
        print(f"[WARN] Redis cleanup failed: {exc}", flush=True)
        return 0


def read_pid_ram_mb(pid: str) -> Optional[float]:
    if not pid or not pid.isdigit():
        return None
    try:
        proc = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        out = (proc.stdout or "").strip()
        if not out or "No tasks" in out:
            return None
        # Format: "python.exe","1234","Console","1","123,456 K"
        parts = [p.strip('"') for p in out.splitlines()[0].split('","')]
        if len(parts) >= 5:
            kb_str = parts[4].upper().replace(" K", "").replace(",", "").replace(".", "").strip()
            if kb_str.isdigit():
                return round(int(kb_str) / 1024.0, 1)
    except Exception:
        pass
    return None


async def sample_memory_loop(stop_event: asyncio.Event, samples: List[Dict[str, Optional[float]]]) -> None:
    while not stop_event.is_set():
        samples.append(
            {
                "be_mb": read_pid_ram_mb(BE_PID),
                "chatbot_mb": read_pid_ram_mb(CHATBOT_PID),
            }
        )
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=3.0)
        except asyncio.TimeoutError:
            pass


def pick_workload(stage_idx: int, vu_id: int, req_seq: int) -> Dict[str, Any]:
    # Phân bổ theo đúng kế hoạch:
    # 15% Chitchat | 25% Public RAG | 15% Public DB | 30% Student DB | 10% Teacher/Admin | 5% REST
    r = random.random()
    ip_octet_3 = (req_seq // 250) % 250
    ip_octet_4 = (req_seq % 250) + 1
    fake_ip = f"10.98.{stage_idx * 10 + ip_octet_3}.{ip_octet_4}"

    if r < 0.15:
        return {
            "kind": "chitchat",
            "method": "SSE",
            "endpoint": "/api/v1/public/chatbot/ask/stream",
            "headers": {"X-Forwarded-For": fake_ip},
            "query": "Xin chào" if req_seq % 2 == 0 else "Cảm ơn bạn",
        }
    if r < 0.40:
        return {
            "kind": "public_rag",
            "method": "SSE",
            "endpoint": "/api/v1/public/chatbot/ask/stream",
            "headers": {"X-Forwarded-For": fake_ip},
            "query": RAG_QUERIES[req_seq % len(RAG_QUERIES)],
        }
    if r < 0.55:
        return {
            "kind": "public_db",
            "method": "SSE",
            "endpoint": "/api/v1/public/chatbot/ask/stream",
            "headers": {"X-Forwarded-For": fake_ip},
            "query": (
                "Hiện hệ thống có bao nhiêu khóa học đang mở?"
                if req_seq % 2 == 0
                else "Hiện có những lớp nào đang mở tuyển sinh?"
            ),
        }
    if r < 0.85 and STUDENT_TOKENS:
        tok = STUDENT_TOKENS[(vu_id + req_seq) % len(STUDENT_TOKENS)]
        return {
            "kind": "student_db",
            "method": "SSE",
            "endpoint": "/api/v1/chatbot/ask/stream",
            "headers": {"Authorization": f"Bearer {tok}"},
            "query": STUDENT_QUERIES[req_seq % len(STUDENT_QUERIES)],
        }
    if r < 0.95 and (TEACHER_TOKEN or ADMIN_TOKEN):
        role_k, q = TEACHER_ADMIN_QUERIES[req_seq % len(TEACHER_ADMIN_QUERIES)]
        tok = TEACHER_TOKEN if (role_k == "teacher" and TEACHER_TOKEN) else ADMIN_TOKEN
        return {
            "kind": "teacher_admin_db",
            "method": "SSE",
            "endpoint": "/api/v1/chatbot/ask/stream",
            "headers": {"Authorization": f"Bearer {tok}"},
            "query": q,
        }
    return {
        "kind": "public_rest",
        "method": "GET",
        "endpoint": "/api/v1/public/courses" if req_seq % 2 == 0 else "/api/v1/public/classes/open",
        "headers": {},
        "query": "",
    }


async def execute_one(client: httpx.AsyncClient, task: Dict[str, Any]) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if task["method"] == "GET":
        try:
            resp = await client.get(f"{BE_URL}{task['endpoint']}", headers=task["headers"])
            total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            return {
                "kind": task["kind"],
                "http_status": resp.status_code,
                "first_sse_ms": total_ms,
                "ttft_ms": total_ms,
                "total_ms": total_ms,
                "text_chunks": 0,
                "mode": "rest",
                "fallback_reason": None,
                "timeout": False,
                "error": None if resp.status_code == 200 else f"HTTP {resp.status_code}",
            }
        except httpx.TimeoutException:
            return {
                "kind": task["kind"],
                "http_status": 0,
                "first_sse_ms": None,
                "ttft_ms": None,
                "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "text_chunks": 0,
                "mode": "rest",
                "fallback_reason": None,
                "timeout": True,
                "error": "timeout",
            }
        except Exception as exc:
            return {
                "kind": task["kind"],
                "http_status": 0,
                "first_sse_ms": None,
                "ttft_ms": None,
                "total_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "text_chunks": 0,
                "mode": "rest",
                "fallback_reason": None,
                "timeout": False,
                "error": f"{type(exc).__name__}: {str(exc)[:120]}",
            }

    payload = {
        "message": task["query"],
        "history": [],
        "retrieval_mode": "hybrid_rerank",
    }
    first_sse_ms: Optional[float] = None
    ttft_ms: Optional[float] = None
    text_chunks = 0
    mode: Optional[str] = None
    fallback_reason: Optional[str] = None
    error: Optional[str] = None
    http_status = 0
    is_timeout = False

    try:
        async with client.stream(
            "POST", f"{BE_URL}{task['endpoint']}", headers=task["headers"], json=payload
        ) as resp:
            http_status = resp.status_code
            if resp.status_code != 200:
                await resp.aread()
                error = f"HTTP {resp.status_code}"
            else:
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
                            error = str(ev["error"])[:120]
                        txt = ev.get("text")
                        if isinstance(txt, str) and txt:
                            if ttft_ms is None:
                                ttft_ms = now_ms
                            text_chunks += 1
                        if ev.get("done"):
                            mode = ev.get("mode")
                            fallback_reason = ev.get("fallback_reason")
    except httpx.TimeoutException:
        is_timeout = True
        error = "timeout"
    except Exception as exc:
        error = f"{type(exc).__name__}: {str(exc)[:120]}"

    total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {
        "kind": task["kind"],
        "http_status": http_status,
        "first_sse_ms": first_sse_ms,
        "ttft_ms": ttft_ms,
        "total_ms": total_ms,
        "text_chunks": text_chunks,
        "mode": mode,
        "fallback_reason": fallback_reason,
        "timeout": is_timeout,
        "error": error,
    }


def summarize_stage(vus: int, wall_sec: float, rows: List[Dict[str, Any]], mem_samples: List[Dict[str, Optional[float]]]) -> Dict[str, Any]:
    total = len(rows)
    s200 = sum(1 for r in rows if r["http_status"] == 200)
    s429 = sum(1 for r in rows if r["http_status"] == 429)
    s5xx = sum(1 for r in rows if 500 <= r["http_status"] < 600)
    timeouts = sum(1 for r in rows if r["timeout"])
    other = total - s200 - s429 - s5xx - timeouts

    mode_counts: Dict[str, int] = {}
    reason_counts: Dict[str, int] = {}
    error_samples: List[str] = []
    by_kind: Dict[str, List[Dict[str, Any]]] = {}

    for r in rows:
        m = r["mode"] or "none"
        mode_counts[m] = mode_counts.get(m, 0) + 1
        if r["fallback_reason"]:
            fr = str(r["fallback_reason"])
            reason_counts[fr] = reason_counts.get(fr, 0) + 1
        if r["error"] and len(error_samples) < 8 and r["http_status"] not in (200, 429):
            error_samples.append(f"{r['kind']}: {r['error']}")
        by_kind.setdefault(r["kind"], []).append(r)

    ok_rows = [r for r in rows if r["http_status"] == 200]
    be_vals = [s["be_mb"] for s in mem_samples if s["be_mb"] is not None]
    cb_vals = [s["chatbot_mb"] for s in mem_samples if s["chatbot_mb"] is not None]

    kind_summary = {}
    for k, k_rows in by_kind.items():
        k_ok = [r for r in k_rows if r["http_status"] == 200]
        kind_summary[k] = {
            "count": len(k_rows),
            "http_200": len(k_ok),
            "http_429": sum(1 for r in k_rows if r["http_status"] == 429),
            "http_5xx": sum(1 for r in k_rows if 500 <= r["http_status"] < 600),
            "timeouts": sum(1 for r in k_rows if r["timeout"]),
            "ttft_ms": stats([r["ttft_ms"] for r in k_ok if r["ttft_ms"] is not None]),
            "total_ms": stats([r["total_ms"] for r in k_ok if r["total_ms"] is not None]),
        }

    return {
        "vus": vus,
        "wall_sec": round(wall_sec, 1),
        "total_requests": total,
        "rps": round(total / max(wall_sec, 0.1), 2),
        "status_counts": {"200": s200, "429": s429, "5xx": s5xx, "timeout": timeouts, "other": other},
        "error_rate_5xx_pct": round((s5xx / max(total, 1)) * 100.0, 2),
        "timeout_rate_pct": round((timeouts / max(total, 1)) * 100.0, 2),
        "quota_429_rate_pct": round((s429 / max(total, 1)) * 100.0, 2),
        "mode_counts": mode_counts,
        "fallback_reasons": reason_counts,
        "first_sse_ms": stats([r["first_sse_ms"] for r in ok_rows if r["first_sse_ms"] is not None]),
        "ttft_ms": stats([r["ttft_ms"] for r in ok_rows if r["ttft_ms"] is not None]),
        "total_ms": stats([r["total_ms"] for r in ok_rows if r["total_ms"] is not None]),
        "breakdown_by_workload": kind_summary,
        "memory_mb": {
            "be_avg": round(statistics.mean(be_vals), 1) if be_vals else None,
            "be_max": max(be_vals) if be_vals else None,
            "chatbot_avg": round(statistics.mean(cb_vals), 1) if cb_vals else None,
            "chatbot_max": max(cb_vals) if cb_vals else None,
        },
        "error_samples": error_samples,
    }


async def run_stage(stage_idx: int, vus: int) -> Dict[str, Any]:
    cleanup_redis_loadtest_keys()
    print(f"\n=== [STAGE {stage_idx}] {vus} Concurrent Users (ramp={STAGE_RAMP_SEC}s, dur={STAGE_DURATION_SEC}s) ===", flush=True)

    rows: List[Dict[str, Any]] = []
    mem_samples: List[Dict[str, Optional[float]]] = []
    stop_mem = asyncio.Event()
    seq_counter = 0

    limits = httpx.Limits(max_connections=max(120, vus * 3), max_keepalive_connections=max(60, vus * 2))
    timeout = httpx.Timeout(60.0, connect=10.0)

    t_start = time.perf_counter()
    deadline = t_start + STAGE_DURATION_SEC

    async with httpx.AsyncClient(limits=limits, timeout=timeout) as client:
        mem_task = asyncio.create_task(sample_memory_loop(stop_mem, mem_samples))

        async def vu_worker(vu_id: int) -> None:
            nonlocal seq_counter
            if vus > 1 and STAGE_RAMP_SEC > 0:
                delay = (vu_id / vus) * STAGE_RAMP_SEC
                await asyncio.sleep(delay)
            while time.perf_counter() < deadline:
                seq_counter += 1
                my_seq = seq_counter
                task = pick_workload(stage_idx, vu_id, my_seq)
                res = await execute_one(client, task)
                rows.append(res)
                # Think time ngắn để mô phỏng thao tác thật và tránh spin loop khi lỗi nhanh
                await asyncio.sleep(random.uniform(0.2, 0.5))

        await asyncio.gather(*(vu_worker(i) for i in range(vus)))
        stop_mem.set()
        await mem_task

    wall_sec = time.perf_counter() - t_start
    summary = summarize_stage(vus, wall_sec, rows, mem_samples)
    print(
        f"[STAGE {vus} VU] total={summary['total_requests']} rps={summary['rps']} "
        f"200={summary['status_counts']['200']} 429={summary['status_counts']['429']} "
        f"5xx={summary['status_counts']['5xx']} timeout={summary['status_counts']['timeout']} "
        f"TTFT p50={summary['ttft_ms']['p50']}ms p95={summary['ttft_ms']['p95']}ms | "
        f"Total p50={summary['total_ms']['p50']}ms p95={summary['total_ms']['p95']}ms | "
        f"modes={summary['mode_counts']} mem_max=(BE={summary['memory_mb']['be_max']}MB, CB={summary['memory_mb']['chatbot_max']}MB)",
        flush=True,
    )
    return summary


async def main() -> None:
    if not (STUDENT_TOKENS or TEACHER_TOKEN or ADMIN_TOKEN):
        print("[ERROR] Missing JWT tokens for load test", flush=True)
        sys.exit(2)

    cleaned_before = cleanup_redis_loadtest_keys()
    stages_out: List[Dict[str, Any]] = []

    for idx, vus in enumerate(STAGE_VUS, start=1):
        stages_out.append(await run_stage(idx, vus))

    cleaned_after = cleanup_redis_loadtest_keys()

    report = {
        "benchmark_name": "Track A — System & Infrastructure Load Test (10 -> 25 -> 50 VU)",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "llm_mode": "simulated_stream (ENV=loadtest, 0 Gemini API calls)",
        "be_url": BE_URL,
        "chatbot_url": CHATBOT_URL,
        "stage_config": {
            "vus": STAGE_VUS,
            "duration_sec_per_stage": STAGE_DURATION_SEC,
            "ramp_sec_per_stage": STAGE_RAMP_SEC,
            "student_tokens_pool": len(STUDENT_TOKENS),
        },
        "redis_keys_cleaned": {"before": cleaned_before, "after": cleaned_after},
        "stages": stages_out,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n[SAVED] {OUT_FILE}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
