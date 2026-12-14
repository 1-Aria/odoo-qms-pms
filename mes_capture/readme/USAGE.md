- Maintain sections under *Shop Floor → Configuration → Sections* and give each BoM operation its section.
- On a confirmed MO, *Generate Bundles* by bundle size (the last bundle takes the remainder) or by a
  quantity per bundle, then print the tickets.
- A ticket's quantity is fixed once printed: cancel the bundle with a reason and generate a new one.
- Cancelling the MO cancels its bundles; marking it done with a backorder moves its open bundles to the
  backorder; MOs with bundles cannot be split or merged.
- Register terminals under *Shop Floor → Configuration → Terminals*. *New Token* shows a setup code once,
  which the device scans; *Revoke Token* stops a lost device at once.
- Set the factory's public IP under *Settings → Manufacturing → Shop Floor → Allowed Networks*.
- Supervisors work *Shop Floor → Review List*: credit an operation by hand, give a credit to the worker of a
  conflicting scan, or dismiss an item with a note. Under *Credits* they move or remove a credit. Every
  action needs a reason and leaves a note on the bundle.
- *Shop Floor → Scans* keeps every event a terminal sent and what Odoo did with it.
