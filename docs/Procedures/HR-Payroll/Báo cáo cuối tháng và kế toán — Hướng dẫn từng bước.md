# Báo cáo cuối tháng và kế toán — Hướng dẫn từng bước trên Odoo

Bản tiếng Việt của *Month-end Statements and Accounting — Step-by-step Guide.md*. Sau khi bảng lương của tháng được
duyệt: các báo cáo về bảo hiểm xã hội, thuế TNCN, công đoàn và làm thêm giờ, và việc kiểm tra kế toán. Các khái niệm được
giải thích trong *Hệ thống nhân sự và tiền lương — Cách hoạt động*. Tên menu và nút ghi đúng như trên giao diện tiếng
Việt; các màn hình lương và báo cáo kế toán của OCA hiện **tên tiếng Anh**, hướng dẫn ghi đúng như trên màn hình. Ứng
dụng kế toán hiện tên **Hóa đơn**.

**Ai làm:** kế toán (vai trò lương *Reader*, có quyền kế toán) và nhân viên tính lương (vai trò *Cán bộ*).

**Nguyên tắc:** báo cáo đọc **các phiếu lương đã duyệt và đã chi trả** đúng như lúc được duyệt. Không tính lại gì, nên báo
cáo luôn khớp với số đã trả. Một tháng chỉ có trong báo cáo khi bảng lương của tháng đó đã được duyệt.

---

## 1. Lập báo cáo

1. *Bảng lương → Monthly Inputs → Statements* → **Mới**.
2. **Kind** (loại báo cáo, bảng dưới), **Date From** (ngày đầu một tháng) và **Date To** (ngày cuối một tháng: cùng
   tháng, một quý, hoặc cả năm).
3. **Generate**.
4. **Lines** mở danh sách các dòng. Để lưu hoặc gửi: chọn tất cả → *Tác vụ* (⚙) → **Xuất** → chọn các cột → Excel.
5. Khi đã nộp: **Done**. Báo cáo đã xong không sửa được; người có quyền *Quản lý* có thể đưa về nháp (**Back to Draft**).

Lập lại (khi còn nháp) sẽ thay toàn bộ các dòng: dùng khi có một bảng lương ngoài kỳ (*Off-cycle*) vừa được duyệt.

| Loại (*Kind*) | Mỗi dòng là | Nội dung | Dùng cho |
|---|---|---|---|
| **SI contributions** (đóng bảo hiểm) | Một phiếu lương có đóng bảo hiểm | Mức đóng BHXH, mức đóng BHTN; phần người lao động đóng BHXH, BHYT, BHTN; phần công ty đóng hưu trí, ốm đau thai sản, tai nạn lao động, BHYT, BHTN; kinh phí công đoàn; đoàn phí | Đối chiếu thông báo hằng tháng của cơ quan BHXH trước khi nộp; đối chiếu 33831, 33841, 33861 |
| **SI changes** (biến động bảo hiểm) | Một nhân viên có thay đổi bảo hiểm so với tháng trước | *Joins* (tăng), *Leaves* (giảm), *Long absence* (nghỉ dài: không đóng trong tháng vì nghỉ không lương từ 14 ngày làm việc trở lên), *Returns* (đi làm lại), *SI base change* (đổi mức đóng), có ngày và mức đóng | Báo tăng, giảm lao động với cơ quan BHXH |
| **PIT for a period** (thuế TNCN theo kỳ) | Một phiếu lương | Thu nhập, thu nhập miễn thuế, bảo hiểm, giảm trừ gia cảnh, số người phụ thuộc, thu nhập tính thuế, thuế TNCN, cách tính (*Progressive* lũy tiến, *Flat* toàn phần, *Not withheld* không khấu trừ) | Tờ khai thuế TNCN tháng hoặc quý. Làm việc thời vụ được ghi *Not withheld* |
| **Annual PIT finalisation** (quyết toán thuế TNCN năm) | Một nhân viên | Số tổng cả năm, gồm cả **Opening Data** (số liệu đầu kỳ) của các tháng trả lương trước khi dùng hệ thống lương mới | Quyết toán cuối năm |
| **OT schedule** (bảng làm thêm giờ) | Một nhân viên và một tháng | Số giờ làm thêm theo loại, tiền làm thêm giờ, phần làm thêm giờ được miễn thuế | Sổ theo dõi làm thêm giờ; báo cáo cơ quan lao động khi vượt 200 giờ một năm |
| **Union fee and dues** (kinh phí và đoàn phí công đoàn) | Một phiếu lương | Kinh phí công đoàn công ty đóng (2% mức đóng BHXH) và đoàn phí của đoàn viên | Nộp kinh phí công đoàn |

**SI changes so sánh với tháng trước trong hệ thống lương mới.** Với tháng 11/2026, tháng đầu tiên, báo cáo ghi các hợp
đồng lao động là *Joins* và không ghi những người thôi đóng bảo hiểm vì chuyển sang làm việc thời vụ: lập danh sách những
người này từ danh sách đóng bảo hiểm cũ. Từ tháng 12, báo cáo so sánh hai tháng đều trong hệ thống lương mới.

---

## 2. Số liệu đầu kỳ (mỗi năm một lần, trước báo cáo cả năm)

Cho các tháng trong năm đã trả lương trước khi dùng hệ thống lương mới (tháng 1–10/2026):

1. *Bảng lương → Monthly Inputs → Opening Data* → **Mới**, mỗi nhân viên một bản ghi cho mỗi năm.
2. **Year** (năm), **Months** (số tháng trả lương ngoài hệ thống mới), và số tổng của các tháng đó: **Income** (thu
   nhập), **Exempt Income** (thu nhập miễn thuế), **Insurance** (bảo hiểm), **Family Deduction** (giảm trừ gia cảnh),
   **Taxable Income** (thu nhập tính thuế), **PIT** (thuế TNCN), **OT Hours** (giờ làm thêm).

Các số này được cộng vào *Annual PIT finalisation* và vào số giờ làm thêm của năm (giới hạn 300 giờ).

---

## 3. Kiểm tra kế toán (kế toán)

### 3.1 Bút toán của bảng lương

Bảng lương → **Journal Entry** (hạch toán khi duyệt, ngày cuối tháng, sổ nhật ký *Payroll*, mã PYRL). Chỉ phiếu lương hợp
đồng lao động, thử việc và đào tạo được hạch toán; làm việc thời vụ thì không.

| Tài khoản | Bên | Nội dung |
|---|---|---|
| 6220 / 6271 / 6421 | Nợ | Tổng lương và phần công ty đóng, theo nhóm chi phí (nhân công trực tiếp / nhân viên phân xưởng / nhân viên quản lý) |
| 3341 | Có | Tổng lương của từng nhân viên |
| 3341 | Nợ | Bảo hiểm, thuế TNCN, đoàn phí, bồi thường của từng nhân viên |
| 33831, 33841, 33861 | Có | BHXH, BHYT, BHTN, phần người lao động và phần công ty |
| 33821 | Có | Kinh phí công đoàn |
| 338212 | Có | Đoàn phí công đoàn |
| 33351 | Có | Thuế TNCN đã khấu trừ |
| 7110 | Có | Tiền bồi thường thiệt hại |

Kiểm tra: bút toán cân; chi phí theo nhóm chi phí đúng như dự kiến; phần công ty đóng khớp với báo cáo *SI
contributions*.

### 3.2 Các khoản chi trả

Khi bấm **Mark Transfers as Paid**, mỗi danh sách chi trả có một bút toán trong sổ nhật ký *Ngân hàng* (BNK1): Nợ 3341 từng
nhân viên, Có tài khoản tiền đang chuyển của ngân hàng (1132 *Khoản chi chưa thanh toán*). Sau đó 3341 của từng nhân viên
được hạch toán được đối trừ về 0. Đối chiếu 1132 với sổ phụ ngân hàng như thường lệ.

Kiểm tra: *Hóa đơn → Báo cáo → OCA accounting reports → Open Items* → **Date At** (ngày sau ngày trả lương) → **Filter
accounts**: 3341 → **View**. Khi đã chi trả, các nhân viên của tháng không còn số dư mở.

### 3.3 Không thuộc phần kế toán của hệ thống lương

- **Làm việc thời vụ**: tiền lương và các khoản chi tiền mặt không được hệ thống lương hạch toán. Kế toán quyết định cách
  ghi sổ.
- **Tạm ứng lương** đã chi ngoài hệ thống lương (trước khi dùng hệ thống mới): ghi sổ như khi đã chi; hệ thống lương chỉ
  trừ lại trên phiếu lương.
- **Các khoản nộp BHXH và công đoàn** cho cơ quan, và **khoản nộp thuế TNCN**: kế toán ghi sổ đối ứng 338x và 33351 như
  thường lệ.
