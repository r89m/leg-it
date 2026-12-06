import { HttpErrorResponse } from '@angular/common/http';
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
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { Api } from '../api/api';
import { getJourney } from '../api/functions';
import { JourneyResponse } from '../api/models';
import { Clock, serverNow } from '../core/clock';
import { Demo } from '../core/demo';
import { JourneyMemory } from '../core/journey-memory';
import { Poller } from '../core/poller';
import { hhmm, wholeMinutes } from '../core/time';
import { CorridorStrip } from '../corridor-strip/corridor-strip';
import { UpdatedStamp } from '../updated-stamp/updated-stamp';

const FEEDERS_SHOWN = 4;

/** The journey: the one option I chose, followed as it happens. Nothing here is re-planned. */
@Component({
  selector: 'app-journey',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, CorridorStrip, UpdatedStamp],
  templateUrl: './journey.html',
  styleUrl: './journey.css',
})
export class Journey {
  private readonly api = inject(Api);
  private readonly clock = inject(Clock);
  private readonly demo = inject(Demo);
  private readonly memory = inject(JourneyMemory);
  private readonly router = inject(Router);
  private readonly params = toSignal(inject(ActivatedRoute).paramMap);

  private readonly route = computed(() => this.params()?.get('route') ?? '');
  private readonly train = computed(() => this.params()?.get('train') ?? '');

  protected readonly poller = new Poller<JourneyResponse>(() =>
    this.api.invoke(getJourney, {
      route: this.route(),
      train: this.train(),
      ...this.demo.params(),
    }),
  );
  protected readonly snapshot = this.poller.snapshot;
  protected readonly journey = computed(() => this.snapshot()?.data ?? null);
  protected readonly notFound = computed(() => {
    const error = this.poller.error();
    return error instanceof HttpErrorResponse && error.status === 404;
  });
  /** This browser pinned the journey. Someone following a shared link did not. */
  protected readonly mine = signal(false);
  protected readonly copied = signal(false);

  private readonly now = computed(() => {
    const snapshot = this.snapshot();
    return snapshot ? serverNow(snapshot, this.clock.device()) : 0;
  });
  protected readonly leaveIn = computed(() => {
    const leaveBy = this.journey()?.leave_by;
    return leaveBy ? wholeMinutes(this.now(), Date.parse(leaveBy)) : null;
  });
  protected readonly arrivesIn = computed(() => {
    const journey = this.journey();
    return journey
      ? Math.max(0, wholeMinutes(this.now(), Date.parse(journey.expected_arrival)))
      : 0;
  });
  /** The last few feeders are the ones that matter; any earlier train works too. */
  protected readonly feeders = computed(() =>
    (this.journey()?.feeders ?? []).slice(-FEEDERS_SHOWN),
  );
  protected readonly earlierFeeders = computed(
    () => (this.journey()?.feeders.length ?? 0) - this.feeders().length,
  );
  protected readonly status = computed(() => {
    const journey = this.journey();
    if (!journey) return '';
    if (journey.status === 'cancelled') return 'Cancelled';
    return journey.status === 'delayed' ? `+${journey.delay_minutes} min` : 'On time';
  });

  constructor() {
    this.mine.set(this.memory.isMine(this.route(), this.train()));
    this.poller.start();
    inject(DestroyRef).onDestroy(() => this.poller.stop());

    let first = true;
    effect(() => {
      this.demo.params();
      if (!first) untracked(() => void this.poller.refresh());
      first = false;
    });

    // A finished journey, or a train that cannot be found, lets go of the pin so the board comes back.
    effect(() => {
      const over = this.journey()?.ended || this.notFound();
      if (over && untracked(this.mine)) {
        this.memory.clear();
        if (this.journey()?.ended) this.toBoard();
      }
    });
  }

  protected time(iso: string): string {
    return hhmm(iso);
  }

  protected different(expected: string, scheduled: string): boolean {
    return hhmm(expected) !== hhmm(scheduled);
  }

  protected unpin(): void {
    if (this.mine()) this.memory.clear();
    this.toBoard();
  }

  protected async share(): Promise<void> {
    const journey = this.journey();
    if (!journey) return;
    const link = {
      title: 'Leg It',
      text: `Arriving ${journey.destination_name} ${hhmm(journey.expected_arrival)}`,
      url: location.href,
    };
    try {
      if (navigator.share) {
        await navigator.share(link);
      } else {
        await navigator.clipboard.writeText(link.url);
        this.copied.set(true);
        setTimeout(() => this.copied.set(false), 2500);
      }
    } catch {
      // Sharing was dismissed, or the clipboard is not allowed here.
    }
  }

  private toBoard(): void {
    void this.router.navigate(['/'], { queryParamsHandling: 'preserve' });
  }
}
