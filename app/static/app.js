const restaurants = JSON.parse(document.getElementById("restaurant-data").textContent);
const decideButton = document.getElementById("decide-button");
const wheelPanel = document.getElementById("wheel-panel");
const wheelCanvas = document.getElementById("wheel-canvas");
const wheelResult = document.getElementById("wheel-result");
const motivationButton = document.getElementById("motivation-button");
const motivationPanel = document.getElementById("motivation-panel");
const motivationText = document.getElementById("motivation-text");
const refreshForm = document.getElementById("refresh-form");

const ctx = wheelCanvas.getContext("2d");
let rotation = 0;
let isSpinning = false;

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
    motivationText.textContent = "Tänään riittää, että aloitat.";
  }
}

async function refreshLunches(event) {
  event.preventDefault();
  const button = refreshForm.querySelector("button");
  button.disabled = true;
  button.textContent = "Päivitetään...";
  try {
    const response = await fetch("/api/refresh", { method: "POST" });
    if (!response.ok) throw new Error("Päivitys epäonnistui");
    window.location.reload();
  } catch (error) {
    button.disabled = false;
    button.textContent = "Päivitys epäonnistui";
    setTimeout(() => {
      button.textContent = "Päivitä nyt";
    }, 2400);
  }
}

decideButton.addEventListener("click", spinWheel);
motivationButton.addEventListener("click", showMotivation);
refreshForm.addEventListener("submit", refreshLunches);
drawWheel(rotation);
