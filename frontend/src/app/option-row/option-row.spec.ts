import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { OptionOut } from '../api/models';
import { JourneyMemory } from '../core/journey-memory';
import { AXIS, NOW, at, option, viaLondonBridge, words } from '../testing/fixtures';
import { OptionRow } from './option-row';

describe('OptionRow', () => {
  async function render(value: OptionOut, now = NOW): Promise<HTMLElement> {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(OptionRow);
    fixture.componentRef.setInput('option', value);
    fixture.componentRef.setInput('axis', AXIS);
    fixture.componentRef.setInput('now', Date.parse(now));
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('shows when to leave, the train and the arrival', async () => {
    const row = await render(option({ tags: ['best'] }));
    expect(words(row, '.leave')).toBe('leave in 5 min');
    expect(words(row, '.departs')).toBe('17:23 Waterloo');
    expect(words(row, '.summary')).toBe('direct');
    expect(words(row, '.arrives')).toBe('17:54 Ewell West On time');
    expect(words(row, '.extras')).toContain('Best');
    expect(row.querySelector('.row')?.classList).toContain('best');
    expect(row.querySelector('a')?.getAttribute('href')).toBe('/journey/wat-direct/D1723');
  });

  it('counts down between refreshes from the leave-by time', async () => {
    const row = await render(option(), at('17:13'));
    expect(words(row, '.leave')).toBe('leave in 2 min');
  });

  it('says go now in the last two minutes', async () => {
    const row = await render(option(), at('17:14'));
    expect(words(row, '.leave')).toBe('go now 1 min');
    expect(row.querySelector('.leave')?.classList).toContain('urgent');
  });

  it('greys a row that should already have been left, and it is no longer best', async () => {
    const row = await render(option({ tags: ['best'] }), at('17:18'));
    expect(words(row, '.leave')).toBe('should have left 3 min ago');
    expect(row.querySelector('.row')?.classList).toContain('late');
    expect(row.querySelector('.row')?.classList).not.toContain('best');
  });

  it('shows a late train with its old times', async () => {
    const row = await render(
      option({
        status: 'delayed',
        delay_minutes: 4,
        expected_departure: at('17:27'),
        expected_arrival: at('17:58'),
      }),
    );
    expect(words(row, '.departs')).toBe('17:27 Waterloo');
    expect(words(row, '.extras')).toContain('was 17:23');
    expect(words(row, '.arrives')).toBe('17:54 17:58 Ewell West +4 min');
  });

  it('strikes through a cancelled train and cannot be pinned', async () => {
    const row = await render(option({ status: 'cancelled', catchable: false, segments: [] }));
    expect(words(row, '.arrives')).toBe('17:54 Ewell West Cancelled');
    expect(row.querySelector('.row')?.classList).toContain('cancelled');
    expect(row.querySelector('a')?.hasAttribute('href')).toBe(false);
    expect(row.querySelector('app-timeline-bar')).toBeNull();
  });

  it('names the change, the spare feeder and the cost of missing it', async () => {
    const row = await render(viaLondonBridge());
    expect(words(row, '.departs')).toBe('18:13 Waterloo East');
    expect(words(row, '.summary')).toBe('change London Bridge for the 18:25');
    expect(words(row, '.extras')).toBe('platform A spare 18:16 miss it +30 min');
  });

  it('warns when there is no spare feeder', async () => {
    const row = await render(viaLondonBridge({ no_spare: true, spare_feeder: null }));
    expect(words(row, '.extras')).toContain('No spare');
  });

  it('remembers the journey when tapped', async () => {
    const row = await render(option());
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
    row.querySelector('a')?.click();
    expect(navigate).toHaveBeenCalled();
    expect(TestBed.inject(JourneyMemory).get()).toEqual({ route: 'wat-direct', train: 'D1723' });
    TestBed.inject(JourneyMemory).clear();
  });
});
