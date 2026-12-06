import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AxisOut, OptionOut } from '../api/models';
import { JourneyMemory } from '../core/journey-memory';
import { hhmm, wholeMinutes } from '../core/time';
import { TimelineBar } from '../timeline-bar/timeline-bar';

/** One option on the board. Tapping it makes it the journey. */
@Component({
  selector: 'app-option-row',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, TimelineBar],
  templateUrl: './option-row.html',
  styleUrl: './option-row.css',
})
export class OptionRow {
  readonly option = input.required<OptionOut>();
  readonly axis = input.required<AxisOut>();
  /** The server's time now, in milliseconds. */
  readonly now = input.required<number>();

  private readonly memory = inject(JourneyMemory);

  protected readonly cancelled = computed(() => this.option().status === 'cancelled');
  protected readonly leaveIn = computed(() =>
    wholeMinutes(this.now(), Date.parse(this.option().leave_by)),
  );
  protected readonly late = computed(() => !this.cancelled() && this.leaveIn() < 0);
  protected readonly urgent = computed(
    () => !this.cancelled() && !this.late() && this.leaveIn() <= 1,
  );
  protected readonly best = computed(() => this.option().tags.includes('best') && !this.late());
  protected readonly fallback = computed(
    () => this.option().tags.includes('fallback') && !this.late(),
  );

  protected readonly departs = computed(() => hhmm(this.option().expected_departure));
  protected readonly departsScheduled = computed(() => {
    const scheduled = hhmm(this.option().scheduled_departure);
    return scheduled === this.departs() ? null : scheduled;
  });
  protected readonly arrives = computed(() => hhmm(this.option().expected_arrival));
  protected readonly arrivesScheduled = computed(() => {
    const scheduled = hhmm(this.option().scheduled_arrival);
    return this.cancelled() || scheduled === this.arrives() ? null : scheduled;
  });

  protected readonly summary = computed(() => {
    const option = this.option();
    if (option.changes === 0) return 'direct';
    if (this.cancelled()) return option.label;
    return `change ${option.anchor_station_name} for the ${hhmm(option.anchor_departure)}`;
  });
  protected readonly spare = computed(() => {
    const spare = this.option().spare_feeder;
    return spare ? hhmm(spare.expected_departure) : null;
  });
  protected readonly status = computed(() => {
    const option = this.option();
    if (option.status === 'cancelled') return 'Cancelled';
    return option.status === 'delayed' ? `+${option.delay_minutes} min` : 'On time';
  });
  protected readonly link = computed(() =>
    this.cancelled() ? null : ['/journey', this.option().route_id, this.option().train],
  );

  protected pin(): void {
    if (!this.cancelled()) {
      this.memory.set({ route: this.option().route_id, train: this.option().train });
    }
  }
}
