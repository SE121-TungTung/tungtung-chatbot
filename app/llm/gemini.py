import google.generativeai as genai
from app.core.config import GEMINI_API_KEY
from app.llm.base import LLMProvider

try:
    genai.configure(api_key=GEMINI_API_KEY)
except Exception as e:
    print(f"Lỗi cấu hình Gemini: {e}")

class GeminiProvider(LLMProvider):
    def __init__(self):
        self.model = genai.GenerativeModel('gemini-2.5-flash')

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
            response = self.model.generate_content(prompt)
            category = response.text.strip().lower()
            if "business" in category:
                return "business"
            elif "learning" in category:
                return "learning"
            elif "chitchat" in category:
                return "chitchat"
            else:
                return "other"
        except Exception as e:
            print(f"Lỗi phân loại câu hỏi: {e}")
            return "business"

    def generate_response(self, context: str | list[str], question: str, history: list = None, user_role: str = "general") -> str:
        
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
            "teacher": "Giáo viên",
            "office_admin": "Nhân viên Văn phòng",
            "center_admin": "Chủ trung tâm",
            "system_admin": "Admin hệ thống"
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
              
        prompt_template = f"""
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

        try:
            # Thêm retry logic đơn giản
            response = self.model.generate_content(prompt_template)
            return response.text
        except Exception as e:
            print(f"Gemini Error: {e}")
            return "Hiện tại hệ thống AI đang quá tải hoặc gặp sự cố kết nối. Bạn vui lòng thử lại sau giây lát nhé! (Mã lỗi: Gemini-Connection)"

    def generate_response_stream(self, context: str | list[str], question: str, history: list = None, user_role: str = "general"):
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
            "teacher": "Giáo viên",
            "office_admin": "Nhân viên Văn phòng",
            "center_admin": "Chủ trung tâm",
            "system_admin": "Admin hệ thống"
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
              
        prompt_template = f"""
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

        try:
            response = self.model.generate_content(prompt_template, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            print(f"Gemini Stream Error: {e}")
            yield "Hiện tại hệ thống AI đang gặp sự cố kết nối stream. Bạn vui lòng thử lại sau giây lát nhé! (Mã lỗi: Gemini-Stream-Connection)"