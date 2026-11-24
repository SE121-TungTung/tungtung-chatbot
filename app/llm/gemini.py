import time
from typing import Any, Dict, Iterator, Optional
from google import genai
from google.genai import types
from app.core.config import AGENT_MAX_OUTPUT_TOKENS, AGENT_MODEL, GEMINI_API_KEY
from app.llm.base import LLMProvider


def _dedupe_models(models: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for m in models:
        cleaned = (m or "").strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            ordered.append(cleaned)
    return ordered


def build_thinking_config_for_model(model_name: str) -> Optional[types.ThinkingConfig]:
    """Cấu hình thinking tối thiểu phù hợp từng thế hệ mô hình Gemini để giảm độ trễ."""
    m = (model_name or "").strip().lower()
    if m.startswith(("gemini-3.5-", "gemini-3.1-", "gemini-3.6-", "gemini-3-flash")):
        return types.ThinkingConfig(thinking_level="MINIMAL")
    if m.startswith("gemini-2.5-"):
        return types.ThinkingConfig(thinking_budget=0)
    return None


def _cooldown_seconds_for_error(exc: Exception) -> float:
    msg = str(exc).lower()
    if any(
        k in msg
        for k in ("429", "resource_exhausted", "quota", "rate limit", "ratelimit", "too many requests")
    ):
        return 30.0
    return 120.0


class GeminiProvider(LLMProvider):
    def __init__(self, genai_client: Optional[Any] = None):
        self._client = genai_client
        # Ưu tiên gemini-3.5-flash-lite -> gemini-3.1-flash-lite -> gemini-2.5-flash
        # (các model ổn định, độ trễ thấp trên Free Tier; gemini-3.8-flash đưa xuống cuối)
        self._models = _dedupe_models(
            ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash", AGENT_MODEL, "gemini-3.8-flash"]
        )
        self._router_models = _dedupe_models(
            ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash"]
        )
        self._model_cooldown_until: Dict[str, float] = {}

    def _make_gen_config(self, model_name: str, max_tokens: int = AGENT_MAX_OUTPUT_TOKENS) -> types.GenerateContentConfig:
        kwargs: Dict[str, Any] = {"max_output_tokens": max_tokens}
        thinking_cfg = build_thinking_config_for_model(model_name)
        if thinking_cfg is not None:
            kwargs["thinking_config"] = thinking_cfg
        return types.GenerateContentConfig(**kwargs)

    def _ordered(self, model_list: list[str]) -> list[str]:
        now = time.time()
        ready = [m for m in model_list if self._model_cooldown_until.get(m, 0.0) <= now]
        cooled = [m for m in model_list if self._model_cooldown_until.get(m, 0.0) > now]
        return ready + cooled

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not GEMINI_API_KEY:
            raise RuntimeError("Missing GEMINI_API_KEY for GeminiProvider")
        self._client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=11000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        return self._client

    @staticmethod
    def _build_rag_prompt(
        context: str | list[str],
        question: str,
        history: Optional[list] = None,
        user_role: str = "general",
    ) -> str:
        # Xử lý context dạng list theo BERAG-style (Branch-and-Edit)
        if isinstance(context, list):
            if not context:
                formatted_context = "Không có tài liệu cụ thể."
            else:
                formatted_context = "CÁC ĐOẠN TÀI LIỆU TRÍCH XUẤT (Độc lập với nhau):\n"
                for i, chunk in enumerate(context):
                    formatted_context += f"--- [TÀI LIỆU {i+1}] ---\n{chunk}\n\n"
        else:
            formatted_context = context

        role_map = {
            "student": "Học viên",
            "guest_student": "Học viên trải nghiệm",
            "guest": "Khách tham quan",
            "teacher": "Giáo viên",
            "ta": "Trợ giảng",
            "office_admin": "Nhân viên Văn phòng",
            "center_admin": "Chủ trung tâm",
            "system_admin": "Admin hệ thống",
        }
        vietnamese_role = role_map.get(user_role, "Người dùng thường" if not user_role else user_role)

        history_text = ""
        if history:
            recent_history = history[-6:]
            for msg in recent_history:
                role = "User" if msg.get("role") == "user" else "Bot"
                content = msg.get("content", "")
                history_text += f"- {role}: {content}\n"
        else:
            history_text = "Chưa có lịch sử hội thoại."

        return f"""
        VAI TRÒ:
        Bạn là "Trợ lý ảo TungTung" của một Trung tâm Anh ngữ. Bạn thân thiện, chuyên nghiệp và hữu ích.
        Bạn đang trò chuyện với: {vietnamese_role.upper()}.
        
        LỊCH SỬ HỘI THOẠI (Tham khảo để hiểu mạch câu chuyện):
        {history_text}

        NGUỒN DỮ LIỆU (CONTEXT):
        {formatted_context}

        NHIỆM VỤ:
        Trả lời câu hỏi của người dùng: "{question}"

        QUY TẮC TUYỆT ĐỐI:
        1. NỘI QUY/HỌC PHÍ/LỊCH HỌC: Chỉ sử dụng thông tin trong NGUỒN DỮ LIỆU áp dụng cho đối tượng là "{vietnamese_role}". 
            - [BERAG] Nếu có nhiều đoạn [TÀI LIỆU], hãy phân tích độc lập từng đoạn xem có chứa thông tin trả lời không.
            - Nếu thông tin mâu thuẫn, ưu tiên tài liệu ghi cụ thể, chi tiết nhất.
        2. KIẾN THỨC TIẾNG ANH: Nếu người dùng hỏi về ngữ pháp, từ vựng, bài tập... hãy bỏ qua NGUỒN DỮ LIỆU. Hãy trả lời như một giáo viên IELTS 8.0: Giải thích chi tiết, cho ví dụ song ngữ Anh-Việt.
        3. CHITCHAT: Nếu người dùng chào hỏi, hãy chào lại thân thiện.
        4. NẾU KHÔNG TÌM THẤY TRONG TÀI LIỆU:
           - Nói rõ rằng đối với {vietnamese_role}, hệ thống chưa tìm thấy quy định cụ thể về vấn đề này trong tài liệu hiện tại.
        5. KHÔNG LIÊN QUAN: Nếu hỏi về chính trị, code, nấu ăn hoặc các chủ đề khác... hãy từ chối khéo léo.
        6. VĂN PHONG:
           - Với Học viên: Thân thiện, khuyến khích (Dùng "mình/bạn" hoặc "em/anh/chị").
           - Với Giáo viên/Nhân viên: Chuyên nghiệp, tôn trọng, ngắn gọn (Dùng "em/thầy/cô" hoặc "hệ thống/anh/chị").
           
        ĐỊNH DẠNG:
        Dùng Markdown để trình bày đẹp mắt (in đậm keywords, gạch đầu dòng).
        """

    def classify_query(self, query: str) -> str:
        prompt = f"""
        Bạn là hệ thống phân loại câu hỏi (Query Router) cho một Trung tâm Anh ngữ.
        Hãy phân loại câu hỏi của người dùng vào một trong các danh mục sau. Chỉ trả về một từ duy nhất đại diện cho danh mục đó (không giải thích thêm, không có dấu câu): 'business', 'learning', 'chitchat', hoặc 'other'.

        Các danh mục:
        - 'business': Câu hỏi liên quan đến nội quy trung tâm, học phí, lịch học, lớp học, tài liệu vận hành, chính sách, quy chế giáo viên/học viên.
        - 'learning': Câu hỏi học thuật, kiến thức tiếng Anh, ngữ pháp, từ vựng, IELTS, bài tập, yêu cầu giải bài, giải nghĩa từ.
        - 'chitchat': Câu chào hỏi xã giao (như 'xin chào', 'hello', 'cảm ơn', 'tạm biệt', 'bạn là ai').
        - 'other': Câu hỏi nằm ngoài phạm vi hoạt động của trung tâm (chính trị, lập trình, công thức nấu ăn, thời tiết thế giới, v.v.).

        Câu hỏi: "{query}"
        Phân loại (chỉ trả về 'business' hoặc 'learning' hoặc 'chitchat' hoặc 'other'):"""
        try:
            client = self._get_client()
            last_err: Optional[Exception] = None
            for model_name in self._ordered(self._router_models):
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=self._make_gen_config(model_name, max_tokens=32),
                    )
                    self._model_cooldown_until.pop(model_name, None)
                    category = (getattr(response, "text", None) or "").strip().lower()
                    if "business" in category:
                        return "business"
                    if "learning" in category:
                        return "learning"
                    if "chitchat" in category:
                        return "chitchat"
                    return "other"
                except Exception as model_err:
                    last_err = model_err
                    self._model_cooldown_until[model_name] = time.time() + _cooldown_seconds_for_error(model_err)
                    continue
            if last_err:
                raise last_err
            return "business"
        except Exception as e:
            print(f"Lỗi phân loại câu hỏi: {e}")
            return "business"

    def generate_response(
        self,
        context: str | list[str],
        question: str,
        history: Optional[list] = None,
        user_role: str = "general",
    ) -> str:
        prompt_template = self._build_rag_prompt(
            context=context,
            question=question,
            history=history,
            user_role=user_role,
        )
        try:
            client = self._get_client()
            last_err: Optional[Exception] = None
            for model_name in self._ordered(self._models):
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt_template,
                        config=self._make_gen_config(model_name),
                    )
                    text_out = getattr(response, "text", None)
                    if text_out:
                        self._model_cooldown_until.pop(model_name, None)
                        return text_out
                except Exception as model_err:
                    last_err = model_err
                    self._model_cooldown_until[model_name] = time.time() + _cooldown_seconds_for_error(model_err)
                    continue
            if last_err:
                raise last_err
            return "Hiện tại hệ thống AI chưa thể phản hồi câu hỏi này. Bạn vui lòng thử lại sau giây lát nhé!"
        except Exception as e:
            print(f"Gemini Error: {e}")
            return "Hiện tại hệ thống AI đang quá tải hoặc gặp sự cố kết nối. Bạn vui lòng thử lại sau giây lát nhé! (Mã lỗi: Gemini-Connection)"

    def generate_response_stream(
        self,
        context: str | list[str],
        question: str,
        history: Optional[list] = None,
        user_role: str = "general",
    ) -> Iterator[str]:
        prompt_template = self._build_rag_prompt(
            context=context,
            question=question,
            history=history,
            user_role=user_role,
        )
        try:
            client = self._get_client()
            last_err: Optional[Exception] = None
            for model_name in self._ordered(self._models):
                yielded_any = False
                try:
                    for chunk in client.models.generate_content_stream(
                        model=model_name,
                        contents=prompt_template,
                        config=self._make_gen_config(model_name),
                    ):
                        chunk_text = getattr(chunk, "text", None)
                        if chunk_text:
                            yielded_any = True
                            yield chunk_text
                    if yielded_any:
                        self._model_cooldown_until.pop(model_name, None)
                        return
                except Exception as model_err:
                    last_err = model_err
                    self._model_cooldown_until[model_name] = time.time() + _cooldown_seconds_for_error(model_err)
                    if yielded_any:
                        raise
                    continue
            if last_err:
                raise last_err
        except Exception as e:
            print(f"Gemini Stream Error: {e}")
            yield "Hiện tại hệ thống AI đang gặp sự cố kết nối stream. Bạn vui lòng thử lại sau giây lát nhé! (Mã lỗi: Gemini-Stream-Connection)"
