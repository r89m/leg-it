import { ComponentFixture, TestBed } from '@angular/core/testing';

import { CorridorOut } from '../api/models';
import { at, words } from '../testing/fixtures';
import { CorridorStrip } from './corridor-strip';

const CORRIDOR: CorridorOut = {
  leg: 'WAT-CLJ',
  origin_name: 'Waterloo',
  to_name: 'Clapham Junction',
  typical_delay_minutes: 2,
  samples: [
    { delay_minutes: 0, kind: 'actual', due: at('17:40') },
    { delay_minutes: 6, kind: 'actual', due: at('17:44') },
    { delay_minutes: 3, kind: 'forecast', due: at('17:52') },
  ],
  stale: false,
};

describe('CorridorStrip', () => {
  let fixture: ComponentFixture<CorridorStrip>;
  let strip: HTMLElement;

  async function render(corridor: CorridorOut = CORRIDOR): Promise<void> {
    fixture = TestBed.createComponent(CorridorStrip);
    fixture.componentRef.setInput('corridor', corridor);
    await fixture.whenStable();
    strip = fixture.nativeElement as HTMLElement;
  }

  async function act(what: () => void): Promise<void> {
    what();
    await fixture.whenStable();
  }

  const button = (): HTMLButtonElement => strip.querySelector('button')!;
  const pointer = (type: string, pointerType: string): Event =>
    Object.assign(new Event(type), { pointerType });

  it('shows one dot per train and the typical lateness, with the explanation put away', async () => {
    await render();
    expect(words(strip, '.leg')).toBe('Waterloo to Clapham Junction');
    expect([...strip.querySelectorAll('.dots .dot')].map((dot) => dot.className)).toEqual([
      'dot actual good',
      'dot actual bad',
      'dot forecast slow',
    ]);
    expect(words(strip, '.typical')).toBe('typical +2');
    expect(strip.querySelector('.panel')).toBeNull();
    expect(button().getAttribute('aria-expanded')).toBe('false');
  });

  it('explains every dot when tapped, and puts it away on a second tap', async () => {
    await render();
    await act(() => button().click());

    expect(button().getAttribute('aria-expanded')).toBe('true');
    expect(words(strip, '.heading')).toBe('Trains into Clapham Junction');
    expect([...strip.querySelectorAll('.trains li')].map((row) => words(row))).toEqual([
      'due 17:40 arrived on time',
      'due 17:44 arrived 6 min late',
      'due 17:52 expected 3 min late',
    ]);
    expect(words(strip, '.note')).toContain('Typically 2 min late.');
    expect(words(strip, '.key')).toContain('still to come');

    await act(() => button().click());
    expect(strip.querySelector('.panel')).toBeNull();
  });

  it('puts the explanation away on a tap elsewhere or on Escape', async () => {
    await render();
    await act(() => button().click());
    await act(() => document.body.click());
    expect(strip.querySelector('.panel')).toBeNull();

    await act(() => button().click());
    await act(() => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })));
    expect(strip.querySelector('.panel')).toBeNull();
  });

  it('shows the explanation while a mouse is over it, but a finger must tap', async () => {
    await render();
    await act(() => strip.dispatchEvent(pointer('pointerenter', 'touch')));
    expect(strip.querySelector('.panel')).toBeNull();

    await act(() => strip.dispatchEvent(pointer('pointerenter', 'mouse')));
    expect(strip.querySelector('.panel')).not.toBeNull();

    await act(() => strip.dispatchEvent(pointer('pointerleave', 'mouse')));
    expect(strip.querySelector('.panel')).toBeNull();
  });

  it('says so when the leg has no trains', async () => {
    await render({ ...CORRIDOR, typical_delay_minutes: 0, samples: [] });
    expect(words(strip, '.typical')).toBe('no trains');
    await act(() => button().click());
    expect(words(strip, '.panel')).toBe(
      'Trains into Clapham Junction No trains on this leg just now.',
    );
  });
});
