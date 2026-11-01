import os
import json
import shutil

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_DIR = os.path.join(BASE_DIR, "knowledge_base")
TEST_DOCS_DIR = os.path.join(BASE_DIR, "test_documents")
DATA_DIR = os.path.join(BASE_DIR, "data")

os.makedirs(KB_DIR, exist_ok=True)
os.makedirs(TEST_DOCS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

DOCUMENTS = [
    # ==================== DANH MỤC 1: QUY CHẾ ĐÀO TẠO & THI CỬ (4 TÀI LIỆU) ====================
    {
        "filename": "01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md",
        "category": "business",
        "topic_group": "academic_regulations",
        "title": "Quy chế Đào tạo, Kiểm tra Định kỳ và Xét Tốt nghiệp",
        "content": """# QUY CHẾ ĐÀO TẠO, KIỂM TRA ĐỊNH KỲ VÀ XÉT TỐT NGHIỆP
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: QC-DT-0126 | Danh mục: Quy chế đào tạo & Thi cử*

## 1. Kiểm tra xếp lớp đầu vào (Placement Test)
1. Mọi học viên mới đăng ký tại TungTung Academy (bao gồm học viên chính thức và học viên nhận chuyển nhượng học phí) bắt buộc phải tham gia bài kiểm tra năng lực đầu vào (Placement Test) gồm 4 kỹ năng: Nghe, Nói, Đọc, Viết.
2. Thời lượng bài kiểm tra đầu vào là 60 phút cho phần trắc nghiệm Nghe - Đọc - Viết ngắn trên hệ thống LMS và 10-15 phút phỏng vấn Speaking trực tiếp 1-1 với Giáo viên chuyên môn.
3. Kết quả Placement Test có giá trị hiệu lực trong vòng 30 ngày kể từ ngày thi. Nếu quá 30 ngày học viên mới nhập học, học viên phải thực hiện bài kiểm tra lại để đảm bảo xếp đúng lớp phù hợp trình độ.

## 2. Quy chế Kiểm tra Định kỳ (Mid-term và Final Test)
1. **Lịch trình kiểm tra bắt buộc:** Trong mỗi khóa học tiêu chuẩn (24 buổi), học viên bắt buộc phải tham gia đầy đủ 02 kỳ thi lớn:
   - **Kỳ thi Giữa kỳ (Mid-term Test):** Tổ chức vào **buổi học thứ 12** của khóa học.
   - **Kỳ thi Cuối kỳ (Final Test):** Tổ chức vào **buổi học thứ 24** của khóa học.
2. **Quy định thi bù do lý do bất khả kháng:** Học viên vắng thi vì lý do bất khả kháng (ốm đau có giấy viện, trùng lịch thi học kỳ tại trường chính quy) phải nộp đơn xin thi bù trên hệ thống LMS trong vòng **48 giờ** kể từ giờ thi chính thức. Thi bù lần đầu tiên do ốm đau hợp lệ được **miễn phí 100%**.
3. **Lệ phí thi lại / thi bù do vắng không phép:** Học viên tự ý vắng thi không phép hoặc có điểm thi thấp hơn mức yêu cầu tối thiểu của khóa học bắt buộc phải đăng ký thi lại. Lệ phí thi lại là **150,000 VNĐ/lần** để trang trải chi phí đề thi, phòng máy và giáo viên khảo thí chấm bài.

## 3. Điều kiện Xét Tốt nghiệp và Cấp Chứng chỉ Hoàn thành Khóa học
1. Học viên được xét công nhận tốt nghiệp khóa học và cấp Chứng chỉ điện tử định dạng PDF khổ A4 (có mã QR xác thực chống giả mạo trên cổng thông tin TungTung) khi đồng thời thỏa mãn 03 điều kiện sau:
   - Tỷ lệ điểm danh chuyên cần toàn khóa đạt tối thiểu **80%** (hoặc **85%** đối với các lớp áp dụng hợp đồng Cam kết đầu ra).
   - Điểm tổng kết bài thi Cuối kỳ (Final Test Overall) đạt từ mức điểm chuẩn đầu ra của khóa học đó trở lên (ví dụ: đạt tối thiểu 5.5 đối với khóa Intensive 5.5).
   - Đã hoàn tất 100% nghĩa vụ học phí và không đang trong thời gian thi hành kỷ luật từ Mức độ 2 trở lên.
2. Chứng chỉ hoàn thành khóa học được hệ thống tự động khởi tạo trong vòng **03 ngày làm việc** sau khi Giáo viên chính hoàn tất nhập bảng điểm Final Test và Quản lý trung tâm (`CENTER_ADMIN`) phê duyệt danh sách tốt nghiệp.
"""
    },
    {
        "filename": "02_chinh_sach_cam_ket_dau_ra_assured_band.md",
        "category": "business",
        "topic_group": "academic_regulations",
        "title": "Chính sách Cam kết Đầu ra (Assured Band Policy) và Học bổng Vinh danh",
        "content": """# CHÍNH SÁCH CAM KẾT ĐẦU RA (ASSURED BAND POLICY) VÀ HỌC BỔNG VINH DANH
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: CS-CK-0226 | Danh mục: Quy chế đào tạo & Thi cử*

## 1. Quyền lợi Cam kết Đầu ra
TungTung Academy cam kết hỗ trợ học viên **học lại hoàn toàn miễn phí 01 khóa học tương đương** (hoặc hoàn trả 100% học phí theo điều khoản hợp đồng VIP) nếu học viên tham dự kỳ thi IELTS quốc tế chính thức nhưng chưa đạt được band điểm mục tiêu đã cam kết trong Hợp đồng Đào tạo.

## 2. Bốn (04) Điều kiện Ràng buộc Bắt buộc để Hưởng Cam kết Đầu ra
Để được kích hoạt quyền lợi học lại miễn phí, học viên phải chứng minh việc đáp ứng đầy đủ và đồng thời cả **04 tiêu chí** sau:
1. **Tiêu chí Chuyên cần:** Tham gia học tập trực tiếp tại lớp đạt tỷ lệ tối thiểu **85%** tổng số buổi của khóa học (tức là không vắng quá **03 buổi** đối với khóa học 24 buổi, kể cả vắng có phép hay không phép, và không vi phạm quy định đi muộn quá 15 phút).
2. **Tiêu chí Bài tập về nhà (LMS Homework):** Hoàn thành và nộp đúng hạn (trước 23h59 ngày hôm trước buổi học tiếp theo) tối thiểu **80%** tổng số lượng bài tập về nhà trên hệ thống LMS, với điểm số trung bình các bài tập đạt từ **5.0 trở lên**.
3. **Tiêu chí Điểm thi Định kỳ:** Tham dự đầy đủ cả kỳ thi Giữa kỳ (Mid-term buổi 12) và Cuối kỳ (Final buổi 24), đạt điểm trung bình tối thiểu **5.5** (đối với lớp cam kết đầu ra 6.0) hoặc tương đương **70%** tổng điểm yêu cầu của khóa học.
4. **Tiêu chí Thời hạn Thi thật:** Học viên phải đăng ký và tham gia kỳ thi IELTS chính thức tại IDP hoặc Hội đồng Anh (British Council) trong thời hạn tối đa **30 ngày** kể từ ngày buổi học cuối cùng kết thúc. Bản sao chứng chỉ điểm thi (TRF) phải được gửi về bộ phận Giáo vụ trong vòng **07 ngày** kể từ ngày có kết quả.

## 3. Các Trường hợp Tự động Mất Quyền Cam kết Đầu ra
Học viên sẽ bị hủy bỏ vĩnh viễn quyền lợi Cam kết đầu ra mà không được bồi hoàn nếu vi phạm một trong các trường hợp:
- Gian lận trong kỳ thi Mid-term hoặc Final Test (nhờ người thi hộ, chép bài, sử dụng tài liệu trái phép).
- Nộp đơn xin bảo lưu khóa học giữa chừng với tổng thời gian bảo lưu kéo dài **quá 03 tháng**.
- Bị xử lý kỷ luật từ **Mức độ 2** (Cảnh cáo bằng văn bản) trở lên.
- Vắng học từ **buổi thứ 4 trở đi** trong một khóa học 24 buổi.

## 4. Quỹ Học bổng Vinh danh "TungTung Bright Stars"
Nhằm khích lệ tinh thần học tập, học viên đạt điểm cao trong kỳ thi IELTS quốc tế chính thức sẽ nhận được phần thưởng từ quỹ "TungTung Bright Stars":
- **Đạt IELTS Overall 7.0 – 7.5:** Thưởng nóng **1,500,000 VNĐ** tiền mặt và tặng Voucher giảm **10%** học phí khóa tiếp theo cho người thân.
- **Đạt IELTS Overall 8.0 – 8.5:** Thưởng nóng **4,000,000 VNĐ** tiền mặt, ghi danh lên Bảng vàng danh dự toàn hệ thống và tặng 01 khóa học kỹ năng mềm trị giá **3,000,000 VNĐ**.
- **Đạt IELTS Overall 9.0:** Thưởng nóng **10,000,000 VNĐ** tiền mặt và đặc cách tuyển thẳng vị trí Trợ giảng/Giáo viên tập sự tại TungTung Academy.
- **Học viên Xuất sắc nhất lớp (Best Student of the Class):** Nhận quà lưu niệm độc quyền và Voucher học phí trị giá **500,000 VNĐ**.
"""
    },
    {
        "filename": "03_quy_che_nhan_su_kpi_va_luong_thuong.md",
        "category": "business",
        "topic_group": "academic_regulations",
        "title": "Quy chế Vận hành Nhân sự, Đánh giá KPI và Chế độ Lương thưởng",
        "content": """# QUY CHẾ VẬN HÀNH NHÂN SỰ, ĐÁNH GIÁ KPI VÀ CHẾ ĐỘ LƯƠNG THƯỞNG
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
   - Nếu $Actual \ge Max$: $Score = \text{Trọng số tuyệt đối}$.
   - Nếu $Min \le Actual < Max$: $Score = \text{Trọng số tuyệt đối} \times \frac{Actual - Min}{Max - Min}$.
2. **Quỹ thưởng KPI tối đa:**
   - **Giáo viên (`TEACHER`):** $\text{Bonus} = 15,000,000\text{ VNĐ} \times Total\_Score$ (Hình thức `FIXED_PER_PERIOD`).
   - **Trợ giảng (`TA`):** $\text{Bonus} = 15,000\text{ VNĐ/giờ} \times \text{Số giờ hỗ trợ thực tế} \times Total\_Score$ (Hình thức `PER_HOUR`).
3. **Chế độ lương theo loại hợp đồng:**
   - **Giáo viên Full-time Việt Nam:** Nhận lương cứng (`base_salary`) + Thưởng KPI + Tiền dạy thế (`sub_pay`) + Phụ cấp.
   - **Giáo viên Full-time Bản ngữ (`is_native = true`):** Lương cứng được nhân với hệ số `native_multiplier` theo cấu hình trung tâm ($Base\_Salary_{Native} = Base\_Salary_{Standard} \times Native\_Multiplier$). Lưu ý: Thưởng KPI **không** nhân với `native_multiplier`.
   - **Giáo viên Part-time:** Lương tính theo số buổi thực dạy nhân đơn giá tiết học và hệ số lớp đặc biệt, cộng thưởng KPI và tiền dạy thế.
4. **Quy trình Khiếu nại KPI (Dispute):** Nhân sự chỉ được gửi khiếu nại khi bản ghi KPI ở trạng thái `APPROVED` và trong vòng **48 giờ** kể từ thời điểm duyệt (`approved_at`). Mỗi bản ghi chỉ có tối đa 01 khiếu nại `PENDING` tại một thời điểm.
"""
    },
    {
        "filename": "04_quy_dinh_xep_lich_hoc_va_day_thay.md",
        "category": "business",
        "topic_group": "academic_regulations",
        "title": "Quy định Xếp Thời khóa biểu, Sĩ số Lớp học và Quy trình Dạy thay",
        "content": """# QUY ĐỊNH XẾP THỜI KHÓA BIỂU, SĨ SỐ LỚP HỌC VÀ QUY TRÌNH DẠY THAY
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
"""
    },

    # ==================== DANH MỤC 2: KHUNG HỌC PHÍ & CHÍNH SÁCH BẢO LƯU (4 TÀI LIỆU) ====================
    {
        "filename": "05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "title": "Khung Học phí Các Khóa IELTS Năm 2026 và Phương thức Thanh toán",
        "content": """# KHUNG HỌC PHÍ CÁC KHÓA HỌC IELTS NĂM 2026 VÀ PHƯƠNG THỨC THANH TOÁN
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: TC-HP-0526 | Danh mục: Khung học phí & Chính sách bảo lưu*

## 1. Bảng Biểu phí Chi tiết Các Khóa học IELTS (Áp dụng từ 01/01/2026)
Học phí dưới đây được tính trọn gói cho 01 khóa học (đã bao gồm giáo trình bản quyền trên LMS, tài khoản luyện đề AI Grader và lệ phí thi Mid-term/Final lần đầu):

| Mã khóa | Tên khóa học | Đầu vào | Đầu ra cam kết | Thời lượng | Học phí tiêu chuẩn (VNĐ) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **FD-01** | IELTS Foundation (Mất gốc) | 0.0 – 2.0 | 3.5+ | 24 buổi (48 giờ) | **4,800,000 VNĐ** |
| **PRE-02** | Pre-IELTS Chuẩn hóa | 3.5 | 4.5+ | 24 buổi (48 giờ) | **5,900,000 VNĐ** |
| **INT-03** | IELTS Intensive (Bứt tốc) | 4.5 | 5.5+ | 24 buổi (48 giờ) | **7,500,000 VNĐ** |
| **FGT-04** | IELTS Fighter (Chuyên sâu) | 5.5 | 6.5+ | 30 buổi (60 giờ) | **9,800,000 VNĐ** |
| **MST-05** | IELTS Master VIP (Cao cấp) | 6.5 | 7.5+ | 24 buổi (48 giờ) | **13,500,000 VNĐ** |
| **SPK-06** | IELTS Speaking & Writing 1-1 | 5.0+ | Tăng 1.0 Band | 15 buổi (30 giờ) | **11,200,000 VNĐ** |

## 2. Thời hạn Hoàn tất Học phí
1. Học phí phải được thanh toán đầy đủ ít nhất **05 ngày làm việc** trước ngày khai giảng dự kiến của lớp học.
2. Hệ thống sẽ tự động khóa quyền xếp lớp chính thức nếu học viên chưa hoàn tất thanh toán trước thời hạn 05 ngày làm việc này, trừ trường hợp có phê duyệt trả góp đặc biệt từ Ban Giám đốc.

## 3. Các Phương thức Thanh toán Được Hỗ trợ
1. **Cổng thanh toán trực tuyến tự động (PayOS / VietQR / VNPay / MoMo):** Quét mã QR trực tiếp trên trang Hóa đơn học phí của cổng Học viên, gạch nợ tức thì sau 5 giây.
2. **Chuyển khoản ngân hàng pháp nhân:** Nội dung chuyển khoản bắt buộc ghi theo cú pháp: `[Họ Tên Học Viên] - [Số điện thoại] - [Mã khóa học]`.
3. **Thanh toán qua Ví điện tử nội bộ (`Internal Wallet`):** Sử dụng số dư khả dụng từ tiền hoàn phí hoặc học bổng trong ví cá nhân trên hệ thống TungTung.
4. **Thanh toán tại quầy Giáo vụ & Trả góp 0%:** Hỗ trợ tiền mặt, quẹt thẻ POS hoặc trả góp lãi suất **0%** qua thẻ tín dụng của 25 ngân hàng đối tác với kỳ hạn linh hoạt **3, 6, 9 hoặc 12 tháng** (áp dụng cho hóa đơn từ 6,000,000 VNĐ trở lên).
"""
    },
    {
        "filename": "06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "title": "Chính sách Bảo lưu, Chuyển lớp, Chuyển nhượng và Hoàn trả Học phí",
        "content": """# CHÍNH SÁCH BẢO LƯU, CHUYỂN LỚP, CHUYỂN NHƯỢNG VÀ HOÀN TRẢ HỌC PHÍ
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: TC-BL-0626 | Danh mục: Khung học phí & Chính sách bảo lưu*

## 1. Quy định Chi tiết về Bảo lưu Học phí
1. **Điều kiện bảo lưu hợp lệ:** Chỉ giải quyết khi học viên có giấy tờ chứng thực pháp lý thuộc một trong các trường hợp:
   - Điều trị y tế dài ngày (có Giấy xác nhận bệnh án/Giấy ra viện từ bệnh viện cấp Quận/Huyện trở lên).
   - Đi công tác hoặc học tập bắt buộc xa nơi cư trú (có Quyết định cử đi công tác/học tập đóng dấu mộc đỏ của cơ quan/trường học).
   - Biến cố gia đình nghiêm trọng (thiên tai, hỏa hoạn, tang sự trực hệ).
2. **Thời hạn và số lần bảo lưu:**
   - Thời hạn bảo lưu tối đa là **06 tháng** kể từ ngày nộp đơn hợp lệ.
   - Mỗi hợp đồng đào tạo chỉ được bảo lưu **tối đa 01 lần**.
   - **Lưu ý quan trọng về Cam kết đầu ra:** Nếu học viên bảo lưu kéo dài **quá 03 tháng**, học viên vẫn được giữ học phí để học tiếp nhưng sẽ **tự động mất quyền lợi Cam kết đầu ra** (học lại miễn phí).
3. **Nguyên tắc quy đổi và Lệ phí bảo lưu:**
   - Học phí bảo lưu được tính theo tỷ lệ số buổi thực tế chưa diễn ra kể từ thời điểm nộp đơn (không tính bảo lưu hồi tố cho các buổi đã tự ý nghỉ trước đó).
   - Lệ phí bảo lưu lần đầu: **Miễn phí (0 VNĐ)**.
   - Gia hạn bảo lưu thêm (tối đa không quá **02 tháng**): Lệ phí hành chính **500,000 VNĐ**.

## 2. Quy định Chuyển lớp và Chuyển nhượng Học phí
1. **Chuyển lớp cùng trình độ:**
   - Thời hạn cho phép: Chỉ giải quyết trong vòng **02 tuần đầu tiên (hoặc không quá 04 buổi học đầu tiên)** của khóa học.
   - Điều kiện: Lớp chuyển đến còn chỗ trống (sĩ số chưa vượt quá **15 học viên/lớp**) và học viên đạt yêu cầu kiểm tra tương thích.
   - Lệ phí chuyển lớp: **200,000 VNĐ/lần**.
2. **Chuyển nhượng học phí cho người khác:**
   - Học viên không thể tiếp tục theo học được phép chuyển nhượng số học phí còn lại cho người thân hoặc bạn bè **chưa từng là học viên của Trung tâm**.
   - Lệ phí chuyển nhượng hồ sơ: **500,000 VNĐ/lần**. Người nhận chuyển nhượng bắt buộc phải làm bài Placement Test để xếp lớp.

## 3. Chính sách Hoàn trả Học phí (Refund Policy)
1. **Hoàn trả 100% học phí:** Học viên nộp đơn xin rút học phí ít nhất **07 ngày** trước ngày khai giảng chính thức.
2. **Hoàn trả 50% học phí:** Học viên nộp đơn xin rút học phí trong khoảng từ **03 đến 06 ngày** trước ngày khai giảng chính thức.
3. **Không hoàn trả học phí (0%):** Áp dụng cho mọi trường hợp nộp đơn dưới **03 ngày** trước ngày khai giảng, hoặc sau khi lớp học đã khai giảng từ **01 buổi trở lên**.
"""
    },
    {
        "filename": "07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "title": "Chính sách Ưu đãi Học phí Combo, Giới thiệu Bạn bè và Ví Điện tử Nội bộ",
        "content": """# CHÍNH SÁCH ƯU ĐÃI HỌC PHÍ COMBO, GIỚI THIỆU BẠN BÈ VÀ VÍ ĐIỆN TỬ NỘI BỘ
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
"""
    },
    {
        "filename": "08_chinh_sach_tai_khoan_guest_va_freemium.md",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "title": "Chính sách Trải nghiệm Miễn phí (Freemium) cho Khách vãng lai và Học viên Trải nghiệm",
        "content": """# CHÍNH SÁCH TRẢI NGHIỆM MIỄN PHÍ (FREEMIUM) CHO KHÁCH VÃNG LAI VÀ HỌC VIÊN TRẢI NGHIỆM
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
"""
    },

    # ==================== DANH MỤC 3: LỘ TRÌNH CÁC KHÓA IELTS (4 TÀI LIỆU) ====================
    {
        "filename": "09_lo_trinh_khoa_ielts_foundation_0_35.md",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "title": "Lộ trình Chi tiết Khóa học IELTS Foundation (Từ 0.0 lên 3.5+)",
        "content": """# LỘ TRÌNH CHI TIẾT KHÓA HỌC IELTS FOUNDATION (TỪ 0.0 LÊN 3.5+)
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: LT-FD-0926 | Danh mục: Lộ trình các khóa IELTS*

## 1. Đối tượng và Mục tiêu Đầu ra
- **Mã khóa học:** `FD-01` (IELTS Foundation - Xây dựng nền tảng).
- **Đối tượng phù hợp:** Người mới bắt đầu từ con số 0, người mất gốc tiếng Anh lâu năm, phát âm sai nhiều, vốn từ vựng dưới 500 từ, điểm Placement Test từ **0.0 – 2.0**.
- **Cam kết đầu ra:** Đạt trình độ nền tảng tương đương **IELTS 3.5+** (hoặc CEFR A2 vững chắc), nắm vững toàn bộ ngữ pháp cốt lõi và phát âm chuẩn bảng phiên âm quốc tế IPA.
- **Thời lượng & Học phí:** **24 buổi học** (48 giờ học trực tiếp trên lớp + 24 giờ thực hành có Trợ giảng `TA` kèm cặp trên LMS). Học phí trọn gói: **4,800,000 VNĐ**.

## 2. Cấu trúc Syllabus 24 Buổi Học (Chia làm 3 Giai đoạn)
1. **Giai đoạn 1 (Buổi 1 – Buổi 8): Chuẩn hóa Phát âm IPA & Phản xạ Nghe cơ bản**
   - Làm chủ **44 âm trong bảng phiên âm quốc tế IPA** (20 nguyên âm đơn/đôi và 24 phụ âm), đặc biệt khắc phục lỗi mất âm đuôi (*ending sounds* `/s/`, `/z/`, `/t/`, `/d/`) và trọng âm từ (*word stress*).
   - Luyện nghe bắt từ khóa cơ bản: Đánh vần tên riêng, số điện thoại, ngày tháng, địa chỉ, giá tiền (chuẩn bị cho IELTS Listening Section 1).
2. **Giai đoạn 2 (Buổi 9 – Buổi 16): Hệ thống 12 Chủ điểm Ngữ pháp Nền tảng & 1,500 Từ vựng**
   - Nắm vững 6 thì cốt lõi trong IELTS (Hiện tại đơn, Hiện tại tiếp diễn, Hiện tại hoàn thành, Quá khứ đơn, Tương lai đơn, Tương lai gần), cấu trúc câu đơn, câu ghép với liên từ FANBOYS và mệnh đề quan hệ cơ bản.
   - **Buổi 12:** Thi Giữa kỳ (**Mid-term Test**) kiểm tra phát âm IPA, từ vựng và ngữ pháp.
   - Tích lũy **1,500 từ vựng thông dụng nhất** theo 10 chủ đề quen thuộc (Family, Hometown, Work & Study, Food, Travel, Hobbies, Weather, Shopping, Health, Daily Routine) thông qua hệ thống thẻ nhớ **Flashcard FSRS**.
3. **Giai đoạn 3 (Buổi 17 – Buổi 24): Viết câu hoàn chỉnh & Giao tiếp Speaking Part 1**
   - Thực hành viết đoạn văn ngắn (80 – 100 từ) đúng ngữ pháp, không mắc lỗi câu cụt (*sentence fragments*) hay lỗi dính câu (*run-on sentences*).
   - Luyện trả lời trôi chảy các câu hỏi IELTS Speaking Part 1 với độ dài 2 – 3 câu cho mỗi câu trả lời.
   - **Buổi 24:** Thi Cuối kỳ (**Final Test**) đánh giá toàn diện 4 kỹ năng để xét lên lớp **Pre-IELTS (3.5 – 4.5+)**.
"""
    },
    {
        "filename": "10_lo_trinh_khoa_pre_ielts_35_45.md",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "title": "Lộ trình Chi tiết Khóa học Pre-IELTS (Từ 3.5 lên 4.5+)",
        "content": """# LỘ TRÌNH CHI TIẾT KHÓA HỌC PRE-IELTS (TỪ 3.5 LÊN 4.5+)
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: LT-PRE-1026 | Danh mục: Lộ trình các khóa IELTS*

## 1. Đối tượng và Mục tiêu Đầu ra
- **Mã khóa học:** `PRE-02` (Pre-IELTS Chuẩn hóa Học thuật).
- **Đối tượng phù hợp:** Học viên đã hoàn thành khóa IELTS Foundation hoặc đạt điểm Placement Test từ **3.0 – 3.5**, đã có ngữ pháp cơ bản nhưng chưa từng tiếp xúc với định dạng đề thi IELTS học thuật (IELTS Academic).
- **Cam kết đầu ra:** Đạt trình độ **IELTS Overall 4.5+**, hiểu rõ cấu trúc 4 kỹ năng của đề thi IELTS và xử lý tốt các dạng câu hỏi cơ bản.
- **Thời lượng & Học phí:** **24 buổi học** (48 giờ trên lớp, 2-3 buổi/tuần). Học phí trọn gói: **5,900,000 VNĐ**.

## 2. Nội dung Trọng tâm theo 4 Kỹ năng
1. **Listening (Nghe hiểu):**
   - Làm chủ hoàn toàn **Section 1** (Hội thoại đời sống) và làm quen **Section 2** (Độc thoại hướng dẫn/giới thiệu địa điểm).
   - Thành thạo dạng bài *Form/Note/Table Completion* (Điền từ vào biểu mẫu) và *Short-answer questions*, nhận diện bẫy tự sửa lỗi (*Self-correction trap*).
2. **Reading (Đọc hiểu):**
   - Rèn luyện hai kỹ thuật cốt lõi: **Skimming** (đọc lướt nắm ý chính đoạn văn) và **Scanning** (đọc quét tìm tên riêng, con số, thuật ngữ).
   - Giải quyết các dạng câu hỏi nền tảng: *Sentence Completion*, *Summary Completion* và làm quen với *True/False/Not Given*.
3. **Writing (Viết học thuật):**
   - **Writing Task 1:** Làm quen với từ vựng mô tả xu hướng tăng/giảm (*increase, decrease, fluctuate, remain stable*), cách đọc số liệu từ biểu đồ đường (*Line Graph*) và biểu đồ cột (*Bar Chart*).
   - **Writing Task 2:** Học cách viết một đoạn văn nghị luận hoàn chỉnh (Topic Sentence -> Supporting Idea -> Example) và cấu trúc câu phức (*Although, Because, While, Whereas*).
4. **Speaking (Nói):**
   - Mở rộng câu trả lời **Speaking Part 1** bằng công thức **Direct Answer + Reason/Detail**.
   - Bắt đầu làm quen với thẻ gợi ý **Cue Card (Speaking Part 2)** với các chủ đề tả người (*Describe a person*) và tả địa điểm (*Describe a place*).
   - Mở rộng thêm **2,000 từ vựng học thuật sơ cấp** trên hệ thống Flashcard FSRS.
"""
    },
    {
        "filename": "11_lo_trinh_khoa_ielts_intensive_45_65.md",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "title": "Lộ trình Chi tiết Khóa học IELTS Intensive (4.5–5.5+) và IELTS Fighter (5.5–6.5+)",
        "content": """# LỘ TRÌNH CHI TIẾT KHÓA HỌC IELTS INTENSIVE (4.5–5.5+) VÀ IELTS FIGHTER (5.5–6.5+)
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: LT-INT-1126 | Danh mục: Lộ trình các khóa IELTS*

## 1. Khóa học IELTS Intensive (`INT-03`: Đầu vào 4.5 -> Đầu ra 5.5+)
- **Thời lượng & Học phí:** **24 buổi (48 giờ)** | Học phí: **7,500,000 VNĐ**.
- **Trọng tâm đào tạo:**
  - **Listening:** Nâng tỷ lệ đúng ở Section 1 & Section 2 lên trên 80%; bắt đầu chinh phục **Section 3** (Thảo luận học thuật giữa sinh viên và giáo sư) với dạng bài *Multiple Choice* và *Matching* (nhận diện bẫy *All options mentioned*).
  - **Reading:** Nắm vững quy trình xử lý 3 bài đọc trong 60 phút; phân biệt rõ **False** (trái ngược thông tin) và **Not Given** (không đủ thông tin kết luận) trong dạng bài *True/False/Not Given* & *Yes/No/Not Given*.
  - **Writing:** Hoàn thiện bố cục 4 đoạn chuẩn cho **Writing Task 1** (Introduction, Overview, Body 1, Body 2) cho cả 6 dạng biểu đồ (Line, Bar, Pie, Table, Map, Process). Viết hoàn chỉnh bài luận **Writing Task 2** tối thiểu 250 từ cho dạng *Opinion* và *Discussion*.
  - **Speaking:** Ứng dụng thành thạo phương pháp **PPF (Past - Present - Future)** để nói liên tục đủ 2 phút trong **Speaking Part 2** mà không bị bí ý.

## 2. Khóa học IELTS Fighter (`FGT-04`: Đầu vào 5.5 -> Đầu ra 6.5+)
- **Thời lượng & Học phí:** **30 buổi (60 giờ)** | Học phí: **9,800,000 VNĐ**.
- **Trọng tâm đào tạo:**
  - **Listening & Reading (Mục tiêu 6.5 – 7.5):** Tập trung giải quyết các dạng câu hỏi khó nhất gây mất điểm: *Matching Headings* (nối tiêu đề đoạn văn), *Matching Information* (tìm đoạn văn chứa thông tin) và **Listening Section 4** (bài giảng học thuật độc thoại không nghỉ giữa giờ).
  - **Writing (Mục tiêu 6.0 – 6.5+):** Nâng cấp tiêu chí *Lexical Resource* bằng bộ **Academic Collocations** theo 8 chủ đề lớn và nâng cấp *Grammatical Range* bằng cấu trúc đảo ngữ câu điều kiện (*Should/Were/Had*), câu bị động khách quan và mệnh đề phân từ. Học viên được chấm chữa chi tiết từng câu thông qua hệ thống **IELTS AI Grader** kết hợp Giáo viên chuyên môn.
  - **Speaking (Mục tiêu 6.0 – 6.5+):** Chinh phục **Speaking Part 3** (Thảo luận абстракт/xã hội chuyên sâu) bằng công thức **A.R.E.A (Answer – Reason – Example – Alternative)**, kiểm soát tốc độ nói ổn định 130 – 150 từ/phút (WPM) và giảm thiểu ngập ngừng.
"""
    },
    {
        "filename": "12_lo_trinh_khoa_ielts_master_65_75_plus.md",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "title": "Lộ trình Chi tiết Khóa học IELTS Master VIP (6.5–7.5+) và Luyện Cấp tốc 1-1",
        "content": """# LỘ TRÌNH CHI TIẾT KHÓA HỌC IELTS MASTER VIP (6.5–7.5+) VÀ LUYỆN CẤP TỐC 1-1
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: LT-MST-1226 | Danh mục: Lộ trình các khóa IELTS*

## 1. Khóa học IELTS Master VIP (`MST-05`: Đầu vào 6.5 -> Đầu ra 7.5+)
- **Thời lượng & Học phí:** **24 buổi (48 giờ)** | Học phí: **13,500,000 VNĐ**.
- **Quy mô lớp học đặc biệt:** Giới hạn tối đa **08 học viên/lớp**, giảng dạy trực tiếp bởi Đội ngũ Giáo viên cơ hữu có chứng chỉ **IELTS 8.0 – 8.5 Overall** hoặc Giáo viên Bản ngữ (`is_native = true`) giàu kinh nghiệm khảo thí.
- **Trọng tâm đào tạo chuyên sâu:**
  1. **Listening & Reading (Mục tiêu 8.0 – 9.0):** Rèn luyện kỹ năng đọc hiểu sâu (*Deep Comprehension*) các văn bản khoa học phức tạp từ *Nature, The Economist, New Scientist*; triệt tiêu các lỗi sai đáng tiếc ở các câu bẫy suy luận ngầm (*Inference questions*) và *Multiple Choice* nhiều đáp án.
  2. **Writing (Mục tiêu 7.0 – 7.5+):**
     - Tập trung tối đa vào tiêu chí **Task Response (TR)** và **Coherence & Cohesion (CC)**: Cách lập luận chặt chẽ, phản biện đa chiều (*Counter-argument & Refutation*), sử dụng phép quy chiếu (*Referencing*) và liên kết mạch lạc tự nhiên thay vì lạm dụng từ nối máy móc.
     - Chấm chữa chuyên sâu **12 bài Writing Task 1 và 12 bài Writing Task 2** theo chuẩn 4 tiêu chí chấm thi Cambridge.
  3. **Speaking (Mục tiêu 7.0 – 7.5+):**
     - Rèn luyện ngữ điệu tự nhiên (*Intonation*), nhấn nhá câu (*Sentence Stress*), sử dụng tự nhiên các *Idiomatic Expressions* và *C1/C2 Collocations* mà không bị gượng gạo (*memorized response*).
     - Luyện phát âm từng từ với công cụ **AI Pronunciation & IPA Alignment** trên hệ thống LMS.

## 2. Khóa học Luyện Kỹ năng Chuyên biệt 1-1 (`SPK-06`: Speaking & Writing Intensive)
- **Thời lượng & Học phí:** **15 buổi (30 giờ học 1 kèm 1)** | Học phí: **11,200,000 VNĐ**.
- **Đối tượng:** Học viên đã đạt điểm Listening & Reading cao (6.5 – 8.0) nhưng bị lệch điểm kỹ năng **Writing hoặc Speaking** (chỉ đạt 5.0 – 5.5), hoặc cần thi gấp trong vòng **1 tháng** để kịp nộp hồ sơ du học, xét tuyển đại học, định cư.
- **Đặc quyền:** Lịch học linh hoạt theo ca rảnh của học viên; lộ trình cá nhân hóa 100% dựa trên phân tích lỗi sai từ **Recommendation Engine (XGBoost & K-Means)** của TungTung.
"""
    },

    # ==================== DANH MỤC 4: NỘI QUY LỚP HỌC & CHUYÊN CẦN (4 TÀI LIỆU) ====================
    {
        "filename": "13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "title": "Nội quy Tác phong, Ứng xử Học viên và 4 Mức độ Xử lý Kỷ luật",
        "content": """# NỘI QUY TÁC PHONG, ỨNG XỬ HỌC VIÊN VÀ 4 MỨC ĐỘ XỬ LÝ KỶ LUẬT
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: QT-HV-0126-P1 | Danh mục: Nội quy lớp học & Chuyên cần*

## 1. Tiêu chuẩn Hành vi và Tác phong Học viên tại Trung tâm
1. **Giao tiếp văn minh:** Học viên phải giữ thái độ tôn trọng, hòa nhã và lễ phép với giáo viên, trợ giảng, nhân viên văn phòng, bảo vệ và các học viên khác, cả khi học trực tiếp tại cơ sở lẫn khi trao đổi trên bảng tin lớp học (`/messaging`) của hệ thống LMS.
2. **Quy định về trang phục:**
   - Học viên đến lớp phải mặc trang phục lịch sự, gọn gàng.
   - **Các trang phục bị nghiêm cấm:** Áo ba lỗ, áo sát nách khoét sâu, trang phục xuyên thấu phản cảm, quần đùi ngắn trên đùi (quần shorts thể thao quá ngắn), dép lê không quai hậu.
   - Chế tài: Nhắc nhở lần đầu; từ **lần vi phạm thứ 2 trở đi**, bộ phận Giáo vụ có quyền **từ chối cho vào lớp học**.
3. **Giữ gìn vệ sinh và bảo vệ tài sản chung:**
   - **Tuyệt đối không** mang đồ ăn có mùi hoặc nước uống có gas vào phòng học (chỉ được phép mang **nước lọc đóng chai**).
   - Nghiêm cấm viết, vẽ bậy lên bàn ghế, tường hoặc tự ý tháo gỡ, làm hư hỏng máy chiếu, bảng tương tác, tai nghe phòng Lab. Nếu làm hỏng phải **bồi thường 100% theo giá thị trường** tại thời điểm xảy ra sự việc.
4. **Sử dụng thiết bị điện tử trong giờ học:**
   - Phải tắt chuông hoặc chuyển điện thoại sang chế độ im lặng trước khi vào lớp.
   - Không được tự ý quay phim, ghi âm bài giảng hoặc phát tán tài liệu độc quyền của Trung tâm khi chưa có sự đồng ý của giáo viên đứng lớp.

## 2. Bốn (04) Mức độ Xử lý Kỷ luật Học viên
1. **Mức độ 1 – Nhắc nhở trực tiếp:** Áp dụng cho vi phạm nhẹ lần đầu (đi trễ dưới 15 phút, quên làm bài tập, dùng điện thoại trong giờ, mang nước ngọt vào lớp).
2. **Mức độ 2 – Cảnh cáo bằng văn bản & Thông báo cho phụ huynh:** Áp dụng khi tái phạm lỗi Mức độ 1 từ **lần thứ 3 trở lên**, có lời lẽ thiếu tôn trọng giáo viên/nhân viên, hoặc **vắng học không phép 03 buổi liên tiếp**. (Lưu ý: Bị kỷ luật từ Mức độ 2 trở lên sẽ **mất quyền Cam kết đầu ra**).
3. **Mức độ 3 – Đình chỉ học tập tạm thời (từ 01 đến 02 tuần):** Áp dụng đối với hành vi gây mất đoàn kết nghiêm trọng hoặc **cố tình gian lận trong kỳ thi định kỳ** (Mid-term / Final Test).
4. **Mức độ 4 – Buộc thôi học ngay lập tức (Không hoàn trả học phí):** Áp dụng cho các hành vi đặc biệt nghiêm trọng: Đánh nhau gây thương tích; trộm cắp hoặc cố ý phá hoại tài sản giá trị lớn; tung tin bịa đặt bôi nhọ uy tín Trung tâm trên mạng xã hội; mang chất cấm hoặc vũ khí vào cơ sở đào tạo.
"""
    },
    {
        "filename": "14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "title": "Quy định Điểm danh QR, Chuyên cần, Đi muộn và Xin nghỉ phép",
        "content": """# QUY ĐỊNH ĐIỂM DANH QR, CHUYÊN CẦN, ĐI MUỘN VÀ XIN NGHỈ PHÉP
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
"""
    },
    {
        "filename": "15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "title": "Quy định Nộp Bài tập về nhà trên LMS và Chế tài Nộp muộn",
        "content": """# QUY ĐỊNH NỘP BÀI TẬP VỀ NHÀ TRÊN LMS VÀ CHẾ TÀI NỘP MUỘN
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: QD-BT-1526 | Danh mục: Nội quy lớp học & Chuyên cần*

## 1. Hạn chót Nộp Bài tập Về nhà (Homework Deadline)
1. Sau mỗi buổi học trên lớp, hệ thống LMS sẽ mở các bài tập thực hành tương ứng bao gồm: Trắc nghiệm Reading & Listening, bài viết luận Writing và bài thu âm Speaking.
2. **Thời hạn nộp bài bắt buộc:** Toàn bộ bài tập về nhà của buổi học trước phải được hoàn thành và bấm nộp (*Submit*) trên hệ thống LMS trước **23h59 ngày hôm trước** của buổi học kế tiếp.
3. **Tỷ lệ hoàn thành tối thiểu:** Trong suốt khóa học, học viên bắt buộc phải hoàn thành tối thiểu **80%** tổng số lượng bài tập được giao, với điểm số trung bình các bài đạt từ **5.0 trở lên** để đủ điều kiện xét tốt nghiệp và duy trì Cam kết đầu ra.

## 2. Chế tài Xử lý Nộp Bài tập Muộn và Không Làm Bài tập
Hệ thống LMS tự động kiểm tra dấu thời gian nộp bài (`submitted_at`) và áp dụng quy tắc trừ điểm tự động như sau:
1. **Nộp muộn dưới 24 giờ sau hạn chót ($< 24$ giờ):**
   - Hệ thống vẫn cho phép nộp bài nhưng tự động **trừ 20% tổng số điểm** đạt được của bài tập đó.
2. **Nộp muộn từ 24 giờ trở lên sau hạn chót ($\ge 24$ giờ):**
   - Hệ thống **tự động khóa cổng tính điểm**, ghi nhận **0 điểm** cho bài tập đó trong bảng theo dõi chuyên cần. Học viên vẫn phải làm bù bài tập để Trợ giảng kiểm tra kiến thức nhưng không được phục hồi điểm chuyên cần bài tập.
3. **Chế tài không nộp bài tập 03 buổi liên tiếp:**
   - Học viên không hoàn thành bài tập về nhà trong **03 buổi học liên tục** sẽ bị **đình chỉ vào lớp chính khóa 01 buổi**.
   - Trong buổi bị đình chỉ đó, học viên bắt buộc phải có mặt tại **Phòng tự học (Self-study Lab)** của Trung tâm để hoàn thành toàn bộ số bài tập tồn đọng dưới sự giám sát trực tiếp của Trợ giảng (`TA`) trước khi được phép quay lại lớp học ở buổi kế tiếp.
"""
    },
    {
        "filename": "16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "title": "Hướng dẫn Sử dụng Hệ thống LMS: Lộ trình AI Cá nhân hóa và Flashcard FSRS",
        "content": """# HƯỚNG DẪN SỬ DỤNG HỆ THỐNG LMS: LỘ TRÌNH AI CÁ NHÂN HÓA VÀ FLASHCARD FSRS
**HỆ THỐNG ANH NGỮ QUỐC TẾ TUNGTUNG (TUNGTUNG ENGLISH ACADEMY)**
*Mã tài liệu: HD-LMS-1626 | Danh mục: Nội quy lớp học & Chuyên cần*

## 1. Tính năng Lộ trình Học Cá nhân hóa bằng AI (`RoadmapPage`)
1. Hệ thống TungTung tích hợp dịch vụ trí tuệ nhân tạo `tungtung-recommendation` kết hợp mô hình học máy **XGBoost Regressor** (dự đoán điểm Band Score hiện tại `predicted_band`), thuật toán phân cụm **K-Means** (phát hiện dạng câu hỏi yếu nhất) và **Google Gemini Flash**.
2. **Lịch cập nhật tự động:** Vào lúc **06:00 sáng mỗi ngày**, hệ thống Cron Job tự động phân tích kết quả 3 bài thi gần nhất của từng kỹ năng, tỷ lệ chuyên cần (`attendance_rate`) và mục tiêu đầu ra (`target_band`) để sinh danh sách **"Nhiệm vụ học tập hôm nay"** (lưu đệm trên Redis Cache với TTL 24 giờ).
3. Học viên truy cập mục **Lộ trình học tập** trên Dashboard để xem khoảng cách điểm cần cải thiện ($\Delta = \text{target\_band} - \text{predicted\_band}$), ước tính số tuần cần thiết và đánh dấu hoàn thành từng nhiệm vụ hàng ngày.

## 2. Hệ thống Học Từ vựng Thông minh Flashcard FSRS (Free Spaced Repetition Scheduler)
1. Thay vì học vẹt (*rote learning*), cổng Học viên TungTung tích hợp thuật toán lặp lại ngắt quãng hiện đại **FSRS (Free Spaced Repetition Scheduler)** giúp tối ưu hóa trí nhớ dài hạn dựa trên 2 biến số: **Độ ổn định trí nhớ (`Stability - S`)** và **Độ khó của thẻ từ (`Difficulty - D`)**.
2. **Cách thức ôn tập hàng ngày:**
   - Khi lật thẻ Flashcard xem nghĩa, phiên âm IPA và câu ví dụ ngữ cảnh IELTS, học viên tự đánh giá mức độ nhớ theo **04 nút phản hồi**:
     - **Again (Quên hoàn toàn - Rating 1):** Thẻ được đưa về trạng thái học lại ngay trong phiên.
     - **Hard (Nhớ mang máng, mất nhiều thời gian - Rating 2):** Khoảng cách ôn tập tăng nhẹ, độ khó $D$ tăng.
     - **Good (Nhớ đúng chuẩn - Rating 3):** Khoảng cách ôn tập mở rộng tối ưu theo đường cong quên lãng.
     - **Easy (Nhớ ngay lập tức, cực kỳ dễ - Rating 4):** Khoảng cách ôn tập kéo dài vượt bậc, độ ổn định $S$ tăng mạnh.
3. Học viên được phép học các bộ thẻ chuẩn của Trung tâm (Academic Word List, Collocations 7.0+) và **tự tạo bộ thẻ Flashcard cá nhân** để lưu lại các từ mới gặp phải khi giải đề Reading/Listening.
"""
    },

    # ==================== DANH MỤC 5: CẨM NANG CHIẾN THUẬT IELTS (6 TÀI LIỆU) ====================
    {
        "filename": "17_chien_thuat_ielts_reading_skimming_scanning.md",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "title": "Cẩm nang Chiến thuật IELTS Reading: Kỹ thuật Skimming, Scanning và Xử lý T/F/NG",
        "content": """# CẨM NANG CHIẾN THUẬT IELTS READING: KỸ THUẬT SKIMMING, SCANNING VÀ XỬ LÝ T/F/NG
**TÀI LIỆU HỌC THUẬT ĐỘC QUYỀN - TUNGTUNG ENGLISH ACADEMY**
*Mã tài liệu: HB-RD-1726 | Danh mục: Cẩm nang chiến thuật IELTS*

## 1. Cấu trúc Bài thi và Nguyên tắc Phân bổ 60 Phút
- Bài thi IELTS Academic Reading gồm **03 bài đọc (Passages)** với tổng độ dài khoảng **2,500 – 2,750 từ** và **40 câu hỏi** phải hoàn thành trong đúng **60 phút** (không có thêm thời gian chuyển đáp án sang Answer Sheet như kỹ năng Listening).
- **Quy tắc phân bổ thời gian vàng (15 – 20 – 25):**
  - **Passage 1 (Dễ nhất):** Tối đa **15 phút** (mục tiêu đúng 12–13/13 câu).
  - **Passage 2 (Trung bình):** Khoảng **20 phút** (mục tiêu đúng 10–12/13 câu).
  - **Passage 3 (Khó nhất, nhiều từ học thuật trừu tượng):** Khoảng **25 phút**.

## 2. Kỹ thuật Skimming (Đọc lướt lấy ý chính)
- **Mục đích:** Nắm bắt chủ đề tổng quát, bố cục đoạn văn và thái độ của tác giả trong thời gian ngắn nhất (khoảng 2–3 phút/bài đọc).
- **Cách thực hiện chuẩn:**
  1. Đọc kỹ Tiêu đề chính (*Title*), Tiêu đề phụ (*Subheading*).
  2. Đọc câu đầu tiên (*Topic Sentence*) và câu cuối cùng (*Concluding Sentence*) của mỗi đoạn văn.
  3. Chú ý các từ nối chuyển hướng lập luận (*Signposting words*) như *However, Nevertheless, In contrast, Crucially, Consequently*.
- **Ứng dụng:** Là kỹ năng chủ đạo để giải quyết dạng bài **Matching Headings (Nối tiêu đề đoạn văn)**.

## 3. Kỹ thuật Scanning (Đọc quét tìm thông tin chi tiết)
- **Mục đích:** Định vị chính xác câu văn chứa thông tin trả lời trong vòng dưới **5 giây/từ khóa** mà không cần đọc hiểu toàn bộ bài.
- **Cách chọn Từ khóa Độc nhất (Unique Keywords) để Scan:**
  - Ưu tiên số 1: Con số, năm tháng, tỷ lệ phần trăm (*1998, 75%, 2.5 billion*).
  - Ưu tiên số 2: Tên riêng viết hoa (*Dr. Watson, UNESCO, Antarctica*).
  - Ưu tiên số 3: Thuật ngữ khoa học chuyên ngành không thể paraphrase (*photosynthesis, cardiovascular*).
- **Ứng dụng:** Kết hợp Scanning và đọc kỹ ngữ cảnh (*Close Reading* 1 câu trước + 1 câu sau) để giải dạng **True / False / Not Given**:
  - Chọn **TRUE:** Khi câu hỏi diễn đạt lại (*paraphrase*) hoàn toàn trùng khớp ý với bài đọc.
  - Chọn **FALSE:** Khi thông tin trong câu hỏi **mâu thuẫn hoặc trái ngược trực tiếp** với bài đọc.
  - Chọn **NOT GIVEN:** Khi bài đọc **không đề cập** hoặc không có đủ cơ sở dữ liệu để khẳng định đúng hay sai (tuyệt đối không tự suy diễn bằng kiến thức bên ngoài).
"""
    },
    {
        "filename": "18_chien_thuat_ielts_listening_common_traps.md",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "title": "Cẩm nang Chiến thuật IELTS Listening: 5 Bẫy Kinh điển và Phương pháp Phòng tránh",
        "content": """# CẨM NANG CHIẾN THUẬT IELTS LISTENING: 5 BẪY KINH ĐIỂN VÀ PHƯƠNG PHÁP PHÒNG TRÁNH
**TÀI LIỆU HỌC THUẬT ĐỘC QUYỀN - TUNGTUNG ENGLISH ACADEMY**
*Mã tài liệu: HB-LS-1826 | Danh mục: Cẩm nang chiến thuật IELTS*

## 1. Cấu trúc Bài thi IELTS Listening
Bài thi gồm **04 Sections (40 câu hỏi)**, nghe **01 lần duy nhất** trong khoảng 30 phút (thi trên giấy có thêm 10 phút chuyển đáp án, thi trên máy tính có 2 phút kiểm tra lại):
- **Section 1:** Hội thoại giao tiếp hàng ngày giữa 2 người (đặt phòng, đăng ký khóa học).
- **Section 2:** Độc thoại giới thiệu thông tin chung (hướng dẫn tham quan bảo tàng, sơ đồ công viên).
- **Section 3:** Thảo luận học thuật giữa 2–3 sinh viên/giáo sư về bài tập nghiên cứu.
- **Section 4:** Bài giảng học thuật độc thoại (*Academic Lecture*) về một chuyên đề khoa học, không có khoảng nghỉ giữa bài.

## 2. Năm (05) Loại Bẫy Kinh điển trong IELTS Listening
1. **Bẫy 1 – Tự sửa lỗi thông tin (`Self-Correction Trap`):**
   - Người nói đưa ra một thông tin (giờ giấc, giá tiền, số điện thoại) nhưng ngay sau đó phủ định và sửa lại bằng các cụm từ: *Oh wait, Actually, Sorry I meant..., On second thought, No hold on*.
   - **Cách tránh:** Không chốt đáp án ngay khi nghe con số đầu tiên; luôn nghe tiếp 1–2 câu sau tín hiệu từ nối sửa lỗi.
2. **Bẫy 2 – Từ đồng nghĩa và Diễn đạt tương đương (`Synonyms & Paraphrasing Trap`):**
   - Đề bài viết một từ nhưng băng nghe dùng từ đồng nghĩa (ví dụ: đề viết *quiet area* nhưng audio nói *tranquil environment*; đề viết *dangerous* nhưng audio nói *hazardous*).
   - **Cách tránh:** Trong thời gian đọc đề, gạch chân từ khóa và dự đoán trước các từ đồng nghĩa/loại từ cần điền.
3. **Bẫy 3 – Nhắc đến tất cả các lựa chọn (`All Options Mentioned Trap`):**
   - Ở dạng bài *Multiple Choice*, người nói sẽ lần lượt nhắc tới cả 3 phương án A, B, C nhưng dùng từ chỉ quá khứ/bác bỏ (*At first, Initially, used to*) cho 2 phương án nhiễu, và dùng từ chốt quyết định (*In the end, Finally, settled on*) cho đáp án đúng.
4. **Bẫy 4 – Bẫy Đánh vần và Chữ cái kép (`Spelling & Double Letters Trap`):**
   - Nhầm lẫn các cặp nguyên âm/phụ âm phát âm gần giống: **A (`/eɪ/`) – E (`/iː/`) – I (`/aɪ/`)**, **G (`/dʒiː/`) – J (`/dʒeɪ/`)**, hoặc bỏ sót chữ cái gấp đôi khi người nói đọc *double L*, *double O*.
5. **Bẫy 5 – Bẫy Số đếm `-teen` và `-ty` (`Numbers Trap`):**
   - Nhầm lẫn giữa *15 (fifteen - nhấn âm hai kéo dài)* và *50 (fifty - nhấn âm đầu ngắn)*, hoặc giới hạn số từ được phép điền (*NO MORE THAN TWO WORDS AND/OR A NUMBER*).
"""
    },
    {
        "filename": "19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "title": "Cẩm nang Chiến thuật IELTS Speaking: Phương pháp PPF (Part 2) và Công thức A.R.E.A (Part 3)",
        "content": """# CẨM NANG CHIẾN THUẬT IELTS SPEAKING: PHƯƠNG PHÁP PPF (PART 2) VÀ CÔNG THỨC A.R.E.A (PART 3)
**TÀI LIỆU HỌC THUẬT ĐỘC QUYỀN - TUNGTUNG ENGLISH ACADEMY**
*Mã tài liệu: HB-SP-1926 | Danh mục: Cẩm nang chiến thuật IELTS*

## 1. Bốn (04) Tiêu chí Chấm điểm IELTS Speaking (Mỗi tiêu chí chiếm 25%)
1. **Fluency and Coherence (FC - Độ trôi chảy và mạch lạc):** Tốc độ nói tự nhiên, phát triển ý đầy đủ, dùng từ nối (*Discourse markers*) hợp lý, không ngập ngừng quá lâu.
2. **Lexical Resource (LR - Vốn từ vựng):** Sử dụng từ vựng đa dạng, *Collocations*, *Idioms* tự nhiên và khả năng *Paraphrase* khi quên từ.
3. **Grammatical Range and Accuracy (GRA - Ngữ pháp):** Kết hợp linh hoạt câu đơn và câu phức, hạn chế lỗi chia thì và lỗi sự hòa hợp chủ ngữ - động từ.
4. **Pronunciation (P - Phát âm):** Phát âm chuẩn âm đơn IPA, trọng âm từ, nhịp điệu và ngữ điệu lên xuống tự nhiên.

## 2. Phương pháp PPF (Past – Present – Future) Làm chủ Speaking Part 2
Trong **Speaking Part 2 (Long Turn)**, thí sinh có **01 phút chuẩn bị** và **02 phút nói độc thoại** theo thẻ Cue Card. Để không bị hết ý sau 1 phút đầu, hãy chia tờ nháp thành 3 cột theo trục thời gian **PPF**:
- **Mở bài (10–15 giây):** Giới thiệu đối tượng trong Cue Card bằng câu paraphrase tự nhiên (*"I'd like to talk about a person who has had a profound impact on my life..."*).
- **Mốc Quá khứ – PAST (40 giây):** Kể lại bối cảnh bắt đầu, lần đầu gặp gỡ hoặc ấn tượng ban đầu (*"If my memory serves me right, it all started when..."*, dùng thì Quá khứ đơn, Quá khứ tiếp diễn, *Used to + V*).
- **Mốc Hiện tại – PRESENT (40 giây):** Mô tả chi tiết đặc điểm, vai trò hoặc tác động của sự vật/con người đó ở thời điểm hiện tại (*"Currently, what I appreciate most is..."*, dùng thì Hiện tại đơn, Hiện tại hoàn thành).
- **Mốc Tương lai – FUTURE (25–30 giây):** Nêu dự định, mong muốn hoặc bài học rút ra trong tương lai (*"Looking ahead to the foreseeable future, I aspire to..."*, dùng câu điều kiện loại 1/loại 2).

## 3. Công thức A.R.E.A Chinh phục Speaking Part 3 (Discussion)
Ở **Speaking Part 3**, giám khảo hỏi các câu hỏi mang tính xã hội, trừu tượng (không hỏi về cá nhân thí sinh). Tuyệt đối không trả lời cụt lủn 1 câu; hãy triển khai theo 4 bước **A.R.E.A** (dài 4–6 câu):
- **A – Answer:** Trả lời trực tiếp quan điểm vào trọng tâm câu hỏi (*"From my perspective, there are several driving factors behind..."*).
- **R – Reason:** Giải thích nguyên nhân tại sao lại như vậy (*"The primary reason is that..."*).
- **E – Example:** Đưa ra một ví dụ thực tế mang tính xã hội hoặc xu hướng chung (*"Take Vietnam as a prime example, where..."*).
- **A – Alternative / Opposite:** Mở rộng góc nhìn phản biện hoặc giả định chiều ngược lại (*"Conversely, without such policies, society would face..."*).
"""
    },
    {
        "filename": "20_chien_thuat_ielts_writing_task1_task2_rubric.md",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "title": "Cẩm nang Chiến thuật IELTS Writing Task 1 & Task 2 và Tiêu chí Chấm điểm Chuẩn Cambridge",
        "content": """# CẨM NANG CHIẾN THUẬT IELTS WRITING TASK 1 & TASK 2 VÀ TIÊU CHÍ CHẤM ĐIỂM CHUẨN CAMBRIDGE
**TÀI LIỆU HỌC THUẬT ĐỘC QUYỀN - TUNGTUNG ENGLISH ACADEMY**
*Mã tài liệu: HB-WR-2026 | Danh mục: Cẩm nang chiến thuật IELTS*

## 1. Cấu trúc Thời gian và Trọng số Điểm IELTS Writing (60 Phút)
- **Writing Task 1 (Chiếm 1/3 tổng điểm Writing):** Viết báo cáo mô tả biểu đồ (Line graph, Bar chart, Pie chart, Table, Map, Process) với độ dài tối thiểu **150 từ** trong thời gian khuyến nghị **20 phút**.
- **Writing Task 2 (Chiếm 2/3 tổng điểm Writing):** Viết bài luận nghị luận học thuật (*Academic Essay*) với độ dài tối thiểu **250 từ** trong thời gian khuyến nghị **40 phút**.

## 2. Bốn (04) Tiêu chí Chấm điểm IELTS Writing (Mỗi tiêu chí 25%)
1. **Task Achievement (TA - cho Task 1) / Task Response (TR - cho Task 2):**
   - Ở Task 1: Phải có đoạn **Overview (Tổng quan)** nêu bật xu hướng chính và cực trị (cao nhất/thấp nhất) mà không đưa số liệu cụ thể vào Overview; phần Body phải có số liệu dẫn chứng và so sánh đối chiếu. (Nếu thiếu Overview, điểm TA không thể vượt quá 5.0).
   - Ở Task 2: Trả lời trọn vẹn mọi vế của đề bài, giữ lập trường (*Position*) nhất quán xuyên suốt bài viết, luận điểm được phát triển sâu.
2. **Coherence and Cohesion (CC - Mạch lạc và Liên kết):** Chia đoạn hợp lý (4 đoạn chuẩn), mỗi đoạn thân bài có một câu chủ đề (*Topic Sentence*) rõ ràng, sử dụng từ nối và đại từ quy chiếu (*this, these, such*) mượt mà.
3. **Lexical Resource (LR - Từ vựng học thuật):** Sử dụng chính xác các *Academic Collocations*, tránh lặp từ và tuyệt đối không dùng từ ngữ văn nói (*slang, contractions* như *don't, can't, gonna, stuff*).
4. **Grammatical Range and Accuracy (GRA - Ngữ pháp):** Kết hợp đa dạng các cấu trúc câu phức, câu ghép, câu điều kiện, đảo ngữ, mệnh đề quan hệ với tỷ lệ câu không mắc lỗi ngữ pháp cao.

## 3. Cấu trúc 4 Đoạn Chuẩn cho Bài luận Writing Task 2 (250–290 từ)
- **Đoạn 1 – Introduction (2 câu, ~40 từ):** Câu 1 Paraphrase lại đề bài; Câu 2 Thesis Statement (nêu rõ quan điểm của người viết và định hướng 2 đoạn thân bài).
- **Đoạn 2 – Body Paragraph 1 (5 câu, ~100 từ):** Topic Sentence -> Explanation (Giải thích) -> Example (Ví dụ cụ thể) -> Result/Link back.
- **Đoạn 3 – Body Paragraph 2 (5 câu, ~100 từ):** Triển khai luận điểm thứ hai hoặc chiều quan điểm đối lập theo cấu trúc PEEL (Point – Explain – Example – Link).
- **Đoạn 4 – Conclusion (1–2 câu, ~35 từ):** Khẳng định lại quan điểm (bằng từ vựng khác với Introduction) và tóm tắt 2 ý chính. Tuyệt đối không đưa thêm luận điểm mới vào Conclusion.
"""
    },
    {
        "filename": "21_cam_nang_collocations_academic_vocabulary_ielts.md",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "title": "Bộ Sưu tập Academic Collocations Band 7.0+ Theo 4 Chủ đề Trọng tâm IELTS",
        "content": """# BỘ SƯU TẬP ACADEMIC COLLOCATIONS BAND 7.0+ THEO 4 CHỦ ĐỀ TRỌNG TÂM IELTS
**TÀI LIỆU HỌC THUẬT ĐỘC QUYỀN - TUNGTUNG ENGLISH ACADEMY**
*Mã tài liệu: HB-VOC-2126 | Danh mục: Cẩm nang chiến thuật IELTS*

## 1. Tại sao Collocations Quyết định Band 7.0+ Tiêu chí Lexical Resource?
Giám khảo IELTS đánh giá cao khả năng kết hợp từ tự nhiên (*Natural Collocations*) thay vì dịch từng từ từ tiếng Việt sang tiếng Anh (*word-by-word translation*). Ví dụ: thay vì viết *"make a limit for pollution"*, hãy viết **"impose a limit on pollution"** hoặc **"curb pollution"**.

## 2. Chủ đề 1: Environment & Climate Change (Môi trường & Biến đổi Khí hậu)
1. **Minimize/Offset one's carbon footprint:** Giảm thiểu/bù đắp lượng khí thải carbon cá nhân.
   - *Ví dụ:* Individuals can minimize their carbon footprint by opting for public transit.
2. **Impose a green tax on:** Đánh thuế bảo vệ môi trường lên các doanh nghiệp gây ô nhiễm.
   - *Ví dụ:* Governments should impose green taxes on fossil fuel corporations.
3. **Irreversible damage:** Thiệt hại nghiêm trọng không thể đảo ngược hoặc phục hồi.
   - *Ví dụ:* Deforestation is inflicting irreversible damage on rainforest ecosystems.
4. **Eco-friendly alternatives:** Các giải pháp thay thế thân thiện với môi trường.

## 3. Chủ đề 2: Education & Learning (Giáo dục & Học tập)
1. **Rote learning:** Việc học vẹt, học thuộc lòng máy móc không hiểu bản chất.
   - *Ví dụ:* Rote learning may help students pass exams, but it fails to foster critical thinking.
2. **Core curriculum:** Khung chương trình học chính khóa bắt buộc.
3. **Tertiary education:** Giáo dục đại học và sau đại học (bậc cao).
4. **Foster critical thinking:** Nuôi dưỡng, phát triển tư duy phản biện độc lập.

## 4. Chủ đề 3: Technology & Digital Era (Công nghệ & Kỷ nguyên số)
1. **Technological breakthroughs:** Những bước đột phá mang tính công nghệ.
2. **Dominate the virtual world:** Đắm chìm/thống trị thế giới ảo (mạng xã hội, game online).
3. **Bridge the digital divide:** Thu hẹp khoảng cách số (giữa thành thị và nông thôn, giàu và nghèo).
4. **Tech-savvy (adj):** Nhạy bén, thànhạo công nghệ hiện đại.

## 5. Chủ đề 4: Government & Society (Chính phủ & Xã hội)
1. **Allocate financial resources to:** Phân bổ nguồn lực tài chính/ngân sách nhà nước cho lĩnh vực nào.
2. **Alleviate poverty:** Xóa đói giảm nghèo, giảm bớt gánh nặng nghèo đói.
3. **Social cohesion:** Sự gắn kết bền vững trong cộng đồng xã hội.
4. **Public subsidies:** Trợ cấp công cộng từ ngân sách chính phủ (ví dụ: trợ giá phương tiện xanh).
"""
    },
    {
        "filename": "22_cam_nang_ngu_phap_dao_ngu_va_cau_truc_nang_cao.md",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "title": "Cẩm nang Ngữ pháp Nâng cao Band 7.0+: Đảo ngữ Câu điều kiện và Cấu trúc Học thuật",
        "content": """# CẨM NANG NGỮ PHÁP NÂNG CAO BAND 7.0+: ĐẢO NGỮ CÂU ĐIỀU KIỆN VÀ CẤU TRÚC HỌC THUẬT
**TÀI LIỆU HỌC THUẬT ĐỘC QUYỀN - TUNGTUNG ENGLISH ACADEMY**
*Mã tài liệu: HB-GRM-2226 | Danh mục: Cẩm nang chiến thuật IELTS*

## 1. Mục đích Sử dụng Đảo ngữ trong IELTS Writing & Speaking
Sử dụng cấu trúc đảo ngữ câu điều kiện (*Inversion in Conditionals*) giúp câu văn trang trọng (*formal*), nhấn mạnh giả thuyết và nâng điểm tiêu chí **Grammatical Range and Accuracy (GRA)** lên band 7.0+. Nguyên tắc chung là **lược bỏ liên từ "If"** và **đảo trợ động từ (`Should / Were / Had`) lên đứng trước chủ ngữ**.

## 2. Công thức Đảo ngữ 3 Loại Câu điều kiện
1. **Đảo ngữ Câu điều kiện Loại 1 (Có thể xảy ra ở hiện tại/tương lai):**
   - Cấu trúc gốc: `If + S + V(s/es), S + will/can/should + V-bare`
   - **Công thức đảo ngữ:** `Should + S + V-bare, S + will/can/should + V-bare`
   - *Lưu ý:* Động từ sau chủ ngữ luôn ở dạng **nguyên thể không chia (`V-bare`)** dù chủ ngữ là ngôi thứ ba số ít.
   - *Ví dụ:* *Should she call* (không dùng *calls*), please tell her I am in a meeting.
2. **Đảo ngữ Câu điều kiện Loại 2 (Không có thật ở hiện tại):**
   - **Trường hợp động từ to-be:** `Were + S + adj/noun, S + would/could + V-bare` (Ví dụ: *Were I rich, I would travel around the world*).
   - **Trường hợp động từ thường:** `Were + S + to + V-bare, S + would/could + V-bare` (Ví dụ: *Were the government to invest more in public transit, traffic congestion would decrease*).
3. **Đảo ngữ Câu điều kiện Loại 3 (Không có thật trong quá khứ):**
   - Cấu trúc gốc: `If + S + had + V3/ed, S + would/could + have + V3/ed`
   - **Công thức đảo ngữ:** `Had + S + V3/ed, S + would/could + have + V3/ed`
   - *Ví dụ:* *Had the authorities taken action earlier, the economic damage would have been avoided.*

## 3. Quy tắc Bắt buộc đối với Thể Phủ định trong Đảo ngữ
- **Tuyệt đối không** dùng dạng viết tắt phủ định (*Shouldn't, Weren't, Hadn't*) đứng đầu câu.
- **Quy tắc chuẩn:** Từ phủ định **"not" bắt buộc phải đứng ngay sau chủ ngữ**.
  - Sai: *Hadn't I helped you, you would have failed.*
  - Đúng: **Had I not helped** you, you would have failed.
  - Cấu trúc đặc biệt *"Nếu không nhờ có..."*: **Were it not for + Noun** (hiện tại) và **Had it not been for + Noun** (quá khứ).
"""
    }
]

# Write all 22 documents to knowledge_base/ and test_documents/
for doc in DOCUMENTS:
    kb_path = os.path.join(KB_DIR, doc["filename"])
    with open(kb_path, "w", encoding="utf-8") as f:
        f.write(doc["content"].strip() + "\n")
    # Also write with category prefix to test_documents for legacy scripts compatibility
    prefix = "business_" if doc["category"] == "business" else "learning_"
    legacy_name = prefix + doc["filename"]
    legacy_path = os.path.join(TEST_DOCS_DIR, legacy_name)
    with open(legacy_path, "w", encoding="utf-8") as f:
        f.write(doc["content"].strip() + "\n")

print(f"Created {len(DOCUMENTS)} standardized knowledge base documents in {KB_DIR}")

BENCHMARK_80 = [
    # ==================== NHÓM 1: QUY CHẾ ĐÀO TẠO & THI CỬ (16 CÂU: 8 FACT, 8 MULTI-HOP) ====================
    {
        "id": "GT-001",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Kết quả bài kiểm tra xếp lớp đầu vào (Placement Test) tại TungTung Academy có hiệu lực trong bao nhiêu ngày?",
        "ground_truth": "Kết quả bài kiểm tra xếp lớp đầu vào (Placement Test) có giá trị hiệu lực trong vòng 30 ngày kể từ ngày thi. Nếu quá 30 ngày mới nhập học, học viên phải làm bài kiểm tra lại.",
        "contexts": [
            "Kết quả Placement Test có giá trị hiệu lực trong vòng 30 ngày kể từ ngày thi. Nếu quá 30 ngày học viên mới nhập học, học viên phải thực hiện bài kiểm tra lại để đảm bảo xếp đúng lớp phù hợp trình độ."
        ],
        "source_docs": ["01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md"]
    },
    {
        "id": "GT-002",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Kỳ thi Giữa kỳ (Mid-term Test) và Cuối kỳ (Final Test) của khóa học tiêu chuẩn 24 buổi được tổ chức vào buổi học thứ mấy?",
        "ground_truth": "Trong khóa học tiêu chuẩn 24 buổi, kỳ thi Giữa kỳ (Mid-term Test) được tổ chức vào buổi học thứ 12 và kỳ thi Cuối kỳ (Final Test) được tổ chức vào buổi học thứ 24.",
        "contexts": [
            "Trong mỗi khóa học tiêu chuẩn (24 buổi), học viên bắt buộc phải tham gia đầy đủ 02 kỳ thi lớn: Kỳ thi Giữa kỳ (Mid-term Test): Tổ chức vào buổi học thứ 12 của khóa học. Kỳ thi Cuối kỳ (Final Test): Tổ chức vào buổi học thứ 24 của khóa học."
        ],
        "source_docs": ["01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md"]
    },
    {
        "id": "GT-003",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Học viên tự ý vắng thi định kỳ không phép hoặc thi rớt phải đóng lệ phí thi lại là bao nhiêu tiền?",
        "ground_truth": "Học viên tự ý vắng thi không phép hoặc có điểm thi thấp hơn mức yêu cầu tối thiểu phải đóng lệ phí thi lại là 150,000 VNĐ/lần.",
        "contexts": [
            "Lệ phí thi lại / thi bù do vắng không phép: Học viên tự ý vắng thi không phép hoặc có điểm thi thấp hơn mức yêu cầu tối thiểu của khóa học bắt buộc phải đăng ký thi lại. Lệ phí thi lại là 150,000 VNĐ/lần để trang trải chi phí đề thi, phòng máy và giáo viên khảo thí chấm bài."
        ],
        "source_docs": ["01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md"]
    },
    {
        "id": "GT-004",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Sau khi hoàn thành khóa học, mất bao lâu để hệ thống khởi tạo Chứng chỉ tốt nghiệp PDF A4 cho học viên?",
        "ground_truth": "Chứng chỉ hoàn thành khóa học định dạng PDF khổ A4 được hệ thống tự động khởi tạo trong vòng 03 ngày làm việc sau khi Giáo viên chính nhập điểm Final Test và Quản lý trung tâm (CENTER_ADMIN) phê duyệt.",
        "contexts": [
            "Chứng chỉ hoàn thành khóa học được hệ thống tự động khởi tạo trong vòng 03 ngày làm việc sau khi Giáo viên chính hoàn tất nhập bảng điểm Final Test và Quản lý trung tâm (CENTER_ADMIN) phê duyệt danh sách tốt nghiệp."
        ],
        "source_docs": ["01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md"]
    },
    {
        "id": "GT-005",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Quỹ thưởng KPI tối đa mỗi kỳ dành cho Giáo viên chính (TEACHER) là bao nhiêu tiền?",
        "ground_truth": "Quỹ thưởng KPI tối đa của Giáo viên chính (TEACHER) là 15,000,000 VNĐ/kỳ theo hình thức FIXED_PER_PERIOD, được tính bằng 15,000,000 VNĐ nhân với tổng điểm KPI (Total_Score).",
        "contexts": [
            "Quỹ thưởng KPI tối đa: Giáo viên (TEACHER): Bonus = 15,000,000 VNĐ x Total_Score (Hình thức FIXED_PER_PERIOD)."
        ],
        "source_docs": ["03_quy_che_nhan_su_kpi_va_luong_thuong.md"]
    },
    {
        "id": "GT-006",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Thời hạn để Giáo viên hoặc Trợ giảng nộp khiếu nại (Dispute) sau khi bảng điểm KPI được phê duyệt là bao lâu?",
        "ground_truth": "Nhân sự chỉ được gửi khiếu nại KPI trong vòng 48 giờ kể từ thời điểm Quản lý trung tâm (CENTER_ADMIN) bấm phê duyệt (trạng thái APPROVED).",
        "contexts": [
            "Quy trình Khiếu nại KPI (Dispute): Nhân sự chỉ được gửi khiếu nại khi bản ghi KPI ở trạng thái APPROVED và trong vòng 48 giờ kể từ thời điểm duyệt (approved_at). Mỗi bản ghi chỉ có tối đa 01 khiếu nại PENDING tại một thời điểm."
        ],
        "source_docs": ["03_quy_che_nhan_su_kpi_va_luong_thuong.md"]
    },
    {
        "id": "GT-007",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Sĩ số tối đa của một lớp học tiêu chuẩn và lớp IELTS Master VIP tại TungTung Academy là bao nhiêu học viên?",
        "ground_truth": "Mỗi lớp học tiêu chuẩn có sĩ số tối đa là 15 học viên/lớp, còn lớp IELTS Intensive/Master VIP được giới hạn tối đa 08 học viên/lớp.",
        "contexts": [
            "Sĩ số lớp học tiêu chuẩn: Mỗi lớp học tại TungTung Academy được giới hạn sĩ số tối đa là 15 học viên/lớp (đối với lớp tiêu chuẩn) và tối đa 08 học viên/lớp (đối với lớp IELTS Intensive/Master VIP) nhằm đảm bảo thời lượng tương tác trực tiếp với giáo viên."
        ],
        "source_docs": ["04_quy_dinh_xep_lich_hoc_va_day_thay.md"]
    },
    {
        "id": "GT-008",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "fact_retrieval",
        "question": "Giáo viên muốn xin nghỉ phép có kế hoạch và đăng ký người dạy thay thì phải tạo yêu cầu trên hệ thống trước ít nhất bao nhiêu giờ?",
        "ground_truth": "Giáo viên hoặc Trợ giảng phải tạo yêu cầu xin nghỉ dạy và đề xuất dạy thay trên hệ thống trước tối thiểu 48 giờ so với giờ bắt đầu ca học để CENTER_ADMIN phê duyệt.",
        "contexts": [
            "Thời hạn báo nghỉ có phép: Giáo viên hoặc Trợ giảng có việc bận đột xuất phải tạo yêu cầu xin nghỉ dạy và đề xuất dạy thay trên hệ thống trước tối thiểu 48 giờ so với giờ bắt đầu ca học để CENTER_ADMIN phê duyệt và điều phối giáo viên dạy thế."
        ],
        "source_docs": ["04_quy_dinh_xep_lich_hoc_va_day_thay.md"]
    },
    {
        "id": "GT-009",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Học viên cần đáp ứng đầy đủ những điều kiện nào về chuyên cần, bài tập về nhà, điểm kiểm tra định kỳ và thời gian thi thật để được hưởng chính sách Cam kết đầu ra học lại miễn phí?",
        "ground_truth": "Học viên phải đồng thời đáp ứng 4 tiêu chí bắt buộc: (1) Chuyên cần tối thiểu 85% (không vắng quá 3 buổi/khóa 24 buổi và không trễ quá 15 phút); (2) Hoàn thành đúng hạn tối thiểu 80% bài tập LMS với điểm trung bình từ 5.0 trở lên; (3) Tham dự đủ kỳ thi Mid-term (buổi 12) và Final (buổi 24) đạt điểm trung bình tối thiểu 5.5 (hoặc 70% yêu cầu); (4) Thi IELTS chính thức tại IDP hoặc British Council trong vòng 30 ngày sau khi kết thúc khóa học và gửi kết quả về trung tâm trong 07 ngày.",
        "contexts": [
            "Để được kích hoạt quyền lợi học lại miễn phí, học viên phải chứng minh việc đáp ứng đầy đủ và đồng thời cả 04 tiêu chí sau: 1. Tiêu chí Chuyên cần: Tham gia học tập trực tiếp tại lớp đạt tỷ lệ tối thiểu 85% tổng số buổi của khóa học (tức là không vắng quá 03 buổi đối với khóa học 24 buổi). 2. Tiêu chí Bài tập về nhà (LMS Homework): Hoàn thành và nộp đúng hạn tối thiểu 80% tổng số lượng bài tập về nhà trên hệ thống LMS, với điểm số trung bình các bài tập đạt từ 5.0 trở lên. 3. Tiêu chí Điểm thi Định kỳ: Tham dự đầy đủ cả kỳ thi Giữa kỳ (Mid-term buổi 12) và Cuối kỳ (Final buổi 24), đạt điểm trung bình tối thiểu 5.5 hoặc tương đương 70% tổng điểm yêu cầu. 4. Tiêu chí Thời hạn Thi thật: Học viên phải đăng ký và tham gia kỳ thi IELTS chính thức tại IDP hoặc Hội đồng Anh (British Council) trong thời hạn tối đa 30 ngày kể từ ngày buổi học cuối cùng kết thúc."
        ],
        "source_docs": ["02_chinh_sach_cam_ket_dau_ra_assured_band.md"]
    },
    {
        "id": "GT-010",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Sự khác biệt trong cách tính lương cứng và thưởng KPI giữa Giáo viên cơ hữu Việt Nam và Giáo viên cơ hữu Bản ngữ (Native) tại TungTung là gì?",
        "ground_truth": "Cả hai đều nhận lương cứng theo hợp đồng cộng thưởng KPI và tiền dạy thế. Tuy nhiên, lương cứng của Giáo viên Bản ngữ (is_native = true) được nhân thêm với hệ số native_multiplier theo cấu hình trung tâm, trong khi khoản tiền thưởng KPI của cả hai đều tính theo công thức 15,000,000 VNĐ x Total_Score và tuyệt đối không nhân với hệ số native_multiplier.",
        "contexts": [
            "Giáo viên Full-time Việt Nam: Nhận lương cứng (base_salary) + Thưởng KPI + Tiền dạy thế (sub_pay) + Phụ cấp.",
            "Giáo viên Full-time Bản ngữ (is_native = true): Lương cứng được nhân với hệ số native_multiplier theo cấu hình trung tâm (Base_Salary_Native = Base_Salary_Standard x Native_Multiplier). Lưu ý: Thưởng KPI không nhân với native_multiplier."
        ],
        "source_docs": ["03_quy_che_nhan_su_kpi_va_luong_thuong.md"]
    },
    {
        "id": "GT-011",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Nếu một Giáo viên tự ý nghỉ dạy không báo trước khiến trung tâm không kịp xếp người dạy thay và lớp bị hủy buổi học thì cả giáo viên đó lẫn học viên trong lớp được xử lý thế nào?",
        "ground_truth": "Đối với giáo viên vi phạm: Bị phạt tiền tương đương 200% đơn giá buổi dạy đó, bị chấm 0 điểm ở tiêu chí KPI A4 trong kỳ và chịu kỷ luật hành chính Mức độ 3. Đối với học viên trong lớp: Hệ thống tự động hoàn trả 100% học phí của buổi học bị hủy đó vào Ví điện tử nội bộ (Internal Wallet) của từng học viên.",
        "contexts": [
            "Giáo viên tự ý nghỉ dạy không báo trước hoặc báo muộn dưới 4 giờ mà không có lý do bất khả kháng sẽ bị phạt 200% đơn giá buổi dạy đó và bị chấm 0 điểm tại tiêu chí KPI A4 trong kỳ.",
            "Nếu trung tâm không kịp bố trí giáo viên dạy thay khiến buổi học bị hủy, hệ thống sẽ hoàn trả 100% học phí của buổi học đó vào Ví điện tử của toàn bộ học viên trong lớp, đồng thời giáo viên vi phạm chịu kỷ luật hành chính Mức độ 3."
        ],
        "source_docs": ["04_quy_dinh_xep_lich_hoc_va_day_thay.md"]
    },
    {
        "id": "GT-012",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "So sánh mức thưởng từ quỹ học bổng TungTung Bright Stars giữa học viên đạt IELTS Overall 7.5, 8.0 và 9.0?",
        "ground_truth": "Học viên đạt IELTS 7.0–7.5 được thưởng nóng 1,500,000 VNĐ tiền mặt kèm Voucher giảm 10% học phí cho người thân; đạt IELTS 8.0–8.5 được thưởng 4,000,000 VNĐ tiền mặt, vinh danh Bảng vàng và tặng khóa kỹ năng mềm trị giá 3,000,000 VNĐ; đạt IELTS 9.0 được thưởng nóng 10,000,000 VNĐ tiền mặt và đặc cách tuyển thẳng làm Trợ giảng/Giáo viên tập sự.",
        "contexts": [
            "Đạt IELTS Overall 7.0 – 7.5: Thưởng nóng 1,500,000 VNĐ tiền mặt và tặng Voucher giảm 10% học phí khóa tiếp theo cho người thân. Đạt IELTS Overall 8.0 – 8.5: Thưởng nóng 4,000,000 VNĐ tiền mặt, ghi danh lên Bảng vàng danh dự toàn hệ thống và tặng 01 khóa học kỹ năng mềm trị giá 3,000,000 VNĐ. Đạt IELTS Overall 9.0: Thưởng nóng 10,000,000 VNĐ tiền mặt và đặc cách tuyển thẳng vị trí Trợ giảng/Giáo viên tập sự tại TungTung Academy."
        ],
        "source_docs": ["02_chinh_sach_cam_ket_dau_ra_assured_band.md"]
    },
    {
        "id": "GT-013",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Sự khác biệt giữa ngưỡng tối thiểu (Min) của Giáo viên và Trợ giảng ở tiêu chí KPI A1, B1 và C1 là gì?",
        "ground_truth": "Ở tiêu chí A1 (tỷ lệ học viên đạt điểm TB trở lên), ngưỡng Min của Giáo viên là 40% trong khi của Trợ giảng là 30%. Ở tiêu chí B1 (tỷ lệ lên lớp đúng giờ), ngưỡng Min của Giáo viên là 50% còn của Trợ giảng là 90%. Ở tiêu chí C1 (giữ chân/tương tác học viên), ngưỡng Min của Giáo viên là 70% còn của Trợ giảng là 60%.",
        "contexts": [
            "Nhóm A – Chất lượng giảng dạy / Hỗ trợ giảng dạy (Trọng số 0.40): Gồm tỷ lệ học viên đạt điểm TB trở lên (A1: trọng số tuyệt đối 0.120, ngưỡng Min 40% với GV và 30% với TA)... Nhóm B – Nề nếp & Kỷ luật sư phạm (Trọng số 0.30): Gồm tỷ lệ lên lớp đúng giờ (B1: 0.150, ngưỡng Min 50% với GV và 90% với TA)... Nhóm C – Sự hài lòng & Giữ chân học viên (Trọng số 0.20): Tỷ lệ học viên đăng ký khóa tiếp theo hoặc nộp bài đầy đủ (C1: 0.200, ngưỡng Min 70% với GV và 60% với TA)."
        ],
        "source_docs": ["03_quy_che_nhan_su_kpi_va_luong_thuong.md"]
    },
    {
        "id": "GT-014",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Một học viên bị ốm có giấy xác nhận của bệnh viện nên vắng mặt trong buổi thi Giữa kỳ (Mid-term) thì cần làm thủ tục gì và có mất phí thi lại 150,000 VNĐ không?",
        "ground_truth": "Học viên cần nộp đơn xin thi bù trên hệ thống LMS kèm giấy xác nhận bệnh viện trong vòng 48 giờ kể từ giờ thi chính thức. Vì đây là lý do ốm đau bất khả kháng hợp lệ ở lần đầu tiên nên học viên được miễn phí 100%, không phải đóng lệ phí 150,000 VNĐ.",
        "contexts": [
            "Quy định thi bù do lý do bất khả kháng: Học viên vắng thi vì lý do bất khả kháng (ốm đau có giấy viện, trùng lịch thi học kỳ tại trường chính quy) phải nộp đơn xin thi bù trên hệ thống LMS trong vòng 48 giờ kể từ giờ thi chính thức. Thi bù lần đầu tiên do ốm đau hợp lệ được miễn phí 100%.",
            "Lệ phí thi lại / thi bù do vắng không phép: Học viên tự ý vắng thi không phép hoặc có điểm thi thấp hơn mức yêu cầu tối thiểu của khóa học bắt buộc phải đăng ký thi lại. Lệ phí thi lại là 150,000 VNĐ/lần."
        ],
        "source_docs": ["01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md"]
    },
    {
        "id": "GT-015",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Một Giáo viên đạt kết quả thực tế ở tiêu chí B1 (lên lớp đúng giờ, ngưỡng Min 50%, Max 100%, trọng số tuyệt đối 0.150) là 75% thì điểm số KPI của tiêu chí B1 được tính bằng bao nhiêu?",
        "ground_truth": "Áp dụng công thức nội suy tuyến tính Score = Trọng số tuyệt đối x (Actual - Min) / (Max - Min) = 0.150 x (75% - 50%) / (100% - 50%) = 0.150 x 0.5 = 0.075 điểm.",
        "contexts": [
            "Nhóm B – Nề nếp & Kỷ luật sư phạm (Trọng số 0.30): Gồm tỷ lệ lên lớp đúng giờ (B1: 0.150, ngưỡng Min 50% với GV và 90% với TA).",
            "Nếu Min <= Actual < Max: Score = Trọng số tuyệt đối x (Actual - Min) / (Max - Min)."
        ],
        "source_docs": ["03_quy_che_nhan_su_kpi_va_luong_thuong.md"]
    },
    {
        "id": "GT-016",
        "category": "business",
        "topic_group": "academic_regulations",
        "query_type": "multi_hop",
        "question": "Điều kiện chuyên cần để được xét công nhận tốt nghiệp cấp chứng chỉ PDF A4 khác gì giữa lớp học thông thường và lớp áp dụng hợp đồng Cam kết đầu ra?",
        "ground_truth": "Đối với lớp học thông thường, học viên cần đạt tỷ lệ điểm danh chuyên cần tối thiểu 80% toàn khóa để xét tốt nghiệp. Đối với lớp áp dụng hợp đồng Cam kết đầu ra, tỷ lệ chuyên cần bắt buộc phải đạt tối thiểu 85% (không vắng quá 3/24 buổi).",
        "contexts": [
            "Tỷ lệ điểm danh chuyên cần toàn khóa đạt tối thiểu 80% (hoặc 85% đối với các lớp áp dụng hợp đồng Cam kết đầu ra).",
            "Tiêu chí Chuyên cần: Tham gia học tập trực tiếp tại lớp đạt tỷ lệ tối thiểu 85% tổng số buổi của khóa học (tức là không vắng quá 03 buổi đối với khóa học 24 buổi)."
        ],
        "source_docs": ["01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md", "02_chinh_sach_cam_ket_dau_ra_assured_band.md"]
    },

    # ==================== NHÓM 2: KHUNG HỌC PHÍ & CHÍNH SÁCH BẢO LƯU (16 CÂU: 8 FACT, 8 MULTI-HOP) ====================
    {
        "id": "GT-017",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Học phí tiêu chuẩn của khóa học IELTS Fighter (FGT-04, đầu ra 6.5+, 30 buổi) là bao nhiêu tiền?",
        "ground_truth": "Học phí tiêu chuẩn của khóa học IELTS Fighter (mã FGT-04, đầu vào 5.5, đầu ra 6.5+, thời lượng 30 buổi / 60 giờ) là 9,800,000 VNĐ.",
        "contexts": [
            "| FGT-04 | IELTS Fighter (Chuyên sâu) | 5.5 | 6.5+ | 30 buổi (60 giờ) | 9,800,000 VNĐ |"
        ],
        "source_docs": ["05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md"]
    },
    {
        "id": "GT-018",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Học viên phải hoàn tất đóng đủ học phí trước ngày khai giảng dự kiến ít nhất bao nhiêu ngày làm việc?",
        "ground_truth": "Học phí phải được thanh toán đầy đủ ít nhất 05 ngày làm việc trước ngày khai giảng dự kiến của lớp học.",
        "contexts": [
            "Học phí phải được thanh toán đầy đủ ít nhất 05 ngày làm việc trước ngày khai giảng dự kiến của lớp học."
        ],
        "source_docs": ["05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md"]
    },
    {
        "id": "GT-019",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Thời hạn bảo lưu học phí tối đa tại TungTung Academy là bao lâu và mỗi hợp đồng được bảo lưu mấy lần?",
        "ground_truth": "Thời hạn bảo lưu tối đa là 06 tháng kể từ ngày nộp đơn hợp lệ và mỗi hợp đồng đào tạo chỉ được giải quyết bảo lưu tối đa 01 lần (miễn phí lần đầu; nếu xin gia hạn thêm tối đa 02 tháng thì chịu phí 500,000 VNĐ).",
        "contexts": [
            "Thời hạn bảo lưu tối đa là 06 tháng kể từ ngày nộp đơn hợp lệ. Mỗi hợp đồng đào tạo chỉ được bảo lưu tối đa 01 lần.",
            "Lệ phí bảo lưu lần đầu: Miễn phí (0 VNĐ). Gia hạn bảo lưu thêm (tối đa không quá 02 tháng): Lệ phí hành chính 500,000 VNĐ."
        ],
        "source_docs": ["06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md"]
    },
    {
        "id": "GT-020",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Lệ phí chuyển lớp cùng trình độ và lệ phí chuyển nhượng học phí cho người khác là bao nhiêu?",
        "ground_truth": "Lệ phí chuyển lớp cùng trình độ là 200,000 VNĐ/lần (trong 2 tuần hoặc 4 buổi đầu), còn lệ phí chuyển nhượng học phí cho người khác là 500,000 VNĐ/lần.",
        "contexts": [
            "Lệ phí chuyển lớp: 200,000 VNĐ/lần.",
            "Lệ phí chuyển nhượng hồ sơ: 500,000 VNĐ/lần. Người nhận chuyển nhượng bắt buộc phải làm bài Placement Test để xếp lớp."
        ],
        "source_docs": ["06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md"]
    },
    {
        "id": "GT-021",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Khi giới thiệu thành công một người bạn mới đăng ký khóa học 24 buổi, người giới thiệu và người được giới thiệu nhận được ưu đãi gì?",
        "ground_truth": "Người giới thiệu nhận ngay 500,000 VNĐ cộng vào Ví điện tử nội bộ (Internal Wallet), đồng thời học viên mới được giới thiệu cũng được giảm trực tiếp 500,000 VNĐ vào hóa đơn học phí khóa đầu tiên.",
        "contexts": [
            "Khi một học viên đang theo học tại TungTung Academy giới thiệu thành công một học viên mới đăng ký khóa học bất kỳ từ 24 buổi trở lên: Người giới thiệu: Nhận ngay 500,000 VNĐ cộng trực tiếp vào Ví điện tử nội bộ (Internal Wallet). Học viên mới được giới thiệu: Được giảm trực tiếp 500,000 VNĐ vào hóa đơn học phí khóa đầu tiên."
        ],
        "source_docs": ["07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md"]
    },
    {
        "id": "GT-022",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Yêu cầu rút tiền từ Ví điện tử nội bộ (Internal Wallet) về tài khoản ngân hàng cá nhân được xử lý trong bao nhiêu ngày làm việc?",
        "ground_truth": "Bộ phận Kế toán / Giáo vụ sẽ đối soát và chuyển khoản xử lý lệnh rút tiền từ Ví điện tử nội bộ trong vòng 02 ngày làm việc.",
        "contexts": [
            "Người dùng có thể gửi yêu cầu rút tiền về tài khoản ngân hàng cá nhân chính chủ. Bộ phận Kế toán / Giáo vụ (OFFICE_ADMIN / CENTER_ADMIN) sẽ đối soát và chuyển khoản trong vòng 02 ngày làm việc."
        ],
        "source_docs": ["07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md"]
    },
    {
        "id": "GT-023",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Khách vãng lai chưa đăng nhập (guest) và học viên trải nghiệm đã đăng ký (guest_student) được hỏi Chatbot tối đa bao nhiêu câu mỗi ngày?",
        "ground_truth": "Khách vãng lai chưa đăng nhập (guest) được hỏi tối đa 05 câu/ngày theo địa chỉ IP, còn học viên trải nghiệm đã đăng ký tài khoản (guest_student) được hỏi tối đa 10 câu/ngày.",
        "contexts": [
            "Đối với Khách vãng lai (guest - theo địa chỉ IP): Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa 05 câu hỏi/ngày (24 giờ).",
            "Đối với Học viên trải nghiệm (guest_student - theo User ID): Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa 10 câu hỏi/ngày (24 giờ)."
        ],
        "source_docs": ["08_chinh_sach_tai_khoan_guest_va_freemium.md"]
    },
    {
        "id": "GT-024",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "fact_retrieval",
        "question": "Chính sách trả góp 0% lãi suất qua thẻ tín dụng áp dụng cho hóa đơn từ bao nhiêu tiền và có những kỳ hạn nào?",
        "ground_truth": "Chính sách trả góp 0% lãi suất qua thẻ tín dụng của 25 ngân hàng đối tác áp dụng cho hóa đơn từ 6,000,000 VNĐ trở lên với các kỳ hạn linh hoạt 3, 6, 9 hoặc 12 tháng.",
        "contexts": [
            "Thanh toán tại quầy Giáo vụ & Trả góp 0%: Hỗ trợ tiền mặt, quẹt thẻ POS hoặc trả góp lãi suất 0% qua thẻ tín dụng của 25 ngân hàng đối tác với kỳ hạn linh hoạt 3, 6, 9 hoặc 12 tháng (áp dụng cho hóa đơn từ 6,000,000 VNĐ trở lên)."
        ],
        "source_docs": ["05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md"]
    },
    {
        "id": "GT-025",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "So sánh mức hoàn trả học phí khi học viên nộp đơn xin rút học phí trước ngày khai giảng 8 ngày, 4 ngày và sau khi lớp đã học được 1 buổi?",
        "ground_truth": "Nếu nộp đơn trước ngày khai giảng 8 ngày (tức ít nhất 07 ngày trước khai giảng), học viên được hoàn trả 100% học phí. Nếu nộp đơn trước 4 ngày (từ 03 đến 06 ngày trước khai giảng), học viên được hoàn trả 50% học phí. Nếu nộp đơn dưới 03 ngày trước khai giảng hoặc sau khi lớp đã học từ 01 buổi trở lên thì không được hoàn trả học phí (0%).",
        "contexts": [
            "Hoàn trả 100% học phí: Học viên nộp đơn xin rút học phí ít nhất 07 ngày trước ngày khai giảng chính thức. Hoàn trả 50% học phí: Học viên nộp đơn xin rút học phí trong khoảng từ 03 đến 06 ngày trước ngày khai giảng chính thức. Không hoàn trả học phí (0%): Áp dụng cho mọi trường hợp nộp đơn dưới 03 ngày trước ngày khai giảng, hoặc sau khi lớp học đã khai giảng từ 01 buổi trở lên."
        ],
        "source_docs": ["06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md"]
    },
    {
        "id": "GT-026",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "Một học viên xin bảo lưu hợp lệ trong 05 tháng do đi công tác nước ngoài có Quyết định cử đi công tác thì có mất phí bảo lưu không và có còn giữ được quyền lợi Cam kết đầu ra không?",
        "ground_truth": "Vì thời gian bảo lưu 05 tháng nằm trong giới hạn tối đa 06 tháng của lần bảo lưu đầu tiên và có Quyết định công tác hợp lệ nên học viên được miễn phí bảo lưu (0 VNĐ). Tuy nhiên, vì tổng thời gian bảo lưu kéo dài quá 03 tháng nên học viên sẽ tự động mất quyền lợi Cam kết đầu ra (học lại miễn phí).",
        "contexts": [
            "Thời hạn bảo lưu tối đa là 06 tháng kể từ ngày nộp đơn hợp lệ. Mỗi hợp đồng đào tạo chỉ được bảo lưu tối đa 01 lần. Lưu ý quan trọng về Cam kết đầu ra: Nếu học viên bảo lưu kéo dài quá 03 tháng, học viên vẫn được giữ học phí để học tiếp nhưng sẽ tự động mất quyền lợi Cam kết đầu ra (học lại miễn phí). Lệ phí bảo lưu lần đầu: Miễn phí (0 VNĐ)."
        ],
        "source_docs": ["06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md", "02_chinh_sach_cam_ket_dau_ra_assured_band.md"]
    },
    {
        "id": "GT-027",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "Một sinh viên đại học đăng ký Combo 2 khóa liên tiếp gồm Pre-IELTS (5,900,000 VNĐ) và IELTS Intensive (7,500,000 VNĐ) kèm thẻ sinh viên chính quy thì tổng số tiền học phí phải đóng sau khi trừ ưu đãi là bao nhiêu?",
        "ground_truth": "Tổng học phí gốc của 2 khóa là 5,900,000 + 7,500,000 = 13,400,000 VNĐ. Đăng ký Combo 2 khóa được giảm 10% (tức giảm 1,340,000 VNĐ, còn 12,060,000 VNĐ), và xuất trình thẻ sinh viên chính quy được giảm thêm 300,000 VNĐ. Vậy tổng học phí thực đóng là 11,760,000 VNĐ (vẫn nằm trong trần giảm tối đa 20%).",
        "contexts": [
            "| PRE-02 | Pre-IELTS Chuẩn hóa | 3.5 | 4.5+ | 24 buổi (48 giờ) | 5,900,000 VNĐ |",
            "| INT-03 | IELTS Intensive (Bứt tốc) | 4.5 | 5.5+ | 24 buổi (48 giờ) | 7,500,000 VNĐ |",
            "Combo 2 khóa liên tiếp (ví dụ: Pre-IELTS + IELTS Intensive 5.5): Giảm ngay 10% tổng học phí và tặng bộ tài liệu Flashcard FSRS độc quyền. Ưu đãi Sinh viên / Học sinh giỏi: Giảm thêm 300,000 VNĐ khi xuất trình thẻ học sinh/sinh viên chính quy."
        ],
        "source_docs": ["05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md", "07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md"]
    },
    {
        "id": "GT-028",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "Nếu học viên đã học đến buổi thứ 6 của khóa học và muốn rút học phí vì bận việc cá nhân (không đủ giấy tờ bảo lưu), học viên có được hoàn phí hay chuyển lớp không và giải pháp tốt nhất theo quy chế là gì?",
        "ground_truth": "Vì đã học đến buổi thứ 6 (vượt quá 4 buổi đầu tiên và lớp đã khai giảng), học viên không được hoàn trả học phí (0%) và cũng hết hạn xin chuyển lớp. Giải pháp tốt nhất theo quy chế là làm thủ tục Chuyển nhượng học phí phần buổi học còn lại cho người thân hoặc bạn bè chưa từng là học viên của Trung tâm với lệ phí chuyển nhượng 500,000 VNĐ.",
        "contexts": [
            "Chuyển lớp cùng trình độ: Thời hạn cho phép: Chỉ giải quyết trong vòng 02 tuần đầu tiên (hoặc không quá 04 buổi học đầu tiên) của khóa học.",
            "Chuyển nhượng học phí cho người khác: Học viên không thể tiếp tục theo học được phép chuyển nhượng số học phí còn lại cho người thân hoặc bạn bè chưa từng là học viên của Trung tâm. Lệ phí chuyển nhượng hồ sơ: 500,000 VNĐ/lần.",
            "Không hoàn trả học phí (0%): Áp dụng cho mọi trường hợp nộp đơn dưới 03 ngày trước ngày khai giảng, hoặc sau khi lớp học đã khai giảng từ 01 buổi trở lên."
        ],
        "source_docs": ["06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md"]
    },
    {
        "id": "GT-029",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "Những nguồn tiền nào có thể được nạp tự động (Credit Transaction) vào Ví điện tử nội bộ (Internal Wallet) trên hệ thống TungTung?",
        "ground_truth": "Có 3 nguồn tiền chính được nạp vào Ví điện tử nội bộ: (1) Tiền hoàn trả học phí tự động khi lớp học bị hủy buổi do sự cố từ Trung tâm hoặc giáo viên nghỉ đột xuất không có người dạy thay; (2) Tiền thưởng từ quỹ học bổng TungTung Bright Stars hoặc thưởng 500,000 VNĐ khi giới thiệu bạn bè; (3) Tiền lương và thưởng KPI hàng tháng đã được CENTER_ADMIN phê duyệt chi trả (PAID) đối với Giáo viên và Trợ giảng.",
        "contexts": [
            "Nguồn tiền nạp vào Ví (Credit Transaction): Tiền hoàn trả học phí tự động khi lớp học bị hủy buổi do sự cố từ phía Trung tâm hoặc giáo viên nghỉ đột xuất không có người dạy thay. Tiền thưởng từ quỹ học bổng TungTung Bright Stars hoặc thưởng giới thiệu bạn bè. Tiền lương và thưởng KPI hàng tháng đã được CENTER_ADMIN phê duyệt chi trả (PAID) đối với Giáo viên và Trợ giảng."
        ],
        "source_docs": ["07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md"]
    },
    {
        "id": "GT-030",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "So sánh quyền lợi sử dụng Chatbot AI và các tính năng học tập giữa 3 nhóm: Khách vãng lai (guest), Học viên trải nghiệm (guest_student) và Học viên chính thức (student)?",
        "ground_truth": "Khách vãng lai (guest) chỉ được hỏi Chatbot tối đa 5 câu/ngày theo IP và khi hết lượt sẽ được mời đăng ký tài khoản. Học viên trải nghiệm (guest_student) được hỏi Chatbot tối đa 10 câu/ngày, được làm bài thi thử Mini Mock Tests và dùng Flashcard FSRS cơ bản, khi hết lượt sẽ thấy CTA Liên hệ nâng cấp khóa học. Học viên chính thức (student) được hỏi Chatbot 24/7 không giới hạn số lượt với chế độ Student Persona và sử dụng toàn bộ hệ thống LMS.",
        "contexts": [
            "Đối với Khách vãng lai (guest - theo địa chỉ IP): Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa 05 câu hỏi/ngày (24 giờ)... Đối với Học viên trải nghiệm (guest_student - theo User ID): Giới hạn hỏi đáp với Trợ lý ảo TungTung AI Chatbot: Tối đa 10 câu hỏi/ngày (24 giờ). Được phép làm các bài kiểm tra thử (Free Mini Mock Tests) và trải nghiệm tính năng học từ vựng Flashcard FSRS cơ bản... Đối với Học viên chính thức (student) và Nhân sự (teacher, ta, admin): Được sử dụng Trợ lý ảo AI Chatbot 24/7 không giới hạn số lượt hỏi."
        ],
        "source_docs": ["08_chinh_sach_tai_khoan_guest_va_freemium.md"]
    },
    {
        "id": "GT-031",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "Một học viên đăng ký lẻ khóa IELTS Foundation (4,800,000 VNĐ) có được áp dụng chương trình trả góp 0% lãi suất qua thẻ tín dụng không? Tại sao?",
        "ground_truth": "Không được áp dụng nếu chỉ đăng ký lẻ khóa IELTS Foundation, vì học phí khóa Foundation là 4,800,000 VNĐ, thấp hơn mức hóa đơn tối thiểu 6,000,000 VNĐ để được hỗ trợ trả góp 0% qua thẻ tín dụng (trừ khi học viên đăng ký theo gói Combo từ 2 khóa trở lên để tổng hóa đơn vượt 6,000,000 VNĐ).",
        "contexts": [
            "| FD-01 | IELTS Foundation (Mất gốc) | 0.0 – 2.0 | 3.5+ | 24 buổi (48 giờ) | 4,800,000 VNĐ |",
            "Hỗ trợ tiền mặt, quẹt thẻ POS hoặc trả góp lãi suất 0% qua thẻ tín dụng của 25 ngân hàng đối tác với kỳ hạn linh hoạt 3, 6, 9 hoặc 12 tháng (áp dụng cho hóa đơn từ 6,000,000 VNĐ trở lên)."
        ],
        "source_docs": ["05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md"]
    },
    {
        "id": "GT-032",
        "category": "business",
        "topic_group": "tuition_and_policies",
        "query_type": "multi_hop",
        "question": "Khi học viên đã bảo lưu hết thời hạn tối đa 06 tháng nhưng vẫn chưa thể quay lại học ngay và muốn xin gia hạn thêm 02 tháng nữa thì thủ tục và chi phí như thế nào?",
        "ground_truth": "Học viên được phép xin gia hạn bảo lưu thêm tối đa không quá 02 tháng và phải đóng lệ phí hành chính gia hạn bảo lưu là 500,000 VNĐ (trong khi lần bảo lưu đầu tiên được miễn phí).",
        "contexts": [
            "Lệ phí bảo lưu lần đầu: Miễn phí (0 VNĐ). Gia hạn bảo lưu thêm (tối đa không quá 02 tháng): Lệ phí hành chính 500,000 VNĐ."
        ],
        "source_docs": ["06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md"]
    },

    # ==================== NHÓM 3: LỘ TRÌNH CÁC KHÓA IELTS (16 CÂU: 8 FACT, 8 MULTI-HOP) ====================
    {
        "id": "GT-033",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Khóa học IELTS Foundation (FD-01) kéo dài bao nhiêu buổi và giúp học viên tích lũy bao nhiêu từ vựng thông dụng?",
        "ground_truth": "Khóa học IELTS Foundation (FD-01) kéo dài 24 buổi (48 giờ học trên lớp + 24 giờ thực hành cùng TA trên LMS) và giúp học viên tích lũy 1,500 từ vựng thông dụng theo 10 chủ đề quen thuộc.",
        "contexts": [
            "Thời lượng & Học phí: 24 buổi học (48 giờ học trực tiếp trên lớp + 24 giờ thực hành có Trợ giảng TA kèm cặp trên LMS).",
            "Tích lũy 1,500 từ vựng thông dụng nhất theo 10 chủ đề quen thuộc (Family, Hometown, Work & Study, Food, Travel, Hobbies, Weather, Shopping, Health, Daily Routine) thông qua hệ thống thẻ nhớ Flashcard FSRS."
        ],
        "source_docs": ["09_lo_trinh_khoa_ielts_foundation_0_35.md"]
    },
    {
        "id": "GT-034",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Trong giai đoạn 1 (Buổi 1 đến Buổi 8) của khóa IELTS Foundation, học viên được chuẩn hóa phát âm theo bảng nào và khắc phục những lỗi phát âm nào?",
        "ground_truth": "Trong giai đoạn 1 (Buổi 1–8) của khóa IELTS Foundation, học viên làm chủ 44 âm trong bảng phiên âm quốc tế IPA (20 nguyên âm và 24 phụ âm), đặc biệt khắc phục lỗi mất âm đuôi (ending sounds /s/, /z/, /t/, /d/) và trọng âm từ (word stress).",
        "contexts": [
            "Giai đoạn 1 (Buổi 1 – Buổi 8): Chuẩn hóa Phát âm IPA & Phản xạ Nghe cơ bản. Làm chủ 44 âm trong bảng phiên âm quốc tế IPA (20 nguyên âm đơn/đôi và 24 phụ âm), đặc biệt khắc phục lỗi mất âm đuôi (ending sounds /s/, /z/, /t/, /d/) và trọng âm từ (word stress)."
        ],
        "source_docs": ["09_lo_trinh_khoa_ielts_foundation_0_35.md"]
    },
    {
        "id": "GT-035",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Khóa học Pre-IELTS (PRE-02) dành cho học viên có điểm đầu vào bao nhiêu và cam kết đầu ra ở mức nào?",
        "ground_truth": "Khóa học Pre-IELTS (PRE-02) dành cho học viên đã hoàn thành khóa Foundation hoặc có điểm Placement Test từ 3.0 – 3.5, với cam kết đầu ra đạt IELTS Overall 4.5+.",
        "contexts": [
            "Đối tượng phù hợp: Học viên đã hoàn thành khóa IELTS Foundation hoặc đạt điểm Placement Test từ 3.0 – 3.5, đã có ngữ pháp cơ bản nhưng chưa từng tiếp xúc với định dạng đề thi IELTS học thuật (IELTS Academic). Cam kết đầu ra: Đạt trình độ IELTS Overall 4.5+."
        ],
        "source_docs": ["10_lo_trinh_khoa_pre_ielts_35_45.md"]
    },
    {
        "id": "GT-036",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Ở khóa học Pre-IELTS, học viên bắt đầu làm quen với những dạng biểu đồ nào trong kỹ năng Writing Task 1?",
        "ground_truth": "Ở khóa học Pre-IELTS, học viên làm quen với từ vựng mô tả xu hướng tăng/giảm và cách đọc số liệu từ biểu đồ đường (Line Graph) và biểu đồ cột (Bar Chart).",
        "contexts": [
            "Writing Task 1: Làm quen với từ vựng mô tả xu hướng tăng/giảm (increase, decrease, fluctuate, remain stable), cách đọc số liệu từ biểu đồ đường (Line Graph) và biểu đồ cột (Bar Chart)."
        ],
        "source_docs": ["10_lo_trinh_khoa_pre_ielts_35_45.md"]
    },
    {
        "id": "GT-037",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Khóa học nào tại TungTung có thời lượng 30 buổi (60 giờ) thay vì 24 buổi như các khóa tiêu chuẩn khác?",
        "ground_truth": "Khóa học IELTS Fighter (mã FGT-04, đầu vào 5.5, đầu ra cam kết 6.5+) có thời lượng 30 buổi (60 giờ) với học phí 9,800,000 VNĐ.",
        "contexts": [
            "Khóa học IELTS Fighter (FGT-04: Đầu vào 5.5 -> Đầu ra 6.5+). Thời lượng & Học phí: 30 buổi (60 giờ) | Học phí: 9,800,000 VNĐ."
        ],
        "source_docs": ["11_lo_trinh_khoa_ielts_intensive_45_65.md"]
    },
    {
        "id": "GT-038",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Tốc độ nói (WPM - Words Per Minute) mục tiêu mà học viên khóa IELTS Fighter (5.5–6.5+) được rèn luyện trong Speaking là bao nhiêu?",
        "ground_truth": "Học viên khóa IELTS Fighter được rèn luyện kiểm soát tốc độ nói ổn định ở mức 130 – 150 từ/phút (WPM) và giảm thiểu ngập ngừng.",
        "contexts": [
            "Speaking (Mục tiêu 6.0 – 6.5+): Chinh phục Speaking Part 3 bằng công thức A.R.E.A (Answer – Reason – Example – Alternative), kiểm soát tốc độ nói ổn định 130 – 150 từ/phút (WPM) và giảm thiểu ngập ngừng."
        ],
        "source_docs": ["11_lo_trinh_khoa_ielts_intensive_45_65.md"]
    },
    {
        "id": "GT-039",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Trong khóa học IELTS Master VIP (6.5–7.5+), học viên được chấm chữa chuyên sâu bao nhiêu bài Writing Task 1 và Task 2?",
        "ground_truth": "Trong khóa IELTS Master VIP (MST-05), học viên được chấm chữa chuyên sâu 12 bài Writing Task 1 và 12 bài Writing Task 2 theo chuẩn 4 tiêu chí chấm thi Cambridge.",
        "contexts": [
            "Chấm chữa chuyên sâu 12 bài Writing Task 1 và 12 bài Writing Task 2 theo chuẩn 4 tiêu chí chấm thi Cambridge."
        ],
        "source_docs": ["12_lo_trinh_khoa_ielts_master_65_75_plus.md"]
    },
    {
        "id": "GT-040",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "fact_retrieval",
        "question": "Khóa học Luyện Kỹ năng Chuyên biệt 1-1 (SPK-06) có thời lượng bao nhiêu buổi, học phí bao nhiêu và phù hợp với đối tượng nào?",
        "ground_truth": "Khóa SPK-06 (IELTS Speaking & Writing 1-1) có thời lượng 15 buổi (30 giờ học 1 kèm 1) với học phí 11,200,000 VNĐ, phù hợp với học viên đã đạt Listening & Reading cao (6.5–8.0) nhưng bị lệch điểm Writing/Speaking (5.0–5.5) hoặc cần thi gấp trong 1 tháng.",
        "contexts": [
            "Khóa học Luyện Kỹ năng Chuyên biệt 1-1 (SPK-06: Speaking & Writing Intensive). Thời lượng & Học phí: 15 buổi (30 giờ học 1 kèm 1) | Học phí: 11,200,000 VNĐ. Đối tượng: Học viên đã đạt điểm Listening & Reading cao (6.5 – 8.0) nhưng bị lệch điểm kỹ năng Writing hoặc Speaking (chỉ đạt 5.0 – 5.5), hoặc cần thi gấp trong vòng 1 tháng."
        ],
        "source_docs": ["12_lo_trinh_khoa_ielts_master_65_75_plus.md"]
    },
    {
        "id": "GT-041",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Một học viên mất gốc hoàn toàn (Placement Test 1.5) đặt mục tiêu đạt IELTS 6.5+ thì cần học qua những khóa nào theo lộ trình chuẩn tại TungTung, tổng thời gian bao nhiêu buổi và tổng học phí sau khi áp dụng ưu đãi Combo 3 khóa trở lên là bao nhiêu?",
        "ground_truth": "Học viên cần học lộ trình 4 khóa liên tiếp: (1) IELTS Foundation (0–3.5+, 24 buổi, 4,800,000 VNĐ) -> (2) Pre-IELTS (3.5–4.5+, 24 buổi, 5,900,000 VNĐ) -> (3) IELTS Intensive (4.5–5.5+, 24 buổi, 7,500,000 VNĐ) -> (4) IELTS Fighter (5.5–6.5+, 30 buổi, 9,800,000 VNĐ). Tổng thời lượng là 102 buổi (204 giờ). Tổng học phí gốc là 28,000,000 VNĐ; khi đăng ký trọn gói Combo từ 3 khóa trở lên được giảm 15% (giảm 4,200,000 VNĐ), còn 23,800,000 VNĐ.",
        "contexts": [
            "| FD-01 | IELTS Foundation (Mất gốc) | 0.0 – 2.0 | 3.5+ | 24 buổi (48 giờ) | 4,800,000 VNĐ | | PRE-02 | Pre-IELTS Chuẩn hóa | 3.5 | 4.5+ | 24 buổi (48 giờ) | 5,900,000 VNĐ | | INT-03 | IELTS Intensive (Bứt tốc) | 4.5 | 5.5+ | 24 buổi (48 giờ) | 7,500,000 VNĐ | | FGT-04 | IELTS Fighter (Chuyên sâu) | 5.5 | 6.5+ | 30 buổi (60 giờ) | 9,800,000 VNĐ |",
            "Combo 3 khóa trở lên (ví dụ: Foundation -> Pre-IELTS -> Intensive -> Fighter 6.5): Giảm ngay 15% tổng học phí, miễn phí 02 lần thi thử IELTS Mock Test 4 kỹ năng."
        ],
        "source_docs": ["05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md", "07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md", "09_lo_trinh_khoa_ielts_foundation_0_35.md", "11_lo_trinh_khoa_ielts_intensive_45_65.md"]
    },
    {
        "id": "GT-042",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Sự phát triển kỹ năng Speaking qua 4 cấp độ từ khóa Foundation, Pre-IELTS, Intensive đến Fighter được thiết kế tăng tiến như thế nào?",
        "ground_truth": "Ở khóa Foundation (0–3.5+), học viên chuẩn hóa 44 âm IPA và trả lời câu hỏi Speaking Part 1 dài 2–3 câu. Lên khóa Pre-IELTS (3.5–4.5+), học viên mở rộng Speaking Part 1 theo công thức Direct Answer + Reason/Detail và làm quen với Cue Card Part 2 (tả người, địa điểm). Lên khóa Intensive (4.5–5.5+), học viên dùng phương pháp PPF (Past-Present-Future) để độc thoại đủ 2 phút ở Speaking Part 2. Đến khóa Fighter (5.5–6.5+), học viên chinh phục Speaking Part 3 thảo luận chuyên sâu bằng công thức A.R.E.A với tốc độ ổn định 130–150 WPM.",
        "contexts": [
            "Luyện trả lời trôi chảy các câu hỏi IELTS Speaking Part 1 với độ dài 2 – 3 câu cho mỗi câu trả lời.",
            "Mở rộng câu trả lời Speaking Part 1 bằng công thức Direct Answer + Reason/Detail. Bắt đầu làm quen với thẻ gợi ý Cue Card (Speaking Part 2) với các chủ đề tả người và tả địa điểm.",
            "Speaking: Ứng dụng thành thạo phương pháp PPF (Past - Present - Future) để nói liên tục đủ 2 phút trong Speaking Part 2 mà không bị bí ý.",
            "Speaking (Mục tiêu 6.0 – 6.5+): Chinh phục Speaking Part 3 bằng công thức A.R.E.A (Answer – Reason – Example – Alternative), kiểm soát tốc độ nói ổn định 130 – 150 từ/phút (WPM)."
        ],
        "source_docs": ["09_lo_trinh_khoa_ielts_foundation_0_35.md", "10_lo_trinh_khoa_pre_ielts_35_45.md", "11_lo_trinh_khoa_ielts_intensive_45_65.md"]
    },
    {
        "id": "GT-043",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "So sánh yêu cầu đào tạo kỹ năng Writing giữa khóa Pre-IELTS (3.5–4.5+), IELTS Intensive (4.5–5.5+) và IELTS Master VIP (6.5–7.5+)?",
        "ground_truth": "Ở Pre-IELTS, học viên mới làm quen từ vựng xu hướng cho Line/Bar chart (Task 1) và cách viết 1 đoạn văn nghị luận kèm câu phức (Task 2). Ở IELTS Intensive, học viên viết hoàn chỉnh bố cục 4 đoạn cho cả 6 dạng biểu đồ Task 1 và viết bài luận Task 2 hoàn chỉnh tối thiểu 250 từ (Opinion & Discussion). Ở IELTS Master VIP, học viên đi sâu vào phản biện đa chiều (Counter-argument & Refutation), liên kết quy chiếu tự nhiên và được chấm chữa chuyên sâu 12 bài Task 1 + 12 bài Task 2 hướng tới band 7.0–7.5+.",
        "contexts": [
            "Writing Task 1: Làm quen với từ vựng mô tả xu hướng tăng/giảm, cách đọc số liệu từ biểu đồ đường (Line Graph) và biểu đồ cột (Bar Chart). Writing Task 2: Học cách viết một đoạn văn nghị luận hoàn chỉnh.",
            "Writing: Hoàn thiện bố cục 4 đoạn chuẩn cho Writing Task 1 cho cả 6 dạng biểu đồ (Line, Bar, Pie, Table, Map, Process). Viết hoàn chỉnh bài luận Writing Task 2 tối thiểu 250 từ cho dạng Opinion và Discussion.",
            "Tập trung tối đa vào tiêu chí Task Response (TR) và Coherence & Cohesion (CC): Cách lập luận chặt chẽ, phản biện đa chiều (Counter-argument & Refutation)... Chấm chữa chuyên sâu 12 bài Writing Task 1 và 12 bài Writing Task 2."
        ],
        "source_docs": ["10_lo_trinh_khoa_pre_ielts_35_45.md", "11_lo_trinh_khoa_ielts_intensive_45_65.md", "12_lo_trinh_khoa_ielts_master_65_75_plus.md"]
    },
    {
        "id": "GT-044",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Một học viên đã thi thử đạt Listening 7.5, Reading 7.0 nhưng Writing chỉ được 5.5 và Speaking 5.5, cần thi IELTS trong 3 tuần tới để nộp hồ sơ du học thì nên chọn khóa IELTS Master VIP (MST-05) hay khóa Luyện Kỹ năng 1-1 (SPK-06)?",
        "ground_truth": "Học viên nên chọn khóa Luyện Kỹ năng Chuyên biệt 1-1 (SPK-06: 15 buổi / 30 giờ, học phí 11,200,000 VNĐ) thay vì khóa Master VIP 24 buổi. Lý do là SPK-06 được thiết kế chuyên biệt cho học viên đã có điểm Listening & Reading cao (6.5–8.0) nhưng bị lệch kỹ năng Writing/Speaking (5.0–5.5) và cần thi gấp trong vòng 1 tháng với lịch học 1 kèm 1 linh hoạt.",
        "contexts": [
            "Khóa học Luyện Kỹ năng Chuyên biệt 1-1 (SPK-06: Speaking & Writing Intensive). Thời lượng & Học phí: 15 buổi (30 giờ học 1 kèm 1) | Học phí: 11,200,000 VNĐ. Đối tượng: Học viên đã đạt điểm Listening & Reading cao (6.5 – 8.0) nhưng bị lệch điểm kỹ năng Writing hoặc Speaking (chỉ đạt 5.0 – 5.5), hoặc cần thi gấp trong vòng 1 tháng để kịp nộp hồ sơ du học, xét tuyển đại học, định cư."
        ],
        "source_docs": ["12_lo_trinh_khoa_ielts_master_65_75_plus.md"]
    },
    {
        "id": "GT-045",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Trong lộ trình đào tạo Listening từ khóa Foundation đến khóa Fighter, học viên lần lượt chinh phục từng Section (Section 1 đến Section 4) ở những khóa học nào?",
        "ground_truth": "Ở khóa Foundation (0–3.5+), học viên luyện nghe bắt từ khóa cơ bản (đánh vần tên, số điện thoại, ngày tháng) chuẩn bị cho Section 1. Ở khóa Pre-IELTS (3.5–4.5+), học viên làm chủ hoàn toàn Section 1 và làm quen Section 2. Ở khóa Intensive (4.5–5.5+), học viên nâng tỷ lệ đúng Section 1 & 2 lên trên 80% và bắt đầu chinh phục Section 3 (Multiple Choice & Matching). Đến khóa Fighter (5.5–6.5+), học viên chinh phục trọn vẹn Section 4 (bài giảng học thuật độc thoại).",
        "contexts": [
            "Luyện nghe bắt từ khóa cơ bản: Đánh vần tên riêng, số điện thoại, ngày tháng, địa chỉ, giá tiền (chuẩn bị cho IELTS Listening Section 1).",
            "Làm chủ hoàn toàn Section 1 (Hội thoại đời sống) và làm quen Section 2 (Độc thoại hướng dẫn/giới thiệu địa điểm).",
            "Listening: Nâng tỷ lệ đúng ở Section 1 & Section 2 lên trên 80%; bắt đầu chinh phục Section 3 (Thảo luận học thuật giữa sinh viên và giáo sư).",
            "Listening & Reading (Mục tiêu 6.5 – 7.5): Tập trung giải quyết các dạng câu hỏi khó nhất gây mất điểm: Matching Headings, Matching Information và Listening Section 4 (bài giảng học thuật độc thoại không nghỉ giữa giờ)."
        ],
        "source_docs": ["09_lo_trinh_khoa_ielts_foundation_0_35.md", "10_lo_trinh_khoa_pre_ielts_35_45.md", "11_lo_trinh_khoa_ielts_intensive_45_65.md"]
    },
    {
        "id": "GT-046",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Các công nghệ AI nào của hệ thống TungTung được tích hợp trực tiếp vào quá trình học của học viên trong các khóa từ Foundation đến Master VIP?",
        "ground_truth": "Hệ thống tích hợp 3 nhóm công nghệ AI: (1) Hệ thống thẻ nhớ thông minh Flashcard FSRS giúp tích lũy 1,500–2,000+ từ vựng ở khóa Foundation và Pre-IELTS; (2) Hệ thống chấm bài tự động IELTS AI Grader và công cụ phân tích phát âm AI Pronunciation & IPA Alignment cho kỹ năng Writing & Speaking ở khóa Fighter và Master VIP; (3) Hệ thống gợi ý lộ trình học cá nhân hóa Recommendation Engine (XGBoost & K-Means) phân tích lỗi sai cho học viên.",
        "contexts": [
            "Tích lũy 1,500 từ vựng thông dụng nhất theo 10 chủ đề quen thuộc thông qua hệ thống thẻ nhớ Flashcard FSRS.",
            "Học viên được chấm chữa chi tiết từng câu thông qua hệ thống IELTS AI Grader kết hợp Giáo viên chuyên môn.",
            "Luyện phát âm từng từ với công cụ AI Pronunciation & IPA Alignment trên hệ thống LMS. Lộ trình cá nhân hóa 100% dựa trên phân tích lỗi sai từ Recommendation Engine (XGBoost & K-Means) của TungTung."
        ],
        "source_docs": ["09_lo_trinh_khoa_ielts_foundation_0_35.md", "11_lo_trinh_khoa_ielts_intensive_45_65.md", "12_lo_trinh_khoa_ielts_master_65_75_plus.md"]
    },
    {
        "id": "GT-047",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Điểm khác biệt về quy mô lớp học, đội ngũ giảng viên và đơn giá học phí tính trên mỗi giờ học giữa khóa IELTS Intensive (INT-03) và IELTS Master VIP (MST-05) là gì?",
        "ground_truth": "Khóa IELTS Intensive (INT-03) là lớp tiêu chuẩn tối đa 15 học viên, thời lượng 48 giờ với học phí 7,500,000 VNĐ (tương đương 156,250 VNĐ/giờ). Trong khi đó, khóa IELTS Master VIP (MST-05) giới hạn tối đa 08 học viên/lớp, do đội ngũ Giáo viên IELTS 8.0–8.5 hoặc Giáo viên Bản ngữ trực tiếp giảng dạy, thời lượng 48 giờ với học phí 13,500,000 VNĐ (tương đương 281,250 VNĐ/giờ).",
        "contexts": [
            "Khóa học IELTS Intensive (INT-03: Đầu vào 4.5 -> Đầu ra 5.5+). Thời lượng & Học phí: 24 buổi (48 giờ) | Học phí: 7,500,000 VNĐ.",
            "Khóa học IELTS Master VIP (MST-05: Đầu vào 6.5 -> Đầu ra 7.5+). Thời lượng & Học phí: 24 buổi (48 giờ) | Học phí: 13,500,000 VNĐ. Quy mô lớp học đặc biệt: Giới hạn tối đa 08 học viên/lớp, giảng dạy trực tiếp bởi Đội ngũ Giáo viên cơ hữu có chứng chỉ IELTS 8.0 – 8.5 Overall hoặc Giáo viên Bản ngữ."
        ],
        "source_docs": ["11_lo_trinh_khoa_ielts_intensive_45_65.md", "12_lo_trinh_khoa_ielts_master_65_75_plus.md"]
    },
    {
        "id": "GT-048",
        "category": "business",
        "topic_group": "ielts_courses_roadmap",
        "query_type": "multi_hop",
        "question": "Ở khóa IELTS Foundation (0–3.5+), học viên được học những thì ngữ pháp nào và làm bài kiểm tra Giữa kỳ, Cuối kỳ vào những buổi nào với nội dung gì?",
        "ground_truth": "Học viên được học 6 thì cốt lõi (Hiện tại đơn, Hiện tại tiếp diễn, Hiện tại hoàn thành, Quá khứ đơn, Tương lai đơn, Tương lai gần) cùng câu đơn, câu ghép FANBOYS và mệnh đề quan hệ cơ bản. Kỳ thi Giữa kỳ (Mid-term) diễn ra vào Buổi 12 để kiểm tra phát âm IPA, từ vựng và ngữ pháp; kỳ thi Cuối kỳ (Final Test) diễn ra vào Buổi 24 để đánh giá toàn diện 4 kỹ năng xét lên lớp Pre-IELTS.",
        "contexts": [
            "Nắm vững 6 thì cốt lõi trong IELTS (Hiện tại đơn, Hiện tại tiếp diễn, Hiện tại hoàn thành, Quá khứ đơn, Tương lai đơn, Tương lai gần), cấu trúc câu đơn, câu ghép với liên từ FANBOYS và mệnh đề quan hệ cơ bản. Buổi 12: Thi Giữa kỳ (Mid-term Test) kiểm tra phát âm IPA, từ vựng và ngữ pháp.",
            "Buổi 24: Thi Cuối kỳ (Final Test) đánh giá toàn diện 4 kỹ năng để xét lên lớp Pre-IELTS (3.5 – 4.5+)."
        ],
        "source_docs": ["09_lo_trinh_khoa_ielts_foundation_0_35.md"]
    },

    # ==================== NHÓM 4: NỘI QUY LỚP HỌC & CHUYÊN CẦN (16 CÂU: 8 FACT, 8 MULTI-HOP) ====================
    {
        "id": "GT-049",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Loại đồ uống nào duy nhất được phép mang vào phòng học tại TungTung Academy?",
        "ground_truth": "Học viên chỉ được phép mang nước lọc đóng chai vào phòng học; nghiêm cấm mang đồ ăn có mùi hoặc nước uống có gas.",
        "contexts": [
            "Tuyệt đối không mang đồ ăn có mùi hoặc nước uống có gas vào phòng học (chỉ được phép mang nước lọc đóng chai)."
        ],
        "source_docs": ["13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md"]
    },
    {
        "id": "GT-050",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Việc điểm danh học viên bằng mã QR hoặc trên hệ thống LMS được thực hiện trong khoảng thời gian nào của buổi học?",
        "ground_truth": "Giáo viên và Trợ giảng thực hiện điểm danh học viên trong vòng 10 phút đầu tiên của mỗi ca học.",
        "contexts": [
            "Giáo viên chính (TEACHER) và Trợ giảng (TA) thực hiện điểm danh học viên thông qua mã QR Điểm danh động hoặc điểm danh trực tiếp trên phân hệ Quản lý Lớp học của hệ thống LMS trong vòng 10 phút đầu tiên của mỗi ca học."
        ],
        "source_docs": ["14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md"]
    },
    {
        "id": "GT-051",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Học viên đi học muộn quá bao nhiêu phút sẽ không được phép vào lớp và bị tính là vắng học không phép?",
        "ground_truth": "Học viên đi học muộn quá 15 phút (mà không có lý do bất khả kháng báo trước) sẽ không được phép vào lớp học trực tiếp và bị tính là vắng học không phép (ABSENT_UNEXCUSED).",
        "contexts": [
            "Đi muộn quá 15 phút (> 15 phút) mà không có lý do bất khả kháng báo trước: Học viên sẽ không được phép vào lớp học trực tiếp của ca học đó nhằm đảm bảo sự tập trung cho giáo viên và các học viên khác. Hệ thống tự động ghi nhận buổi học đó là Vắng học không phép (ABSENT_UNEXCUSED)."
        ],
        "source_docs": ["14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md"]
    },
    {
        "id": "GT-052",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Để được tính là nghỉ học có phép (ABSENT_EXCUSED), học viên phải gửi đơn xin nghỉ trên LMS trước giờ vào học tối thiểu bao lâu?",
        "ground_truth": "Học viên phải gửi đơn xin nghỉ trên cổng LMS hoặc nhắn xác nhận với Trợ giảng trước tối thiểu 04 tiếng (4 giờ) so với giờ bắt đầu buổi học.",
        "contexts": [
            "Học viên muốn xin nghỉ có phép bắt buộc phải gửi đơn xin nghỉ trên cổng LMS hoặc nhắn tin xác nhận với Trợ giảng phụ trách lớp tối thiểu 04 tiếng (4 giờ) trước thời điểm buổi học bắt đầu."
        ],
        "source_docs": ["14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md"]
    },
    {
        "id": "GT-053",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Hạn chót bắt buộc để học viên nộp bài tập về nhà trên hệ thống LMS là khi nào?",
        "ground_truth": "Toàn bộ bài tập về nhà của buổi học trước phải được nộp trên hệ thống LMS trước 23h59 ngày hôm trước của buổi học kế tiếp.",
        "contexts": [
            "Thời hạn nộp bài bắt buộc: Toàn bộ bài tập về nhà của buổi học trước phải được hoàn thành và bấm nộp (Submit) trên hệ thống LMS trước 23h59 ngày hôm trước của buổi học kế tiếp."
        ],
        "source_docs": ["15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md"]
    },
    {
        "id": "GT-054",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Nếu học viên nộp bài tập trên LMS muộn dưới 24 giờ sau hạn chót thì bị trừ bao nhiêu phần trăm điểm?",
        "ground_truth": "Nếu nộp bài tập muộn dưới 24 giờ sau hạn chót, hệ thống vẫn cho nộp nhưng tự động trừ 20% tổng số điểm đạt được của bài tập đó.",
        "contexts": [
            "Nộp muộn dưới 24 giờ sau hạn chót (< 24 giờ): Hệ thống vẫn cho phép nộp bài nhưng tự động trừ 20% tổng số điểm đạt được của bài tập đó."
        ],
        "source_docs": ["15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md"]
    },
    {
        "id": "GT-055",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Hệ thống AI Recommendation của TungTung tự động chạy Cron Job để cập nhật danh sách Nhiệm vụ học tập hôm nay cho học viên vào lúc mấy giờ?",
        "ground_truth": "Hệ thống Cron Job tự động chạy vào lúc 06:00 sáng mỗi ngày để cập nhật danh sách Nhiệm vụ học tập hôm nay và lưu vào Redis Cache với thời gian sống (TTL) 24 giờ.",
        "contexts": [
            "Lịch cập nhật tự động: Vào lúc 06:00 sáng mỗi ngày, hệ thống Cron Job tự động phân tích kết quả 3 bài thi gần nhất của từng kỹ năng, tỷ lệ chuyên cần (attendance_rate) và mục tiêu đầu ra (target_band) để sinh danh sách Nhiệm vụ học tập hôm nay (lưu đệm trên Redis Cache với TTL 24 giờ)."
        ],
        "source_docs": ["16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md"]
    },
    {
        "id": "GT-056",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "fact_retrieval",
        "question": "Khi ôn tập từ vựng với thuật toán Flashcard FSRS trên cổng Học viên, có mấy nút phản hồi mức độ nhớ và đó là những nút nào?",
        "ground_truth": "Có 04 nút phản hồi mức độ nhớ trong hệ thống Flashcard FSRS, bao gồm: Again (Rating 1 - Quên hoàn toàn), Hard (Rating 2 - Nhớ mang máng), Good (Rating 3 - Nhớ đúng chuẩn) và Easy (Rating 4 - Nhớ ngay lập tức).",
        "contexts": [
            "Khi lật thẻ Flashcard xem nghĩa, phiên âm IPA và câu ví dụ ngữ cảnh IELTS, học viên tự đánh giá mức độ nhớ theo 04 nút phản hồi: Again (Quên hoàn toàn - Rating 1), Hard (Nhớ mang máng, mất nhiều thời gian - Rating 2), Good (Nhớ đúng chuẩn - Rating 3), Easy (Nhớ ngay lập tức, cực kỳ dễ - Rating 4)."
        ],
        "source_docs": ["16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md"]
    },
    {
        "id": "GT-057",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "So sánh hậu quả kỷ luật giữa việc không nộp bài tập về nhà 3 buổi liên tiếp và việc vắng học không phép 3 buổi liên tiếp?",
        "ground_truth": "Nếu không nộp bài tập về nhà 3 buổi liên tiếp, học viên sẽ bị đình chỉ vào lớp chính khóa 01 buổi và bắt buộc phải đến Phòng tự học (Self-study Lab) hoàn thành hết bài tập tồn đọng dưới sự giám sát của Trợ giảng. Nếu vắng học không phép 3 buổi liên tiếp, học viên bị xử lý kỷ luật Mức độ 2 (Cảnh cáo bằng văn bản & thông báo cho phụ huynh), đồng thời tự động mất quyền lợi Cam kết đầu ra.",
        "contexts": [
            "Học viên không hoàn thành bài tập về nhà trong 03 buổi học liên tục sẽ bị đình chỉ vào lớp chính khóa 01 buổi. Trong buổi bị đình chỉ đó, học viên bắt buộc phải có mặt tại Phòng tự học (Self-study Lab) của Trung tâm để hoàn thành toàn bộ số bài tập tồn đọng dưới sự giám sát trực tiếp của Trợ giảng (TA).",
            "Mức độ 2 – Cảnh cáo bằng văn bản & Thông báo cho phụ huynh: Áp dụng khi tái phạm lỗi Mức độ 1 từ lần thứ 3 trở lên, có lời lẽ thiếu tôn trọng giáo viên/nhân viên, hoặc vắng học không phép 03 buổi liên tiếp. (Lưu ý: Bị kỷ luật từ Mức độ 2 trở lên sẽ mất quyền Cam kết đầu ra)."
        ],
        "source_docs": ["13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md", "15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md"]
    },
    {
        "id": "GT-058",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Một học viên có ca học lúc 18h30 nhưng đến 16h00 cùng ngày mới nhắn tin xin nghỉ phép, trước đó học viên đã nghỉ có phép 2 buổi và đi muộn 20 phút ở 1 buổi khác. Hỏi học viên này hiện đã bị tính vắng tổng cộng mấy buổi và còn giữ được Cam kết đầu ra không?",
        "ground_truth": "Học viên này đã bị tính vắng tổng cộng 04 buổi: gồm 2 buổi nghỉ có phép trước đó, 1 buổi đi muộn 20 phút (do trễ quá 15 phút bị tính là vắng không phép) và 1 buổi báo nghỉ lúc 16h00 cho ca 18h30 (báo trước chỉ 2.5 tiếng, muộn hơn quy định 4 tiếng nên bị tính vắng không phép). Vì đã vắng tới buổi thứ 4 trong khóa 24 buổi (vượt quá giới hạn tối đa 3 buổi), học viên lập tức mất quyền lợi Cam kết đầu ra.",
        "contexts": [
            "Đi muộn quá 15 phút (> 15 phút) mà không có lý do bất khả kháng báo trước: Học viên sẽ không được phép vào lớp học trực tiếp... Hệ thống tự động ghi nhận buổi học đó là Vắng học không phép.",
            "Học viên muốn xin nghỉ có phép bắt buộc phải gửi đơn xin nghỉ trên cổng LMS... tối thiểu 04 tiếng (4 giờ) trước thời điểm buổi học bắt đầu. Nếu thông báo muộn hơn 04 tiếng trước giờ học, buổi nghỉ đó vẫn bị tính là Vắng không phép.",
            "Số buổi vắng tối đa cho phép trong toàn khóa học 24 buổi là 03 buổi... Nếu học viên vắng từ buổi thứ 04 trở đi (bất kể có phép hay không phép), học viên sẽ lập tức mất quyền lợi Cam kết đầu ra."
        ],
        "source_docs": ["14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md"]
    },
    {
        "id": "GT-059",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Phân biệt sự khác nhau về hành vi áp dụng và hình thức xử phạt giữa Kỷ luật Mức độ 3 và Kỷ luật Mức độ 4 đối với học viên?",
        "ground_truth": "Kỷ luật Mức độ 3 áp dụng cho hành vi gây mất đoàn kết nội bộ nghiêm trọng hoặc cố tình gian lận trong kỳ thi định kỳ (Mid-term/Final Test), với hình thức phạt là đình chỉ học tập tạm thời từ 01 đến 02 tuần (và mất quyền Cam kết đầu ra). Kỷ luật Mức độ 4 áp dụng cho hành vi đặc biệt nghiêm trọng như đánh nhau gây thương tích, trộm cắp/phá hoại tài sản lớn, tung tin bịa đặt bôi nhọ Trung tâm hoặc mang chất cấm/vũ khí, với hình thức phạt là buộc thôi học ngay lập tức và không hoàn trả bất kỳ khoản học phí nào.",
        "contexts": [
            "Mức độ 3 – Đình chỉ học tập tạm thời (từ 01 đến 02 tuần): Áp dụng đối với hành vi gây mất đoàn kết nghiêm trọng hoặc cố tình gian lận trong kỳ thi định kỳ (Mid-term / Final Test). Mức độ 4 – Buộc thôi học ngay lập tức (Không hoàn trả học phí): Áp dụng cho các hành vi đặc biệt nghiêm trọng: Đánh nhau gây thương tích; trộm cắp hoặc cố ý phá hoại tài sản giá trị lớn; tung tin bịa đặt bôi nhọ uy tín Trung tâm trên mạng xã hội; mang chất cấm hoặc vũ khí vào cơ sở đào tạo."
        ],
        "source_docs": ["13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md"]
    },
    {
        "id": "GT-060",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Một học viên có buổi học tiếp theo vào ngày Thứ Tư, nhưng đến 10h00 sáng Thứ Tư mới bấm nộp bài tập về nhà của buổi trước và bài làm được chấm đạt 8.0 điểm. Hỏi điểm số thực tế được ghi nhận trên hệ thống của bài đó là bao nhiêu? Nếu đến 08h00 sáng Thứ Năm mới nộp thì sao?",
        "ground_truth": "Hạn chót nộp bài của buổi học ngày Thứ Tư là 23h59 ngày Thứ Ba. Khi nộp lúc 10h00 sáng Thứ Tư (muộn khoảng 10 tiếng, tức dưới 24 giờ), học viên bị trừ 20% điểm nên điểm thực tế ghi nhận là 8.0 x 80% = 6.4 điểm. Nếu đến 08h00 sáng Thứ Năm mới nộp (muộn hơn 32 tiếng, tức từ 24 giờ trở lên), cổng tính điểm đã khóa nên bài tập đó bị ghi nhận 0 điểm.",
        "contexts": [
            "Thời hạn nộp bài bắt buộc: Toàn bộ bài tập về nhà của buổi học trước phải được hoàn thành và bấm nộp (Submit) trên hệ thống LMS trước 23h59 ngày hôm trước của buổi học kế tiếp.",
            "Nộp muộn dưới 24 giờ sau hạn chót (< 24 giờ): Hệ thống vẫn cho phép nộp bài nhưng tự động trừ 20% tổng số điểm đạt được của bài tập đó. Nộp muộn từ 24 giờ trở lên sau hạn chót (>= 24 giờ): Hệ thống tự động khóa cổng tính điểm, ghi nhận 0 điểm cho bài tập đó."
        ],
        "source_docs": ["15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md"]
    },
    {
        "id": "GT-061",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Hệ thống Lộ trình Học Cá nhân hóa (tungtung-recommendation) kết hợp những thuật toán/mô hình nào và mỗi thuật toán đảm nhận vai trò gì?",
        "ground_truth": "Hệ thống kết hợp 3 mô hình: (1) XGBoost Regressor dùng để dự đoán điểm Band Score hiện tại (predicted_band) dựa trên điểm 3 bài thi gần nhất và tỷ lệ chuyên cần; (2) Thuật toán phân cụm K-Means dùng để phân tích lỗi sai và phát hiện dạng câu hỏi học viên yếu nhất; (3) Google Gemini Flash dùng để tổng hợp dữ liệu và sinh lời khuyên, lộ trình chặng cùng danh sách nhiệm vụ học tập hàng ngày.",
        "contexts": [
            "Hệ thống TungTung tích hợp dịch vụ trí tuệ nhân tạo tungtung-recommendation kết hợp mô hình học máy XGBoost Regressor (dự đoán điểm Band Score hiện tại predicted_band), thuật toán phân cụm K-Means (phát hiện dạng câu hỏi yếu nhất) và Google Gemini Flash."
        ],
        "source_docs": ["16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md"]
    },
    {
        "id": "GT-062",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Thuật toán Flashcard FSRS dựa trên hai biến số toán học nào của trí nhớ và sự khác biệt khi người học bấm nút 'Hard' so với nút 'Easy' là gì?",
        "ground_truth": "Thuật toán FSRS dựa trên 2 biến số: Độ ổn định trí nhớ (Stability - S) và Độ khó của thẻ từ (Difficulty - D). Khi bấm 'Hard' (Rating 2 - nhớ mang máng), khoảng cách đến lần ôn tiếp theo chỉ tăng nhẹ và độ khó D của thẻ tăng lên. Ngược lại, khi bấm 'Easy' (Rating 4 - nhớ cực dễ), khoảng cách ôn tập được kéo dài vượt bậc và độ ổn định trí nhớ S tăng mạnh.",
        "contexts": [
            "Cổng Học viên TungTung tích hợp thuật toán lặp lại ngắt quãng hiện đại FSRS (Free Spaced Repetition Scheduler) giúp tối ưu hóa trí nhớ dài hạn dựa trên 2 biến số: Độ ổn định trí nhớ (Stability - S) và Độ khó của thẻ từ (Difficulty - D).",
            "Hard (Nhớ mang máng, mất nhiều thời gian - Rating 2): Khoảng cách ôn tập tăng nhẹ, độ khó D tăng... Easy (Nhớ ngay lập tức, cực kỳ dễ - Rating 4): Khoảng cách ôn tập kéo dài vượt bậc, độ ổn định S tăng mạnh."
        ],
        "source_docs": ["16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md"]
    },
    {
        "id": "GT-063",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Nếu một học viên mặc áo ba lỗ và đi dép lê không quai hậu đến lớp học lần đầu tiên và tái phạm vào buổi học hôm sau thì bộ phận Giáo vụ sẽ xử lý như thế nào?",
        "ground_truth": "Áo ba lỗ và dép lê không quai hậu thuộc danh mục trang phục bị nghiêm cấm. Ở lần vi phạm đầu tiên, học viên sẽ bị bộ phận Giáo vụ nhắc nhở trực tiếp (Mức độ 1). Khi tái phạm từ lần thứ 2 trở đi vào buổi học hôm sau, bộ phận Giáo vụ có quyền từ chối không cho học viên vào lớp học.",
        "contexts": [
            "Các trang phục bị nghiêm cấm: Áo ba lỗ, áo sát nách khoét sâu, trang phục xuyên thấu phản cảm, quần đùi ngắn trên đùi (quần shorts thể thao quá ngắn), dép lê không quai hậu. Chế tài: Nhắc nhở lần đầu; từ lần vi phạm thứ 2 trở đi, bộ phận Giáo vụ có quyền từ chối cho vào lớp học."
        ],
        "source_docs": ["13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md"]
    },
    {
        "id": "GT-064",
        "category": "business",
        "topic_group": "classroom_rules_attendance",
        "query_type": "multi_hop",
        "question": "Bốn trạng thái điểm danh chuẩn trong bảng attendance_records trên hệ thống là gì và khi nào bộ phận Giáo vụ (OFFICE_ADMIN) phải liên hệ trực tiếp với phụ huynh?",
        "ground_truth": "Bốn trạng thái điểm danh chuẩn trong bảng attendance_records là: PRESENT (Có mặt đúng giờ), LATE (Đi muộn hợp lệ <= 15 phút), ABSENT_EXCUSED (Vắng có phép báo trước >= 4 tiếng), và ABSENT_UNEXCUSED (Vắng không phép hoặc trễ > 15 phút). Bộ phận Giáo vụ sẽ liên hệ trực tiếp với học viên và phụ huynh khi học viên vắng không phép quá 02 buổi liên tiếp (hoặc khi bị cảnh cáo Mức độ 2 do vắng không phép 03 buổi liên tiếp).",
        "contexts": [
            "Trạng thái điểm danh trên hệ thống được ghi nhận vào bảng attendance_records với 4 trạng thái chuẩn: PRESENT (Có mặt đúng giờ), LATE (Đi muộn hợp lệ), ABSENT_EXCUSED (Vắng có phép), ABSENT_UNEXCUSED (Vắng không phép).",
            "Nếu học viên vắng không phép quá 02 buổi liên tiếp, bộ phận Giáo vụ (OFFICE_ADMIN) sẽ lập tức liên hệ trực tiếp với học viên và phụ huynh để cảnh báo."
        ],
        "source_docs": ["14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md"]
    },

    # ==================== NHÓM 5: CẨM NANG CHIẾN THUẬT IELTS (16 CÂU: 8 FACT, 8 MULTI-HOP) ====================
    {
        "id": "GT-065",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Quy tắc phân bổ thời gian vàng 60 phút cho 3 bài đọc (Passage 1, Passage 2, Passage 3) trong IELTS Academic Reading là bao nhiêu phút mỗi bài?",
        "ground_truth": "Quy tắc phân bổ thời gian vàng cho 3 bài đọc IELTS Reading (60 phút) là 15 – 20 – 25: tối đa 15 phút cho Passage 1, khoảng 20 phút cho Passage 2 và khoảng 25 phút cho Passage 3.",
        "contexts": [
            "Quy tắc phân bổ thời gian vàng (15 – 20 – 25): Passage 1 (Dễ nhất): Tối đa 15 phút (mục tiêu đúng 12–13/13 câu). Passage 2 (Trung bình): Khoảng 20 phút (mục tiêu đúng 10–12/13 câu). Passage 3 (Khó nhất, nhiều từ học thuật trừu tượng): Khoảng 25 phút."
        ],
        "source_docs": ["17_chien_thuat_ielts_reading_skimming_scanning.md"]
    },
    {
        "id": "GT-066",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Trong kỹ thuật Scanning của IELTS Reading, 3 nhóm Từ khóa Độc nhất (Unique Keywords) được ưu tiên lựa chọn theo thứ tự nào?",
        "ground_truth": "Thứ tự ưu tiên chọn Từ khóa Độc nhất khi Scanning là: (1) Con số, năm tháng, tỷ lệ phần trăm (1998, 75%); (2) Tên riêng viết hoa (Dr. Watson, UNESCO); (3) Thuật ngữ khoa học chuyên ngành khó bị paraphrase (photosynthesis, cardiovascular).",
        "contexts": [
            "Cách chọn Từ khóa Độc nhất (Unique Keywords) để Scan: Ưu tiên số 1: Con số, năm tháng, tỷ lệ phần trăm (1998, 75%, 2.5 billion). Ưu tiên số 2: Tên riêng viết hoa (Dr. Watson, UNESCO, Antarctica). Ưu tiên số 3: Thuật ngữ khoa học chuyên ngành không thể paraphrase (photosynthesis, cardiovascular)."
        ],
        "source_docs": ["17_chien_thuat_ielts_reading_skimming_scanning.md"]
    },
    {
        "id": "GT-067",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Trong IELTS Listening, những cụm từ nối nào báo hiệu người nói sắp tự sửa lại thông tin đã nói trước đó (Self-Correction Trap)?",
        "ground_truth": "Các cụm từ tín hiệu báo hiệu người nói tự sửa lỗi (Self-Correction Trap) bao gồm: Oh wait, Actually, Sorry I meant..., On second thought, No hold on.",
        "contexts": [
            "Bẫy 1 – Tự sửa lỗi thông tin (Self-Correction Trap): Người nói đưa ra một thông tin (giờ giấc, giá tiền, số điện thoại) nhưng ngay sau đó phủ định và sửa lại bằng các cụm từ: Oh wait, Actually, Sorry I meant..., On second thought, No hold on."
        ],
        "source_docs": ["18_chien_thuat_ielts_listening_common_traps.md"]
    },
    {
        "id": "GT-068",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Trong phương pháp PPF cho IELTS Speaking Part 2 (2 phút độc thoại), thời gian gợi ý cho từng phần Mở bài, Past, Present và Future là bao nhiêu giây?",
        "ground_truth": "Thời gian phân bổ chuẩn trong 2 phút Speaking Part 2 theo phương pháp PPF là: Mở bài 10–15 giây, mốc Quá khứ (PAST) 40 giây, mốc Hiện tại (PRESENT) 40 giây, và mốc Tương lai (FUTURE) 25–30 giây.",
        "contexts": [
            "Mở bài (10–15 giây): Giới thiệu đối tượng trong Cue Card... Mốc Quá khứ – PAST (40 giây): Kể lại bối cảnh bắt đầu... Mốc Hiện tại – PRESENT (40 giây): Mô tả chi tiết đặc điểm, vai trò... Mốc Tương lai – FUTURE (25–30 giây): Nêu dự định, mong muốn hoặc bài học rút ra."
        ],
        "source_docs": ["19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md"]
    },
    {
        "id": "GT-069",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Viết tắt của công thức A.R.E.A dùng để trả lời câu hỏi thảo luận trong IELTS Speaking Part 3 gồm những bước nào?",
        "ground_truth": "Công thức A.R.E.A gồm 4 bước: A – Answer (Trả lời trực tiếp quan điểm), R – Reason (Giải thích nguyên nhân), E – Example (Đưa ra ví dụ thực tế mang tính xã hội), và A – Alternative / Opposite (Mở rộng góc nhìn phản biện hoặc chiều ngược lại).",
        "contexts": [
            "A – Answer: Trả lời trực tiếp quan điểm vào trọng tâm câu hỏi. R – Reason: Giải thích nguyên nhân tại sao lại như vậy. E – Example: Đưa ra một ví dụ thực tế mang tính xã hội hoặc xu hướng chung. A – Alternative / Opposite: Mở rộng góc nhìn phản biện hoặc giả định chiều ngược lại."
        ],
        "source_docs": ["19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md"]
    },
    {
        "id": "GT-070",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Nếu bài viết IELTS Writing Task 1 bị thiếu đoạn Tổng quan (Overview) thì điểm tiêu chí Task Achievement (TA) bị giới hạn như thế nào?",
        "ground_truth": "Nếu bài viết IELTS Writing Task 1 không có đoạn Overview (Tổng quan), điểm tiêu chí Task Achievement (TA) sẽ không thể vượt quá band 5.0.",
        "contexts": [
            "Ở Task 1: Phải có đoạn Overview (Tổng quan) nêu bật xu hướng chính và cực trị (cao nhất/thấp nhất) mà không đưa số liệu cụ thể vào Overview; phần Body phải có số liệu dẫn chứng và so sánh đối chiếu. (Nếu thiếu Overview, điểm TA không thể vượt quá 5.0)."
        ],
        "source_docs": ["20_chien_thuat_ielts_writing_task1_task2_rubric.md"]
    },
    {
        "id": "GT-071",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Trong chủ đề Technology & Digital Era của IELTS Writing Task 2, cụm collocation học thuật nào mang ý nghĩa 'thu hẹp khoảng cách công nghệ/khoảng cách số'?",
        "ground_truth": "Cụm collocation học thuật mang ý nghĩa 'thu hẹp khoảng cách số / khoảng cách công nghệ' (giữa thành thị và nông thôn, giàu và nghèo) là 'bridge the digital divide'.",
        "contexts": [
            "Bridge the digital divide: Thu hẹp khoảng cách số (giữa thành thị và nông thôn, giàu và nghèo)."
        ],
        "source_docs": ["21_cam_nang_collocations_academic_vocabulary_ielts.md"]
    },
    {
        "id": "GT-072",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "fact_retrieval",
        "question": "Quy tắc bắt buộc về vị trí của từ phủ định 'not' khi viết câu đảo ngữ điều kiện trong tiếng Anh là gì?",
        "ground_truth": "Trong câu đảo ngữ điều kiện, tuyệt đối không dùng dạng viết tắt (Shouldn't, Weren't, Hadn't) ở đầu câu; từ phủ định 'not' bắt buộc phải đứng ngay sau chủ ngữ (ví dụ: Had I not helped you...).",
        "contexts": [
            "Tuyệt đối không dùng dạng viết tắt phủ định (Shouldn't, Weren't, Hadn't) đứng đầu câu. Quy tắc chuẩn: Từ phủ định 'not' bắt buộc phải đứng ngay sau chủ ngữ. Sai: Hadn't I helped you, you would have failed. Đúng: Had I not helped you, you would have failed."
        ],
        "source_docs": ["22_cam_nang_ngu_phap_dao_ngu_va_cau_truc_nang_cao.md"]
    },
    {
        "id": "GT-073",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "Phân biệt sự khác nhau về mục đích, cách thực hiện và dạng bài áp dụng giữa kỹ thuật Skimming và kỹ thuật Scanning trong IELTS Reading?",
        "ground_truth": "Skimming là đọc lướt nhanh (tiêu đề, câu đầu và câu cuối mỗi đoạn, từ nối chuyển hướng) trong 2–3 phút để nắm ý chính toàn đoạn, áp dụng chủ đạo cho dạng bài Matching Headings. Ngược lại, Scanning là quét mắt tìm từ khóa độc nhất (con số, tên riêng viết hoa, thuật ngữ khoa học) trong dưới 5 giây mà không cần đọc toàn bài, sau đó đọc kỹ 1 câu trước và 1 câu sau để giải dạng bài True/False/Not Given hoặc Matching Information.",
        "contexts": [
            "Kỹ thuật Skimming (Đọc lướt lấy ý chính): Mục đích: Nắm bắt chủ đề tổng quát, bố cục đoạn văn và thái độ của tác giả... Đọc câu đầu tiên (Topic Sentence) và câu cuối cùng (Concluding Sentence) của mỗi đoạn văn... Ứng dụng: Là kỹ năng chủ đạo để giải quyết dạng bài Matching Headings.",
            "Kỹ thuật Scanning (Đọc quét tìm thông tin chi tiết): Mục đích: Định vị chính xác câu văn chứa thông tin trả lời trong vòng dưới 5 giây/từ khóa... Ứng dụng: Kết hợp Scanning và đọc kỹ ngữ cảnh (Close Reading 1 câu trước + 1 câu sau) để giải dạng True / False / Not Given."
        ],
        "source_docs": ["17_chien_thuat_ielts_reading_skimming_scanning.md"]
    },
    {
        "id": "GT-074",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "So sánh yêu cầu độ dài tối thiểu, thời gian khuyến nghị, trọng số điểm và tiêu chí chấm thứ nhất giữa IELTS Writing Task 1 và IELTS Writing Task 2?",
        "ground_truth": "Writing Task 1 yêu cầu viết tối thiểu 150 từ trong 20 phút, chiếm 1/3 tổng điểm Writing và chấm tiêu chí thứ nhất là Task Achievement (TA - yêu cầu có đoạn Overview nêu xu hướng chính và dẫn chứng số liệu). Trong khi đó, Writing Task 2 yêu cầu viết tối thiểu 250 từ trong 40 phút, chiếm 2/3 tổng điểm Writing và chấm tiêu chí thứ nhất là Task Response (TR - yêu cầu trả lời đủ mọi vế đề bài và giữ lập trường nhất quán trong cấu trúc 4 đoạn chuẩn).",
        "contexts": [
            "Writing Task 1 (Chiếm 1/3 tổng điểm Writing): Viết báo cáo mô tả biểu đồ với độ dài tối thiểu 150 từ trong thời gian khuyến nghị 20 phút. Writing Task 2 (Chiếm 2/3 tổng điểm Writing): Viết bài luận nghị luận học thuật với độ dài tối thiểu 250 từ trong thời gian khuyến nghị 40 phút.",
            "Task Achievement (TA - cho Task 1) / Task Response (TR - cho Task 2): Ở Task 1: Phải có đoạn Overview (Tổng quan)... Ở Task 2: Trả lời trọn vẹn mọi vế của đề bài, giữ lập trường (Position) nhất quán xuyên suốt bài viết."
        ],
        "source_docs": ["20_chien_thuat_ielts_writing_task1_task2_rubric.md"]
    },
    {
        "id": "GT-075",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "Làm thế nào để chuyển 3 câu điều kiện loại 1, loại 2 (động từ thường) và loại 3 sang cấu trúc đảo ngữ nâng cao cho bài thi IELTS Writing?",
        "ground_truth": "Nguyên tắc chung là bỏ 'If' và đưa trợ động từ lên trước chủ ngữ: (1) Loại 1 dùng 'Should + S + V-bare' (động từ luôn nguyên thể kể cả ngôi thứ 3 số ít, ví dụ: Should she call...); (2) Loại 2 với động từ thường dùng 'Were + S + to + V-bare, S + would/could + V-bare' (ví dụ: Were the government to invest...); (3) Loại 3 dùng 'Had + S + V3/ed, S + would/could + have + V3/ed' (ví dụ: Had the authorities taken action...).",
        "contexts": [
            "Đảo ngữ Câu điều kiện Loại 1: Công thức đảo ngữ: Should + S + V-bare, S + will/can/should + V-bare. Đảo ngữ Câu điều kiện Loại 2: Trường hợp động từ thường: Were + S + to + V-bare, S + would/could + V-bare. Đảo ngữ Câu điều kiện Loại 3: Công thức đảo ngữ: Had + S + V3/ed, S + would/could + have + V3/ed."
        ],
        "source_docs": ["22_cam_nang_ngu_phap_dao_ngu_va_cau_truc_nang_cao.md"]
    },
    {
        "id": "GT-076",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "Khi viết một bài luận IELTS Writing Task 2 về chủ đề Chính phủ cần đầu tư cho môi trường và giáo dục, thí sinh có thể kết hợp những cụm Academic Collocations nào từ cẩm nang của TungTung?",
        "ground_truth": "Thí sinh có thể kết hợp các cụm collocations: Chính phủ nên 'allocate financial resources to' (phân bổ nguồn lực tài chính) hoặc cung cấp 'public subsidies' (trợ cấp công cộng) cho 'eco-friendly alternatives' (giải pháp thay thế thân thiện môi trường) và 'impose a green tax on' (đánh thuế môi trường) để tránh 'irreversible damage' (thiệt hại không thể đảo ngược). Trong giáo dục, cần cải tổ 'core curriculum' (chương trình chính khóa) để 'foster critical thinking' (nuôi dưỡng tư duy phản biện) thay vì 'rote learning' (học vẹt).",
        "contexts": [
            "Chủ đề 1: Environment & Climate Change: Minimize/Offset one's carbon footprint; Impose a green tax on; Irreversible damage; Eco-friendly alternatives. Chủ đề 2: Education & Learning: Rote learning; Core curriculum; Tertiary education; Foster critical thinking.",
            "Chủ đề 4: Government & Society: Allocate financial resources to; Alleviate poverty; Social cohesion; Public subsidies."
        ],
        "source_docs": ["21_cam_nang_collocations_academic_vocabulary_ielts.md"]
    },
    {
        "id": "GT-077",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "So sánh bản chất và dấu hiệu nhận biết của Bẫy 1 (Self-Correction Trap) và Bẫy 3 (All Options Mentioned Trap) trong IELTS Listening?",
        "ground_truth": "Bẫy 1 (Self-Correction Trap) thường xuất hiện ở dạng điền từ/số (Section 1), nơi người nói đưa ra thông tin rồi tự phủ định/sửa lại ngay bằng các từ nối 'Oh wait, Actually, Sorry I meant'. Trong khi đó, Bẫy 3 (All Options Mentioned Trap) xuất hiện phổ biến ở dạng Multiple Choice hoặc Matching (Section 3), nơi băng nghe nhắc đến tất cả các lựa chọn A, B, C nhưng gán các từ chỉ quá khứ bị loại bỏ ('At first, Initially, used to') cho đáp án nhiễu và dùng các cụm chốt quyết định ('In the end, Finally, settled on') cho đáp án đúng.",
        "contexts": [
            "Bẫy 1 – Tự sửa lỗi thông tin (Self-Correction Trap): Người nói đưa ra một thông tin (giờ giấc, giá tiền, số điện thoại) nhưng ngay sau đó phủ định và sửa lại bằng các cụm từ: Oh wait, Actually, Sorry I meant..., On second thought, No hold on.",
            "Bẫy 3 – Nhắc đến tất cả các lựa chọn (All Options Mentioned Trap): Ở dạng bài Multiple Choice, người nói sẽ lần lượt nhắc tới cả 3 phương án A, B, C nhưng dùng từ chỉ quá khứ/bác bỏ (At first, Initially, used to) cho 2 phương án nhiễu, và dùng từ chốt quyết định (In the end, Finally, settled on) cho đáp án đúng."
        ],
        "source_docs": ["18_chien_thuat_ielts_listening_common_traps.md"]
    },
    {
        "id": "GT-078",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "Những tiêu chí chấm điểm nào là điểm chung giữa hai kỹ năng sản sinh ngôn ngữ (IELTS Speaking và IELTS Writing) và những tiêu chí nào là đặc thù riêng của từng kỹ năng?",
        "ground_truth": "Cả IELTS Speaking và IELTS Writing đều được chấm theo 4 tiêu chí (mỗi tiêu chí 25%) và có chung 2 tiêu chí: Lexical Resource (LR - Vốn từ vựng, collocations) và Grammatical Range and Accuracy (GRA - Độ đa dạng và chính xác ngữ pháp). Hai tiêu chí đặc thù của Speaking là Fluency and Coherence (FC - Độ trôi chảy và mạch lạc khi nói) và Pronunciation (P - Phát âm IPA, trọng âm, ngữ điệu). Hai tiêu chí đặc thù của Writing là Task Achievement/Task Response (TA/TR - Mức độ hoàn thành yêu cầu đề bài) và Coherence and Cohesion (CC - Mạch lạc và liên kết đoạn văn viết).",
        "contexts": [
            "Bốn (04) Tiêu chí Chấm điểm IELTS Speaking (Mỗi tiêu chí chiếm 25%): 1. Fluency and Coherence (FC)... 2. Lexical Resource (LR)... 3. Grammatical Range and Accuracy (GRA)... 4. Pronunciation (P).",
            "Bốn (04) Tiêu chí Chấm điểm IELTS Writing (Mỗi tiêu chí 25%): 1. Task Achievement (TA - cho Task 1) / Task Response (TR - cho Task 2)... 2. Coherence and Cohesion (CC)... 3. Lexical Resource (LR)... 4. Grammatical Range and Accuracy (GRA)."
        ],
        "source_docs": ["19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md", "20_chien_thuat_ielts_writing_task1_task2_rubric.md"]
    },
    {
        "id": "GT-079",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "Trong dạng bài True / False / Not Given của IELTS Reading, thí sinh cần căn cứ vào đâu để phân biệt chính xác giữa đáp án FALSE và đáp án NOT GIVEN?",
        "ground_truth": "Sau khi dùng kỹ thuật Scanning để định vị vùng thông tin và đọc kỹ ngữ cảnh, thí sinh chọn FALSE khi thông tin trong câu hỏi mâu thuẫn hoặc trái ngược trực tiếp với nội dung được viết trong bài đọc. Ngược lại, thí sinh chọn NOT GIVEN khi bài đọc hoàn toàn không đề cập hoặc không cung cấp đủ dữ kiện để kết luận câu hỏi đó đúng hay sai (thí sinh tuyệt đối không được tự suy diễn bằng kiến thức cá nhân).",
        "contexts": [
            "Chọn TRUE: Khi câu hỏi diễn đạt lại (paraphrase) hoàn toàn trùng khớp ý với bài đọc. Chọn FALSE: Khi thông tin trong câu hỏi mâu thuẫn hoặc trái ngược trực tiếp với bài đọc. Chọn NOT GIVEN: Khi bài đọc không đề cập hoặc không có đủ cơ sở dữ liệu để khẳng định đúng hay sai (tuyệt đối không tự suy diễn bằng kiến thức bên ngoài)."
        ],
        "source_docs": ["17_chien_thuat_ielts_reading_skimming_scanning.md"]
    },
    {
        "id": "GT-080",
        "category": "learning",
        "topic_group": "ielts_strategy_handbook",
        "query_type": "multi_hop",
        "question": "Làm thế nào để kết hợp cấu trúc đảo ngữ điều kiện loại 2 và các Academic Collocations chủ đề Môi trường vào bước 'Alternative / Opposite' (chữ A cuối trong công thức A.R.E.A) khi trả lời IELTS Speaking Part 3?",
        "ground_truth": "Ở bước Alternative/Opposite trong công thức A.R.E.A của Speaking Part 3, thí sinh cần đưa ra giả định chiều ngược lại. Thí sinh có thể dùng đảo ngữ điều kiện loại 2 ('Were + S + to + V-bare' hoặc 'Were it not for + Noun') kết hợp với các collocations chủ đề Môi trường như 'impose a green tax on', 'eco-friendly alternatives', 'irreversible damage'. Ví dụ: 'Conversely, were governments not to impose green taxes on fossil fuel companies or promote eco-friendly alternatives, we would inflict irreversible damage on ecosystems.'",
        "contexts": [
            "A – Alternative / Opposite: Mở rộng góc nhìn phản biện hoặc giả định chiều ngược lại (Conversely, without such policies, society would face...).",
            "Impose a green tax on: Đánh thuế bảo vệ môi trường lên các doanh nghiệp gây ô nhiễm... Irreversible damage: Thiệt hại nghiêm trọng không thể đảo ngược hoặc phục hồi... Eco-friendly alternatives: Các giải pháp thay thế thân thiện với môi trường.",
            "Đảo ngữ Câu điều kiện Loại 2: Trường hợp động từ thường: Were + S + to + V-bare, S + would/could + V-bare... Từ phủ định 'not' bắt buộc phải đứng ngay sau chủ ngữ."
        ],
        "source_docs": ["19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md", "21_cam_nang_collocations_academic_vocabulary_ielts.md", "22_cam_nang_ngu_phap_dao_ngu_va_cau_truc_nang_cao.md"]
    }
]

benchmark_path = os.path.join(DATA_DIR, "benchmark_testset_80.json")
with open(benchmark_path, "w", encoding="utf-8") as f:
    json.dump({
        "dataset_name": "TungTung RAG Ground-Truth Evaluation Benchmark",
        "version": "1.0.0",
        "created_at": "2026-10-26",
        "total_questions": len(BENCHMARK_80),
        "total_documents": len(DOCUMENTS),
        "distribution": {
            "by_query_type": {
                "fact_retrieval": sum(1 for q in BENCHMARK_80 if q["query_type"] == "fact_retrieval"),
                "multi_hop": sum(1 for q in BENCHMARK_80 if q["query_type"] == "multi_hop")
            },
            "by_topic_group": {
                "academic_regulations": sum(1 for q in BENCHMARK_80 if q["topic_group"] == "academic_regulations"),
                "tuition_and_policies": sum(1 for q in BENCHMARK_80 if q["topic_group"] == "tuition_and_policies"),
                "ielts_courses_roadmap": sum(1 for q in BENCHMARK_80 if q["topic_group"] == "ielts_courses_roadmap"),
                "classroom_rules_attendance": sum(1 for q in BENCHMARK_80 if q["topic_group"] == "classroom_rules_attendance"),
                "ielts_strategy_handbook": sum(1 for q in BENCHMARK_80 if q["topic_group"] == "ielts_strategy_handbook")
            }
        },
        "items": BENCHMARK_80
    }, f, ensure_ascii=False, indent=2)

print(f"Saved {len(BENCHMARK_80)} Ground-Truth Q&A items to {benchmark_path}")

