// Renders the "Today's schedule" sidebar card from the temporary frontend fixture.
import { escapeHtml } from "./utils.js";
import { TODAY_SCHEDULE_PREVIEW } from "./schedule-fixture.js";

const list = document.getElementById("todaySchedule");
const note = document.getElementById("todayScheduleNote");

if (list) {
  if (TODAY_SCHEDULE_PREVIEW.length === 0) {
    list.insertAdjacentHTML(
      "afterend",
      '<p class="schedule-card__empty">Nothing scheduled for today.</p>',
    );
    note?.remove();
  } else {
    list.innerHTML = TODAY_SCHEDULE_PREVIEW.map(
      (item) => `
      <li>
        <span class="schedule-time">${escapeHtml(item.start)} – ${escapeHtml(item.end)}</span>
        <a class="schedule-subject" href="/schedule">${escapeHtml(item.subject)}</a>
      </li>`,
    ).join("");
  }
}
