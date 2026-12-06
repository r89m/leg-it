import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';

import { Clock } from '../core/clock';
import { ago } from '../core/time';

const OLD_AFTER_MS = 2 * 60_000;

/** When the data on screen arrived. Amber when it is old, stale, or the last request failed. */
@Component({
  selector: 'app-updated-stamp',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<span [class.amber]="amber()">{{ text() }}</span>`,
  styles: `
    :host {
      font-size: 0.78rem;
      color: var(--muted);
    }
    .amber {
      color: var(--warn);
      font-weight: 700;
    }
  `,
})
export class UpdatedStamp {
  readonly receivedAt = input.required<number>();
  readonly failed = input(false);
  readonly stale = input(false);

  private readonly clock = inject(Clock);
  private readonly age = computed(() => this.clock.device() - this.receivedAt());

  protected readonly amber = computed(
    () => this.failed() || this.stale() || this.age() > OLD_AFTER_MS,
  );
  protected readonly text = computed(() => {
    const when = ago(this.age());
    if (this.failed()) return `No connection · from ${when}`;
    if (this.stale()) return `Some data is stale · ${when}`;
    return `Updated ${when}`;
  });
}
