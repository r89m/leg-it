/** Times arrive as ISO strings in UTC. The page shows them as London clock time. */

const LONDON = new Intl.DateTimeFormat('en-GB', {
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
  timeZone: 'Europe/London',
});

export function hhmm(iso: string | number): string {
  return LONDON.format(new Date(iso));
}

/** Whole minutes from one moment to another, rounded down. Both in milliseconds. */
export function wholeMinutes(fromMs: number, toMs: number): number {
  return Math.floor((toMs - fromMs) / 60_000);
}

export function plural(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? '' : 's'}`;
}

/** "45 s ago", "3 min ago". */
export function ago(ms: number): string {
  const seconds = Math.max(0, Math.round(ms / 1000));
  if (seconds < 10) return 'just now';
  if (seconds < 90) return `${seconds} s ago`;
  return `${Math.round(seconds / 60)} min ago`;
}
