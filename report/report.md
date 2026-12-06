# QA Take-home Report – Shady Meadows B&B (automationintesting.online) + Restful-booker API

**Candidate:** S. Chandrakanth · **Role:** QA Engineer (Fresher) · **Repo:** https://github.com/chandrakanth9245-hub/algohire-qa-assessment

**Environment (all times IST, UTC+5:30)**

| What | Details |
|---|---|
| Website | https://automationintesting.online (public hosted version, restful-booker-platform v2.2 per footer) – not run locally |
| API | https://restful-booker.herokuapp.com (docs: /apidoc/index.html) |
| Data | PostgreSQL 17.12 run locally (same SQL as dbfiddle; "now" = 2026-03-01) |
| Scripted checks | Debian 13 Linux, Python 3.13 + requests 2.34, Newman 6.2.3, Playwright 1.65 headless Chromium (1366×900) – 6 Dec 2026, 14:10–14:30 IST |
| Test-case runs (TC-xx) | Same box, headless Chromium (Playwright 1.65), Lighthouse 13.7, axe-core 4 – 6 Dec 2026, ~14:55–15:20 IST; evidence in `evidence/tc/` |
| Manual browser sessions | Chrome 157.0.8103.80 (64-bit) on Windows 11, laptop display 1920×1080 at 125% scale, 6 Dec 2026 (IST); session times listed in Part 2 |

Evidence IDs: `API-*` (Restful-booker requests), `WEB-*` (website API / browser), `SQL-*` (query outputs). Map: `evidence/INDEX.md`.

---

## Part 1 – Product understanding

**What it is.** A small B&B website: guests browse rooms, see a price summary, book dates and contact the owner; the owner manages rooms, bookings, messages and branding in `/admin`. The browser talks to the backend through `/ui-api/*` (Next.js front end, services behind it).

**Users and goals**

| User | Main goals |
|---|---|
| Guest (booker) | Find a suitable room, see the real price, book the right dates, get a clear confirmation |
| Enquirer (not booking yet) | Ask a question (parking, late check-in, refund) and get a reply |
| Owner / admin | Keep rooms and prices correct, see every booking (no double bookings), answer messages, edit branding |
| Mobile / assistive-tech guest | Same as guest, using a phone or keyboard / screen reader |
| Integrators (other systems, testers) | Use the API directly – bypasses every rule that lives only in the UI |

**Core flows**

```mermaid
flowchart TD
  A[Home: rooms list] --> B[Pick dates / Check availability]
  B --> C[Reservation page: calendar + price summary]
  C --> D[Reserve Now: name, email, phone]
  D -->|POST /ui-api/booking 201| E[Booking Confirmed]
  D -->|400 / 409| F[Error shown, user corrects]
  A --> G[Contact form] -->|POST /ui-api/message| H[Admin inbox, unread count]
  I[Admin login] --> J[Rooms CRUD] --> A
  I --> K[Report calendar / bookings] 
  I --> H
```
Text version: Home → choose dates → Reservation page → Reserve Now → form → POST booking → Confirmed (or error). Contact form → message → Admin inbox. Admin login → Rooms (create/edit/delete – shows on public site) → Report (all bookings on a calendar) → Messages (read/unread).

**Top 5 risks (ranked)**

1. **Double booking / wrong availability** – two guests arrive for one room; direct money and reputation loss. (SQL-A19 shows it already happened in the data.)
2. **Wrong money** – total shown ≠ stored ≠ charged; double charges; payment kept after cancellation (SQL-A14/A15/A16; UI shows negative totals – BUG-03).
3. **Wrong dates stored** – past, reversed or impossible dates accepted silently (BUG-02, BUG-04, BUG-06) → guest turns up on a day the owner doesn't expect.
4. **Booking errors that dead-end the guest** – a crash or unclear error at the last step loses the booking (BUG-01).
5. **Admin/data integrity and privacy** – bookings for rooms that don't exist, unauthenticated access to guest data, guests self-marking deposit paid (BUG-05, BUG-12).

**Assumptions:** prices are per room per night in £; checkout day frees the room; "confirmed" in any casing means live; the public demo resets data, so tests create their own data; Restful-booker and the website are separate systems (the SQL DB is a model of both).

**Questions for the product owner**

1. Is the price summary (incl. £25 cleaning + £15 service fee) what is charged? The booking request carries no price at all – where is the total stored?
2. Should guests ever be able to set `depositpaid`? Who sets it, and when?
3. Is there a maximum stay length / booking window (e.g. ≤ 1 year ahead)? Same-day check-in allowed?
4. Real guest capacity per room? UI shows "Max 2 Guests" for every room, including Single.
5. Is phone mandatory? (Guest 3 in data has none.)
6. Should reading bookings on Restful-booker really need no authentication?
7. What should a guest see when their dates are taken – suggestions, or just an error?

---

## Part 2 – Exploratory testing (3 charters)

> **Honesty note:** sessions 1–3 are planned charters. The "seen" parts marked **[API/scripted – done]** come from real requests and headless-browser runs saved in `evidence/`. Everything marked **[TO FILL BY CHANDRAKANTH]** must be filled from his own manual browser session – nothing has been invented here. The 35 test cases were later executed headlessly on the same day (`evidence/tc/`, bugs BUG-15 to BUG-25); a manual run in his own browser is still welcome for the screenshots.

### Session 1 – Booking rules at the boundaries (public site) · 60 min · Heuristic: boundary + state-based testing

**Charter:** Explore the reservation flow with date and field boundaries to discover where the site accepts bookings it shouldn't.

**Tried:** names 2/3/18/19 chars; reversed, past, same-day, already-booked dates passed via the URL `?checkin=&checkout=`; double-click on Reserve Now; refresh/back mid-form.

**Seen [API/scripted – done]:** short names → 400 with messages that don't say which field (WEB-UI-02, order of messages differs between runs: WEB-08 vs WEB-UI-02); past dates 2020 → "Booking Confirmed" (WEB-UI-03); reversed dates → price summary "£150 x -2 nights … Total £-260" (WEB-UI-04); already-booked dates → page crashes "This page couldn't load" (WEB-UI-05).

**Seen [headless Chromium – done, TC-23/24/26/28]:** name boundaries 3/18 and 3/30 accepted, 2/19/31 rejected; phone length enforced but letters accepted (BUG-19); double-click sends two booking requests (BUG-20); back/forward/refresh mid-form and on the confirmation page cause no duplicate booking and no crash.

**Seen manually:** Manual run, Chrome 157 / Windows 11, 6 Dec 2026 ~15:35–15:45 IST, Double Room (£150). (1) The calendar opens with today (6 Dec) pre-selected; past days 1–5 Dec are not greyed out, only other-month days are (`evidence/manual/S1-01`). (2) Dragging over 2–4 Dec (past) is allowed and highlighted as Selected (`S1-02`). (3) Price summary shows £150 x 3 nights + £25 cleaning + £15 service = £490, with no warning about past dates; the screen never shows the checkout date, so it is unclear that selecting up to the 4th means checking out on the 5th (`S1-03`). (4) Reserve Now with fake data (Testy Tester, testy@example.com) shows "Booking Confirmed 2026-12-02 - 2026-12-05" — a booking in the past (`S1-04`, confirms BUG-02 by hand). (5) Re-booking the same room for the same dates crashes the page with "This page couldn't load" instead of a friendly 'dates unavailable' message (`S1-05`, confirms BUG-01 by hand).

**Surprises / questions:** UI trusts URL params for dates without validation; error body shape differs between 400 (`errors`) and 409 (`error`).

**Bugs raised:** BUG-01, BUG-02, BUG-03, BUG-13, BUG-19, BUG-20. **Covered:** reservation form + dates. **Skipped consciously:** payments (none in UI), cross-browser.

### Session 2 – Screen vs API with DevTools · 45 min · Heuristic: SFDIPOT (Data, Interfaces) + "follow the data"

**Charter:** Use DevTools Network tab to compare what pages show with what `/ui-api/*` returns, and replay the booking request with variations.

**Tried:** captured `POST /ui-api/booking` (body: roomid, names, email, phone, `depositpaid:false`, dates – no price, see WEB-UI-02 log); replayed with `depositpaid:true`, `roomid:999`, past/zero-night/reversed/overlapping dates (WEB-01…08); compared `/ui-api/room` with room cards (WEB-09) and `/ui-api/report/room/1` with calendar (WEB-10).

**Seen [API/scripted – done]:** API accepts `depositpaid:true` (WEB-04) and a non-existent room 999 (WEB-05) – the orphan booking is only visible through the admin API (WEB-13). Past dates accepted (WEB-03). Reversed/zero-night/overlap → generic 409 "Failed to create booking". Room cards show "2 Guests" for every room although the API has no capacity field (hard-coded – WEB-JS-source_excerpts).

**Seen manually:** Manual run with Chrome DevTools Network tab, Chrome 157 / Windows 11, 6 Dec 2026 ~15:43–15:53 IST, Double Room (roomid 2). (1) Submitting 1-letter first/last names: `POST booking` returns 400 and the page shows "size must be between 3 and 30" / "size must be between 3 and 18" with no field name (`evidence/manual/S2-01`, confirms BUG-13). (2) Booking dates that are already taken: `POST booking` returns 409 with body `{"error":"Failed to create booking"}` and the whole page is replaced by "This page couldn't load" (`S2-02`, `S2-03`) — the root cause of BUG-01: the UI does not handle a 409, and the message does not say the dates are unavailable. (3) Valid booking for 15–18 Dec: `POST booking` 201, screen shows "Booking Confirmed 2026-12-15 - 2026-12-18" (`S2-04`). The response body (`S2-05`) echoes bookingid, roomid 2, names, checkin/checkout and `depositpaid: false` — it matches what the screen showed. (4) The address bar kept `?checkin=2026-12-06&checkout=2026-12-07` after selecting and booking 15–18 Dec, so the URL does not reflect the chosen dates (minor UX note). Comparison with the API: the UI always sends `depositpaid:false` and only allows a room it lists, but replaying the same request outside the UI is accepted with `depositpaid:true` (BUG-12), a non-existent `roomid` 999 (BUG-05) and past dates (BUG-02) — see `evidence/web/`.

**Bugs raised:** BUG-05, BUG-12, BUG-14 (plus BUG-16/BUG-18 from the later TC runs). **Skipped:** performance (done later in TC-34).

### Session 3 – Admin area: changes reaching the public site · 60 min · Heuristic: tours (feature + "landmark" tour) + CRUD

**Charter:** Explore admin room/booking/message management to discover whether admin changes are reflected correctly on the public site and in the API.

**Tried / seen [API – done]:** admin login wrong password → 401 "Invalid credentials" (WEB-11); booking list without cookie → 401 (WEB-15), with cookie → 200 (WEB-14); unread message count endpoint (WEB-16).

**Seen [headless Chromium – done, TC-18/19/20/21/31/35]:** created test room "901" (listed in admin, works at `/reservation/{id}`, but not on the public home page – BUG-16); edited price (£120 → £135) → reservation summary uses it; contact message → unread flag and badge +1, opening marks read; deleting a booking frees the dates; admin pages show prices without £ (BUG-17); logout → old cookie still works (BUG-21), cookie not HttpOnly/Secure (BUG-22). All test data was deleted afterwards (`evidence/cleanup_log.txt`).

**To do manually:** Manual run, Chrome 157 / Windows 11, 6 Dec 2026 ~15:55–16:25 IST. (1) Wrong admin credentials show a clear "Invalid credentials" message and `POST login` is rejected with `{"error":"Invalid credentials"}` (`evidence/manual/S3-01`) — correct behaviour. (2) The admin room list shows 7 rooms, but "Accessible" is shown as raw `true`/`false` and prices have no £ sign (`S3-02`, confirms BUG-17); long room numbers such as `QA-dbd275c7` wrap onto two lines in a narrow window. The public home page shows only 3 rooms (BUG-16). (3) Room 102 detail lists bookings with Price 150 (1 night) and 300 (2 nights) — only the room rate. A guest is charged room rate + £25 cleaning + £15 service (Session 1 showed £490 for 3 nights), so admin under-reports what the guest pays (`S3-03`, confirms BUG-18). An existing other-tester booking for 6–7 Dec explains the 409 crash seen in Session 2. (4) My own two bookings from Sessions 1–2 (2–5 Dec and 15–18 Dec) were no longer listed — expected, because the shared site resets its data regularly; not reported as a bug. Not done in this session (consciously skipped for time / shared environment): creating and deleting a room, deleting a room that has bookings, branding edits, and message read/unread checks — these were covered by scripted runs (TC-18 to TC-21, TC-31) in `evidence/tc/`.

**Bugs raised:** BUG-16, BUG-17, BUG-21, BUG-22. **Skipped:** branding images upload (shared env – avoid changing others' view).

---

## Part 4 – API testing: written findings

**Collection:** `api/collection.json` – 32 requests in 3 folders. Folder 01 = chained flow of 9 dependent requests: ping → token → create → read → PUT (Cookie token) → PATCH (Basic auth) → search → delete → confirm 404. Uses `{{token}}`, `{{bookingid}}`; asserts status, body, headers, response time (< 3000 ms). **Run: 30/30 assertions passed** (`evidence/api/NEWMAN-chained-flow-run.txt`). Folders 02/03 = auth, permission, negative, edge, doc checks; tests tagged `[KNOWN BUG]` assert the *correct* behaviour so they fail while the bug exists: **57 assertions, 11 known-bug failures** (`NEWMAN-full-collection-run.txt`). Credentials are `{{username}}/{{password}}` env vars, blank in `api/environment.json`.

**Authentication – how it works and how I checked**

| Claim | Request | Result | Evidence |
|---|---|---|---|
| `POST /auth` with valid creds returns a token | JSON body username/password | 200 `{"token":"…"}` | API-AUTH-01 |
| Wrong / empty creds don't give a token | wrong password, `{}` | **200** `{"reason":"Bad credentials"}` – not 401 | API-AUTH-02/03 |
| Method 1: `Cookie: token=<token>` | PATCH | 200 | API-AUTH-06 |
| Method 2: `Authorization: Basic base64(user:pass)` | PATCH | 200 | API-AUTH-07 |
| No credentials on PUT | – | 403 Forbidden | API-AUTH-04 |
| Wrong token / wrong Basic creds | `token=abc123`, `admin:nope` | 403 | API-AUTH-05/08 |
| Valid token in the wrong place | `Authorization: Bearer <token>`, `?token=` | 403 – only the cookie works | API-AUTH-09/10 |
| Token on an endpoint that doesn't need it | garbage cookie on POST /booking | ignored, 200 – create is public | API-AUTH-11 |
| Reads need no auth | GET /booking/{id} no creds | 200 – guest names public | API-AUTH-12 |

**Docs vs behaviour (with evidence)**

1. **DOC-03 – `checkin` filter is exclusive.** Docs: "checkin date greater than or equal to". Booking with checkin 2031-05-15: `?checkin=2031-05-15` → `[]`; `?checkin=2031-05-14` → found (API-DOC-03a–e). `checkout` filter *is* inclusive – the two filters are inconsistent.
2. **DOC-02 – failed login is 200, no error documented.** Docs only show 200 with a token; wrong creds also return 200 with `reason` (API-AUTH-02). Clients checking status code think login worked.
3. **DOC-01 – `/ping` doc self-contradicts:** field says "Success 200 OK", example says 201; real = 201 Created (API-DOC-01). DELETE returns 201 Created (API-DOC-02) – documented, but unusual.
4. **API-01 – no error responses documented at all;** real API returns 500 for a missing field / missing Content-Type (API-NEG-03/04/07), 405 for PUT/PATCH/DELETE on a missing booking (API-NEG-02/11/12), 418 for `Accept: text/plain` (API-NEG-06).
5. **API-06 – XML response served as `Content-Type: text/html`** although body is XML (API-POS-02, E5 in newman run).
6. **Types documented as Number/Boolean/Date are not enforced:** `"abc"` price → stored `null`; 111.99 → 111; `"yes"` → true; `2027-02-30` → stored as `2027-03-02`; `notadate` → `0NaN-aN-aN` (API-EDGE-05…09).

**Website vs its own API (Part 4 comparison).** Captured in the browser (headless run, WEB-UI-02 log): `POST /ui-api/booking {"roomid":1,"firstname":…,"depositpaid":false,"bookingdates":{…},"email":…,"phone":…}`. Replayed and varied: the API **accepted** things the UI never sends: `depositpaid:true` (WEB-04), room 999 that isn't listed (WEB-05), dates in 2020 (WEB-03). It rejected reversed, zero-night and overlapping dates with a generic 409 (WEB-02/06/07). [TO FILL BY CHANDRAKANTH: repeat in Chrome DevTools → "Copy as cURL" → import to Postman, screenshots `WEB-04_devtools.png`, `WEB-05_postman.png`.]

**Response times:** newman with keep-alive: avg ~0.5–0.6 s (min ~0.44 s, max ~1.8 s on the first call). Single python calls ~1.2–2.1 s (new TLS connection each). Website API ~0.15–0.25 s.

---

## Part 6 – Bug reports

Common environment unless stated: scripted checks from Debian 13 Linux box, 6 Dec 2026 14:10–15:20 IST (Python requests / Newman 6.2.3 / Playwright headless Chromium 1366×900; Lighthouse 13.7 and axe-core for BUG-23/25). Manual re-verification: [TO FILL BY CHANDRAKANTH: browser/OS/time].

Severity = impact on guest/owner; Priority = how soon to fix given likelihood.

### BUG-01 – Reservation page crashes when the chosen dates are already booked · *Functional bug (website ↔ API disagree) – non-obvious*

- **Steps:** 1) Create a booking for room 3, 2027-11-02→04 (or pick any taken dates). 2) Open `/reservation/3?checkin=2027-11-02&checkout=2027-11-04`. 3) Reserve Now, fill valid data (Testy / Qaexample / testy.qa@example.com / 01234567890), Reserve Now.
- **Actual:** API returns 409 `{"error":"Failed to create booking"}`; page error `Cannot read properties of undefined (reading 'length')`; whole page replaced by "This page couldn't load". Same for reversed dates.
- **Expected:** form stays, message "These dates are no longer available – please choose other dates". *Source:* the UI already handles 400 errors this way (WEB-UI-02); basic UX expectation.
- **Cause (from public JS):** handler does `setErrors(body.errors)` but 409 body has `error` (singular) → `undefined.length`.
- **Severity:** High – guest loses the booking at the final step, a very common case (popular dates). **Priority:** P1.
- **Evidence:** `evidence/web/WEB-UI-05_already_booked_dates_crash.txt`, `…_before_submit.png`, `…_after_submit.png`, `WEB-UI-04_reversed_dates_via_url_after.png`, `WEB-JS-source_excerpts.txt`.

### BUG-02 – Past dates can be booked and are "Confirmed" · *Functional bug (UI + API)*

- **Steps:** open `/reservation/2?checkin=2020-03-10&checkout=2020-03-12`, Reserve Now, fill valid data, submit. (API: POST `/ui-api/booking` with 2020 dates.)
- **Actual:** "Booking Confirmed 2020-03-10 – 2020-03-12"; API 201 (WEB-UI-03, WEB-03). Dates then show as "Unavailable" in the report (WEB-10).
- **Expected:** reject check-in before today. *Source:* common booking rule; the date picker itself is meant to guide future dates [CHANDRAKANTH: confirm whether picker greys out past days].
- **Severity:** Medium (junk bookings, misleading reports). **Priority:** P2.
- **Evidence:** `WEB-UI-03_past_dates_via_url.txt`, `…_before.png`, `…_after.png`, `WEB-03_past_dates.txt`.

### BUG-03 – Price summary shows negative nights and a negative total · *UI bug*

- **Steps:** open `/reservation/2?checkin=2027-10-20&checkout=2027-10-18`.
- **Actual:** "£150 x -2 nights £-300 … Total £-260".
- **Expected:** dates rejected / summary hidden until a valid range. *Source:* nights = checkout − checkin must be ≥ 1 (same rule as API 409, WEB-02).
- **Severity:** Medium (wrong money shown). **Priority:** P2. **Evidence:** `WEB-UI-04_reversed_dates_via_url.txt`, `…_page.png`.

### BUG-04 – Restful-booker accepts checkout before checkin and zero-night stays · *API bug (reproduces SQL-A06/A07)*

- **Steps:** POST `/booking` with `"checkin":"2027-03-05","checkout":"2027-03-03"`; again with both `2027-03-20`; PATCH an existing booking to checkin 09-10 / checkout 09-01.
- **Actual:** 200 and stored as sent (API-EDGE-01, -02, -13).
- **Expected:** 400. *Source:* logic (a stay needs ≥ 1 night); website API rejects the same data (WEB-02, WEB-07) – the two systems disagree.
- **Severity:** High (impossible stays break availability & pricing). **Priority:** P1.
- **Evidence:** `evidence/api/API-EDGE-01_checkout_before_checkin.txt`, `API-EDGE-02_zero_night_stay.txt`, `API-EDGE-13_patch_bad_dates.txt`; newman N4.

### BUG-05 – Website API creates a booking for a room that does not exist · *Data-integrity bug – non-obvious (public vs admin)*

- **Steps:** POST `/ui-api/booking` with `"roomid":999` (valid everything else).
- **Actual:** 201, booking 32 stored; admin API lists it under room 999 (WEB-05, WEB-13); no room 999 in `/ui-api/room` (WEB-09) so no admin page shows it. Re-confirmed by automated test TC-17 (room 1003 → 201).
- **Expected:** 400/404 "room not found". *Source:* referential integrity; exactly the orphan pattern in SQL-A09 (booking 6 → room 9).
- **Severity:** High (invisible bookings, possible spam). **Priority:** P1.
- **Evidence:** `WEB-05_nonexistent_room.txt`, `WEB-13_admin_bookings_room999.txt`, `evidence/automation_pytest_runxfail.txt`.

### BUG-06 – Impossible or non-date values are silently changed, not rejected · *API bug*

- **Steps:** POST `/booking` with dates `2027-02-30`/`2027-02-31`; again with `notadate`/`alsonot`.
- **Actual:** 200; stored as `2027-03-02`/`2027-03-03` and `0NaN-aN-aN` (API-EDGE-08/09).
- **Expected:** 400 "invalid date". *Source:* docs say type Date, format CCYY-MM-DD.
- **Severity:** High – guest asked for February, booking says March, nobody is told. **Priority:** P1.
- **Evidence:** `API-EDGE-08_invalid_calendar_date.txt`, `API-EDGE-09_non_date_text.txt`.

### BUG-07 – Missing field or Content-Type causes 500 Internal Server Error · *API bug*

- **Steps:** POST `/booking` without `lastname`; without `bookingdates`; without Content-Type header.
- **Actual:** 500 "Internal Server Error" (API-NEG-03/04/07).
- **Expected:** 400 with which field is missing. *Source:* HTTP semantics (5xx = server fault); malformed JSON already gets 400 (API-NEG-05).
- **Severity:** Medium (clients can't tell their mistake from an outage; noise in monitoring). **Priority:** P2.

### BUG-08 – Field types not validated: text price → null, decimals truncated, "yes" → true, negative price · *API bug*

- **Actual:** `"totalprice":"abc"` → `null`; `111.99` → `111`; `-500` accepted; `"depositpaid":"yes"` → `true` (API-EDGE-04…07). **Expected:** 400 for wrong types / negative price; decimals kept or rejected. *Source:* docs (Number, Boolean).
- **Severity:** Medium (money values silently wrong). **Priority:** P2.

### BUG-09 – `checkin` search filter excludes the exact date (docs say ≥) · *Documentation mismatch*

- **Steps:** create booking checkin 2031-05-15 (unique name), GET `/booking?firstname=…&checkin=2031-05-15`, then `…2031-05-14`.
- **Actual:** `[]` for the exact date; found for the day before. `checkout` filter includes the exact date. **Expected:** both inclusive as documented.
- **Severity:** Medium (searches for "arrivals today" miss bookings). **Priority:** P2. **Evidence:** `API-DOC-03a…e`, newman E2.

### BUG-10 – Failed login returns 200 OK · *Documentation mismatch / API design*

- `POST /auth` wrong password or `{}` → 200 `{"reason":"Bad credentials"}` (API-AUTH-02/03). Expected 401 (docs show only a success case). Severity Low–Medium (clients mis-detect success), P3.

### BUG-11 – Update/delete of a missing booking returns 405 Method Not Allowed · *API bug*

- PUT/PATCH/DELETE `/booking/99999999` (valid token) or DELETE twice → 405 (API-NEG-02/11/12). Expected 404 (GET already returns 404 – API-NEG-01). Severity Low, P3.

### BUG-12 – Guest can set `depositpaid:true` through the public booking API · *Business-rule / security gap – non-obvious*

- **Steps:** replay the browser's booking request with `"depositpaid":true`. **Actual:** 201, stored `depositpaid:true`, visible to admin as paid (WEB-04, WEB-14). The UI always sends `false`.
- **Expected:** ignore/reject client value; server sets it after payment. *Source:* the UI design + SQL-A17 shows this exact data problem (deposit flagged paid, no captured payment).
- **Severity:** High (owner thinks deposit received). **Priority:** P1.

### BUG-13 – Booking error messages don't name the field, and order changes · *UX issue*

- 2-char first/last name → UI shows "size must be between 3 and 18 / size must be between 3 and 30" with no field names and no field highlighting (WEB-UI-02 screenshot); order differs between responses (WEB-08 vs WEB-UI-02). 409 errors show only "Failed to create booking". Severity Low, P2 (cheap fix, reduces drop-off).

### BUG-14 – Every room shows "Max 2 Guests", including the Single room · *UI/content bug*

- `/reservation/1` "Single Room · Max 2 Guests"; cards show "2 Guests" for every room – the text is hard-coded in the JS, not from room data (WEB-UI-06, WEB-JS-source_excerpts). Expected capacity per room. Severity Low, P3.

### BUG-15 – /reservation/{id} without dates shows a spinner forever · *UI bug (found by TC-03)*

- **Steps:** 1) Open `https://automationintesting.online/reservation/1` (no `checkin`/`checkout`; e.g. a bookmark or hand-typed link). 2) Wait 30+ s (also tried on a throttled Slow-3G-like link).
- **Actual:** loading spinner never goes away; no Reserve Now button, no Price Summary, no message. The page only renders when the URL has both dates (JS shows the spinner while the list of dates is empty).
- **Expected:** the page renders with a date picker or a clear message "choose your dates".
- **Severity:** Medium – dead end for any link without dates. **Priority:** P2.
- **Evidence:** `evidence/tc/TC-03_loading_states.txt`, `TC-03_no_dates_spinner_forever.png`, `TC-03_reservation_no_dates_slow3g_early.png`, `…_after_33s.png`. (Same test: with dates and a 4 s artificial delay on the report API no spinner was shown while loading; with a 500 from the report API the page did not crash.)

### BUG-16 – Home page shows only the first 3 rooms; rooms added/edited by admin never appear · *Functional bug (found by TC-01, TC-19, TC-31)*

- **Steps:** 1) `GET /ui-api/room` returns 7 rooms. 2) Open the home page, count room cards. 3) In `/admin` create test room "901" (Twin, £120) – it is listed in admin and works at `/reservation/{id}`. 4) Reload the home page.
- **Actual:** exactly 3 cards (rooms 1–3) before and after; the new room and later edits (type/price/feature changes in TC-31) are not visible on the home page. Public JS uses `rooms.slice(0,3)` (WEB-JS-source_excerpts).
- **Expected:** every room from the API has a card (or pagination / "see all rooms").
- **Severity:** High for the owner – new rooms can't be found or booked from the front page. **Priority:** P2 (may be a demo limit, but it is undocumented).
- **Evidence:** `evidence/tc/TC-01_room_cards.txt`, `TC-01_home_room_cards.png`, `TC-19_admin_create_room.txt`, `TC-19_public_home_after_create.png`, `TC-31_admin_to_public.txt`, `TC-31_public_home_after_admin_change.png`.

### BUG-17 – Admin shows prices without "£" and booleans as raw `true`/`false` · *UI/consistency bug (found by TC-04)*

- **Actual:** public site shows "£100 per night"; admin rooms list and room page show `100`, Accessible `true`, Deposit paid `false`, Price `270` (no currency, no Yes/No).
- **Expected:** same currency symbol as public site; readable Yes/No. *Source:* TC-04 expectation.
- **Severity:** Low. **Priority:** P3. **Evidence:** `evidence/tc/TC-04_admin_list_consistency.txt`, `TC-04_admin_rooms_list.png`, `TC-04_admin_room_detail.png`. (Empty-list state was not tested.)

### BUG-18 – Total shown to the guest differs from the price admin shows for the same booking · *Data/money inconsistency – non-obvious (found by TC-12, TC-30)*

- **Steps:** 1) Open `/reservation/14?checkin=…&checkout=…` (2 nights, £135) – summary: £270 + cleaning £25 + service £15 = **Total £310**. 2) Book (POST has no price field; stored booking has no price). 3) Admin → room page → bookings table.
- **Actual:** admin "Price" for that booking = **270**; the £40 fees are not included anywhere in the booking record.
- **Expected:** one agreed amount (£310) stored/shown, or admin labelled "room charge only". *Source:* TC-12 "total matches what is stored/charged"; links to DATA-01 (guests charged more than totals).
- **Severity:** Medium (money). **Priority:** P2. **Evidence:** `evidence/tc/TC-12_price_summary.txt`, `TC-12_price_summary_3_nights.png`, `TC-30_ui_api_admin_agreement.txt`, `TC-30_admin_room_page_booking.png`. (Summary arithmetic itself is correct for 1 and 3 nights.)

### BUG-19 – Phone field accepts letters · *Validation bug (found by TC-24)*

- **Steps:** book with phone `abcdefghijk` (11 chars), valid name/email/dates.
- **Actual:** 201 and "Booking Confirmed". 10 and 22 characters are rejected ("size must be between 11 and 21"); 11 and 21 digits accepted – only the length is checked.
- **Expected:** digits/`+`/spaces only. **Severity:** Low–Medium (bad contact data). **Priority:** P2.
- **Evidence:** `evidence/tc/TC-24_phone_boundaries.txt`.

### BUG-20 – Double-click on Reserve Now sends two booking requests · *UI bug (found by TC-26)*

- **Steps:** fill the form, double-click Reserve Now (3 runs).
- **Actual:** every run: two `POST /ui-api/booking` (409 + 201). Only one booking is stored (the server's overlap check saves it), but the button is not disabled after the first click and the 409 goes through the BUG-01 error path.
- **Expected:** button disabled/loading after the first click, one request. **Severity:** Low–Medium (a server race could create two bookings; SQL-A14 shows what a double payment costs). **Priority:** P2.
- **Evidence:** `evidence/tc/TC-26_double_click.txt`, `TC-26_after_double_click.png`.

### BUG-21 – Logout does not invalidate the admin token (and the UI's logout call fails with 500) · *Security bug (found by TC-35)*

- **Steps:** 1) Log in to `/admin`. 2) Click Logout (browser sends `POST /ui-api/auth/logout` with an empty body → **500**; cookie is removed locally). 3) Replay the old token as cookie on `GET /ui-api/booking?roomid=1` and `GET /ui-api/message/count`. 4) Also call `POST /ui-api/auth/logout {"token": …}` correctly (200 `{"success":true}`) and replay again.
- **Actual:** in both cases the old token still returns 200 and `/ui-api/auth/validate` says `valid:true`. Without any token the admin API correctly returns 401.
- **Expected:** token rejected after logout. **Severity:** High (a stolen token stays usable). **Priority:** P1.
- **Evidence:** `evidence/tc/TC-35_session_cookie.txt`, `TC-35_logout_does_not_invalidate_token.txt`. (Token values are not stored in the evidence.)

### BUG-22 – Admin token cookie is not HttpOnly and not Secure · *Security bug (found by TC-35)*

- **Actual:** after login the `token` cookie is set by page JavaScript: `httpOnly=false`, `secure=false`, `SameSite=Lax` (browser default, not set by the app); `document.cookie` contains it, so any XSS can steal it.
- **Expected:** HttpOnly + Secure + explicit SameSite (cookie set by the server). **Severity:** Medium. **Priority:** P2.
- **Evidence:** `evidence/tc/TC-35_session_cookie.txt`.

### BUG-23 – Accessibility: Lighthouse 78–89 (target ≥ 90); unlabeled inputs, links without text, low contrast · *Accessibility bug (found by TC-33)*

- **Actual (Lighthouse 13.7 + axe-core 4, headless Chromium):** accessibility score home 83 desktop / 78 mobile, reservation 89 / 84. axe: `label` (critical) – the two date inputs and the message box on the home page have no label; `link-name` – the three round icon-only links (btn-outline-light rounded-circle) have no text; mobile: `button-name`; `color-contrast` (4 nodes home, 10 reservation); `heading-order`; no `main` landmark. 
- **Expected:** score ≥ 90, all inputs labelled, links named (TC-33). **Severity:** Medium. **Priority:** P2.
- **Evidence:** `evidence/tc/lighthouse/lighthouse_summary.txt`, `lighthouse/*_slim.json`, `evidence/tc/TC-33_keyboard_and_axe.txt`, `TC-33_reservation_form_no_labels.png`.

### BUG-24 – Keyboard: focus lost after "Reserve Now", calendar not usable by keyboard · *Accessibility bug (found by TC-33)*

- **Steps:** on `/reservation/1?checkin=…&checkout=…` press Tab until Reserve Now, Enter.
- **Actual:** the form appears but focus goes to the page (nothing focused); Shift+Tab twice is needed to reach First name. The calendar adds 38 tab stops before Reserve Now and pressing Enter/Space on a day button did not change the selection. (Booking can still be completed with the keyboard once the fields are found.)
- **Expected:** focus moves to the first form field; dates selectable by keyboard. **Severity:** Low–Medium. **Priority:** P3.
- **Evidence:** `evidence/tc/TC-33_keyboard_and_axe.txt`, `TC-33_keyboard_form_filled.png`, `TC-33_keyboard_confirmation.png`, `TC-33_calendar_keyboard_enter_space.png`.

### BUG-25 – Home page LCP 4.6–4.7 s on mobile (target < 2.5 s) · *Performance issue (found by TC-34)*

- **Actual:** Lighthouse mobile (simulated slow 4G, 4× CPU) home page LCP 4.6, 4.7, 4.7 s in 3 runs (performance score 80–82); desktop 1.1 s; reservation mobile 2.3 s. CLS is 0 everywhere. Lighthouse notes the hero image is not discoverable in the initial HTML (not preloaded / no fetchpriority) and `images/rbp-logo.jpg` is 437 KB. Booking API 122–230 ms (< 1 s: OK).
- **Expected:** LCP < 2.5 s. **Severity:** Low–Medium. **Priority:** P3.
- **Evidence:** `evidence/tc/lighthouse/lighthouse_summary.txt`, `lighthouse/home_mobile_slim.json`, `TC-34_playwright_lcp_cls_booking_timing.txt`.

### DATA-01 (Part 5.4) – Guests charged more than the booking total (double capture + over-capture) · *Data problem*

- **Where:** payments table. **Query & output:** SQL-A14, SQL-A15 (`evidence/sql/SQL-A14.txt`, `SQL-A15.txt`).
- **Actual:** booking 2 (7 500) has two captured charges of 7 500 at the same minute (payments 2, 3) → 15 000 taken; booking 8 (21 000) captured 25 000 (and 21 000 itself ≠ 3 nights × 6 500 = 19 500, SQL-A20).
- **Expected:** captured total = booking total. *Source:* basic payment rule.
- **Likely cause:** double-click / retry without idempotency key; amount taken from client.
- **Fix/prevention:** idempotency key UNIQUE per charge; server-side amount; trigger/CHECK sum(captured) ≤ totalprice; daily reconciliation report.
- **Severity:** Critical (real money taken wrongly; chargeback risk). **Priority:** P0 – refund guests and fix.
- Related: SQL-A16 – cancelled booking 9 still has a captured 7 600 and no refund.

### DATA-02 – Room 1 double-booked 12–14 Mar · *Data problem*

- SQL-A19: bookings 1 (10–14 Mar) and 2 (12–15 Mar) overlap on room 1. Expected: no overlap. Prevent with `EXCLUDE USING gist (room_id WITH =, daterange(checkin,checkout) WITH &&)` (proved in SQL-C01). Severity High, P1.

---

## Part 7 – Test strategy and improvements

**Split and pyramid** (most tests at the bottom, fewest at the top):

```
          /  Manual exploratory (charters per release, new features)  \
         /   UI end-to-end – ~10 Playwright journeys (book, contact,    \
        /    admin login, admin room → public)                           \
       /     API tests – ~60–80 (booking rules, auth, validation, contract)\
      /      Unit tests – date/price/availability logic, validators, mappers \
```
Why: the rules that matter (dates, overlap, price, auth) live in the backend → test them fast at unit/API level (BUG-04/05/06/12 are all API-level). UI E2E only for journeys and UI-only logic (price summary, error rendering – BUG-01/03 show the UI has its own logic). Exploratory for things scripts miss (wording, layout, surprise states).

**Smoke (every deploy, < 5 min):** home loads with rooms; `/ui-api/room` 200; book a room for future dates → 201 + confirmation; contact message → 200; admin login works; Restful-booker chained flow (folder 01).

**Regression (nightly / before release):** all 35 test cases' automated parts; full Newman collection; date/overlap/price boundaries; auth matrix; UI↔API agreement checks; a11y scan (axe) on 3 key pages.

**Release checklist:** smoke green · no open P0/P1 · regression run reviewed (known-bug tests still failing only where expected) · data migration/constraint scripts reviewed · API docs updated for any contract change · exploratory session on changed area done · rollback plan · monitoring of 4xx/5xx on booking endpoint after deploy.

**Test data & flaky tests (shared, resetting env):** every test creates its own data (unique names like `Testy<timestamp>`, random dates ~2 years ahead) and deletes it after; never depend on seeded IDs (the website data reset during my work: booking ids went from 116 back to 8 between runs); assert on our own records, not list sizes; retry only on network errors, never on assertion failures; mark known bugs `xfail(strict=True)` so a fix is noticed; quarantine a flaky test with a ticket instead of deleting it; keep request volume low (whole suite ~40 calls).

**First 3 quality measures:** 1) Booking success rate & 4xx/5xx rate on `POST /booking` – direct revenue signal (would show BUG-01/07). 2) Escaped defects by severity (found in prod vs before) – tells if the pyramid works. 3) Data-integrity check failures per day (run SQL audit queries as scheduled monitors) – catches money/double-booking issues early.

**5 improvements (prioritised)**

| # | Problem | Change | Effort vs value |
|---|---|---|---|
| 1 | Bad data enters (reversed/past/invalid dates, unknown rooms, client `depositpaid`) | One server-side validation layer for booking; ignore client deposit flag; FK on room | Low–Med effort / Very high value |
| 2 | DB allows double bookings and double charges | Add constraints from SQL-C01 (CHECK dates, EXCLUDE overlap, FKs, UNIQUE idempotency key) | Low / Very high |
| 3 | UI crashes / unclear errors (BUG-01/13) | Consistent error contract `{errors:[{field,message}]}` for 400 and 409; UI renders both | Low / High |
| 4 | API docs out of date (filters, status codes) | Generate docs from an OpenAPI spec + contract tests in CI | Med / Med-High |
| 5 | No automated safety net | Run smoke + Newman + pytest in CI on each PR with seeded, self-cleaning data; nightly SQL audit job | Med / High |

---

*AI use: see README. All findings above come from requests, browser runs and SQL I can re-run; evidence file names are given with each.*
