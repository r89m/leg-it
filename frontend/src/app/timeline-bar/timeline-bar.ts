import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { AxisOut, SegmentOut } from '../api/models';
import { layout, quarterHours } from './geometry';

/** One option drawn on the time axis every row shares: walk, train, change, and a paler tail for delay. */
@Component({
  selector: 'app-timeline-bar',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <svg
      viewBox="0 0 100 10"
      preserveAspectRatio="none"
      aria-hidden="true"
      [class.overflows]="drawn().overflows"
    >
      @for (tick of ticks(); track tick.label) {
        <line class="tick" [attr.x1]="tick.x" [attr.x2]="tick.x" y1="0" y2="10" />
      }
      @for (piece of drawn().pieces; track $index) {
        <rect
          [attr.class]="piece.kind"
          [attr.x]="piece.x"
          [attr.width]="piece.width"
          y="2"
          height="6"
        />
        @if (piece.tail > 0) {
          <rect
            class="tail"
            [attr.x]="piece.x + piece.width - piece.tail"
            [attr.width]="piece.tail"
            y="2"
            height="6"
          />
        }
      }
    </svg>
  `,
  styles: `
    :host {
      display: block;
    }
    svg {
      display: block;
      width: 100%;
      height: 14px;
      border-radius: 4px;
    }
    svg.overflows {
      -webkit-mask-image: linear-gradient(to right, #000 92%, transparent);
      mask-image: linear-gradient(to right, #000 92%, transparent);
    }
    .tick {
      stroke: var(--line);
      stroke-width: 1;
      vector-effect: non-scaling-stroke;
    }
    .walk {
      fill: var(--walk);
    }
    .train {
      fill: var(--train);
    }
    .change {
      fill: var(--change);
    }
    .tail {
      fill: var(--surface);
      opacity: 0.55;
    }
  `,
})
export class TimelineBar {
  readonly segments = input.required<SegmentOut[]>();
  readonly axis = input.required<AxisOut>();

  private readonly start = computed(() => Date.parse(this.axis().start));
  private readonly end = computed(() => Date.parse(this.axis().end));

  protected readonly drawn = computed(() => layout(this.segments(), this.start(), this.end()));
  protected readonly ticks = computed(() => quarterHours(this.start(), this.end()));
}
