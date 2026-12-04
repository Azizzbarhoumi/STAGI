/** Dates are shown in Africa/Tunis time, like "Dec 10, 2026, 10:00". Tunisia is UTC+1 all year (no DST). */
const TZ = 'Africa/Tunis';
const TUNIS_OFFSET = '+01:00';

const dateTime = new Intl.DateTimeFormat('en-US', {
  timeZone: TZ, month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});
const dateOnly = new Intl.DateTimeFormat('en-US', {timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric'});

/** "2026-12-10T09:00:00Z" -> "Dec 10, 2026, 10:00" (Tunis time). */
export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '';
  return dateTime.format(new Date(iso));
}

/** A calendar date ("2027-03-31") -> "Mar 31, 2027", or a timestamp -> its Tunis date. */
export function formatDate(value: string | null | undefined): string {
  if (!value) return '';
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return dateOnly.format(new Date(`${value}T00:00:00Z`));
  return new Intl.DateTimeFormat('en-US', {timeZone: TZ, month: 'short', day: 'numeric', year: 'numeric'}).format(
    new Date(value),
  );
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
