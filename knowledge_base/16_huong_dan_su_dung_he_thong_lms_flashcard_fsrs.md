# HƯỚNG DẪN SỬ DỤNG HỆ THỐNG LMS: LỘ TRÌNH AI CÁ NHÂN HÓA VÀ FLASHCARD FSRS
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: HD-LMS-1626 | Danh mục: Nội quy lớp học & Chuyên cần*

## 1. Tính năng Lộ trình Học Cá nhân hóa bằng AI (`RoadmapPage`)
1. Hệ thống TungTung tích hợp dịch vụ trí tuệ nhân tạo `tungtung-recommendation` kết hợp mô hình học máy **XGBoost Regressor** (dự đoán điểm Band Score hiện tại `predicted_band`), thuật toán phân cụm **K-Means** (phát hiện dạng câu hỏi yếu nhất) và **Google Gemini Flash**.
2. **Lịch cập nhật tự động:** Vào lúc **06:00 sáng mỗi ngày**, hệ thống Cron Job tự động phân tích kết quả 3 bài thi gần nhất của từng kỹ năng, tỷ lệ chuyên cần (`attendance_rate`) và mục tiêu đầu ra (`target_band`) để sinh danh sách **"Nhiệm vụ học tập hôm nay"** (lưu đệm trên Redis Cache với TTL 24 giờ).
3. Học viên truy cập mục **Lộ trình học tập** trên Dashboard để xem khoảng cách điểm cần cải thiện ($\Delta = 	ext{target\_band} - 	ext{predicted\_band}$), ước tính số tuần cần thiết và đánh dấu hoàn thành từng nhiệm vụ hàng ngày.

## 2. Hệ thống Học Từ vựng Thông minh Flashcard FSRS (Free Spaced Repetition Scheduler)
1. Thay vì học vẹt (*rote learning*), cổng Học viên TungTung tích hợp thuật toán lặp lại ngắt quãng hiện đại **FSRS (Free Spaced Repetition Scheduler)** giúp tối ưu hóa trí nhớ dài hạn dựa trên 2 biến số: **Độ ổn định trí nhớ (`Stability - S`)** và **Độ khó của thẻ từ (`Difficulty - D`)**.
2. **Cách thức ôn tập hàng ngày:**
   - Khi lật thẻ Flashcard xem nghĩa, phiên âm IPA và câu ví dụ ngữ cảnh IELTS, học viên tự đánh giá mức độ nhớ theo **04 nút phản hồi**:
     - **Again (Quên hoàn toàn - Rating 1):** Thẻ được đưa về trạng thái học lại ngay trong phiên.
     - **Hard (Nhớ mang máng, mất nhiều thời gian - Rating 2):** Khoảng cách ôn tập tăng nhẹ, độ khó $D$ tăng.
     - **Good (Nhớ đúng chuẩn - Rating 3):** Khoảng cách ôn tập mở rộng tối ưu theo đường cong quên lãng.
     - **Easy (Nhớ ngay lập tức, cực kỳ dễ - Rating 4):** Khoảng cách ôn tập kéo dài vượt bậc, độ ổn định $S$ tăng mạnh.
3. Học viên được phép học các bộ thẻ chuẩn của Trung tâm (Academic Word List, Collocations 7.0+) và **tự tạo bộ thẻ Flashcard cá nhân** để lưu lại các từ mới gặp phải khi giải đề Reading/Listening.
