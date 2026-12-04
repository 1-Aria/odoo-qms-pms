# document_page_report_plain

Knowledge pages (OCA `document_page`) print without the company letterhead. OCA's *Document Page* report wraps each
page in `web.external_layout` (`document_page/views/report_document_page.xml:4`), so the company's header and footer
repeat on every printed page of a procedure or guide. This module prints the same content in `web.basic_layout`, with
a plain footer holding the page title and the page number, on an A4 format with small margins, in a font that has
every Vietnamese letter. Generic, in OCA's
`<base_module>_<feature>` form. First use: the staff procedure guides copied into Knowledge
(`docs/Procedures/`).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | The report's layout replaced by the basic layout with a title and page-number footer; its own A4 paper format; DejaVu Sans for Vietnamese | done | 2026-12-04: `-i` on the test database, installed (Peter); Vietnamese printed in mixed fonts → D7 added. `-u --test-enable`: `exit=1`, `test_render_without_letterhead` errored at install (asset bundle, see Tests) → tests made `post_install`. Rerun: 2 post-tests passed (Peter). Print check with DejaVu Sans not yet reported |

## Divergences from the design

None. No design document: the module is too small to need one.

## Decisions

| # | Decision |
|---|---|
| D1 | **The existing report is changed, not a second one added.** Staff get one *Document Page* print, never a choice between two; every knowledge page prints without the letterhead |
| D2 | **Inheritance, not replacement.** The OCA template keeps its own content (`<h1>` title, `<div t-out="doc.content"/>`); the module changes only the `t-call` of its outer `<t>` and adds a footer before `div.page`, so later OCA changes to the page body still apply |
| D3 | **`web.basic_layout`** (`web/views/report_templates.xml:861-868`): the `article` wrapper without header or footer, the layout core uses for documents that carry no company identity |
| D4 | **The footer is a `div.footer` in the body.** Odoo moves every `div` with class `footer` out of the body into wkhtmltopdf's footer and fills `span.page` / `span.topage` there (`odoo/addons/base/models/ir_actions_report.py:404-408`), as `web.internal_layout` does for its page numbers (`web/views/report_templates.xml:849-851`). It holds the page title on the left and *page / total* on the right |
| D5 | **Its own paper format.** Without one, the report takes the company's (*A4*: top margin 52 mm, header spacing 52 mm, `base/data/report_paperformat_data.xml:4-18`), which leaves the space of the removed letterhead empty at the top of every page. The module's format is A4 portrait with 15 mm top and bottom margins, `css_margins` like core's *A4* for the side margins |
| D6 | **The paper format is set on OCA's report record** from the module's data (`document_page.report_document_page`, field `paperformat_id`). OCA's file does not set the field, so an upgrade of `document_page` keeps it |
| D7 | **Font: DejaVu Sans.** The report font is Lato (`web/static/src/webclient/actions/reports/report.scss:1`), and Odoo's Lato has no đ, ă, ơ, ư nor any letter of U+1EA0–U+1EF9 (checked with `fc-query` on `web/static/fonts/lato/Lato-Reg-webfont.ttf`), so Vietnamese words mixed Lato with a fallback font. DejaVu Sans is installed in the image with regular and bold faces and covers them; Roboto also covers them but the report assets register it in regular weight only (`web/static/fonts/fonts.scss:91`), so bold would be synthesised. Same choice as `l10n_vn_voucher` D3 (DejaVu Serif). Scoped by a class on the page and the footer, so no other report changes |

## Folder structure

```
document_page_report_plain/
├── __init__.py, __manifest__.py
├── data/
│   └── report_paperformat.xml
├── views/
│   └── report_document_page.xml
├── static/src/scss/
│   └── document_page_report_plain.scss
├── tests/
│   ├── __init__.py
│   └── test_report_plain.py
└── readme/ DESCRIPTION.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `Document Page Report Plain` |
| `summary` | `Print knowledge pages without the company letterhead` |
| `version` | `18.0.1.0.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Knowledge Management` |
| `depends` | `document_page` |
| `data` | `data/report_paperformat.xml`, `views/report_document_page.xml` |
| `assets` | `web.report_assets_common`: `document_page_report_plain/static/src/scss/document_page_report_plain.scss` |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | License line only: the module has no Python models |
| `tests/__init__.py` | `from . import test_report_plain` |

## Access

No access rules: the module adds no model.

## Data — `data/report_paperformat.xml`

| Record | Model | Values |
|---|---|---|
| `paperformat_document_page_plain` | `report.paperformat` | `name` *A4 without letterhead*, `format` A4, `orientation` Portrait, `page_height` 0, `page_width` 0, `margin_top` 15, `margin_bottom` 15, `margin_left` 0, `margin_right` 0, `header_line` False, `header_spacing` 5, `dpi` 90, `css_margins` True (D5) |
| `document_page.report_document_page` | `ir.actions.report` | `paperformat_id` = `paperformat_document_page_plain` (D6) |

## Views — `views/report_document_page.xml`

One template, `report_documentpage_doc`, inheriting `document_page.report_documentpage_doc`.

| Position | Content |
|---|---|
| `//t[@t-call='web.external_layout']` attributes | `t-call` = `web.basic_layout` (D3) |
| `//div[hasclass('page')]` attributes | `class` add `o_document_page_plain` (D7) |
| `//div[hasclass('page')]` before | `div.footer o_document_page_plain` with one Bootstrap row in small muted text: `doc.name` (`col-9`) and `<span class="page"/> / <span class="topage"/>` (`col-3 text-end`) (D4) |

## Styles — `static/src/scss/document_page_report_plain.scss`

| Selector | Rules |
|---|---|
| `.o_document_page_plain` | `font-family: "DejaVu Sans", sans-serif;` (D7) |

## Tests — `tests/test_report_plain.py`

`TransactionCase`, `@tagged("post_install", "-at_install")`: rendering loads `web.report_assets_common`, which includes
`web._assets_primary_variables`, where `website` adds its snippet variables (`website/__manifest__.py:238`). At install
time `website` is not loaded yet and the bundle refuses its files (*Unallowed to fetch files from addon website*), so an
`at_install` render fails. `setUpClass`: one `document.page`, `type`
*content*, `name` *Plain print test page*, `content` `<p>Body of the plain print test</p>`.

| Test | Asserts |
|---|---|
| `test_paperformat` | The report `document_page.report_document_page` has `paperformat_id` = the module's format, top margin 15 |
| `test_render_without_letterhead` | `_render_qweb_html` of the report for the page: the HTML holds the title, the body text, `class="footer` `topage` (the module's footer, positive control) and `o_document_page_plain` (D7), and no `o_company_` (the company layout's marker, `web/views/report_templates.xml:306`) |
