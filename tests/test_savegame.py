"""Savegame (docs/specs/savegame.md, SAVE): the schema, saving and loading the parking brake."""
from harness import SPEC_NAME, check, new_game, test

KEY = "vehicles.vehicle(2)." + SPEC_NAME + "#isOn"


@test
def schema():
    g = new_game()
    check(g.ev("#SCHEMA") == 1, "SAVE-001 one savegame key")
    entry = g.ev("SCHEMA[1]")
    check(entry.path == "vehicles.vehicle(?)." + SPEC_NAME + "#isOn", f"SAVE-001 the key is {entry.path}")
    check(entry.valueType == "BOOL" and entry.default is False, "SAVE-001 a bool that defaults to false")


@test
def saving():
    g = new_game()
    for state in ("true", "false"):
        g.run(f"v = newVehicle(); v:setParkingBrake({state}, true); xml = newXMLFile()")
        g.run(f"ParkingBrake.saveToXMLFile(v, xml, 'vehicles.vehicle(5).{SPEC_NAME}', {{}})")
        check(g.ev("#xml.writes") == 1 and g.ev("xml.writes[1]") == f"vehicles.vehicle(5).{SPEC_NAME}#isOn",
              "SAVE-002 the state is written as #isOn under the key the game gives")
        check(g.ev(f"xml.values['vehicles.vehicle(5).{SPEC_NAME}#isOn']") is (state == "true"),
              f"SAVE-002 the saved value is {state}")


@test
def loading():
    g = new_game()
    g.run(f"v = newVehicle({{savegame = {{xmlFile = newXMLFile({{['{KEY}'] = true}}), key = 'vehicles.vehicle(2)', "
          "resetVehicles = false}})")
    check(g.ev("v:getIsParkingBrakeOn()") is True, "SAVE-010 a vehicle saved on loads on")
    g.run(f"xml = newXMLFile(); v = newVehicle({{savegame = {{xmlFile = xml, key = 'vehicles.vehicle(2)', resetVehicles = false}}}})")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "SAVE-010 without a saved value the parking brake is off")
    check(g.ev("xml.reads[1]") == KEY, "SAVE-010 the value is read from <vehicle key>.<mod name>.parkingBrake#isOn")
    g.run(f"v = newVehicle({{savegame = {{xmlFile = newXMLFile({{['{KEY}'] = false}}), key = 'vehicles.vehicle(2)'}}}})")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "SAVE-010 a vehicle saved off loads off")


@test
def new_or_reset_vehicle():
    g = new_game()
    g.run("v = newVehicle()")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "SAVE-011 a new vehicle starts off")
    g.run(f"xml = newXMLFile({{['{KEY}'] = true}}); "
          "v = newVehicle({savegame = {xmlFile = xml, key = 'vehicles.vehicle(2)', resetVehicles = true}})")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "SAVE-011 a reset vehicle starts off, whatever was saved")


@test
def round_trip():
    g = new_game()
    for state in ("true", "false"):
        # the game saves each specialization under <vehicle key>.<specialization name> and loads with the vehicle key
        g.run(f"v = newVehicle(); v:setParkingBrake({state}, true); xml = newXMLFile(); "
              f"ParkingBrake.saveToXMLFile(v, xml, 'vehicles.vehicle(0).{SPEC_NAME}', {{}}); "
              "w = newVehicle({savegame = {xmlFile = xml, key = 'vehicles.vehicle(0)', resetVehicles = false}})")
        check(g.ev("w:getIsParkingBrakeOn()") is (state == "true"), f"SAVE-012 saved {state}, loads {state}")
