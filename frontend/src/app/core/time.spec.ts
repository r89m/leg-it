import { ago, hhmm, wholeMinutes } from './time';

describe('time', () => {
  it('shows London clock time, in winter and in summer', () => {
    expect(hhmm('2026-12-07T17:23:00Z')).toBe('17:23');
    expect(hhmm('2026-07-07T17:23:00Z')).toBe('18:23');
  });

  it('rounds minutes down, so 59 seconds left is 0 and one second late is -1', () => {
    expect(wholeMinutes(0, 59_000)).toBe(0);
    expect(wholeMinutes(0, 60_000)).toBe(1);
    expect(wholeMinutes(1_000, 0)).toBe(-1);
  });

  it('describes how long ago in seconds, then minutes', () => {
    expect(ago(4_000)).toBe('just now');
    expect(ago(45_000)).toBe('45 s ago');
    expect(ago(180_000)).toBe('3 min ago');
  });
});
