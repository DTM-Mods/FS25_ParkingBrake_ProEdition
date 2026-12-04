# Multiplayer (MP)
Every player sees the same parking brake: a change goes through the server to every client in one event,
`ParkingBrakeEvent`, and a player who joins gets the current state with the vehicle. The handbrake state behind the
BRAKE light (LIGHT-003) only goes from the server to the clients.

## The parking brake event
- **MP-001** A change of the parking brake on the server (or the host) is broadcast to every client as a
  `ParkingBrakeEvent` with the vehicle and the new state; a change on a client is sent to the server only.
- **MP-002** A change made with "no event" (`noEventSend` true) sends nothing.
- **MP-003** The event is written as: the vehicle (node object), then the state (bool), and read back in that order.
- **MP-004** The server, on an event from a client, sends it on to every other client (not back to the one it came
  from) and sets the state on its own copy of the vehicle without sending a new event.
- **MP-005** A client, on an event from the server, sets the state without sending anything back.
- **MP-006** The state is only set when the vehicle is known and synchronized; an event for an unknown or not yet
  synchronized vehicle sets no state and raises no error. Whether the server sends such an event on is MP-008.
- **MP-007** The event class is registered with the game's network under the name `ParkingBrakeEvent`.
- **MP-008** The server sends an event from a client on (MP-004) only when it knows the vehicle; an event for a
  vehicle the server doesn't know goes no further. An event for a vehicle the server knows but that is not
  synchronized yet is still sent on.

## Joining players
- **MP-010** A player who joins gets each vehicle's parking brake state and handbrake state, in that order (two
  bools), with the vehicle.

## The handbrake state
- **MP-020** When the handbrake state changed (the vehicle's own dirty flag, LIGHT-003), the server's update for a
  client says so with a bool and then sends the new state (a bool); without a change it sends only the bool false.
  The client reads it the same way and stores the state.
- **MP-021** A client sends nothing of the parking brake in its updates to the server, and the server reads nothing.
- **MP-022** Every vehicle with the parking brake gets its own dirty flag when it loads.
