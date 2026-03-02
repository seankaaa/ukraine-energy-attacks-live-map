const START_DATE = "2022-02-24";

const state = {
  map: null,
  markers: null,
  regions: [],
  events: [],
};

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

function formatNumber(value) {
  return new Intl.NumberFormat("en-US").format(value || 0);
}

function qs(selector) {
  return document.querySelector(selector);
}

function eventColor(eventDate) {
  const year = Number((eventDate || "").slice(0, 4));
  if (year >= 2025) return "#a3271f";
  if (year >= 2024) return "#e0561f";
  if (year >= 2023) return "#0f6c8a";
  return "#2d8f5f";
}

function setSystemMessage(msg) {
  qs("#systemMsg").textContent = msg;
}

async function requestJSON(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

function initMap() {
  state.map = L.map("map", {
    zoomControl: true,
    minZoom: 5,
  }).setView([49.0, 31.3], 6);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(state.map);

  state.markers = L.layerGroup().addTo(state.map);
}

function renderMarkers(events) {
  state.markers.clearLayers();

  const latlngs = [];
  events.forEach((event) => {
    const lat = Number(event.latitude);
    const lon = Number(event.longitude);
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;

    const marker = L.circleMarker([lat, lon], {
      radius: 5,
      color: eventColor(event.event_date),
      weight: 1,
      fillOpacity: 0.72,
    });

    marker.bindPopup(`
      <strong>${event.location || "Unknown location"}</strong><br />
      ${event.admin1 || ""}<br />
      <em>${event.event_date || ""}</em><br />
      ${event.sub_event_type || event.event_type || ""}<br />
      Fatalities: ${event.fatalities ?? 0}
    `);

    marker.addTo(state.markers);
    latlngs.push([lat, lon]);
  });

  if (latlngs.length > 0) {
    const bounds = L.latLngBounds(latlngs);
    state.map.fitBounds(bounds.pad(0.12));
  }
}

function renderRegionOptions(regions) {
  const select = qs("#regionSelect");
  const existing = select.value;

  select.innerHTML = `<option value="">All regions</option>`;
  regions.forEach((region) => {
    const option = document.createElement("option");
    option.value = region;
    option.textContent = region;
    select.appendChild(option);
  });

  if (regions.includes(existing)) {
    select.value = existing;
  }
}

function renderEventsList(events) {
  const container = qs("#eventsList");
  container.innerHTML = "";

  const recent = [...events].sort((a, b) => (a.event_date < b.event_date ? 1 : -1)).slice(0, 25);
  if (recent.length === 0) {
    container.innerHTML = `<div class="event-row">No events in selected filter window.</div>`;
    return;
  }

  recent.forEach((event) => {
    const row = document.createElement("article");
    row.className = "event-row";
    row.innerHTML = `
      <p class="event-meta">${event.event_date || ""} | ${event.admin1 || "Unknown region"}</p>
      <h3 class="event-title">${event.location || "Unknown location"}</h3>
      <p class="event-meta">${event.sub_event_type || event.event_type || ""}</p>
    `;
    container.appendChild(row);
  });
}

function renderTrendBars(monthlyCounts) {
  const container = qs("#trendBars");
  container.innerHTML = "";

  if (!monthlyCounts || monthlyCounts.length === 0) {
    container.textContent = "No monthly data for current filters.";
    return;
  }

  const maxCount = Math.max(...monthlyCounts.map((item) => item.count), 1);
  monthlyCounts.forEach((item) => {
    const width = (item.count / maxCount) * 100;
    const row = document.createElement("div");
    row.className = "trend-item";
    row.innerHTML = `
      <span>${item.month}</span>
      <div class="trend-track"><div class="trend-fill" style="width:${width}%"></div></div>
      <span>${item.count}</span>
    `;
    container.appendChild(row);
  });
}

function renderSummary(summary) {
  qs("#statEvents").textContent = formatNumber(summary.total_events || 0);
  qs("#statFatalities").textContent = formatNumber(summary.total_fatalities || 0);
  qs("#statFirst").textContent = summary.first_event || "-";
  qs("#statLast").textContent = summary.last_event || "-";

  qs("#sourceBadge").textContent = `Source: ${summary.source || "unknown"}`;
  qs("#refreshStamp").textContent = `Last refresh: ${summary.last_refresh || "-"}`;

  renderTrendBars(summary.monthly_counts || []);
}

function buildQuery() {
  const from = qs("#fromDate").value;
  const to = qs("#toDate").value;
  const admin1 = qs("#regionSelect").value;
  const q = qs("#queryInput").value.trim();

  const params = new URLSearchParams();
  if (from) params.set("from", from);
  if (to) params.set("to", to);
  if (admin1) params.set("admin1", admin1);
  if (q) params.set("q", q);
  return params.toString();
}

async function loadEventsAndSummary() {
  const query = buildQuery();
  const eventsUrl = query ? `/api/events?${query}` : "/api/events";
  const summaryUrl = query ? `/api/summary?${query}` : "/api/summary";

  setSystemMessage("Loading data...");
  const [eventsPayload, summaryPayload] = await Promise.all([
    requestJSON(eventsUrl),
    requestJSON(summaryUrl),
  ]);

  state.events = eventsPayload.events || [];
  state.regions = eventsPayload.available_regions || [];

  renderRegionOptions(state.regions);
  renderMarkers(state.events);
  renderEventsList(state.events);
  renderSummary(summaryPayload);

  setSystemMessage(`Loaded ${state.events.length} events`);
}

async function refreshData() {
  setSystemMessage("Refreshing from source...");
  try {
    const payload = await requestJSON("/api/refresh", { method: "POST" });
    await loadEventsAndSummary();
    if (payload.error) {
      setSystemMessage(`Refresh done with fallback: ${payload.error}`);
    } else {
      setSystemMessage(`Refresh complete (${payload.source})`);
    }
  } catch (error) {
    setSystemMessage(`Refresh failed: ${error.message}`);
  }
}

function setDefaultDates() {
  qs("#fromDate").value = START_DATE;
  qs("#toDate").value = todayISO();
}

function wireEvents() {
  qs("#applyFilters").addEventListener("click", () => {
    loadEventsAndSummary().catch((error) => setSystemMessage(error.message));
  });

  qs("#refreshData").addEventListener("click", () => {
    refreshData().catch((error) => setSystemMessage(error.message));
  });
}

async function init() {
  initMap();
  setDefaultDates();
  wireEvents();

  try {
    await loadEventsAndSummary();
  } catch (error) {
    setSystemMessage(`Initial load failed: ${error.message}`);
  }
}

window.addEventListener("DOMContentLoaded", init);
