# Nhân viên và hợp đồng — Hướng dẫn từng bước trên Odoo

Bản tiếng Việt của *Employees and Contracts — Step-by-step Guide.md*. Tuyển người mới, hợp đồng và các dòng lương cho
từng loại nhân viên, duyệt và in hợp đồng, thay đổi lương, gia hạn và nghỉ việc. Các khái niệm được giải thích trong
*Hệ thống nhân sự và tiền lương — Cách hoạt động*. Tên menu và nút ghi đúng như trên giao diện tiếng Việt; các trường
và nút mới của hệ thống lương và hợp đồng hiện **tên tiếng Anh**, hướng dẫn ghi đúng như trên màn hình.

**Ai làm:** Nhân sự có quyền *Hợp đồng: Quản trị viên* và một quyền lương (duyệt hợp đồng cần cả hai).

---

## 1. Nhân viên mới

1. *Nhân viên* → **Mới**. **Tên nhân viên**, **Phòng ban**, **Vị trí công việc**, **Địa chỉ làm việc** (nhà máy).
2. Tab **Thông tin cá nhân**:
   - **Personal ID No. (CCCD)** (sau *Số hộ chiếu*): 12 chữ số. Đây cũng là số BHXH và mã số thuế.
   - **ID Issue Date** (ngày cấp), **ID Issued By** (nơi cấp, ví dụ *Cục Cảnh sát quản lý hành chính về trật tự xã
     hội*).
   - **Permanent Address** (địa chỉ thường trú).
   - **Ngày sinh**, **Giới tính**.
   - **Tài khoản ngân hàng**: đứng tên chính nhân viên. Bắt buộc với hợp đồng lao động, thử việc và đào tạo.
3. Tab **Bảng lương**: **Minimum Wage Region** (vùng lương tối thiểu) *IV*; **Union Member** nếu là đoàn viên công đoàn;
   **Attendance Mode** (cách tính công) được đặt theo nhóm lương của hợp đồng (xem 2.2).
4. Tab **Relatives**: người phụ thuộc giảm trừ thuế TNCN, với tháng bắt đầu tính và giấy tờ đăng ký.
5. **Lưu**.

Lao động thời vụ cũng cần những thông tin như trên, nhưng CCCD, ngày cấp và địa chỉ chỉ cần để kê khai thu nhập của họ;
thiếu thì lương của họ không bị chặn.

---

## 2. Hợp đồng

### 2.1 Tạo hợp đồng

1. Nhân viên → nút **Hợp đồng** ở đầu màn hình, hoặc *Nhân viên → Hợp đồng* → **Mới**.
2. **Kiểu Hợp đồng**: *Hợp đồng lao động*, *Hợp đồng thử việc*, *Hợp đồng đào tạo* hoặc *Làm việc thời vụ*.
3. **Ngày bắt đầu hợp đồng**; **Ngày kết thúc hợp đồng** (xác định thời hạn: 12 tháng với hợp đồng lao động; làm việc
   thời vụ có thể để trống).
4. **Thời gian làm việc**: lịch ca của nhân viên. Không chọn lịch linh hoạt.
5. **Cấu trúc lương**: *Vietnamese pay — current scheme*.
6. **Workplace** (địa điểm làm việc): tự điền theo địa chỉ làm việc của nhân viên.

### 2.2 Tab Pay Lines — hồ sơ lương

- **Participant Type** (loại đối tượng) tự điền theo loại hợp đồng (ví dụ *Labour contract of 1 month or more*, *Casual
  work without a written contract*). Để nguyên.
- **Pay Group** (nhóm lương): *Worker* (sản xuất), *Production support* (tổ trưởng chuyền, QC chuyền, cơ điện) hoặc
  *Office* (nhân sự, kho, hành chính). Nhóm lương đặt cách tính công của nhân viên: *Worker* và *Production support* →
  *Scans decide time*; *Office* → *Present unless on leave*. **Với nhân viên văn phòng (trừ giám đốc)**, sau khi lưu hợp
  đồng: nhân viên → tab **Bảng lương** → **Attendance Mode** → chọn lại *Scans decide time*. Kiểm tra lại mỗi khi
  một hợp đồng nhóm *Office* được tạo hoặc đổi nhóm lương (cả khi gia hạn).
- **Probation** (thử việc): *No probation* (không thử việc), *Clause in this contract* (điều khoản thử việc trong hợp
  đồng này; khi đó điền **Kết thúc Thử việc** và **Probation Job Category**), hoặc *Separate probation contract* (hợp
  đồng thử việc riêng).
- **Payroll Cost Group** (nhóm chi phí): để trống; nhóm chi phí của phòng ban sẽ được áp dụng. Chỉ tổ trưởng chuyền ở các
  phòng ban sản xuất chọn *Nhân viên phân xưởng*, và giám đốc chọn *Nhân viên quản lý*.

### 2.3 Tab Pay Lines — các dòng lương

Mỗi thành phần lương một dòng, tính từ ngày bắt đầu hợp đồng (**Date From**). Lương cơ bản là một **mã thang lương**
(*Scale Key*), không phải số tiền: hệ thống đọc 3.700.000 từ thang lương, nên khi tăng lương sau này chỉ cần sửa một chỗ.

| Nhân viên | Dòng 1 | Dòng 2 |
|---|---|---|
| Công nhân theo bậc (4,5tr, 5,0tr, 5,5tr, 6,0tr, 6,5tr) | *Lương cơ bản*, **Scale Key** `WORKER`, tích **Part of the scale cell** | *Lương năng suất*, **Scale Key** `Entry`, `S1`, `S2`, `S3` hoặc `S4` |
| Công nhân có tổng lương không theo bậc (ví dụ 4.700.000) | *Lương cơ bản*, `WORKER`, có tích | *Lương năng suất*, **Amount** = tổng lương (4.700.000) |
| Tổ trưởng chuyền (6, 7, 8, 9tr) | *Lương cơ bản*, `SUPPORT`, có tích | *Lương hiệu quả công việc*, **Scale Key** `LEAD-1` … `LEAD-4` |
| Phục vụ sản xuất khác (QC chuyền, cơ điện) | *Lương cơ bản*, `SUPPORT`, có tích | *Lương hiệu quả công việc*, **Amount** = tổng lương |
| Văn phòng (5,0–7,0tr) | *Lương cơ bản*, `OFFICE`, có tích | *Lương hiệu quả công việc*, `OFF-1` … `OFF-5`, hoặc **Amount** = tổng lương |
| Giám đốc | *Lương cơ bản*, `OFFICE`, có tích, **Amount** 7.000.000 | — |
| Học viên (hợp đồng đào tạo, 4,5tr) | *Lương cơ bản*, `WORKER`, có tích | *Phụ cấp đào tạo*, **Amount** 800.000 |
| Lao động thời vụ chỉ hưởng lương sản phẩm | Không có dòng lương | Lương sản phẩm nhập hằng tháng (hướng dẫn chạy lương, bước 4) |

Tổng lương là toàn bộ số tiền hằng tháng; hệ thống trả thành lương cơ bản 3.700.000 + phần còn lại là lương năng suất
hoặc lương hiệu quả công việc. **Review Date** trên dòng lương năng suất: ngày đến hạn xét lại bậc (sau ngày đó, bảng
lương sẽ có cảnh báo).

Phải thấy: **Lương** ở đầu hợp đồng hiện lương cơ bản (3.700.000), không phải tổng lương. Điều này bình thường; bảng lương
đọc các dòng lương.

### 2.4 Tab Contract Document

- **Before Approval** liệt kê những gì còn thiếu để in hợp đồng (CCCD, ngày cấp, địa chỉ, địa điểm làm việc, người đại
  diện công ty …). Phải trống mới duyệt được.
- **Individual Terms** (*Thỏa thuận khác*): những gì chỉ thỏa thuận riêng với nhân viên này. In thành một điều riêng.
- Tab **Training** (hợp đồng đào tạo): hình thức đào tạo, số tháng cam kết làm việc, chi phí đào tạo.

**In → Contract** in bản nháp (có chữ *BẢN NHÁP*) để kiểm tra với nhân viên.

---

## 3. Duyệt, in, ký

1. Một hợp đồng: **Approve**. Nhiều hợp đồng: *Nhân viên → Hợp đồng*, chọn các hợp đồng → *Tác vụ* (⚙) → **Approve
   Contracts**; những hợp đồng không duyệt được sẽ được liệt kê kèm lý do, các hợp đồng còn lại được duyệt.
2. Phải thấy: **Contract Number** (số hợp đồng, ví dụ *0012/2026/HĐLĐ-QP*), **Approved** có dấu tích, tab **Versions**
   có phiên bản 0.
3. **In → Contract**: hợp đồng chính thức, có số, không có chữ bản nháp. In hai bản.
4. Giám đốc và nhân viên ký. Điền **Signing Date** (ngày ký). Lưu giữ bản giấy.

Sau khi duyệt, các điều khoản in trên hợp đồng bị khóa: công việc, địa điểm làm việc, ngày tháng, thử việc, thỏa thuận
riêng, và **mọi dòng lương** (lương cơ bản, lương năng suất, lương hiệu quả, phụ cấp): mọi thay đổi về lương phải qua
điều chỉnh hợp đồng (mục 4). **Nội dung soạn sẵn của công ty** (*Nhân viên → Cấu hình → Contract Wording*)
không bị khóa: nội dung này được đọc mỗi lần in hợp đồng. Phải chốt trước khi in hợp đồng để ký.

Làm việc thời vụ không có hợp đồng bằng văn bản để in hay ký. Vẫn duyệt để khóa các dòng lương: hợp đồng không có số,
và mọi thay đổi đều qua điều chỉnh hợp đồng như các hợp đồng khác.

---

## 4. Thay đổi hợp đồng đã duyệt: phụ lục

Cho một nhân viên (đổi công việc, tăng lương, đổi địa điểm làm việc):

1. Hợp đồng → **Amend** → **Effective Date** (ngày hiệu lực, từ tháng chưa trả lương trở đi; chọn ngày 1 để thay đổi
   cả tháng) và **Reason** (lý do) → **Open Amendment**. Một dòng thông báo hiện *Amendment in progress*.
2. Thực hiện thay đổi. Với lương: kết thúc dòng lương cũ vào ngày trước ngày hiệu lực (**Date To**) và thêm dòng mới từ
   ngày hiệu lực. Không thể xóa hay sửa dòng lương theo cách khác.
3. **Approve Amendment**. Bị từ chối nếu không có gì thay đổi.
4. Nếu có điều khoản in thay đổi: tab **Versions** → phiên bản mới → **Print**: phụ lục (*Phụ lục hợp đồng*), số
   *01/0012/2026/HĐLĐ-QP*. Ký như hợp đồng. Thay đổi không in ở đâu cả, như đổi bậc năng suất, được duyệt **không có phụ
   lục**: phiên bản không có số, không có *Print*, không cần ký.
5. Hoặc **Cancel Amendment** để hủy mọi thay đổi từ khi bấm **Amend**.

Cho nhiều nhân viên cùng lúc (ví dụ tăng lương cơ bản từ một ngày): sửa thang lương, rồi *Nhân viên
→ Hợp đồng*, chọn các hợp đồng → *Tác vụ* (⚙) → **Annexes for a Date** → **Date**, **Reason** → **Find Changes** (liệt
kê các hợp đồng có điều khoản in thay đổi) → **Confirm**. Phụ lục in từ tab *Versions* của từng hợp đồng.

Phụ lục không bao giờ thay đổi ngày bắt đầu, ngày kết thúc hay loại hợp đồng: đó là một hợp đồng mới (mục 5).

---

## 5. Gia hạn: hợp đồng tiếp theo

1. Hợp đồng → **Next Contract**.
2. **Date Start** (ngày sau khi hợp đồng hiện tại kết thúc), **Contract Type** (hợp đồng thử việc thì đề xuất hợp đồng lao
   động), **Date End** → **Create Contract**.

Phải thấy: một hợp đồng mới ở trạng thái nháp, cùng các dòng lương, tính từ ngày bắt đầu của nó; hợp đồng hiện tại kết
thúc vào ngày trước đó. Kiểm tra, rồi duyệt, in và ký (mục 3).

Hợp đồng lao động xác định thời hạn chỉ được ký thêm một lần; lần thứ ba phải là hợp đồng không xác định thời hạn (nếu
không, bảng lương sẽ có cảnh báo).

---

## 6. Nghỉ việc

1. Nhân viên → *Tác vụ* (⚙) → **Lưu trữ** → cửa sổ nghỉ việc: **Lý do nghỉ việc**, **Ngày nghỉ việc**, và tích
   **Hợp đồng** (đặt ngày kết thúc hợp đồng) → **Áp dụng**.
2. Phải thấy: hợp đồng kết thúc vào ngày nghỉ việc và chuyển sang *Đã hết hạn*. Tháng cuối được trả theo số ngày đã làm,
   trong bảng lương của tháng đó.
3. Các khoản cuối cùng, nhập trên bảng tổng hợp tháng: *Tiền lương ngày phép chưa nghỉ* (hướng dẫn chạy lương, bước 4);
   quyết định bồi thường cho tài sản không trả lại (bước 5).

Hợp đồng kết thúc nhưng nhân viên vẫn làm (chuyển sang hợp đồng khác): đặt **Ngày kết thúc** là ngày làm cuối cùng,
hoặc dùng **Next Contract** (mục 5). Hợp đồng đã duyệt vẫn cho phép đặt ngày kết thúc sớm hơn.

Không được: hủy hợp đồng của người đã làm việc. *Đã hủy* nghĩa là hợp đồng chưa bao giờ có hiệu lực, và bảng lương sẽ bỏ
qua nó.

## 7. Hợp đồng tạo nhầm

- **Chưa duyệt:** xóa hợp đồng.
- **Đã duyệt:** hợp đồng → **Cancel Contract** → xác nhận. Bị từ chối khi đã có phiếu lương trong thời gian của hợp đồng
  (hợp đồng đã được trả lương, hoặc bảng lương đang chuẩn bị): khi đó kết thúc hợp đồng bằng **Ngày kết thúc**.
- **Đã duyệt và đã trả lương, sai điều khoản:** điều chỉnh hợp đồng (mục 4); sai loại hợp đồng hoặc ngày bắt đầu: kết
  thúc hợp đồng và tạo hợp đồng đúng bằng **Next Contract** (mục 5).

Thanh trạng thái phía trên hợp đồng không bấm được: hợp đồng bắt đầu chạy qua **Approve**, kết thúc qua ngày kết thúc
hoặc ngày nghỉ việc của nhân viên, và chỉ hủy được qua **Cancel Contract**.
