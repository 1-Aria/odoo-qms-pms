# Tạm ứng lương — Hướng dẫn từng bước trên Odoo

Bản tiếng Việt của *Salary Advances — Step-by-step Guide.md*. Tạm ứng lương là một phần lương của tháng được trả
trước, vào ngày 15 hoặc khi công nhân xin. Đây không phải khoản vay và không phải khoản khấu trừ: ngày trả lương sẽ trả
phần còn lại của lương tháng. Các khái niệm được giải thích trong *Hệ thống nhân sự và tiền lương — Cách hoạt
động*. Màn hình lương hiện **tên tiếng Anh**, kể cả trên giao diện tiếng Việt; hướng dẫn ghi đúng như trên màn hình.

**Ai làm:** **O** = nhân viên tính lương (vai trò *Cán bộ*: lập đề nghị, danh sách chi trả, *Mark as Paid*), **R** = người
duyệt (*Reviewer*, trưởng phòng nhân sự: duyệt).

**Các quy định hệ thống áp dụng**
- **Chỉ công nhân** (nhóm lương *Worker*). Người thuộc nhóm khác bị từ chối, dù có ghi chú hay không.
- **Hạn mức:** 50% tiền lương đã làm ra trong tháng tính đến ngày trước ngày tạm ứng, trừ các khoản đã tạm ứng trong
  tháng. *Earned to Date* = lương tháng × số ngày đã làm ÷ 26. Số ngày đã làm lấy từ chấm công, nên **phải nhập chấm
  công đến ngày trước ngày tạm ứng trước**.
- **Vượt hạn mức** chỉ được duyệt khi có **Limit Note** (lý do).
- Trả bằng **chuyển khoản** (hợp đồng lao động) hoặc **tiền mặt** (lao động thời vụ), giống như lương.
- **Vào ngày trả lương**, phiếu lương của tháng tự trừ khoản tạm ứng: phiếu lương hiện *Advance settled* (đã tạm ứng)
  và *Amount to pay* (còn được lĩnh) là phần còn lại. Khoản tạm ứng lớn hơn lương thực lĩnh của tháng chỉ được trừ đến
  hết lương thực lĩnh; phần còn lại trừ vào tháng sau.

---

## 1. Ngày 15: tạm ứng cho nhiều công nhân cùng lúc (một đợt)

### 1.1 Lập đợt tạm ứng (O)

1. *Bảng lương → Monthly Inputs → Advance Batches* → **Mới**.
2. **Requested Payment Date**: ngày chi tạm ứng (ví dụ 15/12/2026). **Reason**: ví dụ *Tạm ứng lương 15/12*.
3. Cho ai: **Pay Group** *Worker*; **Departments** để giới hạn một số bộ phận (để trống = tất cả).
4. Bao nhiêu:
   - **Amount Mode** *Fixed Amount* và **Fixed Amount** (ví dụ 1.000.000): mọi người như nhau; hoặc
   - **Amount Mode** *Share of Monthly Amount* và **Share** (ví dụ 0,5): số tiền của từng người tính theo lương của
     họ, làm tròn xuống theo **Round Down To** (1.000).
5. **Generate**.

Phải thấy, tab **Advances**: mỗi công nhân đủ điều kiện một dòng, có **Earned to Date**, **Limit Left**, và dấu tích
**Above Limit** ở những dòng vượt hạn mức.

6. Xóa dòng của những người không muốn tạm ứng. Sửa số tiền trên dòng nếu cần.
7. Dòng **Above Limit** vẫn muốn chi: ghi **Limit Note**. Nếu không thì giảm số tiền hoặc xóa dòng.

### 1.2 Duyệt (R)

Đợt tạm ứng → **Approve**.

Phải thấy: các dòng chuyển sang *Approved*. Nếu còn dòng vượt hạn mức chưa có ghi chú, **cả đợt bị từ chối**, có ghi
tên người đó.

### 1.3 Chi trả (O)

1. Đợt tạm ứng → **Create Payment List**.
2. Danh sách chi trả mở ra: *Action* → **Export Excel** → **Template** *Bank Transfer (Agribank)* → **Export** (file
   chuyển khoản cho ngân hàng; mở bằng Excel và lưu lại một lần trước khi tải lên), **Print Cash List** (danh sách chi
   tiền mặt, có cột ký nhận).
3. Sau khi chi: **Mark Transfers as Paid** và **Mark Cash as Paid**, kiểm tra **Payment Date**.

Phải thấy: các khoản tạm ứng chuyển sang *Paid*, mỗi khoản có **Payment Date**. Khoản chuyển khoản được hạch toán.

---

## 2. Bất kỳ ngày nào: một công nhân xin tạm ứng

1. *Bảng lương → Monthly Inputs → Salary Advances* → **Mới** (O).
2. **Employee**, **Requested Payment Date**, **Amount**, **Reason**.
3. Kiểm tra **Eligible** (có tích: là công nhân), **Earned to Date** và **Limit Left**. Vượt hạn mức: ghi **Limit
   Note**, hoặc giảm số tiền.
4. **Approve** (R).
5. **Create Payment List** (O), chi trả, **Mark … as Paid**, như mục 1.3. Có thể xử lý nhiều khoản cùng lúc: chọn
   chúng trong danh sách *Salary Advances* và dùng các nút ở đầu danh sách, **Approve** (R) và **Create Payment List**
   (O), để chi bằng một danh sách chi trả.

---

## 3. Hủy tạm ứng

- **Chưa chi:** khoản tạm ứng → **Cancel** (O). Khoản đó rời khỏi danh sách chi trả.
- **Đã chi:** chỉ người duyệt (R) được hủy, và chỉ khi chưa có phiếu lương đã duyệt nào trừ khoản này. Dùng khi công
  nhân đã hoàn lại tiền.

---

## 4. Vào ngày trả lương

Không phải làm gì: khi tính lương tháng, mỗi phiếu lương tự trừ các khoản tạm ứng đã chi của công nhân, khoản cũ trước.

Phải thấy:
- trên phiếu lương: *Advance settled* và *Amount to pay*;
- trên khoản tạm ứng, tab **Settlements**: phiếu lương và số đã trừ; **Balance** bằng 0 khi bảng lương được duyệt;
- khoản tạm ứng lớn hơn lương thực lĩnh: cảnh báo *Advance larger than net pay, carried forward* cho người duyệt;
  **Balance** được trừ vào tháng sau.

Không được: ghi tạm ứng như một khoản khấu trừ hay vào bảng chấm công (timesheet). Khoản tạm ứng đã chi ngoài Odoo
phải được nhập thành khoản tạm ứng và đánh dấu đã chi, nếu không ngày trả lương sẽ trả lại lần nữa.
