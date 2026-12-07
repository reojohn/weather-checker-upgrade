# Phase 5.6 — Regional PAGASA fallback

Apply over Phase 5.5. Stop all running Weather Checker server windows, extract this archive into the project root, and start Start System.bat. Refresh the browser. No new dependencies or API credentials. The backend health version remains 5.0.0 for compatibility with the startup script.

Primary: WMO-registered PAGASA CAP. If it is unavailable, partial, or has no current geometrically matched local entry, the backend reads five fixed official PAGASA regional pages in parallel and caches results for five minutes. The API preserves the primary status and items and adds a separate fallback object. Refresh uses the existing caches, not a forced upstream request. The page fetch has bounded time and size, TLS verification, and no redirects. The regional parser recognizes only the observed dated Thunderstorm Watch / Information format with an explicitly stated hourly outlook window. It rechecks dates when returning cached notices. This is a limited HTML reader, not a complete alert API. Unknown formats, undated notices, PDFs, and rainfall warnings are not parsed automatically. Region pages may change structure or block requests. Name mentions are reading aids, not polygon matches; all regional cards remain separate from confirmed CAP warnings. The end of the outlook is derived from the published hours, not an official expiry. An empty result never establishes safety.

PANaHON is linked directly. The publicly inspectable HTML contains an old sample warning; a reliable live data interface has not been verified, so it is not automatically scraped. Official links remain usable for checking all warning types. Forecast guidance is separate.

Sources: https://pagasa.dost.gov.ph/regional-forecast/nlprsd ; /ncrprsd ; /slprsd ; /visprsd ; /minprsd ; https://panahon.gov.ph/ .

Test URL: http://127.0.0.1:8000/api/advisories?lat=14.5995&lon=120.9842&country=Philippines&place_name=Manila

Inspect fallback.status, fallback.sources and fallback.items when CAP is unavailable. A read page may contain zero recognized notices; this is not a no-warning declaration. Backend tests (25) and frontend unit tests (25) passed; JSX syntax parsed. Live HTML retrieval in the development container failed DNS resolution, so real HTML extraction, Vite build and Windows browser testing remain to be verified locally. Source format was inspected via public web page text, not raw HTML.
