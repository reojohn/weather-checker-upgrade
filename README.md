# Phase 7 — current setup

Follow [Phase 7 installation and validation](PHASE_7_PERFORMANCE_SECURITY.md) for the clean replacement package, one-time Vite security upgrade, dependency checks and local testing. The earlier sections below are historical development notes, not current setup instructions.

# Weather Checker — Phase 5

A clean React + Vite frontend and FastAPI backend migrated from the original Weather Checker project. No legacy credentials or Git history are included. Phase 3 restores legacy functionality. Phase 4 adds the atmospheric UI without changing backend API contracts.

## Updating from Phase 4.1 (current)

Stop both server windows and the startup window. Back up the project, then extract the Phase 5 changed-files ZIP directly into the root. Keep the Phase 4.1 local JPEG assets and existing environment. Replace matching files. No new npm or Python packages or API keys are required. Launch `Start System.bat`, which now checks the backend version (5.0.0). The existing frontend package version remains unchanged to avoid unnecessary lockfile churn. Ctrl+F5 the page.

Phase 5 adds:
- Seven-day outlook with daily totals and maximum wind; 24 hourly model time steps (including the current hour), with temperature, rain probability, humidity and wind chart selectors.
- Additional atmospheric conditions, with missing values shown as unavailable.
- Independent Open-Meteo/CAMS air quality endpoint, US AQI categories, pollutant concentrations (µg/m³), and attribution. Model data is not a local station reading.
- Browser-local favorites and recent city selections, with explicit save/remove/clear. GPS locations are not automatically added to recent history when first detected. Explicitly saving one stores coordinates in that browser.
- Approximate lunar phase from the mean synodic cycle, not an ephemeris or location-specific moon orientation.
- Opt-in RainViewer historical radar over existing Leaflet map. Only supported past frames, up to roughly 2 hours, native zoom 7, no nowcast, coverage may be absent, blank overlay does not prove dry conditions. Select individual frames; no automatic playback or prefetch. Radar failures do not affect the geographic map. Free use is for personal, educational and small-scale community projects; see https://www.rainviewer.com/api/transition-faq.html and https://www.rainviewer.com/api/weather-maps-api.html.
- PWA manifest and local icons; production-only service worker caches only a static offline message, not weather, radar or map data. Browser install support varies. For an install test, stop the dev server, run `npm run build` and `npm run preview` from frontend while the backend runs, then use a compatible browser's install menu. HTTPS is required for deployed service workers.
- Official alerts remain unsupported by the selected weather provider. Official links and forecast guidance remain clearly separate.

New endpoints: `/api/air-quality?lat=14.5995&lon=120.9842` and `/api/radar`. Existing endpoints remain compatible; `/api/weather` adds hourly and atmospheric fields and returns seven days. The existing bounded ten-minute cache also covers new provider requests. Weather/air quality use separate requests; radar is requested only on demand. Open-Meteo free service is non-commercial and subject to usage limits and no uptime guarantee. See https://open-meteo.com/en/pricing and https://open-meteo.com/en/docs/air-quality-api.

Phase 5 validation: 12 backend tests (mocked provider responses), 19 frontend unit tests, source parsing, ZIP integrity. Live provider access and npm registry were unavailable in the development environment, so production build, radar tile rendering, installability, Windows startup and actual browser behavior remain to be verified locally. Phase 6 will refine mobile; Phase 7 will harden quotas, concurrency and performance; Phase 8 covers end-to-end tests.

## Updating from Phase 3 (historical)

Stop the frontend and backend, back up your project, and extract the Phase 4 changed-files ZIP into the project root, replacing matching files. Start with the existing Start System.bat. No new npm or Python packages or credentials are required. The backend remains version 3.0.0 intentionally. The sky artwork is locally bundled, procedural, and illustrative, not a photo or a live satellite image. The curve uses actual daily high temperatures, scaled to fit its display; missing values leave gaps. Check search, location, temperature units, both themes, and the sidebar plus the existing map, city cards, sun path and advisories. Mobile layout is preliminary until Phase 6.

## Updating from Phase 2 (historical)

1. Close both local server windows. Back up your current project.
2. Extract the Phase 3 changed-files ZIP directly into your existing `weather checker upgrade` folder, preserving folder paths and replacing matching files. Keep your existing `.venv`, `node_modules`, and `package-lock.json`. Do not restore legacy `.git` or exposed keys.
3. Double-click the updated `Start System.bat`. It now runs `npm install` even if Vite is already installed, so Leaflet is added and the lockfile is reconciled. Internet access is required.
4. Check search, location permission, both temperature units and themes, map pan/zoom/recenter, all city cards, UV, sun path, and advisories. Map tile availability and upstream weather data depend on external services.

## Windows startup (fresh installation)

1. Keep the original ZIP as a backup. Extract this archive into a **new empty folder**, or move the old `.git`, `index.html`, `index.css`, `index.js`, and `html draft.txt` out of your existing folder before extracting. Never copy old `.git` into the new repo. Do not delete your only backup.
2. Install Node.js 20/22 LTS and Python 3.10–3.13 if needed. Internet access is needed for the first dependency install and live weather.
3. Double-click `Start System.bat`. It creates a virtual environment, installs dependencies, starts two local servers, checks readiness, and opens the dashboard. Close both server windows to stop.
4. Frontend: http://127.0.0.1:5173 ; API docs: http://127.0.0.1:8000/docs . No API key needed for the local Open-Meteo foundation.

Manual startup (two terminals, from the project root):

```bat
cd backend
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bat
cd frontend
npm install
npm run dev
```

## API

- `GET /api/health` — local service readiness, not upstream weather status.
- `GET /api/locations?q=Manila` — geocoding candidates.
- `GET /api/weather?lat=14.5995&lon=120.9842` — current weather, local dates, seven days (including today), solar times, hourly modeled UV, daily peak UV, and official-alert availability. Metric internally.
- `GET /api/cities?group=primary` — first six cities; `group=more` — remaining 15 cities. Each group uses one multi-coordinate HTTP call and a ten-minute backend cache. Providers may count each location separately for usage limits.

Open-Meteo model-based data is used for this keyless, personal/non-commercial development foundation. Check the provider terms and usage limits before commercial deployment: https://open-meteo.com/en/terms and https://open-meteo.com/en/docs. Original OpenWeather and Google Maps credentials are intentionally not included; rotate or revoke them separately. There is no automatic fallback to made-up data. Official alerts are not supported by this provider, so the UI explicitly says unavailable. The Leaflet base map uses OpenStreetMap tiles with visible attribution, pan, zoom, recenter, retry, and an external link. The base map is geographical; Phase 5 adds an optional separate historical radar overlay. Review tile policy before public deployment: https://operations.osmfoundation.org/policies/tiles/. Browser geolocation requires localhost or HTTPS and permission. Labels are approximate nearest catalog cities within 20 km, not reverse-geocoded addresses. The actual GPS coordinates are used for the weather and map. Coordinates are approximate city centers. Location requests are sent to the provider via the backend; no database or account is needed. Cache is bounded and in-memory (10 minutes); concurrent misses can still duplicate requests. Main weather and visible city groups refresh every 10 minutes while the tab is visible. Refresh buttons may return cached data. Solar path is illustrative daylight progress, not physical solar position; midpoint is estimated local solar noon. Missing UV or solar values are clearly marked unavailable. Forecast indicators are app-defined guidance, not official warnings. A public deployment will need additional rate limiting, provider review, CORS/hosting setup and testing.

## Testing

```bat
cd backend
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

```bat
cd frontend
npm test
npm run build
```

8 mocked backend tests and 13 Node unit tests pass in the Phase 4 development environment. Phase 4 adds tests for sky selection, the forecast curve and missing daily highs. They cover weather and UV mapping, batch grouping, cache behavior, failures, validation, temperature, solar timing, approximate GPS labels, forecast indicators and dates. JSX syntax checks passed. npm registry DNS was unavailable, so Vite build and real browser rendering remain unverified in this environment. The Phase 3 core data and map display were visually confirmed by the user before the redesign. `npm install` generates the lockfile; retain it for reproducibility. Production deployment is not configured in this phase.

## Roadmap

1. Source inspection — complete.
2. React + FastAPI migration and startup BAT — core local startup and weather display confirmed.
3. Functional restoration — core features visually confirmed; remaining regression checks planned. Direct official alert feed is not supported by the chosen provider; links to official sources and forecast indicators are provided instead.
4. Premium UI/UX redesign — initial design visually confirmed; Phase 4.1 refinements implemented, local verification pending.
5. Advanced features.
6. Mobile optimization.
7. Performance and security hardening.
8. System testing.
9. New independent GitHub repository and deployment.

Do not publish the original Git history. When ready, initialize a fresh repository in this clean folder, review tracked files and connect a new remote.

## Phase 4.1 — cinematic refinements

Apply this patch over the working Phase 4 project; stop both servers before extraction. Existing backend files, npm dependencies, environment settings, and Start System.bat are unchanged.

- Improved glass panels, sky contrast, transitions, SVG weather icon gradients, active navigation styling, interactive forecast selection, UV band indicator, solar horizon and city cards.
- The dark map is a CSS treatment of existing OSM raster tiles, not a new map service. Standard map can be selected for unmodified map colors. Attribution, markers, zoom and pan are retained.
- The local sky asset patch bundles five AI-generated cinematic JPEG backgrounds and an enabled `photos.json` manifest in `frontend/public/skies/`. These illustrations are not live sky images or real photographs. The existing WebP artwork remains as a fallback. No external photo downloads or installer are needed. Artwork credits are linked from the footer.
- Apply the local sky asset ZIP after Phase 4.1, replacing matching files. The old `Install Sky Photos.bat` and `tools/install_sky_photos.py` can be deleted; they are not required by the app. Do not rerun the legacy downloader. Refresh the frontend with Ctrl+F5. If assets remain cached, restart the frontend.
- Launch the existing `Start System.bat`. Refresh the page. Verify forecast selection, UV marker, dark/light theme, standard map toggle, navigation, city weather, and solar information.
- No backend logic was changed. Unit and syntax checks are not substitutes for browser verification; the local environment has no npm dependencies or usable external download connectivity.
