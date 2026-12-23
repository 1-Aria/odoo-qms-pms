QC staff need *Quality Control: User*, and *Manager* to approve. On an inspection, set the *Detection Point*,
answer the questions with their failed quantities, then scan the coupons under *Defect Attributions* and choose
the defect each piece shows. Attribute a piece once per operation, also when it shows two defects. A re-inspection
of reworked pieces carries no attributions.

Attributions count once the inspection is approved. To correct one while its IE period is open: *Cancel*,
*Draft*, *Mark todo*, correct it, then confirm and approve again. All attributions are listed under
*Industrial Engineering → Quality → Defects*.

**What becomes of a defect.** Once the inspection is confirmed, each defect shows its status, and quality control finishes
it in the same inspection:

- **Workers scan their repairs:** the *Repair* key or the `MES-REPAIR` card, then the bundle's coupon, and the coupon again
  when done. The repair covers the defect's open pieces and is timed like any bundle. Quality control sets its result on the
  *Repairs* page with *Pass*, *Partly Passed* or *Fail*, and can return it to pending while its IE period is open, or
  *Remove* a pending one.
- *Record Repair* credits a repair by hand, for a repair nobody scanned: scan the repairer's badge, then *Record and Pass*.
  It has no bundle time.
- *Close Without Repair*: for pieces nobody will repair, choose the usage decision. It changes no figure and moves no stock:
  book scrap and seconds with *Scrap*.

Name the operation on every defect whose repair means redoing it, whatever the cause: only those can be repaired here.
Deductions and repairs count from the day the supervisor approves the inspection, so there is no need to wait for it.

In the lists of credits, *Kind* tells repairs from production. A repair's quantity is the pieces repaired;
*Passed Pieces* are those quality control passed, and only they earn minutes. A repair with no passed piece is
not counted yet: it is under *Unbooked Credits*, not *Credits*.

*Defect Follow-up* lists the defects that are not finished, over all inspections; scan a coupon into its search to find
the piece in hand. Its pivot and graph show defects by code and operation: remove *Not
Finished* to see all of them. Defects by line, DHU and the Pareto by code are in *Quality Control → Reporting*.

A repaired piece that shows the same defect again is a failed repair: return the repair to pending and fail it, and do
not attribute the piece a second time. A defect overlooked before is a new finding, attributed as any other. An
inspection with repairs cannot be corrected until they are deleted.
