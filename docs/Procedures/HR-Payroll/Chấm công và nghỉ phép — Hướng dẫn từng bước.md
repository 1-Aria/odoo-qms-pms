# Chấm công và nghỉ phép — Hướng dẫn từng bước trên Odoo

Bản tiếng Việt của *Attendance and Time Off — Step-by-step Guide.md*. Cách đưa thời gian vào Odoo để bảng lương trả
đúng: chấm công, chỉnh sửa chấm công, nghỉ phép, ngày lễ, và kiểm tra cuối tháng. Các khái niệm được giải thích trong
*Hệ thống nhân sự và tiền lương — Cách hoạt động*. Tên menu và nút ghi đúng như trên giao diện tiếng Việt; các trường
mới của hệ thống lương hiện **tên tiếng Anh**, hướng dẫn ghi đúng như trên màn hình.

**Ai làm:** Nhân sự; tổ trưởng cho chỉnh sửa chấm công và nghỉ phép; nhân viên tính lương (vai trò *Cán bộ*) cho kiểm
tra cuối tháng.

**Nguyên tắc:** bảng lương trả thời gian **chỉ từ chấm công và nghỉ phép đã duyệt**. Không gì gõ ở chỗ khác (timesheet,
ghi chú) được trả lương.

---

## 1. Chấm công

1. Nhập dữ liệu máy chấm vân tay như thường lệ, ít nhất mỗi tuần, và **đến hết ngày 14 trước ngày 15** (tạm ứng lương
   dùng số ngày đã làm đến lúc đó).
2. *Chấm công → Quản lý*: giờ vào (**Đăng nhập**) và giờ ra (**Đăng xuất**) của mọi nhân viên theo từng ngày.

Hệ thống xử lý như sau:
- **Giờ vào sớm được tự động chuyển về giờ bắt đầu ca**, khi bản ghi chấm công đã có cả giờ vào và giờ ra: lúc nhập dữ
  liệu, hoặc ở ki-ốt khi nhân viên chấm giờ ra. Ví dụ chấm 07:05 cho ca 07:30 thành 07:30. Giờ chấm thật vẫn được giữ ở
  **Original Check In** (một cột tùy chọn của danh sách). Giờ vào trong ca (đi trễ) thì không bị chuyển. Không ai phải
  chạy *Normalize Attendance* nữa.
- **Đi trễ** đến 5 phút được bỏ qua; trễ hơn thì số phút trễ không được trả lương.
- **Làm thêm giờ** được tính khi nhân viên ở lại quá 48 phút sau giờ hết ca, và khi đó được tính toàn bộ. Làm thêm giờ
  được duyệt tự động khi lưu.
- **Ngày không có giờ ra** không được tính cho đến khi được sửa (mục 2).
- **Ngày công tính theo lịch làm việc của nhân viên** (trường *Thời gian làm việc* trên hợp đồng). Lịch hai ca có
  **Hours per Paid Day** là 8 thì một ngày làm 16 giờ được trả hai ngày công.

Không được: sửa hai mức dung sai (*Chấm công → Cấu hình*: *Thời gian dung sai có lợi cho công ty* 48 phút và *Thời gian
dung sai có lợi cho nhân viên* 5 phút). Sửa hai mức này làm hệ thống tính lại toàn bộ chấm công cũ và mất rất nhiều thời
gian. Cũng không sửa phần *Normalize Attendance Times* (*Early Check-In Window* 1440, ba mục còn lại 0), và luôn để
**Control Corrections** bật (*Chấm công → Cấu hình*, phần *Corrections*).

---

## 2. Chỉnh sửa chấm công

Mọi bản ghi chấm công thêm hoặc sửa bằng tay là một chỉnh sửa: quên chấm công, cúp điện, máy chấm công hỏng, làm việc
bên ngoài xưởng (giao hàng, đi công việc), làm thêm giờ không được đồng ý.

1. *Chấm công → Quản lý* → ngày của nhân viên → **Mới** (ngày bị thiếu) hoặc mở bản ghi chấm công (giờ sai).
2. **Đăng nhập**, **Đăng xuất**: giờ thật.
3. **Correction Reason** (lý do chỉnh sửa): vì sao (ví dụ *Quên chấm công*, *Cúp điện, không chấm công được*, *Đi giao
   hàng*, *Tăng ca không được duyệt*). Bắt buộc với mọi chỉnh sửa, kể cả chỉnh sửa nhỏ: Odoo không cho lưu chỉnh sửa
   không có lý do.
4. **Lưu**.

Odoo đánh dấu mọi bản ghi chấm công thêm hoặc sửa bằng tay là **Changed by Hand** (một cột tùy chọn của danh sách), bất
kể lý do ghi gì. Không ai bỏ được dấu này. Dữ liệu nhập từ máy chấm công và chấm ở ki-ốt không bị đánh dấu.

Ngày bị thiếu thêm bằng **Mới** được xử lý như dữ liệu nhập: giờ vào sớm được chuyển về giờ bắt đầu ca. Giờ sửa trên
một bản ghi chấm công đã có thì được giữ đúng như đã gõ.

Phải thấy, sau khi tính lương tháng: kiểm tra *Attendance corrected by hand* trên phiếu lương, liệt kê các ngày và lý do
cho người rà soát.

Xem mọi chỉnh sửa trong tháng: *Chấm công → Quản lý*, bộ lọc **Changed by Hand**.

Xóa: chỉ người có quyền *Quản trị viên* chấm công mới xóa được bản ghi chấm công. Bản ghi sai thì sửa (giờ và lý do),
không xóa. Tháng đã khóa thì không sửa được gì (mục 6).

Làm thêm giờ không được đồng ý: sửa giờ ra về giờ hết ca, lý do *Tăng ca không được duyệt*. Làm thêm giờ được đồng ý cho
công việc bên ngoài xưởng: thêm số giờ đó thành một bản ghi chấm công sau giờ ra của ngày, lý do *Đi giao hàng*.

---

## 3. Nghỉ phép

1. *Ngày nghỉ → Quản lý → Ngày nghỉ* → **Mới** (hoặc nhân viên tự xin bằng tài khoản của mình): nhân viên, **Loại ngày
   nghỉ**, ngày nghỉ, **Mô tả**.
2. Duyệt đến bước cuối: *Ngày nghỉ → Quản lý → Ngày nghỉ*, bộ lọc *Chờ tôi* (có sẵn khi mở), **Phê duyệt** (và **Xác
   thực** khi cần duyệt lần hai). **Chỉ đơn đã duyệt xong mới được tính.**

| Loại ngày nghỉ | Được trả lương |
|---|---|
| *Ngày nghỉ có lương* (nghỉ phép năm) | Có, theo lương cơ bản (3.700.000 ÷ 26 một ngày). Không áp dụng cho làm việc thời vụ |
| *Không thanh toán* (nghỉ không lương) | Không |
| *Nghỉ ốm* | BHXH trả, không phải công ty, khi loại ngày nghỉ có tích **Paid by social insurance** (*Ngày nghỉ → Cấu hình → Loại ngày nghỉ*) |

Ngày nghỉ mà nhân viên vẫn có chấm công thì được tính là ngày đi làm, không phải ngày nghỉ.

Nghỉ ốm: công ty không trả lương những ngày này; nhân viên nhận trợ cấp từ BHXH thông qua công ty, làm ngoài Odoo. Đính
kèm giấy của bệnh viện vào đơn: đặt loại ngày nghỉ bắt buộc có giấy tờ (*Ngày nghỉ → Cấu hình → Loại ngày nghỉ* → *Nghỉ
ốm* → **Tài liệu liên quan**).

---

## 4. Ngày lễ

1. *Ngày nghỉ → Cấu hình → Ngày lễ* → **Mới** (thêm một dòng trong danh sách).
2. **Tên**, **Ngày bắt đầu** 00:00, **Ngày kết thúc** 23:59 cùng ngày (hoặc của ngày cuối). Để trống **Giờ làm việc**, để
   ngày lễ áp dụng cho mọi lịch làm việc.

Trả lương thế nào: ngày lễ rơi vào ngày làm việc là ngày được trả lương theo lương cơ bản, cho mọi người trừ làm việc thời
vụ. Làm việc vào ngày lễ là làm thêm giờ 300%.

---

## 5. Vào làm và nghỉ việc giữa tháng

- **Vào làm:** ngày bắt đầu hợp đồng; chấm công trước ngày đó không được trả lương.
- **Nghỉ việc:** lưu trữ nhân viên với ngày nghỉ việc (*Nhân viên và hợp đồng*, mục 6); chấm công sau ngày đó không được
  trả lương.

---

## 6. Kiểm tra cuối tháng (nhân viên tính lương)

Trước khi khóa chấm công (hướng dẫn chạy lương, bước 7):

1. *Bảng lương → Monthly Inputs → Payroll Periods* → tháng → **Build Summaries**.
2. **Inputs** → danh sách các bảng tổng hợp. Tìm các số bất thường; mở một bảng tổng hợp để xem chi tiết:

| Trường | Xem gì |
|---|---|
| **Days without check-out** (ngày không có giờ ra) | Phải bằng 0: sửa (mục 2) rồi lập lại |
| **Unexcused Absences** (vắng không lý do) | Ngày theo lịch mà không có chấm công hay nghỉ phép. Thiếu đơn nghỉ, hay mất dữ liệu chấm công? |
| **Late Arrivals** (số lần đi trễ) | Có đúng như dự kiến không? |
| **Days over 12 hours** (ngày làm hơn 12 giờ) | Ngày làm dài: làm hai ca, hay quên chấm giờ ra một ngày? |
| **OT over the daily limit** (làm thêm vượt giới hạn ngày) | Làm thêm giờ vượt giới hạn ngày theo luật |
| **Days corrected by hand** (ngày chỉnh sửa bằng tay) | Các chỉnh sửa trong tháng (lý do ghi trên bản ghi chấm công) |
| **Leave** (nghỉ phép) | Số ngày nghỉ được tính, theo loại |

3. In **Attendance Sign-off** (bảng xác nhận chấm công) nếu tổ trưởng ký xác nhận ngày công của tổ: kỳ lương → *Tác vụ*
   (⚙) → **Export Excel** → mẫu *Attendance Sign-off*.
4. Khi mọi thứ đã đúng: **Close Attendance**. Nhập hết dữ liệu chấm công của tháng trước: khi đã khóa, không thêm (kể
   cả dữ liệu chấm muộn), sửa hay xóa được bản ghi chấm công nào của tháng đó.

Sửa sau khi đã khóa cần người có quyền *Quản lý* (**Reopen Attendance**), rồi **Build Summaries** và **Close Attendance**
lại. Không làm được khi bảng lương của tháng đã duyệt: khi đó thay đổi được đưa vào tháng sau thành một khoản điều chỉnh
(hướng dẫn chạy lương, bước 14).
