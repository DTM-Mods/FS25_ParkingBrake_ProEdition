# Specs

What Parking Brake Pro Edition must do, as numbered requirements. The offline tests in `tests/` name the IDs they
check (`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**BRAKE-012**~~ Retired in 1.1.0.0, replaced by BRAKE-031.`); its number is never used
again.

| File | Area | IDs |
|------|------|-----|
| [brake.md](brake.md) | The parking brake: the key, holding the vehicle, cruise control, AI helpers, the warning | `BRAKE-` |
| [light.md](light.md) | The BRAKE light on the speedometer: when it is lit, how it is drawn | `LIGHT-` |
| [multiplayer.md](multiplayer.md) | Server and client sync of the parking brake and the handbrake state | `MP-` |
| [savegame.md](savegame.md) | What is saved with the vehicle and read back | `SAVE-` |
| [package.md](package.md) | modDesc, shipped files, the key binding, texts, adding the parking brake to vehicle types | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, gray; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
