const state = {
  devices: [],
  alerts: [],
  selectedDeviceId: null,
};

const connectionState = document.querySelector("#connectionState");
const deviceCount = document.querySelector("#deviceCount");
const alertCount = document.querySelector("#alertCount");
const deviceGrid = document.querySelector("#deviceGrid");
const alertList = document.querySelector("#alertList");
const selectedDeviceTitle = document.querySelector("#selectedDeviceTitle");
const selectedDeviceMeta = document.querySelector("#selectedDeviceMeta");
const refreshButton = document.querySelector("#refreshButton");
const trendChart = document.querySelector("#trendChart");

refreshButton.addEventListener("click", refresh);

function setConnection(connected) {
  connectionState.textContent = connected ? "Live" : "Polling";
  connectionState.className = connected ? "pill pill-ok" : "pill pill-warn";
}

async function refresh() {
  const [devices, alerts] = await Promise.all([
    fetch("/api/devices").then((response) => response.json()),
    fetch("/api/alerts?limit=10").then((response) => response.json()),
  ]);
  update({ devices, alerts });
}

function update(payload) {
  state.devices = payload.devices || [];
  state.alerts = payload.alerts || [];

  if (!state.selectedDeviceId && state.devices.length > 0) {
    state.selectedDeviceId = state.devices[0].device_id;
  }

  if (state.selectedDeviceId && !state.devices.some((item) => item.device_id === state.selectedDeviceId)) {
    state.selectedDeviceId = state.devices[0]?.device_id || null;
  }

  deviceCount.textContent = `${state.devices.length} devices`;
  alertCount.textContent = `${state.alerts.length} alerts`;
  renderDevices();
  renderAlerts();
  renderTrend();
}

function renderDevices() {
  if (state.devices.length === 0) {
    deviceGrid.innerHTML = '<div class="empty">Waiting for telemetry</div>';
    return;
  }

  deviceGrid.innerHTML = state.devices
    .map(
      (device) => `
        <article class="device-card ${device.device_id === state.selectedDeviceId ? "active" : ""}" data-device="${device.device_id}">
          <header>
            <span class="device-name">${device.device_id}</span>
            <span class="status ${device.status}">${device.status}</span>
          </header>
          <div class="readings">
            <div class="reading"><span>Temperature</span><strong>${device.temperature_c.toFixed(1)} C</strong></div>
            <div class="reading"><span>Vibration</span><strong>${device.vibration_g.toFixed(2)} g</strong></div>
            <div class="reading"><span>Current</span><strong>${device.current_a.toFixed(1)} A</strong></div>
            <div class="reading"><span>Speed</span><strong>${device.rpm} rpm</strong></div>
          </div>
        </article>
      `
    )
    .join("");

  document.querySelectorAll(".device-card").forEach((card) => {
    card.addEventListener("click", () => {
      state.selectedDeviceId = card.dataset.device;
      renderDevices();
      renderTrend();
    });
  });
}

function renderAlerts() {
  if (state.alerts.length === 0) {
    alertList.innerHTML = '<div class="empty">No alerts</div>';
    return;
  }

  alertList.innerHTML = state.alerts
    .map(
      (alert) => `
        <article class="alert-item ${alert.severity}">
          <strong>${alert.device_id} - ${alert.code.replaceAll("_", " ")}</strong>
          <p>${alert.message}</p>
          <p class="muted">${new Date(alert.timestamp).toLocaleString()}</p>
        </article>
      `
    )
    .join("");
}

async function renderTrend() {
  const context = trendChart.getContext("2d");
  context.clearRect(0, 0, trendChart.width, trendChart.height);

  if (!state.selectedDeviceId) {
    selectedDeviceTitle.textContent = "Temperature Trend";
    selectedDeviceMeta.textContent = "No device selected";
    drawEmptyChart(context);
    return;
  }

  selectedDeviceTitle.textContent = `${state.selectedDeviceId} Temperature Trend`;
  const history = await fetch(`/api/devices/${state.selectedDeviceId}/history?limit=80`).then((response) =>
    response.json()
  );
  selectedDeviceMeta.textContent = `${history.length} samples`;
  drawTemperatureChart(context, history);
}

function drawEmptyChart(context) {
  context.fillStyle = "#657282";
  context.font = "16px system-ui";
  context.fillText("No data yet", 32, 52);
}

function drawTemperatureChart(context, history) {
  const width = trendChart.width;
  const height = trendChart.height;
  const padding = 34;

  context.strokeStyle = "#d9e0e8";
  context.lineWidth = 1;
  context.beginPath();
  context.moveTo(padding, padding);
  context.lineTo(padding, height - padding);
  context.lineTo(width - padding, height - padding);
  context.stroke();

  if (history.length < 2) {
    drawEmptyChart(context);
    return;
  }

  const values = history.map((item) => item.temperature_c);
  const min = Math.min(...values, 40);
  const max = Math.max(...values, 100);
  const span = max - min || 1;

  context.strokeStyle = "#1f6feb";
  context.lineWidth = 3;
  context.beginPath();
  history.forEach((item, index) => {
    const x = padding + (index / (history.length - 1)) * (width - padding * 2);
    const y = height - padding - ((item.temperature_c - min) / span) * (height - padding * 2);
    if (index === 0) {
      context.moveTo(x, y);
    } else {
      context.lineTo(x, y);
    }
  });
  context.stroke();

  context.fillStyle = "#17202a";
  context.font = "13px system-ui";
  context.fillText(`${max.toFixed(0)} C`, 8, padding + 4);
  context.fillText(`${min.toFixed(0)} C`, 8, height - padding);
}

function connectWebSocket() {
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${window.location.host}/ws/telemetry`);

  socket.addEventListener("open", () => setConnection(true));
  socket.addEventListener("message", (event) => update(JSON.parse(event.data)));
  socket.addEventListener("close", () => {
    setConnection(false);
    setTimeout(connectWebSocket, 2000);
  });
  socket.addEventListener("error", () => {
    setConnection(false);
    socket.close();
  });
}

refresh().catch(() => setConnection(false));
connectWebSocket();
