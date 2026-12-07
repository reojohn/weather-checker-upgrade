# Phase 6 — Mobile and responsive optimization

Based on the user-uploaded `weather checker upgrade(1).zip` (Phase 5.9), not a reconstruction of older patches.

## Apply
Stop the frontend, extract the changed files into the existing project root, and replace files as prompted. Restart the frontend (or close both servers and run Start System.bat) and hard-refresh. No dependency installation or backend configuration changes are required.

## Changes
- Phone navigation uses an independently controlled, initially closed sticky menu. Desktop navigation retains its collapse behavior. Selecting a section closes the mobile menu; Escape also closes it.
- Search and settings reflow, with touch-friendly controls and a safe-area-aware viewport.
- The daily graph and cards share one horizontally scrollable inner layout on narrow screens. Existing measured-center geometry stays intact. Both daily and hourly lists include overflow-aware previous/next controls and native scrolling.
- Tablet layouts give the map a full-width row. Mobile map controls wrap into a three-column grid; expanded view respects safe areas. On phones, inline map gestures are opt-in to avoid trapping page scroll; +/− buttons remain available, and expanded maps retain full interaction.
- Compact mobile recommendation, UV, AQI, atmospheric, saved location, city, solar, moon/snapshot and advisory layouts. Desktop moon/snapshot arrangement remains intact.

## Verification
- 36 frontend unit tests passed (`npm test`).
- 35 backend regression tests passed (`python -m pytest -q`). Backend files unchanged.
- Chromium rendered actual React 19 components and Leaflet from the uploaded dependency files with a temporary local transpilation harness and mocked provider responses. At widths 320, 360, 390, 430, 768, 1024, 1280, 1600 and 1920 CSS pixels: no document overflow; zero measured forecast dot/card center offset and circular dots. Mobile menu, forecast controls/selection, map gesture toggle, expanded map, satellite mode, mocked radar, appearance and units exercised; no uncaught page errors in that run.
- Not verified: normal Vite production build (uploaded native dependencies are Windows-only), Windows launcher, actual mobile Safari/Android touch hardware, live weather/alert/radar/tile requests and production PWA installation. Existing official-feed coverage limitations remain.
- The uploaded archive includes legacy root-level HTML/CSS/JS and dependency folders. They are not included in this patch; review/remove obsolete credential-bearing files and create clean Git history before Phase 9 publishing.
