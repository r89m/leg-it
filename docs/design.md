# Leg It: design

Agreed on 5 December 2026. It replaces the first "Commute decision board" draft. Terms in **bold** on first use are
defined in [CONTEXT.md](../CONTEXT.md).

Updated on 6 December 2026 after the first build, which runs on a made-up feed until the live one is connected. See
[Milestones](#milestones) for what is built.

## Summary

Leg It is a phone-first web app that answers one question at the office door: which train gets me home soonest, and
when must I leave to catch it? It shows a short ranked list of ways home from the Waterloo area, using live train
data. Once I choose one, the list gives way to a single card that follows that journey.

It replaces `r89m/train-times`. It is a new repo, not a port.

## Goals

- One screen, readable in under three seconds on a phone.
- Rank by when I arrive, not when the train leaves.
- Count down to when I must leave, including the walk to the station.
- Never plan a stressful change: leave a train to spare.
- Show alternatives only when they are worth taking.
- Follow the journey I chose, and let someone at home follow it from a link.

## Not in v1

- The morning commute, and other start points such as Kings Cross. Config is ready for them (see Config).
- Re-planning from part-way ("I'm at Clapham Junction").
- Legs with no live data, such as the Tube.
- Accounts, notifications, alerting, fares, historical statistics.
- A general journey planner. Routes are picked by hand.

## What the timetable says

Checked against the weekday evening timetable (the same before and after the 13 December 2026 change).

| Route | Normal evening | Why it is in |
|---|---|---|
| Waterloo direct to Ewell West | 17:23, 17:39, 17:53, 18:09, 18:23, 18:53, 19:23; about 30 min | The only service to Ewell West, and the fastest |
| Waterloo to Clapham Junction, then Southern to Epsom | 4 trains an hour from Clapham Junction; 32 to 35 min | Wins by a couple of minutes at best, in the 30-minute gaps |
| Waterloo East to London Bridge, then Southern to Epsom | 2 trains an hour from London Bridge; 45 min | Always slower, but a different line out of London |

So on a normal evening the answer is a direct train. The two Southern routes earn their place when the Waterloo line
is delayed or cancelled.

Ruled out: changing at Wimbledon, Raynes Park or Vauxhall (no train from Waterloo overtakes an Epsom train), and Ewell
East as a destination.

## The screen

### Board

A list of **options**, best first, compared on **arrival**. Ewell West and Epsom count as equally good.

Each row shows:

- **Leave-in**: minutes until I must start walking. Green with slack, red at 0 to 1.
- The first train's time and station, and "direct" or "change Clapham Junction".
- Arrival time and station, with the scheduled time struck through when the train is late.
- A status: on time, delayed +N, or cancelled.
- A timeline bar on a time axis shared by all rows: walk, train, change.

Rules for what appears:

- A row stays until its first train has actually left. Below zero it is greyed, reads "should have left 3 min ago",
  and cannot be "best".
- An option with a change appears only if it arrives at least 5 minutes before every simpler option I could still
  catch.
- At most six rows, with a "show all" control.
- A cancelled **anchor train** stays as a greyed, struck-through row in its normal place. It is never "best" and does
  not count towards the six.
- The top catchable row is labelled best. The fallback is the best option whose first train leaves after the best
  one's.

### Other ways home

Below the list, one line for each **route** that has no row above: its best option, how much later it arrives, and its
**corridor** strip. It lets me see how the alternatives are running before I need them.

### Corridor strip

For a **frequent leg**, a row of dots, one per train. Solid dots are trains that arrived in the last 20 minutes;
dashed dots are the next few forecasts. A "typical +N" figure ends the strip.

Hovering over the strip with a mouse, or tapping it, opens an explanation: each train's due time and how late it
was or is expected to be, what the typical figure means, and a key to the colours. A tap anywhere else puts it away.

### Rows with a frequent leg

The row names the **planned feeder** ("18:05 from Waterloo East") and the anchor train it is for ("18:25 from London
Bridge"). It also shows what missing the anchor train costs ("+30 min"). If only one feeder works, the row is marked
"no spare".

### Journey

Choosing a row makes it the **journey**. Ranking switches off and the screen shows one card with that journey's live
data: where I am in it, platform, delay, expected arrival. Nothing is re-planned.

- The journey lives in the page address, so the link can be sent to someone at home. The browser also remembers it.
- On a route with a frequent leg, the journey pins the anchor train only. The card lists the feeders that still make
  it: "18:05 · 18:08 planned · 18:11 last".
- If a pinned train is cancelled, the card says so and offers a button back to the board.
- A journey ends ten minutes after its last train arrives, or when I unpin it.

### Other behaviour

- Refresh every 30 seconds while the page is visible; pause when hidden.
- A "last updated" stamp, amber when anything on screen is stale.
- The server's clock is the only clock. Each response carries its own "now", and the page counts down from that plus
  the time since it arrived.
- With no connection, show the last response with a stale warning, not a blank page.
- Installable to the home screen. Light and dark themes follow the system.

## Config

Routes are written by hand in one YAML file. The backend validates it at startup and refuses to start if it is wrong.
Config holds a list of **trips**; v1 has one.

```yaml
stations:
  WAT: { name: Waterloo }
  WAE: { name: Waterloo East }
  CLJ: { name: Clapham Junction, min_connection: 10 }
  LBG: { name: London Bridge, min_connection: 4 }
  EWW: { name: Ewell West }
  EPS: { name: Epsom }

trips:
  - id: home
    label: Home
    start_point: Waterloo area
    walk_minutes: { WAT: 8, WAE: 7 }   # placeholders
    routes:
      - id: wat-direct
        label: Waterloo direct
        legs:
          - { from: WAT, to: EWW, mode: scheduled }
      - id: wat-clj
        label: via Clapham Junction
        legs:
          - { from: WAT, to: CLJ, mode: frequent }
          - { from: CLJ, to: EPS, mode: scheduled, operator: SN }
      - id: wae-lbg
        label: via London Bridge
        legs:
          - { from: WAE, to: LBG, mode: frequent }
          - { from: LBG, to: EPS, mode: scheduled, operator: SN }

thresholds:
  horizon_minutes: 90
  axis_minutes: 70
  corridor_lookback_minutes: 20
  corridor_forecast_trains: 3
  worth_it_minutes: 5
  max_rows: 6
  journey_linger_minutes: 10
```

A route's destination is where its last leg ends. A route has at most one frequent leg, and it comes first.

A leg can be limited to one operator. The Southern legs are, because Waterloo's own Epsom trains also run from
Clapham Junction to Epsom and would otherwise be offered as something to change onto.

## Live data

**Not connected yet.** The app currently runs on the fake feed described below. The live feed is the next piece of
work and needs the marketplace account.

All live data will come from the **staff version** of the Live Departure Board on the Rail Data Marketplace. It is free
and open to all registered users. It was chosen over the public version because it gives every train a stable ID and
real arrival and departure times, which the corridor and the journey both need.

Two subscriptions, each with its own key and base address:

| Product | Used for |
|---|---|
| Live Arrival and Departure Boards - Staff Version | Anchor trains, feeders, and recent arrivals for the corridor |
| Query Services and Service Details | Following one train by its ID |

Operations (from the published specification, version `20220120`):

- `GetArrDepBoardWithDetails/{crs}/{time}` with `filterCRS`, `filterType`, `numRows`, `timeWindow`.
- `GetServiceDetailsByRID/{rid}`.

The key goes in an `x-apikey` header. The browser never calls the marketplace; the keys stay on the server.

**Not yet proven.** Nobody has confirmed that the staff products work for a new subscriber today. Connecting the
live feed starts with a trial. If it fails, the fallback is the public version: three subscriptions (departures, arrivals, service
details), trains matched by scheduled time, and a corridor built from forecasts only.

### The feed interface

The rest of the app talks to a feed through three calls: the trains between two stations around now, one train by
its ID, and when the feed last answered. Anything that provides those can be the feed. `FEED` in the environment
picks which one runs.

### Fake feed

`FEED=fake` (the default) serves a made-up timetable that repeats every hour and roughly follows the real weekday
evening pattern. It needs no account and no network. Each train's lateness is derived from its ID, so it does not
change between refreshes.

- Three made-up days: `normal`, `delays`, and `disrupted` (half of Waterloo's Epsom trains cancelled, the rest 20 to
  34 minutes late). `FAKE_SCENARIO` sets the default.
- Two extra query parameters, accepted only with the fake feed: `scenario=` picks the day and `at=` pretends it is
  another time (`17:10`, or an ISO date-time). The page passes both through from its own address, so
  `/?at=17:10&scenario=disrupted` shows a bad evening at any time of day.
- The page shows a "made-up trains" note whenever the fake feed is in use.

### Live client (to build)

- One async HTTP client with typed response models. All parsing lives in one module.
- Cache each response in memory for 30 seconds, keyed by operation and parameters.
- Share identical requests that are in flight, so several open tabs do not multiply calls.
- On 429 or a server error: back off, serve the last good response, and mark it stale. Sporadic 429s have affected
  every user of the marketplace since December 2025, at very low request rates, so this path will be used.
- The cache, the shared requests and the back-off are already built and tested as a wrapper around any feed. The
  fake feed does not need it, so it is not switched on yet.
- Each route goes stale on its own. Rows from a route whose data failed use the last good copy and carry a "stale"
  mark; the rest are fresh.
- One refresh costs about seven calls. The set of calls is fixed by config, so the load on the marketplace does not
  grow with visitors.

## Engine

A pure module with no I/O: boards, config and "now" in; ranked options out. It never reads the clock.

1. **Anchor trains.** For each route, take the trains on its scheduled leg within the horizon.
2. **Corridor delay.** For each frequent leg, the median lateness of trains that arrived at the **interchange** in
   the lookback window, together with the next few forecasts. Never below zero.
3. **Feeders.** A train on the frequent leg is a **feeder** for an anchor train if it arrives at least the minimum
   connection time before the anchor train's scheduled departure. Its arrival is taken as the later of its own
   estimate and its scheduled arrival plus the corridor delay. The anchor train is always assumed to leave on
   schedule, even when it is shown as late.
4. **Planned feeder.** The one before the last feeder, so the last is the **spare feeder**. With one feeder, plan on
   it and mark the option "no spare". With none, drop the option.
5. **Leave-in.** The first train's departure (estimated if known, else scheduled), minus the walk, minus now. Keep
   the option until that train has departed.
6. **Arrival.** The anchor train's estimated arrival at the destination, else its scheduled one.
7. **Rank.** By arrival; then fewer changes; then later leave-in.
8. **Worth it.** Hide an option with a change unless it arrives at least `worth_it_minutes` before every catchable
   option with fewer changes. Then apply the row cap.
9. **Label.** Best and fallback, as described under Board.
10. **If missed.** For an option with a change, the extra minutes if the next anchor train on that route is taken.

A growing corridor delay moves the planned feeder earlier, so leave-in falls. There is no "tight change" or "missed
connection" state.

## API

The page renders what it is given. All arithmetic happens on the server.

| Method | Path | Returns |
|---|---|---|
| GET | `/api/options?trip=home` | Ranked options, other ways home, axis bounds, "now" |
| GET | `/api/journey?route=…&train=…` | Live data for one journey |
| GET | `/api/config` | Stations, trips and routes, for labels |
| GET | `/api/health` | Liveness, and the age of the last successful upstream call |

`trip` is optional and defaults to the first trip. With the fake feed, `/api/options` and `/api/journey` also take
`scenario` and `at`.

`/api/journey` accepts only train IDs the server has seen on that route's boards. It reads those boards before it
looks, so a journey link keeps working after a restart for as long as the train is still on a board.

The exact shape is in [openapi.json](../openapi.json), which is generated from the backend's models. A shortened
response from `/api/options`:

```json
{
  "now": "2026-12-06T17:52:00Z",
  "trip": "home",
  "stale": false,
  "fake": true,
  "axis": { "start": "2026-12-06T17:52:00Z", "end": "2026-12-06T19:02:00Z" },
  "options": [
    {
      "id": "wat-direct:20261206PKX1809",
      "route_id": "wat-direct",
      "label": "Waterloo direct",
      "changes": 0,
      "in_main": true,
      "tags": ["best"],
      "stale": false,
      "status": "delayed",
      "delay_minutes": 3,
      "leave_by": "2026-12-06T18:04:00Z",
      "leave_in_minutes": 12,
      "catchable": true,
      "first_station": "WAT",
      "scheduled_departure": "2026-12-06T18:09:00Z",
      "expected_departure": "2026-12-06T18:12:00Z",
      "platform": "3",
      "destination": "EWW",
      "scheduled_arrival": "2026-12-06T18:38:00Z",
      "expected_arrival": "2026-12-06T18:41:00Z",
      "train": "20261206PKX1809",
      "planned_feeder": null,
      "spare_feeder": null,
      "if_missed_minutes": 14,
      "segments": [
        { "kind": "walk", "start": "…", "end": "…" },
        { "kind": "train", "origin": "WAT", "to": "EWW", "start": "…", "end": "…", "delay_minutes": 3 }
      ],
      "corridor": null
    }
  ],
  "other_ways": [
    {
      "route_id": "wae-lbg",
      "label": "via London Bridge",
      "unavailable": false,
      "later_by_minutes": 41,
      "option": { "…": "the route's best option, in the same shape as a row above" },
      "corridor": {
        "leg": "WAE-LBG",
        "typical_delay_minutes": 2,
        "samples": [
          { "delay_minutes": 0, "kind": "actual", "due": "2026-12-06T17:48:00Z" },
          { "delay_minutes": 3, "kind": "forecast", "due": "2026-12-06T17:57:00Z" }
        ]
      }
    }
  ]
}
```

Every option is in `options`; `in_main` says whether it belongs in the short list, so "show all" needs no second
request.

Times are ISO 8601 in UTC; the page formats them for London. The schema is generated from the backend's models, and
CI fails if the committed `openapi.json` differs from the generated one.

## Architecture

Two containers.

- **api**: Python 3.13, managed with uv. FastAPI, httpx, Pydantic. Modules: `config`, `trains` (what a feed tells
  us), `feed` (the interface, the fake feed, the caching wrapper, later the live client), `engine` (no I/O),
  `planner` (fetches boards and calls the engine), `api`.
- **web**: Angular 22 with standalone components and signals; no component library. nginx serves the built page and
  passes `/api/` to the api container.

The API client in the frontend is generated from `openapi.json` with `ng-openapi-gen`.

## Repo layout

```
leg-it/
  CONTEXT.md
  docs/design.md  docs/adr/
  backend/
    pyproject.toml
    src/legit/  api/ engine/ feed/ config.py trains.py planner.py main.py openapi.py
    tests/
    Dockerfile
  frontend/
    src/app/  api/ (generated)  core/ board/ option-row/ timeline-bar/ corridor-strip/ journey/ updated-stamp/
    nginx.conf
    Dockerfile
  config/routes.yaml
  openapi.json
  compose.yaml            # production
  compose.dev.yaml        # development
  devserver.toml
  .env.example
  README.md
  .github/workflows/ci.yml  .github/dependabot.yml
```

## Development

`devserver up` runs `compose.dev.yaml`. There are no per-repo dev scripts.

- `devserver.toml` sets the project name `leg-it`, so the page is at `https://web-main.leg-it.dev.localhost`.
- Only the web service has `ports:`. The api service stays internal behind the dev server's proxy.
- Both services have a `healthcheck:` with a short `start_interval`; that is how devserver knows they are ready.
- Plain `docker compose -f compose.dev.yaml up` also works; the page is then on `localhost:4200`.
- Tasks in `devserver.toml`: `test`, `lint`, `gen-api`, each also split into backend and frontend.
- `devserver expose` puts the page on the phone over HTTPS, which the installable app needs.

The fake feed lets the page and the tests run with no connection and no key.

## Settings and secrets

- From the environment today: `FEED`, `FAKE_SCENARIO` and `ROUTES_FILE`. The live feed will add one key and one
  base address per marketplace product.
- `.env` is ignored by git; `.env.example` lists every variable.
- CI never calls the marketplace and needs no key.

## Testing and CI

| Layer | Tool | Covers |
|---|---|---|
| Engine | pytest | Feeders, planned and spare, leave-in, corridor median, worth-it rule, ranking, cancellations, midnight |
| Fake feed | pytest | Timetable shape, stable lateness, scenarios, looking a train up by ID |
| Caching wrapper | pytest | Cache, shared requests, stale fallback, back-off |
| Live client (to build) | pytest with respx | Parsing, 429 handling |
| API | pytest with FastAPI's test client | Response shape, bad config, health, journey lookups |
| Contract | script | `openapi.json` and the generated client are up to date |
| Frontend | Vitest | Refresh and pause, row rendering per status, timeline geometry |
| End to end (last, not built) | Playwright | The whole stack on the fake feed at phone width |

GitHub Actions, on every push and pull request: backend (ruff, mypy strict, pytest), frontend (lint, format check,
tests, build), contract. On main, both images are built for amd64 and pushed to `ghcr.io/r89m/leg-it-api` and
`ghcr.io/r89m/leg-it-web`, tagged with the commit and `latest`. Actions are pinned to commit SHAs. Dependabot keeps
dependencies current.

## Deployment

- The Unraid server, behind Nginx Proxy Manager. Only the web container publishes a port; the proxy host is pointed
  at it by hand.
- Updating is `docker compose pull && docker compose up -d`, run by hand.
- Public, with no sign-in. The app holds no personal data and its upstream load is fixed.
- Logs go to stdout: one line per upstream call with operation, status, latency and whether the cache answered.
- It takes over `trains.hannard.uk` when the old app is retired.

Once the live feed works, a recording switch is worth adding: during commuting hours the backend would save raw
upstream responses to a mounted folder, and those become test fixtures for the live client. It is not built.

## Milestones

The order changed during the build: the live feed was moved to the end so that everything else could be built and
used on the fake feed first.

| # | Milestone | State on 6 December 2026 |
|---|---|---|
| 1 | **Skeleton.** Repo, both projects, both Dockerfiles, `compose.dev.yaml`, CI | Built. CI is written but has never run, because the GitHub repo does not exist yet |
| 2 | **Data in.** Feed interface, fake feed, cache and back-off | Built on the fake feed. The live client, the trial and the recorder are still to do |
| 3 | **Engine, direct route.** Leave-in, ranking, late rows, cancellations | Built |
| 4 | **Frequent legs.** Corridor, planned and spare feeders, the worth-it rule, other ways home | Built. The `disrupted` day puts a Southern route in the main list |
| 5 | **Board.** Rows, timeline bars, corridor strip, refresh and stale states | Built |
| 6 | **Journey.** Pinning, the card, the shareable link | Built |
| 7 | **Ship.** Installable app, production compose, proxy host | App and compose built, and the production images run locally. Not deployed |
| 8 | **End to end.** Playwright against the fake feed in CI | Not started, on purpose: the screen may still change |
| 9 | **Live feed.** Staff feed trial, live client behind the feed interface, recorder | Not started. Needs the marketplace account |

## Still to settle

- [ ] Do the staff products work for a new subscriber? (Trial at the start of milestone 9.)
- [ ] Do recent arrivals on a staff board carry actual arrival times as the specification says?
- [ ] The real walk times to Waterloo and to Waterloo East. The config has 8 and 7 as placeholders.
- [ ] The London Bridge minimum connection time. 4 minutes comes from one source; check it on a real evening.
- [ ] Rows are in arrival order, so a greyed "should have left" row or a cancelled row can sit above the best row.
      Is that right, or should the best row always be first?
- [ ] On the Clapham Junction route the planned feeder can be Waterloo's own Epsom train. It is correct but reads
      oddly. It only shows under "other ways home" on a normal evening.

## Only Richard can do

- Register on the Rail Data Marketplace and subscribe to the two staff products.
- Create the GitHub repo `r89m/leg-it`.
- Add the proxy host in Nginx Proxy Manager.
