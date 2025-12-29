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

    def generate_response(self, context: str, question: str, history: list = None, user_role: str = "general") -> str:
        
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
        {context}

        NHIỆM VỤ:
        Trả lời câu hỏi của người dùng: "{question}"

        QUY TẮC TUYỆT ĐỐI:
        1. NỘI QUY/HỌC PHÍ/LỊCH HỌC: Chỉ sử dụng thông tin trong NGUỒN DỮ LIỆU áp dụng cho đối tượng là "{vietnamese_role}". 
            - Ví dụ: Nếu NGỮ CẢNH có cả quy định cho Học viên và Giáo viên, HÃY CHỈ LẤY quy định của {vietnamese_role}.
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