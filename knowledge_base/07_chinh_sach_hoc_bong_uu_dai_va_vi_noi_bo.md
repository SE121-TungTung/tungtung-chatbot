# CHÍNH SÁCH ƯU ĐÃI HỌC PHÍ COMBO, GIỚI THIỆU BẠN BÈ VÀ VÍ ĐIỆN TỬ NỘI BỘ
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: TC-UD-0726 | Danh mục: Khung học phí & Chính sách bảo lưu*

## 1. Chính sách Ưu đãi Đăng ký Lộ trình Combo
Học viên đăng ký trọn gói lộ trình nhiều khóa học liên tiếp trong cùng một lần thanh toán được hưởng mức chiết khấu trực tiếp trên tổng học phí:
- **Combo 2 khóa liên tiếp** (ví dụ: Pre-IELTS + IELTS Intensive 5.5): Giảm ngay **10%** tổng học phí và tặng bộ tài liệu Flashcard FSRS độc quyền.
- **Combo 3 khóa trở lên** (ví dụ: Foundation -> Pre-IELTS -> Intensive -> Fighter 6.5): Giảm ngay **15%** tổng học phí, miễn phí 02 lần thi thử IELTS Mock Test 4 kỹ năng trên phòng Lab chuẩn IDP và hỗ trợ trả góp 0% lãi suất đến 12 tháng.
- **Ưu đãi Sinh viên / Học sinh giỏi:** Giảm thêm **300,000 VNĐ** khi xuất trình thẻ học sinh/sinh viên chính quy hoặc giấy khen Học sinh Giỏi cấp Trường/Tỉnh. (Tổng mức giảm cộng dồn tối đa không vượt quá 20% giá trị hóa đơn).

## 2. Chương trình Giới thiệu Bạn bè (Referral Program)
- Khi một học viên đang theo học tại TungTung Academy giới thiệu thành công một học viên mới đăng ký khóa học bất kỳ từ 24 buổi trở lên:
  - **Người giới thiệu:** Nhận ngay **500,000 VNĐ** cộng trực tiếp vào Ví điện tử nội bộ (`Internal Wallet`).
  - **Học viên mới được giới thiệu:** Được giảm trực tiếp **500,000 VNĐ** vào hóa đơn học phí khóa đầu tiên.

## 3. Cơ chế Vận hành Ví Điện tử Nội bộ (`Internal Wallet`)
1. Mỗi tài khoản người dùng trên hệ thống TungTung (Học viên, Giáo viên, Trợ giảng) đều được tích hợp một Ví tài chính nội bộ (`User.wallet_balance`).
2. **Nguồn tiền nạp vào Ví (`Credit Transaction`):**
   - Tiền hoàn trả học phí tự động khi lớp học bị hủy buổi do sự cố từ phía Trung tâm hoặc giáo viên nghỉ đột xuất không có người dạy thay.
   - Tiền thưởng từ quỹ học bổng TungTung Bright Stars hoặc thưởng giới thiệu bạn bè.
   - Tiền lương và thưởng KPI hàng tháng đã được `CENTER_ADMIN` phê duyệt chi trả (`PAID`) đối với Giáo viên và Trợ giảng.
3. **Sử dụng và Rút tiền từ Ví (`Debit Transaction`):**
   - Học viên có thể dùng số dư Ví để thanh toán trực tiếp hóa đơn học phí khóa mới hoặc lệ phí thi lại.
   - Người dùng có thể gửi yêu cầu rút tiền về tài khoản ngân hàng cá nhân chính chủ. Bộ phận Kế toán / Giáo vụ (`OFFICE_ADMIN` / `CENTER_ADMIN`) sẽ đối soát và chuyển khoản trong vòng **02 ngày làm việc**.
   - Mọi giao dịch biến động số dư đều bắt buộc lưu vết lịch sử giao dịch (`WalletTransaction`) kèm khóa bi quan (`SELECT ... FOR UPDATE`) để chống gian lận tài chính.
