# Mod package (PKG)
What the mod ships and how it hooks into the game: modDesc.xml, the shipped files, the key binding and the texts,
and how the parking brake gets into every drivable vehicle type.

## modDesc
- **PKG-001** modDesc.xml (descVersion 116) has the English title "Parking Brake Pro Edition", the author "DTM Mods,
  PropaineX", the icon `icon_ParkingBrake.dds` and supports multiplayer.
- **PKG-002** modDesc loads `scripts/ParkingBrakeRegister.lua` and then `scripts/ParkingBrakeHud.lua`;
  `scripts/ParkingBrake.lua` is loaded by the game as the specialization's script, not by modDesc.
- **PKG-003** Every file the mod loads ships with it: the three scripts, the two BRAKE light textures and the icon.
- **PKG-004** The English description ends with the changelog of the current `<version>` (`Changelog <version>:`),
  the same lines as the top entry of PATCH_NOTES.md, which is that version; the German and French descriptions end
  with the same heading and as many lines.
- **PKG-005** The icon `icon_ParkingBrake.dds` is a 512 x 512 px DDS in DXT1; the two BRAKE light textures are
  144 x 160 px DDS in DXT5 (with alpha).
- **PKG-006** The ModHub upload notes (`modhub/README.md`) give the current `<version>` of modDesc.xml.

## Key and texts
- **PKG-010** The action `PARKING_BRAKE_TOGGLE` is a vehicle action, bound to backslash (`KEY_backslash`) on keyboard
  and mouse by default, with no controller binding (players can set one under Settings > Controls).
- **PKG-011** The README and the English and German descriptions name backslash (`\`) as the key, matching the
  binding.
- **PKG-012** The English texts: the key in the controls menu "Parking brake on/off", the help texts "Apply parking
  brake" and "Release parking brake", the warning "Parking brake is on". Every text key the scripts use is defined.
- **PKG-013** The same four texts in German ("Feststellbremse an/aus", "Feststellbremse anziehen", "Feststellbremse
  lösen", "Feststellbremse ist angezogen") and French ("Frein de stationnement serrer/desserrer", "Serrer le frein de
  stationnement", "Desserrer le frein de stationnement", "Le frein de stationnement est serré"), and the title in
  German ("Feststellbremse Pro Edition", the same as the German title in the ModHub notes). modDesc has no French title (GIANTS TestRunner wants
  every word of a title capitalized); the French title is only entered in the ModHub form.
  The French description is the one on the ModHub page, followed by its changelog (PKG-004).

## Vehicle types
- **PKG-020** Loading the mod adds the specialization `parkingBrake` (class `ParkingBrake`, file
  `scripts/ParkingBrake.lua` in the mod's folder) to the game, unless one of that name is already there.
- **PKG-021** When the game checks its vehicle types, every type with `Drivable` gets the parking brake
  (`<mod name>.parkingBrake`) once; a type that already has it doesn't get it again. The log then says
  `[ParkingBrake] Added parking brake to <n> vehicle types`, and the game's own check still runs afterwards.
- **PKG-022** Horses (types with `Rideable`) and types without `Drivable` don't get the parking brake; when the game
  has no `Rideable` at all, every drivable type gets it. Other type managers (not `vehicle`, e.g. placeables) are
  left alone and log nothing.
- **PKG-023** The parking brake needs `Drivable`: the specialization's prerequisites are met only with it.
- **PKG-024** The specialization adds the functions `setParkingBrake`, `getIsParkingBrakeOn` and
  `getIsParkingBrakeLightOn` to the vehicle, takes over `updateVehiclePhysics` and listens to `onLoad`,
  `onReadStream`, `onWriteStream`, `onReadUpdateStream`, `onWriteUpdateStream`, `onUpdate` and
  `onRegisterActionEvents`.
