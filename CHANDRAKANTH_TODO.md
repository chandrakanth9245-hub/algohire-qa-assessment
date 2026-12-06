# CHANDRAKANTH – do this before 11:59 pm IST, Sun 6 Dec 2026

The kit was prepared with scripted tests (real requests, real evidence). The assessment says findings must come from **your** testing and you must be able to explain everything – so you need to re-run, check and own all of it. Plan: ~5–6 h. Don't push after 11:30 pm.

## 0. Set-up (15 min)
- [ ] Copy every folder/file from this kit into your repo `algohire-qa-assessment` (same layout – files drop straight in; replace the placeholder `sql/queries.sql`). You can delete `CHANDRAKANTH_TODO.md` before the final push.
- [ ] Install: Postman (or `npm i -g newman`), Python 3 + `pip install -r automation/requirements.txt`.
- [ ] Write down your environment: browser + version (chrome://version), OS, device, screen size. Put it in README "Environment" and the report table.

## 1. Re-verify every bug yourself (60–75 min) – most important
For each, reproduce, take a screenshot, save to `evidence/` named `BUG-xx_<short>.png`, and add it to `evidence/INDEX.md`. If something doesn't reproduce (data resets, fixes), **remove it or mark it "could not reproduce on <date>"** – never keep a finding you can't show.
- [ ] **BUG-01** (top bug, use in video): book room 2/3 for future dates (via site), then open `/reservation/<id>?checkin=<same>&checkout=<same>`, Reserve Now, fill fake data, submit → page crashes. Screenshot + DevTools Network (409 response) + Console error.
- [ ] **BUG-02** past dates: `/reservation/2?checkin=2020-03-10&checkout=2020-03-12` → "Booking Confirmed". Also check: does the **calendar** let you click past days? Note the answer in report.
- [ ] **BUG-03** `/reservation/2?checkin=2027-10-20&checkout=2027-10-18` → "-2 nights", total £-260.
- [ ] **BUG-13** 2-letter names → field-less errors. **BUG-14** Single room shows "Max 2 Guests".
- [ ] **BUG-04/06/07/08/09/10/11** – run the Postman collection (folder 02, 03). Failing `[KNOWN BUG]` tests = the bugs. Screenshot the Postman results.
- [ ] **BUG-05/12** – see section 3.
- [ ] **SQL**: paste `sql/schema.sql` + `sql/queries.sql` into dbfiddle.uk (PostgreSQL) and confirm outputs match `evidence/sql/`. Screenshot SQL-A14/A15/A19.
- [ ] Clean up: delete the test bookings you made (admin → delete).

## 2. Exploratory sessions (≈2 h total, 3 × 40–45 min is OK if short on time)
Fill the **[TO FILL BY CHANDRAKANTH]** parts of Part 2 in `report/report.md` with what *you* saw. Keep a timer and short notes. Session 3 (admin) was partly run headlessly (see Part 2 of the report); add what you see in your own browser:
- [ ] Login /admin (public demo creds from the restful-booker-platform README) → create room "901" fake data → check home page shows it → edit price → check reservation price summary → delete room.
- [ ] Send a contact message (fake data) → admin Messages: unread count, mark read.
- [ ] Logout → refresh admin page; anything surprising → screenshot.
- [ ] Session 1: try the date picker by clicking; double-click Reserve Now; Back/Refresh mid-form.
- [ ] Lighthouse (Chrome DevTools) accessibility + performance on home and reservation → note scores (TC-33/34).

## 3. DevTools ↔ API comparison (Part 4 requirement – needs your browser) (30 min)
- [ ] Chrome → F12 → Network → make a real booking → find `POST /ui-api/booking` → screenshot request payload + response.
- [ ] Right-click → Copy as cURL → import into Postman → change `"depositpaid":true` → send (201 = BUG-12). Change `"roomid":999` → send (201 = BUG-05). Screenshot both as `WEB-04_postman.png`, `WEB-05_postman.png`.
- [ ] Delete those bookings in admin afterwards.

## 4. Fill placeholders (20 min)
- [ ] `grep -rn "TO FILL" .` – fill every one (README environment, video link, AI note; report environment; Part 2).
- [ ] In `test-cases/test-cases.xlsx`, all 35 rows now have a real Status dated 06-Dec-2026 (19 Pass, 16 Fail) from scripted and headless-Chromium runs (evidence in `evidence/tc/`). Spot-check a few Fail rows (e.g. TC-01, TC-26, TC-35) in your own browser; if your re-run disagrees, correct the row and note why in Evidence. Not covered: empty admin room list (TC-04), real touch device.
- [ ] Regenerate the PDF after editing `report/report.md` (VS Code "Markdown PDF" extension, or print the markdown preview to PDF). Keep `report/report.pdf` in the repo.

## 5. Video ≤ 3 min (30 min incl. retakes) – Loom or Google Drive, view access ON
1. (0:00–0:15) Who you are, what the repo contains (one sentence).
2. (0:15–1:30) Run the chained flow live: Postman Runner (or newman) on folder 01 → explain: token saved to `{{token}}`, id to `{{bookingid}}`, each request asserts status, body, headers, time; final GET proves delete → 404.
3. (1:30–2:40) Reproduce BUG-01 live in the browser with DevTools open: 409 response `{"error":...}` vs UI expecting `errors` → page crash. Say why it matters (guest loses booking at the last step; P1).
4. (2:40–3:00) One line on SQL money issue (DATA-01) + what you'd fix first.

## 6. Submit (by 11:30 pm)
- [ ] Final commit + push. `git log -1` time must be before 11:59 pm. No tokens/passwords: search the repo for the real password you used and for `token":"` followed by a hex value – nothing should show up (evidence uses `***MASKED***`).
- [ ] Open the repo URL and video link in a **private/incognito window** – both must open.
- [ ] Form: https://forms.gle/RvXG76bVJPunAgiY7 – details, resume PDF, repo link, video link, short answers (use README "Top findings"). **Only one submission allowed.**
- [ ] Don't push anything after submitting.

---

# Be ready to explain (cheat-sheet)

**Auth in Restful-booker:** `POST /auth` → token. Send as `Cookie: token=<t>` *or* `Authorization: Basic base64(user:pass)`. Needed only for PUT/PATCH/DELETE. Missing/wrong → 403. Token as Bearer or query param → 403 (only cookie works). Wrong login → 200 with `reason` (bug: should be 401). GET/POST need no auth.

**Chained flow (9 requests):** ping → token (pre-request script makes unique name) → create (save `bookingid`) → read back → PUT full update with cookie → PATCH with Basic → search by name contains id → DELETE (201) → GET 404. Assertions: status, body fields, `Content-Type` header, response time < 3000 ms.

**Why "[KNOWN BUG]" tests fail on purpose:** they assert the correct behaviour, so they show the bug; when fixed they pass.

**Doc mismatches:** checkin filter exclusive (docs ≥); failed auth 200; ping doc says 200 vs 201; error codes (500/405/418) undocumented; XML served as text/html.

**Top bug BUG-01:** reservation page handles 400 (`{"errors":[...]}`) but a 409 returns `{"error":"..."}` → `errors` is undefined → `.length` crashes React → "This page couldn't load". Fix: one error format, UI handles both.

**SQL key ideas:** LEFT JOIN + COALESCE for rooms with 0; HAVING for >1 bookings; availability = no live booking where `checkin < '03-14' AND checkout > '03-12'` (checkout day is free); nights in March = clip dates to month, `LEAST/GREATEST` (careful: they ignore NULLs → CASE guard). Status casing: use `LOWER()`; real fix = CHECK/ENUM. Proof constraints work: SQL-C01 (each ALTER fails on the bad data).

**Most serious data problem:** money – booking 2 charged twice (idempotency key missing), booking 8 overpaid, cancelled booking 9 not refunded, payment for non-existent booking 15.

**Severity vs priority:** severity = how bad the impact is; priority = how soon to fix (impact × likelihood × visibility). E.g. BUG-14 "Max 2 Guests" low severity; DATA-01 critical/P0.

**Pyramid:** most tests at unit/API (rules live in backend, fast, stable), few UI E2E for journeys and UI-only logic, exploratory for the unknown.

**Flaky/shared env:** create own data, unique names, random far dates, clean up, don't trust ids (website data reset during testing: ids went 116 → 8), retry network errors only.
