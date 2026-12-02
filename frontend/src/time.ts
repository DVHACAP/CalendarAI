// Calendarul are un singur fus orar (Europe/Bucharest), iar API-ul trimite
// ora locală cu offset. Lucrăm direct pe partea locală a șirului ISO.

export const TZ = "Europe/Bucharest";
export const OFFSET = "+02:00";

export function addDays(isoDate: string, days: number): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + days)).toISOString().slice(0, 10);
}

export function datePart(iso: string): string {
  return iso.slice(0, 10);
}

export function clock(iso: string | null | undefined): string {
  if (!iso) return "";
  const m = iso.match(/T(\d{2}:\d{2})/);
  return m ? m[1] : iso;
}

export function minutes(iso: string): number {
  const m = iso.match(/T(\d{2}):(\d{2})/);
  return m ? Number(m[1]) * 60 + Number(m[2]) : 0;
}

export function range(start: string | null, end: string | null): string {
  if (!start && !end) return "";
  return `${clock(start)}–${clock(end)}`;
}

/** Ziua săptămânii, 0 = luni. */
export function weekday(isoDate: string): number {
  const [y, m, d] = isoDate.split("-").map(Number);
  return (new Date(Date.UTC(y, m - 1, d)).getUTCDay() + 6) % 7;
}

export function mondayOf(isoDate: string): string {
  return addDays(isoDate, -weekday(isoDate));
}

const dayFmt = new Intl.DateTimeFormat("ro-RO", { weekday: "short", timeZone: "UTC" });
const dateFmt = new Intl.DateTimeFormat("ro-RO", { day: "numeric", month: "short", timeZone: "UTC" });
const longFmt = new Intl.DateTimeFormat("ro-RO", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
const monthFmt = new Intl.DateTimeFormat("ro-RO", { month: "long", timeZone: "UTC" });

function utc(isoDate: string): Date {
  return new Date(`${isoDate}T12:00:00Z`);
}

export function shortDay(isoDate: string): string {
  return dayFmt.format(utc(isoDate)).replace(".", "");
}

export function dayNumber(isoDate: string): string {
  return String(Number(isoDate.slice(8, 10)));
}

/** „mar. 8 dec.” */
export function longDay(isoDate: string): string {
  return longFmt.format(utc(isoDate));
}

export function shortDate(isoDate: string): string {
  return dateFmt.format(utc(isoDate));
}

/** „7 – 13 decembrie 2026”, „28 decembrie – 3 ianuarie 2027” */
export function weekTitle(monday: string): string {
  const sunday = addDays(monday, 6);
  const [y1, m1] = [monday.slice(0, 4), monday.slice(5, 7)];
  const [y2, m2] = [sunday.slice(0, 4), sunday.slice(5, 7)];
  const d1 = dayNumber(monday);
  const d2 = dayNumber(sunday);
  const mon1 = monthFmt.format(utc(monday));
  const mon2 = monthFmt.format(utc(sunday));
  if (y1 !== y2) return `${d1} ${mon1} ${y1} – ${d2} ${mon2} ${y2}`;
  if (m1 !== m2) return `${d1} ${mon1} – ${d2} ${mon2} ${y2}`;
  return `${d1} – ${d2} ${mon2} ${y2}`;
}

/** Ora unui moment UTC din jurnal, în fusul calendarului. */
export function stamp(iso: string): string {
  const date = new Date(iso.endsWith("Z") || /[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString("ro-RO", { hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: TZ });
}

export function withOffset(local: string): string {
  return local ? `${local}:00${OFFSET}` : "";
}

export function toLocalInput(iso: string | null | undefined): string {
  return iso ? iso.slice(0, 16) : "";
}
