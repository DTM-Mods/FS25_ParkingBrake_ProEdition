# Parking brake (BRAKE)
The parking brake itself: a key in every drivable vehicle turns it on and off, and while it is on the vehicle gets no
throttle and the game's handbrake, cruise control is switched off and a warning blinks when the driver tries to drive.
AI helpers are not held back by it. How it is synced and saved is in MP and SAVE; the light on the speedometer is in
LIGHT.

## State
- **BRAKE-001** A vehicle starts with the parking brake off, unless its savegame says otherwise (see SAVE-010).
- **BRAKE-002** `setParkingBrake(true)` turns the parking brake on and `setParkingBrake(false)` turns it off;
  `getIsParkingBrakeOn()` returns the current state.
- **BRAKE-003** Setting the parking brake to the state it already has does nothing: no event is sent and the help
  text is not touched.

## The key
- **BRAKE-010** On a client, while the vehicle is active for input (selection ignored) and the player is in it, the
  vehicle registers one action for `PARKING_BRAKE_TOGGLE` that fires once on key down (not on release, not while
  held), starts active and shows in the F1 help with high priority (`GS_PRIO_HIGH`). A vehicle without
  `getIsEntered` counts as entered.
- **BRAKE-011** Each time the actions are registered the old ones are cleared first; when the vehicle is not active
  for input or the player is not in it, no action is added. On a dedicated server (no client) nothing is registered
  or cleared.
- **BRAKE-012** Pressing the key turns the parking brake on when it is off and off when it is on.
- **BRAKE-013** The help text of the action is "Apply parking brake" while the parking brake is off and "Release
  parking brake" while it is on. It is set when the action is registered and again on every change of the state,
  also a change that comes from another player; a vehicle that never registered the action changes no help text.
- **BRAKE-014** When the actions are cleared (BRAKE-011) and none is added again, the vehicle forgets the old
  action: a later change of the state, also one from another player, sets no help text until the action is
  registered again.
- **BRAKE-015** When the game gives no id for the action (it could not be added), neither the F1 help priority nor a
  help text is set, now or on a later change of the state, and no error is raised.

## Holding the vehicle
- **BRAKE-020** While the parking brake is on and no AI helper drives the vehicle, the game's vehicle physics gets
  no throttle (0) and the handbrake, whatever the driver presses; steering and the time step are passed on unchanged,
  and the game's result is returned.
- **BRAKE-021** While the parking brake is on and no AI helper drives the vehicle, cruise control that is not off
  is switched off at every physics update; cruise control that is already off is left alone.
- **BRAKE-022** While the parking brake is off, or while an AI helper drives the vehicle, the physics gets the
  driver's (or the helper's) throttle, steering and handbrake unchanged and cruise control is left alone.
- **BRAKE-023** With the parking brake on, the vehicle stands still with full brakes, also on a slope, and drives
  off again once it is released. [manual]

## The warning
- **BRAKE-030** While the parking brake is on, a client whose vehicle is active for input (selection ignored) and
  not driven by an AI helper shows the blinking warning "Parking brake is on" for 500 ms on every update in which
  the driver's throttle is more than 0.05 forward or back.
- **BRAKE-031** No warning with a throttle of 0.05 or less, with the parking brake off, in a vehicle that is not
  active for input, while an AI helper drives, or on a dedicated server.
