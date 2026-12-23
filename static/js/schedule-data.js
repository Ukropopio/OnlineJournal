// Read access to /api/schedule, shared by the calendar page and the sidebar card.
import { getToken } from "./auth.js";

export class SignedOutError extends Error {}

export function startOfWeek(date) {
  const d = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return d;
}

// Local date parts: toISOString() would give the previous day east of UTC.
function toIsoDate(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

async function get(path) {
  const token = getToken();
  if (!token) throw new SignedOutError();

  const response = await fetch(`/api/schedule${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (response.status === 401) throw new SignedOutError();
  if (!response.ok) throw new Error(`Schedule request failed: ${response.status}`);
  return response.json();
}

const formatTime = (value) => value.slice(0, 5).replace(/^0/, "");

export async function getWeekLessons(monday) {
  const [week] = await get(`/weeks?week_date=${toIsoDate(monday)}`);
  if (!week) return [];

  const [lessons, subjects] = await Promise.all([
    get(`/lessons?scheduled_week_id=${week.id}&limit=200`),
    get("/subjects"),
  ]);
  const names = new Map(subjects.map((s) => [s.id, s.name]));

  return lessons.map((lesson) => ({
    day: lesson.day_of_week,
    start: formatTime(lesson.start_time),
    end: formatTime(lesson.end_time),
    subject: names.get(lesson.subject_id) ?? "Unknown subject",
  }));
}
