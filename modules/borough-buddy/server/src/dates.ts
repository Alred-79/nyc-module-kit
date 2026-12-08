import { addDays, parseISO } from 'date-fns';
import { formatInTimeZone, fromZonedTime } from 'date-fns-tz';

import { PILOT_TIMEZONE } from './contracts';

/** Calendar day in the pilot timezone, e.g. `2026-12-05`. Never uses the host timezone. */
export function pilotDateKey(instant: Date = new Date()): string {
  return formatInTimeZone(instant, PILOT_TIMEZONE, 'yyyy-MM-dd');
}

/** Adds whole calendar days to a `yyyy-MM-dd` key without touching time zones. */
export function addDaysToDateKey(dateKey: string, days: number): string {
  const shifted = addDays(parseISO(`${dateKey}T12:00:00Z`), days);
  return shifted.toISOString().slice(0, 10);
}

/** Day of week for a `yyyy-MM-dd` key: 0 = Sunday … 6 = Saturday. */
export function weekdayOfDateKey(dateKey: string): number {
  return parseISO(`${dateKey}T12:00:00Z`).getUTCDay();
}

/** First `yyyy-MM-dd` key at least `minDaysAhead` days after `dateKey` that falls on `weekday`. */
export function nextWeekdayDateKey(dateKey: string, weekday: number, minDaysAhead = 0): string {
  const earliest = addDaysToDateKey(dateKey, minDaysAhead);
  const offset = (weekday - weekdayOfDateKey(earliest) + 7) % 7;
  return addDaysToDateKey(earliest, offset);
}

/** Converts a New York wall-clock time (`HH:mm`) on a pilot-calendar day to a UTC ISO string. */
export function pilotLocalToUtcIso(dateKey: string, time: string): string {
  return fromZonedTime(`${dateKey}T${time}:00`, PILOT_TIMEZONE).toISOString();
}
