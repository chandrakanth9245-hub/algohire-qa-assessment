# Evidence index

All evidence was captured on 6 Dec 2026 (IST) by real requests / headless browser runs / local PostgreSQL. Each `.txt` holds the exact request and response (secrets masked as `***MASKED***`).

Prefixes: `API-` Restful-booker · `WEB-` website `/ui-api` · `WEB-UI-` headless-browser run (Playwright Chromium) · `SQL-` query output · `NEWMAN-` collection runs.

Manual screenshots from Chandrakanth's Chrome 157 / Windows 11 sessions on 6 Dec 2026 are in `evidence/manual/` (S1-xx = Session 1 booking, S2-xx = Session 2 DevTools, S3-xx = Session 3 admin); each file name includes the bug ID it supports.

| Finding | Evidence files |
|---|---|
| BUG-01 | `web/WEB-UI-05_already_booked_dates_crash.txt`<br>`web/WEB-UI-05_already_booked_dates_crash_before_submit.png`<br>`web/WEB-UI-05_already_booked_dates_crash_after_submit.png`<br>`web/WEB-UI-04_reversed_dates_via_url_after.png`<br>`web/WEB-JS-source_excerpts.txt` |
| BUG-02 | `web/WEB-UI-03_past_dates_via_url.txt`<br>`web/WEB-UI-03_past_dates_via_url_before.png`<br>`web/WEB-UI-03_past_dates_via_url_after.png`<br>`web/WEB-03_past_dates.txt`<br>`web/WEB-10_room1_report.txt` |
| BUG-03 | `web/WEB-UI-04_reversed_dates_via_url.txt`<br>`web/WEB-UI-04_reversed_dates_via_url_page.png` |
| BUG-04 | `api/API-EDGE-01_checkout_before_checkin.txt`<br>`api/API-EDGE-02_zero_night_stay.txt`<br>`api/API-EDGE-13_patch_bad_dates.txt`<br>`web/WEB-02_checkout_before_checkin.txt`<br>`web/WEB-07_zero_night.txt` |
| BUG-05 | `web/WEB-05_nonexistent_room.txt`<br>`web/WEB-13_admin_bookings_room999.txt`<br>`web/WEB-09_room_list.txt`<br>`automation_pytest_runxfail.txt` |
| BUG-06 | `api/API-EDGE-08_invalid_calendar_date.txt`<br>`api/API-EDGE-09_non_date_text.txt` |
| BUG-07 | `api/API-NEG-03_missing_lastname.txt`<br>`api/API-NEG-04_missing_bookingdates.txt`<br>`api/API-NEG-07_no_content_type.txt`<br>`api/API-NEG-05_malformed_json.txt` |
| BUG-08 | `api/API-EDGE-04_negative_price.txt`<br>`api/API-EDGE-05_decimal_price.txt`<br>`api/API-EDGE-06_price_as_string.txt`<br>`api/API-EDGE-07_deposit_as_string.txt` |
| BUG-09 | `api/API-DOC-03a_setup_filter_booking.txt`<br>`api/API-DOC-03b_filter_checkin_equal.txt`<br>`api/API-DOC-03c_filter_checkin_day_before.txt`<br>`api/API-DOC-03d_filter_checkout_equal.txt`<br>`api/API-DOC-03e_filter_name_only.txt` |
| BUG-10 | `api/API-AUTH-02_token_wrong_password.txt`<br>`api/API-AUTH-03_token_empty_body.txt` |
| BUG-11 | `api/API-NEG-02_delete_again.txt`<br>`api/API-NEG-11_patch_nonexistent.txt`<br>`api/API-NEG-12_put_nonexistent.txt`<br>`api/API-NEG-01_get_deleted.txt` |
| BUG-12 | `web/WEB-04_depositpaid_true.txt`<br>`web/WEB-14_admin_bookings_room1.txt`<br>`web/WEB-UI-02_short_names_ui_run.txt` |
| BUG-13 | `web/WEB-UI-02_short_names_errors.png`<br>`web/WEB-UI-02_short_names_ui_run.txt`<br>`web/WEB-08_short_names.txt`<br>`web/WEB-06_overlap_same_dates.txt` |
| BUG-14 | `web/WEB-UI-06_single_room_shows_max_2_guests.png`<br>`web/WEB-JS-source_excerpts.txt` |
| BUG-15 (TC-03) | `tc/TC-03_loading_states.txt`<br>`tc/TC-03_no_dates_spinner_forever.png`<br>`tc/TC-03_reservation_no_dates_slow3g_early.png`<br>`tc/TC-03_reservation_no_dates_slow3g_after_33s.png`<br>`tc/TC-03_slow_during.png`<br>`tc/TC-03_slow_after.png`<br>`tc/TC-03_report_api_500.png` |
| BUG-16 (TC-01, TC-19, TC-31) | `tc/TC-01_room_cards.txt`<br>`tc/TC-01_home_room_cards.png`<br>`tc/TC-19_admin_create_room.txt`<br>`tc/TC-19_admin_list_after_create.png`<br>`tc/TC-19_public_home_after_create.png`<br>`tc/TC-19_public_reservation_page_new_room.png`<br>`tc/TC-31_admin_to_public.txt`<br>`tc/TC-31_public_home_after_admin_change.png` |
| BUG-17 (TC-04) | `tc/TC-04_admin_list_consistency.txt`<br>`tc/TC-04_admin_rooms_list.png`<br>`tc/TC-04_admin_room_detail.png` |
| BUG-18 (TC-12, TC-30) | `tc/TC-12_price_summary.txt`<br>`tc/TC-12_price_summary_3_nights.png`<br>`tc/TC-30_ui_api_admin_agreement.txt`<br>`tc/TC-30_admin_room_page_booking.png` |
| BUG-19 (TC-24) | `tc/TC-24_phone_boundaries.txt` |
| BUG-20 (TC-26) | `tc/TC-26_double_click.txt`<br>`tc/TC-26_after_double_click.png` |
| BUG-21 (TC-35) | `tc/TC-35_session_cookie.txt`<br>`tc/TC-35_logout_does_not_invalidate_token.txt` |
| BUG-22 (TC-35) | `tc/TC-35_session_cookie.txt` |
| BUG-23 (TC-33) | `tc/TC-33_keyboard_and_axe.txt`<br>`tc/TC-33_reservation_form_no_labels.png`<br>`tc/lighthouse/lighthouse_summary.txt`<br>`tc/lighthouse/home_desktop_slim.json`<br>`tc/lighthouse/home_mobile_slim.json`<br>`tc/lighthouse/reservation_desktop_slim.json`<br>`tc/lighthouse/reservation_mobile_slim.json` |
| BUG-24 (TC-33) | `tc/TC-33_keyboard_and_axe.txt`<br>`tc/TC-33_keyboard_form_filled.png`<br>`tc/TC-33_keyboard_confirmation.png`<br>`tc/TC-33_calendar_keyboard_enter_space.png` |
| BUG-25 (TC-34) | `tc/lighthouse/lighthouse_summary.txt`<br>`tc/lighthouse/home_mobile_slim.json`<br>`tc/TC-34_playwright_lcp_cls_booking_timing.txt` |
| TC passes (no bug) | `tc/TC-02_responsive.txt`<br>`tc/TC-02_home_375.png`<br>`tc/TC-02_home_768.png`<br>`tc/TC-02_home_1280.png`<br>`tc/TC-02_reservation_375.png`<br>`tc/TC-05_contact_success.txt`<br>`tc/TC-05_contact_success.png`<br>`tc/TC-08_error_recovery.txt`<br>`tc/TC-09_contact_errors.txt`<br>`tc/TC-10_admin_login_failure.txt`<br>`tc/TC-13_back_to_back.txt`<br>`tc/TC-18_message_to_admin.txt`<br>`tc/TC-20_admin_edit_price.txt`<br>`tc/TC-21_admin_delete_booking.txt`<br>`tc/TC-23_name_boundaries.txt`<br>`tc/TC-25_special_chars.txt`<br>`tc/TC-27_long_message.txt`<br>`tc/TC-28_interrupted_flow.txt`<br>(screenshots with the same TC-xx prefix are in the same folder) |
| DATA-01 | `sql/SQL-A14.txt`<br>`sql/SQL-A15.txt`<br>`sql/SQL-A20.txt`<br>`sql/SQL-A16.txt` |
| DATA-02 | `sql/SQL-A19.txt`<br>`sql/SQL-C01.txt` |
| DOC-01 (ping/delete 201) | `api/API-DOC-01_ping.txt`<br>`api/API-DOC-02_delete_status.txt` |
| API-06 (XML as text/html) | `api/API-POS-02_get_xml.txt` |
| API-07 (418 teapot) | `api/API-NEG-06_accept_text_plain.txt` |
| Auth matrix (Part 4) | `api/API-AUTH-01_token_valid.txt`<br>`api/API-AUTH-04_put_no_auth.txt`<br>`api/API-AUTH-05_put_wrong_token.txt`<br>`api/API-AUTH-06_patch_cookie_token.txt`<br>`api/API-AUTH-07_patch_basic_auth.txt`<br>`api/API-AUTH-08_patch_basic_wrong.txt`<br>`api/API-AUTH-09_token_as_bearer.txt`<br>`api/API-AUTH-10_token_in_query.txt`<br>`api/API-AUTH-11_post_booking_with_token.txt`<br>`api/API-AUTH-12_get_without_auth.txt`<br>`web/WEB-11_admin_login_wrong.txt`<br>`web/WEB-15_booking_list_no_auth.txt` |
| Chained flow run (Part 4) | `api/NEWMAN-chained-flow-run.txt`<br>`api/NEWMAN-chained-flow-report.json` |
| Full collection run | `api/NEWMAN-full-collection-run.txt`<br>`api/NEWMAN-full-collection-report.json` |
| Automation (bonus) | `automation_pytest_run.txt`<br>`automation_pytest_runxfail.txt` |
| SQL all outputs | `sql/queries_full_run.txt` |

`cleanup_log.txt` – deletes of every test booking I created (to keep the shared environments tidy).
`../tools/capture.py` – small helper used to send each request and save request+response.
`tc/` – evidence of the 35 test-case runs (headless Chromium, 06-Dec-2026); `tc/lighthouse/` – Lighthouse 13.7 summaries. Every TC log starts with the capture time (IST) and ends with a RESULT line where applicable. Scripts: `../tools/tc_batch1-4.py`, `../tools/run_lighthouse.sh`, `../tools/apply_tc_status.py`.
