Shop-floor capture for industrial engineering.

- **Bundles** are records under the manufacturing order, generated when the cut panels are bundled, each
  with a quantity, shade and line.
- **Sections:** each BoM operation may name a section (collar, sleeve, front, body …). Each bundle prints
  one ticket per section, with one coupon per operation in Code 128 or QR, which workers scan at terminals.
- **Terminals** are registered company devices, each with its own token, which only the MES sync endpoint
  accepts, from the allowed networks.
- **The *Shop Floor: Supervisor* group** works the review list and the terminals without manufacturing
  editing rights.

Scans, credits and the review list come with step 2.
