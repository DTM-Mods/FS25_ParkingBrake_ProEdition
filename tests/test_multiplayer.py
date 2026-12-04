"""Multiplayer (docs/specs/multiplayer.md, MP): the parking brake event, joining players, the handbrake state."""
from harness import check, new_game, test


@test
def server_broadcasts_client_sends():
    g = new_game()
    g.run("v = newVehicle(); v:setParkingBrake(true)")
    check(g.ev("#BROADCASTS") == 1 and g.ev("#SERVER_CONNECTION.sent") == 0, "MP-001 the server broadcasts the change")
    g.run("b = BROADCASTS[1]")
    check(g.ev("getmetatable(b.event).__index == ParkingBrakeEvent"), "MP-001 the broadcast is a ParkingBrakeEvent")
    check(g.ev("b.event.vehicle == v") and g.ev("b.event.isOn") is True, "MP-001 with the vehicle and the new state")
    check(g.ev("b.sendLocal == nil and b.ignoreConnection == nil and b.object == v"),
          "MP-001 to every client, for this vehicle")

    g.run("g_server = nil; v = newVehicle(); v:setParkingBrake(true)")
    check(g.ev("#BROADCASTS") == 1 and g.ev("#SERVER_CONNECTION.sent") == 1, "MP-001 a client sends to the server only")
    g.run("e = SERVER_CONNECTION.sent[1]")
    check(g.ev("getmetatable(e).__index == ParkingBrakeEvent and e.vehicle == v") and g.ev("e.isOn") is True,
          "MP-001 the client's event has the vehicle and the new state")
    g.run("v:setParkingBrake(false)")
    check(g.ev("SERVER_CONNECTION.sent[2].isOn") is False, "MP-001 turning it off is sent too")


@test
def no_event_sends_nothing():
    g = new_game()
    g.run("v = newVehicle(); v:setParkingBrake(true, true)")
    check(g.ev("#BROADCASTS") == 0 and g.ev("v:getIsParkingBrakeOn()") is True,
          "MP-002 the server sends nothing with noEventSend, the state still changes")
    g.run("g_server = nil; v = newVehicle(); v:setParkingBrake(true, true)")
    check(g.ev("#SERVER_CONNECTION.sent") == 0, "MP-002 a client sends nothing with noEventSend")
    g.run("v:setParkingBrake(false, false)")
    check(g.ev("#SERVER_CONNECTION.sent") == 1, "MP-002 noEventSend false still sends")


@test
def event_stream_order():
    g = new_game()
    g.run("v = newVehicle(); e = ParkingBrakeEvent.new(v, true); e:writeStream(1, SERVER_CONNECTION)")
    check(g.ev("#STREAMS[1]") == 2, "MP-003 the event writes two values")
    check(g.ev("STREAMS[1][1].kind == 'node' and STREAMS[1][1].value == v"), "MP-003 first the vehicle as node object")
    check(g.ev("STREAMS[1][2].kind") == "bool" and g.ev("STREAMS[1][2].value") is True, "MP-003 then the state as bool")
    g.run("g_server = nil; r = ParkingBrakeEvent.emptyNew(); r:readStream(1, SERVER_CONNECTION)")
    check(g.ev("r.vehicle == v") and g.ev("r.isOn") is True and g.ev("#STREAMS[1]") == 0,
          "MP-003 read back in the same order")
    check(g.ev("v:getIsParkingBrakeOn()") is True, "MP-003 reading the event applies it")
    g.run("ParkingBrakeEvent.new(v, false):writeStream(2, SERVER_CONNECTION); "
          "r = ParkingBrakeEvent.emptyNew(); r:readStream(2, SERVER_CONNECTION)")
    check(g.ev("r.isOn") is False and g.ev("v:getIsParkingBrakeOn()") is False, "MP-003 false arrives as false")


@test
def server_forwards_client_events():
    g = new_game()
    g.run("v = newVehicle(); conn = newConnection(false); e = ParkingBrakeEvent.new(v, true); e:run(conn)")
    check(g.ev("#BROADCASTS") == 1, "MP-004 the server sends the event on once (no new event of its own)")
    g.run("b = BROADCASTS[1]")
    check(g.ev("b.event == e and b.sendLocal == false and b.ignoreConnection == conn and b.object == v"),
          "MP-004 to every other client, not back to the sender")
    check(g.ev("v:getIsParkingBrakeOn()") is True, "MP-004 the server sets the state on its copy")


@test
def client_applies_server_events():
    g = new_game()
    g.run("g_server = nil; v = newVehicle(); ParkingBrakeEvent.new(v, true):run(SERVER_CONNECTION)")
    check(g.ev("v:getIsParkingBrakeOn()") is True, "MP-005 the client sets the state")
    check(g.ev("#SERVER_CONNECTION.sent") == 0 and g.ev("#BROADCASTS") == 0, "MP-005 and sends nothing back")


@test
def unknown_or_unsynchronized_vehicle():
    g = new_game()
    g.run("g_server = nil; v = newVehicle(); v.synchronized = false; ParkingBrakeEvent.new(v, true):run(SERVER_CONNECTION)")
    check(g.ev("v:getIsParkingBrakeOn()") is False, "MP-006 a vehicle not yet synchronized gets no state")
    ok = g.ev("pcall(function() ParkingBrakeEvent.new(nil, true):run(SERVER_CONNECTION) end)")
    check(ok is True and g.ev("#SERVER_CONNECTION.sent") == 0,
          "MP-006 an event for an unknown vehicle sets nothing and raises no error")

    g = new_game()
    g.run("s = newVehicle(); s.synchronized = false; conn = newConnection(false); e = ParkingBrakeEvent.new(s, true)")
    ok = g.ev("pcall(function() e:run(conn) end)")
    check(ok is True and g.ev("s:getIsParkingBrakeOn()") is False, "MP-006 the server sets no state on an unsynchronized vehicle")
    check(g.ev("#BROADCASTS == 1 and BROADCASTS[1].event == e and BROADCASTS[1].ignoreConnection == conn"),
          "MP-008 MP-004 an event for a vehicle the server knows but that isn't synchronized is still sent on")
    g.run("conn2 = newConnection(false); e2 = ParkingBrakeEvent.new(nil, true)")
    ok = g.ev("pcall(function() e2:run(conn2) end)")
    check(ok is True, "MP-006 an event for a vehicle the server doesn't know raises no error")
    check(g.ev("#BROADCASTS") == 1, "MP-008 an event for a vehicle the server doesn't know is not sent on")


@test
def event_class_registered():
    g = new_game()
    check(g.ev("EVENT_CLASSES.ParkingBrakeEvent == ParkingBrakeEvent"),
          "MP-007 the event class is registered as ParkingBrakeEvent")
    check(g.ev("getmetatable(ParkingBrakeEvent).__index == Event"), "MP-007 it is one of the game's events")


@test
def joining_player_gets_both_states():
    g = new_game()
    for is_on, held in ((True, False), (False, True)):
        lua_on, lua_held = str(is_on).lower(), str(held).lower()
        g.run(f"STREAMS = {{}}; v = newVehicle(); v:setParkingBrake({lua_on}, true); spec(v).isHandbrakeActive = {lua_held}")
        g.run("fire(v, 'onWriteStream', 3, newConnection(false))")
        items = g.list("streamItems(3)")
        check(items == [f"bool:{lua_on}", f"bool:{lua_held}"],
              f"MP-010 the vehicle's stream has the parking brake, then the handbrake: {items}")
        g.run("c = newVehicle({isServer = false}); fire(c, 'onReadStream', 3, SERVER_CONNECTION)")
        check(g.ev("c:getIsParkingBrakeOn()") is is_on and g.ev("spec(c).isHandbrakeActive") is held,
              f"MP-010 the joining player reads parking brake {is_on}, handbrake {held}")
        check(g.ev("#STREAMS[3]") == 0, "MP-010 exactly the two bools")


@test
def handbrake_update_stream():
    g = new_game()
    g.run("s = newVehicle(); c = newVehicle({isServer = false}); toClient = newConnection(false); flag = spec(s).dirtyFlag")
    g.run("spec(s).isHandbrakeActive = true; fire(s, 'onWriteUpdateStream', 7, toClient, flag + 8)")
    check(g.list("streamItems(7)") == ["bool:true", "bool:true"], "MP-020 changed: a bool true, then the state")
    g.run("fire(c, 'onReadUpdateStream', 7, 0, SERVER_CONNECTION)")
    check(g.ev("spec(c).isHandbrakeActive") is True and g.ev("#STREAMS[7]") == 0, "MP-020 the client stores the state")
    g.run("spec(s).isHandbrakeActive = false; fire(s, 'onWriteUpdateStream', 7, toClient, flag)")
    g.run("fire(c, 'onReadUpdateStream', 7, 0, SERVER_CONNECTION)")
    check(g.ev("spec(c).isHandbrakeActive") is False, "MP-020 false arrives as false")
    g.run("spec(s).isHandbrakeActive = true; fire(s, 'onWriteUpdateStream', 7, toClient, 8 + 2 + 1)")
    check(g.list("streamItems(7)") == ["bool:false"], "MP-020 without its flag only the bool false is sent")
    g.run("fire(c, 'onReadUpdateStream', 7, 0, SERVER_CONNECTION)")
    check(g.ev("spec(c).isHandbrakeActive") is False and g.ev("#STREAMS[7]") == 0, "MP-020 and the client keeps its state")


@test
def nothing_from_client_to_server():
    g = new_game()
    g.run("c = newVehicle({isServer = false}); spec(c).isHandbrakeActive = true")
    g.run("fire(c, 'onWriteUpdateStream', 9, SERVER_CONNECTION, spec(c).dirtyFlag)")
    check(g.ev("STREAMS[9] == nil or #STREAMS[9] == 0"), "MP-021 a client writes nothing to the server")
    g.run("STREAMS[9] = nil; streamWriteBool(9, true); streamWriteBool(9, true); s = newVehicle()")
    ok = g.ev("pcall(function() fire(s, 'onReadUpdateStream', 9, 0, newConnection(false)) end)")
    check(ok is True and g.ev("#STREAMS[9]") == 2 and g.ev("spec(s).isHandbrakeActive") is False,
          "MP-021 the server reads nothing from a client")


@test
def own_dirty_flag():
    g = new_game()
    g.run("v = newVehicle()")
    check(g.ev("spec(v).dirtyFlag") == 4 and g.ev("v.nextDirtyFlag") == 8,
          "MP-022 the vehicle takes one dirty flag of its own when it loads")
