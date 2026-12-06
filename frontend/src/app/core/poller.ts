import { signal } from '@angular/core';

/** What the server sent, and when this device received it. */
export interface Snapshot<T> {
  data: T;
  receivedAt: number;
}

export interface PollerOptions {
  intervalMs?: number;
  /** Keep the last answer here, so there is something to show with no connection. */
  storageKey?: string;
  document?: Document;
  storage?: Storage;
  now?: () => number;
}

/**
 * Asks for fresh data every 30 seconds while the page is visible, and not at all while it is hidden.
 * A failed request keeps the last answer on screen and sets `failed`.
 */
export class Poller<T> {
  readonly snapshot = signal<Snapshot<T> | null>(null);
  readonly failed = signal(false);
  readonly error = signal<unknown>(null);

  private readonly intervalMs: number;
  private readonly document: Document;
  private readonly storage: Storage | null;
  private readonly now: () => number;
  private timer: ReturnType<typeof setInterval> | null = null;
  private latest = 0;
  private running = false;
  private readonly onVisibility = () => this.sync();

  constructor(
    private readonly load: () => Promise<T>,
    private readonly options: PollerOptions = {},
  ) {
    this.intervalMs = options.intervalMs ?? 30_000;
    this.document = options.document ?? document;
    this.storage = options.storage ?? safeStorage();
    this.now = options.now ?? Date.now;
  }

  start(): void {
    if (this.running) return;
    this.running = true;
    this.restore();
    this.document.addEventListener('visibilitychange', this.onVisibility);
    this.sync();
  }

  stop(): void {
    this.running = false;
    this.document.removeEventListener('visibilitychange', this.onVisibility);
    this.pause();
  }

  async refresh(): Promise<void> {
    const request = ++this.latest;
    try {
      const data = await this.load();
      if (request !== this.latest) return; // a newer request has been made since
      const snapshot = { data, receivedAt: this.now() };
      this.snapshot.set(snapshot);
      this.failed.set(false);
      this.error.set(null);
      this.save(snapshot);
    } catch (error) {
      if (request !== this.latest) return;
      this.failed.set(true);
      this.error.set(error);
    }
  }

  private sync(): void {
    if (!this.running) return;
    if (this.document.visibilityState === 'hidden') {
      this.pause();
    } else if (this.timer === null) {
      void this.refresh();
      this.timer = setInterval(() => void this.refresh(), this.intervalMs);
    }
  }

  private pause(): void {
    if (this.timer !== null) clearInterval(this.timer);
    this.timer = null;
  }

  private restore(): void {
    const key = this.options.storageKey;
    if (!key || !this.storage || this.snapshot() !== null) return;
    try {
      const saved = this.storage.getItem(key);
      if (saved) this.snapshot.set(JSON.parse(saved) as Snapshot<T>);
    } catch {
      // Nothing saved, or not readable: start empty.
    }
  }

  private save(snapshot: Snapshot<T>): void {
    const key = this.options.storageKey;
    if (!key || !this.storage) return;
    try {
      this.storage.setItem(key, JSON.stringify(snapshot));
    } catch {
      // Storage full or blocked: the page still works, just not offline.
    }
  }
}

export function safeStorage(): Storage | null {
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null;
  }
}
