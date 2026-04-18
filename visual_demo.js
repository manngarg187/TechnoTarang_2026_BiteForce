const VEHICLE_META = {
  bike: { label: "Bike", color: "var(--bike)", points: 1, length: 30 },
  car: { label: "Car", color: "var(--car)", points: 2, length: 44 },
  truck: { label: "Truck", color: "var(--truck)", points: 5, length: 72 },
};

const ROADS = [
  { id: 1, name: "Road 1", direction: "north" },
  { id: 2, name: "Road 2", direction: "east" },
  { id: 3, name: "Road 3", direction: "south" },
  { id: 4, name: "Road 4", direction: "west" },
];

const SCENARIOS = [
  {
    name: "Original Example",
    description: "Your sample case: Road 2 is heavily loaded, Road 3 is empty.",
    roads: {
      1: { bike: 2, car: 1, truck: 0 },
      2: { bike: 23, car: 20, truck: 5 },
      3: { bike: 0, car: 0, truck: 0 },
      4: { bike: 5, car: 3, truck: 1 },
    },
  },
  {
    name: "East Rush",
    description: "Traffic builds strongly on Road 2, with moderate pressure on Road 4.",
    roads: {
      1: { bike: 4, car: 2, truck: 0 },
      2: { bike: 18, car: 12, truck: 3 },
      3: { bike: 2, car: 1, truck: 0 },
      4: { bike: 7, car: 4, truck: 1 },
    },
  },
  {
    name: "Balanced Flow",
    description: "All four roads have vehicles, so the intersection feels more balanced.",
    roads: {
      1: { bike: 8, car: 5, truck: 1 },
      2: { bike: 12, car: 8, truck: 2 },
      3: { bike: 3, car: 2, truck: 0 },
      4: { bike: 6, car: 3, truck: 1 },
    },
  },
  {
    name: "South Build-Up",
    description: "Road 3 becomes much busier and starts demanding longer green time.",
    roads: {
      1: { bike: 1, car: 0, truck: 0 },
      2: { bike: 10, car: 7, truck: 1 },
      3: { bike: 9, car: 4, truck: 1 },
      4: { bike: 4, car: 2, truck: 0 },
    },
  },
];

const SCENARIO_MS = 8000;
const DECISION_BUFFER_MS = 2000;
const MAX_VISUALS_PER_ROAD = 18;
const QUEUE_SPACING = 56;
const TRAFFIC_SPEED = 0.16;
const BASE_SCENE_SIZE = 860;
const BASE_CENTER = BASE_SCENE_SIZE / 2;
const BASE_INTERSECTION_HALF = 125;
const HIDE_MARGIN = 110;

const scene = document.getElementById("scene");
const vehiclesLayer = document.getElementById("vehicles-layer");
const currentGreenEl = document.getElementById("current-green");
const countdownEl = document.getElementById("countdown");
const nextRoadEl = document.getElementById("next-road");
const scenarioLabelEl = document.getElementById("scenario-label");
const roadCardsEl = document.getElementById("road-cards");
const togglePlayBtn = document.getElementById("toggle-play-btn");
const nextScenarioBtn = document.getElementById("next-scenario-btn");
const modePillEl = document.getElementById("mode-pill");
const decisionReasonEl = document.getElementById("decision-reason");
let renderTimer = null;

const state = {
  startedAt: performance.now(),
  scenarioIndex: 0,
  roads: {},
  currentGreenRoadId: null,
  currentGreenStartMs: 0,
  currentGreenEndsMs: 0,
  lastGreenRoadId: null,
  nextGreenRoadId: null,
  nextGreenDurationSec: 0,
  autoPlay: true,
};

for (const road of ROADS) {
  state.roads[road.id] = {
    ...road,
    counts: { bike: 0, car: 0, truck: 0 },
    score: 0,
    greenSeconds: 0,
    visuals: [],
  };
}

function normalizeCounts(counts) {
  return {
    bike: Math.max(0, Number(counts.bike || 0)),
    car: Math.max(0, Number(counts.car || 0)),
    truck: Math.max(0, Number(counts.truck || 0)),
  };
}

function computeScore(counts) {
  return (
    counts.bike * VEHICLE_META.bike.points +
    counts.car * VEHICLE_META.car.points +
    counts.truck * VEHICLE_META.truck.points
  );
}

function computeGreenTime(score) {
  if (score <= 0) {
    return 0;
  }
  if (score <= 5) {
    return 16;
  }
  return Math.min(60, Math.ceil(16 + (score - 5) / 2.5));
}

function applyScenario(index) {
  const scenario = SCENARIOS[index];
  state.scenarioIndex = index;

  for (const road of ROADS) {
    const counts = normalizeCounts(scenario.roads[road.id] || {});
    const roadState = state.roads[road.id];
    roadState.counts = counts;
    roadState.score = computeScore(counts);
    roadState.greenSeconds = computeGreenTime(roadState.score);
    roadState.visuals = buildVisualVehicles(counts);
  }
}

function setScenario(index, nowMs, restartCycle = false) {
  applyScenario(index);
  if (restartCycle) {
    state.currentGreenRoadId = null;
    state.lastGreenRoadId = null;
    state.nextGreenRoadId = null;
    state.nextGreenDurationSec = 0;
    startNextAvailable(nowMs);
  }
}

function buildVisualVehicles(counts) {
  const total = counts.bike + counts.car + counts.truck;
  if (total === 0) {
    return [];
  }

  const vehicleTypes = ["truck", "car", "bike"];
  const exact = [];
  if (total <= MAX_VISUALS_PER_ROAD) {
    for (const type of vehicleTypes) {
      for (let i = 0; i < counts[type]; i += 1) {
        exact.push(type);
      }
    }
    return shuffleVehicles(exact);
  }

  const allocations = {};
  let used = 0;
  for (const type of vehicleTypes) {
    if (counts[type] <= 0) {
      allocations[type] = 0;
      continue;
    }
    const raw = (counts[type] / total) * MAX_VISUALS_PER_ROAD;
    allocations[type] = Math.max(1, Math.floor(raw));
    used += allocations[type];
  }

  while (used > MAX_VISUALS_PER_ROAD) {
    for (const type of vehicleTypes) {
      if (used <= MAX_VISUALS_PER_ROAD) {
        break;
      }
      if (allocations[type] > 1) {
        allocations[type] -= 1;
        used -= 1;
      }
    }
  }

  const leftovers = vehicleTypes
    .map((type) => {
      if (counts[type] <= 0) {
        return { type, fraction: -1 };
      }
      const raw = (counts[type] / total) * MAX_VISUALS_PER_ROAD;
      return { type, fraction: raw - Math.floor(raw) };
    })
    .sort((a, b) => b.fraction - a.fraction);

  while (used < MAX_VISUALS_PER_ROAD) {
    for (const item of leftovers) {
      if (used >= MAX_VISUALS_PER_ROAD) {
        break;
      }
      if (counts[item.type] > allocations[item.type]) {
        allocations[item.type] += 1;
        used += 1;
      }
    }
  }

  const visuals = [];
  for (const type of vehicleTypes) {
    for (let i = 0; i < allocations[type]; i += 1) {
      visuals.push(type);
    }
  }
  return shuffleVehicles(visuals);
}

function shuffleVehicles(list) {
  const values = [...list];
  for (let i = values.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [values[i], values[j]] = [values[j], values[i]];
  }
  return values;
}

function pickNextActiveRoad(afterRoadId) {
  let startIndex = 0;
  if (afterRoadId !== null) {
    const foundIndex = ROADS.findIndex((road) => road.id === afterRoadId);
    if (foundIndex >= 0) {
      startIndex = (foundIndex + 1) % ROADS.length;
    }
  }

  for (let offset = 0; offset < ROADS.length; offset += 1) {
    const road = ROADS[(startIndex + offset) % ROADS.length];
    if (state.roads[road.id].greenSeconds > 0) {
      return state.roads[road.id];
    }
  }
  return null;
}

function startRoad(roadId, nowMs, durationSec) {
  state.currentGreenRoadId = roadId;
  state.currentGreenStartMs = nowMs;
  state.currentGreenEndsMs = nowMs + durationSec * 1000;
  state.nextGreenRoadId = null;
  state.nextGreenDurationSec = 0;
}

function startNextAvailable(nowMs) {
  const road = pickNextActiveRoad(state.lastGreenRoadId);
  if (!road) {
    state.currentGreenRoadId = null;
    state.currentGreenStartMs = nowMs;
    state.currentGreenEndsMs = nowMs;
    state.nextGreenRoadId = null;
    state.nextGreenDurationSec = 0;
    return;
  }
  startRoad(road.id, nowMs, road.greenSeconds);
}

function queueNextRoad() {
  const road = pickNextActiveRoad(state.currentGreenRoadId);
  if (!road) {
    state.nextGreenRoadId = null;
    state.nextGreenDurationSec = 0;
    return;
  }
  state.nextGreenRoadId = road.id;
  state.nextGreenDurationSec = road.greenSeconds;
}

function updateController(nowMs) {
  if (state.autoPlay) {
    const scenarioIndex = Math.floor((nowMs - state.startedAt) / SCENARIO_MS) % SCENARIOS.length;
    if (scenarioIndex !== state.scenarioIndex) {
      applyScenario(scenarioIndex);
    }
  }

  if (state.currentGreenRoadId === null) {
    startNextAvailable(nowMs);
    return;
  }

  const remainingMs = state.currentGreenEndsMs - nowMs;
  if (remainingMs <= DECISION_BUFFER_MS && state.nextGreenRoadId === null) {
    queueNextRoad();
  }

  if (nowMs >= state.currentGreenEndsMs) {
    state.lastGreenRoadId = state.currentGreenRoadId;
    if (state.nextGreenRoadId !== null && state.nextGreenDurationSec > 0) {
      const queuedRoadId = state.nextGreenRoadId;
      const queuedDuration = state.nextGreenDurationSec;
      state.nextGreenRoadId = null;
      state.nextGreenDurationSec = 0;
      startRoad(queuedRoadId, nowMs, queuedDuration);
    } else {
      state.currentGreenRoadId = null;
      startNextAvailable(nowMs);
    }
  }
}

function getLeaderRoad() {
  let leader = null;
  for (const road of ROADS) {
    const roadState = state.roads[road.id];
    if (!leader || roadState.score > leader.score) {
      leader = roadState;
    }
  }
  return leader;
}

function updateDecisionReason() {
  if (!decisionReasonEl) {
    return;
  }

  const currentRoad = state.currentGreenRoadId ? state.roads[state.currentGreenRoadId] : null;
  const nextRoad = state.nextGreenRoadId ? state.roads[state.nextGreenRoadId] : null;
  const leader = getLeaderRoad();
  const scenario = SCENARIOS[state.scenarioIndex];

  if (!currentRoad) {
    decisionReasonEl.textContent =
      `No road is currently green because every road has zero score. ${scenario.description}`;
    return;
  }

  let message =
    `${currentRoad.name} is green because this demo follows road-by-road rotation. ` +
    `Its current score is ${currentRoad.score}, so its green time is ${currentRoad.greenSeconds}s. `;

  if (leader && leader.id !== currentRoad.id) {
    message += `${leader.name} currently has the highest score (${leader.score}), but score controls green duration, not road order. `;
  } else {
    message += `It also has the highest current score in this scenario. `;
  }

  if (nextRoad) {
    message += `${nextRoad.name} is next because it is the next active road in sequence with non-zero traffic. `;
  } else {
    message += `The next road has not been locked yet or the remaining roads currently have zero traffic. `;
  }

  message += scenario.description;
  decisionReasonEl.textContent = message;
}

function buildRoadCards() {
  roadCardsEl.innerHTML = ROADS.map((road) => {
    return `
      <article class="road-card" id="road-card-${road.id}">
        <div class="road-top">
          <h3>${road.name}</h3>
          <div class="badge red" id="badge-${road.id}">Red</div>
        </div>
        <div class="stats-line">
          <span>Score</span>
          <strong id="score-${road.id}">0</strong>
        </div>
        <div class="stats-line">
          <span>Suggested green</span>
          <strong id="green-${road.id}">0s</strong>
        </div>
        <div class="counts">
          <div class="count-box">
            <div class="type">Bike</div>
            <div class="num" id="bike-${road.id}">0</div>
          </div>
          <div class="count-box">
            <div class="type">Car</div>
            <div class="num" id="car-${road.id}">0</div>
          </div>
          <div class="count-box">
            <div class="type">Truck</div>
            <div class="num" id="truck-${road.id}">0</div>
          </div>
        </div>
      </article>
    `;
  }).join("");
}

function updateSummary(nowMs) {
  const currentRoad = state.currentGreenRoadId ? state.roads[state.currentGreenRoadId] : null;
  const nextRoad = state.nextGreenRoadId ? state.roads[state.nextGreenRoadId] : null;
  const remaining = currentRoad ? Math.max(0, Math.ceil((state.currentGreenEndsMs - nowMs) / 1000)) : 0;

  currentGreenEl.textContent = currentRoad ? currentRoad.name : "Waiting";
  countdownEl.textContent = currentRoad ? `${remaining}s` : "0s";
  nextRoadEl.textContent = nextRoad ? nextRoad.name : "Waiting";
  scenarioLabelEl.textContent = SCENARIOS[state.scenarioIndex].name;
  if (modePillEl) {
    modePillEl.textContent = state.autoPlay ? "Auto changing every 8s" : "Manual scenario mode";
  }
}

function updateRoadCards() {
  for (const road of ROADS) {
    const roadState = state.roads[road.id];
    document.getElementById(`bike-${road.id}`).textContent = roadState.counts.bike;
    document.getElementById(`car-${road.id}`).textContent = roadState.counts.car;
    document.getElementById(`truck-${road.id}`).textContent = roadState.counts.truck;
    document.getElementById(`score-${road.id}`).textContent = roadState.score;
    document.getElementById(`green-${road.id}`).textContent = `${roadState.greenSeconds}s`;

    const card = document.getElementById(`road-card-${road.id}`);
    const badge = document.getElementById(`badge-${road.id}`);
    card.classList.remove("active", "next");
    badge.className = "badge red";
    badge.textContent = "Red";

    if (state.currentGreenRoadId === road.id) {
      card.classList.add("active");
      badge.className = "badge green";
      badge.textContent = "Green";
    } else if (state.nextGreenRoadId === road.id) {
      card.classList.add("next");
      badge.textContent = "Next";
    }
  }
}

function updateSignals() {
  for (const road of ROADS) {
    const signal = document.getElementById(`signal-${road.id}`);
    signal.className = `signal ${road.direction}`;
    if (state.currentGreenRoadId === road.id) {
      signal.classList.add("green");
    } else {
      signal.classList.add("red");
    }
    if (state.nextGreenRoadId === road.id) {
      signal.classList.add("next");
    }
  }
}

function getSceneScale() {
  return scene.clientWidth / BASE_SCENE_SIZE;
}

function getVehiclePosition(road, laneIndex, queueIndex, nowMs) {
  const isGreen = state.currentGreenRoadId === road.id;
  const elapsedMs = isGreen ? nowMs - state.currentGreenStartMs : 0;
  const distance = isGreen
    ? Math.min(950, elapsedMs * TRAFFIC_SPEED - queueIndex * QUEUE_SPACING)
    : -queueIndex * QUEUE_SPACING;
  const scale = getSceneScale();
  const center = BASE_CENTER * scale;
  const intersectionHalf = BASE_INTERSECTION_HALF * scale;

  if (road.direction === "north") {
    const x = (laneIndex === 0 ? BASE_CENTER - 52 : BASE_CENTER - 8) * scale;
    const y = center - intersectionHalf - 38 * scale + distance * scale;
    return { x, y, angle: 90, scale };
  }

  if (road.direction === "south") {
    const x = (laneIndex === 0 ? BASE_CENTER + 8 : BASE_CENTER + 52) * scale;
    const y = center + intersectionHalf + 38 * scale - distance * scale;
    return { x, y, angle: -90, scale };
  }

  if (road.direction === "east") {
    const x = center + intersectionHalf + 38 * scale - distance * scale;
    const y = (laneIndex === 0 ? BASE_CENTER - 52 : BASE_CENTER - 8) * scale;
    return { x, y, angle: 180, scale };
  }

  const x = center - intersectionHalf - 38 * scale + distance * scale;
  const y = (laneIndex === 0 ? BASE_CENTER + 8 : BASE_CENTER + 52) * scale;
  return { x, y, angle: 0, scale };
}

function shouldRenderVehicle(position) {
  const sceneSize = scene.clientWidth;
  const margin = HIDE_MARGIN * position.scale;
  return (
    position.x > -margin &&
    position.x < sceneSize + margin &&
    position.y > -margin &&
    position.y < sceneSize + margin
  );
}

function renderVehicles(nowMs) {
  let markup = "";

  for (const road of ROADS) {
    const roadState = state.roads[road.id];
    roadState.visuals.forEach((type, index) => {
      const laneIndex = index % 2;
      const queueIndex = Math.floor(index / 2);
      const position = getVehiclePosition(road, laneIndex, queueIndex, nowMs);

      if (!shouldRenderVehicle(position)) {
        return;
      }

      markup += `
        <div class="vehicle ${type}" style="left:${position.x}px; top:${position.y}px; transform: translate(-50%, -50%) rotate(${position.angle}deg) scale(${position.scale});">
          <div class="vehicle-body"></div>
          <div class="wheel front"></div>
          <div class="wheel rear"></div>
        </div>
      `;
    });
  }

  vehiclesLayer.innerHTML = markup;
}

function render(nowMs) {
  updateController(nowMs);
  updateSummary(nowMs);
  updateDecisionReason();
  updateRoadCards();
  updateSignals();
  renderVehicles(nowMs);
}

function bindControls() {
  if (togglePlayBtn) {
    togglePlayBtn.addEventListener("click", () => {
      state.autoPlay = !state.autoPlay;
      togglePlayBtn.textContent = state.autoPlay ? "Pause Auto Play" : "Resume Auto Play";
      if (state.autoPlay) {
        state.startedAt = performance.now() - state.scenarioIndex * SCENARIO_MS;
      }
      render(performance.now());
    });
  }

  if (nextScenarioBtn) {
    nextScenarioBtn.addEventListener("click", () => {
      state.autoPlay = false;
      if (togglePlayBtn) {
        togglePlayBtn.textContent = "Resume Auto Play";
      }
      const nextIndex = (state.scenarioIndex + 1) % SCENARIOS.length;
      setScenario(nextIndex, performance.now(), true);
      render(performance.now());
    });
  }
}

function init() {
  if (!scene || !vehiclesLayer || !currentGreenEl || !countdownEl || !nextRoadEl || !scenarioLabelEl || !roadCardsEl) {
    return;
  }

  buildRoadCards();
  bindControls();
  setScenario(0, performance.now(), true);
  render(performance.now());

  if (renderTimer !== null) {
    window.clearInterval(renderTimer);
  }
  renderTimer = window.setInterval(() => {
    render(performance.now());
  }, 1000 / 30);
}

window.addEventListener("load", init, { once: true });
