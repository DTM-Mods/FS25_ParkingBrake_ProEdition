# Savegame (SAVE)
The parking brake is saved with each vehicle in the savegame's `vehicles.xml`, under the specialization's own key
(`FS25_ParkingBrake_ProEdition.parkingBrake`, the mod's name and `parkingBrake`), and read back when the vehicle
loads.

## Saving
- **SAVE-001** The savegame schema knows the key `vehicles.vehicle(?).<mod name>.parkingBrake#isOn`, a bool that
  defaults to false.
- **SAVE-002** Saving a vehicle writes its parking brake state as `#isOn` (true or false) under the key the game
  gives the specialization.

## Loading
- **SAVE-010** A vehicle loaded from a savegame gets the saved `<vehicle key>.<mod name>.parkingBrake#isOn`; without
  that value (a save from before the mod) the parking brake is off.
- **SAVE-011** A vehicle that is new (no savegame) or reset (the game's "reset vehicles" when loading) starts with
  the parking brake off, whatever was saved.
- **SAVE-012** A vehicle saved with the parking brake on and loaded again has it on; saved off, it loads off.
