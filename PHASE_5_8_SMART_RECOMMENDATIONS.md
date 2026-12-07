# Phase 5.8 — Smart Weather Intelligence

Apply this changed-files patch over Phase 5.7. Stop both servers before replacing files and restart with the existing `Start System.bat`. No new dependencies or credentials. API version remains 5.0.0 for startup-script compatibility. Verify POST `/api/recommendations` in `/docs` and test the new Recommendations sidebar section. The endpoint takes a bounded weather snapshot, not location coordinates, and performs no upstream requests. It does not persist input. AQI is fetched once per refresh through a shared React hook.

## Behavior and safety
- Daily preparation, clothing, essential items, UV protection, heat, rain, air quality, wind and visibility precautions.
- Activity suitability: walking, cycling, exercise, laundry, travel and indoor alternatives. Labels describe model-based planning, not guarantees.
- Two consecutive full modeled daylight hours, with temperature 12–30 °C, apparent temperature 12–31 °C, UV below 3, rain probability at most 25%, zero modeled precipitation, wind below 25 km/h, and non-precipitating clear/cloudy conditions. These are conservative application-defined preferences, not official thresholds for safety. Missing hourly inputs, daily storm forecasts or missing sunrise/sunset prevent candidate selection for those hours. Current warnings (including uncertain local CAP entries), relevant regional watches, current storms, current AQI >=101, a pending official check, or stale weather suppress windows. Future AQI, future warning changes, gusts and route conditions are not predicted by the window. No safe-window claim is made.
- Regional watches are potential matches only. Official instructions take precedence. Unavailable official feeds remain unknown, not all-clear. Forecast-only planning windows may be displayed when official coverage is incomplete, clearly qualified.
- Current readings older than two hours relative to the selected local clock are treated as stale; AQI is omitted if stale or from a different timezone. Times are provider wall-clock labels and do not resolve repeated DST hours.
- The new section is above Hourly Forecast; other features retain their previous components and API routes. Browser refreshes, city changes, advisory updates and air quality updates cause recomputation. Manual retry for recommendation errors.

## References
- WHO UV guidance: https://www.who.int/health-topics/ultraviolet-radiation
- NWS lightning safety: https://www.weather.gov/safety/lightning-safety
- EPA AirNow AQI: https://www.airnow.gov/aqi/aqi-basics/

## Verification
35 backend tests and 32 frontend unit tests passed. Modified JSX parsed successfully with TypeScript's parser. Live provider requests, complete Vite production build, browser rendering and Windows startup still require local verification. Test city switching, Celsius/Fahrenheit display, a warning state, a missing-data state, timeline, AQI retry, and navigation.
