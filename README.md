# ByteForce

Hackathon MVP for **AI-Based Smart Traffic Signal Control**.

This project keeps the idea practical for a 24-hour build:

- use a pretrained object detector instead of training a model from scratch
- count vehicles separately for 4 roads
- convert counts into a weighted road score
- calculate green-light time using your rules
- show all 4 road feeds plus the live controller decision on one laptop screen

## What this MVP does

1. Each road has its own camera feed.
2. The system detects `bike`, `car`, and `truck` in near real time.
3. A central controller computes a live road score:

   - `bike = 1`
   - `car = 2`
   - `truck = 5`

4. Green-light timing uses these rules:

   - score `0` => `0 seconds`, road is skipped
   - score `1 to 5` => `16 seconds`
   - score `> 5` => `16 + (score - 5) / 2.5`
   - cap every turn at `60 seconds`

5. The next signal decision is finalized `2 seconds` before the current green signal ends.
6. Only one road is green at a time. All others stay red.

## Important assumption

Your written text mentions `1 truck = 4 points` once, but the worked examples use `5 points`.

This MVP uses **truck = 5 points** because:

- Road 2 becomes `23 + 40 + 25 = 88`
- Road 4 becomes `5 + 6 + 5 = 16`

Those totals only match if truck weight is `5`.

## Project files

- `app.py`: live dashboard with 4 views and traffic-signal logic
- `simulate.py`: console demo of the exact example you gave
- `visual_demo.html`: browser-based animated hackathon demo
- `visual_demo.js`: visual demo logic and scenario control
- `PITCH.md`: ready-to-speak judge pitch
- `ARCHITECTURE.md`: architecture explanation and diagram
- `src/traffic_logic.py`: scoring, timing, and controller rules
- `src/detectors.py`: mock detector and YOLO-based live detector
- `config/sources.example.json`: source setup for 4 roads
- `tests/test_traffic_logic.py`: basic rule verification

## Quick start

### 1. Run the pure logic demo

This works even before OpenCV and YOLO are installed:

```bash
python3 simulate.py
python3 -m unittest tests/test_traffic_logic.py
python3 terminal_demo.py
```

`terminal_demo.py` is the best no-network option right now. It gives you a live text-based mock demo of the 4 roads, scores, and signal switching logic without installing any packages.

### 2. Run the visual browser demo

This is the best judge-friendly no-network demo:

1. Open [visual_demo.html](/Users/manngarg/Desktop/Programming/ByteForce/visual_demo.html) in your browser by double-clicking it.
2. Or start a local server:

```bash
python3 -m http.server 8000
```

Then open [http://localhost:8000/visual_demo.html](http://localhost:8000/visual_demo.html).

The visual demo includes:

- a rough 4-road double-lane intersection
- moving bikes, cars, and trucks
- red/green signal lights
- vehicle color legend
- live score and green-time calculation
- current green road, next road, and countdown

### 3. Install the live demo dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 4. Start the dashboard

Mock dashboard:

```bash
python3 app.py --mode mock
```

Live dashboard with real cameras:

```bash
python3 app.py --mode live --config config/sources.example.json
```

Press `q` to close the dashboard.

Important: `app.py` needs the packages from `requirements.txt`, so the dashboard mode is for after dependency installation. Before that, use `simulate.py` and `terminal_demo.py`.

## How to connect 4 phones as cameras

For the hackathon demo, keep things simple:

1. Use 4 phones.
2. Put one phone on each road view.
3. Make sure all phones and the laptop are on the same Wi-Fi network.
4. Use a phone app that exposes a direct camera stream URL.

Practical setup:

- Android: apps like `IP Webcam` usually expose an MJPEG URL such as `http://PHONE_IP:8080/video`
- iPhone: use any app that gives you an `RTSP`, `HTTP`, or `MJPEG` camera URL
- Keep all phones in landscape if possible and mount them high enough to see the queue clearly

5. Copy [config/sources.phone.example.json](/Users/manngarg/Desktop/Programming/ByteForce/config/sources.phone.example.json) to your real config and replace the example IPs with your phone stream URLs.
6. Each road can still use either:

   - a webcam index like `0`
   - a local video file path
   - a phone stream URL such as `http://PHONE_IP:8080/video`
   - a richer source object with reconnect and orientation hints

Example:

```json
{
  "road_id": 1,
  "label": "Road 1",
  "source": "http://192.168.1.20:8080/video"
}
```

Richer example:

```json
{
  "road_id": 1,
  "label": "Road 1",
  "source": {
    "url": "http://192.168.1.20:8080/video",
    "buffer_size": 1,
    "warmup_frames": 2,
    "rotate": "90",
    "flip_horizontal": false
  }
}
```

Supported source options:

- `url` or `value`: the camera source itself
- `buffer_size`: smaller values reduce lag for network streams
- `warmup_frames`: grab a few frames after reconnecting before normal reads
- `rotate`: one of `90`, `180`, `270`, `clockwise`, `counterclockwise`
- `flip_horizontal`: mirror the frame if the phone app inverts it
- `backend`: optional OpenCV backend such as `FFMPEG` or `AVFOUNDATION`

Run the live phone setup:

```bash
python3 -m pip install -r requirements.txt
python3 app.py --mode live --config config/sources.phone.example.json
```

If a phone stream drops, ByteForce now tries to reconnect automatically and shows a waiting/reconnecting placeholder instead of crashing the dashboard.

## Recommended pitch for the judges

Do not position this as a finished city-scale traffic product.
Position it as a **working adaptive-control MVP**:

- real-time vehicle detection
- central decision engine
- weighted traffic-density scoring
- dynamic green-light optimization
- simple enough to demo live in 5 minutes

## Smart simplifications

For a 24-hour hackathon, I strongly recommend:

- do not train your own model
- do not try reinforcement learning right now
- do not try full intersection coordination across multiple physical signals
- focus on one intersection, four roads, one dashboard, one clean story

That is much more realistic and still impressive.

## Known limitations

- Occlusion: vehicles hidden behind trucks may be missed.
- Night scenes: weak lighting can reduce detection accuracy.
- Camera angle matters: low or tilted angles give worse counts.
- COCO models detect `motorcycle`, not every local two-wheeler perfectly.
- This MVP counts visible vehicles, not lane turning intent.

## Easy next improvements

- add a short moving average to smooth sudden count jumps
- use one region of interest per road to ignore sidewalks
- add lane-specific counting lines
- store every score and signal decision to CSV for post-demo charts
- upgrade from detection-only to vehicle tracking for better counts
