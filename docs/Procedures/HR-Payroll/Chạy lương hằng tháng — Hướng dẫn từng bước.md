# Chạy lương hằng tháng — Hướng dẫn từng bước trên Odoo

Bản tiếng Việt của *The Monthly Pay Run — Step-by-step Guide.md*. Từ ngày đầu tháng sau đến ngày trả lương: mở màn
hình nào, điền gì, bấm nút nào, và phải thấy gì. Các khái niệm (dòng lương, bảng tổng hợp tháng, khoản nhập tay, các
mức kiểm tra, vai trò) được giải thích trong *Hệ thống nhân sự và tiền lương — Cách hoạt động*. Tạm ứng lương có hướng
dẫn riêng. Màn hình lương hiện **tên tiếng Anh**, kể cả trên giao diện tiếng Việt; hướng dẫn ghi đúng như trên màn hình.

**Ai làm:** **O** = nhân viên tính lương (vai trò *Cán bộ*), **R** = người rà soát (*Reviewer*, trưởng phòng nhân sự),
**A** = người phê duyệt (*Approver*, giám đốc). Người tính bảng lương không được duyệt bảng lương đó.

| Bước | Khi nào | Ai |
|---|---|---|
| 1. Chấm công và nghỉ phép đầy đủ | Những ngày cuối tháng, ngày 1 | Nhân sự, tổ trưởng |
| 2. Lập kỳ lương của tháng | Ngày 1–2 | O |
| 3. Mức hoàn thành và điểm đánh giá | Ngày 1–2 | O |
| 4. Các khoản nhập tay | Ngày 1–3 | O |
| 5. Quyết định bồi thường thiệt hại | Ngày 1–3 | O |
| 6. Duyệt các khoản nhập tay | Ngày 3 | A |
| 7. Khóa chấm công | Ngày 3 | O |
| 8. Tính lương | Ngày 3–4 | O |
| 9. Xử lý kết quả kiểm tra | Ngày 3–6 | O, R |
| 10. Rà soát | Ngày 6 | R |
| 11. Duyệt | Ngày 7 | A |
| 12. Chi trả | Trước ngày 10 | O |
| 13. Phiếu lương và báo cáo | Sau ngày trả lương | O |
| 14. Sai sót phát hiện sau khi duyệt | Tháng sau | O |

---

## 1. Chấm công và nghỉ phép đầy đủ (Nhân sự)

Trước khi lập kỳ lương, mọi thứ về thời gian phải có trên Odoo:

1. **Đã nhập chấm công** cho cả tháng (*Chấm công → Quản lý*).
2. **Mọi chỉnh sửa bằng tay đều có lý do.** *Chấm công → Quản lý* → bản ghi chấm công → **Correction Reason** (ví dụ
   *Quên chấm công*, *Cúp điện*, *Đi giao hàng*). Quên chấm công, cúp điện, làm việc bên ngoài xưởng: thêm hoặc sửa bản
   ghi chấm công và ghi lý do. Không có lý do thì chỉnh sửa đó không hiện cho người rà soát.
3. **Nghỉ phép đã duyệt xong.** *Ngày nghỉ → Quản lý → Ngày nghỉ*, bộ lọc *Chờ tôi* (có sẵn khi mở): duyệt mọi đơn của
   tháng. Đơn mới được duyệt lần đầu thì chưa được trả lương.
4. **Ngày lễ** của tháng được nhập nguyên ngày (*Ngày nghỉ → Cấu hình → Ngày lễ*, từ 00:00 đến 23:59).

Xem mọi chỉnh sửa trong tháng: *Chấm công → Quản lý*, dạng danh sách, bộ lọc **Correction Reason** đã được đặt (thêm
một lần bằng *Thêm bộ lọc tùy chỉnh* rồi *Lưu bộ lọc hiện tại* vào danh sách yêu thích).

Không được: gõ tiền công vào timesheet (*Bonus Hour*). Thời gian chỉ được trả lương từ chấm công.

---

## 2. Lập kỳ lương của tháng (O)

1. *Bảng lương → Monthly Inputs → Payroll Periods* → **Mới**.
2. **Date From**: ngày đầu tháng (ví dụ 01/12/2026). **Lưu**.
3. **Build Summaries**.

Phải thấy: nút **Inputs** ở đầu màn hình cho thấy mỗi nhân viên có hợp đồng trong tháng một bảng tổng hợp. Mở ra
xem: ngày đi làm, ngày được trả lương, nghỉ phép, làm thêm giờ theo loại, số lần đi trễ.

Lập lại (*Build Summaries*) bao nhiêu lần cũng được khi chấm công chưa khóa: hệ thống tính lại ngày và giờ từ chấm
công và giữ nguyên mức hoàn thành và các khoản nhập tay. Lập lại sau mỗi lần sửa chấm công hoặc nghỉ phép.

---

## 3. Mức hoàn thành và điểm đánh giá (O)

Mỗi công nhân cần một mức hoàn thành và mỗi nhân viên có lương hiệu quả công việc cần một điểm đánh giá. **Trước khi
hệ thống IE chạy, để 100%.**

1. *Bảng lương → Monthly Inputs → Monthly Inputs*, bộ lọc **Attainment missing**, *Nhóm theo → Department*.
2. Công nhân (các phòng ban thuộc *Sản Xuất*): chọn mọi dòng của nhóm → trên một dòng đặt **Attainment** `1` và
   **Attainment Source** *Supervisor* → xác nhận cập nhật cho mọi dòng đã chọn.
3. Các phòng ban khác: làm như trên với **Attainment Source** *Manager*.
4. Một người có mức khác: sửa trên dòng của người đó; với nguồn *Override* thì bắt buộc ghi **Attainment Note** (lý do).

Phải thấy: bộ lọc *Attainment missing* trống, trừ những người không có lương biến đổi (người hưởng lương sản phẩm, giám
đốc), không cần mức này.

---

## 4. Các khoản nhập tay (O)

Thưởng sản lượng, lương sản phẩm và các khoản thưởng được nhập trên bảng tổng hợp tháng của từng nhân viên.

1. *Bảng lương → Monthly Inputs → Monthly Inputs* → nhân viên → tab **Entered Lines** → **Thêm một dòng**.
2. **Component** (thành phần lương), rồi **Amount** (số tiền), và **Description** (trả cho việc gì, ví dụ *Sản lượng
   chằn gòn*):

| Thành phần (*Component*) | Dùng cho |
|---|---|
| *Thưởng hiệu suất* | Sản lượng vượt định mức |
| *Lương sản phẩm* | Công việc trả theo sản phẩm: riêng khoản này (lao động thời vụ làm khoán) hoặc cộng thêm vào lương |
| *Thưởng đột xuất* | Khoản thưởng do giám đốc quyết định |
| *Thưởng tháng 13* | Thưởng tháng thứ 13 |
| *Tiền lương ngày phép chưa nghỉ* | Ngày phép năm chưa nghỉ của người nghỉ việc |

3. **Lưu**. Dòng hiện **Approved By** trống: chưa được trả cho đến khi Approver duyệt (bước 6).

Không được: nhập khoản khấu trừ ở đây (đồng phục, bồi thường: bước 5; tạm ứng: hướng dẫn tạm ứng lương; bảo hiểm: hệ
thống tự tính). Không nhập giờ thưởng (*Bonus Hour*): đó là chỉnh sửa chấm công (bước 1).

---

## 5. Quyết định bồi thường thiệt hại (O)

Chỉ khi có quyết định bằng văn bản theo nội quy lao động: đồng phục không trả lại, mất thẻ nhân viên, làm hỏng thiết bị.

1. *Bảng lương → Monthly Inputs → Damage Decisions* → **Mới**.
2. **Employee**, **Decision** (số quyết định), **Decision Date** (trong tháng hoặc trước đó), **Reason** (lý do),
   **Amount decided** (số tiền quyết định). **Lưu**.

Phải thấy, sau khi tính bảng lương: tab **Deductions** có phiếu lương và số tiền đã trừ, tối đa 30% tiền lương tháng
sau khi trừ bảo hiểm và thuế TNCN. Phần còn lại trừ vào tháng sau. Sau khi bảng lương được duyệt, **Deducted** (đã trừ)
và **Balance** (còn lại) được cập nhật, và trạng thái chuyển sang *Settled* khi không còn gì.

---

## 6. Duyệt các khoản nhập tay (A)

1. *Bảng lương → Monthly Inputs → Monthly Inputs* → nhân viên → tab **Entered Lines**.
2. Kiểm tra số tiền và nội dung; bấm **Approve** (✓) ở cuối dòng. **Reset** (↺) rút lại việc duyệt.

Tìm các dòng còn chờ duyệt: tính bảng lương một lần (bước 8) rồi xem *Check Results* → kiểm tra *Entered amount
without an approver*: mỗi dòng được liệt kê với tên nhân viên và số tiền.

---

## 7. Khóa chấm công (O)

*Bảng lương → Monthly Inputs → Payroll Periods* → tháng → **Close Attendance**.

Phải thấy: **Attendance Closed** có dấu tích. Ngày và giờ công được giữ cố định; bây giờ có thể tính bảng lương.

Sửa chấm công sau khi đã khóa: người có quyền *Quản lý* bấm **Reopen Attendance**, sửa, rồi **Build Summaries** và
**Close Attendance** lại. Không làm được khi bảng lương đã duyệt.

---

## 8. Tính lương (O)

1. *Bảng lương → Bảng lương* → **Mới**.
2. **Payroll Period**: tháng. **Kind**: *Regular*. **Lưu**. Tên tự điền (*Payroll 2026-12*).
3. **Calculate**. Mất khoảng 2–3 phút.

Phải thấy:
- trạng thái *Calculated*, và mỗi nhân viên có hợp đồng trong tháng một phiếu lương;
- ở đầu màn hình, nút **Errors / Warnings** với số lỗi và số cảnh báo;
- phần *Workflow*: ai đã tính và lúc nào.

Trước khi duyệt, luôn tính lại được: sau mỗi thay đổi (mở lại chấm công, một khoản được duyệt, một quyết định bồi
thường, sửa hợp đồng), bấm **Calculate** lại.

---

## 9. Xử lý kết quả kiểm tra (O, R)

1. Trên bảng lương: nút **Errors / Warnings**, hoặc *Bảng lương → Monthly Inputs → Check Results*.
2. *Nhóm theo → Check*.
3. **Lỗi trước** (Cán bộ): sửa nguồn rồi tính lại cho đến khi hết lỗi.

| Lỗi (*Error*) | Cách sửa |
|---|---|
| Entered amount without an approver | Approver: bước 6 |
| Attainment or score missing | Bước 3 |
| Bank account, personal ID or SI number missing | Bổ sung thông tin nhân viên (CCCD; tài khoản ngân hàng với hợp đồng lao động, thử việc, đào tạo) |
| Attendance or IE period not closed | Bước 7 |
| Payslip cannot be calculated | Làm theo thông báo |
| Negative net pay | Kiểm tra quyết định bồi thường và các khoản nhập tay |
| Accounts for posting missing | Kế toán: nhóm chi phí của phòng ban |

4. **Cảnh báo** (Reviewer): đọc từng cảnh báo, kiểm tra, rồi gõ ghi chú vào cột **Reviewer's note** ngay trong danh
   sách (ví dụ *Đã kiểm tra: cúp điện 25/11, có xác nhận tổ trưởng*). Bộ lọc **Without note** cho thấy những gì còn
   lại. Các cảnh báo thường gặp:

| Cảnh báo (*Warning*) | Kiểm tra |
|---|---|
| Attendance corrected by hand | Các ngày và lý do được liệt kê: có đúng không, tổ trưởng có đồng ý không? |
| Overtime above the daily, monthly or yearly limit | Số giờ vượt 40 giờ trong tháng hoặc vượt giới hạn ngày |
| Net pay changed sharply from last month | Lý do: nghỉ phép, mới vào hoặc nghỉ việc, sản lượng |
| Variable pay unchanged at 100% for months | Bình thường cho đến khi có IE |

5. **Lưu ý** (*Note*) không cần làm gì: lao động thời vụ chưa có CCCD, thuế TNCN không khấu trừ trên lương thời vụ, ngày
   làm hơn 12 giờ.

**Ghi chú bị mất khi tính lại bảng lương**, vì các kết quả kiểm tra được tạo mới. Ghi chú sau cùng, sau lần tính cuối.

---

## 10. Rà soát (R)

Trên bảng lương: **Review**.

Phải thấy: trạng thái *Reviewed*. Bị từ chối, có ghi tên những phiếu lương đầu tiên liên quan, khi còn lỗi hoặc còn cảnh
báo chưa có ghi chú.

Muốn sửa sau khi rà soát: **Back to Calculated**, sửa, **Calculate**, ghi chú lại, **Review**.

---

## 11. Duyệt (A)

**Đây là điểm không thể quay lại.** Sau khi duyệt, không gì trong các phiếu lương của tháng thay đổi được nữa (bước 14).

1. Kiểm tra số tổng của bảng lương và vài phiếu lương.
2. **Approve**.

Phải thấy:
- trạng thái *Approved*, và người duyệt cùng thời gian trong phần *Workflow*;
- nút **Journal Entry**: bút toán của tháng cho các phiếu lương hợp đồng lao động, thử việc và đào tạo;
- nút **Payment List**: ai được trả bao nhiêu, bằng chuyển khoản hay tiền mặt.

Bị từ chối khi người duyệt cũng là người đã tính bảng lương, hoặc còn lỗi.

---

## 12. Chi trả (O)

1. Trên bảng lương: **Payment List**.
2. *Action* → **Export Excel** → **Template** *Bank Transfer (Agribank)* → **Export** → tải file về: file chuyển
   khoản cho ngân hàng (mỗi khoản chuyển khoản một dòng, số tiền sau khi trừ tạm ứng). Mở bằng Excel và lưu lại một
   lần, rồi tải lên ngân hàng. Mẫu *Cash File* cho danh sách chi tiền mặt dạng Excel.
3. **Print Cash List**: danh sách chi tiền mặt, có cột để từng nhân viên ký nhận.
4. Sau khi ngân hàng đã chuyển: **Mark Transfers as Paid** → kiểm tra **Payment Date** → xác nhận.
5. Sau khi đã phát tiền mặt: **Mark Cash as Paid** → ngày chi → xác nhận. Muốn đánh dấu một phần danh sách trước: xóa
   khỏi cửa sổ những dòng chưa chi trước khi xác nhận; đánh dấu các dòng đó sau.

Phải thấy: danh sách chi trả *Paid* và bảng lương *Paid*. Khoản chuyển khoản được hạch toán.

---

## 13. Phiếu lương và báo cáo (O)

| Cái gì | Ở đâu |
|---|---|
| Phiếu lương của mọi nhân viên (PDF) | Bảng lương → **Print Payslips** |
| Phiếu lương của một nhân viên | Bảng lương → phiếu lương → **In** → *Payslip (Vietnam)* |
| Bảng thanh toán lương (Excel) | Bảng lương → *Tác vụ* (⚙) → **Export Excel** → mẫu *Payroll Register* → **Export**. Người có quyền *Quản lý* thêm tác vụ này một lần: ở chế độ nhà phát triển, *Cài đặt → Kỹ thuật → Excel Import/Export → Templates → Payroll Register → Add Export Action* |
| Bảng xác nhận chấm công (Excel) | Kỳ lương → *Tác vụ* (⚙) → **Export Excel** → mẫu *Attendance Sign-off* (tác vụ được thêm một lần theo cách trên) |
| Số tổng theo phòng ban, thành phần lương, nhân viên | *Bảng lương → Monthly Inputs → Payroll Analysis* (bảng pivot; tải xuống Excel) |
| Bút toán của tháng | Bảng lương → **Journal Entry** |

Báo cáo BHXH, thuế TNCN và công đoàn: hướng dẫn báo cáo cuối tháng.

---

## 14. Sai sót phát hiện sau khi duyệt (O)

Tháng đã duyệt không bao giờ thay đổi. Khoản điều chỉnh được đưa vào phiếu lương tháng sau, thành một khoản nhập tay
**thuộc về** tháng cần điều chỉnh:

1. Bảng tổng hợp tháng sau của nhân viên → **Entered Lines** → **Thêm một dòng**.
2. **Component**: thành phần bị sai (ví dụ *Lương cơ bản*, *Lương năng suất*, *Thưởng hiệu suất*).
3. **Amount**: số chênh lệch; số âm để thu lại khoản trả thừa.
4. **Belongs to month**: ngày đầu của tháng cần điều chỉnh (ví dụ 01/11/2026).
5. **Description**: sai ở đâu.
6. Approver duyệt, như mọi khoản nhập tay.

Phải thấy trên phiếu lương tháng sau: dòng điều chỉnh, có ghi tháng mà nó thuộc về sau tên dòng.
