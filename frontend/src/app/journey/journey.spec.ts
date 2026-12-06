import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { JourneyResponse } from '../api/models';
import { JourneyMemory } from '../core/journey-memory';
import { at, journeyResponse, words } from '../testing/fixtures';
import { Journey } from './journey';

describe('Journey', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<Journey>;
  let memory: JourneyMemory;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ActivatedRoute,
          useValue: {
            paramMap: of(convertToParamMap({ route: 'wat-direct', train: 'D1723' })),
            queryParamMap: of(convertToParamMap({})),
          },
        },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    memory = TestBed.inject(JourneyMemory);
  });

  afterEach(() => fixture?.destroy());

  /** The answer reaches the page a moment after the request completes. */
  async function settle(): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve));
    await fixture.whenStable();
  }

  async function open(): Promise<void> {
    fixture = TestBed.createComponent(Journey);
    await fixture.whenStable();
  }

  async function show(response: JourneyResponse): Promise<HTMLElement> {
    await open();
    const request = http.expectOne((r) => r.url === '/api/journey');
    expect(request.request.params.get('route')).toBe('wat-direct');
    expect(request.request.params.get('train')).toBe('D1723');
    request.flush(response);
    await settle();
    return fixture.nativeElement as HTMLElement;
  }

  it('counts down to leaving before the train goes', async () => {
    const card = await show(journeyResponse());
    expect(words(card, '.headline')).toMatch(/Leave in [45] min/);
    expect(words(card, '.arrival')).toBe('Arrives Ewell West 17:54 On time');
    expect(words(card, '.train h3')).toBe('17:23 from Waterloo · platform 3');
    expect(card.querySelectorAll('.stops li').length).toBe(2);
  });

  it('shows the journey in progress', async () => {
    const card = await show(
      journeyResponse({
        now: at('17:40'),
        phase: 'on_train',
        leave_by: null,
        leave_in_minutes: null,
        stops: [
          {
            crs: 'WAT',
            name: 'Waterloo',
            scheduled: at('17:23'),
            expected: at('17:23'),
            passed: true,
          },
          {
            crs: 'EWW',
            name: 'Ewell West',
            scheduled: at('17:54'),
            expected: at('17:54'),
            passed: false,
          },
        ],
      }),
    );
    expect(words(card, '.headline')).toMatch(/On the train · 1[34] min to go/);
    expect(card.querySelectorAll('.stops li.passed').length).toBe(1);
  });

  it('lists the feeders that still make it, the last few only', async () => {
    const feeder = (hhmm: string, role: 'earlier' | 'planned' | 'spare') => ({
      train: `F${hhmm}`,
      role,
      scheduled_departure: at(hhmm),
      expected_departure: at(hhmm),
      platform: 'A',
      arrives: at(hhmm),
    });
    const card = await show(
      journeyResponse({
        label: 'via London Bridge',
        changes: 1,
        first_station_name: 'Waterloo East',
        board_station_name: 'London Bridge',
        feeders: [
          feeder('17:58', 'earlier'),
          feeder('18:01', 'earlier'),
          feeder('18:04', 'earlier'),
          feeder('18:07', 'earlier'),
          feeder('18:10', 'planned'),
          feeder('18:13', 'spare'),
        ],
      }),
    );
    const feeders = [...card.querySelectorAll('.feeders li')].map((item) => words(item));
    expect(feeders).toEqual([
      'any earlier train',
      '18:04 plat A',
      '18:07 plat A',
      '18:10 planned plat A',
      '18:13 last plat A',
    ]);
  });

  it('says when a train is cancelled and offers the board', async () => {
    const card = await show(
      journeyResponse({ phase: 'cancelled', status: 'cancelled', leave_by: null }),
    );
    expect(words(card, '.headline')).toBe('This train is cancelled');
    expect(card.querySelector('.train')).toBeNull();
    expect(words(card, '.actions')).toBe('See all trains');
  });

  it('unpins a journey this browser pinned and returns to the board', async () => {
    memory.set({ route: 'wat-direct', train: 'D1723' });
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const card = await show(journeyResponse());
    const unpin = card.querySelector<HTMLButtonElement>('.actions button');
    expect(unpin?.textContent).toContain('Unpin');
    unpin?.click();
    expect(memory.get()).toBeNull();
    expect(navigate).toHaveBeenCalledWith(['/'], expect.anything());
  });

  it('leaves someone else’s pin alone when they follow a shared link', async () => {
    memory.set({ route: 'wae-lbg', train: 'S1825' });
    const card = await show(journeyResponse({ ended: true, phase: 'arrived' }));
    expect(words(card, '.headline')).toBe('Arrived');
    expect(memory.get()).toEqual({ route: 'wae-lbg', train: 'S1825' });
  });

  it('lets go of a finished journey and returns to the board', async () => {
    memory.set({ route: 'wat-direct', train: 'D1723' });
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    await show(journeyResponse({ ended: true, phase: 'arrived' }));
    expect(memory.get()).toBeNull();
    expect(navigate).toHaveBeenCalledWith(['/'], expect.anything());
  });

  it('says when the train cannot be found', async () => {
    memory.set({ route: 'wat-direct', train: 'D1723' });
    await open();
    http
      .expectOne((r) => r.url === '/api/journey')
      .flush({ detail: 'train not found' }, { status: 404, statusText: 'Not Found' });
    await settle();
    expect((fixture.nativeElement as HTMLElement).querySelector('.notice')?.textContent).toContain(
      "can't be found",
    );
    expect(memory.get()).toBeNull();
  });
});
