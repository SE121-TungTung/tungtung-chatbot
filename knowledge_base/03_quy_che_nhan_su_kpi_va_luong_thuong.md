# QUY CHẾ VẬN HÀNH NHÂN SỰ, ĐÁNH GIÁ KPI VÀ CHẾ ĐỘ LƯƠNG THƯỞNG
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: QC-NS-KPI-0126 | Danh mục: Quy chế đào tạo & Thi cử*

## 1. Hệ thống Vai trò Nhân sự (Roles)
Hệ thống TungTung vận hành với các vai trò: Giáo viên chính (`TEACHER`), Trợ giảng (`TA`), Nhân viên văn phòng (`OFFICE_ADMIN`), Quản lý trung tâm (`CENTER_ADMIN`) và Quản trị hệ thống (`SYSTEM_ADMIN`).

## 2. Cấu trúc và Trọng số Đánh giá KPI (Thang điểm 0.0 – 1.0)
Điểm KPI của Giáo viên và Trợ giảng gồm 4 nhóm tiêu chí chính:
- **Nhóm A – Chất lượng giảng dạy / Hỗ trợ giảng dạy (Trọng số 0.40):** Gồm tỷ lệ học viên đạt điểm TB trở lên (A1: trọng số tuyệt đối 0.120, ngưỡng Min 40% với GV và 30% với TA), tỷ lệ học viên giỏi (A2: 0.020), nộp giáo án trước 1 tuần / điểm đánh giá từ GV chính (A3: 0.080), dạy đủ buổi không vắng (A4: 0.080, ngưỡng Min 80%), hoàn thành đúng tiến độ syllabus / chấm bài đúng hạn (A5: 0.080), số học viên đạt giải (A6: 0.020).
- **Nhóm B – Nề nếp & Kỷ luật sư phạm (Trọng số 0.30):** Gồm tỷ lệ lên lớp đúng giờ (B1: 0.150, ngưỡng Min 50% với GV và 90% với TA) và tác phong nội quy sư phạm / chuẩn bị phòng học (B2: 0.150).
- **Nhóm C – Sự hài lòng & Giữ chân học viên (Trọng số 0.20):** Tỷ lệ học viên đăng ký khóa tiếp theo hoặc nộp bài đầy đủ (C1: 0.200, ngưỡng Min 70% với GV và 60% với TA).
- **Nhóm D – Hoạt động phát triển & Thương hiệu (Trọng số 0.10):** Sáng kiến cải tiến (D1: 0.025), tham gia sự kiện (D2: 0.050), chia sẻ truyền thông (D3: 0.025).

## 3. Công thức Tính Thưởng KPI và Lương Hàng Tháng
1. **Công thức tính điểm từng tiêu chí:**
   - Nếu $Actual < Min$: $Score = 0$.
   - Nếu $Actual \ge Max$: $Score = 	ext{Trọng số tuyệt đối}$.
   - Nếu $Min \le Actual < Max$: $Score = 	ext{Trọng số tuyệt đối} 	imes rac{Actual - Min}{Max - Min}$.
2. **Quỹ thưởng KPI tối đa:**
   - **Giáo viên (`TEACHER`):** $	ext{Bonus} = 15,000,000	ext{ VNĐ} 	imes Total\_Score$ (Hình thức `FIXED_PER_PERIOD`).
   - **Trợ giảng (`TA`):** $	ext{Bonus} = 15,000	ext{ VNĐ/giờ} 	imes 	ext{Số giờ hỗ trợ thực tế} 	imes Total\_Score$ (Hình thức `PER_HOUR`).
3. **Chế độ lương theo loại hợp đồng:**
   - **Giáo viên Full-time Việt Nam:** Nhận lương cứng (`base_salary`) + Thưởng KPI + Tiền dạy thế (`sub_pay`) + Phụ cấp.
   - **Giáo viên Full-time Bản ngữ (`is_native = true`):** Lương cứng được nhân với hệ số `native_multiplier` theo cấu hình trung tâm ($Base\_Salary_{Native} = Base\_Salary_{Standard} 	imes Native\_Multiplier$). Lưu ý: Thưởng KPI **không** nhân với `native_multiplier`.
   - **Giáo viên Part-time:** Lương tính theo số buổi thực dạy nhân đơn giá tiết học và hệ số lớp đặc biệt, cộng thưởng KPI và tiền dạy thế.
4. **Quy trình Khiếu nại KPI (Dispute):** Nhân sự chỉ được gửi khiếu nại khi bản ghi KPI ở trạng thái `APPROVED` và trong vòng **48 giờ** kể từ thời điểm duyệt (`approved_at`). Mỗi bản ghi chỉ có tối đa 01 khiếu nại `PENDING` tại một thời điểm.
