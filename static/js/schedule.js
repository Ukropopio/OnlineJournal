// UI-only weekly calendar for /schedule. Week navigation runs entirely in the browser:
// nothing is loaded from or saved to the server (there is no schedule API yet).
const MONTHS = ["jan.", "feb.", "mar.", "apr.", "may", "jun.", "jul.", "aug.", "sep.", "oct.", "nov.", "dec."];
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
const DAY_MS = 24 * 60 * 60 * 1000;

const rangeLabel = document.getElementById("calendarRange");
const headerCells = document.querySelectorAll("#calendarGrid th[data-day]");
const prevBtn = document.getElementById("prevWeekBtn");
const nextBtn = document.getElementById("nextWeekBtn");

function startOfWeek(date) {
  const d = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  const sinceMonday = (d.getDay() + 6) % 7;
  d.setDate(d.getDate() - sinceMonday);
  return d;
}

function addDays(date, days) {
  const d = new Date(date);
  d.setDate(d.getDate() + days);
  return d;
}

function sameDay(a, b) {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

function formatShort(date) {
  return `${date.getDate()} ${MONTHS[date.getMonth()]}`;
}

let weekStart = startOfWeek(new Date());

function render() {
  const weekEnd = addDays(weekStart, 6);
  rangeLabel.textContent = `${formatShort(weekStart)} - ${formatShort(weekEnd)}`;

  const today = new Date();
  headerCells.forEach((cell, index) => {
    const day = addDays(weekStart, index);
    cell.querySelector(".calendar__dow").textContent = WEEKDAYS[index];
    cell.querySelector(".calendar__date").textContent = day.getDate();
    cell.classList.toggle("is-today", sameDay(day, today));
  });
}

prevBtn.addEventListener("click", () => {
  weekStart = addDays(weekStart, -7);
  render();
});

nextBtn.addEventListener("click", () => {
  weekStart = addDays(weekStart, 7);
  render();
});

render();
