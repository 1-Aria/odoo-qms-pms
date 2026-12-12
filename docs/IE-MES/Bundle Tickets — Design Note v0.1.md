# Bundle Tickets — Design Note

**Version:** v0.1 (draft) · 2026-12-12
**Status:** For Peter's review. Decisions are recorded in the MES specification's decision log (§0), which owns them. This note gathers what they rest on.
**Purpose:** Everything about bundles and their tickets in one place:
- what practice teaches;
- the bundle's life under the MO;
- one ticket per section, for parts sewn in parallel;
- how sections relate to the master data already designed (timeSSD's shape, the QMS catalog);
- what a coupon carries and how it is printed;
- media, printers and scanners;
- the pilot that settles what is still open.

**Companions:**
- `MES_Specification_v0.1.md` §4 (bundles and tickets) and §5.6 (wrong scans).
- `IE_Technical_Design_v1.0.md` §3.2–3.3 (TD-57, TD-63) and §5.2 (IE master data).
- `IE_Research_Findings_v0.1.md` §1, §2 (A1, A2, A4).
- `TimeSSD Data.xlsx` (the sample of timeSSD's sheets, whose shape IE master data follows).
- The module doc `docs/modules/mes_capture.md`, which specifies the code.

**Conventions:**
- `[P]` is a setting.
- A **section** is a stage of sewing on one component of the garment (collar, sleeve, front …) or on the joined garment (assembly). It has the shape of timeSSD's *Group*.
- A **joining operation** brings two or more sections' work together.

---

## 0. Decisions

| ID | Decision | Status |
|----|----------|--------|
| MES-07 | Bundles are records under the MO, generated at cutting, each with tickets carrying one coupon per OB operation | Agreed 2026-12-10 |
| MES-08 | Start scan, plus a finish scan of the same coupon; coupons stay on the ticket | Agreed 2026-12-11 |
| MES-12 | Undo of the last scan within 60 s, against a wrong coupon | Agreed 2026-12-11 |
| TD-37 | IE master data is entered by hand in timeSSD's shape; nothing is derived from timeSSD | Agreed 2026-10-22, kept in technical design v1.0 |
| DEC-38 | IE master data keeps timeSSD's structure: machine types, families on one machine type, product types; sections belong to capture (spec) | Agreed 2026-12-12 |
| TD-57 | Coupon code `M<bundle id>-<operation id>` | Agreed 2026-12-12 |
| TD-63 | Bundles of an MO marked done with a backorder move to the backorder | Agreed 2026-12-12 |
| MES-22 | **One ticket per section.** Each OB operation may name a section, shaped like timeSSD's Group. A bundle prints one ticket per section, each carrying that section's coupons and the bundle's shared number. Joining operations carry the section that continues after the join (§4) | Agreed 2026-12-12 (part tickets); one ticket per section 2026-12-12 |
| MES-23 | **The coupon symbology is a company setting,** Code 128 by default, QR as the alternative. The coupon's content is the same either way (§6.2) | Agreed 2026-12-12 |

---

## 1. Scope

**In scope:**
- generating bundles from an MO;
- numbering;
- sections and their tickets;
- how sections relate to other master data;
- coupon content and symbology;
- the ticket layout;
- media, printers and scanners;
- the pilot.

**Out of scope:**
- what happens when a coupon is scanned, which is judging (MES specification §6);
- the terminal (MES specification §5).

---

## 2. What practice teaches

Confidence as in `IE_Research_Findings_v0.1.md` §0. Most of this is practitioner material and general industry knowledge; little is published in depth.

| # | Finding | Confidence |
|---|---------|------------|
| P1 | **The ticket per bundle is the norm.** In the progressive bundle system, bundles of cut parts move from operation to operation, each with a ticket: a strip of coupons, one per operation, showing style, size, bundle number, quantity and operation. Operators tore off their coupon and stuck it on a pay sheet. Barcode systems keep the ticket and replace the tearing off with a scan. | High |
| P2 | **Tickets are printed at cutting,** when the cut parts are counted, matched and bundled. A Vietnamese vendor describes tags printed per bundle and per operation, with style code, operation code, bundle number, quantity and size. | Medium |
| P3 | **Components sewn in parallel travel with their own tickets.** Collars, cuffs, sleeves and fronts are prepared in parallel and joined in assembly. Each component bundle carries its own ticket, under the same bundle number. timeSSD's sample organises every style's methods the same way, into sections per product type (e.g. Shirt Front, Back, Collar, Sleeve, Cuff, Assembly, Finishing). | Medium, general knowledge and the timeSSD sample |
| P4 | **The bundle number is the matching key.** All components of a bundle are cut from the same plies of the lay, so they share shade and size. Joining components from different bundles risks a visible shade difference. The bundle number and size are therefore printed large on every ticket. | Medium, general knowledge |
| P5 | **Tickets get lost and bundles get mixed up.** One vendor reports about 1 in 200 paper tickets lost or damaged, and 6.4% of bundles mixed up in a month at one factory. | Low, vendor |
| P6 | **Digitise the ticket, keep the system.** Practitioners advise keeping the bundle system operators already know and adding a barcode to the ticket, rather than changing the way the floor works. | Low, practitioner |

**What this means here:**
- **P1 and P2:** our design already follows them.
- **P3 and P4:** they lead to one ticket per section (§4).
- **P5:** it is why the review list and credits by hand exist; a lost ticket costs a supervisor's action, never a worker's pay.

---

## 3. The bundle's life

| Stage | What happens |
|-------|--------------|
| **Cutting** | The planner generates the MO's bundles in the back office:<br>• **by size:** a bundle size `[P 50]`, the last bundle taking the remainder; or<br>• **by list:** one quantity typed per bundle, from the cut.<br>Shade and line are entered for the bundles generated together. Numbers run 1, 2, 3 … within the MO. The difference between the bundled total and the MO quantity is shown, never refused. |
| **Printing** | Each bundle's tickets are printed: one per section (§4). The first print fixes the bundle's quantity, because every credit uses it. A reprint carries the same codes. |
| **Sewing** | Each ticket travels with its section's component bundle. At a joining operation, the worker waits for the bundle's other components, matched by bundle number and size, then scans the coupon on the ticket of the section that continues. |
| **A wrong quantity after printing** | The bundle is cancelled with a reason and a new one is generated and printed. Scans of the old tickets go to the review list as scans of a cancelled bundle. |
| **MO cancelled** | Its open bundles are cancelled. |
| **MO done with a backorder** | Its open bundles that are not finished move to the backorder MO, keeping their names and tickets (TD-63). |
| **MO split or merged** | Refused while the MO has open bundles. |
| **MO done** | Its bundles stay valid for late scans; their operations without a credit go to the review list. |

**The bundle's name** is `<MO name>-<number>`, e.g. `WH/MO/00412-03`. It is fixed when the bundle is created: a backorder renames its MO, and the printed tickets must keep matching.

---

## 4. One ticket per section (MES-22)

### 4.1 The rule
- **On the OB:** the IE gives each BoM operation a section, from one list of sections (§5). The IE knows the sections of each style.
- **One ticket per section:** a bundle prints one ticket for each section its operations name, in the order of each section's first operation in the OB.
- **Operations without a section** go on one ticket of their own, titled with the style. A style whose operations name no section therefore gets a single ticket.
- **The IE defines sections the way components move on the floor.** Each section is one ticket, so sections are as coarse or as fine as the tickets should be. A shirt might use *Collar*, *Sleeve*, *Front* and *Body* (3–4 tickets per bundle) rather than timeSSD's seven sample sections.
- **Joining operations** carry the section that continues after the join, usually the body or assembly section. The IE decides this per operation.

### 4.2 Example (illustrative)
A shirt with 12 operations and four sections:

| # | Operation | Section |
|---|-----------|---------|
| 1 | Collar run-stitch | Collar |
| 2 | Collar turn and topstitch | Collar |
| 3 | Sleeve placket | Sleeve |
| 4 | Sleeve hem | Sleeve |
| 5 | Front placket | Front |
| 6 | Pocket attach | Front |
| 7 | Back yoke attach | Body |
| 8 | Shoulder join | Body |
| 9 | Collar attach | Body |
| 10 | Sleeve attach | Body |
| 11 | Side seam | Body |
| 12 | Bottom hem | Body |

**Tickets printed for each bundle:**
- *Collar*, 1 of 4: coupons 1–2;
- *Sleeve*, 2 of 4: coupons 3–4;
- *Front*, 3 of 4: coupons 5–6;
- *Body*, 4 of 4: coupons 7–12.

**How the tickets move:** the fronts join the body at the shoulder (8), the collar at 9, the sleeves at 10. From then on, only the *Body* ticket travels with the garment.

### 4.3 Coupon numbers
- Each coupon shows the operation's number in the whole OB (1–12 above), not its position on its own ticket. "Operation 9" then means the same thing on every ticket, on the OB sheet and on the line.
- Each ticket shows "*n* of *N*", so a bundle can be checked for a missing ticket.

### 4.4 What does not change
- **Coupon codes** identify bundle × operation, whatever ticket they are printed on. Scans, credits and judging never see the ticket layout.
- **Changing sections later:** moving an operation to another section, renaming sections or reprinting changes nothing that has been captured.
- **The bundle's last operation** is still the OB's last operation by sequence. It drives the review list's unscanned check and the backorder rule, so the IE keeps the final operation last in the OB.

---

## 5. Sections and the master data around them

### 5.1 What already exists
Sections are not new to the design. Their history, and the related vocabularies:

| Source | What it holds | Status |
|--------|---------------|--------|
| timeSSD *Group* sheet (`TimeSSD Data.xlsx`) | Sections per product type, coded per product type: *SHR01 Shirt Front, SHR02 Shirt Back, SHR03 Shirt Collar, SHR04 Shirt Sleeve, SHR05 Shirt Cuff, SHR06 Shirt Assembly, SHR07 Shirt Finishing*. Each timeSSD method names its Group | The sample whose shape IE master data follows (TD-37) |
| timeSSD *Parts* sheet | Garment components with their own codes: *B0101 Collar, B0102 Collarstand, D0101 Cuff, D0301 Front …* | The same vocabulary as QMS object parts (§5.3) |
| Technical design v0.4 §3.2 (`Archive/`) | `ie.section`, shaped like timeSSD's Group: code, name, product type, and a stage (preparation / assembly / finishing) for the precedence builder. Every method had a required section | Superseded |
| Design review v0.1 (`IE_Design_Review_v0.1.md`) | Its summary dropped product types, sections, machine types and the precedence builder from IE v1, without a decision of its own | Reversed 2026-12-12 (spec DEC-38): restored, except the precedence builder (deferred) |
| Fit-gap v0.3 FG-16 to FG-20 (`Archive/`) | Master data follows timeSSD; a family's methods share one machine type; the skill-evaluated switch on the machine type; product type; precedence from sections | Agreed 2026-10-20; FG-16 to 19 restored, FG-20 deferred (technical design §0.3) |
| Fit-gap v0.3 §3.7, FG-26 (`Archive/`) | QMS object parts reuse timeSSD's part codes; IE keeps its own small models with the same codes; neither suite depends on the other's master data | Proposed in October; restated here (§5.3) |
| `qms_catalog` | `qms.object.part`: a two-level catalog (group → codes) of defect locations, scoped by catalog profiles. The instance holds a test group *Shirt* with *Front Half* and *Back Half* | Built (QMS/PMS Phase 1) |

### 5.2 Sections in v1
- **Capture needs them back.** Tickets per section bring back, for capture, the section that the design review dropped from IE.
- **Owned by `mes_capture`:** a small list of sections in timeSSD's Group shape (code, name, sequence, active). The IE enters them by hand (TD-37), using its own codes such as `SHR01`, or generic ones.
- **On the BoM operation:** each BoM operation may name a section. timeSSD puts the Group on the method, but here the section belongs to the style's OB. The same method can sit in different sections in different styles: sleeve hem is done on the flat sleeve in one style and after the side seam in another. IE's method (`ie.method`, technical design §5.2) has no section in v1.
- **One model, extended later:** when line engineering comes back, IE extends the same section model with what it needs (product type, stage) instead of creating a second list. MES knows nothing of IE (TD-58); IE builds on MES records.
- **Product type** is not on the section: it sits on the style (`ie_base`, DEC-38). timeSSD's per-product codes (`SHR01` …) can still be used as section codes.

### 5.3 Sections are not QMS object parts
- **Two vocabularies:**
  - a *section* says which flow of work an operation belongs to (timeSSD's Group);
  - an *object part* says where on the garment a defect is (timeSSD's Parts).

  Names overlap (*Collar*, *Front*), but the lists differ in purpose and in grain: object parts are finer, e.g. collarstand, under sleeve, pocket flap.
- **Aligned by codes, never coupled (FG-26):**
  - QMS object parts take timeSSD's part codes as their `ref_code`;
  - sections take the IE's Group codes;
  - neither model refers to the other;
  - `mes_capture` does not depend on `qms_catalog` or `mgmtsystem`.
- **Where they meet:** IE's defects (`ie_quality`) use `qms_catalog` codes and point to the bundle operation, which names its section. Quality reports can therefore group defects by section, without either model knowing the other.

---

## 6. The coupon

### 6.1 What a coupon carries

| Element | Purpose |
|---------|---------|
| The operation's number and name, large | What the worker reads before scanning |
| The bundle name and quantity, small | A check against the bundle in hand |
| The barcode | `M<bundle id>-<operation id>` (TD-57) |
| The code in plain text, under the barcode | For a supervisor entering a credit by hand |

The code cannot be confused with a badge: core allows only letters and digits in a Badge ID, and the code holds a hyphen.

### 6.2 Symbology (MES-23)

| | Code 128 (1D) | QR (2D) |
|--|--------------|---------|
| **Size for our codes** (about 13 characters) | About 40–50 mm wide, 10–12 mm high, plus quiet zones | About 12–15 mm square |
| **Scanners** | Every scanner: laser, linear imager, 2D imager | 2D imagers and cameras only |
| **Damage** | A crease across the bars can stop a read | Error correction tolerates some damage |
| **Wrong scans** | A wide code needs a wide coupon. Tickets get longer, but coupons stay well apart | Small codes invite dense layouts, and dense layouts invite reading the neighbour (MES §5.6) |

- **Recommendation:** Code 128 by default, QR selectable per company. The setting changes only how tickets are printed.
- **What matters more than the symbology:** large, well-spaced coupons, one barcode per coupon, and a plain gap between rows. The most likely mistake is scanning the neighbouring coupon (MES §5.6), and the undo (MES-12) is the remedy.

### 6.3 Removable coupons
- **Not in v1.** The finish scan reads the same coupon again (MES-08), and a coupon torn off early cannot be scanned at all, which turns it into a credit by hand.
- **Progress at a glance:** if leaders want to see which operations are done, a pen tick on the coupon gives that.

---

## 7. The ticket

### 7.1 Contents
- **Header:**
  - the bundle name and the size, largest, as the matching key (P4);
  - the section and "*n* of *N*";
  - style and colour;
  - quantity, shade, line and MO.
- **Coupons:** the section's coupons in OB order (§6.1).

### 7.2 Two layouts
- **A4 sheet:** tickets laid out on A4 and cut apart. It needs no new hardware, so it suits the pilot.
- **Label roll:** one strip per ticket, from a label printer, with no cutting. It is likely the long-term layout.

Both are reports on the same data. The paper format of each can be edited in Odoo, and adding a layout changes nothing else.

---

## 8. Media, printers and scanners

### 8.1 Media

| Option | For | Against |
|--------|-----|---------|
| Plain A4 paper, laser | No new hardware | Tears, gets damp and dirty within days on the floor |
| Heavy paper (120–160 g) or A4 synthetic sheets, laser | Still no new hardware; much tougher | Cutting by hand; synthetic sheets need a laser-safe grade |
| Direct thermal labels or tags (no ribbon) | Cheapest roll option; simple printer | **Turns black near heat:** irons, pressing, sun on a window sill. Fades over weeks |
| Thermal transfer on synthetic tag stock (with ribbon) | Durable: water, abrasion, heat; sharp barcodes | Ribbon cost; a slightly dearer printer |

- **Attachment:** tag stock with a hole, tied to the bundle, rather than adhesive stickers on fabric. A clear plastic sleeve is an option: 2D imagers usually read through it, lasers may not.
- **Volume:** about 80 bundles a day × 3–4 tickets is about 250–350 tickets a day, printed at cutting.

### 8.2 Printers
A desktop label printer, 100–110 mm wide with thermal transfer, printing from Odoo as a PDF report. Whether a direct label-printer language is worth it is a question for after the pilot.

### 8.3 Scanners
- **Recommendation:** 2D imager scanners on every terminal. They read Code 128 and QR alike, cope better with creased and dirty codes than lasers, and read the terminal's setup QR (`mes_capture`, D14).
- **Connection:** USB, acting as a keyboard (HID).

---

## 9. The pilot
Before choosing media and printer for the whole floor:

1. **Print** one style's tickets on two or three media, for example heavy paper and thermal transfer tags, in Code 128 and in QR.
2. **Run** them on real bundles on one line for a week, scanned with a 2D imager.
3. **Measure:**
   - tickets damaged or lost;
   - wrong scans, as undos and conflicts on the review list;
   - scans that fail to read at the first try;
   - what workers and leaders say about reading and handling the tickets.
4. **Decide** the symbology (MES-23), the layout (§7.2), the media and the printer (OPEN-M3).

The pilot can run as soon as `mes_capture` and `mes_terminal` are built, before IE.

---

## 10. Effects on the modules

**`mes_capture`, step 1:**
- a list of sections, `mes.section`: code, name, sequence, active;
- a section on BoM operations;
- the ticket report printing one ticket per section, with OB numbers and "*n* of *N*";
- the company setting for the symbology (MES-23).

**Later modules:**
- `ie_base` reads an operation's section for reports, and may extend `mes.section` when line engineering returns (§5.2);
- `ie_quality` reports defects by section through the bundle operation (§5.3).

**Documents:** the MES specification §4.2, the technical design §3.3 and §5, the function map and `addons/CLAUDE.md` were brought in line on 2026-12-12.

---

## 11. Open items

| ID | Item |
|----|------|
| OPEN-M3 | Media, printer and layout: decided by the pilot (§9). |
| OPEN-M2 | Devices and scanners per line. The recommendation is 2D imagers (§8.3). |
| OPEN-BT1 | Reprinting one section's ticket instead of all of a bundle's tickets: a later option, if the pilot shows single tickets get lost. |

---

## Sources

- `IE_Research_Findings_v0.1.md` §1–2 and its sources, notably JTATM 2020 (paper tickets and pay sheets), HR-ERP Garment (Vietnamese ticket practice) and Scan ERP (ticket loss and mix-up figures).
- `TimeSSD Data.xlsx`: the *Group*, *Parts*, *Method* and *Workflow* sheets.
- `Archive/IE_Fit_Gap_v0.3.md` §3.7 (FG-26); `Archive/IE_Technical_Design_v0.4.md` §3.2; `IE_Design_Review_v0.1.md`, *Dropped from the current design*.
- `docs/QMS-PMS/Odoo-QMS-PMS-Development-Plan.md` (object parts) and `addons/qms_catalog`.
- Progressive bundle system: [Scribd](https://www.scribd.com/doc/65598283/Progressive-Bundle-System); [SlideShare, garments production system](https://www.slideshare.net/slideshow/garmentsproductionsystem-68575573/68575573); [SlideShare, bundle vs single piece](https://www.slideshare.net/slideshow/traditional-bundle-vs-single-pcs-system/76048891); [textileaid](https://textileaid.blogspot.com/search/label/Progressive%20Bundle%20System).
- Digitising the bundle ticket: [Scan ERP blog](https://scan-erp.web.app/blog/bundle-system-garment-production-tracking.html).
- Label printers for apparel: [Avery Dennison](https://www.averydennison.com/na/en/industries/apparel/products/printers-scanners-applicators/printers); [TSC](https://latam.tscprinters.com/en/blog/apparel-manufacturers-and-retail-suppliers-reduce-chargebacks-enhance-efficiency-our-thermal).

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-12 | First version: practice, the bundle's life, part tickets (MES-22, agreed by Peter), the coupon and its symbology (MES-23, proposed), the ticket layouts, media, printers and scanners, the pilot, effects on the modules. |
| 0.1 | 2026-12-12 (sections) | Ticket parts become **sections**, shaped like timeSSD's Group, one ticket per section (Peter). New §5 relates them to the master data already designed: timeSSD's Group and Parts sheets, `ie.section` of technical design v0.4 and its removal by the design review, FG-26, and QMS object parts. Model renamed `mes.section`. Sections renumbered from §5 on. MES-23 agreed by Peter. |
| 0.1 | 2026-12-12 (master data) | §0 and §5 updated for spec DEC-38: the design review's drop of master data reversed, FG-16 to FG-20 listed, product type on the style. §10 notes the documents brought in line. |
| 0.1 | 2026-12-12 (agreements) | TD-57 and TD-63 agreed by Peter. |
