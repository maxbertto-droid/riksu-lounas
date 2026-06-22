const restaurants = JSON.parse(document.getElementById("restaurant-data").textContent);
const initialLunchData = JSON.parse(document.getElementById("initial-lunch-data").textContent);
const decideButton = document.getElementById("decide-button");
const wheelPanel = document.getElementById("wheel-panel");
const wheelCanvas = document.getElementById("wheel-canvas");
const wheelResult = document.getElementById("wheel-result");
const motivationButton = document.getElementById("motivation-button");
const motivationPanel = document.getElementById("motivation-panel");
const motivationText = document.getElementById("motivation-text");
const refreshForm = document.getElementById("refresh-form");
const prevDayButton = document.getElementById("prev-day-button");
const nextDayButton = document.getElementById("next-day-button");
const selectedDateLabel = document.getElementById("selected-date-label");
const updatedValue = document.getElementById("updated-value");
const lunchGrid = document.getElementById("lunch-grid");

const ctx = wheelCanvas.getContext("2d");
let rotation = 0;
let isSpinning = false;
let selectedDate = selectedDateLabel.dataset.date;
const weekStartIso = selectedDateLabel.dataset.minDate;
const weekEndIso = selectedDateLabel.dataset.maxDate;

function drawWheel(angle = 0) {
  const size = wheelCanvas.width;
  const center = size / 2;
  const radius = center - 18;
  const segment = (Math.PI * 2) / restaurants.length;

  ctx.clearRect(0, 0, size, size);
  ctx.save();
  ctx.translate(center, center);
  ctx.rotate(angle);

  restaurants.forEach((name, index) => {
    const start = index * segment;
    const end = start + segment;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, radius, start, end);
    ctx.closePath();
    ctx.fillStyle = index % 2 === 0 ? "#d71920" : "#ff6268";
    ctx.fill();

    ctx.save();
    ctx.rotate(start + segment / 2);
    ctx.textAlign = "right";
    ctx.fillStyle = "white";
    ctx.font = "700 15px Inter, sans-serif";
    ctx.fillText(shortenName(name), radius - 18, 5);
    ctx.restore();
  });

  ctx.beginPath();
  ctx.arc(0, 0, 58, 0, Math.PI * 2);
  ctx.fillStyle = "white";
  ctx.fill();
  ctx.fillStyle = "#a80f17";
  ctx.font = "800 18px Inter, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("Riksu", 0, -4);
  ctx.fillText("Lounas", 0, 18);
  ctx.restore();
}

function shortenName(name) {
  return name.length > 18 ? `${name.slice(0, 17)}…` : name;
}

function easeOutCubic(value) {
  return 1 - Math.pow(1 - value, 3);
}

function spinWheel() {
  if (isSpinning || restaurants.length === 0) return;

  isSpinning = true;
  wheelPanel.classList.add("visible");
  wheelResult.textContent = "Pyöritetään...";

  const winnerIndex = Math.floor(Math.random() * restaurants.length);
  const segment = (Math.PI * 2) / restaurants.length;
  const fullTurns = 6 + Math.floor(Math.random() * 4);
  const target = Math.PI * 1.5 - (winnerIndex + 0.5) * segment + fullTurns * Math.PI * 2;
  const startRotation = rotation;
  const delta = target - startRotation;
  const duration = 3600;
  const startedAt = performance.now();

  function animate(now) {
    const progress = Math.min((now - startedAt) / duration, 1);
    rotation = startRotation + delta * easeOutCubic(progress);
    drawWheel(rotation);

    if (progress < 1) {
      requestAnimationFrame(animate);
      return;
    }

    rotation = rotation % (Math.PI * 2);
    isSpinning = false;
    wheelResult.textContent = `Tänään mennään: ${restaurants[winnerIndex]}`;
  }

  requestAnimationFrame(animate);
}

async function showMotivation() {
  motivationPanel.classList.add("visible");
  motivationText.textContent = "Haetaan päivän motivaatiota...";
  try {
    const response = await fetch("/api/motivation");
    if (!response.ok) throw new Error("Motivaation haku epäonnistui");
    const data = await response.json();
    motivationText.textContent = data.text;
  } catch (error) {
    motivationText.textContent = "Nyt mennään!";
  }
}

async function refreshLunches(event) {
  event.preventDefault();
  const button = refreshForm.querySelector("button");
  button.disabled = true;
  button.textContent = "Päivitetään...";
  try {
    const response = await fetch(`/api/refresh?date=${encodeURIComponent(selectedDate)}`, { method: "POST" });
    if (!response.ok) throw new Error("Päivitys epäonnistui");
    const data = await response.json();
    renderLunches(data);
    button.disabled = false;
    button.textContent = "Päivitä nyt";
  } catch (error) {
    button.disabled = false;
    button.textContent = "Päivitys epäonnistui";
    setTimeout(() => {
      button.textContent = "Päivitä nyt";
    }, 2400);
  }
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatRating(value) {
  return Number(value).toFixed(1).replace(".", ",");
}

function formatUpdated(value) {
  if (!value) return "Ei vielä päivitystä";
  const date = new Date(value);
  const formatter = new Intl.DateTimeFormat("fi-FI", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
  return formatter.format(date).replace("klo", "klo");
}

function parseIsoDate(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function toIsoDate(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function clampToCurrentWorkweek(date) {
  const minDate = parseIsoDate(weekStartIso);
  const maxDate = parseIsoDate(weekEndIso);

  if (date < minDate) return minDate;
  if (date > maxDate) return maxDate;

  const weekday = date.getDay();
  if (weekday === 0 || weekday === 6) return maxDate;

  return date;
}

function compareIsoDates(a, b) {
  return parseIsoDate(a).getTime() - parseIsoDate(b).getTime();
}

function updateDateButtons() {
  prevDayButton.disabled = compareIsoDates(selectedDate, weekStartIso) <= 0;
  nextDayButton.disabled = compareIsoDates(selectedDate, weekEndIso) >= 0;
}

function formatDateLabel(isoDate) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  const target = parseIsoDate(isoDate);
  const diffDays = Math.round((target - today) / 86400000);
  const datePart = new Intl.DateTimeFormat("fi-FI", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(target);

  if (diffDays === 0) return `Tänään ${datePart}`;
  if (diffDays === 1) return `Huomenna ${datePart}`;
  if (diffDays === -1) return `Eilen ${datePart}`;

  const weekdays = ["Sunnuntaina", "Maanantaina", "Tiistaina", "Keskiviikkona", "Torstaina", "Perjantaina", "Lauantaina"];
  return `${weekdays[target.getDay()]} ${datePart}`;
}

function renderLunches(data) {
  selectedDate = toIsoDate(clampToCurrentWorkweek(parseIsoDate(data.date)));
  selectedDateLabel.dataset.date = selectedDate;
  selectedDateLabel.textContent = formatDateLabel(selectedDate);
  updatedValue.textContent = formatUpdated(data.updated_at);
  lunchGrid.innerHTML = data.lunches.map(renderLunchCard).join("");
  updateDateButtons();
}

function renderLunchCard(lunch) {
  const rating = lunch.google_rating && lunch.google_review_count
    ? `<div class="google-rating" aria-label="Google-arvio ${escapeHtml(lunch.google_rating)} tähteä, ${escapeHtml(lunch.google_review_count)} arvostelua">
        <span class="rating-stars">★</span>
        <span>${formatRating(lunch.google_rating)}</span>
        <span class="review-count">(${escapeHtml(lunch.google_review_count)})</span>
      </div>`
    : "";

  const price = lunch.price ? `<p class="price">${escapeHtml(lunch.price)}</p>` : "";
  const image = lunch.image_url
    ? `<a class="menu-image-link" href="${escapeHtml(lunch.source_url || lunch.image_url)}" target="_blank" rel="noopener noreferrer">
        <img class="menu-image" src="${escapeHtml(lunch.image_url)}" alt="${escapeHtml(lunch.name)} lounaslista">
      </a>`
    : "";
  const items = lunch.items && lunch.items.length
    ? `<ul class="menu-list">${lunch.items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`
    : (!lunch.image_url ? `<p class="empty-state">Katso lähde</p>` : "");
  const note = lunch.message && !lunch.image_url ? `<p class="card-note">${escapeHtml(lunch.message)}</p>` : "";
  const source = lunch.source_url ? `<a href="${escapeHtml(lunch.source_url)}" target="_blank" rel="noopener noreferrer">Avaa lähde</a>` : "";

  return `<article class="lunch-card status-${escapeHtml(lunch.status)}">
    <div class="card-topline">
      <h3>${escapeHtml(lunch.name)}</h3>
      ${rating}
    </div>
    ${price}
    ${image}
    ${items}
    ${note}
    <div class="card-footer">${source}</div>
  </article>`;
}

async function changeDate(deltaDays) {
  const current = parseIsoDate(selectedDate);
  current.setDate(current.getDate() + deltaDays);
  const isoDate = toIsoDate(clampToCurrentWorkweek(current));

  if (isoDate === selectedDate) {
    updateDateButtons();
    return;
  }

  selectedDateLabel.textContent = "Haetaan...";
  lunchGrid.classList.add("loading");
  try {
    const response = await fetch(`/api/lunches?date=${encodeURIComponent(isoDate)}`);
    if (!response.ok) throw new Error("Päivän haku epäonnistui");
    const data = await response.json();
    renderLunches(data);
  } catch (error) {
    selectedDateLabel.textContent = formatDateLabel(selectedDate);
    updateDateButtons();
  } finally {
    lunchGrid.classList.remove("loading");
  }
}

decideButton.addEventListener("click", spinWheel);
motivationButton.addEventListener("click", showMotivation);
refreshForm.addEventListener("submit", refreshLunches);
prevDayButton.addEventListener("click", () => changeDate(-1));
nextDayButton.addEventListener("click", () => changeDate(1));
if (window.location.search) {
  window.history.replaceState({}, "", window.location.pathname);
}
renderLunches(initialLunchData);
drawWheel(rotation);
