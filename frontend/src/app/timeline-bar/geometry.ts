import { SegmentOut } from '../api/models';

export interface Piece {
  kind: SegmentOut['kind'];
  /** Left edge and width, as percentages of the axis. */
  x: number;
  width: number;
  /** How much of the right-hand end is delay, as a percentage of the axis. */
  tail: number;
}

export interface Layout {
  pieces: Piece[];
  /** The option runs past the right-hand end of the axis. */
  overflows: boolean;
}

export interface Tick {
  x: number;
  label: number;
}

/** Places an option's segments on the time axis every row shares. Times in milliseconds. */
export function layout(segments: SegmentOut[], axisStart: number, axisEnd: number): Layout {
  const span = axisEnd - axisStart;
  const percent = (ms: number) =>
    ((Math.min(Math.max(ms, axisStart), axisEnd) - axisStart) / span) * 100;

  const pieces: Piece[] = [];
  let overflows = false;
  for (const segment of segments) {
    const start = Date.parse(segment.start);
    const end = Date.parse(segment.end);
    if (end > axisEnd) overflows = true;
    const x = percent(start);
    const width = percent(end) - x;
    if (width <= 0) continue;
    const delayStart = end - (segment.delay_minutes ?? 0) * 60_000;
    // Never more than half the ride, so a very late train still reads as a train.
    const tail =
      segment.kind === 'train' ? Math.min(width / 2, percent(end) - percent(delayStart)) : 0;
    pieces.push({ kind: segment.kind, x, width, tail });
  }
  return { pieces, overflows };
}

/** A mark at every quarter hour inside the axis. */
export function quarterHours(axisStart: number, axisEnd: number): Tick[] {
  const quarter = 15 * 60_000;
  const ticks: Tick[] = [];
  for (let at = Math.ceil(axisStart / quarter) * quarter; at < axisEnd; at += quarter) {
    ticks.push({ x: ((at - axisStart) / (axisEnd - axisStart)) * 100, label: at });
  }
  return ticks;
}
