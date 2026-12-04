# Hệ thống nhân sự và tiền lương — Cách hoạt động

Bản tiếng Việt của *HR and Payroll — How the System Works.md*. Tài liệu này giải thích hệ thống tự làm và tự quyết
những gì, ai làm việc gì, và những gì đã thay đổi so với cách tính lương cũ. Các hướng dẫn từng bước (chạy lương hằng
tháng, tạm ứng lương, nhân viên và hợp đồng, chấm công và nghỉ phép, báo cáo cuối tháng) là các tài liệu riêng và dùng
các khái niệm được định nghĩa ở đây.

**Tên trên màn hình.** Tên menu và nút ghi đúng như trên **giao diện tiếng Việt**. Các màn hình lương mới hiện **tên
tiếng Anh**, kể cả trên giao diện tiếng Việt (ví dụ *Monthly Inputs*, *Close Attendance*); hướng dẫn ghi đúng như
trên màn hình. Lưu ý: menu chính *Bảng lương* có một menu con cũng tên **Bảng lương**: đó là danh sách các bảng lương
tháng (tiếng Anh: *Payslips Batches*). Ứng dụng kế toán hiện tên **Hóa đơn**.

Các quy định lấy từ Quy chế lương của công ty (Pay Policy v0.8). Hệ thống áp dụng quy định; hệ thống không tự đặt ra
quy định.

---

## 1. Các phần của hệ thống

| Phần | Menu | Chứa gì |
|---|---|---|
| Nhân viên | *Nhân viên* | Người lao động: CCCD, ngày sinh, ngày cấp và nơi cấp CCCD, địa chỉ thường trú, tài khoản ngân hàng. Tab *Bảng lương*: nhóm lương (*Pay Group*), cách tính công (*Attendance Mode*), vùng lương tối thiểu, đoàn viên công đoàn |
| Hợp đồng | *Nhân viên → Hợp đồng* | Các điều khoản: loại hợp đồng, ngày bắt đầu và kết thúc, nhóm lương, **dòng lương** (*Pay Lines*: người đó được trả những gì), thử việc, nhóm chi phí. In hợp đồng lao động, hợp đồng thử việc và hợp đồng đào tạo |
| Chấm công | *Chấm công* | Giờ vào và giờ ra, nhập từ máy chấm vân tay; các chỉnh sửa làm bằng tay |
| Nghỉ phép | *Ngày nghỉ* | Đơn xin nghỉ và việc duyệt đơn; ngày lễ |
| Dữ liệu tháng | *Bảng lương → Monthly Inputs* | Theo từng tháng: kỳ lương, bảng tổng hợp tháng của từng nhân viên (ngày, giờ, mức hoàn thành, các khoản nhập tay), quyết định bồi thường thiệt hại, tạm ứng lương, kết quả kiểm tra, báo cáo |
| Bảng lương tháng | *Bảng lương → Bảng lương* (*Payslips Batches*) | Các phiếu lương của tháng, được tính, rà soát, duyệt và chi trả cùng nhau như một bảng lương |
| Danh sách chi trả | *Bảng lương → Monthly Inputs → Payment Lists* | Ai được trả bao nhiêu, bằng chuyển khoản hay tiền mặt: file chuyển khoản ngân hàng và danh sách chi tiền mặt |
| Kế toán | *Hóa đơn* | Bút toán của bảng lương và bút toán chi trả, do hệ thống lương hạch toán |

---

## 2. Ai làm việc gì

| Vai trò (trong *Cài đặt → Người dùng & Công ty → Người dùng*, phần *Bảng lương*) | Ai | Làm gì |
|---|---|---|
| **Cán bộ** (*Officer*) | Nhân viên tính lương | Dữ liệu tháng, quyết định bồi thường, đề nghị tạm ứng, tính bảng lương, danh sách chi trả và *Mark as Paid* |
| **Reviewer** (người rà soát) | Trưởng phòng nhân sự | Rà soát bảng lương: ghi chú cho từng cảnh báo, rồi bấm *Review*. Duyệt tạm ứng lương |
| **Approver** (người phê duyệt) | Giám đốc | Duyệt các khoản nhập tay (thưởng sản lượng, lương sản phẩm, thưởng) và duyệt bảng lương. **Không được duyệt bảng lương do chính mình tính** |
| **Reader** (người xem) | Kế toán | Xem bảng lương, phiếu lương và các số tổng |
| **Quản lý** (*Manager*) | Quản trị hệ thống | Thành phần lương, thang lương, tham số, các kiểm tra; mở lại tháng chấm công đã khóa |
| *Hợp đồng*: **Quản trị viên** + một quyền lương | Nhân sự | Duyệt hợp đồng, sửa đổi và phụ lục. Cần cả hai quyền, vì hợp đồng có thể hiện lương |

Một người có thể giữ nhiều vai trò, trừ việc người tính bảng lương không được duyệt bảng lương đó.

---

## 3. Một tháng nhìn tổng quát

| Khi nào | Việc gì | Ai |
|---|---|---|
| Trong tháng | Nhập chấm công; chỉnh sửa chấm công có ghi lý do; xin nghỉ và duyệt nghỉ; hợp đồng mới | Nhân sự, tổ trưởng |
| Ngày 15 | Tạm ứng lương cho công nhân có nhu cầu: đề nghị, duyệt, chi qua danh sách chi trả | Cán bộ, Reviewer |
| Ngày 1–3 tháng sau | Lập kỳ lương từ chấm công; mức hoàn thành và điểm đánh giá; các khoản nhập tay (thưởng sản lượng, lương sản phẩm, thưởng); quyết định bồi thường | Cán bộ |
| | Duyệt các khoản nhập tay | Approver |
| Ngày 3–7 | Khóa chấm công; tính bảng lương; xử lý kết quả kiểm tra; tính lại đến khi hết lỗi | Cán bộ |
| | Rà soát (*Review*) | Reviewer |
| | Duyệt (*Approve*): xác nhận phiếu lương, hạch toán bút toán, lập danh sách chi trả | Approver |
| Trước ngày 10 | Chuyển khoản và chi tiền mặt; *Mark as Paid* | Cán bộ |
| Sau ngày trả lương | In phiếu lương; báo cáo BHXH, thuế TNCN và công đoàn | Cán bộ, Kế toán |

---

## 4. Những gì hệ thống tự quyết

### 4.1 Lương chỉ lấy từ hợp đồng và dữ liệu của tháng

Không ai gõ số tiền vào phiếu lương. Phiếu lương được tính từ:
- **dòng lương** của hợp đồng (lương cơ bản, lương năng suất, lương hiệu quả công việc, phụ cấp đào tạo);
- **bảng tổng hợp tháng**: ngày và giờ từ chấm công và nghỉ phép, mức hoàn thành hoặc điểm đánh giá, các khoản nhập tay;
- **tham số**: số ngày công chuẩn (26), lương tối thiểu vùng, tỷ lệ bảo hiểm, hệ số làm thêm giờ, biểu thuế TNCN.

Muốn sửa phiếu lương thì sửa nguồn của nó rồi tính lại.

### 4.2 Loại hợp đồng quyết định bảo hiểm, thuế, nghỉ phép và cách trả lương

| Loại hợp đồng | Bảo hiểm xã hội | Thuế TNCN | Nghỉ phép có lương và ngày lễ | CCCD | Trả bằng | Hạch toán kế toán |
|---|---|---|---|---|---|---|
| *Hợp đồng lao động* | Có | Khấu trừ theo biểu lũy tiến (10% toàn phần nếu hợp đồng dưới 3 tháng) | Có, theo lương cơ bản | Bắt buộc: thiếu thì phiếu lương bị chặn | Chuyển khoản | Có |
| *Hợp đồng thử việc* | Không | Lũy tiến, hoặc 10% toàn phần nếu dưới 3 tháng | Có, theo lương cơ bản | Bắt buộc | Chuyển khoản | Có |
| *Hợp đồng đào tạo* | Không | 10% toàn phần trên khoản chi từ 5.000.000 trở lên | Có, theo lương cơ bản | Bắt buộc | Chuyển khoản | Có |
| *Làm việc thời vụ* | Không | Không khấu trừ (báo trong phần rà soát) | **Không** | Không bắt buộc (báo trong phần rà soát) | Tiền mặt | **Không** |

Mọi hợp đồng lao động, thử việc và đào tạo đều cần tài khoản ngân hàng.

### 4.3 Nhóm lương

| Nhóm lương (*Pay Group*) | Ai | Lương biến đổi | Công lấy từ |
|---|---|---|---|
| *Worker* | Sản xuất | Lương năng suất: tổng theo bậc − lương cơ bản, × mức hoàn thành | Chấm công |
| *Production support* | Tổ trưởng chuyền, QC chuyền, cơ điện | Lương hiệu quả công việc: mức theo bậc − lương cơ bản, × điểm đánh giá | Chấm công |
| *Office* | Nhân sự, kho, hành chính, giám đốc | Lương hiệu quả công việc, × điểm đánh giá | Chấm công, hoặc theo lịch làm việc với người được đặt *Present unless on leave* |

Chỉ công nhân được tạm ứng lương.

### 4.4 Thời gian

- **Ngày công tính trên 26 ngày công chuẩn.** Tháng có 25 ngày làm việc thì người đi làm đủ mọi ngày được 25/26; tháng
  có 27 ngày làm việc thì được 27/26.
- **Cách tính công** (nhân viên, tab *Bảng lương*, trường *Attendance Mode*): *Scans decide time* (theo chấm công),
  hoặc *Present unless on leave* (được tính mọi ngày theo lịch làm việc, trừ ngày nghỉ; hiện chỉ có giám đốc).
- **Đi trễ:** trễ đến 5 phút được bỏ qua. Trễ hơn thì số phút trễ không được trả lương.
- **Làm thêm giờ** chỉ được tính khi ở lại quá 48 phút sau giờ hết ca, và được trả trên toàn bộ tiền lương của công việc
  (lương cơ bản + lương năng suất hoặc lương hiệu quả công việc): 150% ngày thường, 200% ngày nghỉ hằng tuần, 300% ngày
  lễ, cùng các mức làm đêm. Làm thêm giờ được duyệt tự động khi lưu chấm công.
- **Chấm công được chỉnh sửa** (thêm hoặc sửa bằng tay) phải có *Correction Reason* (lý do chỉnh sửa). Khi đó nó được
  liệt kê trên phiếu lương cho người rà soát, người này chấp nhận bằng một ghi chú. Chỉnh sửa không có lý do thì không
  được liệt kê.
- **Nghỉ phép có lương và ngày lễ chỉ trả lương cơ bản** (3.700.000 ÷ 26 = 142.308 một ngày), không trả lương năng suất
  hay lương hiệu quả công việc. Làm việc thời vụ không có.
- **Nghỉ phép chỉ được tính khi đã duyệt xong.** Đơn còn chờ duyệt cấp hai thì không được trả lương.

### 4.5 Lương biến đổi cần mức hoàn thành hoặc điểm đánh giá mỗi tháng

Mỗi công nhân cần một mức hoàn thành (*Attainment*), và mỗi nhân viên khác có lương hiệu quả công việc cần một điểm đánh
giá, cho từng tháng. Trước khi hệ thống IE chạy, mọi người đều là 100%. Phiếu lương thiếu thì bị chặn.

### 4.6 Các khoản nhập tay cần Approver duyệt

Thưởng sản lượng (*Thưởng hiệu suất*), *Lương sản phẩm*, *Thưởng đột xuất* và *Thưởng tháng 13* được nhập trên bảng
tổng hợp tháng. **Khoản nhập tay chỉ được trả khi Approver đã duyệt**; trước đó phiếu lương báo lỗi.

### 4.7 Các khoản khấu trừ

Chỉ được trừ vào lương: bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp; thuế TNCN; đoàn phí công đoàn (đoàn
viên, hiện chưa có); và **bồi thường thiệt hại theo quyết định đã ghi nhận** (*Damage Decisions*), tối đa 30% tiền
lương tháng sau khi trừ bảo hiểm và thuế TNCN, phần còn lại chuyển sang tháng sau. **Không thể trừ khoản nào khác**, và
pháp luật cấm phạt tiền. Đồng phục không trả lại, mất thẻ nhân viên hay làm hỏng thiết bị là một quyết định bồi thường,
không phải một dòng trên timesheet.

Tạm ứng lương không phải khoản khấu trừ: đó là một phần lương của tháng được trả trước, và ngày trả lương trả phần còn
lại.

### 4.8 Tạm ứng lương

Chỉ dành cho công nhân. Hạn mức là 50% tiền lương đã làm ra trong tháng tính đến ngày trước ngày tạm ứng (số ngày đã
làm ÷ 26 × lương tháng), trừ các khoản đã tạm ứng. Vượt hạn mức thì Reviewer phải ghi chú mới duyệt được. Tạm ứng
được chi qua danh sách chi trả, bằng chuyển khoản hoặc tiền mặt giống như lương, và ngày trả lương sẽ trừ lại.

---

## 5. Kiểm tra: cái gì chặn, cái gì cần ghi chú

Mỗi lần tính bảng lương, hệ thống kiểm tra từng phiếu lương. Mỗi kết quả có một mức:

| Mức | Nghĩa là | Phải làm gì |
|---|---|---|
| **Error** (lỗi) | Phiếu lương sai hoặc thiếu. **Không rà soát được.** | Sửa nguồn rồi tính lại |
| **Warning** (cảnh báo) | Được phép, nhưng phải có người xem. **Không rà soát được cho đến khi Reviewer ghi chú.** | Reviewer kiểm tra và ghi chú |
| **Note** (lưu ý) | Để biết. Không chặn gì | Đọc |

Mọi kết quả của một bảng lương: *Bảng lương → Monthly Inputs → Check Results* (hoặc nút **Errors / Warnings** ở đầu
bảng lương). *Nhóm theo → Check* để xem theo từng loại; bộ lọc *Without note* cho thấy những gì còn lại.

| Kiểm tra (tên trên màn hình) | Mức | Nghĩa là | Cách sửa thường gặp |
|---|---|---|---|
| Attendance or IE period not closed | Error | Chấm công của tháng chưa khóa | *Payroll Periods → Close Attendance* |
| Payslip cannot be calculated | Error | Thiếu dữ liệu cần thiết; thông báo nói rõ thiếu gì | Làm theo thông báo |
| Attainment or score missing | Error | Chưa có mức hoàn thành hoặc điểm đánh giá của tháng | Nhập trên bảng tổng hợp tháng |
| Entered amount without an approver | Error | Khoản nhập tay chưa được duyệt và không được trả | Approver: duyệt, hoặc xóa khoản đó |
| Negative net pay | Error | Khấu trừ lớn hơn lương | Kiểm tra quyết định bồi thường hoặc các khoản nhập tay |
| Bank account, personal ID or SI number missing | Error | Thiếu CCCD (hợp đồng lao động, thử việc, đào tạo), hoặc thiếu tài khoản ngân hàng khi trả bằng chuyển khoản | Bổ sung thông tin nhân viên |
| Accounts for posting missing | Error | Thiếu nhóm chi phí hoặc tài khoản để hạch toán | Kế toán: nhóm chi phí của phòng ban |
| Salary below the regional minimum wage | Error | Các dòng lương tính BHXH thấp hơn lương tối thiểu vùng | Sửa dòng lương |
| Probation longer than the legal limit | Warning | Thời gian thử việc vượt mức luật cho phép với công việc đó | Sửa hợp đồng, hoặc ghi chú lý do |
| Overtime above the daily, monthly or yearly limit | Warning | Hơn 40 giờ trong tháng, 300 giờ trong năm, hoặc vượt giới hạn ngày | Ghi chú; giảm làm thêm giờ |
| Contract term beyond the legal limit | Warning | Hợp đồng lao động xác định thời hạn lần thứ ba, hoặc đào tạo quá 3 tháng | Sửa hợp đồng, hoặc ghi chú |
| Variable pay unchanged at 100% for months | Warning (công nhân), Note (nhân viên) | Lương năng suất ở mức 100% 6 tháng liên tiếp: rủi ro pháp lý về BHXH (Quy chế lương §3.4) | Ghi chú. Vì mức hoàn thành để 100% cho đến khi có IE, cảnh báo này sẽ hiện với mọi công nhân từ tháng thứ sáu |
| Net pay changed sharply from last month | Warning | Lương thực lĩnh thay đổi hơn 30% | Ghi chú lý do (nghỉ phép, mới vào, nghỉ việc, sản lượng) |
| Level past its review date | Warning | Dòng lương đã quá ngày xét lại bậc | Xét lại bậc |
| Dependent without registration document | Warning | Người phụ thuộc thuế TNCN chưa có giấy tờ đăng ký | Bổ sung người phụ thuộc |
| Attendance corrected by hand | Warning | Có ngày chấm công được sửa bằng tay, kèm lý do | Reviewer: kiểm tra và ghi chú |
| Advance larger than net pay, carried forward | Warning | Tạm ứng lớn hơn lương của tháng | Ghi chú; phần còn lại trừ vào tháng sau |
| Days with more than 12 hours of work | Note | Ngày làm việc dài (hai ca) | — |
| Personal ID missing | Note | Lao động thời vụ chưa có CCCD | Nhân sự thu thập CCCD |
| PIT not withheld on a large payment | Note | Khoản chi cho lao động thời vụ từ 5.000.000 trở lên không khấu trừ thuế | — |

---

## 6. Cái gì bị khóa, và khi nào

| Khi nào | Khóa cái gì | Muốn sửa thì |
|---|---|---|
| *Close Attendance* trên kỳ lương | Ngày công và giờ công của tháng | Người có quyền *Quản lý* bấm *Reopen Attendance*, rồi *Build Summaries* và khóa lại. Không làm được khi bảng lương đã duyệt |
| Bảng lương **đã tính** hoặc **đã rà soát** | Không khóa gì: sửa và tính lại bao nhiêu lần cũng được; bảng lương đã rà soát quay về trạng thái đã tính | — |
| Bảng lương **đã duyệt** | Phiếu lương, dữ liệu đầu vào, các khoản nhập tay và kết quả kiểm tra; các dòng lương đã dùng | Không gì trong tháng đó thay đổi được nữa. Sai sót được điều chỉnh vào tháng sau bằng một dòng điều chỉnh (*Belongs to month*) |
| Hợp đồng **đã duyệt** | Các điều khoản in trên hợp đồng: công việc, địa điểm làm việc, ngày tháng, dòng lương, thử việc, thỏa thuận riêng | Sửa đổi có ngày hiệu lực, in thành phụ lục |
| Báo cáo **đã xong** (*Done*) | Các dòng của báo cáo | Người có quyền *Quản lý* đưa về nháp |

**Điểm không thể quay lại của bảng lương là *Approve*, không phải *Mark as Paid*.** *Mark as Paid* chỉ ghi ngày chi
trả và hạch toán khoản chi.

---

## 7. Hợp đồng

- **Loại hợp đồng:** *Hợp đồng lao động*, *Hợp đồng thử việc*, *Hợp đồng đào tạo*, *Làm việc thời vụ*. Làm việc thời vụ
  không có hợp đồng bằng văn bản.
- **Hợp đồng có hiệu lực tính lương mà không cần duyệt.** Việc duyệt dành cho bản giấy: hợp đồng được cấp số (ví dụ
  *0001/2026/HĐLĐ-QP*), các điều khoản in bị khóa, và được in bản chính thức. Giám đốc ký bản giấy.
- **Những gì được in:** lương cơ bản và các phụ cấp cố định in thành số tiền; lương năng suất và lương hiệu quả công việc
  in theo tên, "theo quy chế lương", không ghi bậc hay số tiền.
- **Nội dung soạn sẵn** (*Nhân viên → Cấu hình → Contract Wording*: các điều khoản của công ty và các điều bổ sung) được
  đọc **mỗi lần in hợp đồng**. Phải chốt nội dung này trước khi in hợp đồng để ký: sửa về sau sẽ làm thay đổi mọi lần in
  lại.
- **Thay đổi sau khi duyệt:** *Amend* với ngày hiệu lực, sửa điều khoản, *Approve Amendment*: in ra một phụ lục. *Annexes
  for a Date* làm việc này cho nhiều hợp đồng cùng lúc (ví dụ tăng lương cơ bản).
- **Gia hạn:** *Next Contract* tạo hợp đồng tiếp theo, với cùng các dòng lương, từ ngày sau khi hợp đồng hiện tại kết
  thúc.
- **Nghỉ việc:** lưu trữ nhân viên với ngày nghỉ việc; hợp đồng kết thúc vào ngày đó và tháng cuối được trả theo số ngày
  đã làm.

---

## 8. Kế toán

- **Khi duyệt bảng lương**, một bút toán được hạch toán cho các phiếu lương hợp đồng lao động, thử việc và đào tạo: lương
  ghi vào chi phí theo nhóm chi phí (6220 sản xuất, 6271 phục vụ sản xuất, 6421 quản lý), bảo hiểm và kinh phí công đoàn
  vào 338x, thuế TNCN vào 33351, tổng lương vào 3341. **Làm việc thời vụ không được hạch toán.**
- **Khi bấm *Mark as Paid***, các khoản chuyển khoản được hạch toán từ 3341 đối ứng tài khoản tiền đang chuyển của ngân
  hàng; 3341 của từng nhân viên được đối trừ về 0.
- **Bồi thường thiệt hại** của nhân viên được hạch toán ghi vào 7110 *Thu nhập khác*.

---

## 9. Những gì thay đổi so với cách tính lương cũ

| Trước đây | Bây giờ |
|---|---|
| Lương = lương trên hợp đồng × số ngày | Lương cơ bản 3.700.000 + lương năng suất hoặc lương hiệu quả công việc, từ các dòng lương của hợp đồng |
| Các khoản lương gõ vào timesheet (*Pieces Pay*, *Bonus Pay*, *Bonus Hour*) | Khoản nhập tay trên bảng tổng hợp tháng, từng khoản được Approver duyệt |
| Giờ thưởng cho quên chấm công, cúp điện, đi giao hàng | Chỉnh sửa chấm công có ghi lý do, được kiểm tra khi rà soát |
| Bảo hiểm gõ thành khoản trừ cho từng người có đóng | Hệ thống tự tính, chỉ cho hợp đồng lao động |
| Tạm ứng và đồng phục gõ thành khoản trừ | Tạm ứng thành tạm ứng lương; đồng phục thành quyết định bồi thường |
| Trừ tiền vay của chủ | Không trừ: pháp luật không cho phép |
| Nghỉ phép và ngày lễ trả 142.000 một ngày, chỉ cho hợp đồng loại *Employee* | Trả theo lương cơ bản (142.308 một ngày), cho mọi người trừ làm việc thời vụ |
| Làm thêm ngày nghỉ hằng tuần trả 150% | Trả 200%, theo đúng luật |
| Không kiểm tra, không rà soát | Kiểm tra từng phiếu lương; rà soát và duyệt do hai người khác nhau |
| Phiếu lương sửa được bất cứ lúc nào | Bị khóa khi bảng lương được duyệt |
| Không in hợp đồng | Hợp đồng lao động, thử việc và đào tạo in từ hợp đồng trên hệ thống, được duyệt và cấp số |
| Lương không hạch toán theo từng bảng lương | Phiếu lương hợp đồng lao động hạch toán khi duyệt; khoản chi hạch toán khi *Mark as Paid* |
| File ngân hàng lấy từ lương thực lĩnh (NET) | File ngân hàng và danh sách tiền mặt lấy từ danh sách chi trả, sau khi trừ tạm ứng |

---

## 10. Tìm ở đâu

| Để | Vào |
|---|---|
| Lập bảng tổng hợp tháng, khóa chấm công | *Bảng lương → Monthly Inputs → Payroll Periods* |
| Nhập mức hoàn thành, điểm đánh giá và các khoản nhập tay | *Bảng lương → Monthly Inputs → Monthly Inputs* |
| Ghi nhận quyết định bồi thường | *Bảng lương → Monthly Inputs → Damage Decisions* |
| Đề nghị hoặc duyệt tạm ứng | *Bảng lương → Monthly Inputs → Salary Advances* (hoặc *Advance Batches*) |
| Tính, rà soát, duyệt lương tháng | *Bảng lương → Bảng lương* |
| Xử lý kết quả kiểm tra | *Bảng lương → Monthly Inputs → Check Results* |
| Chi trả | *Bảng lương → Monthly Inputs → Payment Lists* (hoặc nút *Payment List* trên bảng lương) |
| Xem số tổng theo phòng ban và thành phần lương | *Bảng lương → Monthly Inputs → Payroll Analysis* |
| Báo cáo BHXH, thuế TNCN, công đoàn, làm thêm giờ | *Bảng lương → Monthly Inputs → Statements* |
| Nội dung soạn sẵn của hợp đồng | *Nhân viên → Cấu hình → Contract Wording* |
| Thành phần lương, thang lương, tham số | *Bảng lương → Cấu hình* |
