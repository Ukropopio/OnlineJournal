// Weekly calendar for /schedule, filled from /api/schedule.
import { escapeHtml } from "./utils.js";
import { getWeekLessons, SignedOutError, startOfWeek } from "./schedule-data.js";

const MONTHS = ["jan.", "feb.", "mar.", "apr.", "may", "jun.", "jul.", "aug.", "sep.", "oct.", "nov.", "dec."];
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const DAY_MS = 24 * 60 * 60 * 1000;

const rangeLabel = document.getElementById("calendarRange");
const headerCells = document.querySelectorAll("#calendarGrid th[data-day]");
const cells = document.querySelectorAll("#calendarGrid td[data-day]");
const status = document.getElementById("calendarStatus");
const prevBtn = document.getElementById("prevWeekBtn");
const nextBtn = document.getElementById("nextWeekBtn");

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

let latestRequest = 0;

// Weekend columns appear only when they have lessons.
function drawLessons(lessons) {
  cells.forEach((cell, index) => {
    const dayLessons = lessons.filter((lesson) => lesson.day === index + 1);
    cell.innerHTML = dayLessons
      .map(
        (item) => `
      <div class="calendar__lesson">
        <span class="calendar__subject">${escapeHtml(item.subject)}</span>
        <span class="calendar__time">${item.start} – ${item.end}</span>
      </div>`,
      )
      .join("");
    const hide = index >= 5 && dayLessons.length === 0;
    cell.hidden = hide;
    headerCells[index].hidden = hide;
  });
}

async function loadLessons() {
  const request = ++latestRequest;
  drawLessons([]);
  status.textContent = "Loading…";

  try {
    const lessons = await getWeekLessons(weekStart);
    if (request !== latestRequest) return; // another week was selected meanwhile
    drawLessons(lessons);
    status.textContent = lessons.length ? "" : "Nothing scheduled this week.";
  } catch (error) {
    if (request !== latestRequest) return;
    if (error instanceof SignedOutError) {
      status.innerHTML = '<a href="/login">Sign in</a> to see the schedule.';
    } else {
      console.error(error);
      status.textContent = "Couldn't load the schedule.";
    }
  }
}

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
  loadLessons();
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
