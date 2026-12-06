import { Injectable, OnDestroy, signal } from '@angular/core';

import { Snapshot } from './poller';

/** Ticks once a second, so countdowns move between refreshes. */
@Injectable({ providedIn: 'root' })
export class Clock implements OnDestroy {
  /** This device's time in milliseconds. Only ever used to measure how long ago something arrived. */
  readonly device = signal(Date.now());
  private readonly timer = setInterval(() => this.device.set(Date.now()), 1000);

  ngOnDestroy(): void {
    clearInterval(this.timer);
  }
}

/**
 * The server's clock is the only clock. Each response carries the server's "now"; the time since is
 * measured on this device, so a phone whose clock is wrong still counts down correctly.
 */
export function serverNow(snapshot: Snapshot<{ now: string }>, deviceNow: number): number {
  return Date.parse(snapshot.data.now) + Math.max(0, deviceNow - snapshot.receivedAt);
}
