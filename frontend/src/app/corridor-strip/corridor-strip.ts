import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  inject,
  input,
  signal,
  viewChild,
} from '@angular/core';

import { CorridorOut } from '../api/models';
import { hhmm } from '../core/time';

type Grade = 'good' | 'slow' | 'bad';

interface Row {
  kind: 'actual' | 'forecast';
  grade: Grade;
  due: string;
  how: string;
}

let nextId = 0;

/**
 * How a frequent leg is running: one dot per train. Solid dots have arrived; ringed dots are forecasts.
 *
 * The dots are a button. Hovering with a mouse shows what each dot means; a tap or a click keeps the explanation
 * open until the next tap anywhere.
 */
@Component({
  selector: 'app-corridor-strip',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './corridor-strip.html',
  styleUrl: './corridor-strip.css',
  host: {
    '(pointerenter)': 'hover($event, true)',
    '(pointerleave)': 'hover($event, false)',
    '(document:click)': 'clickedElsewhere($event)',
    '(document:keydown.escape)': 'close()',
  },
})
export class CorridorStrip {
  readonly corridor = input.required<CorridorOut>();

  private readonly host: ElementRef<HTMLElement> = inject(ElementRef);
  private readonly injector = inject(Injector);
  private readonly panel = viewChild<ElementRef<HTMLElement>>('panel');

  protected readonly panelId = `corridor-strip-${nextId++}`;
  private readonly pinned = signal(false);
  private readonly hovered = signal(false);
  protected readonly shown = computed(() => this.pinned() || this.hovered());
  /** Open upwards, because there is no room below. */
  protected readonly above = signal(false);

  protected readonly typical = computed(() => {
    const minutes = this.corridor().typical_delay_minutes;
    if (this.corridor().samples.length === 0) return 'no trains';
    return minutes === 0 ? 'on time' : `typical +${minutes}`;
  });

  protected readonly description = computed(() => {
    const samples = this.corridor().samples;
    const arrived = samples.filter((s) => s.kind === 'actual').length;
    return `${arrived} recent arrivals and ${samples.length - arrived} forecasts; ${this.typical()}. Explain.`;
  });

  protected readonly rows = computed<Row[]>(() =>
    this.corridor().samples.map((sample) => {
      const verb = sample.kind === 'actual' ? 'arrived' : 'expected';
      const late = sample.delay_minutes === 0 ? 'on time' : `${sample.delay_minutes} min late`;
      return {
        kind: sample.kind,
        grade: this.grade(sample.delay_minutes),
        due: hhmm(sample.due),
        how: `${verb} ${late}`,
      };
    }),
  );

  protected grade(minutes: number): Grade {
    return minutes < 2 ? 'good' : minutes < 5 ? 'slow' : 'bad';
  }

  protected toggle(): void {
    const wasShown = this.shown();
    this.pinned.update((pinned) => !pinned);
    if (!this.pinned()) {
      // A second click means "put it away", even while the mouse is still over the strip.
      this.hovered.set(false);
    } else if (!wasShown) {
      this.place(true);
    }
  }

  protected hover(event: PointerEvent, over: boolean): void {
    // A finger has no hover: a tap fires these too, and would leave the explanation stuck open.
    if (event.pointerType !== 'mouse') return;
    const wasShown = this.shown();
    this.hovered.set(over);
    if (over && !wasShown) this.place(false);
  }

  /** Once the explanation is drawn, keep it on screen: flip it above the strip, or failing that scroll to it. */
  private place(mayScroll: boolean): void {
    this.above.set(false);
    afterNextRender(
      () => {
        const panel = this.panel()?.nativeElement;
        if (!panel) return;
        const box = panel.getBoundingClientRect();
        if (box.bottom <= window.innerHeight) return;
        const strip = this.host.nativeElement.getBoundingClientRect();
        const gap = box.top - strip.bottom;
        if (strip.top - gap - box.height >= 0) {
          this.above.set(true);
        } else if (mayScroll) {
          panel.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
        }
      },
      { injector: this.injector },
    );
  }

  protected clickedElsewhere(event: Event): void {
    if (!this.host.nativeElement.contains(event.target as Node)) this.close();
  }

  protected close(): void {
    this.pinned.set(false);
    this.hovered.set(false);
  }
}
