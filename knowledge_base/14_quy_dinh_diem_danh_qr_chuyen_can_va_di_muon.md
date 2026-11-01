# QUY ĐỊNH ĐIỂM DANH QR, CHUYÊN CẦN, ĐI MUỘN VÀ XIN NGHỈ PHÉP
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: QD-DD-1426 | Danh mục: Nội quy lớp học & Chuyên cần*

## 1. Quy trình Điểm danh Đầu giờ (10 Phút Đầu tiên)
1. Giáo viên chính (`TEACHER`) và Trợ giảng (`TA`) thực hiện điểm danh học viên thông qua mã **QR Điểm danh động** hoặc điểm danh trực tiếp trên phân hệ Quản lý Lớp học của hệ thống LMS trong vòng **10 phút đầu tiên** của mỗi ca học.
2. Trạng thái điểm danh trên hệ thống được ghi nhận vào bảng `attendance_records` với 4 trạng thái chuẩn: `PRESENT` (Có mặt đúng giờ), `LATE` (Đi muộn hợp lệ), `ABSENT_EXCUSED` (Vắng có phép), `ABSENT_UNEXCUSED` (Vắng không phép).

## 2. Quy định Xử lý Đi học Muộn (Late Policy)
1. **Đi muộn dưới hoặc bằng 15 phút ($\le 15$ phút):** Học viên được phép vào lớp, hệ thống ghi nhận trạng thái `LATE`. Học viên cần di chuyển nhẹ nhàng về chỗ ngồi để không làm gián đoạn bài giảng.
2. **Đi muộn quá 15 phút ($> 15$ phút) mà không có lý do bất khả kháng báo trước:**
   - Học viên sẽ **không được phép vào lớp học trực tiếp** của ca học đó nhằm đảm bảo sự tập trung cho giáo viên và các học viên khác.
   - Hệ thống tự động ghi nhận buổi học đó là **Vắng học không phép (`ABSENT_UNEXCUSED`)**.

## 3. Quy định Xin Nghỉ phép và Số buổi Vắng Tối đa
1. **Cách thức và thời hạn xin nghỉ có phép:**
   - Học viên muốn xin nghỉ có phép bắt buộc phải gửi đơn xin nghỉ trên cổng LMS hoặc nhắn tin xác nhận với Trợ giảng phụ trách lớp tối thiểu **04 tiếng (4 giờ)** trước thời điểm buổi học bắt đầu.
   - Nếu thông báo muộn hơn 04 tiếng trước giờ học (trừ trường hợp cấp cứu y tế), buổi nghỉ đó vẫn bị tính là **Vắng không phép**.
2. **Giới hạn số buổi vắng tối đa trong khóa học (24 buổi):**
   - Số buổi vắng tối đa cho phép trong toàn khóa học 24 buổi là **03 buổi** (tương đương tỷ lệ chuyên cần đạt tối thiểu **87.5% > 85%**).
   - Nếu học viên **vắng không phép quá 02 buổi liên tiếp**, bộ phận Giáo vụ (`OFFICE_ADMIN`) sẽ lập tức liên hệ trực tiếp với học viên và phụ huynh để cảnh báo.
   - Nếu học viên **vắng từ buổi thứ 04 trở đi** (bất kể có phép hay không phép), học viên sẽ **lập tức mất quyền lợi Cam kết đầu ra** và không được xếp lịch học bù/phụ đạo miễn phí với Trợ giảng.
