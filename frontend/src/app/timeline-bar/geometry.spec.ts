import { SegmentOut } from '../api/models';
import { at } from '../testing/fixtures';
import { layout, quarterHours } from './geometry';

const START = Date.parse(at('17:00'));
const END = Date.parse(at('18:40')); // 100 minutes, so one minute is one percent

function segment(kind: SegmentOut['kind'], from: string, to: string, delay = 0): SegmentOut {
  return { kind, start: at(from), end: at(to), delay_minutes: delay };
}

describe('timeline geometry', () => {
  it('places segments by time along the shared axis', () => {
    const { pieces, overflows } = layout(
      [segment('walk', '17:10', '17:18'), segment('train', '17:18', '17:49')],
      START,
      END,
    );
    expect(pieces).toEqual([
      { kind: 'walk', x: 10, width: 8, tail: 0 },
      { kind: 'train', x: 18, width: 31, tail: 0 },
    ]);
    expect(overflows).toBe(false);
  });

  it('marks the delayed end of a train, but never more than half of it', () => {
    expect(layout([segment('train', '17:20', '17:50', 6)], START, END).pieces[0].tail).toBe(6);
    expect(layout([segment('train', '17:20', '17:50', 40)], START, END).pieces[0].tail).toBe(15);
    expect(layout([segment('change', '17:20', '17:30', 6)], START, END).pieces[0].tail).toBe(0);
  });

  it('clips what starts before the axis or runs past its end', () => {
    const { pieces, overflows } = layout(
      [segment('walk', '16:50', '17:05'), segment('train', '18:30', '19:00')],
      START,
      END,
    );
    expect(pieces).toEqual([
      { kind: 'walk', x: 0, width: 5, tail: 0 },
      { kind: 'train', x: 90, width: 10, tail: 0 },
    ]);
    expect(overflows).toBe(true);
  });

  it('leaves out a segment that is entirely off the axis', () => {
    expect(layout([segment('train', '18:50', '19:20')], START, END).pieces).toEqual([]);
  });

  it('marks every quarter hour inside the axis', () => {
    const ticks = quarterHours(Date.parse(at('17:10')), Date.parse(at('18:20')));
    expect(ticks.map((tick) => new Date(tick.label).toISOString().slice(11, 16))).toEqual([
      '17:15',
      '17:30',
      '17:45',
      '18:00',
      '18:15',
    ]);
    expect(ticks[0].x).toBeCloseTo((5 / 70) * 100);
  });
});
