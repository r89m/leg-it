import { JourneyResponse, OptionOut, OptionsResponse } from '../api/models';

/** 17:10 on a winter evening, when London time is UTC. */
export const NOW = '2026-12-07T17:10:00Z';
export const AXIS = { start: NOW, end: '2026-12-07T18:20:00Z' };

export function at(hhmm: string): string {
  return `2026-12-07T${hhmm}:00Z`;
}

export function option(overrides: Partial<OptionOut> = {}): OptionOut {
  return {
    id: 'wat-direct:D1723',
    route_id: 'wat-direct',
    label: 'Waterloo direct',
    changes: 0,
    in_main: true,
    tags: [],
    stale: false,
    status: 'on_time',
    delay_minutes: 0,
    leave_by: at('17:15'),
    leave_in_minutes: 5,
    catchable: true,
    first_station: 'WAT',
    first_station_name: 'Waterloo',
    scheduled_departure: at('17:23'),
    expected_departure: at('17:23'),
    platform: '3',
    destination: 'EWW',
    destination_name: 'Ewell West',
    scheduled_arrival: at('17:54'),
    expected_arrival: at('17:54'),
    train: 'D1723',
    anchor_station: 'WAT',
    anchor_station_name: 'Waterloo',
    anchor_departure: at('17:23'),
    no_spare: false,
    planned_feeder: null,
    spare_feeder: null,
    if_missed_minutes: 16,
    segments: [
      { kind: 'walk', start: at('17:15'), end: at('17:23') },
      { kind: 'train', start: at('17:23'), end: at('17:54'), origin: 'WAT', to: 'EWW' },
    ],
    corridor: null,
    ...overrides,
  };
}

export function viaLondonBridge(overrides: Partial<OptionOut> = {}): OptionOut {
  return option({
    id: 'wae-lbg:S1825',
    route_id: 'wae-lbg',
    label: 'via London Bridge',
    changes: 1,
    first_station: 'WAE',
    first_station_name: 'Waterloo East',
    scheduled_departure: at('18:13'),
    expected_departure: at('18:13'),
    leave_by: at('18:06'),
    platform: 'A',
    destination: 'EPS',
    destination_name: 'Epsom',
    scheduled_arrival: at('19:10'),
    expected_arrival: at('19:10'),
    train: 'S1825',
    anchor_station: 'LBG',
    anchor_station_name: 'London Bridge',
    anchor_departure: at('18:25'),
    if_missed_minutes: 30,
    spare_feeder: {
      train: 'F1816',
      role: 'spare',
      scheduled_departure: at('18:16'),
      expected_departure: at('18:16'),
      platform: 'B',
      arrives: at('18:21'),
    },
    ...overrides,
  });
}

export function optionsResponse(overrides: Partial<OptionsResponse> = {}): OptionsResponse {
  return {
    now: NOW,
    trip: 'home',
    trip_label: 'Home',
    start_point: 'Waterloo area',
    stale: false,
    fake: false,
    axis: AXIS,
    options: [option({ tags: ['best'] })],
    other_ways: [],
    ...overrides,
  };
}

export function journeyResponse(overrides: Partial<JourneyResponse> = {}): JourneyResponse {
  return {
    now: NOW,
    trip: 'home',
    route_id: 'wat-direct',
    label: 'Waterloo direct',
    changes: 0,
    train: 'D1723',
    phase: 'before',
    status: 'on_time',
    delay_minutes: 0,
    ended: false,
    stale: false,
    fake: false,
    first_station: 'WAT',
    first_station_name: 'Waterloo',
    leave_by: at('17:15'),
    leave_in_minutes: 5,
    board_station: 'WAT',
    board_station_name: 'Waterloo',
    platform: '3',
    scheduled_departure: at('17:23'),
    expected_departure: at('17:23'),
    destination: 'EWW',
    destination_name: 'Ewell West',
    scheduled_arrival: at('17:54'),
    expected_arrival: at('17:54'),
    stops: [
      {
        crs: 'WAT',
        name: 'Waterloo',
        scheduled: at('17:23'),
        expected: at('17:23'),
        passed: false,
      },
      {
        crs: 'EWW',
        name: 'Ewell West',
        scheduled: at('17:54'),
        expected: at('17:54'),
        passed: false,
      },
    ],
    feeders: [],
    no_spare: false,
    corridor: null,
    ...overrides,
  };
}

/** A stand-in for `document` whose visibility a test can flip. */
export class FakeDocument extends EventTarget {
  visibilityState: DocumentVisibilityState = 'visible';

  show(): void {
    this.visibilityState = 'visible';
    this.dispatchEvent(new Event('visibilitychange'));
  }

  hide(): void {
    this.visibilityState = 'hidden';
    this.dispatchEvent(new Event('visibilitychange'));
  }
}

export class FakeStorage implements Storage {
  private readonly items = new Map<string, string>();

  get length(): number {
    return this.items.size;
  }
  clear(): void {
    this.items.clear();
  }
  getItem(key: string): string | null {
    return this.items.get(key) ?? null;
  }
  key(index: number): string | null {
    return [...this.items.keys()][index] ?? null;
  }
  removeItem(key: string): void {
    this.items.delete(key);
  }
  setItem(key: string, value: string): void {
    this.items.set(key, value);
  }
}

/** The visible text under an element, one space between each piece, as a reader would see it. */
export function words(root: Element | null | undefined, selector?: string): string {
  const element = selector ? root?.querySelector(selector) : root;
  if (!element) return '';
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  const pieces: string[] = [];
  while (walker.nextNode()) {
    const piece = walker.currentNode.textContent?.replace(/\s+/g, ' ').trim();
    if (piece) pieces.push(piece);
  }
  return pieces.join(' ');
}
