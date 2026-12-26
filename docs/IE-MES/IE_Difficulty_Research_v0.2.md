# IE Module — Difficulty Research: Operations and Styles

**Version:** v0.2 · 2026-12-25
**Basis:** `IE_Business_Logic_Spec_v1.1.md` (§3.5 grades, §8.2–8.3 ramp classes, §9.5 grade) and `IE_Framework_Rationale_v1.1.md` (2026-12-25 copy).
**Purpose:** Research on how garment manufacturing assigns difficulty to operations and to styles, and what that means for a standardised method in IE. This note contains no rules.

**The document set of this work:**

| Document | Holds |
|----------|-------|
| `IE_Difficulty_Research_v0.2.md` (this note) | Findings, sources, implications, and the direction Peter chose (§5) |
| `IE_Difficulty_Grading_Framework_v0.1.md` | The proposed functional framework: definitions, family grading, the grade ladder, the style class, validation |
| `IE_Difficulty_Change_Proposal_v0.1.md` | The changes to the spec and rationale that the framework needs, for the main project to review and adopt |

The main project owns the spec. Nothing here changes it until the main project adopts the proposal.

---

## 1. The question, as the current design asks it

Difficulty appears twice in spec v1.1:

| Where | What it is | What it decides today |
|-------|-----------|-----------------------|
| **Family grade A/B/C** (§3.5, DEC-11) | Operation difficulty, judged once per family by four questions | Only whether a family is **Grade A**: G3 needs ≥ 1 qualified Grade A family, G4 ≥ 2 (§9.5). B vs C changes nothing. |
| **Style ramp class R1–R3** (§8.2–8.3, DEC-13) | Style difficulty, set by the IE on the style | The ramp curve of a new run, before familiarity lowers it |

So the research needs to answer two practical questions:
1. **What makes a family Grade A,** in a way two IEs would agree on, and that the factory's data can check? It feeds skill pay through the grade.
2. **What makes a style R1, R2 or R3,** judged on the style's intrinsic difficulty? Novelty to the line is already handled by familiarity.

---

## 2. Findings

### 2.1 Operation grading in garment practice: judgement on a few standard factors
- **The common practice.** Factories grade operations A/B/C (or skilled / semi-skilled / unskilled) on four bases:
  - critical or non-critical;
  - the skill level required;
  - the machine (single-needle lockstitch, overedge, semi-automatic, flatlock);
  - the area of the garment where the operation is.
  ([Online Clothing Study](https://onlineclothingstudy.com/how-to-grade-sewing-operators/) and [Garments Merchandising](https://garmentsmerchandising.com/how-to-grade-sewing-machine-operators/). A [skill-requirement study](https://www.researchgate.net/publication/318982570_Skill_Requirement_Analysis_at_the_Production_Floor_in_Readymade_Garment_Industry) appeared in search results with the same bases, but its page could not be opened, so it is not relied on.)
- **Typical lists** (shirt factory, Online Clothing Study):
  - **Grade A:** attach neck band and collar, match and set collar, close cuff, attach pocket.
  - **Grade B:** attach yoke and edge stitch, attach side seam, sew dart.
  - **Grade C:** run-stitch neck band, sew pleats, locking operations.
- **What the sources do not give.** None of them gives scoring rules, degree definitions or thresholds. The grade is the IE's judgement on the factors. Our §3.5 is already this practice, with a more explicit A/C guideline than most sources.
- **Operator grading counts operations of every grade.** A common scheme grades operators by how many A, B and C operations they can do and at what efficiency ([Garments Merchandising](https://garmentsmerchandising.com/how-to-grade-sewing-machine-operators/)). Its table, in short:

  | Operator grade | Operations required | Efficiency |
  |----------------|---------------------|------------|
  | A | more than 5 A, at least 5 B, all C | 52% |
  | B | at least 2–3 A, at least 4–5 B, all C | 50% |
  | C | at least 5 B, at least 4 C | 45% |
  | D | a trainee who can do some B or C operations | — |

  **B and C operations decide the lower grades,** where most workers are. The same source's shirt example puts closing the collar and cuffs and attaching the front pocket in A; joining shoulders, side seams and sleeves in B; locking, run-stitching, gathering and cuff hemming in C.
- **A quality gate is common.** A fast operator with many defects is not graded A, and the A-grade operators get the operations with the most work content and the bottleneck ([Textile Notes](https://textilenotes.com/industrial-engineering/skill-matrix)).
- **Our G1–G4 rule (§9.5)** follows the same counting pattern at the top (Grade A families for G3 and G4), but gives B and C no role below G3.

### 2.2 A formal grading standard for sewing work exists: US Federal Wage System 3111
The US federal job grading standard for sewing machine operating is the only formal, published standard found. It grades sewing work into levels:
- **Grade-determining factors:** skill, knowledge and responsibility, plus physical effort and working conditions.
- **What does not decide the grade:** the type of item, the machine used and the job's location do not decide the grade by themselves. *"It is not the type of machine used, but the operation performed that is important in grading."*
- **The grade levels,** in short:

| Level | Work |
|-------|------|
| Grade 3 | Mainly straight or slightly curved stitching on utility items, where serviceability matters more than appearance |
| Grade 4 | Frequent alignment and positioning (irregular shapes, corners, topstitching, buttonholes, double-needle joins); appearance counts; some slippery fabrics |
| Grade 5 | Items of moderate complexity with many parts (shirts, dress trousers); precision needed for appearance; must understand how the item is constructed |
| Grade 6 | Complex, heavy or bulky lined garments with several layers; setting sleeves, tapering seams without changing the shape; more judgement and physical effort |

([FWS Job Grading Standard 3111](https://corpora.tika.apache.org/base/docs/govdocs1/457/457865.pdf), 1971.)

**What it adds for us:** degree descriptors that can be written down. It also says plainly that the machine is not a difficulty factor. That matches our model, where automatic machines are handled by the *skill-evaluated* flag (DEC-12) and need not sit inside the difficulty score.

### 2.3 How to make judgement consistent: the point-factor method
The standard method for grading jobs consistently is point rating (point-factor job evaluation):
- choose factors and define degrees for each;
- give points per degree;
- add each job's points;
- group the totals into grades by point ranges.

([ILO, Job Evaluation](https://webapps.ilo.org/public/libdoc/ilo/P/09602/09602(1969-100-4)341-357.pdf); [EBSCO step-by-step guide](https://www.ebsco.com/sites/default/files/acquiadam-assets/Pathways-to-Research-Business-Sample-Job-Evaluation.pdf).) It is designed for whole jobs, not sewing operations, but the mechanics carry over. Written degrees make two IEs give the same grade, and a recorded score shows why a family is A.

### 2.4 Measured difficulty: what the evidence links it to
- **Learning time rises with the operation's grade.** Apparel Resources grades operations into four skill levels, with days to reach 75% efficiency: about 24 days for the hardest level (e.g. pocket setting, collar topstitch on shirts), then 20, 16 and 12 days. This is reported second-hand by [ScanERP](https://scanerp.pro/blog/training-new-sewing-operators.html); the original article was not reached.
- **Measured complexity predicts defects and variable times.** A Chinese study of 96 sewing processes scored four kinds of complexity: action, posture keeping, perceived and cognitive ([Li et al., Heliyon 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10006435/)).
  - **Action complexity** correlated with defect rate at r = 0.501 and with time fluctuation at r = 0.654. Action complexity is the variety of motions: positioning, alignment and handling.
  - **Cognitive complexity** correlated with defect rate at r = 0.415 and with time fluctuation at r = 0.577. It is the information the operator must process.
  - **Posture keeping and perceived complexity** correlated only weakly.
  - **Caveat:** the sample was 7 experienced workers in one company.
- **Complexity changes how people learn and forget.** In a textile assembly plant, task complexity (method, machine and material) significantly affected learning and forgetting rates ([Nembhard 2000](https://iro.uiowa.edu/esploro/outputs/journalArticle/The-Effects-of-Task-Complexity-and/9984187063002771)). A related study found that **the spread between individuals grows with complexity**: learning rates, forgetting rates and steady-state productivity vary more on complex tasks ([Nembhard & Osothsilp 2002](https://iro.uiowa.edu/esploro/outputs/journalArticle/Task-complexity-effects-on-between-individual-learningforgetting/9984187065302771)).
- **Vietnamese data.** A Đồng Nai study followed 45 new workers on three operations (placket topstitch, vent topstitch, hem coverstitch) for 226 days. It analysed how the operation's characteristics and the machine shape the learning curve ([ResearchGate](https://www.researchgate.net/publication/373293415_Data_Analysis_in_Garment_Manufacturing_-_PHAN_TICH_DU_LIEU_CONG_NHAN_NGANH_MAY_MAC_DE_DU_BAO_HIEU_QUA_SAN_XUAT_TAI_MOT_DOANH_NGHIEP_O_DONG_NAI)).

**Reading:** the evidence points to three observable signs of a hard operation:
1. a longer time for learners to reach standard;
2. a higher defect rate;
3. a wider spread between workers.

IE will record all three per family once it runs: earned minutes until qualification, the defect rate per worker and family, and the spread of family efficiencies.

### 2.5 Local practice: Vietnam and China
- **Vietnam.** The technical process sheet assigns each operation a *cấp bậc công việc* (job grade) according to how complex it is. Line layout then groups operations of the same worker grade, machine type and kind of work ([lecture notes on line design](https://www.slideshare.net/slideshow/giao-trinh-tk-chuyen-ql-chuyen-70422785/70422785); [Công nghệ may trang phục 2](https://www.slideshare.net/slideshow/ti-liu-chuyn-ngnh-may-bi-ging-cng-ngh-may-trang-phc-2-ngc-quyn-229288363/229288363)).
  - A national occupational skill standard for industrial sewing has 5 levels ([CareerLink](https://www.careerlink.vn/cam-nang-viec-lam/tu-van-nghe-nghiep/tho-may-la-gi)). Its operation lists were not reached.
  - In practice, grading still rests on the technologist's judgement of complexity.
- **China.** Piece rates differ by operation difficulty: a collar costs more than a plain seam. Some schemes multiply rates by a "difficulty coefficient" (难度系数) ([ihr360](https://www.ihr360.com/hrnews/20241220932.html); [58mhg](https://www.58mhg.com/forum/article/200.html)). The sources are HR and ERP blogs and give no grading method.

### 2.6 Style difficulty: groups by type and complexity, no standard index
- **Practice groups styles to build curves.** The usual advice is to record daily efficiency from day one of every style and to group styles by type and complexity (basic T-shirts, polos, woven shirts, jackets). Simple styles with experienced operators ramp in two or three days; complex styles can take a week or more ([Ordnur](https://ordnur.com/industrial-engineering-ie/learning-curve-in-garment-industry/)).
  - An Indian factory study gives 4–5 days to the blocked efficiency "depending on the complexity of the style" ([Academia](https://www.academia.edu/6364530/understanding_production_activities_of_garment_manufacturing_industry_in_india)).
  - Factories use "efficiency ladders" set from data and managers' experience ([Analysis of Efficiency Ladders, IEEE](https://ieeexplore.ieee.org/document/7780268/)).
- **Factors cited** for slow ramp-up: more operations, fine tolerances and tricky fabrics (Ordnur); how different the new style is from the last and how much training it needs ([ODMYA](https://news.odmya.com/2025/06/03/how-to-calculate-hourly-production-target-in-garment-industry/)).
- **Total SAM is not a difficulty measure.** A Sri Lankan study of batch sewing lines found that a style's raw processing time (the sum of its operation times) did not affect efficiency. The learning curve was hyperbolic, and product-type changes had a larger adverse effect ([Empirical analysis of learning curves](https://www.researchgate.net/publication/297962374_Empirical_Analysis_and_Modeling_of_Learning_Curve_in_The_Apparel_Manufacturing_Industry)). The same authors fitted separate curves for "new" and "repeat" style categories ([Forecasting accuracy of learning curves](https://www.researchgate.net/publication/309463907_Forecasting_Accuracy_of_Learning_Curves_in_Apparel_Industry)).
- **No garment style-complexity index was found.** In general assembly, a structural complexity index (parts, interfaces, architecture) predicts initial time and initial defects by a power law ([Verna, Genta & Galetto 2023](https://iris.polito.it/bitstream/11583/2981138/1/Poduct%20complexity%20and%20Human%20learning_10-1108_JMTM-04-2023-0135.pdf)). It is a laboratory study on non-garment products.

### 2.7 What systems provide
- **timeSSD,** the standard data tool we use, stores SAM, machine, product and section per method, but no difficulty or grade (our TimeSSD Data export, 2026-10-20).
- **No IE or ERP vendor** was found that computes operation or style difficulty. Where a system has a grade field, it holds a judgement.

### 2.8 Evidence quality
- **Practice sources** (§2.1, §2.5, §2.6) are trade articles and blogs. They agree with each other, but none is a standard.
- **The FWS standard** (§2.2) is formal but old, and US-government specific.
- **The empirical studies** (§2.4, §2.6) are peer-reviewed, but small or single-company.
- **The 24/20/16/12-day table** is second-hand.

**Conclusion:** there is no industry standard to adopt. A defensible method has to be built from:
- the common factors;
- written degree descriptors;
- validation against the factory's own data.

---

## 3. What this means for the current design

1. **The four §3.5 factors match practice, but "Machine" doesn't belong in difficulty.** FWS 3111 says the operation, not the machine, decides the grade. Our model already separates automatic work through the *skill-evaluated* flag (DEC-12), so the machine factor duplicates the flag.
2. **Material belongs to the style, not the family.** FWS and the studies treat fabric (slippery, layered, bulky) as a difficulty factor. Families are style-independent, so the same collar setting is harder on a slippery fabric in one style than on cotton in another. Fabric fits the style's class, not the family's grade.
3. **Positioning and handling, and judgement, are the factors with evidence.** They correspond to action and cognitive complexity in the Heliyon study, and to FWS grades 4–6 ("alignment and positioning", "understand how the item is constructed").
4. **The grade can be checked against data IE will hold:**
   - the earned minutes learners need to qualify;
   - the defect rate;
   - the spread between workers, per family.

   This is the factory's own version of the 24/20/16/12-day pattern.
5. **The R1–R3 definitions mix novelty with difficulty.**
   - R1 ("construction the plant handles routinely") and R2 ("new construction") describe novelty to the plant. R3 ("hard construction or difficult fabric") describes difficulty.
   - Novelty to a line is already handled by familiarity (§8.2), and novelty to the plant by the IE's override.
   - The practice found groups styles by type and complexity, not by novelty.
6. **Total SAM should not drive the style class** (§2.6). The share of the style's work in hard families, fabric and construction features are better candidates.

---

## 4. The purposes of an operation grade, and whether v1.1's use suffices

In standard practice an operation grade does four jobs:

| Purpose | Practice | Spec v1.1 |
|---------|----------|-----------|
| Grading operators (and through that, skill pay) | Counts of A, B and C operations per operator grade (§2.1) | Only the Grade A count, for G3 and G4 (§9.5) |
| Allocation | A-grade operators on the heaviest operations and the bottleneck (§2.1) | Reads proven families directly, which is more precise than matching grades |
| Training paths | From C to B to A operations | HR reads proven families |
| Piece-rate differentiation | Difficulty coefficients in some piece-rate schemes (§2.5) | Not used: the bonus is in earned minutes (DEC-10) |

**Gaps for skill pay, the one purpose that reads the grade:**
- **Difficulty is invisible below G3.** G2 is any two families, so two C families equal two B families. Most workers will be at G1 or G2.
- **Grade A mixes consequence with difficulty.** A = critical and (precision or visible). "Visible" is about the consequence of a defect, not skill, so a visible but easy seam can lead to G3. Since the grade pays for skill, A should mean hard to do well, with consequence as a second condition.

---

## 5. Direction chosen (Peter, 2026-12-25)

| # | Question | Decision |
|---|----------|----------|
| 1 | Grade scale | **Keep A/B/C and give B a role in the ladder** (option b): G2 needs at least one B or A family. Grade A is defined by difficulty, with consequence as a second condition. |
| 2 | Machine as a grade factor | **Dropped.** The machine belongs to the method (timeSSD carries it there); a family has one machine type (DEC-38), and the skill-evaluated flag follows from it. |
| 3 | Fabric | **Out of the family grade,** onto the style. Spec v1.1 §3.5 had it in "Precision and handling" ("difficult fabric?") and in R3. |
| 4 | Style class | **Intrinsic to the style.** Familiarity is handled by the line's history of runs, as already adopted (DEC-13, 2026-12-15). The class wording ("handles routinely", "new construction") still reads as novelty and is to be rewritten. |
| 5 | Style attributes | **Agreed:** fabric handling and construction features on the style. |
| 6 | Validation reports | **Agreed:** the family and style checks join the shadow-mode watch list. |
| 7 | Levels | **Family, method, operation,** following timeSSD's convention: family = the unit of skill (e.g. *Seam join*); method = the standard (shoulder join, side seam), with its SAM and machine; operation = a method's use in one style's OB. A style difference that changes the time becomes a method variant. |
| 8 | Where difficulty is assigned | **On the family,** graded by the IE with the rubric, its methods serving as evidence. A method clearly harder than the rest of its family does not carry over and belongs in another family. |

The framework that follows from these decisions is in `IE_Difficulty_Grading_Framework_v0.1.md`, and the changes it needs are in `IE_Difficulty_Change_Proposal_v0.1.md`.

---

## Sources

**Practice**
- Online Clothing Study, *How to grade sewing operators*: https://onlineclothingstudy.com/how-to-grade-sewing-operators/
- *Skill Requirement Analysis at the Production Floor in Readymade Garment Industry*: https://www.researchgate.net/publication/318982570_Skill_Requirement_Analysis_at_the_Production_Floor_in_Readymade_Garment_Industry
- Garments Merchandising, *How to grade sewing machine operators*: https://garmentsmerchandising.com/how-to-grade-sewing-machine-operators/
- Textile Notes, *Operator skill matrix*: https://textilenotes.com/industrial-engineering/skill-matrix
- ScanERP, *Training new sewing operators* (citing Apparel Resources): https://scanerp.pro/blog/training-new-sewing-operators.html
- Ordnur, *Learning curve in garment industry*: https://ordnur.com/industrial-engineering-ie/learning-curve-in-garment-industry/
- *Understanding production activities of garment manufacturing industry in India*: https://www.academia.edu/6364530/understanding_production_activities_of_garment_manufacturing_industry_in_india
- ODMYA, *How to calculate hourly production target*: https://news.odmya.com/2025/06/03/how-to-calculate-hourly-production-target-in-garment-industry/

**Standards and methods**
- US Federal Wage System, *Job Grading Standard for Sewing Machine Operating, 3111* (1971): https://corpora.tika.apache.org/base/docs/govdocs1/457/457865.pdf
- ILO, *Job evaluation for white-collar workers*: https://webapps.ilo.org/public/libdoc/ilo/P/09602/09602(1969-100-4)341-357.pdf
- EBSCO, *Job evaluation: point factor method*: https://www.ebsco.com/sites/default/files/acquiadam-assets/Pathways-to-Research-Business-Sample-Job-Evaluation.pdf

**Studies**
- Li et al., *Evaluating sewing operation complexity and its influence on sewing operation quality*, Heliyon 2023: https://pmc.ncbi.nlm.nih.gov/articles/PMC10006435/
- Nembhard, *The effects of task complexity and experience on learning and forgetting: a field study*, Human Factors 2000: https://iro.uiowa.edu/esploro/outputs/journalArticle/The-Effects-of-Task-Complexity-and/9984187063002771
- Nembhard & Osothsilp, *Task complexity effects on between-individual learning/forgetting variability*, 2002: https://iro.uiowa.edu/esploro/outputs/journalArticle/Task-complexity-effects-on-between-individual-learningforgetting/9984187065302771
- *Empirical analysis and modeling of learning curve in the apparel manufacturing industry*: https://www.researchgate.net/publication/297962374_Empirical_Analysis_and_Modeling_of_Learning_Curve_in_The_Apparel_Manufacturing_Industry
- Ranasinghe et al., *Forecasting accuracy of learning curves in apparel industry*: https://www.researchgate.net/publication/309463907_Forecasting_Accuracy_of_Learning_Curves_in_Apparel_Industry
- *Analysis of efficiency ladders used in apparel manufacturing line performance forecasting*: https://ieeexplore.ieee.org/document/7780268/
- Verna, Genta & Galetto, *Effects of product complexity on human learning in assembly and disassembly operations*, 2023: https://iris.polito.it/bitstream/11583/2981138/1/Poduct%20complexity%20and%20Human%20learning_10-1108_JMTM-04-2023-0135.pdf
- *Phân tích dữ liệu công nhân ngành may mặc để dự báo hiệu quả sản xuất tại một doanh nghiệp ở Đồng Nai*: https://www.researchgate.net/publication/373293415_Data_Analysis_in_Garment_Manufacturing_-_PHAN_TICH_DU_LIEU_CONG_NHAN_NGANH_MAY_MAC_DE_DU_BAO_HIEU_QUA_SAN_XUAT_TAI_MOT_DOANH_NGHIEP_O_DONG_NAI

**Vietnam and China**
- *Giáo trình thiết kế chuyền, quản lý chuyền*: https://www.slideshare.net/slideshow/giao-trinh-tk-chuyen-ql-chuyen-70422785/70422785
- *Bài giảng Công nghệ may trang phục 2*: https://www.slideshare.net/slideshow/ti-liu-chuyn-ngnh-may-bi-ging-cng-ngh-may-trang-phc-2-ngc-quyn-229288363/229288363
- CareerLink, *Thợ may là gì*: https://www.careerlink.vn/cam-nang-viec-lam/tu-van-nghe-nghiep/tho-may-la-gi
- ihr360, 服装厂按件计薪软件有哪些计件方式: https://www.ihr360.com/hrnews/20241220932.html
- 58mhg, 工厂如何计算计件工资: https://www.58mhg.com/forum/article/200.html

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-25 | First version: findings on operation and style difficulty, implications for spec v1.1, a candidate framework and the decisions needed. |
| 0.2 | 2026-12-25 | Operator-ladder detail added (§2.1); an unopened source marked as not relied on; §4 replaced by the purposes of a grade and v1.1's gaps; §5 records Peter's decisions; the candidate framework moved to its own document. |
