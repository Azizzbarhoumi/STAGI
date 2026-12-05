/** Dates in Africa/Tunis time, like "10 déc. 2026, 10:00". Tunisia is UTC+1 all year (no DST). */
const TZ = 'Africa/Tunis';
const TUNIS_OFFSET = '+01:00';

const dateFr = new Intl.DateTimeFormat('fr-FR', {timeZone: TZ, day: 'numeric', month: 'short', year: 'numeric'});
const timeFr = new Intl.DateTimeFormat('fr-FR', {timeZone: TZ, hour: '2-digit', minute: '2-digit', hourCycle: 'h23'});
const calendarFr = new Intl.DateTimeFormat('fr-FR', {timeZone: 'UTC', day: 'numeric', month: 'short', year: 'numeric'});

/** "2026-12-10T09:00:00Z" -> "10 déc. 2026, 10:00" (Tunis time). */
export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '';
  const d = new Date(iso);
  return `${dateFr.format(d)}, ${timeFr.format(d)}`;
}

/** A calendar date ("2027-03-31") -> "31 mars 2027", or a timestamp -> its Tunis date. */
export function formatDate(value: string | null | undefined): string {
  if (!value) return '';
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return calendarFr.format(new Date(`${value}T00:00:00Z`));
  return dateFr.format(new Date(value));
}

/** A wall-clock value typed in Tunis ("2026-12-10T10:00") -> ISO with the Tunis offset. */
export function tunisInputToIso(local: string): string {
  const base = local.length === 16 ? `${local}:00` : local;
  return `${base}${TUNIS_OFFSET}`;
}

/** ISO timestamp -> the Tunis wall-clock value for a date-time input ("2026-12-10T10:00"). */
export function isoToTunisInput(iso: string): string {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-CA', {
      timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    })
      .formatToParts(new Date(iso))
      .map(p => [p.type, p.value]),
  );
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
}

/** "Now" in Tunis, as the earliest selectable value of a date-time input. */
export function tunisNow(): string {
  return isoToTunisInput(new Date().toISOString());
}
