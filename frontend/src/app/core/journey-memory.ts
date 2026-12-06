import { Injectable } from '@angular/core';

import { safeStorage } from './poller';

export interface Pinned {
  route: string;
  train: string;
}

const KEY = 'legit.journey';

/** Remembers the journey this browser pinned, so the app reopens on it. */
@Injectable({ providedIn: 'root' })
export class JourneyMemory {
  private readonly storage = safeStorage();

  get(): Pinned | null {
    try {
      const saved = this.storage?.getItem(KEY);
      const pinned = saved ? (JSON.parse(saved) as Partial<Pinned>) : null;
      return pinned?.route && pinned.train ? { route: pinned.route, train: pinned.train } : null;
    } catch {
      return null;
    }
  }

  set(pinned: Pinned): void {
    try {
      this.storage?.setItem(KEY, JSON.stringify(pinned));
    } catch {
      // Not remembered: the address still holds the journey.
    }
  }

  clear(): void {
    try {
      this.storage?.removeItem(KEY);
    } catch {
      // Nothing to clear.
    }
  }

  isMine(route: string, train: string): boolean {
    const pinned = this.get();
    return pinned?.route === route && pinned.train === train;
  }
}
