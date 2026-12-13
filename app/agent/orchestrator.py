"""
Agent Orchestrator (KLTN-0007 / SCRUM-93).
Triển khai vòng lặp điều phối Agent tối đa 3 bước (<= 4 lệnh gọi LLM / lượt):
- Sử dụng Gemini Function Calling qua SDK `google-genai` (mặc định `gemini-3.8-flash`).
- Hỗ trợ giao thức SSE mở rộng: `tool_call`, `ui_action`, `sources`, `text`, `done`, `error`.
- Phát hiện và chặn gọi lặp cùng một công cụ với tham số y hệt trong cùng một lượt.
- Giới hạn tần suất theo người dùng (free-tier RPM & daily quota) và tự động chuyển về
  luồng hỏi đáp RAG khi gặp lỗi `429` / hết hạn mức mà không trả lỗi trắng.
- Tuyệt đối không lưu nội dung câu hỏi hoặc câu trả lời của người dùng.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple
from google import genai
from google.genai import types

from app.core.config import (
    AGENT_ENABLED,
    AGENT_MAX_LLM_CALLS,
    AGENT_MAX_OUTPUT_TOKENS,
    AGENT_MODEL,
    AGENT_USER_DAILY_LIMIT,
    AGENT_USER_RPM_LIMIT,
    GEMINI_API_KEY,
    MAX_AGENT_STEPS,
)
from app.agent.tools import (
    TOOL_STATUS_LABELS,
    execute_agent_tool,
    format_rag_citations,
    get_allowed_tools_for_role,
)
from app.llm.gemini import GeminiProvider, build_thinking_config_for_model
from app.rag.retriever import RetrievalMode, retrieve_with_sources
from app.rag.store import resolve_allowed_audiences

# Bộ đếm hạn mức trên bộ nhớ theo user_id (chỉ lưu timestamp số thực, KHÔNG lưu câu hỏi/trả lời)
_USER_MINUTE_BUCKETS: Dict[str, List[float]] = {}
_USER_DAILY_BUCKETS: Dict[str, List[float]] = {}


def check_and_consume_agent_quota(
    user_id: Optional[str],
    *,
    rpm_limit: int = AGENT_USER_RPM_LIMIT,
    daily_limit: int = AGENT_USER_DAILY_LIMIT,
    now: Optional[float] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Kiểm tra và tiêu thụ 1 lượt gọi Agent của `user_id` theo hạn mức Free Tier:
    - `rpm_limit`: số lượt tối đa trong 60 giây.
    - `daily_limit`: số lượt tối đa trong 24 giờ (86400 giây).
    Trả về `(allowed, reason)`.
    """
    bucket_key = str(user_id or "anonymous_student").strip() or "anonymous_student"
    ts = now if now is not None else time.time()

    minute_window = [t for t in _USER_MINUTE_BUCKETS.get(bucket_key, []) if ts - t < 60.0]
    daily_window = [t for t in _USER_DAILY_BUCKETS.get(bucket_key, []) if ts - t < 86400.0]

    if len(minute_window) >= rpm_limit:
        _USER_MINUTE_BUCKETS[bucket_key] = minute_window
        _USER_DAILY_BUCKETS[bucket_key] = daily_window
        return False, "user_rpm_exceeded"

    if len(daily_window) >= daily_limit:
        _USER_MINUTE_BUCKETS[bucket_key] = minute_window
        _USER_DAILY_BUCKETS[bucket_key] = daily_window
        return False, "user_daily_quota_exceeded"

    minute_window.append(ts)
    daily_window.append(ts)
    _USER_MINUTE_BUCKETS[bucket_key] = minute_window
    _USER_DAILY_BUCKETS[bucket_key] = daily_window
    return True, None


def reset_agent_quota_for_user(user_id: Optional[str] = None) -> None:
    """Xóa bộ đếm hạn mức (phục vụ kiểm thử đơn vị)."""
    if user_id is None:
        _USER_MINUTE_BUCKETS.clear()
        _USER_DAILY_BUCKETS.clear()
    else:
        key = str(user_id).strip()
        _USER_MINUTE_BUCKETS.pop(key, None)
        _USER_DAILY_BUCKETS.pop(key, None)


def _canonical_tool_signature(tool_name: str, args: Optional[Dict[str, Any]]) -> str:
    normalized_args = args or {}
    try:
        serialized = json.dumps(normalized_args, sort_keys=True, ensure_ascii=False)
    except Exception:
        serialized = str(normalized_args)
    return f"{tool_name}:{serialized}"


def _is_quota_or_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    keywords = (
        "429",
        "resource_exhausted",
        "quota",
        "rate limit",
        "ratelimit",
        "too many requests",
        "simulated_429",
    )
    return any(k in msg for k in keywords)


AGENT_SYSTEM_INSTRUCTION = """Bạn là Trợ lý Học tập AI (Student Agent) của Hệ thống Quản lý Giáo dục & Luyện thi IELTS TungTung.
Nguyên tắc hoạt động bắt buộc:
1. Bạn chỉ hỗ trợ học viên (role = student) với thái độ thân thiện, rõ ràng, chuyên nghiệp bằng tiếng Việt.
2. Khi học viên hỏi về quy chế đào tạo, học phí, bảo lưu, hoàn phí, lộ trình khóa học (Foundation, Pre-IELTS, Intensive, Master), quy định điểm danh QR, bài tập LMS, cách dùng Flashcard FSRS hoặc chiến thuật IELTS (Reading, Listening, Speaking, Writing), hãy gọi công cụ `search_knowledge` với câu truy vấn đầy đủ ngữ cảnh.
3. Khi học viên yêu cầu mở hoặc chuyển tới một trang trên hệ thống (ví dụ: mở trang flashcard, xem lộ trình, mở trang bài kiểm tra, xem hóa đơn, mở thông báo, mở lớp học, mở tin nhắn), hãy gọi công cụ `navigate` với `route_key` tương ứng.
4. Khi học viên hỏi dữ liệu cá nhân (lớp đang học, lịch học tuần này, bài tập hiện tại/chưa nộp, thông báo chưa đọc, tóm tắt bài đăng trong lớp), hãy gọi công cụ đọc dữ liệu tương ứng (`get_my_classes`, `get_schedule`, `get_current_homework`, `get_unread_notifications`, `summarize_class_posts`).
5. Với câu chào hỏi, cảm ơn hoặc trò chuyện xã giao thông thường không cần tra cứu tài liệu hay dữ liệu cá nhân, hãy trả lời trực tiếp ngay trong 1 bước mà không gọi công cụ.
6. Tuyệt đối KHÔNG gọi lặp lại cùng một công cụ với cùng tham số trong một lượt. Không bịa đặt số liệu hoặc thông tin nội bộ ngoài kết quả công cụ trả về.
7. Với câu hỏi kiến thức tiếng Anh hoặc dạng đề/chiến thuật IELTS tổng quát mà kho tài liệu không đề cập chi tiết, hãy chủ động trả lời bằng chuyên môn giảng viên IELTS 8.5+ kèm ví dụ song ngữ, không từ chối máy móc. Khi viết công thức ngữ pháp, dùng backtick (`S + have/has + V3/ed`), KHÔNG dùng ký hiệu LaTeX `$...$`.
"""


class AgentOrchestrator:
    """
    Điều phối viên Agent sử dụng Gemini Function Calling (`google-genai`).
    """

    def __init__(
        self,
        llm_provider: Optional[GeminiProvider] = None,
        genai_client: Optional[ Any ] = None,
        tool_executor: Optional[Callable[..., Any]] = None,
    ):
        self.llm_provider = llm_provider or GeminiProvider()
        self._genai_client = genai_client
        self._tool_executor = tool_executor or execute_agent_tool
        self._fallback_models = list(
            dict.fromkeys(["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash", AGENT_MODEL])
        )
        shared_cooldown = getattr(self.llm_provider, "_model_cooldown_until", None)
        self._model_cooldown_until: Dict[str, float] = shared_cooldown if isinstance(shared_cooldown, dict) else {}

    def _ordered_models(self) -> List[str]:
        now = time.time()
        ready = [m for m in self._fallback_models if self._model_cooldown_until.get(m, 0.0) <= now]
        cooled = [m for m in self._fallback_models if self._model_cooldown_until.get(m, 0.0) > now]
        return ready + cooled

    def _get_client(self) -> Any:
        if self._genai_client is not None:
            return self._genai_client
        if not GEMINI_API_KEY:
            raise RuntimeError("Missing GEMINI_API_KEY for AgentOrchestrator")
        self._genai_client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=11000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        return self._genai_client

    @staticmethod
    def should_use_agent(user_role: str, agent_enabled: Optional[bool] = None) -> bool:
        """
        Kiểm tra điều kiện kích hoạt Agent:
        - Cờ cấu hình `AGENT_ENABLED` bật.
        - Chỉ áp dụng cho `user_role == "student"` trong Sprint 6 (Phase 1).
        """
        import app.core.config as cfg

        enabled = cfg.AGENT_ENABLED if agent_enabled is None else bool(agent_enabled)
        return enabled and (user_role or "").strip().lower() == "student"

    @staticmethod
    def _build_contents(message: str, history: Optional[List[Dict[str, Any]]] = None) -> List[types.Content]:
        contents: List[types.Content] = []
        trimmed_history = (history or [])[-6:]
        for item in trimmed_history:
            raw_role = str(item.get("role") or "user").strip().lower()
            sdk_role = "model" if raw_role in ("assistant", "model", "bot") else "user"
            text_val = str(item.get("content") or item.get("text") or "").strip()
            if text_val:
                contents.append(
                    types.Content(
                        role=sdk_role,
                        parts=[types.Part.from_text(text=text_val)],
                    )
                )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)],
            )
        )
        return contents

    def _call_gemini_generate(
        self,
        contents: List[types.Content],
        tools_decl: List[types.FunctionDeclaration],
        *,
        allow_tools: bool = True,
        simulate_429: bool = False,
    ) -> Any:
        if simulate_429:
            raise RuntimeError("429 RESOURCE_EXHAUSTED: simulated_429 for testing fallback")

        client = self._get_client()
        base_config_kwargs: Dict[str, Any] = {
            "system_instruction": AGENT_SYSTEM_INSTRUCTION,
            "max_output_tokens": AGENT_MAX_OUTPUT_TOKENS,
        }
        if allow_tools and tools_decl:
            base_config_kwargs["tools"] = [types.Tool(function_declarations=tools_decl)]
            base_config_kwargs["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(
                disable=True
            )

        last_err: Optional[Exception] = None
        for model_name in self._ordered_models():
            try:
                config_kwargs = dict(base_config_kwargs)
                thinking_cfg = build_thinking_config_for_model(model_name)
                if thinking_cfg is not None:
                    config_kwargs["thinking_config"] = thinking_cfg
                gen_config = types.GenerateContentConfig(**config_kwargs)

                resp = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=gen_config,
                )
                self._model_cooldown_until.pop(model_name, None)
                return resp
            except Exception as exc:
                last_err = exc
                cooldown_sec = 30.0 if _is_quota_or_rate_limit_error(exc) else 120.0
                self._model_cooldown_until[model_name] = time.time() + cooldown_sec
                continue
        if last_err:
            raise last_err
        raise RuntimeError("Không thể gọi mô hình Gemini trong AgentOrchestrator")

    def _run_rag_fallback_sync(
        self,
        message: str,
        history: Optional[List[Dict[str, Any]]],
        user_role: str,
        allowed_audiences: Optional[List[str]],
        retrieval_mode: RetrievalMode,
        top_k: int,
        fallback_reason: str,
    ) -> Dict[str, Any]:
        """
        Luồng dự phòng: Chuyển tự động về hỏi đáp RAG truyền thống khi hết hạn mức Free Tier hoặc lỗi 429.
        """
        effective_audiences = resolve_allowed_audiences(
            user_role=user_role,
            explicit_audiences=allowed_audiences,
        )
        # Tối ưu hóa: Bỏ qua bước gọi LLM classify_query (tiết kiệm 2-4s).
        # Hybrid Search Dense + BM25 RRF trên corpus 117 chunks hoạt động rất tốt mà không cần lọc category trước.
        retrieved_items = retrieve_with_sources(
            query=message,
            top_k=top_k,
            filter_category=None,
            retrieval_mode=retrieval_mode,
            user_role=user_role,
            allowed_audiences=effective_audiences,
        )
        context_data = [item["content"] for item in retrieved_items] if retrieved_items else []
        sources = format_rag_citations(retrieved_items) if retrieved_items else []

        reply_text = self.llm_provider.generate_response(
            context=context_data,
            question=message,
            history=history or [],
            user_role=user_role,
        )
        return {
            "reply": reply_text,
            "sources": sources,
            "retrieval_mode": retrieval_mode,
            "mode": "rag_fallback",
            "fallback_reason": fallback_reason,
            "ui_actions": [],
            "tool_calls": [],
            "steps_used": 0,
            "llm_calls": 1,
        }

    async def run_turn(
        self,
        message: str,
        *,
        history: Optional[List[Dict[str, Any]]] = None,
        user_role: str = "student",
        user_id: Optional[str] = None,
        allowed_audiences: Optional[List[str]] = None,
        retrieval_mode: RetrievalMode = "hybrid_rerank",
        top_k: int = 4,
        auth_token: Optional[str] = None,
        simulate_429: bool = False,
        agent_enabled_override: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Xử lý một lượt hội thoại đồng bộ (JSON) qua AgentOrchestrator (hoặc RAG nếu ngoài phạm vi).
        """
        if not self.should_use_agent(user_role, agent_enabled_override):
            return self._run_rag_fallback_sync(
                message=message,
                history=history,
                user_role=user_role,
                allowed_audiences=allowed_audiences,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                fallback_reason="role_or_flag_rag_mode",
            )

        quota_ok, quota_reason = check_and_consume_agent_quota(user_id)
        if not quota_ok:
            return self._run_rag_fallback_sync(
                message=message,
                history=history,
                user_role=user_role,
                allowed_audiences=allowed_audiences,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                fallback_reason=quota_reason or "quota_exceeded",
            )

        tools_decl = get_allowed_tools_for_role(user_role)
        contents = self._build_contents(message, history)

        executed_signatures: set[str] = set()
        collected_sources: List[Dict[str, Any]] = []
        ui_actions: List[Dict[str, Any]] = []
        tool_call_records: List[Dict[str, Any]] = []
        steps_used = 0
        llm_calls = 0
        final_reply = ""

        try:
            while steps_used < MAX_AGENT_STEPS and llm_calls < AGENT_MAX_LLM_CALLS:
                llm_calls += 1
                response = await asyncio.to_thread(
                    self._call_gemini_generate,
                    contents=contents,
                    tools_decl=tools_decl,
                    allow_tools=True,
                    simulate_429=simulate_429,
                )

                function_calls = getattr(response, "function_calls", None) or []
                if not function_calls:
                    final_reply = (getattr(response, "text", None) or "").strip()
                    break

                # Ghi nhận phản hồi chứa function_call của model vào lịch sử lượt hiện tại
                candidates = getattr(response, "candidates", None) or []
                if candidates and getattr(candidates[0], "content", None):
                    contents.append(candidates[0].content)

                function_response_parts: List[types.Part] = []
                duplicate_detected = False

                for fc in function_calls:
                    t_name = str(getattr(fc, "name", "") or "")
                    raw_args = getattr(fc, "args", None)
                    t_args = dict(raw_args) if isinstance(raw_args, dict) else {}
                    sig = _canonical_tool_signature(t_name, t_args)

                    if sig in executed_signatures:
                        duplicate_detected = True
                        tool_call_records.append(
                            {
                                "tool": t_name,
                                "args": t_args,
                                "status": "duplicate_skipped",
                            }
                        )
                        break

                    executed_signatures.add(sig)
                    steps_used += 1

                    exec_result = await self._tool_executor(
                        t_name,
                        t_args,
                        user_role=user_role,
                        user_id=user_id,
                        allowed_audiences=allowed_audiences,
                        retrieval_mode=retrieval_mode,
                        top_k=top_k,
                        auth_token=auth_token,
                    )

                    tool_output = exec_result.get("tool_output", {})
                    if exec_result.get("sources"):
                        collected_sources.extend(exec_result["sources"])
                    if exec_result.get("ui_action"):
                        ui_actions.append(exec_result["ui_action"])

                    tool_call_records.append(
                        {
                            "tool": t_name,
                            "args": t_args,
                            "status": "completed",
                        }
                    )

                    function_response_parts.append(
                        types.Part.from_function_response(
                            name=t_name,
                            response={"result": tool_output},
                        )
                    )

                    if steps_used >= MAX_AGENT_STEPS:
                        break

                if function_response_parts:
                    contents.append(
                        types.Content(
                            role="user",
                            parts=function_response_parts,
                        )
                    )

                if duplicate_detected or steps_used >= MAX_AGENT_STEPS:
                    # Bước tổng hợp cuối cùng (không cho gọi thêm tool) nếu vẫn còn ngân sách LLM call
                    if llm_calls < AGENT_MAX_LLM_CALLS:
                        llm_calls += 1
                        synth_response = await asyncio.to_thread(
                            self._call_gemini_generate,
                            contents=contents,
                            tools_decl=tools_decl,
                            allow_tools=False,
                            simulate_429=simulate_429,
                        )
                        final_reply = (getattr(synth_response, "text", None) or "").strip()
                    break

            if not final_reply:
                if ui_actions:
                    dest_labels = ", ".join(a.get("label", a.get("route", "")) for a in ui_actions)
                    final_reply = f"Tôi đã chuyển bạn đến trang {dest_labels}."
                elif collected_sources:
                    final_reply = "Dưới đây là các thông tin liên quan tôi tìm thấy trong tài liệu của trung tâm."
                else:
                    final_reply = "Tôi đã ghi nhận yêu cầu của bạn."

            return {
                "reply": final_reply,
                "sources": collected_sources,
                "retrieval_mode": retrieval_mode,
                "mode": "agent",
                "fallback_reason": None,
                "ui_actions": ui_actions,
                "tool_calls": tool_call_records,
                "steps_used": steps_used,
                "llm_calls": llm_calls,
            }

        except Exception as exc:
            if _is_quota_or_rate_limit_error(exc):
                return self._run_rag_fallback_sync(
                    message=message,
                    history=history,
                    user_role=user_role,
                    allowed_audiences=allowed_audiences,
                    retrieval_mode=retrieval_mode,
                    top_k=top_k,
                    fallback_reason="gemini_429_fallback",
                )
            # Bất kỳ lỗi không mong muốn nào từ SDK cũng chuyển an toàn về RAG để không trả lỗi trắng
            return self._run_rag_fallback_sync(
                message=message,
                history=history,
                user_role=user_role,
                allowed_audiences=allowed_audiences,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                fallback_reason="agent_exception_fallback",
            )

    async def stream_turn_events(
        self,
        message: str,
        *,
        history: Optional[List[Dict[str, Any]]] = None,
        user_role: str = "student",
        user_id: Optional[str] = None,
        allowed_audiences: Optional[List[str]] = None,
        retrieval_mode: RetrievalMode = "hybrid_rerank",
        top_k: int = 4,
        auth_token: Optional[str] = None,
        simulate_429: bool = False,
        agent_enabled_override: Optional[bool] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Sinh chuỗi sự kiện SSE mở rộng cho Agent:
        - `{"tool_call": {"tool": ..., "status": "running" | "completed", "label": ...}}`
        - `{"ui_action": {"action": "navigate", "route_key": ..., "route": ..., "label": ...}}`
        - `{"sources": [...], "retrieval_mode": ...}`
        - `{"text": "..."}`
        - `{"done": true, "mode": "agent" | "rag_fallback" | "rag", ...}`
        """
        if not self.should_use_agent(user_role, agent_enabled_override):
            async for ev in self._stream_rag_fallback(
                message=message,
                history=history,
                user_role=user_role,
                allowed_audiences=allowed_audiences,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                mode="rag",
                fallback_reason=None,
            ):
                yield ev
            return

        quota_ok, quota_reason = check_and_consume_agent_quota(user_id)
        if not quota_ok:
            async for ev in self._stream_rag_fallback(
                message=message,
                history=history,
                user_role=user_role,
                allowed_audiences=allowed_audiences,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                mode="rag_fallback",
                fallback_reason=quota_reason or "quota_exceeded",
            ):
                yield ev
            return

        tools_decl = get_allowed_tools_for_role(user_role)
        contents = self._build_contents(message, history)

        executed_signatures: set[str] = set()
        collected_sources: List[Dict[str, Any]] = []
        ui_actions: List[Dict[str, Any]] = []
        steps_used = 0
        llm_calls = 0
        final_reply = ""

        try:
            while steps_used < MAX_AGENT_STEPS and llm_calls < AGENT_MAX_LLM_CALLS:
                llm_calls += 1
                response = await asyncio.to_thread(
                    self._call_gemini_generate,
                    contents=contents,
                    tools_decl=tools_decl,
                    allow_tools=True,
                    simulate_429=simulate_429,
                )

                function_calls = getattr(response, "function_calls", None) or []
                if not function_calls:
                    final_reply = (getattr(response, "text", None) or "").strip()
                    break

                candidates = getattr(response, "candidates", None) or []
                if candidates and getattr(candidates[0], "content", None):
                    contents.append(candidates[0].content)

                function_response_parts: List[types.Part] = []
                duplicate_detected = False

                for fc in function_calls:
                    t_name = str(getattr(fc, "name", "") or "")
                    raw_args = getattr(fc, "args", None)
                    t_args = dict(raw_args) if isinstance(raw_args, dict) else {}
                    sig = _canonical_tool_signature(t_name, t_args)

                    if sig in executed_signatures:
                        duplicate_detected = True
                        yield {
                            "tool_call": {
                                "tool": t_name,
                                "status": "duplicate_skipped",
                                "label": TOOL_STATUS_LABELS.get(t_name, f"Bỏ qua lệnh lặp {t_name}"),
                            }
                        }
                        break

                    executed_signatures.add(sig)
                    steps_used += 1

                    # Phát sự kiện bắt đầu gọi công cụ
                    yield {
                        "tool_call": {
                            "tool": t_name,
                            "status": "running",
                            "label": TOOL_STATUS_LABELS.get(t_name, f"Đang thực thi {t_name}..."),
                        }
                    }

                    exec_result = await self._tool_executor(
                        t_name,
                        t_args,
                        user_role=user_role,
                        user_id=user_id,
                        allowed_audiences=allowed_audiences,
                        retrieval_mode=retrieval_mode,
                        top_k=top_k,
                        auth_token=auth_token,
                    )

                    # Phát sự kiện hoàn tất công cụ
                    yield {
                        "tool_call": {
                            "tool": t_name,
                            "status": "completed",
                            "label": TOOL_STATUS_LABELS.get(t_name, f"Đã thực thi {t_name}"),
                        }
                    }

                    if exec_result.get("sources"):
                        new_sources = exec_result["sources"]
                        collected_sources.extend(new_sources)
                        yield {
                            "sources": collected_sources,
                            "retrieval_mode": retrieval_mode,
                        }

                    if exec_result.get("ui_action"):
                        ui_act = exec_result["ui_action"]
                        ui_actions.append(ui_act)
                        yield {"ui_action": ui_act}

                    function_response_parts.append(
                        types.Part.from_function_response(
                            name=t_name,
                            response={"result": exec_result.get("tool_output", {})},
                        )
                    )

                    if steps_used >= MAX_AGENT_STEPS:
                        break

                if function_response_parts:
                    contents.append(
                        types.Content(
                            role="user",
                            parts=function_response_parts,
                        )
                    )

                if duplicate_detected or steps_used >= MAX_AGENT_STEPS:
                    if llm_calls < AGENT_MAX_LLM_CALLS:
                        llm_calls += 1
                        synth_response = await asyncio.to_thread(
                            self._call_gemini_generate,
                            contents=contents,
                            tools_decl=tools_decl,
                            allow_tools=False,
                            simulate_429=simulate_429,
                        )
                        final_reply = (getattr(synth_response, "text", None) or "").strip()
                    break

            if not final_reply:
                if ui_actions:
                    dest_labels = ", ".join(a.get("label", a.get("route", "")) for a in ui_actions)
                    final_reply = f"Tôi đã chuyển bạn đến trang {dest_labels}."
                elif collected_sources:
                    final_reply = "Dưới đây là các thông tin liên quan tôi tìm thấy trong tài liệu của trung tâm."
                else:
                    final_reply = "Tôi đã xử lý yêu cầu của bạn."

            # Stream từng cụm từ để giao diện hiển thị mượt mà
            chunk_size = 48
            for idx in range(0, len(final_reply), chunk_size):
                yield {"text": final_reply[idx : idx + chunk_size]}
                await asyncio.sleep(0.003)

            yield {
                "done": True,
                "mode": "agent",
                "steps_used": steps_used,
                "llm_calls": llm_calls,
            }

        except Exception as exc:
            reason = "gemini_429_fallback" if _is_quota_or_rate_limit_error(exc) else "agent_exception_fallback"
            async for ev in self._stream_rag_fallback(
                message=message,
                history=history,
                user_role=user_role,
                allowed_audiences=allowed_audiences,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                mode="rag_fallback",
                fallback_reason=reason,
            ):
                yield ev

    async def _stream_rag_fallback(
        self,
        *,
        message: str,
        history: Optional[List[Dict[str, Any]]],
        user_role: str,
        allowed_audiences: Optional[List[str]],
        retrieval_mode: RetrievalMode,
        top_k: int,
        mode: str,
        fallback_reason: Optional[str],
    ) -> AsyncGenerator[Dict[str, Any], None]:
        effective_audiences = resolve_allowed_audiences(
            user_role=user_role,
            explicit_audiences=allowed_audiences,
        )
        # Tối ưu hóa: Bỏ qua bước gọi LLM classify_query (tiết kiệm 2-4s).
        # Hybrid Search Dense + BM25 RRF trên corpus 117 chunks hoạt động rất tốt mà không cần lọc category trước.
        retrieved_items = await asyncio.to_thread(
            retrieve_with_sources,
            query=message,
            top_k=top_k,
            filter_category=None,
            retrieval_mode=retrieval_mode,
            user_role=user_role,
            allowed_audiences=effective_audiences,
        )
        context_data = [item["content"] for item in retrieved_items] if retrieved_items else []
        sources = format_rag_citations(retrieved_items) if retrieved_items else []

        if sources:
            yield {"sources": sources, "retrieval_mode": retrieval_mode}

        for text_chunk in self.llm_provider.generate_response_stream(
            context=context_data,
            question=message,
            history=history or [],
            user_role=user_role,
        ):
            yield {"text": text_chunk}
            await asyncio.sleep(0.005)

        yield {
            "done": True,
            "mode": mode,
            "fallback_reason": fallback_reason,
            "steps_used": 0,
            "llm_calls": 1,
        }


agent_orchestrator = AgentOrchestrator()
