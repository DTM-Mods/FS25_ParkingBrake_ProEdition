"""The BRAKE light (docs/specs/light.md, LIGHT): when it is lit, the handbrake detection, how it is drawn."""
import struct

from harness import MOD_DIR, ROOT, check, near, new_game, test

SYMBOL = "textures/parkingBrake_symbol.dds"
WORD = "textures/parkingBrake_text.dds"
SX, SY = 0.001, 0.002  # the stub HUD's screen units per pixel (tests/game.lua)


@test
def light_is_brake_or_handbrake():
    g = new_game()
    g.run("v = newVehicle()")
    check(g.ev("v:getIsParkingBrakeLightOn()") is False, "LIGHT-001 off with the parking brake off and no handbrake")
    g.run("v:setParkingBrake(true)")
    check(g.ev("v:getIsParkingBrakeLightOn()") is True, "LIGHT-001 on with the parking brake on")
    g.run("v:setParkingBrake(false); g_time = 1000; WheelsUtil.updateWheelsPhysics(v, 16, 0, 0, true, false)")
    g.run("g_time = 1100; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("v:getIsParkingBrakeLightOn()") is True, "LIGHT-001 on while something else holds the handbrake")
    g.run("g_time = 2000; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("v:getIsParkingBrakeLightOn()") is False, "LIGHT-001 off again once the handbrake is let go")


@test
def wheel_physics_records_the_handbrake():
    g = new_game()
    g.run("v = newVehicle(); g_time = 1000; WheelsUtil.updateWheelsPhysics(v, 16, 3.5, 0, true, false)")
    check(g.ev("spec(v).lastHandbrakeTime") == 1000, "LIGHT-002 handbrake with no throttle records the game time")
    check(g.ev("#WHEEL_CALLS") == 1, "LIGHT-002 the game's wheel physics still runs")
    call = g.ev("WHEEL_CALLS[1]")
    check(g.ev("WHEEL_CALLS[1].vehicle == v") and call.dt == 16 and call.currentSpeed == 3.5
          and call.acceleration == 0 and call.doHandbrake is True and call.stopAndGoBraking is False,
          "LIGHT-002 the game's wheel physics gets the same arguments")
    cases = [(0.0009, True, True), (-0.0009, True, True), (0.001, True, False), (-0.001, True, False),
             (0.5, True, False), (0, False, False)]
    for i, (acc, handbrake, records) in enumerate(cases):
        g.run(f"spec(v).lastHandbrakeTime = nil; g_time = {2000 + i}; "
              f"WheelsUtil.updateWheelsPhysics(v, 16, 0, {acc}, {str(handbrake).lower()}, false)")
        got = g.ev("spec(v).lastHandbrakeTime")
        check((got == 2000 + i) if records else got is None,
              f"LIGHT-002 throttle {acc}, handbrake {handbrake}: {'records' if records else 'records nothing'}")
    g.run("other = {}; WheelsUtil.updateWheelsPhysics(other, 16, 0, 0, true, false)")
    check(g.ev("#WHEEL_CALLS") == 8 and g.ev("next(other) == nil"),
          "LIGHT-002 a vehicle without the parking brake is ignored and the game's physics still runs")


@test
def server_works_out_the_handbrake():
    g = new_game()
    g.run("v = newVehicle(); g_time = 5000; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("spec(v).isHandbrakeActive") is False and g.ev("#v.dirtyRaised") == 0,
          "LIGHT-003 a vehicle that never had a record is not held, nothing is marked")
    g.run("g_time = 1000; WheelsUtil.updateWheelsPhysics(v, 16, 0, 0, true, false)")
    g.run("g_time = 1249; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("spec(v).isHandbrakeActive") is True, "LIGHT-003 held while the record is less than 250 ms old")
    check(g.ev("#v.dirtyRaised == 1 and v.dirtyRaised[1] == spec(v).dirtyFlag"),
          "LIGHT-003 the change marks the vehicle with its own dirty flag")
    g.run("fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("#v.dirtyRaised") == 1, "LIGHT-003 no change, nothing marked")
    g.run("g_time = 1250; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("spec(v).isHandbrakeActive") is False, "LIGHT-003 not held once the record is 250 ms old")
    check(g.ev("#v.dirtyRaised == 2 and v.dirtyRaised[2] == spec(v).dirtyFlag"), "LIGHT-003 that change is marked too")


@test
def client_does_not_work_it_out():
    g = new_game()
    g.run("v = newVehicle({isServer = false}); g_time = 1000; WheelsUtil.updateWheelsPhysics(v, 16, 0, 0, true, false)")
    g.run("g_time = 1010; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("spec(v).isHandbrakeActive") is False and g.ev("#v.dirtyRaised") == 0,
          "LIGHT-004 a client doesn't work out the handbrake state")
    g.run("spec(v).isHandbrakeActive = true; g_time = 9000; fire(v, 'onUpdate', 16, false, false, false)")
    check(g.ev("spec(v).isHandbrakeActive") is True, "LIGHT-004 a client keeps what the server sent")


@test
def handbrake_starts_off_and_is_not_saved():
    g = new_game()
    g.run("v = newVehicle()")
    check(g.ev("spec(v).isHandbrakeActive") is False and g.ev("spec(v).lastHandbrakeTime") is None,
          "LIGHT-005 a vehicle loads with the handbrake not held")
    g.run("spec(v).isHandbrakeActive = true; xml = newXMLFile(); ParkingBrake.saveToXMLFile(v, xml, 'k', {})")
    check(g.ev("#xml.writes == 1 and xml.writes[1] == 'k#isOn'"), "LIGHT-005 only the parking brake is saved")


def drawn(g):
    return [g.ev(f"DRAWN[{i}]") for i in range(1, g.ev("#DRAWN") + 1)]


@test
def draws_only_for_a_parking_brake_vehicle():
    g = new_game()
    for setup, what in [("d = newDisplay(nil)", "without a vehicle"),
                        ("d = newDisplay(newVehicle()); d.isVehicleDrawSafe = false", "when not safe to draw"),
                        ("d = newDisplay({})", "for a vehicle without the parking brake")]:
        g.run("DRAWN = {}; GAME_DRAWS = {}; " + setup + "; d:draw()")
        check(g.ev("#GAME_DRAWS") == 1 and g.ev("#DRAWN") == 0 and near(g.ev("GAME_DRAWS[1].gearBarScaleWidth"), 0.05),
              f"LIGHT-010 {what} the game's speedometer is drawn unchanged and nothing else")
    g.run("DRAWN = {}; GAME_DRAWS = {}; d = newDisplay(newVehicle()); d:draw()")
    check(g.ev("#GAME_DRAWS") == 1 and g.ev("#DRAWN") == 2, "LIGHT-010 a parking brake vehicle gets the light")
    check(g.ev("GAME_DRAWS[1].drawnBefore") == 0, "LIGHT-010 the light is drawn after (on top of) the speedometer")


@test
def two_pictures_at_one_place():
    g = new_game()
    g.run("d = newDisplay(newVehicle()); d:draw()")
    symbol, word = drawn(g)
    check(symbol.filename == MOD_DIR + SYMBOL and word.filename == MOD_DIR + WORD,
          "LIGHT-011 first the symbol, then the word, from the mod's folder")
    for part in (symbol, word):
        check(near(part.width, 36 * SX) and near(part.height, 40 * SY), "LIGHT-011 both pictures are 36 x 40 px")
    check(symbol.x == word.x and symbol.y == word.y, "LIGHT-011 both are drawn at the same place")
    for rel in (SYMBOL, WORD):
        header = (ROOT / rel).read_bytes()[:20]
        height, width = struct.unpack("<II", header[12:20])
        check(header[:4] == b"DDS " and width * 40 == height * 36, f"LIGHT-011 {rel} has the 9:10 shape ({width}x{height})")


@test
def colors():
    g = new_game()
    g.run("v = newVehicle(); d = newDisplay(v); d:draw()")
    symbol, word = drawn(g)
    check((symbol.r, symbol.g, symbol.b, symbol.a) == (0.25, 0.25, 0.25, 1), "LIGHT-012 off: the symbol is dark (0.25)")
    check((word.r, word.g, word.b, word.a) == (0.5, 0.5, 0.5, 1), "LIGHT-012 off: the word stays half lit (0.5)")
    g.run("DRAWN = {}; v:setParkingBrake(true); d:draw()")
    for part in drawn(g):
        check((part.r, part.g, part.b, part.a) == (1, 1, 1, 1), "LIGHT-012 on: both untinted")
    g.run("DRAWN = {}; v:setParkingBrake(false); spec(v).isHandbrakeActive = true; d:draw()")
    for part in drawn(g):
        check((part.r, part.g, part.b, part.a) == (1, 1, 1, 1), "LIGHT-012 LIGHT-001 lit by the handbrake: untinted")


@test
def position_next_to_the_gearbox_icon():
    g = new_game()
    g.run("d = newDisplay(newVehicle()); d:draw()")
    symbol = drawn(g)[0]
    gear_x, gear_y = 0.8 + 0.02 / 2, 0.1 + 0.04 / 2
    check(near(symbol.x + 18 * SX, gear_x - 34 * SX), "LIGHT-013 the symbol's center is one 34 px section left of the gear")
    check(near(symbol.y + 25 * SY, gear_y), "LIGHT-013 the symbol's center (25 px from the bottom) is level with the gear")


@test
def background_one_section_wider():
    g = new_game()
    g.run("d = newDisplay(newVehicle()); d:draw()")
    check(near(g.ev("GAME_DRAWS[1].gearBarScaleWidth"), 0.05 + 34 * SX),
          "LIGHT-014 the game draws the background one 34 px section wider")
    check(g.ev("d.gearBarScaleWidth") == 0.05, "LIGHT-014 the game's width value is back afterwards")


@test
def pictures_made_once_and_resized():
    g = new_game()
    g.run("d = newDisplay(newVehicle()); d:storeScaledValues()")
    check(g.ev("d.gameStoredValues") == 1, "LIGHT-015 the game's own storeScaledValues still runs")
    check(g.ev("#OVERLAYS") == 2, "LIGHT-015 storing the HUD sizes makes the two pictures")
    g.run("SX, SY = 0.003, 0.005; d:storeScaledValues()")
    check(g.ev("#OVERLAYS") == 2, "LIGHT-015 the pictures are made once")
    check(near(g.ev("OVERLAYS[1].width"), 36 * 0.003) and near(g.ev("OVERLAYS[2].width"), 36 * 0.003)
          and near(g.ev("OVERLAYS[1].height"), 40 * 0.005) and near(g.ev("OVERLAYS[2].height"), 40 * 0.005)
          and near(g.ev("d.parkingBrakeSectionWidth"), 34 * 0.003), "LIGHT-015 a new HUD scale resizes them")
    check(near(g.ev("d.parkingBrakeIconCenterX"), 18 * 0.003) and near(g.ev("d.parkingBrakeIconCenterY"), 25 * 0.005),
          "LIGHT-015 a new HUD scale moves the symbol center with them")
    g.run("DRAWN = {}; d:draw()")
    symbol = g.ev("DRAWN[1]")
    check(near(symbol.x + 18 * 0.003, 0.81 - 34 * 0.003) and near(symbol.y + 25 * 0.005, 0.12),
          "LIGHT-015 LIGHT-013 after a new HUD scale the symbol center still sits next to the gear")
    g.run("SX, SY = 0.001, 0.002; OVERLAYS = {}; DRAWN = {}; e = newDisplay(newVehicle()); e:draw()")
    check(g.ev("#OVERLAYS") == 2 and g.ev("#DRAWN") == 2, "LIGHT-015 the first draw makes them when the HUD had not")
    g.run("e:draw()")
    check(g.ev("#OVERLAYS") == 2, "LIGHT-015 later draws make no new ones")


@test
def delete_cleans_up():
    g = new_game()
    g.run("d = newDisplay(newVehicle()); d:draw(); d:delete()")
    check(g.ev("OVERLAYS[1].deleted and OVERLAYS[2].deleted"), "LIGHT-016 both pictures are deleted")
    check(g.ev("#GAME_DELETES") == 1 and g.ev("GAME_DELETES[1].symbolLeft") is False,
          "LIGHT-016 they are deleted before the game's own delete runs")
    check(g.ev("d.parkingBrakeSymbol == nil and d.parkingBrakeText == nil"), "LIGHT-016 the display forgets them")
    g.run("OVERLAYS = {}; e = newDisplay(nil); e:delete()")
    check(g.ev("#GAME_DELETES") == 2 and g.ev("#OVERLAYS") == 0,
          "LIGHT-016 a speedometer without pictures runs only the game's delete")
