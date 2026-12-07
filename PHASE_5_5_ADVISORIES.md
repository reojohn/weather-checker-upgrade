# Phase 5.5 — PAGASA official CAP advisories

Apply over Phase 5.4. Stop both servers, extract the ZIP at the project root, and start using the existing Start System.bat. No additional dependencies, API keys, or schema changes. Existing backend health version remains 5.0.0 to preserve startup compatibility.

New endpoint: GET /api/advisories?lat=14.5995&lon=120.9842&country=Philippines

The service reads the WMO-registered PAGASA CAP feed at https://publicalert.pagasa.dost.gov.ph/feeds/ with HTTPS verification enabled. It caches the national feed for five minutes (one minute on failure), filters actual public CAP records, removes expired and superseded records, and checks published polygon/circle coverage. Entries without valid expiry or verifiable geometry are not represented as confirmed current local warnings. Future onset entries are separately labeled. International locations are not automatically supported. The feed may not contain all official warnings. Consult official PAGASA bulletins and regional services directly. No empty or failed result should be considered an all-clear. The dashboard polls while visible every five minutes; manual refresh may reuse the server cache.

The upstream feed was inaccessible in the development environment; live delivery and the exact upstream RSS/CAP format have not been verified. The implementation supports RSS/Atom links or embedded CAP XML and accepts HTTPS links on the registered feed host only. Nonmatching links, failed documents, and incomplete records are handled conservatively. No certificate checks are disabled. The app is not an emergency notification service.

Tests: 20 backend (including 8 advisory tests using fixtures/mocked transport), 25 existing frontend unit tests, JSX syntax checks. Full browser integration and upstream delivery require local verification.
