# Weather Checker — Vercel deployment

This configuration targets the Phase 7 + 7.1 source. It adds only deployment settings and ignore rules; keep the locally upgraded frontend package.json and package-lock.json. Do not restore the old Vite 6.3.6 lockfile. The standard Windows startup remains unchanged.

## Before publishing

- Use the new clean project, not the Phase 6 backup or original repository. Check that there is no inherited .git history. Rotate/revoke the legacy OpenWeather and Google Maps credentials separately.
- In frontend, run `npm ls vite`, `npm test`, `npm run build` and `npm audit --audit-level=high`. The intended Phase 7 Vite pin is 6.4.5; if still at 6.3.6, run the Phase 7 startup dependency setup or install the patched pin with `npm install --save-dev --save-exact vite@6.4.5`. Review audit findings, do not blindly use npm audit fix --force. Commit the resulting manifest and lockfile together.
- Review `git status --short` and `git diff --cached --name-only`. Never stage secrets, legacy files, backups, dependencies, or virtual environments.
- Use `git init -b main` for a new local repository, then stage and commit the clean project, set the new remote, and push main. If .git exists, inspect it before continuing; do not force push or reuse the legacy history.

## Vercel: backend first

Import `reojohn/weather-checker-upgrade`. Name the backend `weather-checker-api` (or an available alternative), select FastAPI and set Root Directory to `backend`. Leave build/install/output overrides disabled. Vercel detects `app/main.py` and reads `requirements.txt`. Use Python 3.12 (the platform default) or another supported compatible runtime. Enable Fluid compute if necessary. The configuration sets a 60-second function limit, allowing advisory timeouts to finish.

Set `WC_ALLOWED_ORIGINS` to the intended production frontend origin, e.g. `https://weather-checker-upgrade.vercel.app`, without `/api` or a path. Use the actual domain when assigned; multiple explicit origins may be comma-separated. Do not use a wildcard. The production backend must be reachable without Vercel login for public browser requests; previews may remain protected.

After deploying, copy the actual production backend domain and test `/api/health`, `/api/weather?lat=14.5995&lon=120.9842`, and `/api/air-quality?lat=14.5995&lon=120.9842`. A working health check alone does not confirm external provider access.

## Vercel: frontend

Create a second project importing the same GitHub repo. Name it `weather-checker-upgrade` (or an available alternative), select Vite, Root Directory `frontend`, Build Command `npm run build`, Install Command `npm ci`, Output Directory `dist`, Node.js 22.x if available. Set `VITE_API_BASE_URL` to the actual production backend origin, e.g. `https://weather-checker-api.vercel.app` (no `/api` suffix). This value is public and embedded during the frontend build, not a secret. Deploy, verify the assigned frontend origin, and update `WC_ALLOWED_ORIGINS` on the backend if it differs. Redeploy whichever project has changed environment variables. Local development continues using the existing Vite proxy when VITE_API_BASE_URL is unset.

## Production smoke tests

Open the public frontend using HTTPS, verify city search, all forecasts, location permission, AQI, recommendations, saved locations, map styles and radar, sun/moon, local/nationwide advisories, responsive layout, favicon and PWA install. Check browser Network and Console for HTTP errors and CORS errors. Verify actual live data; the CAP upstream may remain unavailable, regional fallback is not a complete warning feed, and radar depends on provider coverage. Confirm `npm run build` and deployed logs. Browser-local saved cities/preferences do not migrate automatically from localhost to the new domain.

## Public-use constraints

For personal non-commercial portfolio use, review Vercel Hobby terms and all provider terms/quotas: https://vercel.com/docs/plans/hobby ; https://open-meteo.com/en/terms ; https://operations.osmfoundation.org/policies/tiles/ ; https://www.rainviewer.com/api/weather-maps-api.html ; Esri World Imagery terms/attribution. Public use is not an unconditional license for all tile sources. Limit usage or disable a provider if the applicable terms do not permit the intended deployment. No paid service is introduced by this patch. Vercel and provider quotas may restrict access; existing in-memory cache/rate limits apply per instance, not globally. Review Vercel Firewall, monitoring and shared rate limits before scaling. Do not log precise location data unnecessarily; check hosting logs and disclose location data handling. No live Vercel deployment is performed by this patch.
