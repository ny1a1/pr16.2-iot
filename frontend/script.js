let token = null;
let role = null;
let pumpState = "OFF";
let fanState = "OFF";
let lightsState = "OFF";

async function login(username, password) {
  let res = await fetch("http://localhost:5000/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password })
  });
  let data = await res.json();
  token = data.access_token;

  let payload = JSON.parse(atob(token.split(".")[1]));
  role = payload.role;

  if (role === "admin") {
    document.getElementById("actuators").style.display = "block";
  } else {
    document.getElementById("actuators").style.display = "none";
  }
}

async function fetchData() {
  let res = await fetch("http://localhost:5000/telemetry", {
    headers: { "Authorization": "Bearer " + token }
  });
  let data = await res.json();
  return {
    moisture: data.map(d => d[1]),
    co2: data.map(d => d[5])
  };
}

async function renderCharts() {
  let {moisture, co2} = await fetchData();
  new Chart(document.getElementById("moistureChart"), {
    type: "line",
    data: {
      labels: moisture.map((_, i) => i),
      datasets: [
        { 
          label: "Soil Moisture", 
          data: moisture, 
          borderColor: "blue", 
          fill: false 
        },
        { 
          label: "CO2 ppm",
          data: co2, 
          borderColor: "green", 
          fill: false 
        }
      ]
    },
    options: {
      responsive: true,
      plugins: {
        title: {
          display: true,
          text: "Soil Moisture & CO2 Trends"
        }
      }
    }
  });
}

async function fetchPrediction() {
  let res = await fetch("http://localhost:5000/predict");
  let data = await res.json();
  document.getElementById("yield").innerText = 
    data.predicted_yield ? data.predicted_yield.toFixed(2) : data.error;
}

function updateButtons() {
  document.getElementById("pumpBtn").innerText = "Pump " + pumpState;
  document.getElementById("fanBtn").innerText = "Fan " + fanState;
  document.getElementById("lightsBtn").innerText = "Lights " + lightsState;
}


async function toggleActuator(actuator) {
  if (!token) {
    alert("You must login first!");
    return;
  }

  if (actuator === "pump") {
    pumpState = pumpState === "ON" ? "OFF" : "ON";
  } else if (actuator === "fan") {
    fanState = fanState === "ON" ? "OFF" : "ON";
  } else if (actuator === "lights") {
    lightsState = lightsState === "ON" ? "OFF" : "ON";
  }

  let res = await fetch("http://localhost:5000/actuators", {
    method: "POST",
    headers: { 
      "Content-Type": "application/json",
      "Authorization": "Bearer " + token
    },
    body: JSON.stringify({ pump: pumpState, fan: fanState, lights: lightsState })
  });

  let data = await res.json();
  if (!data.error) {
    alert(`Actuators updated: Pump=${data.pump}, Fan=${data.fan}, Lights=${data.lights}`);
    updateButtons();
  }
}

async function fetchActuatorStates() {
  let res = await fetch("http://localhost:5000/actuators", {
    headers: { "Authorization": "Bearer " + token }
  });
  let data = await res.json();
  pumpState = data.pump;
  fanState = data.fan;
  lightsState = data.lights;
  updateButtons();
}

async function init() {
  await login("admin", "admin");
  await fetchActuatorStates();
  await renderCharts();
  await fetchPrediction();
}

init();