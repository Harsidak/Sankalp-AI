// The API exchanges calendar days as YYYY-MM-DD. These helpers stay in local time on purpose:
// toISOString() converts to UTC first, which files a 9pm check-in in India under the next day.

function toISODate(date) {
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${date.getFullYear()}-${month}-${day}`;
}

function parseISODate(iso) {
  const [year, month, day] = iso.split('-').map(Number);
  return new Date(year, month - 1, day);
}

function shiftISODate(iso, days) {
  const date = parseISODate(iso);
  date.setDate(date.getDate() + days);
  return toISODate(date);
}

export function todayISO() {
  return toISODate(new Date());
}

export function lastNDays(count) {
  const today = todayISO();
  return Array.from({ length: count }, (_, i) => shiftISODate(today, i - (count - 1)));
}

export function formatDay(iso) {
  return parseISODate(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
}

export function formatTimestamp(value) {
  return new Date(value).toLocaleString(undefined, {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function relativeDayLabel(iso) {
  const today = todayISO();
  if (iso === today) return 'Today';
  if (iso === shiftISODate(today, -1)) return 'Yesterday';
  return parseISODate(iso).toLocaleDateString(undefined, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  });
}
