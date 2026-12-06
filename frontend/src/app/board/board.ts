import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { Api } from '../api/api';
import { getOptions } from '../api/functions';
import { OptionsResponse, OtherWayOut } from '../api/models';
import { Clock, serverNow } from '../core/clock';
import { Demo } from '../core/demo';
import { JourneyMemory } from '../core/journey-memory';
import { Poller } from '../core/poller';
import { hhmm } from '../core/time';
import { CorridorStrip } from '../corridor-strip/corridor-strip';
import { OptionRow } from '../option-row/option-row';
import { quarterHours } from '../timeline-bar/geometry';
import { UpdatedStamp } from '../updated-stamp/updated-stamp';

const SCENARIOS = ['normal', 'delays', 'disrupted'];

/** The board: every option worth taking, best first. */
@Component({
  selector: 'app-board',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, OptionRow, CorridorStrip, UpdatedStamp],
  templateUrl: './board.html',
  styleUrl: './board.css',
})
export class Board {
  private readonly api = inject(Api);
  private readonly clock = inject(Clock);
  private readonly demo = inject(Demo);
  private readonly memory = inject(JourneyMemory);
  private readonly router = inject(Router);

  protected readonly poller = new Poller<OptionsResponse>(
    () => this.api.invoke(getOptions, this.demo.params()),
    { storageKey: 'legit.options' },
  );
  protected readonly showAll = signal(false);
  protected readonly scenarios = SCENARIOS;
  protected readonly scenario = computed(() => this.demo.params().scenario ?? 'normal');

  protected readonly snapshot = this.poller.snapshot;
  protected readonly data = computed(() => this.snapshot()?.data ?? null);
  protected readonly now = computed(() => {
    const snapshot = this.snapshot();
    return snapshot ? serverNow(snapshot, this.clock.device()) : 0;
  });
  protected readonly rows = computed(() => {
    const options = this.data()?.options ?? [];
    return this.showAll() ? options : options.filter((option) => option.in_main);
  });
  protected readonly hidden = computed(
    () => (this.data()?.options ?? []).filter((option) => !option.in_main).length,
  );
  protected readonly ticks = computed(() => {
    const axis = this.data()?.axis;
    if (!axis) return [];
    return quarterHours(Date.parse(axis.start), Date.parse(axis.end)).map((tick) => ({
      x: tick.x,
      label: hhmm(tick.label),
    }));
  });

  constructor() {
    const pinned = this.memory.get();
    if (pinned) {
      void this.router.navigate(['/journey', pinned.route, pinned.train], {
        replaceUrl: true,
        queryParamsHandling: 'preserve',
      });
      return;
    }

    this.poller.start();
    inject(DestroyRef).onDestroy(() => this.poller.stop());

    // Ask again straight away when the made-up day or time in the address changes.
    let first = true;
    effect(() => {
      this.demo.params();
      if (!first) untracked(() => void this.poller.refresh());
      first = false;
    });
  }

  protected time(iso: string): string {
    return hhmm(iso);
  }

  protected difference(way: OtherWayOut): string {
    const minutes = way.later_by_minutes;
    if (minutes === null) return '';
    if (minutes === 0) return 'same arrival';
    return minutes > 0 ? `${minutes} min later` : `${-minutes} min sooner`;
  }

  protected pin(way: OtherWayOut): void {
    if (way.option) this.memory.set({ route: way.option.route_id, train: way.option.train });
  }
}
