# IE Research Findings — Industry Practice in Garment Sewing

**Version:** v0.1 · 2026-12-10
**Answers:** `IE_Research_Brief_v0.1.md` (questions A1 to C4).
**Purpose:** What published practice says about the problems the IE design has met, as input to the IE design review. It decides nothing.

---

## 0. Evidence and confidence

- **Sources.** Public material on this subject is mostly practitioner articles (often one author), vendor pages and a few academic studies. Vendors do not publish how their systems calculate pay, and factories rarely publish their pay rules. The findings show common patterns, not benchmarks.
- **Confidence** per finding:
  - **High:** several independent sources agree, or a peer-reviewed study.
  - **Medium:** one good source, or several weak ones that agree.
  - **Low:** one weak source, a vendor claim, or general industry knowledge not verified here (marked *general knowledge*).
- **Not read in full:** two PDFs could not be opened in this environment; their abstracts were used instead. Leads that could not be traced are in §5 and are not used as evidence.

---

## 1. Summary

The points that bear most on the design:

1. **Capture.** The usual pattern is a terminal at each workstation and a tag or ticket on each bundle. The operator signs on once per shift, then records each bundle operation; pay is counted per operation × SAM. One record per bundle operation, as in our design, is the norm. (High)
2. **Lost time is recorded at the terminal.** In the shop-floor systems described, the operator logs lost time with a reason at her terminal and a supervisor's tag approves it. This is our original "pause with a reason" channel. It is cheap there because every workstation has a terminal. (Medium)
3. **Bundles are created at cutting, per lay or cut order,** and live as light records under the order: in an ERP add-on, or in a separate shop-floor system. No source was found where each bundle is a full production order with its own stock moves, as in our design (FG-02). (Medium)
4. **Offline tolerance.** A vendor that runs its own sewing floor calls it essential: devices hold days of scans and send them later. This supports the requirement that scanning works offline. (Low, vendor)
5. **Bonus structure.** A guaranteed base, then a bonus that starts above a threshold and grows per point or per minute above it, is the common shape. Example thresholds are 50–60% efficiency; tiered schemes use 70%, 100% and 120%. Our structure matches, and our 70% sits at the high end of the examples. (Medium)
6. **Calculation period.** Daily calculation lets operators game it, for example by holding tickets back for a better day; weekly or monthly calculation removes that. Ours is monthly. (Medium, one peer-reviewed review)
7. **Off-standard time.** It is defined as time on work that has no SMV. The operator is "off incentive" during it, and on-standard time = attended time − off-standard time. It is recorded at the terminal and approved by supervisors. None of the sources mentions a daily cap like our 60 minutes. (Medium)
8. **New styles.** Practice is a lower, day-by-day target efficiency for bonus eligibility on a new style's first days, taken from the factory's own learning curves and set by IE experience. Curves of 3–8 days are cited. No source uses a familiarity score or automatic fitting of curves. (Medium)
9. **Learners.** Practice is a separate, lower level for new workers, or a guaranteed rate. No source was found for a learner factor capped in earned minutes, as our proficiency factor is. (Low)
10. **Quality.** Practice is to count only QC-passed output, or to make the operator repair her own defects in her own time. Both have the same effect as our defect deduction. (Medium)
11. **Skill.** Practice is **one grade per operator** (A/B/C, or "senior operator / operator / junior operator / assistant"). The grade comes from how many operations she can do, of which difficulty, at a required efficiency, assessed by observation or tests plus production efficiency. It is used to allocate work and often to set pay by grade. No source measures skill per operation family by splitting scanned time between families. Our design (a level per family, plus a tier) is more elaborate than anything found. (Medium)
12. **Individual or team.** Group piece rates are common in apparel. A peer-reviewed study of a garment plant found a 14% productivity gain when it moved from individual to team piece rates. Individual pay by output is also widespread in Vietnam. Research on Vietnamese factories links piece-rate pay to higher wages but also to more reported hazards and worse health, especially where pay mixes an hourly rate with piece rates. (High for the studies; how they apply to us is a judgement)

---

## 2. A. Capture

**A1. How work is recorded.** (High)
- **Paper tickets.** The classic system puts a sheet of tickets on each bundle, one ticket per operation, each worth the operation's SAM × the bundle quantity. The operator detaches her ticket when she finishes and sticks it on her pay sheet; earned hours = the sum of the SAM on her tickets [JTATM 2020].
- **In Vietnam,** a payroll vendor describes cutting printing tags per bundle and per operation (style code, operation code, bundle number, quantity, size); workers write their quantity and a supervisor collects and swipes the tickets [HR-ERP Garment].
- **Barcode and QR systems** add each scan to the worker's output and replace end-of-day counting. QC scans defect codes in some of them [Thegioimavach; Scan ERP].
- **RFID systems** put a reader in a terminal at each sewing machine. They use bundle tags, employee tags for sign-on, supervisor tags and operation tags [Online Clothing Study, shop floor control; CGS/Leadtec via Apparel Resources].
- **Counting from machine signals** (thread trims, needle time) exists as research. It misses the handling after the last trim [Tạp chí Công Thương; NIFT via Apparel Resources].

**A2. Devices.** (Medium)
- **RFID systems:** one terminal per workstation, signed on once per shift.
- **QR systems:** the operator's own phone, or shared scanner stations for those without phones [Scan ERP, vendor].
- **Offline:** phones hold 14 days of scans offline. The same vendor warns that a system needing continuous connectivity loses data or blocks operators several times a shift [Scan ERP, vendor].
- **Costs** are not published.

**A3. One record or start and finish.** (Medium)
- **Ticket systems record completion only.** They capture output, not time per operation.
- **Terminal systems also record time:** sign-on and sign-off, bundle work time, idle and lost time. They use it for line balancing, lost-time reports and skill matrices [Online Clothing Study, shop floor control].
- **Time per operation is not used for pay in any source.** Pay uses output × SAM over attended time [JTATM 2020; practitioner formulas].

**A4. Where bundles live.** (Medium)
- **Created at cutting, per lay.** Bundles are made at cutting and labelled with lot, colour or shade, size, bundle number and quantity [Scan ERP; ECOSIRE ERPNext; HR-ERP].
- **ERP add-on:** bundle records under a cutting plan: style → cutting plan → cutting bundle → line production entries per operator [ECOSIRE ERPNext, vendor].
- **Separate system:** a shop-floor app beside the ERP [Scan ERP].
- **Large ERP:** "production orders by bundle, colour and size" in a partner add-on; the model behind it is not described [SAP / Incture, vendor].
- **No source** describes one ERP production order per bundle, with its own stock moves and accounting.

**A5. Corrections.** (Low)
- **Approved adjustments:** managers add hours, correct output and record pay exceptions with a reason; output is checked with team leaders and HR before close [Faceworks, vendor].
- **Manual entry with an audit trail,** and a 2–4 week parallel run of paper and scanning at go-live [Scan ERP, vendor].
- **Error rates, one factory's figures:** about 1 in 200 paper tickets lost to damage, and 6.4% of bundles mixed up in one month [Scan ERP, vendor].
- **Handovers and combined stations:** no published practice found.

**A6. Defects traced to the operator.** (Low)
- Systems record the defect's source operation, through bundle and operation tags or QC scanning defect codes [Online Clothing Study, shop floor control; Thegioimavach].
- How returns from the end of line are routed back to the maker is not published.

---

## 3. B. Incentives

**B1. Types.** (Medium)
- **Types found:**
  - straight piece rate, which "promotes only productivity not the quality";
  - a guaranteed base up to a target, then piece rate;
  - efficiency tiers, such as 70%, 100% and 120% of target, with a separate level for new workers;
  - a bonus of 0–20% of base pay for 67–100% efficiency.

  [Mikes, Apparel Resources 2011]
- **Group piece rates** are common in apparel [PMC study]. Vietnamese payroll vendors support piece rates per operation, per team and per line, and collective piece pay split within a group [EasyHRM, vendor].
- **Prevalence in Vietnam:** no survey found. A vendor states that most Vietnamese garment workers are paid by output rather than a fixed time wage [EasyHRM].

**B2. Computation.** (Medium)
- **Efficiency** = earned minutes ÷ attended minutes, with earned minutes = pieces × SAM [practitioner formulas; JTATM 2020].
- **Threshold:** the bonus starts above a level, with examples of 50% and 60% [practitioner slides].
- **Guaranteed minimum:** the operator gets the higher of earned pay and the guaranteed rate, and the shortfall is paid as "make-up" [JTATM 2020].
- **Daily or weekly:** without controls, daily calculation lets operators hold tickets back; with fraud controlled, daily and weekly make little difference to total pay [JTATM 2020, abstract].

**B3. Time base and off-standard time.** (Medium)
- **Definitions:** off-standard time is time on tasks with no SMV, and the operator is "off incentive" during it. On-standard time = attended time − off-standard time; performance = earned minutes ÷ on-standard time [practitioner workbooks, consistent with GSD usage].
- **Recording:** in terminal systems the operator signs off and logs lost time at the terminal, and a supervisor's tag approves it [Online Clothing Study, shop floor control].
- **No source mentions a cap** on off-standard time.
- **Longer non-production work** (samples, special tasks) is covered by the same definition: time with no SMV is off-standard.

**B4. New styles and learners.** (Medium)
- **New styles:** the eligibility efficiency for the bonus is set lower for the first days, day by day, from a learning-curve database the factory builds from its own lines. The bonus per point stays the same or is slightly higher [Online Clothing Study, 2014, one author].
- **Curve length:** an assembly line may take 7–8 days, a module 3–4 [Online Clothing Study, 2018].
- **No standard curve:** curves are chosen by IE experience, and moving from a simple style to a complex one takes longer.
- **Learners:** a separate, lower level for new workers [Mikes 2011]; a guaranteed rate below target is general.

**B5. Quality.** (Medium)
- Defects are repaired by the operator in her own time, which keeps defect levels low [Mikes 2011].
- In Vietnam, only QC-passed output counts for pay, and repairs are tracked separately [Faceworks, vendor].
- Note: in the US, repair time must legally be paid [US DOL]. Vietnamese rules were not researched.

**B6. Skill paid through the bonus or separately.** (Low)
- **Salary by grade:** in many factories pay follows the operator's grade [Online Clothing Study, grading, one author].
- **Grades set wage floors** in Bangladesh's statutory minimum wage, with sewing operators in grades 1 to 4 [Dhaka Tribune; WageIndicator].
- **A skill multiplier on top of a bonus:** no example found.
- **Paying skill twice:** not discussed in any source.

**B7. Failure modes.** (Medium)
- **Ticket holding** under daily calculation [JTATM 2020].
- **Disputes over the fairness of the rate** [JTATM 2020].
- **The ratchet effect:** if workers believe the rate will be cut once they produce more, they hold back effort [PMC study]. SAM governance guards against it; our spec only changes a SAM for a method change or a proven error (DEC-09, §5.3).
- **Brands pushing SAMs down** make targets harder over time [practitioner slides].
- **Health:** in 109 Vietnamese factories, piece-rate and quota workers had 1.34–2.30 times the odds of reporting a hazard concern compared with hourly workers [Better Work DP 26, 2018]. Workers paid by a mix of hourly and piece rates more often reported worse health, while piece rates went with higher hourly wages in Vietnam, Indonesia and Jordan [ILO / Better Work].

---

## 4. C. Skill

**C1. Levels and certification.** (Medium)
- **How grades are set:** operations are graded A/B/C (critical, skill required, machine, garment area), and operators are graded by how many operations they can do at the required level, and at what efficiency.
- **Example rule:** an A+ operator needs at least 5 B-grade operations, all C-grade operations and 56% efficiency [practitioner sources].
- **How it is assessed:** the operator does the listed operations while efficiency is measured [Online Clothing Study, grading].
- **In law:** Bangladesh's statutory grades are job titles (senior operator, operator, junior operator, assistant operator) whose criteria are not published. Vietnam has a national occupational skill standard for industrial sewing, reported at 5 levels [secondary source, not checked against the original].
- **Formal certification is uncommon;** skills are learned on the job.

**C2. Time per operation type.** (Low)
- **Current practice** rates skill from output quantity and quality [NIFT, Apparel Resources].
- **Machine measures** (stitches per minute, sewing bursts, handling time) are a research proposal [same source].
- **One practitioner** argues that matrices should use generic skills rather than operation names, so allocation can be automated [Apparel Resources].
- **No source** splits scanned time between operation families.

**C3. Link to pay and review.** (Low)
- Pay by grade where workers are salaried [Online Clothing Study, grading].
- Upgrades are used as motivation.
- Review intervals and downgrade rules are not published.

**C4. Versatility.** (Low)
- Highly skilled operators are usually multi-skilled [ICMERE 2017].
- Grades count operations mastered, which builds versatility into the grade.
- No separate versatility pay found.

---

## 5. Gaps and unverified leads

- **Coats Digital (GSD, FastReact, Res.Q):** no public detail on bundle capture or incentive calculation; only vendor case studies.
- **Unverified claim:** "incentives raise productivity only if workers understand the formula and the firm keeps its commitments" appeared in a search summary attributed to a Better Work survey of Vietnamese factories. The source could not be traced, and the paper linked was a different study. General management writing says the same; it is not used as evidence here.
- **Not read in full:** the two PDFs, JTATM 2020 and a published Vietnamese company pay regulation. The regulation turned out to belong to a mould-making company and is not used.
- **Not found:** a daily cap on off-standard time; skill measured per operation family from scanned time; familiarity scoring of new styles; a learner factor capped in earned minutes; how handovers and combined stations are handled.
- **Best remaining source** for Vietnamese practice (B1, B6, C3): Peter's knowledge of how factories nearby pay and grade their workers.

---

## 6. Observations for the design review (not decisions)

| Area | What practice suggests | Design element it bears on |
|------|------------------------|----------------------------|
| Bundles | Light bundle records under the order, created at cutting | FG-02 (bundle = MO) |
| Devices | A terminal per workstation is the norm; shared terminals are the low-cost option | MES device model; with per-workstation terminals, lost time with a reason recorded at the terminal is cheap again |
| Offline | Devices queue scans for days | The capture rules must tolerate conflicts found only when scans sync |
| Off-standard | Time with no SMV is off incentive; recorded at the source, approved, audited; no cap | TD-31/TD-32 grants and the 60-minute cap |
| New styles | A lower eligibility efficiency for the first days from the factory's own curves, set by IE | Ramp classes and profiles: the core matches; the familiarity score and fitting go beyond practice |
| Learners | A lower level for new workers | The proficiency factor with caps per grade |
| Quality | Only QC-passed output counts, or own defects repaired in own time | Defect deduction and repair credit |
| Skill | One grade per operator from operations mastered (by difficulty) at a required efficiency | A level per family, tiers, the time split between families |
| Period | Weekly or monthly, never daily for pay | Monthly: matches |
| Scheme | Individual and group schemes both common; team pay has strong evidence in garments | DEC-01 (individual) |

---

## Sources

- Morrison, Chavarria, Dole, Dole (2020), *Daily Incentive and Jump-base in a Non-Real-Time Apparel Manufacturing Context*, JTATM 11(2): https://jtatm.textiles.ncsu.edu/index.php/JTATM/article/view/15462
- Hamilton, Nickerson, Owan (2003), *Team Incentives and Worker Heterogeneity*, Journal of Political Economy 111(3): https://journals.uchicago.edu/doi/10.1086/374182
- Better Work Discussion Paper 26 (Davis 2018) and related ILO papers on piece-rate pay: https://www.betterwork.org/wp-content/uploads/DP-26-full_Web.pdf, https://www.ilo.org/publications/piece-rate-pay-and-working-conditions-export-garment-sector
- PMC study on group piece rates in apparel: https://pmc.ncbi.nlm.nih.gov/articles/PMC7001908
- Online Clothing Study (P. Sarkar): shop floor control https://www.onlineclothingstudy.com/2017/09/shop-floor-control-system-in-apparel.html; operator grading https://www.onlineclothingstudy.com/2011/12/how-to-grade-sewing-operators.html; target and bonus on initial days https://www.onlineclothingstudy.com/2014/03/how-to-calculate-production-target-and.html; learning curve https://www.onlineclothingstudy.com/2018/01/what-is-learning-curve-in-apparel.html
- Apparel Resources: incentives (Mikes 2011) https://apparelresources.com/business-news/manufacturing/incentives-apparel-manufacturing/; computerized operator evaluation (NIFT) https://apparelresources.com/business-news/manufacturing/evaluating-skills-computerized-evaluation-of-sewing-operators/; Leadtec RFID shop floor control https://apparelresources.com/technology-news/manufacturing-tech/leadtec-rfid-enabled-shop-floor-control-system-100-efficiency-james-hoerig-vice-president-manufacturing-solutions-leadtec-division-cgs/
- ICMERE 2017 paper on operator skill in a sewing section: https://v2.cuet.ac.bd/icmere/files2017f/ICMERE2017-PI-319.pdf
- Practitioner formulas (on/off-standard time): https://www.scribd.com/document/480223149/Mesauring-Efficiency-pdf, https://www.slideshare.net/slideshow/all-in-1-ie-59596982/59596982
- Vendors: Scan ERP https://scanerp.pro/why-paper-bundle-tickets-fail.html; ECOSIRE ERPNext https://ecosire.com/apps/erpnext/erpnext-garment-apparel-manufacturing; SAP / Incture https://www.sap.com/latvia/products/scm/partners/incture-technologies-private-limited-fashion-manufacturing-with-sap-digital-manufacturing.html; Coats Digital case studies https://www.casestudies.com/company/coats-digital/
- Vietnamese vendors and sources: HR-ERP Garment https://thietbichamcong.com.vn/product/phan-mem-quan-ly-luong-san-pham-cho-nghanh-may-mac-hr-erp-garment/; Faceworks https://faceworks.vn/chi-tiet/phan-mem-tinh-luong-theo-smv-cho-nganh-may/; Thegioimavach https://thegioimavach.com/ung-dung-giai-phap-ma-vach-trong-may-mac-thoi-trang/; EasyHRM https://easyhrm.vn/tin-tuc/phan-mem-quan-ly-nhan-su-nganh-may/; Tạp chí Công Thương https://tapchicongthuong.vn/doi-moi-quy-trinh-trien-khai-cong-cu-can-bang-chuyen-tai-doanh-nghiep-may-trong-boi-canh-chuyen-doi-sang-cong-nghe-so-77909.htm
- Bangladesh minimum wage grades: https://www.dhakatribune.com/business/425745/new-pay-structure-for-rmg-workers-who-gets-how
- US DOL on repair time: https://www.dol.gov/whd/apparel_workers.htm

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-10 | First version: findings for questions A1 to C4, with confidence, gaps and observations for the design review. |
