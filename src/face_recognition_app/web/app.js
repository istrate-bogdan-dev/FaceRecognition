const startButton = document.querySelector("#startButton");
const stopButton = document.querySelector("#stopButton");
const exitButton = document.querySelector("#exitButton");
const statusBadge = document.querySelector("#statusBadge");
const liveIndicator = document.querySelector("#liveIndicator");
const videoFeed = document.querySelector("#videoFeed");
const emptyState = document.querySelector("#emptyState");
const message = document.querySelector("#message");
const knownFaces = document.querySelector("#knownFaces");
const warnings = document.querySelector("#warnings");
const cameraIndex = document.querySelector("#cameraIndex");
const tolerance = document.querySelector("#tolerance");
const toleranceValue = document.querySelector("#toleranceValue");
const metricTolerance = document.querySelector("#metricTolerance");
const detectionModel = document.querySelector("#detectionModel");
const cameraState = document.querySelector("#cameraState");
const knownFaceCount = document.querySelector("#knownFaceCount");
const modelState = document.querySelector("#modelState");
let streamStatusTimer = null;

function setRunning(isRunning) {
  statusBadge.textContent = isRunning ? "Running" : "Stopped";
  liveIndicator.textContent = isRunning ? "Live" : "Idle";
  cameraState.textContent = isRunning ? "Online" : "Offline";
  statusBadge.classList.toggle("running", isRunning);
  liveIndicator.classList.toggle("running", isRunning);
  statusBadge.classList.remove("error");
  videoFeed.style.display = isRunning ? "block" : "none";
  emptyState.style.display = isRunning ? "none" : "flex";
  startButton.disabled = isRunning;
  stopButton.disabled = !isRunning;
}

function setError(text) {
  statusBadge.textContent = "Error";
  statusBadge.classList.remove("running");
  statusBadge.classList.add("error");
  liveIndicator.textContent = "Idle";
  liveIndicator.classList.remove("running");
  cameraState.textContent = "Error";
  setMessage(text);
}

function setMessage(text) {
  message.textContent = text;
}

function updateSettingMetrics() {
  toleranceValue.textContent = Number(tolerance.value).toFixed(2);
  metricTolerance.textContent = Number(tolerance.value).toFixed(2);
  modelState.textContent = detectionModel.value.toUpperCase();
}

function startStreamStatusPolling() {
  clearInterval(streamStatusTimer);
  streamStatusTimer = setInterval(checkStreamStatus, 2000);
}

function stopStreamStatusPolling() {
  clearInterval(streamStatusTimer);
  streamStatusTimer = null;
}

async function loadHealth() {
  const response = await fetch("/api/health");
  const data = await response.json();
  knownFaceCount.textContent = data.knownFaceCount ?? 0;
  setRunning(Boolean(data.cameraRunning));
  if (data.streamError) {
    setError(data.streamError);
  }
}

async function checkStreamStatus() {
  try {
    const response = await fetch("/api/stream-status");
    const data = await response.json();

    if (data.streamError) {
      videoFeed.removeAttribute("src");
      setRunning(false);
      stopStreamStatusPolling();
      setError(data.streamError);
      return;
    }

    if (!data.cameraRunning && statusBadge.classList.contains("running")) {
      videoFeed.removeAttribute("src");
      setRunning(false);
      stopStreamStatusPolling();
      setError("The webcam stream stopped unexpectedly.");
    }
  } catch {
    videoFeed.removeAttribute("src");
    setRunning(false);
    stopStreamStatusPolling();
    setError("Could not read the local stream status.");
  }
}

async function loadKnownFaces() {
  const response = await fetch("/api/known-faces");
  const data = await response.json();

  knownFaces.innerHTML = "";
  warnings.innerHTML = "";
  knownFaceCount.textContent = data.names?.length || 0;

  if (!data.names || data.names.length === 0) {
    const item = document.createElement("li");
    item.textContent = "No known faces loaded.";
    knownFaces.appendChild(item);
  } else {
    for (const name of data.names) {
      const item = document.createElement("li");
      item.textContent = name;
      knownFaces.appendChild(item);
    }
  }

  for (const warning of data.warnings || []) {
    const item = document.createElement("li");
    item.textContent = `${warning.fileName}: ${warning.message}`;
    warnings.appendChild(item);
  }
}

async function startCamera() {
  setMessage("Opening local webcam...");

  try {
    const response = await fetch(`/api/start?camera_index=${cameraIndex.value}`, {
      method: "POST",
    });
    const data = await response.json();

    if (!response.ok) {
      setRunning(false);
      setError(data.message || "Could not start the webcam.");
      return;
    }

    const params = new URLSearchParams({
      tolerance: tolerance.value,
      detection_model: detectionModel.value,
      t: Date.now().toString(),
    });

    videoFeed.src = `/video-feed?${params.toString()}`;
    setRunning(true);
    startStreamStatusPolling();
    setMessage(data.message || "Live recognition is running.");
  } catch {
    setRunning(false);
    setError("Could not reach the local recognition server.");
  }
}

async function stopCamera() {
  try {
    await fetch("/api/stop", { method: "POST" });
  } finally {
    videoFeed.removeAttribute("src");
    setRunning(false);
    stopStreamStatusPolling();
    setMessage("Camera stopped.");
  }
}

async function exitApp() {
  exitButton.disabled = true;
  setMessage("Closing local application...");
  videoFeed.removeAttribute("src");
  stopStreamStatusPolling();

  try {
    await fetch("/api/stop", { method: "POST" });
  } catch {
    // The camera may already be stopped; shutdown should continue anyway.
  }

  try {
    const body = new Blob([], { type: "text/plain" });
    if (!navigator.sendBeacon || !navigator.sendBeacon("/api/shutdown", body)) {
      await fetch("/api/shutdown", { method: "POST", keepalive: true });
    }
  } catch {
    // The request can fail if the server closes before the browser receives it.
  } finally {
    setRunning(false);
    setMessage("Application closed. You can close this browser tab.");
  }
}

videoFeed.addEventListener("error", () => {
  if (statusBadge.classList.contains("running")) {
    setRunning(false);
    stopStreamStatusPolling();
    setError("The video stream stopped unexpectedly.");
  }
});

tolerance.addEventListener("input", updateSettingMetrics);
detectionModel.addEventListener("change", updateSettingMetrics);
startButton.addEventListener("click", startCamera);
stopButton.addEventListener("click", stopCamera);
exitButton.addEventListener("click", exitApp);

updateSettingMetrics();
setRunning(false);
Promise.all([loadHealth(), loadKnownFaces()]).catch(() => {
  setError("Could not load application state.");
});
