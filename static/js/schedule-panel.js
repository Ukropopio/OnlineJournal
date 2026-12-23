// Renders the "Today's schedule" sidebar card.
import { escapeHtml } from "./utils.js";
import { getWeekLessons, SignedOutError, startOfWeek } from "./schedule-data.js";

const list = document.getElementById("todaySchedule");
const note = document.getElementById("todayScheduleNote");

async function load() {
  const today = new Date();
  const isoDay = today.getDay() || 7;

  try {
    const week = await getWeekLessons(startOfWeek(today));
    const lessons = week.filter((lesson) => lesson.day === isoDay);
    if (lessons.length === 0) {
      note.textContent = "Nothing scheduled for today.";
      return;
    }
    list.innerHTML = lessons
      .map(
        (item) => `
      <li>
        <span class="schedule-time">${item.start} – ${item.end}</span>
        <a class="schedule-subject" href="/schedule">${escapeHtml(item.subject)}</a>
      </li>`,
      )
      .join("");
    note.remove();
  } catch (error) {
    if (error instanceof SignedOutError) {
      note.innerHTML = '<a href="/login">Sign in</a> to see the schedule.';
    } else {
      console.error(error);
      note.textContent = "Couldn't load the schedule.";
    }
  }
}

if (list) load();
