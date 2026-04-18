# ByteForce Architecture

## Simple Overview

ByteForce is built around one clear pipeline:

1. Observe traffic on 4 roads
2. Count vehicles by type
3. Compute a weighted score for each road
4. Convert score to green-light timing
5. Allow only one road to move at a time
6. Recalculate the next decision continuously

## Architecture Diagram

```mermaid
flowchart LR
    A["Road 1 Camera"] --> E["Vehicle Detection Layer"]
    B["Road 2 Camera"] --> E
    C["Road 3 Camera"] --> E
    D["Road 4 Camera"] --> E

    E --> F["Vehicle Counts Per Road<br/>Bike / Car / Truck"]
    F --> G["Scoring Engine<br/>Bike=1, Car=2, Truck=5"]
    G --> H["Timing Engine<br/>Skip empty roads<br/>16s minimum<br/>60s maximum"]
    H --> I["Signal Controller<br/>One green road at a time"]
    I --> J["Traffic Dashboard / Visual Demo"]

    H --> K["Next Signal Decision<br/>Finalized before switch"]
    K --> I
```

## Control Logic

### Step 1: Vehicle Count

Each road is checked independently and counts are maintained for:

- bikes
- cars
- trucks

### Step 2: Scoring

Each road gets a live weighted score:

- bike = 1
- car = 2
- truck = 5

Example:

- 5 bikes + 3 cars + 1 truck
- score = 5 + 6 + 5 = 16

### Step 3: Timing

Timing is calculated as:

- score = 0 => 0 seconds, skip road
- score = 1 to 5 => 16 seconds
- score > 5 => 16 + (score - 5) / 2.5
- cap at 60 seconds

### Step 4: Signal Rule

- Only one road is green at a time
- All other roads remain red
- Empty roads are skipped
- Next road decision is made shortly before switching

## Why This Design Is Good For A Hackathon

- easy to explain
- visually demonstrable
- realistic enough to show real impact
- simple enough to build in 24 hours
- can later be connected to live cameras

## Current MVP vs Future Version

### Current MVP

- mock traffic scenarios
- visual dashboard
- adaptive scoring logic
- dynamic green timing
- scenario controls for demo

### Future Version

- real camera feeds
- live vehicle detection
- better night-time handling
- multi-intersection coordination
- traffic prediction using historical data
