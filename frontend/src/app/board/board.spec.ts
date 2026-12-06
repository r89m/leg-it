import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { OptionsResponse } from '../api/models';
import { JourneyMemory } from '../core/journey-memory';
import { at, option, optionsResponse, viaLondonBridge, words } from '../testing/fixtures';
import { Board } from './board';

describe('Board', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<Board>;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => fixture?.destroy());

  async function show(response: OptionsResponse): Promise<HTMLElement> {
    fixture = TestBed.createComponent(Board);
    await fixture.whenStable();
    http.expectOne((request) => request.url === '/api/options').flush(response);
    // The answer reaches the page a moment after the request completes.
    await new Promise((resolve) => setTimeout(resolve));
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('lists the main options and keeps the rest behind "show all"', async () => {
    const board = await show(
      optionsResponse({
        options: [option({ tags: ['best'] }), viaLondonBridge({ in_main: false })],
      }),
    );
    expect(board.querySelectorAll('app-option-row').length).toBe(1);

    board.querySelector<HTMLButtonElement>('.show-all')?.click();
    await fixture.whenStable();
    expect(board.querySelectorAll('app-option-row').length).toBe(2);
  });

  it('lists routes with no row under other ways home', async () => {
    const board = await show(
      optionsResponse({
        other_ways: [
          {
            route_id: 'wae-lbg',
            label: 'via London Bridge',
            unavailable: false,
            later_by_minutes: 41,
            option: viaLondonBridge({ in_main: false }),
            corridor: {
              leg: 'WAE-LBG',
              origin_name: 'Waterloo East',
              to_name: 'London Bridge',
              typical_delay_minutes: 2,
              samples: [
                { delay_minutes: 0, kind: 'actual', due: at('18:05') },
                { delay_minutes: 3, kind: 'forecast', due: at('18:14') },
              ],
              stale: false,
            },
          },
          {
            route_id: 'wat-clj',
            label: 'via Clapham Junction',
            unavailable: true,
            later_by_minutes: null,
            option: null,
            corridor: null,
          },
        ],
      }),
    );
    const ways = [...board.querySelectorAll('.other li')].map((way) => words(way));
    expect(ways[0]).toContain('via London Bridge 41 min later 18:13 Waterloo East → 19:10 Epsom');
    expect(ways[0]).toContain('typical +2');
    expect(ways[1]).toBe('via Clapham Junction no data');
  });

  it('says so when there is nothing to catch', async () => {
    const board = await show(optionsResponse({ options: [] }));
    expect(board.querySelector('.notice')?.textContent).toContain('No trains');
  });

  it('marks the stamp when some data is stale', async () => {
    const board = await show(optionsResponse({ stale: true }));
    expect(board.querySelector('app-updated-stamp .amber')?.textContent).toContain('stale');
  });

  it('says the trains are made up when the fake feed is in use', async () => {
    const board = await show(optionsResponse({ fake: true }));
    expect(board.querySelector('.demo')?.textContent).toContain('Made-up trains');
  });

  it('goes straight to the journey this browser pinned', async () => {
    TestBed.inject(JourneyMemory).set({ route: 'wat-direct', train: 'D1723' });
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    fixture = TestBed.createComponent(Board);
    await fixture.whenStable();
    expect(navigate).toHaveBeenCalledWith(['/journey', 'wat-direct', 'D1723'], expect.anything());
    http.expectNone('/api/options');
  });

  it('uses the server time for the countdown, not the response time alone', async () => {
    const board = await show(optionsResponse({ options: [option({ leave_by: at('17:15') })] }));
    expect(board.querySelector('.leave')?.textContent).toMatch(/leave in\s*[45]\s*min/);
  });
});
