import { serverNow } from './clock';

describe('serverNow', () => {
  const snapshot = { data: { now: '2026-12-07T17:10:00Z' }, receivedAt: 5_000_000 };

  it('is the server time plus the time since the response arrived', () => {
    expect(serverNow(snapshot, 5_000_000)).toBe(Date.parse('2026-12-07T17:10:00Z'));
    expect(serverNow(snapshot, 5_020_000)).toBe(Date.parse('2026-12-07T17:10:20Z'));
  });

  it('does not depend on what the device thinks the time is', () => {
    const wrongClock = { ...snapshot, receivedAt: 99 };
    expect(serverNow(wrongClock, 20_099)).toBe(Date.parse('2026-12-07T17:10:20Z'));
  });

  it('never runs backwards if the device clock is set back', () => {
    expect(serverNow(snapshot, 4_000_000)).toBe(Date.parse('2026-12-07T17:10:00Z'));
  });
});
