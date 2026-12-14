# CHÍNH SÁCH TRẢI NGHIỆM MIỄN PHÍ (FREEMIUM) CHO KHÁCH THAM QUAN VÀ TÀI KHOẢN MIỄN PHÍ
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: CS-FM-0826 | Danh mục: Khung học phí & Chính sách bảo lưu*

## 1. Phân loại Đối tượng Người dùng Trải nghiệm
Hệ thống TungTung cung cấp mô hình Freemium nhằm giúp người học trải nghiệm công nghệ AI trước khi quyết định đóng học phí chính thức, bao gồm 02 cấp độ:
1. **Khách tham quan / Khách vãng lai chưa đăng nhập:** Người dùng truy cập trang chủ công khai (`PublicHomePage`), chưa có tài khoản trên hệ thống, được định danh qua địa chỉ IP.
2. **Tài khoản trải nghiệm miễn phí đã đăng ký:** Người dùng đã tự tạo tài khoản miễn phí trên hệ thống nhưng chưa ghi danh vào lớp học trả phí chính thức.

## 2. Quy định Giới hạn Lượt sử dụng (Quota Limits) Hàng ngày
Nhằm tối ưu hóa tài nguyên máy chủ AI và khuyến khích nâng cấp tài khoản, hệ thống áp dụng bộ đếm Redis TTL 24 giờ như sau:
1. **Đối với Khách tham quan / Khách vãng lai chưa đăng nhập (theo địa chỉ IP):**
   - Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa **05 câu hỏi/ngày (24 giờ)**.
   - Khi vượt quá 5 câu hỏi, hệ thống trả về mã lỗi `HTTP 429 (QUOTA_EXCEEDED)` và hiển thị thông báo mời đăng ký tài khoản miễn phí để mở khóa thêm lượt (lên 10 câu hỏi/ngày).
2. **Đối với Tài khoản trải nghiệm miễn phí đã đăng ký (theo User ID, khác với mức 05 câu/ngày của khách tham quan chưa đăng nhập):**
   - Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa **10 câu hỏi/ngày (24 giờ)** (cao hơn mức **05 câu hỏi/ngày** của khách tham quan chưa đăng nhập).
   - Được phép lưu kết quả bài thi thử (Free Mini Mock Tests), trải nghiệm tính năng học từ vựng Flashcard FSRS cơ bản (tối đa 2 bộ thẻ, 30 lượt ôn/ngày) và luyện phát âm có giới hạn.
   - Khi hết 10 lượt hỏi trong ngày, hệ thống hiển thị nút hành động (CTA) **"Liên hệ nâng cấp khóa học"** để nhận tư vấn ghi danh chính thức.
3. **Đối với Học viên chính thức và Nhân sự (Giáo viên, Trợ giảng, Quản trị viên):**
   - Được sử dụng Trợ lý ảo AI Chatbot **24/7 với hạn mức cao hàng ngày** (50–300 lượt/ngày tùy vai trò), kèm theo chế độ cá nhân hóa câu trả lời theo đúng vai trò.
