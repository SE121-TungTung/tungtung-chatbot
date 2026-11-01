# CHÍNH SÁCH TRẢI NGHIỆM MIỄN PHÍ (FREEMIUM) CHO KHÁCH VÃNG LAI VÀ HỌC VIÊN TRẢI NGHIỆM
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: CS-FM-0826 | Danh mục: Khung học phí & Chính sách bảo lưu*

## 1. Phân loại Đối tượng Người dùng Trải nghiệm
Hệ thống TungTung cung cấp mô hình Freemium nhằm giúp người học trải nghiệm công nghệ AI trước khi quyết định đóng học phí chính thức, bao gồm 02 cấp độ:
1. **Khách vãng lai chưa đăng nhập (`guest`):** Người dùng truy cập trang chủ công khai (`PublicHomePage`), chưa có tài khoản trên hệ thống, được định danh qua địa chỉ IP.
2. **Học viên trải nghiệm đã đăng ký (`guest_student`):** Người dùng đã tạo tài khoản miễn phí trên hệ thống nhưng chưa ghi danh vào lớp học trả phí chính thức.

## 2. Quy định Giới hạn Lượt sử dụng (Quota Limits) Hàng ngày
Nhằm tối ưu hóa tài nguyên máy chủ AI và khuyến khích nâng cấp tài khoản, hệ thống áp dụng bộ đếm Redis TTL 24 giờ như sau:
1. **Đối với Khách vãng lai (`guest` - theo địa chỉ IP):**
   - Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa **05 câu hỏi/ngày (24 giờ)**.
   - Khi vượt quá 5 câu hỏi, hệ thống trả về mã lỗi `HTTP 429 (QUOTA_EXCEEDED)` và hiển thị thông báo mời đăng ký tài khoản miễn phí để mở khóa thêm lượt.
2. **Đối với Học viên trải nghiệm (`guest_student` - theo User ID):**
   - Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa **10 câu hỏi/ngày (24 giờ)**.
   - Được phép làm các bài kiểm tra thử (Free Mini Mock Tests) và trải nghiệm tính năng học từ vựng Flashcard FSRS cơ bản.
   - Khi hết 10 lượt hỏi trong ngày, hệ thống hiển thị nút hành động (CTA) **"Liên hệ nâng cấp khóa học"** để nhận tư vấn ghi danh chính thức.
3. **Đối với Học viên chính thức (`student`) và Nhân sự (`teacher`, `ta`, `admin`):**
   - Được sử dụng Trợ lý ảo AI Chatbot **24/7 không giới hạn số lượt hỏi**, kèm theo chế độ cá nhân hóa câu trả lời theo đúng vai trò (Role-Conditioned Persona).
