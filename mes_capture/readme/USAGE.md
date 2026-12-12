- Maintain sections under *Shop Floor → Configuration → Sections* and give each BoM operation its section.
- On a confirmed MO, *Generate Bundles* by bundle size (the last bundle takes the remainder) or by a
  quantity per bundle, then print the tickets.
- A ticket's quantity is fixed once printed: cancel the bundle with a reason and generate a new one.
- Cancelling the MO cancels its bundles; marking it done with a backorder moves its open bundles to the
  backorder; MOs with bundles cannot be split or merged.
- Register terminals under *Shop Floor → Configuration → Terminals*. *New Token* shows a setup code once,
  which the device scans; *Revoke Token* stops a lost device at once.
- Set the factory's public IP under *Settings → Manufacturing → Shop Floor → Allowed Networks*.
