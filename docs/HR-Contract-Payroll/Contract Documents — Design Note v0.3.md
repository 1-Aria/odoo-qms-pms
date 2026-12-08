# Contract Documents — Design Note

v0.3 (draft for review) · Dec 5, 2026 · @Peter

**Supersedes** v0.2, kept as history. v0.2 designed the lifecycle (approve-and-lock, versions, amendments printed as
annexes, *Next Contract*), and `l10n_vn_hr_contract_document` was built from it, steps 1–3.2
(`docs/modules/l10n_vn_hr_contract_document.md`, D1–D54). Nothing in that lifecycle changes here.

v0.3 adopts the **new contract forms**, drafts v1/v1.1 of 2026-11-30 to 2026-12-05 in `Odoo-Build/garment contract/`
(outside the repo): 01 fixed-term and 02 indefinite labour contract, 03 annex, 05 separate probation contract, 06
apprenticeship contract (*tập nghề*), and in `other/` 04 the minimum-wage annex and 07 the probation result. They were
written for a generic Odoo generator, with placeholder fields and suggested sources; their wording is what is adopted,
and this note maps every placeholder onto the module as built. The pay and bonus regulations (`other/08`, `other/09`)
are company documents the contracts cite, outside Odoo.

**Why now:** none of the 36 labour contracts is approved yet (production copy of 2 December). A contract printed and
signed under the current templates would need reprinting after the change. The first annexes are due from 1 January
2027 for the minimum wage (Pay Policy v0.9 §14.7), and they cite the article numbers of the form the contract was
printed with.

---

## 0. Decisions proposed

| ID | Decision |
| --- | --- |
| CD-11 | **Adopt forms 01, 02, 03, 05 and 06** as the module's templates, in place of the current labour, probation and training forms. The lifecycle (CD-01 to CD-10, module D20–D54) is unchanged. (§1) |
| CD-12 | **Where each part lives stays as built:** fixed legal text in the module's QWeb templates; the company's own clauses on the company's wording record and its extra articles (module D5, D15); everything specific to the employee or the contract from data, read on the version's date and kept in the version's snapshot (module D24). (§1) |
| CD-13 | **The working schedule prints from the contract's calendar,** in place of the company-wide text: days, periods, hours a day and a week, the break, the weekly rest day. It joins the snapshot, so a changed schedule is an annex. The module prints what the calendar says and checks no hours (Peter, 2026-12-05). (§2.3) |
| CD-14 | **The insurance base and the rates print** in article 8, from the pay lines in the SI base and the statutory rate parameters on the version's date. (§2.4) |
| CD-15 | **Variable pay prints a sentence per component,** a new text field on the pay component (*Contract text*), so the module stays generic: productivity pay "theo bậc năng suất … tỷ lệ hoàn thành định mức", performance pay "theo nấc lương … kết quả đánh giá". (§2.2) |
| CD-16 | **Piece pay is a flag on the contract** (*Piece pay*), since piece pay is entered monthly and has no pay line. It adds clause 3.3b and "và theo sản phẩm" to 3.4. (§2.2) |
| CD-17 | **The legal representative signs every printed contract,** as v0.2 §6 point 3 decided. The director's own contract has a separate document and is never printed or approved from Odoo (Peter, 2026-12-05). No authorised signer. (§2.6) |
| CD-18 | **The apprenticeship contract replaces the training contract:** title *HỢP ĐỒNG TẬP NGHỀ*, number suffix HĐTN, a named instructor, the training allowance as its own clause, no work commitment and no cost repayment. (§4) |
| CD-19 | **The minimum-wage annex is the ordinary annex** made by *Annexes for a Date*, with an optional legal-basis line naming the decree. (§5) |
| CD-20 | **Not now:** the probation result notice (form 07), and the forms' age, renewal and minimum-wage checks beyond those the module and payroll already make. (§6) |

---

## 1. Article by article (forms 01 and 02)

Form 02 is form 01 with article 1 and clause 13.2 changed; one template prints both, as today (module D11).

| Art. | New form | Today | Lives in | Work |
| --- | --- | --- | --- | --- |
| Header | Legal basis adds Decree 145/2020 and Circular 10/2020; "Người giao kết hợp đồng" instead of "Người đại diện"; current address and phone always printed | Labour Code only; legal representative | Template | Template |
| 1 | 1.1 "xác định thời hạn N tháng; giao kết lần thứ K"; 1.2 start and end (form 02: start only, and the previous contract when it follows one); 1.3 probation with the rate applied to variable pay too | Type and length; probation without variable pay | Template; data (§2.1) | Count K; previous contract |
| 2 | 2.1 job and department; 2.2 duties; 2.3 workplace; 2.4 temporary reassignment (Art. 29) | Job, duties, workplace | Template; wording `duties`; data | Top-level department (§2.7); 2.4 fixed |
| 3 | 3.1 base salary; 3.2 allowances or "Không"; 3.3 a) variable pay with its sentence, b) piece pay; 3.4 payment by transfer, fees on the company; 3.5 payday with the weekend rule; 3.6 overtime base; 3.7 the minimum-wage clause; 3.8 deductions capped at 30% | Amount rows, variable pay by name, OT "theo BLLĐ", payday from wording | Template; wording `payday`; data | CD-15, CD-16; clauses 3.6–3.8 fixed |
| 4 | 4.1 bonuses under the bonus regulation, the efficiency bonus named for workers; 4.2 welfare | Bonus sentence; welfare rows | Wording (§3) | A wording field for 4.1 |
| 5 | Raises under the pay regulation, the level notified in writing without an annex | Wording `raises` | Wording | Load the new text |
| 6 | 6.1 schedule; 6.2 weekly rest; 6.3 overtime by agreement within Art. 107; 6.4 annual leave 12 days + 1 per 5 years; 6.5 holidays and the rest by law and the Nội quy | Wording `hours`, one text for everyone | Template; calendar (§2.3) | CD-13 |
| 7 | Protective equipment per the company's list, safety training, a yearly health check | Wording `equipment` | Wording | Load the new text |
| 8 | 8.1 participation; 8.2 the insurance base; 8.3 the rates, employer and employee; 8.4 deducted monthly | One sentence | Template; data (§2.4) | CD-14 |
| 9 | Training; Art. 62 contract when the company pays | The same | Template | Wording only |
| 10, 11 | Rights and duties of each party | Wording | Wording | Load the new text |
| 12 | Confidentiality | — | Wording: an extra article | Load as an extra article |
| 13 | 13.1 ending under Art. 34; 13.2 notice of N days; 13.3 notice and settlement (Art. 45–48) | — | Template; data (§2.5) | New article |
| 14 | *Thỏa thuận khác*, always present, "Không." when empty | Only when the contract has individual terms (module D16) | Template | Always printed |
| 15 | Disputes, then the closing clauses | Closing only | Template | Disputes added |
| Signatures | "BÊN B — NGƯỜI LAO ĐỘNG" / "BÊN A — NGƯỜI SỬ DỤNG LAO ĐỘNG", the legal representative's title in capitals | "BÊN B / NGƯỜI LAO ĐỘNG" | Template | Labels |

**Numbering** (module D17): articles 1–11 fixed; the company's extra articles from 12 (confidentiality, and any
others HR adds); then termination, *Thỏa thuận khác* and the closing article, numbered after them. With one extra
article, the numbers are those of form 01.

---

## 2. New data

Every value below is read on the version's date (the contract's start for version 0, the effective date for an
annex) and kept in the snapshot, in the group of the article that prints it (module D24, D43), so a change prints as an
annex of that article. The parties stay outside the snapshot (module D25).

### 2.1 Term (article 1)

| Placeholder | Source | Rule |
| --- | --- | --- |
| `lan_ky` | Computed into the snapshot's term group: 1 + the employee's earlier contracts in the company whose type has the document kind `labour` and that have an end date, running or expired, starting before this one. Contracts of the old types (*Employee*, ended on 31 October 2026) do not count: the November contracts are the first (Peter, 2026-12-05). No field | Printed only for a fixed term. 3 or more is refused at approval: the third must be indefinite (Art. 20.2c). Payroll's `contract_term` check stays as it is |
| `hd_truoc_so`, `hd_truoc_ngay_het_han` (form 02) | The contract made by *Next Contract* knows its predecessor (module D49–D50): a new field *Previous contract*, set by the wizard, editable | Printed when set: "giao kết tiếp theo Hợp đồng lao động số … hết hạn ngày …; thời gian làm việc được tính liên tục" |
| Probation rate on variable pay (1.3b) | The variable components' names in the snapshot | Printed with the rate, as the form says |

### 2.2 Pay (article 3)

| Placeholder | Source | Rule |
| --- | --- | --- |
| Variable pay sentence (3.3a) | `l10n_vn.payroll.component.l10n_vn_contract_text`, a new translatable Text; empty prints today's "theo Quy chế trả lương của Công ty" | Set for `PROD` and `PERF` from the forms' wording, by HR or the loading script (§3). The module ships no garment text |
| `co_luong_san_pham` | `hr.contract.l10n_vn_piece_pay`, a new Boolean (*Piece pay*), in the snapshot's salary group | 3.3b and "và theo sản phẩm" in 3.4 |
| `ten_khoan_bien_doi` (1.3b, 3.6) | The variable components in force | Their names joined, as printed in 3.3 |
| Payday (3.5) | Wording `payday`, as today | The new sentence, with the weekend rule, loaded into the field |
| Allowances (3.2) | As today (module D2) | "Không." when none |

### 2.3 Working time (article 6)

The schedule prints from the contract's calendar (`resource_calendar_id`) as a sentence: the days with the same lines
grouped ("Từ thứ Hai đến thứ Bảy"), each line not *lunch* as a period ("sáng từ 07 giờ 30 đến 11 giờ 30"), the hours a
day and a week, the *lunch* lines as the break "không tính vào thời giờ làm việc"; the weekly rest day is the weekday
without such lines. A weekday whose only lines are *lunch* counts as a rest day (the garment calendar has lunch-only
lines on Sunday).

**The schedules in use do not all fit a contract** (production copy, 2 December):

| Calendar | Labour | Casual | As printed |
| --- | --- | --- | --- |
| 8 hours/day 6 days/week | 32 | 164 | 07:30–11:30, 13:00–17:00, 48 hours a week: lawful |
| 12 hours/day 6 days/week | 4 | 1 | 11.5 normal hours a day, 69 a week: over the 8 a day and 48 a week of Art. 105 |
| 8 Hours 2 Shifts (quilting) | — | 14 | Two shifts of 8 hours on one calendar, 16 a day (deliberate, attendance design note §8) |

Printing the 12-hour calendar would put a normal working time over the legal limit in a signed contract. Peter handles those four contracts with HR, separately; the module prints the calendar as it is and checks no hours (Peter, 2026-12-05). The two-shift
calendar prints as shifts ("làm việc theo ca: ca 1 từ 06 giờ 00 đến 14 giờ 00, ca 2 từ 14 giờ 00 đến 22 giờ 00, theo
phân ca của Công ty") when its lines on a day touch and each is a full day's work: a rule in the sentence builder, not
a field.

### 2.4 Insurance (article 8)

| Placeholder | Source |
| --- | --- |
| `luong_dong_bao_hiem` | The pay lines whose component is `in_si_base`, on the date, floored at the regional minimum as payroll floors it |
| Employer rates | `vn.rate.er.pension` + `vn.rate.er.sickness` + `vn.rate.er.accident` as *bảo hiểm xã hội*, `vn.rate.er.hi`, `vn.rate.er.ui`, for the funds of the contract's participant type |
| Employee rates | `vn.rate.ee.si`, `vn.rate.ee.hi`, `vn.rate.ee.ui` |

Rates print with a decimal comma (17,5%). A base-salary change changes 8.2, so its annex prints articles 3 and 8, as
form 03's preset does.

### 2.5 Termination (article 13)

The notice in 13.2 from the term: indefinite, 45 ngày; 12 to 36 months, 30 ngày; under 12 months, 03 ngày làm việc
(Art. 35.1). Computed, in the snapshot's term group.

### 2.6 The signer

The legal representative, as today (module D10), printed as "Người giao kết hợp đồng". Forms 01–06 have an
authorisation line for a signer who is not the legal representative; it is not adopted. The director, the legal
representative, has a separate document for his own contract (Peter, 2026-12-05).

### 2.7 Department (article 2)

Form 01 prints the department beside the job. The **top-level department** prints (*Sản Xuất*, *Bộ Phận Kho*, *Nhân Sự*,
*Hành Chính*): the root of the employee's department, read from `parent_path`, in Vietnamese. A move between lines
stays inside *Sản Xuất* and needs no annex; a move to another top-level department is an annex, like a change of job.
It is in the snapshot's work group. This revisits v0.2 Q3 (Peter, 2026-12-05).

---

## 3. The company's wording

The forms' clauses that belong to the company go onto the garment company's wording record, by HR on screen or by a
small script on the test copy and then production, as the go-live script copied the wording:

| Wording field | From form 01 |
| --- | --- |
| `duties` | 2.2 |
| `payday` | 3.5 |
| `raises` | Art. 5 |
| `equipment` | Art. 7 |
| `employee_rights`, `employer_rights` | Art. 10, Art. 11 |
| New: `bonus` (HTML) | Art. 4, replacing today's fixed bonus sentence; the efficiency bonus named "đối với công nhân" in one text for everyone |
| Extra article *Bảo mật thông tin* (labour form) | Art. 12 |
| `hours` | No longer printed by the labour, probation and apprenticeship forms (CD-13); kept for history, hidden |

The probation and apprenticeship forms take their articles 5 (equipment, safety) and 6 (rights of both parties) from
two new wording fields per form, or from extra articles of that form: decided in the step's spec.

---

## 4. Probation (form 05) and apprenticeship (form 06)

**Probation contract (form 05):** the same restructuring, with its own article order (1 work, 2 period, 3 pay with the
rate on base and variable pay, 4 time, 5 equipment and safety, 6 rights, 7 end of probation, 8 closing). Nothing new in
the data. The forms advise keeping it for short probations (6 working days) and using the labour contract's probation
clause otherwise; that is HR's choice of contract type, not a rule in the module.

**Apprenticeship contract (form 06),** replacing the training form:

| Point | Today | Form 06 |
| --- | --- | --- |
| Title, number | *HỢP ĐỒNG ĐÀO TẠO*, HĐĐT | *HỢP ĐỒNG TẬP NGHỀ*, HĐTN. No training contract is approved, so no number changes |
| Kind | `l10n_vn_training_kind`: practice or apprenticeship | Tập nghề only; the field is kept, the title follows it |
| Instructor | — | New field *Instructor* (an employee): name and title printed in 2.1 |
| Pay | Amount rows | a) base salary by paid days, b) the training allowance (*Khoản hỗ trợ tập nghề*) by days worked, c) the efficiency bonus, d) piece pay when flagged |
| Commitment and cost | Article 7, fields for months and cost, checked at approval | Dropped: no article, no check; the fields hidden |
| End | Wording `training_evaluation` | Fixed text of form 06 Art. 7: skill assessment, a labour contract from the next day, 3 working days' notice, settlement within 14 working days |

**The commitment and repayment clause goes whatever the law says** (Peter, 2026-12-05): apprenticeship here is on the
job, paid, and costs the company nothing to recover, and no tuition or deposit may be taken. The drafts say Law
124/2025/QH15 amended Art. 61.3 of the Labour Code from 1 January 2026, leaving only "no tuition"; that is for the
Regulation Reference once confirmed, not for the module.

---

## 5. Annexes (forms 03 and 04)

Form 03 has the shape the module already prints (module D46): "Sửa đổi Điều N (title) như sau:" and the article's full
new text, the article taken from the contract's own form. Only the header changes, as for the contract (§1).

Form 04, the minimum-wage annex, is an ordinary annex made by *Annexes for a Date*. Its one addition is a line in the
legal basis naming the decree. Proposed: an optional *Legal Basis* text on the wizard, kept on each annex version and
printed under "Căn cứ Bộ luật Lao động …". For 1 January 2027: "Căn cứ Nghị định số 399/2026/NĐ-CP của Chính phủ quy
định mức lương tối thiểu đối với người lao động làm việc theo hợp đồng lao động;". The new clause 3.7 states the
minimum-wage rule in the contract itself, so the annex records the new amount rather than creating the obligation.

---

## 6. Not now

- **The probation result notice (form 07):** a report on the contract, printed from the probation clause's end. Small;
  later, when a probation is in use (Pay Policy OPEN-26).
- **Checks the forms ask for that already exist:** probation length and rate (module D22), 36 months (D22), the third
  fixed-term contract (payroll `contract_term`, and §2.1 at approval).
- **Checks left out:** age under 18 (v0.2 §6 point 4); the minimum wage on every day of a contract running into 2027
  (payroll's `min_wage` check, and the script of 5 December).
- **Bank account:** not printed, as today.

---

## 7. Decisions (Peter, 2026-12-05)

| # | Point | Decision |
| --- | --- | --- |
| 1 | The 4 labour contracts on *12 hours/day 6 days/week* | Peter handles them with HR, separately; the module prints the calendar and checks no hours |
| 2 | Department in article 2 | The top-level department prints (§2.7) |
| 3 | The director's own contract | A separate document; not printed from Odoo. No authorised signer (CD-17) |
| 4 | The apprenticeship contract's commitment and repayment | Dropped whatever Law 124/2025 says (§4) |
| 5 | Earlier contracts for *lần thứ* | Only contracts of the labour form count; the November contracts are the first (§2.1) |

---

## 8. Build steps

| # | Module | Scope |
| --- | --- | --- |
| 4 | `l10n_vn_hr_contract_document` | Forms 01/02 and the annex header: templates; fixed-term number and previous contract (§2.1); the top-level department (§2.7); piece pay and the component's contract text (§2.2); schedule from the calendar (§2.3); insurance (§2.4); notice (§2.5); the `bonus` wording field; snapshot groups extended |
| 5 | `l10n_vn_hr_contract_document` | Forms 05 and 06; the instructor; commitment and cost removed from print and approval; HĐTN |
| 6 | `l10n_vn_hr_contract_document` | The annex's legal-basis line on *Annexes for a Date* (§5) |
| — | Script, outside `addons/` | The new wording, the extra article and the components' contract texts, on the test copy, then production |

**Order:** step 4 and the wording first, so the 36 contracts are approved and printed on the new forms; the
minimum-wage annexes follow in January, after step 6, with *Annexes for a Date*. Pay never waits for any of it.

---

## Change log

| Version | Date | Changes |
| --- | --- | --- |
| 0.1 | 2026-11-20 | First draft: lifecycle, forms with draft wording, data, modules, build steps, questions. |
| 0.2 | 2026-11-20 | Peter's answers taken in; stored PDFs, signed flag, *Approve from Paper* and the payroll checks dropped; new contracts at go-live as new records. |
| 0.3 | 2026-12-05 | The new forms v1/v1.1 (01, 02, 03, 05, 06; 04 and 07) mapped onto the module as built: article by article (§1), the new data (§2), the company's wording (§3), probation and apprenticeship (§4), annexes and the minimum-wage annex (§5), what is left out (§6), questions (§7) and build steps 4–6 (§8). CD-11 to CD-20. The same day, Peter's answers (§7): the calendar printed as it is, the top-level department, no authorised signer, the commitment clause dropped, only labour-form contracts counted. |
