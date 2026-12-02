# BRAKE light (LIGHT)
A BRAKE warning light on the speedometer, left of the gearbox icon. It is lit while the parking brake is on, and also
while anything else (the game, an AI helper, another mod) holds the vehicle with the handbrake; the server works out
the second part and sends it to the clients (see MP-020).

## When it is lit
- **LIGHT-001** The light is on while the parking brake is on or while the handbrake is held (LIGHT-003), and off
  otherwise (`getIsParkingBrakeLightOn`).
- **LIGHT-002** Every call of the game's wheel physics (`WheelsUtil.updateWheelsPhysics`) for a vehicle with the
  parking brake that asks for the handbrake with no throttle (less than 0.001 forward or back) records the game
  time. A call with throttle or without the handbrake records nothing, a vehicle without the parking brake is
  ignored, and the game's own wheel physics still runs with the same arguments.
- **LIGHT-003** On the server, at every update the handbrake counts as held while the last record is less than
  250 ms old; a vehicle that never had a record is not held. When this changes, the new state is stored and the
  vehicle is marked for sending (its own dirty flag); while it doesn't change, nothing is marked.
- **LIGHT-004** A client never works out the handbrake state itself; it only takes what the server sends (MP-020).
- **LIGHT-005** A vehicle loads with the handbrake not held, and the handbrake state is never saved.

## Drawing
- **LIGHT-010** The speedometer draws the light on top of the game's speedometer, only for a vehicle that is safe
  to draw and has the parking brake; without a vehicle, when it is not safe to draw, or for a vehicle without the
  parking brake, the game's speedometer is drawn unchanged and nothing else.
- **LIGHT-011** The light is two pictures drawn on top of each other at the same place, first the symbol
  (`textures/parkingBrake_symbol.dds`), then the word (`textures/parkingBrake_text.dds`), both from the mod's
  folder and both 36 x 40 px (scaled with the HUD). The textures have the same 9:10 shape.
- **LIGHT-012** While the light is on both pictures are drawn untinted (1, 1, 1, 1). While it is off the symbol is
  dark (0.25, 0.25, 0.25, 1) and the word stays half lit (0.5, 0.5, 0.5, 1).
- **LIGHT-013** The symbol's center, 18 px from the left and 25 px from the bottom of the pictures, sits level with
  the gearbox icon's center and one 34 px section to the left of it.
- **LIGHT-014** The speedometer background is one 34 px section wider while the game draws it, and the game's own
  width value is back to what it was afterwards.
- **LIGHT-015** The pictures are made once and resized whenever the HUD stores its sizes (resolution or UI scale
  change); when the HUD stored its sizes before the mod loaded, the first draw makes them.
- **LIGHT-016** When the speedometer is deleted, both pictures are deleted before the game's own delete runs; a
  speedometer that never made them deletes nothing extra.
- **LIGHT-017** The light looks like a real truck's parking brake warning light: a red glow when lit, its circle as
  big as the gearbox icon's circle, the word BRAKE below the row of icons, nothing overlapping. [manual]
