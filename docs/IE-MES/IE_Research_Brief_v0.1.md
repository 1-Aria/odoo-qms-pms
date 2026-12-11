# IE Research Brief — Industry Practice in Garment Sewing

**Version:** v0.1 · 2026-12-10
**Purpose:** A brief for an industry crosscheck before the IE design is re-evaluated from the ground up. It asks how established garment IE and shop-floor systems, and factories in Vietnam and the region, handle the problems our design has met. The findings feed the IE design review (the next document); they inform it and do not decide it.
**Written for** a researcher with no other context: everything needed is in §1.

---

## 1. Context

**The factory.** A Vietnamese garment manufacturer with its own sewing lines:
- about 4,000 garments a day on about 5 lines of 20 to 30 operators;
- bundles of about 50 pieces, 15 to 25 operations per garment;
- Odoo 18 Community as the ERP; standard times (SAM) built in timeSSD, a predetermined-time system for sewing similar to GSD;
- attendance from biometric devices, imported into the ERP.

**What we are building.**
- An **IE module** with two outputs per operator per month: a **suggested efficiency bonus** and a **skill certification**. Payroll is a separate system and decides what is actually paid.
- A **shop-floor capture interface (MES)** that records the data IE needs. It is not designed yet.

**Our current design**, to be checked against practice, not assumed right:
- **Credit:** each operator scans each bundle operation once, badge first and then the operation's coupon on the bundle ticket. She is credited the bundle quantity × the operation's SAM ("earned minutes"). One operator per operation per bundle; operators never enter quantities.
- **Efficiency:** earned minutes ÷ (paid attended minutes − approved off-standard minutes). Off-standard minutes are granted by line leaders for stops such as breakdowns or waiting, capped per day.
- **Bonus:** the month's earned minutes above a threshold (for example 70% of available minutes), times a multiplier by skill tier.
- **Leeway:** a factor on earned minutes for operators still learning an operation type, up to a cap; a lower threshold on the first days of a new style, following a learning curve.
- **Quality:** defective pieces are deducted from the operator who did that operation.
- **Skill:** a level (I, L, U, O) per operation family, from efficiency and defect rate over 60 days; tiers by how many families an operator masters.
- **Bundles:** each bundle is its own manufacturing order in the ERP.

---

## 2. Questions

For each question we want: the common practice, the main variants and when each is used, and what goes wrong in practice. Questions are numbered so findings can refer to them.

### A. Capture: bundles and operations
- **A1.** How do factories record who did which operation on which bundle: paper coupons (gum sheets), barcode scanning, RFID, unit production (hanger) systems? Which is most common in Vietnam and the region for factories of our size?
- **A2.** Devices: a terminal per workstation (the operator logs in once per shift) or shared terminals per line or section? Costs, failure modes, and how they cope with poor Wi-Fi or offline periods.
- **A3.** One scan per operation, or start and finish? Is time per operation captured at all, and what is it used for?
- **A4.** Where do bundles live: in the ERP (one production order per bundle) or in the shop-floor system, under a cut order or production order held in the ERP? Where are bundles created and tickets printed?
- **A5.** How are these handled, and who approves the correction: a forgotten scan, a bundle handed over halfway, a wrong scan, several operations done at one station?
- **A6.** How are defects recorded and traced to the operator who caused them: inline inspection, end of line, final audit; by scanning the bundle ticket or by hand?

### B. Incentive schemes for sewing operators
- **B1.** Which schemes are used: piece rate per operation, individual efficiency bonus, line or group bonus, a mix? How common is each in Vietnam?
- **B2.** How is the bonus computed: a threshold then linear, steps (slabs), a guaranteed base? Daily, weekly or monthly?
- **B3.** What is the time base: attended time, on-standard time? How is off-standard time recorded (breakdowns, waiting for work, material shortage, meetings, training), and how is longer non-production work handled (samples, special tasks, work away from the line)? Who records and approves it, and is it capped?
- **B4.** What allowance is given on new styles (learning-curve tables, reduced targets for the first days) and to new or moved operators? For how long, and decided by whom?
- **B5.** How does quality affect the bonus: deduction per defect, a quality gate, a multiplier?
- **B6.** Is skill rewarded through the bonus (a multiplier), through a separate skill or grade allowance, or both? If both, how do factories avoid paying the same skill twice?
- **B7.** Known failure modes (gaming, disputes, operator distrust, supervisor favouritism) and the safeguards that work in practice.

### C. Skill matrix and certification
- **C1.** How are skill levels defined (ILUO, 1–5 grades, grades per operation type) and certified: from production data, skill tests or time studies, supervisor rating, or a mix?
- **C2.** What data measures skill per operation type when an operator does several operations in a day? How is her time split between them, if at all?
- **C3.** How do skill levels link to pay, how often are they reviewed, and how are downgrades handled?
- **C4.** How is versatility (multi-skilling) measured and rewarded?

---

## 3. Where to look

- **IE software vendors:** Coats Digital (GSD, FastReact), WFX, and shop-floor or bundle-tracking systems (barcode and RFID), including any widely used in Vietnam.
- **Practitioner literature:** garment IE handbooks and training material, and ILO / Better Work research on pay, incentives and productivity in garment factories, especially in Vietnam.
- **Vietnamese sources**, for example: *lương sản phẩm theo công đoạn*, *phiếu công đoạn may*, *thưởng năng suất công nhân may*, *ma trận kỹ năng công nhân may*, *phần mềm quản lý chuyền may*, *quét mã vạch bó hàng*, *RFID chuyền may*.

---

## 4. What we would like back

- **Per question:** the practice found, its variants with the conditions they suit, sources with links, and a confidence level.
- **Separated:** evidence from practice or research, and vendor marketing claims.
- **A short summary:** the patterns most relevant to a factory of our size, and every finding that contradicts or questions our current design (§1).
- **No design for our system is needed.** Observations of the kind "factories that do X usually avoid Y, because Z" are welcome.

**Out of scope:** labour law and statutory pay; costing and quotation (cost per minute, CM cost); planning and scheduling beyond what touches bundles; vendor pricing.

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-10 | First version, for the ground-up re-evaluation of the IE design. |
