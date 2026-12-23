# MES — Shop-Floor Capture Specification

**Version:** v0.1 (draft) · 2026-12-11
**Status:** For Peter's review. Every decision is marked **Agreed** with the date Peter decided it.
**Purpose:** Everything known about MES in one place, so it stops drifting between conversations. It covers:
- what MES is for and its v1 scope;
- the premises Peter has stated since October 2026;
- the station protocol, bundles, tickets, scans and offline work;
- what the terminal reads from Odoo;
- the back office in Odoo;
- the ideas that were considered and dropped, and why;
- open questions.

**Companions:**
- `IE_Business_Logic_Spec_v1.1.md`. Its §4 states what IE needs from capture; this document owns how MES delivers it.
- `IE_Framework_Rationale_v1.1.md`.
- `IE_Research_Findings_v0.1.md` (practice in shop-floor systems).
- `Bundle Tickets — Design Note v0.1.md`: bundles, sections, tickets, coupons, media and the pilot.
- `IE_Technical_Design_v1.0.md` §3–4 (models and code), and the module doc `docs/modules/mes_capture.md`.

**Conventions:**
- `[P]` is a configurable parameter. `FLAG-TECH` is a technical question for the technical design.
- "Odoo" means the server.
- A **terminal** is the device a worker scans at.
- The **back office** is MES's screens in Odoo.

---

## 0. Decision log

| ID | Decision | Status |
|----|----------|--------|
| MES-01 | **MES v1 is the capture interface for IE:** it records which worker did which bundle operation, and when. Only workers scan. QC, line leaders and managers work in Odoo. | Agreed 2026-12-10 |
| MES-02 | **MES is a custom Odoo module serving a web app (PWA) at `/mes`.** The terminal is a thin pipe: Odoo validates and stores, and the terminal only records and forwards. | Premise 2026-10-20; confirmed 2026-12-10 |
| MES-03 | **Hardware-agnostic.** Any device with a browser and a barcode reader. A terminal has no modes: *dedicated* (one person, badge once) and *shared* (several people, each badging before their coupons) describe how it is used, not how it works (§5.1). | Agreed 2026-12-10; modes removed 2026-12-14 |
| MES-04 | **Station protocol:** who, then what. A badge identifies the worker, then a coupon identifies the bundle operation. The identity stays until another badge, the terminal's idle time without a scan, or the day change (MES-11). The screen always shows the current worker's name, and every confirmation repeats it, so a worker who sees someone else's name undoes the scan (MES-12) and badges. | Agreed 2026-10-21 (TD-34); one rule for every terminal 2026-12-14 (Peter) |
| MES-05 | **Offline first.** Scans are stored on the terminal and sent when possible. A whole day can be captured offline and transferred at its end. Real time is the default, but nothing depends on it. | Agreed 2026-12-10 |
| MES-06 | **Data access:** terminals write one way, scan events only. They read a small reference set from Odoo, refreshed when online, to confirm scans and catch obvious errors. Capture never depends on that set. Never direct database access. Worker figures on terminals come later. | Agreed 2026-12-11 |
| MES-07 | **Bundles are records under the MO,** generated at cutting, each with a ticket carrying one coupon per OB operation. | Agreed 2026-12-10 (IE DEC-25) |
| MES-08 | **Start scan, plus a finish scan when the bundle is done.** The finish is encouraged, never required. No pause or resume. | Agreed 2026-12-11 (IE DEC-26) |
| MES-09 | **Odoo judges each scan when it arrives.** The earlier scan of a coupon keeps the credit, and doubtful scans go to a review list that never blocks pay or the close. | Agreed 2026-12-10 (IE DEC-27, DEC-33) |
| MES-10 | **No off-standard entry, maintenance call or breakdown button at terminals** in v1. Grants are entered in Odoo; leaders raise maintenance requests themselves. | Agreed 2026-10-21 (TD-31, TD-35); v1 2026-12-10 |
| MES-11 | **A terminal's identity clears** after its idle time without a scan, and at the day change, so each shift starts with a badge. The idle time is set per terminal, defaulting to the company's `[P 2 h]`: long where one person works, a minute or two where several share the terminal. | Agreed 2026-12-11; per terminal 2026-12-14 |
| MES-12 | **Undo of the last scan** on the same terminal within `[P 60 s]`, for a wrong coupon. It reverses the decision of 2026-10-21 that there is no undo (§5.6). The worker undoes with an on-screen button, or by scanning a printed command card (`MES-UNDO`), so a station with only a scanner can undo too. | Agreed 2026-12-11; button and command card 2026-12-14 |
| MES-13 | **The reference set** holds all badged employees and all open bundles of the company, not just the terminal's line. | Agreed 2026-12-11 |
| MES-14 | **Manual transfer:** a terminal exports its unsent scans to a file, which a supervisor uploads in the back office. The same rules apply as to a live upload. **Low priority:** automatic sync on reconnecting covers the realistic cases (§2.2), so it is built last or later. | Agreed 2026-12-11 |
| MES-15 | **Terminals authenticate with a per-terminal MES token,** accepted only by the sync endpoint. Devices hold no Odoo user or password, and there are no terminal users. A token is issued and revoked from the terminal register. | Agreed 2026-12-11 |
| MES-16 | **Network allow-list.** The sync endpoint answers only requests from the networks in one server-wide MES setting: the factory's fixed public IP when Odoo is hosted online (today), the factory network when hosted on site. An empty list means no restriction, which the back office flags as unsafe for an online server.<br>• **Sync endpoint only:** the app's page and service worker hold no data and are not restricted. Without a terminal token they can do nothing (MES-15).<br>• **Server-wide, not per company:** the address is checked before the token, so no company is known yet.<br>• **The real client address:** the server sits behind Cloudflare. nginx takes the client address from Cloudflare's `CF-Connecting-IP` header, only for requests from Cloudflare's addresses (`set_real_ip_from`). Peter applied this on test and production on 2026-12-12. | Agreed 2026-12-11; revised 2026-12-12 (sync endpoint only, one server-wide list) |
| MES-17 | **Limits:** HTTPS only; at most `[P 500]` events per sync; refusals are logged. | Agreed 2026-12-11 |
| MES-18 | **Company-owned devices,** locked to the app (kiosk mode). No personal devices. A lost or replaced device has its token revoked. | Agreed 2026-12-11 |
| MES-19 | **Monitoring:** each terminal shows its last address, last sync and refused requests. Requests with an unknown or revoked token, or from outside the allow-list, are refused and logged. | Agreed 2026-12-11 |
| MES-20 | **Two-factor login for all employees** (internal users). It is enforced by core's `auth_totp_mail_enforce` with the policy *Employees only*: a user without an authenticator app gets a login code by email. This covers MES supervisors and IE managers, who can move credits or change IE parameters. Core cannot require it for one group only. | Agreed 2026-12-12 |
| MES-21 | **MES supervisors have their own group,** *Shop Floor: Supervisor*. It sits in its own category under Manufacturing, separate from MRP's User and Administrator.<br>• **It can:** read MOs, BoMs, operations and work centres; work the review list; set, move and remove credits; manage terminals and their tokens.<br>• **It cannot:** edit MOs, or use any stock rights.<br>• **Who holds it:** MRP Administrators get it automatically; line leaders are given it by hand. Planners keep MRP User for bundles and tickets.<br>• **Why not MRP User:** MRP User implies Inventory User, and all 10 internal users hold MRP User. | Agreed 2026-12-12 |
| MES-22 | **One ticket per section.** Each OB operation may name a section (*Collar*, *Sleeve*, *Front*, *Body* …), from one list shaped like timeSSD's Group. A bundle prints one ticket per section, each with that section's coupons and the bundle's shared number.<br>• The IE defines sections the way components move on the floor.<br>• Operations without a section go on a ticket of their own.<br>• Joining operations carry the section that continues after the join.<br>• Coupon codes do not depend on the ticket they are printed on.<br>Sections are not QMS object parts: they are aligned by codes, never coupled (FG-26). Details: `Bundle Tickets — Design Note v0.1.md` §4–5. | Agreed 2026-12-12 (part tickets; one ticket per section, same day) |
| MES-24 | **The terminal runs in a kiosk browser** on `/mes/`, with no app installation: the service worker alone makes it start and work offline. Scanners are USB (HID) and read both 1D and 2D codes, so they read coupons in either symbology and the terminal's setup QR; there is no camera scanning (Peter, 2026-12-14). | Agreed 2026-12-14 |
| MES-25 | **After a refusal** of the network or the token, a terminal stops sending, keeps scanning into its queue, shows "Terminal not authorised: call a supervisor", and tries again every 10 minutes and at once when a setup code is scanned. | Agreed 2026-12-14 |
| MES-23 | **The coupon symbology is a company setting:** Code 128 by default, QR as the alternative. The coupon's content is the same either way, and the pilot decides which to use (`Bundle Tickets — Design Note v0.1.md` §6.2, §9). | Agreed 2026-12-12 |
| MES-26 | **Repair scans** (IE DEC-45). A worker repairing defective pieces presses *Repair* on the terminal, or scans the printed `MES-REPAIR` card, then scans the coupon of the operation to redo. Odoo credits the repair when QC has cleared those pieces for repair; otherwise the scan goes to the review list. The same worker's next scan of that coupon finishes the repair. The terminal cannot know what is cleared, so it records the scan and Odoo judges it. | Agreed 2026-12-22 (Peter) |

---

## 1. Purpose and scope

### 1.1 What MES is for
MES turns physical work into records IE can trust: **this worker started (and finished) this operation of this bundle at this time.** Everything IE computes about output, skill and bundle time rests on those records.

### 1.2 v1 scope
- **Bundles and tickets:** generating bundles from an MO, printing tickets with one coupon per operation.
- **Terminals:** identifying the worker, recording start and finish scans, repair scans (MES-26), confirming them, working offline, syncing.
- **Odoo side:**
  - receiving scans and turning them into credits;
  - the review list, manual credits and reassignment;
  - the terminal register and its sync monitoring.

### 1.3 Not in v1
- **Entering at terminals:** off-standard grants, defects, repair results, maintenance requests. All of these are done in Odoo. Repairs themselves are scanned (MES-26); QC sets their results in Odoo.
- **Showing workers their figures** (pieces, earned minutes, progress), and line boards and real-time alerts. These come later, with IE's real-time phase.
- **Leader and QC functions at terminals.**
- **Piece pay, and cutting-room capture.**

### 1.4 What IE needs (IE spec §4)
- A credit per bundle operation: worker, bundle, operation, date.
- Repair credits for pieces QC has cleared for repair, with the same start and finish times (MES-26).
- The start time and, when scanned, the finish time.
- The review list for conflicts and unscanned operations.
- Manual credits and reassignment, with who and when.

---

## 2. Premises and context

### 2.1 Peter's premises
**From 2026-10-20:**
- MES is the shop-floor capture interface. It is a custom Odoo module serving a PWA.
- Scans go to Odoo straight away, possibly through a client queue for resilience.
- Validation happens in Odoo. MES stays a simple data pipeline.
- Timestamps need care, because Odoo stores UTC.
- Peter plans to spread the scanning load on the MES side.

**From 2026-12-10:**
- The answers recorded as MES-01, MES-03, MES-05 and MES-07.
- The bundle workflow: MOs are created from sales orders; when the cut order is in, the planner forms bundles and prints tickets that travel with the cut panels.

**From 2026-12-11:** MES-06 (what terminals read) and MES-08 (start and finish scans).

### 2.2 Context
- **Volume** (reported 2026-10-20): about 4,000 garments a day on about 5 lines of 20–30 workers. Bundles of about 50 pieces, 15–25 operations per garment.
  - That is about **80 bundles and 1,200–2,000 bundle operations a day**.
  - Scans: one start each, plus finishes where workers scan them, so **2,000–4,000 a day**.
  - There is a burst at shift start.
- **Server:** 8 GB RAM, 4 vCPU, `workers = 2`.
  - Offline-first capture means a worker never waits for the server: confirmation comes from the terminal's reference set.
  - Uploads can be batched, so the two workers are a throughput question, not a question of how long a worker waits.
- **Hosting and connectivity** (Peter, 2026-12-11). Odoo may be hosted on site or online; today's instance is online.
  - **On site:** terminals reach Odoo over the factory network, so being offline is not expected.
  - **Online:** an internet outage is the offline case. The terminal keeps scanning and syncs by itself once it is connected again. In practice, giving the terminal internet even briefly is simpler than a manual transfer, which is why MES-14 is low priority.
- **Workers are employees without Odoo users.** They are identified by badge only.
- **Badges:** core's employee *Badge ID* (`hr.employee.barcode`): letters and digits, at most 18 characters, unique (`odoo/addons/hr/models/hr_employee.py:145, 186, 441-446`).
  - Core can generate badge IDs (`generate_random_barcode`, `:625-627`) and print badge cards (the *Print Badge* report, `odoo/addons/hr/report/hr_employee_badge.xml`).
  - No employee had a badge when checked on 2026-12-09.
- **Line leaders** (6 in October) have no Odoo users yet. Supervisors who work the review list need one.
- **Time zone:** the factory is UTC+7 with no daylight saving. Odoo stores UTC, and IE dates by the local date.

### 2.3 Practice (research findings)
- Shop-floor systems put a terminal at each workstation, tag each bundle, and record each operation against the worker (A1, A2).
- Bundles are created at cutting, per lay, under the order (A4).
- A vendor running its own floor keeps days of scans offline on the device (A2).

---

## 3. Architecture

```
 Terminal (PWA in a browser)                        Odoo (MES module)
 ┌──────────────────────────────┐                  ┌───────────────────────────────────┐
 │ scanner input (badge, coupon)│  scan events ──► │ receive, deduplicate, judge (§6)  │
 │ local queue of scans         │  (batched,       │ credits, review list              │
 │ reference set (cache)        │   idempotent)    │ bundles, tickets, terminals       │
 │ clock offset                 │ ◄── replies:     │ back office screens               │
 │ screen + sound feedback      │   acks, server   │                                   │
 └──────────────────────────────┘   time, set      └───────────────┬───────────────────┘
                                                                    │ credits
                                                                    ▼
                                                                   IE
```

- **One way for data.** The terminal sends scan events, repair scans among them (MES-26), and undo events (MES-12). Nothing else.
- **Replies.** Odoo answers with:
  - an acknowledgement per event;
  - its server time, for the clock offset;
  - a refreshed reference set, when the terminal asks for it.
- **Never direct database access.** Everything goes through one Odoo endpoint, which checks the terminal's token and network before doing anything (§9.2).
- **Served by Odoo.** The PWA is part of the MES module at `/mes`. It is installed on the device (service worker and offline storage), so it starts and works with no network.

---

## 4. Bundles and tickets

### 4.1 Generating bundles
- **When:** when an MO's cut panels are bundled, the planner generates its bundles in the back office.
- **Per bundle:** a number within the MO, a quantity, a shade (free text, advisory), and a line.
  - Quantities either follow a bundle size `[P 50]`, with the last bundle taking the remainder, or are typed per bundle from the cut.
  - The line is the line of the MO's last bundle by default (an MO has no line of its own), changeable per bundle.
- **Quantity:** fixed once tickets are printed, because every credit of the bundle uses it.
- **No check against the MO:** the bundles' total is not required to equal the MO quantity. A difference is shown, not refused.
- **Cancelling:** a bundle can be cancelled with a reason. A bundle with credits cannot be deleted.
- **MO events:**
  - **Cancelled MO:** its bundles are cancelled. Credits already earned on them stay, since the work was done; scans after the cancellation go to the review list.
  - **MO done:** its bundles stay valid for late scans, and their unscanned operations go to the review list (IE spec §4.4).
  - **MO done with a backorder:** its open bundles not yet finished move to the backorder MO (TD-63).
  - **Split or merged MO:** refused while the MO has open bundles.

### 4.2 Tickets
Details, practice and options: `Bundle Tickets — Design Note v0.1.md`.
- **One ticket per section** (MES-22). Each OB operation may name a section (*Collar*, *Sleeve*, *Front*, *Body* …); each bundle prints one ticket per section, which travels with that component's bundle. Joining operations carry the section that continues. Operations without a section form one ticket of their own.
- **Printed** by the planner or the cutting room when the bundles are generated. Reprints carry the same codes.
- **Header:** the bundle number and size, largest, as the key for matching components; the section and "*n* of *N*"; style and colour, quantity, shade, line, MO.
- **One coupon per OB operation,** in sequence. Each coupon shows:
  - the operation's number in the whole OB and its name, large;
  - the bundle number and quantity, small;
  - the barcode, in Code 128 or QR by company setting (MES-23), and the code in plain text.
- **Coupons stay on the ticket.** They are scanned in place, not torn off, because the finish scan uses the same coupon.
- **Layout against wrong scans.** Coupons are spaced and labelled so that the neighbouring coupon is hard to scan by mistake (§5.6).
- **Media and printer** are settled by a pilot (OPEN-M3).
- **The coupon code** identifies the bundle and the operation, and cannot be confused with a badge (TD-57).

### 4.3 Badges
- **Every worker who scans** has a Badge ID and a printed badge card from core's tools.
- **Badges and coupons** use distinct code formats, so a terminal always knows which one it has read.

---

## 5. The terminal

### 5.1 Identity
Every terminal works the same way (MES-03, MES-04):
- **A badge sets the identity.** Every coupon scanned after it is that worker's.
- **The identity stays** until another badge, the terminal's idle time without any scan, or the local day change (MES-11).
- **How a terminal is used** decides only how often workers badge:

| Use | Who | What the worker scans |
|---|---|---|
| One person (*dedicated*) | One workstation | A badge at the start of the shift, then coupons only |
| Several people (*shared*) | Several workstations, or a line | Their badge, then their coupons, each time they come to the terminal |

- **The idle time** is set per terminal in the register (§8.4), defaulting to the company setting `[P 2 h]`. A shared terminal gets a short one, so a worker who forgets to badge is stopped with "Scan your badge first" rather than credited to the previous worker.
- **The previous worker's name is always on screen** and in every confirmation. A worker who sees someone else's name presses Undo (MES-12) and badges.

### 5.2 Scanning
- **Start:** a worker scans an operation's coupon when they start it. At a station that does several operations, they scan each coupon.
- **Finish:** when the bundle is done, the worker scans the same coupon again. This is encouraged, never required (MES-08).
- **Repeats:** a repeat within `[P 30 s]` of the start is an accidental double scan and is ignored.
- **No more scans after a finish:** a scan of a coupon the worker has already finished is ignored; there is no resume.
- **Repair** (MES-26): to repair defective pieces, the worker presses *Repair*, or scans the `MES-REPAIR` card, then scans the coupon of the operation to redo. Only the next coupon is a repair; the terminal then returns to normal scanning. The same worker's next plain scan of that coupon, without *Repair*, finishes the repair; like any finish, it is optional. *Repair* always starts a repair: used again on the same coupon, it is a new one, and goes to the review list when nothing more is cleared. No quantity is typed: the repair covers the pieces QC cleared.
- **Nothing else:** no pause, nothing at breaks or shift end, no quantities.

### 5.3 What the worker sees
From the reference set, at once, whether online or not:

| Scan | Screen | Sound / colour |
|------|--------|----------------|
| Badge | The worker's name, or "Badge 041…" if not in the set | Short beep |
| Start | "*Name* — Started: *style · operation · quantity*" | Beep, green |
| Finish | "*Name* — Finished: *operation* · *minutes*" (the standard minutes come later, when IE adds them to the reference set) | Beep, green |
| Repeat within 30 s | "Already started" | Soft beep |
| Coupon not in the set | "Unknown ticket, saved for checking" | Warning tone, amber |
| Coupon of a cancelled bundle | "Bundle cancelled, saved for checking" | Warning, amber |
| Started by someone else on this terminal | "Started by *name*, saved for checking" | Warning, amber |
| *Repair* pressed or `MES-REPAIR` scanned | "Repair: scan the ticket" | Short beep, amber, until the coupon |
| Repair start | "*Name* — Repair: *style · operation*, saved for checking" (Odoo decides whether the pieces are cleared) | Beep, amber |
| Repair finish | "*Name* — Repair finished: *operation*" | Beep, green |
| Coupon with no worker identified | "Scan your badge first" | Error tone, red; not saved |

- **Every scan with a worker is saved,** whatever the screen says (MES-06). Odoo makes the final judgement (§6).
- **The screen always shows** the current worker, large, the number of unsent scans, the time of the last sync, and whether the terminal is online.
- **Language:** the screens are in Vietnamese, with large text and colours. They need no reading beyond the name and the operation.

### 5.4 The queue and sync
- **Each scan is stored with:**
  - a unique ID, the terminal's ID and its app version;
  - the badge and the coupon as read;
  - the device time and the clock offset known at that moment.
- **Sending:** scans are sent in order, in batches, whenever the terminal is online. Odoo acknowledges each by its ID. A scan is kept until acknowledged and can be sent any number of times: Odoo applies each ID once.
- **Refreshing:** the reference set is refreshed every `[P 5 min]` while online, and on demand.
- **Capacity:** the terminal keeps at least `[P 7 days]` of unsent scans. It warns when unsent scans are older than `[P 4 h]`.
- **Manual transfer (MES-14):** for a day with no network at all, the terminal exports its unsent scans to a file. A supervisor uploads the file in the back office, and the same rules apply as to a live upload. Sending the same scans again does nothing.
  - It is a last resort, for a terminal that cannot be connected at all. Normally a terminal syncs by itself once it has any connection (§2.2).
  - Building it costs little, because uploads are idempotent anyway. It comes last in MES v1, or later.

### 5.5 Time
- **Clock offset.** Every reply from Odoo carries its time, and the terminal keeps the offset between its own clock and Odoo's.
- **A scan's time** is its device time corrected by that offset (IE DEC-27).
- **Unverified clocks.** A scan made before the terminal has ever synced since starting has an unverified clock. Odoo uses the device time and marks the scan.
- **Dates.** Odoo stores UTC; IE takes the local date in the factory's time zone.

### 5.6 Wrong scans
The most likely mistake is scanning the neighbouring coupon on a ticket of 15–25 coupons. Without an undo, the wrong scan keeps the credit, the right worker's later scan goes to the review list, and a supervisor has to move the credit.

**Agreed (MES-12, 2026-12-11):**
- An **Undo** on the terminal cancels the last scan made on it, within `[P 60 s]`.
- It sends an undo event that refers to the scan's ID, and Odoo drops that scan.
- Only the last scan can be undone, and only on the terminal that made it.

This reverses the decision of 2026-10-21 that there is no undo. That decision was taken when a wrong scan was to be refused at the station in real time, which offline capture no longer allows.

---

## 6. Odoo: judging scans

When a scan arrives, Odoo applies the rules of IE spec §4.3. Summary:

| Situation | Result |
|-----------|--------|
| First scan of the coupon | Start: a credit to the worker, dated by the scan's local date |
| The same worker again, after the repeat window | Finish; later scans of it by that worker are ignored |
| Another worker's earlier scan holds the credit | This scan goes to the review list |
| This scan is earlier than another worker's credited scan | The credit moves to this worker; the other scan goes to the review list |
| Unknown badge or coupon, cancelled bundle | Review list |
| Undo of a scan (MES-12) | The scan is dropped, along with its credit or finish |
| A scan dated in a closed IE period | Credited on the first day of the open period |
| Repair scan (MES-26), with pieces of that operation cleared for repair | Repair start: a repair credit to the worker for the cleared pieces, waiting for QC's result |
| Repair scan with nothing cleared, or of pieces an earlier repair scan of another worker holds | Review list |
| The same worker's next scan of a coupon they started a repair on | Finish of the repair |

- **Order:** scans are applied in each worker's scan-time order, whatever order they arrive in.
- **Repairs** follow the same rules: the earliest repair scan of cleared pieces holds them, whatever order the scans arrive in. Which pieces are cleared is IE's answer (IE spec §6.5): a defect of a confirmed inspection that names the operation, with pieces open. A repair credit never takes the place of the operation's production credit.
- **Records:** every event is kept with what Odoo did with it.

---

## 7. The review list

**It holds:**
- scans that conflict with another worker's credit;
- unknown badges and coupons, scans of cancelled bundles and scans with an unverified clock;
- repair scans with nothing cleared for repair, or of pieces another worker's earlier repair scan holds (MES-26);
- unscanned operations: once a bundle's last OB operation is credited, or its MO is done, each of its operations with no credit.

**Supervisors, in the back office, can:**
- move a credit to another worker;
- credit an operation by hand, or a repair of cleared pieces;
- dismiss an item with a note.

**Every action** records who did it and when.

**It never blocks the IE close** (IE DEC-33). Items left open are reported and stay uncredited.

---

## 8. The back office

### 8.1 Planners
- Generate an MO's bundles; print and reprint tickets; change a bundle's line; cancel a bundle.
- MRP administrators keep the list of sections, and the IE names each OB operation's section.
- See an MO's bundles with their progress: operations credited out of all operations.

### 8.2 Supervisors
- Work the review list (§7).
- Credit an operation by hand; move a credit.
- Upload a manual transfer file (§5.4).

### 8.3 Badges
HR gives each worker a Badge ID and prints the card with core's tools. The MES back office lists scanning workers without a badge.

### 8.4 Terminals
- **The register:** name, default line, idle time, active, last sync, unsent scans reported, app version.
- **Setting up a device:** a supervisor issues the terminal's token and scans the setup code into the device, once (§9.2), with a 2D scanner or a camera. Issuing a new token invalidates the old one.
- **Security fields:** last address, refused requests and the time of the last refusal (§9.2).
- **Monitoring:** during working hours, the back office lists terminals that have not synced for `[P 1 h]`.

---

## 9. Roles, access and security

### 9.1 Roles

| Role | Who | Can |
|------|-----|-----|
| Terminal | A registered company device holding its terminal token. No Odoo user. | Send scan events (and undo events); read the reference set. Nothing else, and only from the allowed networks. |
| Planner | Production planning, cutting room | Bundles and tickets |
| Supervisor | The *Shop Floor: Supervisor* group (MES-21): line leaders with Odoo users, production managers; MRP administrators hold it automatically | Review list, manual credits, credit moves, manual transfer, terminal register and tokens. Reads MOs without editing them |
| IE user | IE, payroll officers | Read bundles, scans and credits |

- **Workers have no Odoo users.** They are identified by their badge at the terminal.
- **A lost badge** is replaced by giving the worker a new Badge ID. The old one becomes unknown and goes to the review list.
- **Badge sharing** (scanning another worker's badge) cannot be prevented by the system. Leaders watch for it, and the records show which terminal each scan came from.

### 9.2 Security
**What must not happen:** someone outside the factory using the app, sending scans or reading data; a copied terminal credential opening anything beyond scanning; a lost device staying usable.

**Who can reach the app (MES-16).**
- The sync endpoint answers only requests from the networks in one server-wide MES setting. Everyone else gets a refusal with no data.
- The app's page and service worker hold no data and are not restricted: without a terminal token they can do nothing.
- **Online hosting (today):** the list holds the factory's fixed public IP. Terminals work in the factory and nowhere else.
- **On-site hosting:** the list holds the factory network, or stays empty if the server is reachable only inside it.
- **An empty list** means no restriction. The terminal register shows a warning while it is empty.
- The check uses the client's real address. The server sits partly behind Cloudflare: nginx restores the client address from Cloudflare's `CF-Connecting-IP` header for requests from Cloudflare's addresses, and passes it to Odoo, which reads it through the reverse proxy (`proxy_mode`). Applied on test and production on 2026-12-12.

**What a terminal holds (MES-15).**
- One token per terminal, issued by a supervisor in the register. It is shown once, as a setup code the device scans, and never again. Odoo keeps only a hash of it.
- The token works only on the MES sync endpoint. It is not an Odoo user, password or API key, so it cannot open Odoo's screens or Odoo's general API.
- Issuing a new token, or revoking it, invalidates the old one at once.
- **If a token leaks,** it can send scans and read the reference set (names, badge IDs and open bundles) from an allowed network only, until it is revoked.

**Limits (MES-17).**
- HTTPS only. The offline app needs it anyway: browsers allow offline web apps only on secure sites. On-site hosting therefore needs a certificate too.
- At most `[P 500]` events per sync; larger requests are refused.
- Refused requests are logged with time, address and reason.

**Devices (MES-18).**
- Terminals are company-owned devices, locked to the app (kiosk or screen pinning), so the browser's own tools, other sites and the stored token are out of reach.
- No personal phones or computers.
- **A lost, stolen or replaced device:** revoke its token. Scans it had not yet sent are lost with it.

**Monitoring (MES-19).**
- Each terminal shows its last address, last sync, and refused requests with the last refusal's time and reason.
- Refusals from unknown tokens or outside addresses go to the server log.
- Supervisors review terminals with refusals, and stale terminals (§8.4).

**Back-office accounts (MES-20).** Two-factor login is enforced for all employees through core's `auth_totp_mail_enforce` (*Employees only*). It covers supervisors and IE managers, who can move credits and change IE parameters.

**What stays an accepted risk:** someone at a real terminal, inside the factory, scanning a colleague's badge or a photocopied ticket. One credit per coupon, the review list, the terminal recorded on every scan, and supervision on the floor cover it.

---

## 10. Considered and dropped

| Idea | When | Why dropped |
|------|------|-------------|
| Odoo work-order timers (`button_start` and `button_finish` per scan) | Fit-gap, prototype, 2026-10-21 | The line's state collided under concurrent scans; calendar leaves and time rows for every bundle; replaced by MES's own records |
| The work order's barcode as the coupon (`<MO>/<id>`) | TD v0.3 | Bundles moved under the MO (MES-07) |
| Start, pause with a reason, resume, finish | Spec v0.6, TD v0.2 | Pause approvals, overlap rules and automatic pauses; grants replace pauses (IE DEC-31) |
| Single scan only | 2026-10-21 | Bundle time included waits, idle time invisible; kept as the fallback when a finish is missing (MES-08) |
| Leader command cards (leader badge → card with a reason and minutes → worker badge) | 2026-10-21, same day | Grants became a plain back-office screen; any later scan form is MES configuration |
| A CLEAR card to remove a worker from a bundle | 2026-10-21, same day | Credit moves are a back-office action by an authorised user |
| Repairs recorded in Odoo by line leaders or QC, with no time (IE, 2026-12-21) | 2026-12-22 | Repairs had earned minutes but no time, which distorted family efficiency; they are scanned like production instead (MES-26) |
| A breakdown button that starts OS-01 and a maintenance call | Single-scan note R-9 | No maintenance link (MES-10) |
| Refusing a scan at the station, in real time | TD v0.3 §4.4 | Offline capture: Odoo judges on arrival; the terminal warns from its reference set |
| Server time for prompt scans, device time only for queued ones | TD-08 | One rule: device time corrected by the learned offset |
| A "running long" list of workers on their current bundle | Single-scan note R-11 | Deferred with real-time |
| Workers seeing their own figures at the terminal | Spec v0.6 RT-4 | Later: needs privacy rules on shared terminals and IE's daily figures |
| Coupons torn off and collected (paper piece-rate practice) | Research | The finish scans the same coupon, and the scans replace paper collection |
| Direct database access from terminals | 2026-12-11 | Bypasses Odoo's rules and audit (MES-06) |
| Odoo API keys for terminals (first draft of technical design v1.0) | 2026-12-11 | A global Odoo API key also works as a password for Odoo's general external API (`odoo/odoo/addons/base/models/res_users.py:2306-2330`), so a key copied off a device would open far more than scanning. Replaced by MES tokens (MES-15) |

---

## 11. Open items and technical flags

### 11.1 Open items

| ID | Item |
|----|------|
| OPEN-M2 | Devices and how many: likely PCs running Debian with HID scanners (2D imagers recommended), phones with cameras; how many terminals per line, and which are used by one person or several. Setup, not design. |
| OPEN-M3 | Ticket media, printer, layout and symbology: decided by the pilot of the Bundle Tickets note §9. Who prints (planner or cutting room). |
| OPEN-M4 | Bundle quantities: a fixed size with a remainder, or typed per bundle from the cut. Both are offered (§4.1); which is the norm is practice. |
| OPEN-M6 | **Closed 2026-12-14** (Peter): cancelling an MO cancels its bundles and keeps the credits already earned; the reference set includes bundles of MOs done within the last 7 days (technical design §3.9, §3.11). |
| OPEN-M5 | The scanning test (viability gate V5): now a test of batch sync and throughput with `workers = 2`, since the worker no longer waits for Odoo. |

### 11.2 Technical flags

| ID | Flag |
|----|------|
| FLAG-TECH-M1 | What happens to bundles when an MO is split, merged or its quantity changes. Resolved: technical design §3.2 (backorder moves, split and merge refused, quantity free). |
| FLAG-TECH-M2 | Coupon and badge code formats: symbology (Code 128 or QR), content (bundle and operation IDs), telling them apart, and length for small printers. Resolved: TD-57, MES-23. |
| FLAG-TECH-M3 | The PWA: offline app shell, local storage, scanner input as keyboard events, camera scanning optional, HTTPS. |
| FLAG-TECH-M4 | Endpoints: batch upload with idempotency by scan ID, the reference-set download, server time in every reply; thin routes with the logic in model methods, tested without `HttpCase`. |
| FLAG-TECH-M5 | Judging scans in worker scan-time order as late batches arrive, including moving a credit when an earlier scan turns up. |
| FLAG-TECH-M6 | Terminal tokens (issue, hash, revoke), the network allow-list behind the reverse proxy, limits and refusal logging (§9.2). |
| FLAG-TECH-M7 | Modules: `mes_capture` (bundles, scans, credits, review list, terminals, endpoints), with the PWA in it or in a separate module. Resolved: `mes_terminal` holds the PWA (TD-53). |

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-11 | First version. Gathers every MES premise and decision since 2026-10-20: scope; architecture; bundles and tickets; terminal modes, scanning, feedback, queue, sync and time; Odoo's judging rules; the review list; the back office; roles; dropped ideas with their reasons; open items and technical flags. MES-11 to MES-14 proposed. |
| 0.1 | 2026-12-11 (later) | MES-11 to MES-14 agreed by Peter. Hosting and connectivity context added (§2.2), and manual transfer marked low priority (MES-14, §5.4). OPEN-M1 closed. |
| 0.1 | 2026-12-11 (security) | §9 becomes *Roles, access and security*. New §9.2 covers who can reach the app, terminal tokens, limits, devices, monitoring and back-office accounts. MES-15 to MES-19 agreed by Peter (fixed factory IP, online hosting today, company-owned devices). MES-20 (two-factor login) proposed. Terminal users replaced by tokens (§3, §8.4, FLAG-TECH-M6). |
| 0.1 | 2026-12-12 | **Security review.** MES-16 revised by Peter: the allow-list covers the sync endpoint only, as one server-wide setting, and nginx restores the client address behind Cloudflare. MES-20 agreed, for all employees through `auth_totp_mail_enforce`. New MES-21: the *Shop Floor: Supervisor* group. Decision rows only: §9 still has the earlier wording. |
| 0.1 | 2026-12-12 (tickets) | MES-22 (part tickets) agreed by Peter; MES-23 (coupon symbology as a company setting) proposed. Bundles and tickets now have their own document, `Bundle Tickets — Design Note v0.1.md`. Decision rows only: §4.2 still says one ticket per bundle. Later the same day, MES-22 reworded: ticket parts are sections in timeSSD's Group shape, one ticket per section (Peter). MES-23 agreed. |
| 0.1 | 2026-12-12 (body) | **Body brought in line** with MES-16 and MES-20 to MES-23: companions (Bundle Tickets note, technical design v1.0, module doc); bundles' default line and MO events (§4.1); tickets per section (§4.2); planners and sections (§8.1); setup scanning (§8.4); the supervisor group (§9.1); the allow-list on the sync endpoint only, Cloudflare, two-factor login (§9.2); OPEN-M2, M3 and new M6; FLAG-TECH-M1, M2 and M7 resolved. |
| 0.1 | 2026-12-14 | **No terminal modes** (Peter). MES-03, MES-04 and MES-11 revised: one rule for every terminal, the identity staying until another badge, the terminal's idle time or the day change; the idle time is set per terminal; the shared mode's clearing after each coupon is dropped. §5.1 rewritten, §5.3 and §8.4 updated, OPEN-M2 reworded. |
| 0.1 | 2026-12-14 (step 2) | OPEN-M6 closed by Peter: an MO's cancel keeps earned credits (§4.1); bundles of MOs done within 7 days stay in the reference set. |
| 0.1 | 2026-12-14 (terminal) | `mes_terminal`'s questions agreed by Peter: MES-12 amended (undo by button and the `MES-UNDO` command card); MES-24 (kiosk browser, no installation, 1D/2D HID scanners, no camera); MES-25 (refusal pause); §5.3 finish message without the standard minutes; the Vietnamese screen texts of the module doc. |
| 0.1 | 2026-12-22 (repairs) | **MES-26** (Peter, IE DEC-45): repair scans with the *Repair* key or the `MES-REPAIR` card, then the coupon; the next scan of it finishes the repair; Odoo credits cleared pieces and sends the rest to the review list. §1.2–1.4, §3, §5.2, §5.3, §6, §7 and §10 updated. |
| 0.1 | 2026-12-23 | §5.2 corrected (Peter), MES-26: only a plain scan finishes a repair; *Repair* used again on the same coupon starts a new one. It said "with or without the card", which Odoo does not do and which would lose a second repair after QC failed the first. |
