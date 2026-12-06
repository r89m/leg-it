# Leg It

Helps one commuter decide which train to take home, and how likely that plan is to go wrong today.

## Language

### Places

**Start point**:
Where the commuter is before setting off. Walk times are measured from here.

**Origin station**:
A station the commuter can walk to from the start point to begin a route.

**Destination**:
The station near home that a route ends at. All destinations count as equally good; none is chosen in advance.
_Avoid_: Target station

**Interchange**:
A station where the commuter gets off one train and onto another.

**Walk time**:
Minutes on foot from the start point to an origin station.

### Planning

**Trip**:
One commute the app can plan: a start point, its origin stations, its destinations and the routes between them.
_Avoid_: Journey, commute

**Leg**:
One train ride between two stations, with no change of train.

**Scheduled leg**:
A leg on which the specific train matters, because trains are infrequent.

**Frequent leg**:
A leg served so often that the commuter takes whichever train comes next.
_Avoid_: Turn-up-and-go leg, feeder leg

**Route**:
A hand-picked pattern of legs from an origin station to a destination.
_Avoid_: Journey, option

**Option**:
One concrete way of travelling a route right now: a specific train for each leg.
_Avoid_: Result, journey

**Anchor train**:
The train on a scheduled leg that a frequent leg must deliver the commuter to in time. An option is planned backwards from it.

**Feeder**:
A train on a frequent leg that would reach the anchor train in time.

**Planned feeder**:
The feeder the commuter is told to take: the one before the last feeder that would still work.

**Spare feeder**:
The feeder after the planned one, which still reaches the anchor train if the planned feeder fails.

**Leave-in**:
Minutes until the commuter must leave the start point to make an option's first train. Negative once that moment has passed.

**Arrival**:
When an option's last train reaches its destination. Options are compared on this.
_Avoid_: Home arrival

**Journey**:
The one option the commuter has committed to and is following. At most one exists at a time.
_Avoid_: Pinned option

### Reliability

**Change margin**:
Minutes between arriving at an interchange and the next train's departure.

**Minimum connection time**:
The smallest change margin at an interchange for the change to count as makeable.

**Corridor**:
The recent and upcoming trains on a frequent leg, taken together to judge how late that leg is running.

**Corridor delay**:
The typical lateness of trains in a corridor right now.
