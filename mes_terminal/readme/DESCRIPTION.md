The shop-floor scanning app of MES Capture, at `/mes/`.

- Workers scan their badge, then the coupons of the bundles they sew.
- Scans are kept on the device and sent to Odoo when it can, so the app works offline. Odoo judges them.
- Workers repairing defective pieces press *Repair* first, then scan the coupon of the operation to redo.
- The screen confirms each scan at once, with a sound and a colour.
- A setup code from the terminal register links a device to its terminal.
