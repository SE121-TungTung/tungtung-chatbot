# QUY ĐỊNH XẾP THỜI KHÓA BIỂU, SĨ SỐ LỚP HỌC VÀ QUY TRÌNH DẠY THAY
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: QD-TKB-0426 | Danh mục: Quy chế đào tạo & Thi cử*

## 1. Quy chuẩn Sĩ số và Ca học (Slot-based Schedule)
1. **Sĩ số lớp học tiêu chuẩn:** Mỗi lớp học tại TungTung Academy được giới hạn sĩ số tối đa là **15 học viên/lớp** (đối với lớp tiêu chuẩn) và tối đa **08 học viên/lớp** (đối với lớp IELTS Intensive/Master VIP) nhằm đảm bảo thời lượng tương tác trực tiếp với giáo viên.
2. **Cấu trúc ca học trong ngày:** Mỗi buổi học có thời lượng tiêu chuẩn **120 phút (2 giờ)**, được chia thành các ca cố định:
   - Ca Sáng 1: 08:00 – 10:00 | Ca Sáng 2: 10:15 – 12:15
   - Ca Chiều 1: 14:00 – 16:00 | Ca Chiều 2: 16:15 – 18:15
   - Ca Tối 1: 18:30 – 20:30 | Ca Tối 2: 19:30 – 21:30 (áp dụng lớp Online)
3. **Xếp lịch tự động bằng Thuật toán Di truyền (Genetic Algorithm - GA):** Hệ thống sử dụng thuật toán GA để tối ưu hóa thời khóa biểu, tuyệt đối tránh xung đột cứng (trùng phòng học, trùng lịch giáo viên, vượt sức chứa phòng) và tối ưu hóa nguyện vọng ca dạy của giáo viên.

## 2. Quy trình Xin Nghỉ phép và Đăng ký Dạy thay (Substitution Workflow)
1. **Thời hạn báo nghỉ có phép:** Giáo viên hoặc Trợ giảng có việc bận đột xuất phải tạo yêu cầu xin nghỉ dạy và đề xuất dạy thay trên hệ thống trước tối thiểu **48 giờ** so với giờ bắt đầu ca học để `CENTER_ADMIN` phê duyệt và điều phối giáo viên dạy thế.
2. **Trường hợp cấp cứu / ốm đau đột xuất:** Phải gọi điện thoại trực tiếp báo cho bộ phận Giáo vụ tối thiểu **04 giờ** trước ca dạy và bổ sung giấy tờ xác nhận y tế sau đó.
3. **Chế độ thanh toán tiền dạy thế (Sub Pay):**
   - Giáo viên nhận dạy thay một ca học của đồng nghiệp được thanh toán theo **đơn giá dạy Part-time tiêu chuẩn** của giáo viên dạy thay đó.
   - Đối với Giáo viên Full-time: Tiền dạy thế được hạch toán riêng vào mục `sub_pay` và cộng thêm vào bảng lương cuối tháng.
   - Mọi yêu cầu dạy thế phải được `CENTER_ADMIN` phê duyệt trước **24 giờ** khi lớp học diễn ra.
4. **Chế tài tự ý bỏ lớp / nghỉ không báo trước:**
   - Giáo viên tự ý nghỉ dạy không báo trước hoặc báo muộn dưới 4 giờ mà không có lý do bất khả kháng sẽ bị **phạt 200% đơn giá buổi dạy đó** và bị chấm **0 điểm tại tiêu chí KPI A4** trong kỳ.
   - Nếu trung tâm không kịp bố trí giáo viên dạy thay khiến buổi học bị hủy, hệ thống sẽ **hoàn trả 100% học phí của buổi học đó** vào Ví điện tử của toàn bộ học viên trong lớp, đồng thời giáo viên vi phạm chịu kỷ luật hành chính **Mức độ 3**.
