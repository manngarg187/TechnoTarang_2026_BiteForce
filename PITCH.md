# ByteForce Hackathon Pitch

## 30-Second Version

ByteForce is an AI-based smart traffic signal control MVP for a 4-road intersection.
Instead of using fixed timers, our system estimates live traffic density on each road, assigns a weighted score based on vehicle type, and dynamically adjusts green-light timing.
This helps reduce unnecessary waiting, skips empty roads, and uses real-time traffic conditions to make better signal decisions.

## 60-Second Judge Pitch

Traditional traffic signals usually run on fixed timing, which causes unnecessary waiting and congestion when real traffic density changes.

Our solution, ByteForce, is a smart traffic signal control system for a 4-road intersection.
Each road is monitored separately, vehicles are classified into bikes, cars, and trucks, and then a central controller calculates a live traffic score for each road.

We use a simple weighted model:

- bike = 1 point
- car = 2 points
- truck = 5 points

Based on this score, the system decides how long that road should get the green signal.
Empty roads are skipped, low-traffic roads get a minimum green time, and heavy-traffic roads get longer green time, capped at 60 seconds.

In our MVP, only one road is green at a time, all others stay red, and the next signal decision is finalized shortly before the current one ends.

So instead of static signals, ByteForce gives adaptive signal timing based on actual traffic flow.

## 90-Second Detailed Version

The problem we focused on is that conventional traffic systems are not adaptive.
They often use fixed or rule-based timing and cannot react properly to real-time congestion.
That leads to inefficient traffic flow, wasted green time on empty roads, and long waiting time on crowded roads.

ByteForce is our MVP for solving that problem.
We model one intersection with four roads.
Each road is observed independently, vehicle counts are updated in real time, and a centralized controller computes traffic density using weighted scoring.

The scoring is simple enough to explain and strong enough to justify:

- bike = 1
- car = 2
- truck = 5

Then we convert score into green-light duration:

- score 0: skip road
- score 1 to 5: 16 seconds
- score above 5: 16 + (score - 5) / 2.5
- maximum 60 seconds

This makes the system adaptive while still being transparent and easy to audit.

Our hackathon MVP includes a visual simulation dashboard that shows:

- a 4-road double-lane intersection
- moving vehicles
- current green road
- next road decision
- vehicle counts
- score and green timing for every road

This lets us demonstrate the control logic clearly, even before full hardware deployment.

## Team Demo Flow

### Speaker 1: Problem

Fixed traffic signals do not adapt to live traffic conditions.
That causes congestion, inefficient waiting, and poor road utilization.

### Speaker 2: Solution

We built ByteForce, a smart traffic signal controller that estimates traffic density on each road and dynamically adjusts green time.

### Speaker 3: Logic

We classify vehicles into bikes, cars, and trucks.
Then we assign weights and compute a traffic score.
That score directly controls green-light timing while skipping empty roads.

### Speaker 4: Demo

Here you can see the intersection simulation.
Vehicles are present on four roads, only one road gets green at a time, and the dashboard shows the current score, signal timing, and next decision in real time.

## One-Line Closing

ByteForce turns traffic signals from fixed timers into adaptive, data-driven controllers.
