"""The parking brake (docs/specs/brake.md, BRAKE): state, the key, holding the vehicle, cruise control, the warning."""
from harness import check, new_game, test

APPLY = "Apply parking brake"
RELEASE = "Release parking brake"


@test
def starts_off_and_switches():
    g = new_game()
    g.run("v = newVehicle()")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "BRAKE-001 a vehicle starts with the parking brake off")
    g.run("v:setParkingBrake(true)")
    check(g.ev("v:getIsParkingBrakeOn()") is True, "BRAKE-002 setParkingBrake(true) turns it on")
    g.run("v:setParkingBrake(false)")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "BRAKE-002 setParkingBrake(false) turns it off")


@test
def same_state_does_nothing():
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true)")
    texts = g.ev("#TEXTS")
    g.run("v:setParkingBrake(false)")
    check(g.ev("#BROADCASTS") == 0 and g.ev("#TEXTS") == texts,
          "BRAKE-003 turning off a parking brake that is off sends no event and sets no help text")
    g.run("v:setParkingBrake(true)")
    check(g.ev("#BROADCASTS") == 1 and g.ev("#TEXTS") == texts + 1, "BRAKE-003 a real change sends and sets the text")
    g.run("v:setParkingBrake(true)")
    check(g.ev("#BROADCASTS") == 1 and g.ev("#TEXTS") == texts + 1,
          "BRAKE-003 turning on a parking brake that is on sends no event and sets no help text")
    g.run("g_server = nil; v:setParkingBrake(true)")
    check(g.ev("#SERVER_CONNECTION.sent") == 0, "BRAKE-003 a client sends nothing for the same state either")


@test
def key_registers_one_action():
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', false, true)")
    check(g.ev("#v.actionEventsAdded") == 1, "BRAKE-010 one action while active for input (selection ignored)")
    g.run("ae = v.actionEventsAdded[1]")
    check(g.ev("ae.actionName") == "PARKING_BRAKE_TOGGLE", "BRAKE-010 the action is PARKING_BRAKE_TOGGLE")
    check(g.ev("ae.target == v and ae.callback == ParkingBrake.actionEventToggle"),
          "BRAKE-010 the action calls the toggle for this vehicle")
    check(g.ev("ae.triggerUp") is False and g.ev("ae.triggerDown") is True and g.ev("ae.triggerAlways") is False,
          "BRAKE-010 the action fires once on key down, not on release, not while held")
    check(g.ev("ae.startActive") is True and g.ev("ae.callbackState") is None, "BRAKE-010 the action starts active")
    check(g.ev("#PRIORITIES") == 1 and g.ev("PRIORITIES[1].id == ae.id and PRIORITIES[1].priority == GS_PRIO_HIGH"),
          "BRAKE-010 the action shows in the F1 help with high priority")
    check(g.ev("next(spec(v).actionEvents) ~= nil"), "BRAKE-010 the action is kept in the vehicle's own table")

    g.run("w = newVehicle({noGetIsEntered = true}); fire(w, 'onRegisterActionEvents', true, true)")
    check(g.ev("#w.actionEventsAdded") == 1, "BRAKE-010 a vehicle without getIsEntered counts as entered")


@test
def key_actions_are_cleared_and_only_added_when_entered():
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true); fire(v, 'onRegisterActionEvents', true, true)")
    check(g.ev("v.actionEventsCleared") == 2, "BRAKE-011 the old actions are cleared at every registration")
    count = g.ev("(function() local n = 0; for _ in pairs(spec(v).actionEvents) do n = n + 1 end; return n end)()")
    check(count == 1, "BRAKE-011 after registering twice the vehicle holds one action")

    g.run("v = newVehicle(); v.entered = false; fire(v, 'onRegisterActionEvents', true, true)")
    check(g.ev("#v.actionEventsAdded") == 0 and g.ev("v.actionEventsCleared") == 1,
          "BRAKE-011 a vehicle the player is not in gets no action (the old ones are cleared)")
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, false)")
    check(g.ev("#v.actionEventsAdded") == 0, "BRAKE-011 a vehicle not active for input gets no action")
    g.run("v = newVehicle({isClient = false}); fire(v, 'onRegisterActionEvents', true, true)")
    check(g.ev("#v.actionEventsAdded") == 0 and g.ev("v.actionEventsCleared") == 0,
          "BRAKE-011 a dedicated server registers and clears nothing")


@test
def key_toggles():
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true); ae = v.actionEventsAdded[1]")
    g.run("ae.callback(ae.target, 'PARKING_BRAKE_TOGGLE', 1, nil, false)")
    check(g.ev("v:getIsParkingBrakeOn()") is True, "BRAKE-012 pressing the key turns the parking brake on")
    g.run("ae.callback(ae.target, 'PARKING_BRAKE_TOGGLE', 1, nil, false)")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "BRAKE-012 pressing it again turns it off")


@test
def help_text_follows_the_state():
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true); ae = v.actionEventsAdded[1]")
    check(g.ev("TEXTS[#TEXTS].id == ae.id") and g.ev("TEXTS[#TEXTS].text") == APPLY,
          "BRAKE-013 registered while off, the help text is 'Apply parking brake'")
    g.run("v:setParkingBrake(true)")
    check(g.ev("TEXTS[#TEXTS].id == ae.id") and g.ev("TEXTS[#TEXTS].text") == RELEASE,
          "BRAKE-013 while on, the help text is 'Release parking brake'")
    g.run("v:setParkingBrake(false)")
    check(g.ev("TEXTS[#TEXTS].text") == APPLY, "BRAKE-013 off again, 'Apply parking brake'")
    g.run("ParkingBrakeEvent.new(v, true):run(SERVER_CONNECTION)")
    check(g.ev("TEXTS[#TEXTS].text") == RELEASE, "BRAKE-013 a change from another player updates the help text")
    g.run("v2 = newVehicle(); v2:setParkingBrake(true); fire(v2, 'onRegisterActionEvents', true, true)")
    check(g.ev("TEXTS[#TEXTS].text") == RELEASE, "BRAKE-013 registered while on, the help text is 'Release parking brake'")
    texts = g.ev("#TEXTS")
    g.run("w = newVehicle(); w:setParkingBrake(true); w:setParkingBrake(false)")
    check(g.ev("#TEXTS") == texts, "BRAKE-013 a vehicle that never registered the action sets no help text")


@test
def cleared_action_is_forgotten():
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true)")
    texts = g.ev("#TEXTS")
    g.run("v.entered = false; fire(v, 'onRegisterActionEvents', true, true)")
    check(g.ev("spec(v).actionEventId") is None, "BRAKE-014 clearing the actions forgets the old action id")
    g.run("v:setParkingBrake(true)")
    check(g.ev("#TEXTS") == texts, "BRAKE-014 a change after the actions were cleared sets no help text")
    g.run("ParkingBrakeEvent.new(v, false):run(SERVER_CONNECTION)")
    check(g.ev("#TEXTS") == texts, "BRAKE-014 nor does a change from another player")
    g.run("v.entered = true; fire(v, 'onRegisterActionEvents', true, true); ae = v.actionEventsAdded[#v.actionEventsAdded]")
    g.run("v:setParkingBrake(true)")
    check(g.ev("TEXTS[#TEXTS].id == ae.id") and g.ev("TEXTS[#TEXTS].text") == RELEASE,
          "BRAKE-014 once registered again, the help text follows the state")
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true); fire(v, 'onRegisterActionEvents', true, false)")
    check(g.ev("spec(v).actionEventId") is None, "BRAKE-014 also when the vehicle is no longer active for input")


@test
def no_action_id_sets_nothing():
    g = new_game()
    g.run("v = newVehicle(); v.noActionEventId = true")
    ok = g.ev("pcall(function() fire(v, 'onRegisterActionEvents', true, true) end)")
    check(ok is True and g.ev("#v.actionEventsAdded") == 1, "BRAKE-015 the action was tried and raised no error")
    check(g.ev("#PRIORITIES") == 0, "BRAKE-015 no F1 help priority without an action id")
    check(g.ev("#TEXTS") == 0, "BRAKE-015 no help text without an action id")
    g.run("v:setParkingBrake(true)")
    check(g.ev("#TEXTS") == 0, "BRAKE-015 a later change of the state sets no help text either")


@test
def holds_the_vehicle():
    g = new_game()
    g.run("v = newVehicle(); v:setParkingBrake(true)")
    result = g.ev("v:updateVehiclePhysics(0.8, 0.3, false, 16)")
    check(g.ev("#v.physicsCalls") == 1, "BRAKE-020 the game's physics runs once")
    call = g.ev("v.physicsCalls[1]")
    check(call.axisForward == 0 and call.doHandbrake is True,
          "BRAKE-020 with the parking brake on the physics gets no throttle and the handbrake")
    check(call.axisSide == 0.3 and call.dt == 16, "BRAKE-020 steering and the time step pass unchanged")
    check(result == "physics result", "BRAKE-020 the game's result is returned")
    g.run("v:updateVehiclePhysics(-1, -0.5, false, 20)")
    call = g.ev("v.physicsCalls[2]")
    check(call.axisForward == 0 and call.doHandbrake is True and call.axisSide == -0.5 and call.dt == 20,
          "BRAKE-020 reverse throttle is held too")


@test
def switches_cruise_control_off():
    g = new_game()
    g.run("v = newVehicle(); v:setParkingBrake(true); v.cruiseState = Drivable.CRUISECONTROL_STATE_ACTIVE")
    g.run("v:updateVehiclePhysics(0, 0, false, 16)")
    check(g.ev("#v.cruiseSets == 1 and v.cruiseSets[1] == Drivable.CRUISECONTROL_STATE_OFF"),
          "BRAKE-021 active cruise control is switched off")
    g.run("v.cruiseState = Drivable.CRUISECONTROL_STATE_FULL; v:updateVehiclePhysics(0, 0, false, 16)")
    check(g.ev("#v.cruiseSets == 2 and v.cruiseSets[2] == Drivable.CRUISECONTROL_STATE_OFF"),
          "BRAKE-021 full-speed cruise control is switched off")
    g.run("v:updateVehiclePhysics(0, 0, false, 16)")
    check(g.ev("#v.cruiseSets") == 2, "BRAKE-021 cruise control that is already off is left alone")


@test
def off_or_ai_passes_inputs():
    g = new_game()
    g.run("v = newVehicle(); v.cruiseState = Drivable.CRUISECONTROL_STATE_ACTIVE")
    g.run("r = v:updateVehiclePhysics(0.8, 0.3, false, 16)")
    call = g.ev("v.physicsCalls[1]")
    check(call.axisForward == 0.8 and call.axisSide == 0.3 and call.doHandbrake is False and call.dt == 16,
          "BRAKE-022 with the parking brake off the driver's inputs pass unchanged")
    check(g.ev("r") == "physics result", "BRAKE-022 the game's result is returned")
    g.run("v:updateVehiclePhysics(0, 0.1, true, 16)")
    check(g.ev("v.physicsCalls[2].doHandbrake") is True, "BRAKE-022 the game's own handbrake still passes")
    check(g.ev("#v.cruiseSets") == 0, "BRAKE-022 off: cruise control is left alone")

    g.run("v:setParkingBrake(true); v.aiActive = true; v:updateVehiclePhysics(0.6, -0.2, false, 16)")
    call = g.ev("v.physicsCalls[3]")
    check(call.axisForward == 0.6 and call.axisSide == -0.2 and call.doHandbrake is False,
          "BRAKE-022 an AI helper's inputs pass unchanged with the parking brake on")
    check(g.ev("#v.cruiseSets") == 0, "BRAKE-022 an AI helper's cruise control is left alone")


@test
def warning_blinks_when_driving():
    g = new_game()
    g.run("v = newVehicle(); v:setParkingBrake(true); v.spec_drivable.axisForward = 0.06")
    g.run("fire(v, 'onUpdate', 16, false, true, false)")
    check(g.ev("#WARNINGS") == 1, "BRAKE-030 throttle above 0.05 shows the warning (selection ignored)")
    check(g.ev("WARNINGS[1].text") == "Parking brake is on" and g.ev("WARNINGS[1].duration") == 500,
          "BRAKE-030 the warning is 'Parking brake is on' for 500 ms")
    g.run("v.spec_drivable.axisForward = -0.7; fire(v, 'onUpdate', 16, true, true, true)")
    check(g.ev("#WARNINGS") == 2, "BRAKE-030 reverse throttle shows it too, on every update")


@test
def no_warning_otherwise():
    g = new_game()
    cases = [
        ("v:setParkingBrake(true); v.spec_drivable.axisForward = 0.05", "a throttle of 0.05"),
        ("v:setParkingBrake(true); v.spec_drivable.axisForward = -0.05", "a throttle of -0.05"),
        ("v.spec_drivable.axisForward = 1", "the parking brake off"),
        ("v:setParkingBrake(true); v.spec_drivable.axisForward = 1; ACTIVE = false", "a vehicle not active for input"),
        ("v:setParkingBrake(true); v.spec_drivable.axisForward = 1; v.aiActive = true", "an AI helper driving"),
    ]
    for setup, what in cases:
        g.run("WARNINGS = {}; ACTIVE = true; v = newVehicle(); " + setup)
        g.run("fire(v, 'onUpdate', 16, ACTIVE, ACTIVE, false)")
        check(g.ev("#WARNINGS") == 0, f"BRAKE-031 no warning with {what}")
    g.run("WARNINGS = {}; v = newVehicle({isClient = false}); v:setParkingBrake(true); v.spec_drivable.axisForward = 1")
    g.run("fire(v, 'onUpdate', 16, true, true, false)")
    check(g.ev("#WARNINGS") == 0, "BRAKE-031 no warning on a dedicated server")
