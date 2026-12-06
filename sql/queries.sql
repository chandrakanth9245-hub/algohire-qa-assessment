-- =====================================================================
-- Algohire QA take-home - Part 5: SQL data verification (PostgreSQL)
-- Load sql/schema.sql first (schema + data exactly as given in the PDF).
-- "Now" = 2026-03-01 00:00. Run: psql -d algohire -e -f sql/queries.sql
-- Outputs captured in evidence/sql/ (one file per query ID + full run log).
-- Convention: a "live" booking = status confirmed in ANY casing (see SQL-A13).
-- =====================================================================

-- ---------------------------------------------------------------------
-- 5.1 REQUIRED QUERIES
-- ---------------------------------------------------------------------

\echo '=== SQL-Q1 rooms with confirmed booking count and total booked value (0 when none)'
-- Q1: LEFT JOIN keeps rooms with no bookings; LOWER() so 'Confirmed' (booking 8) is not silently dropped.
--     Note: room 2's value includes bad booking 3 (checkout<checkin) and booking 7 (unknown guest) - see audit.
SELECT r.id AS room_id, r.room_number, r.room_type,
       COUNT(b.id)                    AS confirmed_bookings,
       COALESCE(SUM(b.totalprice), 0) AS total_booked_value
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND LOWER(TRIM(b.status)) = 'confirmed'
GROUP BY r.id, r.room_number, r.room_type
ORDER BY r.id;

\echo '=== SQL-Q1b same query with exact-case status filter (shows the casing trap)'
-- Q1b: exact match 'confirmed' loses booking 8 (21000) from room 4 -> reports differ by casing alone.
SELECT r.id AS room_id, COUNT(b.id) AS confirmed_bookings, COALESCE(SUM(b.totalprice),0) AS total_booked_value
FROM rooms r LEFT JOIN bookings b ON b.room_id = r.id AND b.status = 'confirmed'
GROUP BY r.id ORDER BY r.id;

\echo '=== SQL-Q2 guests with more than one booking (GROUP BY + HAVING)'
-- Q2: counts bookings per guest_id; HAVING filters to repeat guests.
SELECT g.id AS guest_id, g.firstname, g.lastname, g.email, COUNT(*) AS bookings
FROM bookings b JOIN guests g ON g.id = b.guest_id
GROUP BY g.id, g.firstname, g.lastname, g.email
HAVING COUNT(*) > 1
ORDER BY bookings DESC, g.id;

\echo '=== SQL-Q2b same, grouping by normalised email (real person, not row id)'
-- Q2b: guests 1 and 4 are the same person (email differs only by case) -> Rahul Verma really has 3 bookings.
SELECT LOWER(g.email) AS person_email, COUNT(*) AS bookings, ARRAY_AGG(DISTINCT g.id) AS guest_ids
FROM bookings b JOIN guests g ON g.id = b.guest_id
GROUP BY LOWER(g.email) HAVING COUNT(*) > 1;

\echo '=== SQL-Q3 rooms free every night from 2026-03-12 to the morning of 2026-03-14'
-- Q3: a room is busy if a non-cancelled booking overlaps [2026-03-12, 2026-03-14); checkout day frees the room (checkout > '03-12', checkin < '03-14').
SELECT r.id AS room_id, r.room_number, r.room_type, r.price_per_night
FROM rooms r
WHERE NOT EXISTS (
  SELECT 1 FROM bookings b
  WHERE b.room_id = r.id
    AND LOWER(TRIM(b.status)) <> 'cancelled'
    AND b.checkin  < DATE '2026-03-14'
    AND b.checkout > DATE '2026-03-12')
ORDER BY r.id;

\echo '=== SQL-Q4 nights booked per room in March 2026'
-- Q4: room 1 shows 7 nights for a 31-day month only because bookings 1 and 2 overlap (A19).
-- Q4: clips each live booking to [2026-03-01, 2026-04-01) and counts nights; invalid ranges contribute 0. CASE guards rooms with no booking
--     (careful: Postgres LEAST/GREATEST ignore NULLs, so without the guard an empty room would wrongly show 31 nights - I hit this on my first run).
SELECT r.id AS room_id, r.room_number,
       COALESCE(SUM(CASE WHEN b.id IS NULL THEN 0
                         ELSE GREATEST(0, LEAST(b.checkout, DATE '2026-04-01') - GREATEST(b.checkin, DATE '2026-03-01')) END), 0) AS nights_in_march
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND LOWER(TRIM(b.status)) = 'confirmed'
GROUP BY r.id, r.room_number
ORDER BY r.id;

-- ---------------------------------------------------------------------
-- 5.2 DATA AUDIT  (each: query -> output in evidence/sql/<ID>.txt;
--      likely app bug and preventing constraint are in the comment)
-- ---------------------------------------------------------------------

\echo '=== SQL-A01 duplicate room numbers'
-- A01: room_number should identify one physical room. Bug: admin "create room" doesn't check uniqueness. Fix: UNIQUE(room_number).
SELECT room_number, COUNT(*) AS n, ARRAY_AGG(id ORDER BY id) AS room_ids, ARRAY_AGG(room_type ORDER BY id) AS types
FROM rooms GROUP BY room_number HAVING COUNT(*) > 1;

\echo '=== SQL-A02 rooms with missing or zero price'
-- A02: NULL / 0 price means a room bookable for free or totalprice can't be computed. Bug: price field optional / not validated. Fix: price_per_night INT NOT NULL CHECK (price_per_night > 0).
SELECT id, room_number, room_type, price_per_night FROM rooms
WHERE price_per_night IS NULL OR price_per_night <= 0;

\echo '=== SQL-A03 duplicate guests (same email ignoring case)'
-- A03: same person stored twice. Bug: guest lookup compares email case-sensitively. Fix: UNIQUE INDEX ON guests (LOWER(email)).
SELECT LOWER(email) AS email_normalised, COUNT(*) AS n, ARRAY_AGG(id ORDER BY id) AS guest_ids, ARRAY_AGG(phone ORDER BY id) AS phones
FROM guests GROUP BY LOWER(email) HAVING COUNT(*) > 1;

\echo '=== SQL-A04 invalid email format'
-- A04: guest 5 has no "@" -> confirmations can't be delivered. Bug: no email validation on booking form/API. Fix: CHECK (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$') + NOT NULL.
SELECT id, firstname, lastname, email FROM guests
WHERE email IS NULL OR email !~* '^[^@\s]+@[^@\s]+\.[^@\s]+$';

\echo '=== SQL-A05 missing phone'
-- A05: owner can't contact guest. Bug: phone optional in one entry path. Fix: phone TEXT NOT NULL (+ format CHECK) if the business requires it (PO question).
SELECT id, firstname, lastname, phone FROM guests WHERE phone IS NULL OR TRIM(phone) = '';

\echo '=== SQL-A06 checkout before checkin'
-- A06: impossible stay. Bug: date validation missing on create/update. Fix: CHECK (checkout > checkin).
SELECT id, room_id, guest_id, checkin, checkout, checkout - checkin AS nights, status FROM bookings WHERE checkout < checkin;

\echo '=== SQL-A07 zero-night stay (checkin = checkout) that still has a price'
-- A07: 0 nights but totalprice 3800. Bug: same-day dates allowed and price not derived from nights. Fix: CHECK (checkout > checkin).
SELECT id, room_id, checkin, checkout, totalprice, status FROM bookings WHERE checkout = checkin;

\echo '=== SQL-A08 booking created after the stay had already ended / started'
-- A08: booking 5 created 2026-02-20 for a 10-13 Feb stay. Bug: back-dated bookings accepted (or created_at set wrongly on import). Fix: CHECK (created_at::date <= checkin) for normal bookings, or a flag for walk-ins/manual entries.
SELECT id, checkin, checkout, created_at FROM bookings WHERE created_at::date > checkin;

\echo '=== SQL-A09 bookings pointing to a room that does not exist'
-- A09: orphan room_id 9. Bug: API accepts any roomid (reproduced on the website API, see WEB-05). Fix: FOREIGN KEY (room_id) REFERENCES rooms(id).
SELECT b.id, b.room_id, b.guest_id, b.totalprice FROM bookings b LEFT JOIN rooms r ON r.id = b.room_id WHERE r.id IS NULL;

\echo '=== SQL-A10 bookings pointing to a guest that does not exist'
-- A10: orphan guest_id 42 -> nobody to contact/charge. Bug: guest deleted without cascade, or id not validated. Fix: FOREIGN KEY (guest_id) REFERENCES guests(id) ON DELETE RESTRICT.
SELECT b.id, b.room_id, b.guest_id FROM bookings b LEFT JOIN guests g ON g.id = b.guest_id WHERE g.id IS NULL;

\echo '=== SQL-A11 payments for a booking that does not exist'
-- A11: 4000 captured for booking 15 which doesn't exist -> money with no booking. Bug: booking deleted after payment / wrong id passed to payment service. Fix: FOREIGN KEY (booking_id) REFERENCES bookings(id).
SELECT p.* FROM payments p LEFT JOIN bookings b ON b.id = p.booking_id WHERE b.id IS NULL;

\echo '=== SQL-A12 messages from a guest that does not exist'
-- A12: "Refund request" from guest 99 -> owner can't reply. Fix: FOREIGN KEY (guest_id) REFERENCES guests(id).
SELECT m.* FROM messages m LEFT JOIN guests g ON g.id = m.guest_id WHERE g.id IS NULL;

\echo '=== SQL-A13 inconsistent status values (casing)'
-- A13: 'Confirmed' vs 'confirmed' -> exact-match reports miss bookings (see Q1b). Bug: free-text status. Fix: CHECK (status IN ('confirmed','cancelled')) or a Postgres ENUM.
SELECT status, COUNT(*) AS n, ARRAY_AGG(id ORDER BY id) AS booking_ids FROM bookings GROUP BY status ORDER BY status;

\echo '=== SQL-A14 duplicate payments (same booking, amount, time)'
-- A14: booking 2 charged twice in the same minute -> guest double-charged. Bug: double-click / retry without idempotency key. Fix: UNIQUE (booking_id, kind) for charges, or an idempotency_key UNIQUE column.
SELECT booking_id, amount, paid_at, COUNT(*) AS n, ARRAY_AGG(id ORDER BY id) AS payment_ids
FROM payments WHERE status = 'captured' GROUP BY booking_id, amount, paid_at HAVING COUNT(*) > 1;

\echo '=== SQL-A15 captured amount differs from booking totalprice'
-- A15: compares money actually captured with what the booking says. Bug: amount taken from client/stale price, retries. Fix: trigger/CHECK that SUM(captured) <= totalprice; derive amount server-side.
SELECT b.id AS booking_id, b.status, b.totalprice, SUM(p.amount) AS captured_total, SUM(p.amount) - b.totalprice AS difference
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
GROUP BY b.id, b.status, b.totalprice HAVING SUM(p.amount) <> b.totalprice ORDER BY b.id;

\echo '=== SQL-A16 captured payment on a cancelled booking with no refund'
-- A16: guest cancelled but money kept (no 'refund' row exists at all). Bug: cancel flow doesn't trigger refund. Fix: business rule/trigger - cancelling requires a matching refund record; status workflow table.
SELECT b.id AS booking_id, b.status, p.id AS payment_id, p.amount, p.status AS payment_status,
       (SELECT COUNT(*) FROM payments r WHERE r.booking_id = b.id AND r.kind = 'refund') AS refunds
FROM bookings b JOIN payments p ON p.booking_id = b.id
WHERE LOWER(b.status) = 'cancelled' AND p.status = 'captured';

\echo '=== SQL-A17 depositpaid = TRUE but no captured payment'
-- A17: booking claims deposit paid but no money captured (11 = only a failed charge, 7 = no payment). Bug: depositpaid set from client / set before payment result. Fix: derive depositpaid from payments (view) instead of storing it, or trigger.
SELECT b.id, b.status, b.depositpaid, b.totalprice,
       COALESCE(STRING_AGG(p.id || ':' || p.status, ', '), 'no payment') AS payments
FROM bookings b LEFT JOIN payments p ON p.booking_id = b.id
WHERE b.depositpaid AND NOT EXISTS (SELECT 1 FROM payments c WHERE c.booking_id = b.id AND c.status = 'captured')
GROUP BY b.id, b.status, b.depositpaid, b.totalprice ORDER BY b.id;

\echo '=== SQL-A18 payment recorded before the booking existed'
-- A18: payment 9 at 08:40, booking 6 created 08:45. Bug: clock skew between services or booking re-created. Fix: CHECK via trigger paid_at >= bookings.created_at; single time source (DB now()).
SELECT p.id AS payment_id, p.booking_id, p.paid_at, b.created_at AS booking_created_at, b.created_at - p.paid_at AS gap
FROM payments p JOIN bookings b ON b.id = p.booking_id WHERE p.paid_at < b.created_at;

\echo '=== SQL-A19 overlapping live bookings for the same room (double booking)'
-- A19: room 1 has bookings 1 and 2 overlapping 12-14 Mar. Bug: availability check missing / race condition. Fix: EXCLUDE USING gist (room_id WITH =, daterange(checkin, checkout) WITH &&) WHERE (status='confirmed') [btree_gist].
SELECT a.room_id, a.id AS booking_a, b.id AS booking_b, a.checkin AS a_in, a.checkout AS a_out, b.checkin AS b_in, b.checkout AS b_out
FROM bookings a JOIN bookings b ON a.room_id = b.room_id AND a.id < b.id
WHERE LOWER(a.status) <> 'cancelled' AND LOWER(b.status) <> 'cancelled'
  AND a.checkout > a.checkin AND b.checkout > b.checkin
  AND a.checkin < b.checkout AND b.checkin < a.checkout;

\echo '=== SQL-A20 totalprice does not equal nights x price_per_night'
-- A20: booking 8 = 3 nights x 6500 = 19500 but stored 21000; booking 4 charged for 0 nights. Bug: price computed client-side or not recalculated after edit. Fix: compute totalprice server-side (generated column / trigger).
SELECT b.id, b.room_id, b.checkin, b.checkout, (b.checkout - b.checkin) AS nights, r.price_per_night,
       (b.checkout - b.checkin) * r.price_per_night AS expected_total, b.totalprice, b.totalprice - (b.checkout - b.checkin) * r.price_per_night AS difference
FROM bookings b JOIN rooms r ON r.id = b.room_id
WHERE b.totalprice IS DISTINCT FROM (b.checkout - b.checkin) * r.price_per_night ORDER BY b.id;

\echo '=== SQL-A21 booking or message created before the guest record existed'
-- A21: guest 8 created 2026-02-25 but has booking 9 (02-22) and message 4 (02-22). Bug: guest row re-created/overwritten (upsert resets created_at). Fix: created_at DEFAULT now() and never updated; trigger/check child.created_at >= guest.created_at.
SELECT 'booking' AS kind, b.id, g.id AS guest_id, g.created_at AS guest_created, b.created_at AS child_created
FROM bookings b JOIN guests g ON g.id = b.guest_id WHERE b.created_at::date < g.created_at
UNION ALL
SELECT 'message', m.id, g.id, g.created_at, m.created_at
FROM messages m JOIN guests g ON g.id = m.guest_id WHERE m.created_at::date < g.created_at
ORDER BY 1, 2;

\echo '=== SQL-A22 confirmed bookings with no payment row at all (info / PO question)'
-- A22: may be valid (pay at hotel) - listed as a question, not a defect.
SELECT b.id, b.status, b.depositpaid, b.checkin FROM bookings b
WHERE LOWER(b.status) = 'confirmed' AND NOT EXISTS (SELECT 1 FROM payments p WHERE p.booking_id = b.id) ORDER BY b.id;

\echo '=== SQL-A23 NULL checks on key columns (sanity: should return 0 rows)'
-- A23: confirms no NULLs in mandatory booking columns, so other findings are not caused by NULLs.
SELECT id FROM bookings WHERE room_id IS NULL OR guest_id IS NULL OR checkin IS NULL OR checkout IS NULL OR totalprice IS NULL OR status IS NULL;

\echo '=== SQL-SUMMARY one-row-per-issue count'
-- SUMMARY: quick dashboard of how many rows each audit rule flags.
SELECT 'A01 duplicate room_number' AS rule, COUNT(*) FROM (SELECT room_number FROM rooms GROUP BY 1 HAVING COUNT(*)>1) x
UNION ALL SELECT 'A02 null/zero price', COUNT(*) FROM rooms WHERE price_per_night IS NULL OR price_per_night<=0
UNION ALL SELECT 'A06 checkout<checkin', COUNT(*) FROM bookings WHERE checkout<checkin
UNION ALL SELECT 'A07 zero night', COUNT(*) FROM bookings WHERE checkout=checkin
UNION ALL SELECT 'A09 orphan room', COUNT(*) FROM bookings b WHERE NOT EXISTS (SELECT 1 FROM rooms r WHERE r.id=b.room_id)
UNION ALL SELECT 'A10 orphan guest', COUNT(*) FROM bookings b WHERE NOT EXISTS (SELECT 1 FROM guests g WHERE g.id=b.guest_id)
UNION ALL SELECT 'A11 orphan payment', COUNT(*) FROM payments p WHERE NOT EXISTS (SELECT 1 FROM bookings b WHERE b.id=p.booking_id)
UNION ALL SELECT 'A12 orphan message', COUNT(*) FROM messages m WHERE NOT EXISTS (SELECT 1 FROM guests g WHERE g.id=m.guest_id);

-- ---------------------------------------------------------------------
-- 5.2b PREVENTING CONSTRAINTS (proof they work: run on a copy, each must reject the bad data)
-- ---------------------------------------------------------------------
\echo '=== SQL-C01 constraints would have blocked the bad rows (run inside a rolled-back transaction)'
-- C01: tries to add the proposed constraints; Postgres refuses each one because existing rows violate it -> proves the rule catches the issue.
BEGIN;
SAVEPOINT s; ALTER TABLE bookings ADD CONSTRAINT chk_dates CHECK (checkout > checkin); ROLLBACK TO s;
SAVEPOINT s; ALTER TABLE bookings ADD CONSTRAINT chk_status CHECK (status IN ('confirmed','cancelled')); ROLLBACK TO s;
SAVEPOINT s; ALTER TABLE rooms ADD CONSTRAINT chk_price CHECK (price_per_night IS NOT NULL AND price_per_night > 0); ROLLBACK TO s;
SAVEPOINT s; CREATE UNIQUE INDEX ux_room_number ON rooms(room_number); ROLLBACK TO s;
SAVEPOINT s; CREATE UNIQUE INDEX ux_guest_email ON guests(LOWER(email)); ROLLBACK TO s;
SAVEPOINT s; ALTER TABLE bookings ADD CONSTRAINT fk_room FOREIGN KEY (room_id) REFERENCES rooms(id); ROLLBACK TO s;
SAVEPOINT s; ALTER TABLE bookings ADD CONSTRAINT fk_guest FOREIGN KEY (guest_id) REFERENCES guests(id); ROLLBACK TO s;
SAVEPOINT s; ALTER TABLE payments ADD CONSTRAINT fk_booking FOREIGN KEY (booking_id) REFERENCES bookings(id); ROLLBACK TO s;
SAVEPOINT s; ALTER TABLE messages ADD CONSTRAINT fk_msg_guest FOREIGN KEY (guest_id) REFERENCES guests(id); ROLLBACK TO s;
SAVEPOINT s; CREATE EXTENSION IF NOT EXISTS btree_gist; ALTER TABLE bookings ADD CONSTRAINT no_overlap EXCLUDE USING gist (room_id WITH =, daterange(checkin, checkout) WITH &&) WHERE (LOWER(status) <> 'cancelled' AND checkout > checkin); ROLLBACK TO s;
ROLLBACK;

-- =====================================================================
-- 5.3 FROM DATA TO API - can Restful-booker create the same problems?
-- (real requests, full request/response saved in evidence/api/)
-- =====================================================================
-- Problem 1: checkout before checkin (SQL-A06, booking 3: 2026-03-05 -> 2026-03-03)
--   POST https://restful-booker.herokuapp.com/booking
--   {"firstname":"Testy","lastname":"QA","totalprice":200,"depositpaid":true,
--    "bookingdates":{"checkin":"2027-03-05","checkout":"2027-03-03"},"additionalneeds":"None"}
--   -> HTTP 200 {"bookingid":962,"booking":{...,"bookingdates":{"checkin":"2027-03-05","checkout":"2027-03-03"}}}
--   YES - the API lets us create it.  Evidence: evidence/api/API-EDGE-01_checkout_before_checkin.txt
--   Also via PATCH on an existing booking -> 200 (API-EDGE-13_patch_bad_dates.txt).
--   (The website API refuses the same thing with 409 - WEB-02 - so the two systems disagree.)
--
-- Problem 2: zero-night stay (SQL-A07, booking 4: checkin = checkout = 2026-03-20, still priced 3800)
--   POST /booking with "bookingdates":{"checkin":"2027-03-20","checkout":"2027-03-20"}, totalprice 200
--   -> HTTP 200 {"bookingid":978,...}  YES - accepted with a price for 0 nights.
--   Evidence: evidence/api/API-EDGE-02_zero_night_stay.txt
--
-- Extra: orphan room (SQL-A09). Restful-booker has no room field, but the website API accepts
--   roomid 999 -> 201 (evidence/web/WEB-05_nonexistent_room.txt) and the admin API then lists a
--   booking for a room that doesn't exist (WEB-13). Same root cause as booking 6 -> room 9.
-- Extra: wrong-type money (SQL-A20 wrong totalprice): "totalprice":"abc" -> stored null (API-EDGE-06).

-- =====================================================================
-- 5.4 BUG REPORT - most serious data problem (full version: report/report.md, DATA-01)
-- =====================================================================
-- Title:    Guests charged more than the booking total - booking 2 double-captured, booking 8 over-captured
-- Severity: Critical (money wrongly taken from guests)   Priority: P0
-- Evidence: SQL-A14 + SQL-A15 (evidence/sql/SQL-A14.txt, SQL-A15.txt)
--   SQL-A14 output:  booking_id 2 | amount 7500 | paid_at 2026-02-03 11:31 | n 2 | payment_ids {2,3}
--   SQL-A15 output:  booking 2: totalprice 7500, captured 15000, diff +7500
--                    booking 8: totalprice 21000, captured 25000, diff +4000
-- Steps:    load sql/schema.sql, run SQL-A14 and SQL-A15.
-- Expected: sum of captured charges per booking = bookings.totalprice (source: basic payment rule).
-- Likely cause: payment retried / double-clicked with no idempotency key; amount sent by client.
-- Fix:      refund the extra; idempotency key UNIQUE per charge; compute amount server-side;
--           reconciliation check SUM(captured) <= totalprice (trigger or nightly job).
