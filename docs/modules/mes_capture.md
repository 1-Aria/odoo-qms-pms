# mes_capture

Shop-floor capture for IE (MES), part 1 of the IE-MES suite:
- bundles under the manufacturing order, generated at cutting;
- sections on the BoM's operations, and one printed ticket per section for each bundle, with one coupon per
  operation in Code 128 or QR;
- the terminal register, with one revocable token per terminal device;
- the MES company settings and the server-wide network allow-list;
- the *Shop Floor: Supervisor* group.

Step 2 adds the scan journal, credits, judging, the review list and the sync endpoint. MES knows nothing of
IE: IE's modules add their rules by inheritance (TD-58).

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §3 (TD-53 to TD-68) and `docs/IE-MES/MES_Specification_v0.1.md`
(MES-01 to MES-23); bundles, sections and tickets: `docs/IE-MES/Bundle Tickets — Design Note v0.1.md`.
The decisions of 2026-12-12 (MES-16, MES-20 to MES-23, TD-66, TD-68, TD-69, spec DEC-38) are in those documents'
decision logs, and their body sections were brought in line the same day.

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Bundles: generation, numbering, cancelling, the MO hooks (cancel, backorder, split and merge refused). Sections on BoM operations. The ticket report: one ticket per section, coupons in Code 128 or QR. The terminal register with its token actions and look-up. Company settings and the server-wide allow-list. The supervisor group, access rules and menus. Tests | code delivered 2026-12-12 | 2026-12-12, first `-i` with tests: 40 post-tests, 2 errors. `test_supervisor_terminals`: `message_post` refuses a user without an email address, so the token actions used `_message_log` instead (a real bug: line leaders may have no email). `test_company_rule`: the second company's work centre took the current company's calendar; the fixture passes its own. Rerun pending |
| 2 | `mes.scan`, `mes.credit`, judging (TD-55), `mes.review`, supervisor actions, the sync endpoint and reference set; the terminal's sync, refusal and *stale* fields; dependency on `hr`. The credit conditions on the quantity lock, cancelling, deleting and the backorder hook (D11). The MO cancel of bundles that hold credits (to decide) | planned | |

## Technical design decisions this step rests on

All agreed by Peter on 2026-12-12, as recommended here:

| TD | Subject | Agreed as |
|---|---|---|
| TD-53 | Seven modules in one chain, `mes_capture` first | Agree |
| TD-57 | Coupon code `M<bundle id>-<operation id>` | Agree. The image is drawn by the QWeb barcode widget (D8), not the `/report/barcode` route, in the company's symbology (MES-23, agreed) |
| TD-62 | Capture settings are company settings | Agree, without the allow-list, which is server-wide (TD-66 revised 2026-12-12). Adds the shared-terminal identity timeout and the coupon symbology (D13). Spec DEC-21 and §12 amended to match |
| TD-63 | Bundles of an MO marked done with a backorder move to the backorder | Agree, with the hook in D5 |
| TD-64 | Odoo work orders left alone | Agree. Nothing in this step touches work orders |

## Divergences from the design

Against technical design §3.1–3.4 and §3.12 before 2026-12-12. The design was brought in line with these the same day; they stay listed as the record of what the code reading changed:
- **The supervisor group** stands apart from MRP User (TD-68 / MES-21, agreed 2026-12-12), not implying it (D1).
- **The bundle name** is set once at creation, not a stored compute (D3).
- **The cancel hook** is on `_action_cancel`, not `action_cancel`, and applies only to MOs that end up cancelled (D4).
- **Manual split is refused too,** like merge (D6). FLAG-TECH-M1 did not cover the split wizard.
- **The operations** are the BoM's operations that apply to the MO's variant, not all `operation_ids` (D7).
- **One ticket per section,** not one ticket per bundle (MES-22, agreed 2026-12-12): sections on BoM operations (D15), and the report prints a ticket per section (D8).
- **The coupon number** on the ticket is the operation's position in the whole OB (1, 2, …), not its `sequence` value (10, 20, …) (D8).
- **Terminals.** MRP users have no access to them, where the design gave them read access. Token fields are readable by system administrators only. The terminal has a chatter (D14). Its sync, refusal and *stale* fields come in step 2.
- **The allow-list** is server-wide, not on `res.company` (TD-66 revised 2026-12-12).
- **Deleting** a printed bundle is refused. The design refuses it only for bundles with a scan or credit, which step 2 adds (D10).
- **Generation** is refused for draft, done and cancelled MOs and for MOs without applicable operations (D9). The design said nothing on this.

## Decisions

| # | Decision |
|---|---|
| D1 | **The supervisor group** (TD-68).<br>• **Group and category:** `group_mes_supervisor`, *Supervisor*, in the category `module_category_shop_floor`, *Shop Floor*, whose parent is `base.module_category_manufacturing`. The user form shows it as its own selection under Manufacturing, and MRP's User/Administrator selection is unchanged (`odoo/odoo/addons/base/models/res_users.py:1843-1858`).<br>• **Implications:** it implies `base.group_user`; `mrp.group_mrp_manager` implies it.<br>• **Read access to MRP:** it gets read access to `mrp.production`, `mrp.bom`, `mrp.routing.workcenter` and `mrp.workcenter`, and nothing else from MRP or stock. |
| D2 | **Who does what.**<br>• **Planners** (`mrp.group_mrp_user`) and supervisors generate bundles, print tickets, change a bundle's line or shade, and cancel bundles.<br>• **MRP administrators** also delete unprinted bundles.<br>• **Supervisors** manage terminals and their tokens; MRP administrators also delete terminals.<br>• **Company rule:** a record rule limits bundles and terminals to the user's companies. |
| D3 | **The bundle name** is `<MO name>-<number, at least 2 digits>`, e.g. `WH/MO/00412-03`. It is set at creation and never recomputed: the first backorder renames the original MO (`odoo/addons/mrp/models/mrp_production.py:1918-1919`), and printed tickets must keep matching. A bundle moved to a backorder keeps its name. |
| D4 | **Cancelled MO.** `_action_cancel` is extended: after `super()`, the open bundles of those MOs whose state is `cancel` are cancelled with the reason *MO cancelled*, with elevated rights.<br>• **Why `_action_cancel`:** cancelling stock moves cancels the MO through `_action_cancel` directly, bypassing `action_cancel` (`odoo/addons/mrp/models/stock_move.py:617-622`).<br>• **Why the state check:** an MO with a flexible BoM can end up `done` instead (`mrp_production.py:1795`). |
| D5 | **Backorder at mark done** (TD-63).<br>• **The flag:** `button_mark_done` calls `super()` with the context key `mes_bundle_backorder`.<br>• **The move:** `_split_productions` is extended. When the key is set, after `super()` it moves each original MO's open bundles to the backorder that follows it in the returned recordset. That recordset is ordered original, its backorders, next original, … (`mrp_production.py:1878-1893`).<br>• **What moves:** bundles for which `_mes_stays_on_done_mo()` is False. In step 1 that is every open bundle; step 2 keeps bundles whose last operation has an active credit.<br>• **Other callers:** `_split_productions` also serves the split wizard, batch produce and subcontracting (`odoo/addons/mrp/wizard/mrp_production_split.py:69`, `odoo/addons/mrp_subcontracting/models/stock_move.py:97-106`). Without the key nothing moves. |
| D6 | **Split and merge are refused** for MOs with an open bundle, in `_pre_action_split_merge_hook` (`mrp_production.py:2794`), after `super()`. Both `action_split` and `action_merge` call it. A change of MO quantity is free: bundle quantities stand on their own. |
| D7 | **The bundle's operations** are its MO's BoM operations for which `_skip_operation_line(product)` is False: archived operations and operations limited to other variants are left out (`odoo/addons/mrp/models/mrp_routing.py:167-179`). They are sorted by `(sequence, id)`. The BoM of a confirmed MO cannot change (`odoo/addons/mrp/views/mrp_production_views.xml:315-318`), and generation needs a confirmed MO (D9), so a bundle's operations follow its BoM. |
| D8 | **The tickets** (MES-22, design note §4, §7).<br>• **One ticket per section:** a bundle prints one ticket for each section its operations name, in the order of each section's first operation (D15). Operations without a section form one ticket of their own, titled with the style.<br>• **Layout:** each bundle starts a new page. Its tickets follow one another, each in a box with a dashed cut line, never split across pages.<br>• **Ticket header:** the bundle name and size, largest; the section and "*n* of *N*"; style, quantity, shade, line and MO.<br>• **Coupon numbers:** each coupon shows its operation's position in the bundle's whole list of operations (D7), the same on every ticket.<br>• **Barcode:** each coupon's image comes from the QWeb `barcode` widget, which embeds it as a data URI (`odoo/odoo/addons/base/models/ir_qweb_fields.py:741-781`; used with `t-out` in `odoo/addons/product/report/product_product_templates.xml:16`). The PDF renderer fetches no image over HTTP. The symbology is the company's (D16).<br>• **Paper:** the report's own paper format, editable in Odoo (OPEN-M3, TD-OPEN-11). |
| D9 | **Generation** (`mes.bundle.generate`) for one MO in state `confirmed`, `progress` or `to_close` that has at least one operation (D7).<br>• **By bundle size:** splits what is not yet bundled (MO quantity − open bundles' quantity) into bundles of that size, the last taking the remainder. With nothing left, it refuses and points to the list mode.<br>• **By list:** one bundle per quantity typed.<br>• **Shade and line** apply to all bundles generated. Numbers continue after the MO's highest number, cancelled bundles included.<br>• **The difference** between the bundled total and the MO quantity is shown, not refused. |
| D10 | **Quantity and deletion.** A bundle's quantity cannot change once its ticket is printed (`printed_at` set). A printed bundle cannot be deleted; it is cancelled, so that scans of its ticket are recognised as scans of a cancelled bundle. Cancelling needs a reason and is final. |
| D11 | **Rules waiting for step 2.** The design also bases these rules on credits, which come in step 2:<br>• quantity locked once a credit exists;<br>• no cancelling while a credit is active;<br>• no deleting with any scan or credit;<br>• the backorder keeps bundles whose last operation is credited.<br>Step 1 applies them on `printed_at` only, where the design says so, and through `_mes_stays_on_done_mo()` (D5). |
| D12 | **The coupon code** is `M<bundle id>-<operation id>` (TD-57). `_mes_parse_coupon` accepts only `^M(\d{1,9})-(\d{1,9})$`. A badge cannot match it, since core allows only letters and digits in a Badge ID (`odoo/addons/hr/models/hr_employee.py:441-446`). |
| D13 | **Settings.**<br>• **Company settings** (TD-62): bundle size, coupon symbology (D16), repeat and undo windows, the dedicated-terminal identity timeout, the shared-terminal identity timeout, refresh, queue warning, stale threshold, maximum events per sync. Step 1 uses the bundle size and the symbology; the rest are read by step 2 and `mes_terminal`.<br>• **Server-wide** (TD-66): the allowed networks, in `ir.config_parameter` `mes_capture.allowed_networks`. |
| D14 | **Terminal tokens** (TD-56).<br>• **Storage:** a token is `secrets.token_urlsafe(32)`. The terminal stores its first 8 characters (`token_index`) and its SHA-256 (`token_hash`), never the token. Both fields are readable by `base.group_system` only and are written with elevated rights after an access check.<br>• **Setup code:** *New Token* shows the token once, as a setup QR in a transient wizard. The QR is drawn in Python (`ir.actions.report.barcode`, `odoo/odoo/addons/base/models/ir_actions_report.py:675`), never through the `/report/barcode` URL, which would put the token in the request logs. *Done* clears the image. A wizard closed otherwise keeps it until the transient vacuum.<br>• **Chatter:** issuing and revoking a token post a message on the terminal. |
| D15 | **Sections** (MES-22; design note §5).<br>• **The list:** `mes.section`, shaped like timeSSD's Group: code, name, sequence, active. It is master data, shared by the companies, entered by hand (TD-37). MRP administrators maintain it; planners and supervisors read it.<br>• **On the operation:** each BoM operation may name a section (`mrp.routing.workcenter.mes_section_id`). The section belongs to the style's OB, not to IE's method.<br>• **Kept apart from QMS object parts,** which are defect locations. The two are aligned by codes, never coupled (FG-26), so the module does not depend on `qms_catalog`.<br>• **Extended later:** IE can extend the model (product type, stage) when line engineering returns. |
| D16 | **Coupon symbology** (MES-23): a company setting, *Code 128* (default) or *QR*. It changes only how tickets are printed: the coupon's content is the same either way. |

## Folder structure

```
mes_capture/
├── __init__.py, __manifest__.py
├── models/
│   ├── __init__.py
│   ├── mes_bundle.py
│   ├── mes_section.py
│   ├── mes_terminal.py
│   ├── mrp_production.py
│   ├── mrp_routing_workcenter.py
│   ├── res_company.py
│   └── res_config_settings.py
├── wizards/
│   ├── __init__.py
│   ├── mes_bundle_cancel.py
│   ├── mes_bundle_cancel_views.xml
│   ├── mes_bundle_generate.py
│   ├── mes_bundle_generate_views.xml
│   ├── mes_terminal_token.py
│   └── mes_terminal_token_views.xml
├── report/
│   ├── __init__.py
│   ├── mes_bundle_ticket.py
│   ├── mes_bundle_ticket_report.xml
│   └── mes_bundle_ticket_templates.xml
├── security/
│   ├── mes_capture_groups.xml
│   ├── ir.model.access.csv
│   └── mes_capture_security.xml
├── views/
│   ├── mes_bundle_views.xml
│   ├── mes_section_views.xml
│   ├── mes_terminal_views.xml
│   ├── mrp_production_views.xml
│   ├── mrp_routing_workcenter_views.xml
│   ├── res_config_settings_views.xml
│   └── mes_menus.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_bundle.py
│   ├── test_mo_hooks.py
│   ├── test_ticket.py
│   ├── test_terminal.py
│   └── test_access.py
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `MES Capture` |
| `summary` | `Shop-floor capture: bundles under the MO with one coupon ticket per section, terminal register with device tokens` |
| `version` | `18.0.1.0.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Manufacturing/Manufacturing` |
| `depends` | `mrp` |
| `data` | `security/mes_capture_groups.xml`, `security/ir.model.access.csv`, `security/mes_capture_security.xml`, `report/mes_bundle_ticket_report.xml`, `report/mes_bundle_ticket_templates.xml`, `wizards/mes_bundle_generate_views.xml`, `wizards/mes_bundle_cancel_views.xml`, `wizards/mes_terminal_token_views.xml`, `views/mes_section_views.xml`, `views/mrp_routing_workcenter_views.xml`, `views/mes_bundle_views.xml`, `views/mes_terminal_views.xml`, `views/mrp_production_views.xml`, `views/res_config_settings_views.xml`, `views/mes_menus.xml` |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | `from . import models, report, wizards` |
| `models/__init__.py` | `from . import mes_section, mes_bundle, mes_terminal, mrp_production, mrp_routing_workcenter, res_company, res_config_settings` |
| `wizards/__init__.py` | `from . import mes_bundle_cancel, mes_bundle_generate, mes_terminal_token` |
| `report/__init__.py` | `from . import mes_bundle_ticket` |
| `tests/__init__.py` | `from . import test_access, test_bundle, test_mo_hooks, test_terminal, test_ticket` |

## Groups

`security/mes_capture_groups.xml`:

| Record id | Model | Content |
|---|---|---|
| `module_category_shop_floor` | `ir.module.category` | `name` *Shop Floor*; `parent_id` `base.module_category_manufacturing`; `sequence` 20 |
| `group_mes_supervisor` | `res.groups` | `name` *Supervisor*; `category_id` `module_category_shop_floor`; `implied_ids` `[Command.link(ref("base.group_user"))]`; `comment` *Works the shop-floor review list, sets and moves credits, and manages terminals and their tokens. Reads manufacturing orders without editing them.* |
| `mrp.group_mrp_manager` | `res.groups` (extended) | `implied_ids` `[Command.link(ref("group_mes_supervisor"))]` |

## Access

`security/ir.model.access.csv`:

| id | name | model | group | r | w | c | d |
|---|---|---|---|---|---|---|---|
| `access_mes_bundle_mrp_user` | `mes.bundle mrp user` | `model_mes_bundle` | `mrp.group_mrp_user` | 1 | 1 | 1 | 0 |
| `access_mes_bundle_supervisor` | `mes.bundle supervisor` | `model_mes_bundle` | `group_mes_supervisor` | 1 | 1 | 1 | 0 |
| `access_mes_bundle_mrp_manager` | `mes.bundle mrp manager` | `model_mes_bundle` | `mrp.group_mrp_manager` | 1 | 1 | 1 | 1 |
| `access_mes_section_mrp_user` | `mes.section mrp user` | `model_mes_section` | `mrp.group_mrp_user` | 1 | 0 | 0 | 0 |
| `access_mes_section_supervisor` | `mes.section supervisor` | `model_mes_section` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mes_section_mrp_manager` | `mes.section mrp manager` | `model_mes_section` | `mrp.group_mrp_manager` | 1 | 1 | 1 | 1 |
| `access_mes_terminal_supervisor` | `mes.terminal supervisor` | `model_mes_terminal` | `group_mes_supervisor` | 1 | 1 | 1 | 0 |
| `access_mes_terminal_mrp_manager` | `mes.terminal mrp manager` | `model_mes_terminal` | `mrp.group_mrp_manager` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_generate_mrp_user` | `mes.bundle.generate mrp user` | `model_mes_bundle_generate` | `mrp.group_mrp_user` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_generate_supervisor` | `mes.bundle.generate supervisor` | `model_mes_bundle_generate` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_cancel_mrp_user` | `mes.bundle.cancel mrp user` | `model_mes_bundle_cancel` | `mrp.group_mrp_user` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_cancel_supervisor` | `mes.bundle.cancel supervisor` | `model_mes_bundle_cancel` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mes_terminal_token_supervisor` | `mes.terminal.token supervisor` | `model_mes_terminal_token` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mrp_production_mes_supervisor` | `mrp.production mes supervisor` | `mrp.model_mrp_production` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mrp_bom_mes_supervisor` | `mrp.bom mes supervisor` | `mrp.model_mrp_bom` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mrp_routing_workcenter_mes_supervisor` | `mrp.routing.workcenter mes supervisor` | `mrp.model_mrp_routing_workcenter` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mrp_workcenter_mes_supervisor` | `mrp.workcenter mes supervisor` | `mrp.model_mrp_workcenter` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |

`security/mes_capture_security.xml`: global record rules, `domain_force` `[('company_id', 'in', company_ids)]`:
- `mes_bundle_company_rule` on `model_mes_bundle`;
- `mes_terminal_company_rule` on `model_mes_terminal`.

## Models

### `mes.section` — `models/mes_section.py`

`_name = "mes.section"`, `_description = "Section"`, `_order = "sequence, code"`, `_rec_names_search = ["code", "name"]`

| Field | Type | Attributes |
|---|---|---|
| `code` | Char | required; help *The IE's code for the section, e.g. SHR03.* |
| `name` | Char | required; `translate=True`; help *e.g. Collar, Sleeve, Front, Body. Each section prints as one ticket of a bundle.* |
| `sequence` | Integer | default 10 |
| `active` | Boolean | default `True` |

SQL constraint `code_unique`: `UNIQUE (code)`, message *This section code already exists.*

**`_compute_display_name()`** — `@api.depends("code", "name")`: `"[<code>] <name>"`.

### `mrp.routing.workcenter` — `models/mrp_routing_workcenter.py`

`_inherit = "mrp.routing.workcenter"`

| Field | Type | Attributes |
|---|---|---|
| `mes_section_id` | Many2one `mes.section` | string *Section*; `ondelete="restrict"`; `index="btree_not_null"`; help *The part of the garment this operation is sewn on, as components move on the floor. Each section prints as one ticket of a bundle; joining operations take the section that continues after the join.* |

The field keeps the default `copy=True`, so a new `mrp_bom_version` version and *Copy Existing Operations* keep the sections.

### `mes.bundle` — `models/mes_bundle.py`

`_name = "mes.bundle"`, `_description = "Bundle"`, `_inherit = ["mail.thread"]`, `_order = "production_id desc, number"`,
`_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | string *Bundle*; required; `readonly=True`; `copy=False`; `index="trigram"`. Set in `create` (D3) |
| `production_id` | Many2one `mrp.production` | string *Manufacturing Order*; required; `readonly=True`; `index=True`; `ondelete="restrict"`; `check_company=True`; `tracking=True` |
| `number` | Integer | required; `readonly=True`; `copy=False` |
| `product_id` | Many2one `product.product` | `related="production_id.product_id"`; `store=True`; `index=True` |
| `product_tmpl_id` | Many2one `product.template` | string *Style*; `related="product_id.product_tmpl_id"`; `store=True`; `index=True` |
| `product_uom_id` | Many2one `uom.uom` | `related="production_id.product_uom_id"` |
| `production_state` | Selection | string *MO Status*; `related="production_id.state"` |
| `production_qty` | Float | string *MO Quantity*; `related="production_id.product_qty"` |
| `qty` | Float | string *Quantity*; required; `digits="Product Unit of Measure"`; `tracking=True` |
| `shade` | Char | `tracking=True`; help *Shade or dye lot of the cut panels, for information.* |
| `line_id` | Many2one `mrp.workcenter` | string *Line*; required; `check_company=True`; `tracking=True` |
| `state` | Selection | `[("open", "Open"), ("cancelled", "Cancelled")]`; required; default `"open"`; `readonly=True`; `copy=False`; `tracking=True` |
| `cancel_reason` | Char | `readonly=True`; `copy=False`; `tracking=True` |
| `printed_at` | Datetime | string *First Printed*; `readonly=True`; `copy=False` |
| `operation_count` | Integer | string *Operations*; non-stored compute `_compute_operation_count`: `len(bundle._mes_operations())` |
| `company_id` | Many2one `res.company` | `related="production_id.company_id"`; `store=True`; `index=True` |

SQL constraints:
- `production_number_unique`: `UNIQUE (production_id, number)`, message *A bundle number is used only once per manufacturing order.*
- `qty_positive`: `CHECK (qty > 0)`, message *A bundle's quantity must be positive.*

**`create(vals_list)`** — `@api.model_create_multi`. With context `mail_create_nolog=True`. For each `vals`:
1. Without `number`: the highest `number` of the production's bundles (cancelled included, read with `sudo()`), plus the numbers already given to earlier `vals` of the same production in this call, + 1.
2. `name` = `"%s-%02d" % (production.name, number)`.

Then `super()`.

**`write(vals)`**: if `"qty"` is in `vals` and any record has `printed_at` → `UserError` *The quantity of %(bundles)s cannot change: the ticket is printed. Cancel the bundle and generate a new one.* Otherwise `super()`.

**`_unlink_except_printed()`** — `@api.ondelete(at_uninstall=False)`: any record with `printed_at` → `UserError` *%(bundles)s cannot be deleted: the ticket is printed. Cancel the bundle instead.*

**`_mes_production_operations(production)`** — `@api.model`: returns `production.bom_id.operation_ids.filtered(lambda op: not op._skip_operation_line(production.product_id)).sorted(lambda op: (op.sequence, op.id))` (D7). The generation wizard uses it before any bundle exists.

**`_mes_operations()`**: `ensure_one()`. Returns `_mes_production_operations(self.production_id)`.

**`_mes_tickets()`**: `ensure_one()`. Returns the bundle's tickets as a list of dicts, in print order:
1. `operations = self._mes_operations()`; each operation's number is its position in `operations`, from 1.
2. Operations are grouped by `mes_section_id`, those without a section forming one group. Groups are ordered by the number of their first operation.
3. Each dict holds:
   - `section`: the `mes.section` record, or an empty one;
   - `title`: the section's `name`, or the style's name (`product_tmpl_id.name`) for the group without a section;
   - `index` and `count`: the ticket's position, from 1, and the number of tickets;
   - `lines`: a list of `(number, operation)` in OB order.

**`_mes_coupon(operation)`**: `ensure_one()`. Returns `"M%d-%d" % (self.id, operation.id)`.

**`_mes_parse_coupon(code)`** — `@api.model`: `None` for anything but a string; otherwise `re.fullmatch(r"M(\d{1,9})-(\d{1,9})")` against `code` with surrounding white space removed. Returns `(bundle_id, operation_id)` as integers, or `None`.

**`_mes_cancel(reason)`**: any record not `open` → `UserError` *Only open bundles can be cancelled.* Then `write({"state": "cancelled", "cancel_reason": reason})`. Step 2 adds the credit check.

**`_mes_stays_on_done_mo()`**: `ensure_one()`. Returns `False`. Step 2 returns True when the bundle's last operation has an active credit (D5, D11).

**`action_cancel()`**: returns the `mes.bundle.cancel` wizard (`ir.actions.act_window`, `target="new"`) with `default_bundle_ids` = `self.ids`.

**`_mes_check_printable()`**: any record `cancelled` → `UserError` *Tickets of cancelled bundles cannot be printed.*

**`action_print_ticket()`**: `_mes_check_printable()`, then returns `self.env.ref("mes_capture.action_report_bundle_ticket").report_action(self, config=False)`.

All messages are translatable (`self.env._(...)`).

### `mes.terminal` — `models/mes_terminal.py`

`_name = "mes.terminal"`, `_description = "MES Terminal"`, `_inherit = ["mail.thread"]`, `_order = "company_id, name"`,
`_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | required; `tracking=True`; help *Where the device is, e.g. Line 3 – station 12.* |
| `mode` | Selection | `[("dedicated", "Dedicated"), ("shared", "Shared")]`; required; default `"dedicated"`; `tracking=True`; help *Dedicated: one workstation, the worker badges once. Shared: the worker badges before every coupon.* |
| `line_id` | Many2one `mrp.workcenter` | string *Default Line*; `check_company=True`; `tracking=True` |
| `active` | Boolean | default `True`; `tracking=True` |
| `company_id` | Many2one `res.company` | required; default `lambda self: self.env.company`; `index=True` |
| `token_index` | Char | `index=True`; `copy=False`; `groups="base.group_system"` |
| `token_hash` | Char | `copy=False`; `groups="base.group_system"` |
| `token_set_at` | Datetime | string *Token Changed On*; `readonly=True`; `copy=False` |
| `token_set_by` | Many2one `res.users` | string *Token Changed By*; `readonly=True`; `copy=False` |
| `has_token` | Boolean | string *Has Token*; `readonly=True`; `copy=False`. Written with the token fields: True by `_mes_new_token`, False by `action_revoke_token` |
| `network_open` | Boolean | non-stored compute `_compute_network_open`: no network is configured (`not self._mes_allowed_networks_text()`) |

**`_mes_hash(token)`** — `@api.model`: `hashlib.sha256(token.encode()).hexdigest()`.

**`_mes_new_token()`**: `ensure_one()`.
1. `self.check_access("write")`.
2. `token = secrets.token_urlsafe(32)`.
3. `self.sudo().write({"token_index": token[:8], "token_hash": self._mes_hash(token), "has_token": True, "token_set_at": fields.Datetime.now(), "token_set_by": self.env.uid})`.
4. `self._message_log(body=_("New token issued by %s. The device must be set up again.", user name))`: a log note, since `message_post` refuses a user without an email address (`odoo/addons/mail/models/mail_thread.py:2928`), while `_message_log` computes the author with `raise_on_email=False` (`:2868`).
5. Returns `token`.

**`action_new_token()`**: `ensure_one()`. Any record not `active` → `UserError` *Archived terminals cannot get a token.*
1. `token = self._mes_new_token()`.
2. `payload = json.dumps({"mes": 1, "url": self.get_base_url(), "terminal": self.id, "token": token}, separators=(",", ":"))`.
3. `png = self.env["ir.actions.report"].barcode("QR", payload, width=360, height=360, barLevel="M")`.
4. Creates `mes.terminal.token` with `terminal_id` and `qr_image` = `base64.b64encode(png)`.
5. Returns it as `ir.actions.act_window`, `target="new"`, form view `mes_terminal_token_view_form`.

**`action_revoke_token()`**:
1. `self.check_access("write")`.
2. `self.sudo().write({"token_index": False, "token_hash": False, "has_token": False, "token_set_at": now, "token_set_by": uid})`.
3. `self._message_log_batch({terminal.id: _("Token revoked by %s.", user name)})` for all records.

**`_mes_terminal_for_token(token)`** — `@api.model`. Returns the active terminal holding `token`, else an empty recordset:
1. `token` not a string, or shorter than 9 characters → empty.
2. `candidates = self.sudo().with_context(active_test=False).search([("token_index", "=", token[:8])])`.
3. The candidate whose `token_hash` matches `_mes_hash(token)` under `hmac.compare_digest`. None → empty.
4. A match that is not `active` → empty.

**`_mes_allowed_networks_text()`** — `@api.model`: `self.env["ir.config_parameter"].sudo().get_param("mes_capture.allowed_networks", "")`, stripped.

**`split_networks(text)`** — a module-level function in `models/mes_terminal.py`: the non-empty entries of `text` split on commas, semicolons and white space. `res.config.settings` uses it too.

**`_mes_allowed_networks()`** — `@api.model`: the entries of `split_networks(_mes_allowed_networks_text())`. Each entry goes through `ipaddress.ip_network(entry, strict=False)`. An entry that fails is skipped and logged at `WARNING` (*MES: ignoring invalid allowed network %r*). Returns the list of networks.

**`_mes_address_allowed(address)`** — `@api.model`:
1. Empty text (`_mes_allowed_networks_text()`) → `True`: no restriction (MES-16).
2. `address` that `ipaddress.ip_address` cannot read → `False`. An IPv4-mapped IPv6 address is read as its IPv4 address (`.ipv4_mapped`).
3. `True` when it lies in one of `_mes_allowed_networks()`. Text that holds no valid network allows nothing.

Step 2 calls these from the sync endpoint.

### `mrp.production` — `models/mrp_production.py`

`_inherit = "mrp.production"`

| Field | Type | Attributes |
|---|---|---|
| `mes_bundle_ids` | One2many `mes.bundle` | inverse `production_id`; string *Bundles*; `groups="mrp.group_mrp_user,mes_capture.group_mes_supervisor"`, since Inventory users read MOs without any right on bundles |
| `mes_bundle_count` | Integer | non-stored compute `_compute_mes_bundle_count`: the number of open bundles; same `groups` |

**`_mes_open_bundles()`**: `self.sudo().mes_bundle_ids` filtered on `state == "open"`. The hooks below use it, so they work for users without rights on bundles (a stock user cancelling moves, for example).

**`_action_cancel()`**: `res = super()`; then `self.filtered(lambda p: p.state == "cancel")._mes_open_bundles()._mes_cancel(_("MO cancelled"))`; returns `res` (D4).

**`button_mark_done()`**: `return super(MrpProduction, self.with_context(mes_bundle_backorder=True)).button_mark_done()` (D5).

**`_split_productions(*args, **kwargs)`**: `res = super()` with the same arguments, so overrides that add arguments keep working. When `self.env.context.get("mes_bundle_backorder")`:
1. Walk `res` in order. A record in `self` becomes the current original. The first record after it that is not in `self` is its backorder.
2. For each original with a backorder: `bundles = original._mes_open_bundles().filtered(lambda b: not b._mes_stays_on_done_mo())`.
3. `bundles.write({"production_id": backorder.id})` (elevated rights, from `_mes_open_bundles`).

Returns `res` (D5).

**`_pre_action_split_merge_hook(merge=False, split=False)`**: `res = super()`. When `merge` or `split`, and any record has an open bundle (`_mes_open_bundles()`) → `UserError` *%(mos)s cannot be split or merged: they have bundles. Cancel the bundles first.* Returns `res` (D6).

**`action_mes_generate_bundles()`**: `ensure_one()`. Returns the `mes.bundle.generate` wizard (`target="new"`) with `default_production_id` = `self.id`.

**`action_mes_view_bundles()`**: `ensure_one()`. Returns `mes_capture.action_mes_bundle`, read through `self.env["ir.actions.act_window"]._for_xml_id(...)`, with domain `[("production_id", "=", self.id)]` and context `{"default_production_id": self.id, "search_default_open": 1}`.

### `res.company` — `models/res_company.py`

`_inherit = "res.company"`

| Field | Type | Default | String |
|---|---|---|---|
| `mes_bundle_size` | Float, `digits="Product Unit of Measure"` | 50 | *Bundle Size* |
| `mes_coupon_symbology` | Selection `[("Code128", "Code 128"), ("QR", "QR")]`, required | `"Code128"` | *Coupon Barcode* |
| `mes_repeat_window_s` | Integer | 30 | *Repeat Window (s)* |
| `mes_undo_window_s` | Integer | 60 | *Undo Window (s)* |
| `mes_identity_timeout_min` | Integer | 120 | *Dedicated Identity Timeout (min)* |
| `mes_shared_identity_s` | Integer | 30 | *Shared Identity Timeout (s)* |
| `mes_refresh_min` | Integer | 5 | *Reference Refresh (min)* |
| `mes_queue_warn_min` | Integer | 240 | *Unsent Scans Warning (min)* |
| `mes_stale_min` | Integer | 60 | *Stale Terminal After (min)* |
| `mes_max_events` | Integer | 500 | *Maximum Events per Sync* |

**`_check_mes_settings()`** — `@api.constrains` on the nine numeric fields: any value ≤ 0 → `ValidationError` *MES settings must be positive.*

### `res.config.settings` — `models/res_config_settings.py`

`_inherit = "res.config.settings"`
- One field per company setting, with the same name: `related="company_id.<field>"`, `readonly=False`.
- `mes_allowed_networks`: Char, `config_parameter="mes_capture.allowed_networks"`, string *Allowed Networks*.

**`_check_mes_allowed_networks()`** — `@api.constrains("mes_allowed_networks")`: each entry, split as in `mes.terminal._mes_allowed_networks()`, must pass `ipaddress.ip_network(entry, strict=False)`. Otherwise `ValidationError` *%(entry)s is not an IP address or network (e.g. 203.0.113.5 or 10.0.0.0/8).*

## Wizards

### `mes.bundle.generate` — `wizards/mes_bundle_generate.py`

`_name = "mes.bundle.generate"`, `_description = "Generate Bundles"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `production_id` | Many2one `mrp.production` | required; `readonly=True`; `ondelete="cascade"` |
| `company_id` | Many2one | `related="production_id.company_id"` |
| `product_uom_id` | Many2one | `related="production_id.product_uom_id"` |
| `mo_qty` | Float | string *MO Quantity*; `related="production_id.product_qty"` |
| `bundled_qty` | Float | string *Already Bundled*; `digits="Product Unit of Measure"`; compute `_compute_bundled_qty` (depends on `production_id.mes_bundle_ids.qty` and `.state`): Σ `qty` of `production_id._mes_open_bundles()` |
| `mode` | Selection | `[("size", "By bundle size"), ("list", "Quantity per bundle")]`; required; default `"size"` |
| `bundle_size` | Float | `digits="Product Unit of Measure"`; compute `_compute_bundle_size` (`production_id.company_id.mes_bundle_size`), `store=True`, `readonly=False`, `precompute=True` |
| `qty_list` | Char | string *Quantities*; help *One quantity per bundle, separated by spaces or commas, e.g. 50 50 48 52.* |
| `shade` | Char | |
| `line_id` | Many2one `mrp.workcenter` | string *Line*; required; `check_company=True`; compute `_compute_line_id` (the line of the production's bundle with the highest number, else empty), `store=True`, `readonly=False`, `precompute=True` |
| `preview` | Char | non-stored compute `_compute_preview`: empty without a production; else `"%(count)s bundles: %(quantities)s"` from `_mes_quantities()`, the quantities written by `_mes_format_quantities` (runs of equal values once: `50 × 4, 30`); or the message of the `UserError` it raises |
| `difference` | Float | `digits="Product Unit of Measure"`; non-stored compute `_compute_preview`: `bundled_qty + Σ new quantities − mo_qty`; 0 when the quantities are invalid |

**`_mes_quantities()`**: `ensure_one()`. Returns the list of new quantities. `rounding = production_id.product_uom_id.rounding or 0.01`. `MAX_BUNDLES = 1000` guards against a bundle size typed far too small.
- **`size`:**
  1. `remaining = mo_qty − bundled_qty`.
  2. `remaining` ≤ 0 (`float_compare`) → `UserError` *The manufacturing order is already bundled (%(bundled)s of %(qty)s). Choose Quantity per bundle to add bundles.*
  3. `bundle_size` ≤ 0 → `UserError` *The bundle size must be positive.*
  4. `remaining / bundle_size > MAX_BUNDLES` → `UserError` *That makes more than %(max)s bundles: check the bundle size.*
  5. Append `bundle_size` while `remaining > bundle_size` (`float_compare`), deducting it each time; then append `float_round(remaining, precision_rounding=rounding)`.
- **`list`:** splits `qty_list` on commas, semicolons and whitespace. An empty list, more than `MAX_BUNDLES` entries, an entry that is not a number, a number that is not finite, or a number ≤ 0 → `UserError` *Enter one positive quantity per bundle, separated by spaces or commas.*

**`_mes_generate()`**: `ensure_one()`.
1. `production_id.state` not in (`confirmed`, `progress`, `to_close`) → `UserError` *Bundles can be generated only for confirmed or running manufacturing orders.*
2. The production has no operation, checked as `mes.bundle._mes_operations()` would on a new bundle of its product → `UserError` *%(mo)s has no operations in its bill of materials: bundles need one coupon per operation.*
3. Creates one `mes.bundle` per quantity from `_mes_quantities()`, in order, with `production_id`, `qty`, `shade` and `line_id`. Numbers are assigned by `create`.
4. Returns the bundles.

**`action_generate()`**: `self._mes_generate()`, then returns `production_id.action_mes_view_bundles()`.

**`action_generate_print()`**: `bundles = self._mes_generate()`. Returns `bundles.action_print_ticket()`.

### `mes.bundle.cancel` — `wizards/mes_bundle_cancel.py`

`_name = "mes.bundle.cancel"`, `_description = "Cancel Bundles"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `bundle_ids` | Many2many `mes.bundle` | required |
| `reason` | Char | required |

**`action_confirm()`**: `self.bundle_ids._mes_cancel(self.reason)`; returns `{"type": "ir.actions.act_window_close"}`.

### `mes.terminal.token` — `wizards/mes_terminal_token.py`

`_name = "mes.terminal.token"`, `_description = "Terminal Setup Code"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `terminal_id` | Many2one `mes.terminal` | required; `readonly=True`; `ondelete="cascade"` |
| `qr_image` | Binary | string *Setup Code*; `attachment=False`; `readonly=True` |

**`action_done()`**: `self.write({"qr_image": False})`; returns `{"type": "ir.actions.act_window_close"}`.

## Report

### `report/mes_bundle_ticket_report.xml`

| Record id | Model | Content |
|---|---|---|
| `paperformat_bundle_ticket` | `report.paperformat` | name *Bundle Ticket*; `format` `A4`; `orientation` `Portrait`; `margin_top` 6; `margin_bottom` 6; `margin_left` 6; `margin_right` 6; `header_line` False; `header_spacing` 0; `dpi` 90 |
| `action_report_bundle_ticket` | `ir.actions.report` | name *Bundle Ticket*; `model` `mes.bundle`; `report_type` `qweb-pdf`; `report_name` and `report_file` `mes_capture.report_bundle_ticket`; `print_report_name` `'Ticket - %s' % object.name`; `binding_model_id` `model_mes_bundle`; `binding_type` `report`; `paperformat_id` `paperformat_bundle_ticket` |

### `report/mes_bundle_ticket_templates.xml`

`report_bundle_ticket`:
- `web.html_container`; for each `bundle` in `docs`, `web.basic_layout` around `<div class="page">`, so each bundle starts a new page.
- `t-set="barcode_options"`, one conditional expression on `bundle.company_id.mes_coupon_symbology`:
  - `Code128`: `{'widget': 'barcode', 'symbology': 'Code128', 'width': 600, 'height': 120, 'quiet': 1, 'img_style': 'width:62mm;height:12mm;'}`;
  - `QR`: `{'widget': 'barcode', 'symbology': 'QR', 'width': 240, 'height': 240, 'img_style': 'width:16mm;height:16mm;'}`.
- For each `ticket` in `bundle._mes_tickets()`, a box with a dashed 1 px border, a 4 mm margin below it and `page-break-inside: avoid`:
  - **Header** (a table):
    - `t-set` `variant` (the variant values joined) and `qty` (`'%g' % bundle.qty`) per bundle.
  - left: `bundle.name` and the size, the variant values `bundle.product_id.product_template_attribute_value_ids` joined with `, `, both large; `ticket['title']`, bold, with "`ticket['index']` / `ticket['count']`";
    - right: style `bundle.product_tmpl_id.name`; quantity `bundle.qty` with `bundle.product_uom_id.name`; shade; line `bundle.line_id.name`; MO `bundle.production_id.name`.
  - **Coupons:** `ticket['lines']`, two per row in a table with fixed column widths, `border-collapse: separate; border-spacing: 4mm 6mm`, an empty cell completing an odd row. Each coupon cell:
    - padding 4 mm, a solid 1 px border;
    - the number, large and bold, then `operation.name`, at 14 pt;
    - small: `bundle.name` · `bundle.qty`;
    - `<div t-out="bundle._mes_coupon(operation)" t-options="barcode_options"/>`;
    - the code in small text under the barcode.
  - Rows of coupons are separated by 6 mm of white space (MES §5.6: neighbouring coupons hard to scan by mistake).

### `report/mes_bundle_ticket.py`

`_name = "report.mes_capture.report_bundle_ticket"`, `_description = "Bundle Ticket"` (AbstractModel)

**`_get_report_values(docids, data=None)`**:
1. `docs = self.env["mes.bundle"].browse(docids)`.
2. `docs._mes_check_printable()`.
3. `docs.filtered(lambda b: not b.printed_at).sudo().write({"printed_at": fields.Datetime.now()})`.
4. Returns `{"doc_ids": docids, "doc_model": "mes.bundle", "docs": docs}`.

## Views

### `views/mes_bundle_views.xml`

| Record id | Type | Content |
|---|---|---|
| `mes_bundle_view_list` | list | `name`, `production_id`, `product_id`, `qty`, `product_uom_id` (`groups="uom.group_uom"`), `shade` (`optional="show"`), `line_id`, `state` (`widget="badge"`, `decoration-success="state == 'open'"`, `decoration-muted="state == 'cancelled'"`), `printed_at` (`optional="hide"`), `company_id` (`groups="base.group_multi_company"`, `optional="hide"`) |
| `mes_bundle_view_form` | form | **header:** button `action_print_ticket` *Print Ticket* (`class="btn-primary"`, `invisible="state != 'open'"`); button `action_cancel` *Cancel* (`invisible="state != 'open'"`); `state` (`widget="statusbar"`). **sheet:** `<h1>` `name`. Group 1: `production_id` twice, once with `groups="mrp.group_mrp_user"` and once with `groups="!mrp.group_mrp_user"` and `options="{'no_open': True}"`; `production_state`; `product_id`; `production_qty`. Group 2: `qty` (`readonly="printed_at"`), `product_uom_id` (`groups="uom.group_uom"`), `shade`, `line_id`, `operation_count`, `printed_at`, `cancel_reason` (`invisible="state != 'cancelled'"`), `company_id` (`groups="base.group_multi_company"`). Then `<chatter/>` |
| `mes_bundle_view_search` | search | `name`, `production_id`, `product_tmpl_id`, `product_id`, `line_id`; filters `open` (*Open*, `[("state", "=", "open")]`), `cancelled` (*Cancelled*, `[("state", "=", "cancelled")]`), `not_printed` (*Not Printed*, `[("printed_at", "=", False)]`); group by `production_id`, `line_id`, `state` |
| `action_mes_bundle` | `ir.actions.act_window` | name *Bundles*; `res_model` `mes.bundle`; `view_mode` `list,form`; context `{"search_default_open": 1}`; `help`: *Bundles are generated from a manufacturing order (Generate Bundles), each with a ticket of one coupon per operation.* |

### `views/mes_section_views.xml`

| Record id | Type | Content |
|---|---|---|
| `mes_section_view_list` | list | `editable="bottom"`; `sequence` (`widget="handle"`), `code`, `name`, `active` (`widget="boolean_toggle"`, `optional="hide"`) |
| `mes_section_view_search` | search | `code`, `name`; filter `archived` (*Archived*, `[("active", "=", False)]`) |
| `action_mes_section` | `ir.actions.act_window` | name *Sections*; `res_model` `mes.section`; `view_mode` `list`; `help`: *Sections are the parts of a garment sewn as separate flows (collar, sleeve, front, body …). Give each BoM operation its section: a bundle prints one ticket per section.* |

### `views/mrp_routing_workcenter_views.xml`

| Record id | Inherits | Change |
|---|---|---|
| `mrp_routing_workcenter_tree_view_mes` | `mrp.mrp_routing_workcenter_tree_view` | after `//field[@name='workcenter_id']`, `<field name="mes_section_id" optional="show"/>`. The BoM's operation list (`mrp.mrp_routing_workcenter_bom_tree_view`) inherits this view, so it shows there too |
| `mrp_routing_workcenter_form_view_mes` | `mrp.mrp_routing_workcenter_form_view` | after `//field[@name='workcenter_id']`, `<field name="mes_section_id"/>` |

### `views/mes_terminal_views.xml`

| Record id | Type | Content |
|---|---|---|
| `mes_terminal_view_list` | list | `name`, `mode`, `line_id`, `has_token` (`widget="boolean"`, string *Token*), `token_set_at` (`optional="show"`), `company_id` (`groups="base.group_multi_company"`) |
| `mes_terminal_view_form` | form | **header:** button `action_new_token` *New Token* (`class="btn-primary"`, `invisible="not active"`, `confirm` *The device must be set up again with the new code, and the current token stops working at once. Continue?*); button `action_revoke_token` *Revoke Token* (`invisible="not has_token"`, `confirm` *The device stops syncing at once. Continue?*). **sheet:** `<div class="alert alert-warning" role="alert" invisible="not network_open">` *No allowed networks are set (Settings → Manufacturing → Shop Floor): terminals can sync from anywhere.*; `widget="web_ribbon"` *Archived* when `not active`; `<h1>` `name`. Group: `mode`, `line_id`, `company_id` (`groups="base.group_multi_company"`), `active` (invisible). Group *Token*: `has_token`, `token_set_at`, `token_set_by`. Then `<chatter/>` |
| `mes_terminal_view_search` | search | `name`, `line_id`; filters `no_token` (*Without Token*, `[("has_token", "=", False)]`), `archived` (*Archived*, `[("active", "=", False)]`); group by `mode`, `line_id` |
| `action_mes_terminal` | `ir.actions.act_window` | name *Terminals*; `res_model` `mes.terminal`; `view_mode` `list,form` |

### `wizards/mes_bundle_generate_views.xml`

`mes_bundle_generate_view_form`, a form:
- `company_id` invisible.
- **Group 1:** `production_id` (`force_save="1"`), `mo_qty`, `bundled_qty`, `product_uom_id` (`groups="uom.group_uom"`).
- **Group 2:** `mode` (`widget="radio"`); `bundle_size` (`invisible="mode != 'size'"`); `qty_list` (`invisible="mode != 'list'"`, `placeholder` *50 50 48 52*); `shade`; `line_id`.
- **Then:** `preview` (read-only); `difference` (read-only, `decoration-warning="difference != 0"`).
- **Footer:** *Generate and Print* (`action_generate_print`, `class="btn-primary"`), *Generate* (`action_generate`), *Cancel* (`special="cancel"`).

### `wizards/mes_bundle_cancel_views.xml`

`mes_bundle_cancel_view_form`: `bundle_ids` (`widget="many2many_tags"`, read-only, `force_save="1"`), `reason`. Footer: *Cancel Bundles* (`action_confirm`, `class="btn-primary"`), *Discard* (`special="cancel"`).
`action_mes_bundle_cancel`: `ir.actions.act_window` on `mes.bundle.cancel`, `target="new"`, `binding_model_id` `model_mes_bundle`, `binding_view_types` `list`, name *Cancel Bundles*. Context `{"default_bundle_ids": active_ids}`.

### `wizards/mes_terminal_token_views.xml`

`mes_terminal_token_view_form`:
- `terminal_id` (read-only);
- `qr_image` (`widget="image"`, `options="{'size': [360, 360]}"`, `nolabel`);
- a paragraph: *Scan this code on the terminal's setup screen. It is shown only once: close this window when the terminal is set up.*
- Footer: *Done* (`action_done`, `class="btn-primary"`).

### `views/mrp_production_views.xml`

| Record id | Inherits | Change |
|---|---|---|
| `mrp_production_form_view_mes` | `mrp.mrp_production_form_view` | **Header:** after the last button of `//header`, button `action_mes_generate_bundles` *Generate Bundles* (`type="object"`, `groups="mrp.group_mrp_user"`, `invisible="state not in ('confirmed', 'progress', 'to_close')"`). **Button box:** inside `//div[@name='button_box']`, a stat button `action_mes_view_bundles` (icon `fa-tags`, `groups="mrp.group_mrp_user,mes_capture.group_mes_supervisor"`, `invisible="not mes_bundle_ids"`) showing `mes_bundle_count` as *Bundles*, with `mes_bundle_ids` invisible inside it. The header button sits before `//header/field[@name='state']` |

### `views/res_config_settings_views.xml`

`res_config_settings_view_form_mes` inherits `mrp.res_config_settings_view_form`. Inside `//app[@name='mrp']`, at the end, a block *Shop Floor* (`name="mes_capture_setting_container"`) with these settings, the first four `company_dependent="1"`:
- *Bundles:* `mes_bundle_size`, `mes_coupon_symbology` (help *How coupons are printed on bundle tickets. The scanners must read it: 2D scanners read both.*).
- *Scanning:* `mes_repeat_window_s`, `mes_undo_window_s`.
- *Identity:* `mes_identity_timeout_min`, `mes_shared_identity_s`.
- *Terminals:* `mes_refresh_min`, `mes_queue_warn_min`, `mes_stale_min`, `mes_max_events`.
- *Allowed Networks:* `mes_allowed_networks`, with help *IP addresses or networks the terminals sync from, separated by commas (e.g. the factory's public IP). For the whole server. Empty: no restriction.*

### `views/mes_menus.xml`

| Record id | Parent | Action | Groups | Sequence |
|---|---|---|---|---|
| `menu_mes_root` *Shop Floor* | — | — | `mrp.group_mrp_user`, `group_mes_supervisor` | 146; `web_icon` `mrp,static/description/icon.png` |
| `menu_mes_bundle` *Bundles* | `menu_mes_root` | `action_mes_bundle` | — | 10 |
| `menu_mes_configuration` *Configuration* | `menu_mes_root` | — | `group_mes_supervisor` | 100 |
| `menu_mes_terminal` *Terminals* | `menu_mes_configuration` | `action_mes_terminal` | — | 10 |
| `menu_mes_section` *Sections* | `menu_mes_configuration` | `action_mes_section` | `mrp.group_mrp_manager` | 20 |

## Tests

All test classes are tagged `@tagged("post_install", "-at_install")`. The fixtures create a company, products and users, and `test_ticket` renders a report.

### `tests/common.py` — `MesCaptureCommon(TransactionCase)`

**Fixtures** (`setUpClass`):
- `company`: a new `res.company`, *MES Test Co*. `cls.env` becomes `cls.env(context=dict(cls.env.context, allowed_company_ids=[company.id, *cls.env.companies.ids]))`, and `warehouse` = the company's warehouse.
- `line_1`, `line_2`: `mrp.workcenter` of `company`.
- `sec_front` (*Front*) and `sec_body` (*Body*): `mes.section` records whose codes start with a random prefix (`uuid.uuid4().hex[:8]`), since codes are unique and the instance holds real sections.
- `size_attr`: a `product.attribute` *MES Size* (`create_variant="always"`) with values `size_s`, `size_m`.
- `style`: a storable `product.template` *MES Style*, with an attribute line for both sizes. `variant_s`, `variant_m` are its variants.
- `fabric`: a storable component product.
- `bom`: normal, for `style`, `product_qty` 1, `active=True` (outside test runs `mrp_bom_version` creates BoMs archived, `oca/manufacture/mrp_bom_version/models/mrp_bom.py:22-27`). It has one line of 1 × `fabric` and these operations on `line_1`:
  - `op_1` *Placket attach*, sequence 10;
  - `op_2` *Shoulder join*, sequence 20;
  - `op_m` *Size M reinforcement*, sequence 30, with `bom_product_template_attribute_value_ids` = the `size_m` value of `style`.

  `op_1` has section `sec_front`, `op_2` has `sec_body`, `op_m` has none.

  The BoM has no conversion minutes, so `mrp_bom_conversion_cost` leaves its MOs alone.
- `bom_no_ops`: a normal BoM, without a company, for a second product `plain`, with the same line and no operations.
- Users with `company` as their only company:
  - `planner` (`test.mes.planner`): `mrp.group_mrp_user`;
  - `supervisor` (`test.mes.supervisor`): `base.group_user` and `group_mes_supervisor`;
  - `manager` (`test.mes.manager`): `mrp.group_mrp_manager`.

**Helpers:**
- `_mo(product=variant_s, qty=230, confirm=True, bom=bom)`: an `mrp.production`, confirmed unless `confirm=False`.
- `_wizard(mo, **vals)`: creates `mes.bundle.generate` with `production_id` = `mo`, `line_id` = `line_1` and `vals`.
- `_generate(mo, **vals)`: `_wizard(mo, **vals)._mes_generate()`.
- `_as(user)` = `self.env(user=user, context=dict(self.env.context, allowed_company_ids=[company.id]))`.

### `tests/test_bundle.py` — `TestBundle(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_generate_by_size` | `_generate(_mo(qty=230), bundle_size=50, line_id=line_1, shade="A")`: quantities 50, 50, 50, 50, 30; numbers 1–5; names `<MO name>-01` … `-05`; all `open`, on `line_1`, shade *A*. The wizard's `difference` is 0 |
| `test_generate_by_size_default` | the wizard's `bundle_size` defaults to `company.mes_bundle_size` (set to 40 first): `_mo(qty=100)` gives 40, 40, 20 |
| `test_nothing_left_refused` | after a full `size` generation, another `size` generation raises `UserError`. A `list` generation of `"10"` works (positive control): number 6, and the wizard showed `difference` = 10 before it |
| `test_numbering_after_cancel` | with bundles 1–3, cancel bundle 3, then a `list` generation of `"20 20"`: numbers 4 and 5 |
| `test_list_invalid` | `qty_list` `"50 abc"`, `"0"` and `""` each raise `UserError` in `_mes_generate()`, and the wizard's `preview` shows the message without raising |
| `test_generate_states` | an unconfirmed MO (`confirm=False`), and a cancelled MO, each raise `UserError`; nothing is created |
| `test_generate_without_operations` | an MO for `plain` with `bom_no_ops` raises `UserError` |
| `test_default_line` | after a generation on `line_2`, a new wizard for the same MO has `line_id` = `line_2`. For a new MO it is empty |
| `test_qty_locked_after_print` | before printing, writing `qty` works (positive control). After `printed_at` is set, writing `qty` raises `UserError`, while writing `shade` and `line_id` works |
| `test_cancel` | `mes.bundle.cancel` with a reason cancels the bundle: `state` `cancelled`, `cancel_reason` set. Cancelling it again raises `UserError`. A wizard without a reason raises `IntegrityError` on flush (the required column is NOT NULL), in `mute_logger("odoo.sql_db")` and a savepoint |
| `test_unlink_printed_refused` | `unlink()` of a printed bundle raises `UserError`; an unprinted bundle is deleted (positive control) |
| `test_constraints` | a `qty` of 0, and a second bundle with the same `production_id` and `number`, each raise `IntegrityError` on flush (in `mute_logger("odoo.sql_db")` and a savepoint) |

### `tests/test_mo_hooks.py` — `TestMoHooks(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_mo_cancel_cancels_bundles` | `action_cancel()` on an MO with 2 open bundles and 1 cancelled bundle: the open ones become `cancelled` with reason *MO cancelled*; the cancelled one keeps its own reason |
| `test_mo_cancel_through_moves` | cancelling all raw moves of an MO with bundles (`move_raw_ids._action_cancel()`) cancels the MO and its bundles |
| `test_backorder_moves_bundles` | `_mo(qty=100)` with bundles 50, 50. `qty_producing` set to 50 through `Form`; `button_mark_done()`, then the backorder wizard's `action_backorder()`, as in `odoo/addons/mrp/tests/test_backorder.py:63-69`. Both bundles now belong to the backorder (step 1: no bundle stays). Their names are unchanged, though the original MO's name gained a suffix. A `list` generation of `"10"` on the backorder gets number 3 |
| `test_backorder_hook_respects_stay` | as above, with `_mes_stays_on_done_mo` patched (`patch.object`) to return True for bundle 1: bundle 1 stays on the original, bundle 2 moves |
| `test_split_wizard_moves_nothing` | `_split_productions({mo: [60, 40]})` called directly, without the context key, on an MO with bundles: no bundle changes MO |
| `test_split_refused` | `action_split()` on an MO with an open bundle raises `UserError`. With its bundles cancelled, `action_split()` returns an action (positive control) |
| `test_merge_refused` | `(mo_a \| mo_b).action_merge()`, two confirmed MOs of `variant_s` of which `mo_a` has a bundle, raises `UserError` |

### `tests/test_ticket.py` — `TestTicket(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_operations_follow_variant` | a bundle of `variant_s` has `_mes_operations()` = `op_1`, `op_2`; one of `variant_m` has `op_1`, `op_2`, `op_m`. After archiving `op_2`, the `variant_s` bundle has `op_1` only |
| `test_coupon_round_trip` | `_mes_coupon(op_1)` = `"M<bundle id>-<op_1 id>"`, and `_mes_parse_coupon` of it, also with surrounding spaces, returns `(bundle id, op_1 id)`. `_mes_parse_coupon` returns `None` for `"041123456789"`, `"M12-x"`, `"M12"`, `"m12-3"`, `""` and `None` |
| `test_tickets_by_section` | a `variant_s` bundle: `_mes_tickets()` gives 2 tickets, *Front* (1 / 2, line `(1, op_1)`) then *Body* (2 / 2, line `(2, op_2)`). A `variant_m` bundle gives 3: *Front*, *Body*, and a ticket titled *MES Style* with line `(3, op_m)` |
| `test_ticket_order_follows_first_operation` | with `op_1` moved to `sec_body` and `op_2` to `sec_front`: the first ticket is *Body*, numbered `(1, op_1)` |
| `test_render_ticket` | `_render_qweb_html` of `action_report_bundle_ticket` for one `variant_s` bundle: the HTML holds both operation names, both section names, "1 / 2" and "2 / 2", and the bundle name; it holds 2 `data:image/png;base64` images; `printed_at` is now set |
| `test_render_qr` | the same bundle rendered with the default and then with `company.mes_coupon_symbology = "QR"`: the QR rendering holds 2 images, none equal to a Code 128 one |
| `test_reprint_keeps_first_print` | after a first render, `printed_at` is set back one day; a second render leaves it unchanged |
| `test_cancelled_not_printed` | `action_print_ticket()` on a cancelled bundle raises `UserError` |
| `test_section_code_unique` | a second `mes.section` with `sec_front`'s code raises `IntegrityError` on flush |

### `tests/test_terminal.py` — `TestTerminal(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_new_token_and_lookup` | `token = terminal._mes_new_token()`: `token_index` = `token[:8]`; `token_hash` = SHA-256 hex of `token`; `token_set_by` = the current user. `_mes_terminal_for_token(token)` returns the terminal. A wrong token, the token minus its last character, `None` and `""` return empty |
| `test_new_token_replaces` | after a second `_mes_new_token()`, the first token returns empty and the second returns the terminal |
| `test_revoke` | after `action_revoke_token()`: `has_token` False; the token returns empty |
| `test_archived_refused` | after `active = False`, the token returns empty; after `active = True`, it returns the terminal again |
| `test_action_new_token` | `action_new_token()` returns an action on `mes.terminal.token` whose record has a `qr_image`. After its `action_done()`, `qr_image` is empty. The terminal's chatter has a message for the issue |
| `test_address_allowed` | `mes_capture.allowed_networks` set through `ir.config_parameter`:<br>• `""`: any address allowed, `network_open` True;<br>• `"203.0.113.5, 10.0.0.0/8"`: allowed `203.0.113.5`, `10.1.2.3`, `::ffff:10.1.2.3`; refused `198.51.100.1` and `"not-an-ip"`;<br>• `"garbage"`: everything refused |
| `test_settings_validation` | `res.config.settings` created with `mes_allowed_networks` `"203.0.113.5, 10.0.0.0/8"` saves (positive control); with `"10.0.0.0/8, abc"` it raises `ValidationError`. A company `mes_bundle_size` of 0 raises `ValidationError` |

### `tests/test_access.py` — `TestAccess(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_manager_is_supervisor` | `manager.has_group("mes_capture.group_mes_supervisor")` is True; `planner.has_group(...)` is False |
| `test_planner` | as `planner`: generating bundles works (positive control); creating a `mes.terminal` raises `AccessError`; `unlink()` of an unprinted bundle raises `AccessError`; reading `sec_front` works and creating a `mes.section` raises `AccessError` |
| `test_supervisor_reads_mo` | as `supervisor`: reading a bundle's `production_id.display_name`, `production_state`, `product_id.display_name` and `line_id.display_name` works; writing `line_id` on the bundle works (positive control); writing `origin` on the MO raises `AccessError`; reading a `stock.move` of the MO raises `AccessError` |
| `test_supervisor_terminals` | as `supervisor`, a user without an email address: creating a terminal and calling `_mes_new_token()` work (positive control). Reading `token_hash` raises `AccessError`; `has_token` reads True. `action_revoke_token()` works and `has_token` reads False |
| `test_company_rule` | a bundle (on an MO for `plain` with `bom_no_ops` in a second new company, with its own work centre, created with that company's `resource_calendar_id`) and a terminal of that company are not found by `search` as `supervisor` |

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Shop-floor capture for industrial engineering. Bundles are records under the manufacturing order, generated when the cut panels are bundled, each with a quantity, shade and line. Each BoM operation may name a section (collar, sleeve, front, body …). Each bundle prints one ticket per section, with one coupon per operation in Code 128 or QR, which workers scan at terminals. Terminals are registered company devices, each with its own token, which only the MES sync endpoint accepts, from the allowed networks. A *Shop Floor: Supervisor* group works the review list and terminals without manufacturing editing rights. Scans, credits and the review list come with step 2 |
| `readme/USAGE.md` | Maintain sections under *Shop Floor → Configuration → Sections* and give each BoM operation its section. On a confirmed MO, *Generate Bundles* by bundle size (the last bundle takes the remainder) or by a quantity per bundle, then print the tickets. A ticket's quantity is fixed once printed: cancel the bundle with a reason and generate a new one. Cancelling the MO cancels its bundles; marking it done with a backorder moves its open bundles to the backorder; MOs with bundles cannot be split or merged. Terminals are registered under *Shop Floor → Configuration → Terminals*. *New Token* shows a setup code once, which the device scans; *Revoke Token* stops a lost device at once. Set the factory's public IP under *Settings → Manufacturing → Shop Floor → Allowed Networks* |
