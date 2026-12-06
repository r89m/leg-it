# Leg It

A phone-first page that answers one question at the office door: which train gets me home soonest, and when must I
leave to catch it?

- [docs/design.md](docs/design.md): what it does and why, and what is built so far.
- [CONTEXT.md](CONTEXT.md): what the words mean (option, anchor train, feeder, leave-in, and so on).

**The trains are made up for now.** The live Rail Data Marketplace feed is not connected yet. See
[Connecting the live feed](#connecting-the-live-feed).

## Run it

With devserver:

```bash
devserver up -d
```

The page is at `https://web-main.leg-it.dev.localhost`. Both containers reload when the code changes.

Dependencies are the exception. Frontend packages are installed when the web container starts, so restart it after
changing `package.json`; until then the page keeps showing the last build that worked. Backend packages are built
into the api image, so rebuild it after changing `pyproject.toml`.

Without devserver:

```bash
docker compose -f compose.dev.yaml up
```

The page is then at `http://localhost:4200`.

## The made-up trains

The fake feed serves a timetable that repeats every hour and roughly follows the real weekday evening pattern. Two
things in the page address change what it shows:

| Address | Shows |
|---|---|
| `/?at=17:10` | The board as if it were 17:10 today |
| `/?scenario=delays` | A day of small delays |
| `/?scenario=disrupted` | Half of Waterloo's Epsom trains cancelled, the rest badly late |
| `/?at=17:10&scenario=disrupted` | Both |

The links in the note at the foot of the board switch between the three days. `FAKE_SCENARIO` in `.env` sets the
default day.

## Checks

```bash
devserver run test
```

```bash
devserver run lint
```

Each also has a `-backend` and `-frontend` version, for example `devserver run test-backend`. They run on the host,
so they need [uv](https://docs.astral.sh/uv/) and Node. The same commands without devserver are in
[devserver.toml](devserver.toml).

## After changing the API

The Angular client in `frontend/src/app/api/` is generated from [openapi.json](openapi.json), which is generated from
the backend's models. After changing a response model or a route:

```bash
devserver run gen-api
```

Commit both. CI fails if either is out of date.

## Where things are

| Path | What |
|---|---|
| `config/routes.yaml` | Stations, trips, routes, walk times and thresholds. Edited by hand; the backend refuses to start if it is wrong |
| `backend/src/legit/feed/` | Where trains come from: the interface, the fake feed, the caching wrapper |
| `backend/src/legit/engine/` | Turns boards into ranked options and journeys. No I/O, never reads the clock |
| `backend/src/legit/planner.py` | Fetches the boards a trip needs and calls the engine |
| `backend/src/legit/api/` | The four endpoints and their response models |
| `frontend/src/app/board/` | The ranked list |
| `frontend/src/app/journey/` | The card for a pinned journey |
| `frontend/src/app/core/` | Refreshing every 30 seconds, the server clock, remembering the pinned journey |

## Production

Two images, built by CI on every push to `main` and pushed to `ghcr.io/r89m/leg-it-api` and
`ghcr.io/r89m/leg-it-web`.

On the server, with [compose.yaml](compose.yaml) and an optional `.env` (see [.env.example](.env.example)):

```bash
docker compose pull
```

```bash
docker compose up -d
```

Only the web container publishes a port (`PORT`, 8080 unless set). Point an Nginx Proxy Manager host at it. Updating
is the same two commands.

The routes file is built into the api image. To change routes without a new image, mount a file over
`/config/routes.yaml` in the api container.

To try the production images from a checkout:

```bash
docker compose up -d --build
```

## Connecting the live feed

What is needed, in order:

1. Register on the [Rail Data Marketplace](https://raildata.org.uk) and subscribe to two products: "Live Arrival
   and Departure Boards - Staff Version" and "Query Services and Service Details". Each has its own key and
   base address.
2. Try both by hand first. Nobody has confirmed they work for a new subscriber.
3. Write `StaffFeed` in `backend/src/legit/feed/`. It has to provide the three calls in
   [feed/\_\_init\_\_.py](backend/src/legit/feed/__init__.py): the trains between two stations, one train by ID, and
   when it last answered. Nothing else in the app needs to change.
4. Wrap it in `CachedFeed` in [main.py](backend/src/legit/main.py) and add the keys to `Settings` and
   `.env.example`.

Until then `FEED=staff` stops the backend at startup with a message saying so.
