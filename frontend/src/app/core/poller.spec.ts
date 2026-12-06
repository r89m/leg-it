import { FakeDocument, FakeStorage } from '../testing/fixtures';
import { Poller } from './poller';

describe('Poller', () => {
  let document: FakeDocument;
  let storage: FakeStorage;
  let calls: number;
  let failing: boolean;

  function poller(storageKey?: string): Poller<number> {
    return new Poller<number>(
      async () => {
        calls += 1;
        if (failing) throw new Error('offline');
        return calls;
      },
      { document: document as unknown as Document, storage, storageKey, now: () => 1_000 },
    );
  }

  beforeEach(() => {
    vi.useFakeTimers();
    document = new FakeDocument();
    storage = new FakeStorage();
    calls = 0;
    failing = false;
  });

  afterEach(() => vi.useRealTimers());

  it('asks straight away, then every 30 seconds', async () => {
    const subject = poller();
    subject.start();
    await vi.advanceTimersByTimeAsync(0);
    expect(subject.snapshot()).toEqual({ data: 1, receivedAt: 1_000 });

    await vi.advanceTimersByTimeAsync(29_000);
    expect(calls).toBe(1);
    await vi.advanceTimersByTimeAsync(1_000);
    expect(calls).toBe(2);
    subject.stop();
  });

  it('stops asking while the page is hidden and asks at once when it is shown again', async () => {
    const subject = poller();
    subject.start();
    await vi.advanceTimersByTimeAsync(0);

    document.hide();
    await vi.advanceTimersByTimeAsync(120_000);
    expect(calls).toBe(1);

    document.show();
    await vi.advanceTimersByTimeAsync(0);
    expect(calls).toBe(2);
    subject.stop();
  });

  it('does not ask at all if it starts hidden', async () => {
    document.visibilityState = 'hidden';
    const subject = poller();
    subject.start();
    await vi.advanceTimersByTimeAsync(60_000);
    expect(calls).toBe(0);
    subject.stop();
  });

  it('keeps the last answer on screen when a request fails', async () => {
    const subject = poller();
    subject.start();
    await vi.advanceTimersByTimeAsync(0);

    failing = true;
    await vi.advanceTimersByTimeAsync(30_000);
    expect(subject.failed()).toBe(true);
    expect(subject.snapshot()?.data).toBe(1);

    failing = false;
    await vi.advanceTimersByTimeAsync(30_000);
    expect(subject.failed()).toBe(false);
    expect(subject.snapshot()?.data).toBe(3);
    subject.stop();
  });

  it('shows the last saved answer before the first request returns', async () => {
    const first = poller('saved');
    first.start();
    await vi.advanceTimersByTimeAsync(0);
    first.stop();

    failing = true;
    const second = poller('saved');
    second.start();
    expect(second.snapshot()).toEqual({ data: 1, receivedAt: 1_000 });
    await vi.advanceTimersByTimeAsync(0);
    expect(second.failed()).toBe(true);
    expect(second.snapshot()?.data).toBe(1);
    second.stop();
  });

  it('stops for good when stopped', async () => {
    const subject = poller();
    subject.start();
    await vi.advanceTimersByTimeAsync(0);
    subject.stop();
    document.show();
    await vi.advanceTimersByTimeAsync(120_000);
    expect(calls).toBe(1);
  });
});
