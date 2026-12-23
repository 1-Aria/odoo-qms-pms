**Device setup,** once per terminal:
- A company-owned PC or tablet with a USB (HID) scanner that reads 1D and 2D codes and ends each read
  with Enter.
- A US keyboard layout, and no input method active: Vietnamese input methods change typed codes.
- Chromium in kiosk mode on `https://<server>/mes/`, with sounds allowed:
  `chromium --kiosk --autoplay-policy=no-user-gesture-required https://<server>/mes/`.

**Linking it:** in *Shop Floor → Configuration → Terminals*, press *New Token* and scan the setup code
with the device's scanner.

**Undo:** print the *Command Card* (Print menu of any terminal) and keep one at each station; scanning
`MES-UNDO` undoes the last scan within 60 seconds, like the on-screen button.

**Repair:** press *Repair* on the screen, or scan `MES-REPAIR` on the command card, then scan the coupon
of the operation to redo. Only the next coupon is a repair. To finish it, scan the same coupon again
without *Repair*.

**When the screen says the terminal is not authorised:** issue a new token and scan its setup code.
