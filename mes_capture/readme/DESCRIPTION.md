Shop-floor capture for industrial engineering.

- **Bundles** are records under the manufacturing order, generated when the cut panels are bundled, each
  with a quantity, shade and line.
- **Sections:** each BoM operation may name a section (collar, sleeve, front, body …). Each bundle prints
  one ticket per section, with one coupon per operation in Code 128 or QR, which workers scan at terminals.
- **Terminals** are registered company devices, each with its own token, which only the MES sync endpoint
  accepts, from the allowed networks.
- **The *Shop Floor: Supervisor* group** works the review list and the terminals without manufacturing
  editing rights.

- **Scans and credits:** terminals sync scan events to `/mes/api/sync`. Odoo turns them into credits,
  one per bundle operation, the earlier scan keeping the credit, whatever order the scans arrive in.
- **The review list** holds doubtful scans and operations left unscanned. It never blocks anything.
