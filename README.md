# Algohire QA Engineer take-home – S. Chandrakanth

Public repo: https://github.com/chandrakanth9245-hub/algohire-qa-assessment
Walkthrough video (≤ 3 min): **[TO FILL BY CHANDRAKANTH: Google Drive/Loom link, view access ON]**

## Index
| # | Deliverable | Where |
|---|---|---|
| 1 | This README (index, scope, environment, video, AI note) | `README.md` |
| 2 | Report – Parts 1, 2, 4 (written findings), 6 (bug reports), 7 (strategy) | `report/report.pdf` (source `report/report.md`) |
| 3 | 35 test cases (8 marked "automate first"; all 35 executed on 06-Dec-2026 – 19 Pass, 16 Fail, 0 Not run) | `test-cases/test-cases.xlsx` (+ `.csv`) |
| 4 | Postman collection (32 requests, 9-step chained flow) + environment (secrets blank) | `api/collection.json`, `api/environment.json` |
| 5 | SQL: required queries, 23-check data audit, constraints proof, 5.3 API repro, 5.4 bug report | `sql/queries.sql` (data: `sql/schema.sql`) |
| 6 | Evidence – requests/responses, screenshots, query outputs, run reports | `evidence/` (see `evidence/INDEX.md`) |
| 7 | Automation (bonus) – pytest API tests + Playwright UI test, README | `automation/` |
| – | Scripts used to capture evidence | `tools/` |

## Scope
**In:** public booking site (rooms, reservation, contact), admin area (login, rooms, bookings, messages), the site's own `/ui-api` calls, Restful-booker API (auth, CRUD, filters, docs), the provided SQL data.
**Out / light:** load, security attacks (not allowed), payment provider (none in UI), branding edits (shared env), cross-browser beyond [TO FILL].

## Environment
| Item | Value |
|---|---|
| Website | https://automationintesting.online (hosted, footer "restful-booker-platform v2.2"); not run locally |
| API | https://restful-booker.herokuapp.com |
| SQL | PostgreSQL 17.12 (local) – same script as dbfiddle |
| Scripted runs | Debian 13 Linux · Python 3.13, requests 2.34 · Newman 6.2.3 · Playwright 1.65 headless Chromium 1366×900 · 6 Dec 2026, 14:10–14:30 IST · test-case runs incl. Lighthouse 13.7 and axe-core 14:55–15:20 IST (`evidence/tc/`) |
| Manual browser testing | Chrome 157.0.8103.80 (64-bit) on Windows 11, laptop display 1920×1080 at 125% scale, 6 Dec 2026 (IST); session times listed in Part 2 |

## Top findings (details in report, evidence in `evidence/`)
1. **BUG-01** Reservation page crashes ("This page couldn't load") when the chosen dates are already booked – 409 response body doesn't match what the UI expects.
2. **BUG-12 / BUG-05** Public booking API accepts `depositpaid:true` and a room id that doesn't exist (orphan booking only visible via admin API).
3. **BUG-04 / BUG-06** Restful-booker stores checkout-before-checkin, zero-night stays, and silently turns `2027-02-30` into `2027-03-02`.
4. **DATA-01** Guests charged more than the booking total (double capture on booking 2, over-capture on booking 8).
5. **BUG-09** `checkin` filter is exclusive although docs say `>=`.
6. **BUG-21 / BUG-22** Admin logout does not invalidate the token (old token still returns 200; logout call returns 500) and the token cookie is not HttpOnly/Secure.
7. **BUG-16** Home page shows only the first 3 rooms (`rooms.slice(0,3)`) – rooms added in admin never appear; **BUG-18** guest total (£310) differs from admin Price (270).
8. **BUG-15 / 19 / 20 / 23 / 24 / 25** endless spinner without dates, phone accepts letters, double-click sends two bookings, accessibility score 78–89, keyboard/focus gaps, home LCP 4.6 s on mobile (Lighthouse).

## How to re-run
- Chained API flow: `newman run api/collection.json -e api/environment.json --env-var username=<u> --env-var password=<p> --folder "01 Chained flow (token -> create -> read -> put -> patch -> search -> delete -> 404)"`
- SQL: `psql -d <db> -f sql/schema.sql && psql -d <db> -e -f sql/queries.sql`
- Automation: see `automation/README.md`.

## AI use (≤ 5 lines)
I used an AI assistant to draft Postman test scripts, SQL queries, helper scripts and the report structure, and to run scripted API, SQL and headless-browser checks. Every finding is backed by a saved request/response, query output or screenshot in `evidence/`. I reproduced the key UI bugs myself in Chrome 157 on Windows 11 on 6 Dec 2026 (BUG-01, BUG-02, BUG-13, BUG-17, BUG-18; screenshots in `evidence/manual/`) and checked the other findings against their evidence files.
