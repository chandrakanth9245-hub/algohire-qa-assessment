"""Apply the real TC-xx results (from evidence/tc/*) to test-cases.csv and test-cases.xlsx. Run from repo root."""
import csv, openpyxl, collections
D = " – 06-Dec-2026"
R = {
"TC-01": ("Fail (BUG-16)", "Headless Chromium. Cards for rooms 1-3 show type, price, features, per night, image loaded and Book now button; BUT API has 7 rooms and the home page shows only 3 (JS rooms.slice(0,3)). Evidence: evidence/tc/TC-01_room_cards.txt, TC-01_home_room_cards.png"),
"TC-02": ("Pass", "Headless Chromium at 375/768/1280 px: no horizontal scroll, hamburger at 375/768 and full nav at 1280, cards stacked one per row at 375, form fields full width (301 px at 375). Reservation page at 375 also has no horizontal scroll. Evidence: evidence/tc/TC-02_responsive.txt, TC-02_home_375/768/1280.png, TC-02_reservation_375.png. Real phone / date-picker touch not tested."),
"TC-03": ("Fail (BUG-15)", "Literal step (open /reservation/1 without checkin/checkout, throttled Slow-3G-like link): spinner shown at 3 s and still showing after 33 s, never reaches Reserve Now / Price Summary. With dates and a 4 s artificial delay on the report API no spinner/skeleton was shown while loading (page then renders fine). With the report API returning 500 the page did not crash and no blank card. Evidence: evidence/tc/TC-03_loading_states.txt, TC-03_no_dates_spinner_forever.png, TC-03_reservation_no_dates_slow3g_early/after_33s.png, TC-03_slow_during/after.png, TC-03_report_api_500.png"),
"TC-04": ("Fail (BUG-17)", "Admin list columns are consistent with room detail, but prices show as '100' without the '£' used on the public site and Accessible shows raw 'true'/'false'. Empty-list state NOT tested (would need deleting other testers' rooms). Evidence: evidence/tc/TC-04_admin_list_consistency.txt, TC-04_admin_rooms_list.png, TC-04_admin_room_detail.png"),
"TC-05": ("Pass", "Valid message submitted: POST 200 {success:true}; form replaced by 'Thanks for getting in touch Testy QA! ... about <subject>'; fields no longer present. Evidence: evidence/tc/TC-05_contact_success.txt, TC-05_contact_success.png"),
"TC-08": ("Pass", "Invalid email -> 400 with error shown; other fields kept values; after fixing the email the second submit gave 201 and confirmation. Evidence: evidence/tc/TC-08_error_recovery.txt, TC-08_after_invalid_email.png, TC-08_after_fix_submit.png"),
"TC-09": ("Pass", "Empty submit and 10-char message: errors shown together, each names the field and rule (e.g. 'Message must be between 20 and 2000 characters', 'Phone must be between 11 and 21 characters'). Minor: both 'may not be blank' and length messages are listed for the same field. Evidence: evidence/tc/TC-09_contact_errors.txt, TC-09_contact_empty.png, TC-09_contact_short_message.png"),
"TC-10": ("Pass", "Wrong password in the admin UI: POST login 401, 'Invalid credentials' (does not say which field), fields still usable, no crash. Evidence: evidence/tc/TC-10_admin_login_failure.txt, TC-10_admin_login_failed.png"),
"TC-12": ("Fail (BUG-18)", "Summary arithmetic is right for 1 and 3 nights on rooms 1 and 2 (e.g. 3 x £100 = £300 + cleaning £25 + service £15 = £340, itemised). BUT the booking record has no price field and the admin room page shows Price 270 for a stay whose guest-facing total was £310 (fees dropped), so total shown != stored/shown. Evidence: evidence/tc/TC-12_price_summary.txt, TC-12_price_summary_3_nights.png, TC-30_ui_api_admin_agreement.txt"),
"TC-13": ("Pass", "Booking A (2 nights) created via API; booking B starting on A's checkout day created through the UI: 201 and confirmation; public report API lists both as separate ranges. Evidence: evidence/tc/TC-13_back_to_back.txt, TC-13_back_to_back_B.png (own bookings deleted, see cleanup_log.txt)"),
"TC-18": ("Pass", "Contact message appears in admin inbox as unread (bold) with badge count +1; opening it marks it read and count -1. Own message deleted afterwards. Evidence: evidence/tc/TC-18_message_to_admin.txt, TC-18_admin_inbox_unread.png, TC-18_admin_message_opened.png"),
"TC-19": ("Fail (BUG-16)", "Test room '901' created through the admin form: appears in admin list and works at /reservation/{id}, but is NOT on the public home page (only first 3 rooms shown). Room deleted afterwards. Evidence: evidence/tc/TC-19_admin_create_room.txt, TC-19_admin_list_after_create.png, TC-19_public_home_after_create.png, TC-19_public_reservation_page_new_room.png"),
"TC-20": ("Pass", "Price edited in admin: saved (PUT 200), shown in admin detail and GET /ui-api/room/{id}, reservation summary uses new price. Test room deleted afterwards. Evidence: evidence/tc/TC-20_admin_edit_price.txt, TC-20_admin_detail_after_edit.png, TC-20_public_reservation_after_edit.png"),
"TC-21": ("Pass", "Own test booking deleted via admin UI: gone from admin room page and dates no longer 'Unavailable' in public report API. Evidence: evidence/tc/TC-21_admin_delete_booking.txt, TC-21_admin_room_page_before/after_delete.png"),
"TC-23": ("Pass", "Boundaries on the booking form: first 2 rejected, 3 and 18 accepted, 19 rejected; last 2 rejected, 3 and 30 accepted, 31 rejected, with field-specific errors. Evidence: evidence/tc/TC-23_name_boundaries.txt"),
"TC-24": ("Fail (BUG-19)", "10 digits rejected, 11 and 21 digits accepted, 22 rejected, BUT 'abcdefghijk' (11 letters) was accepted (201). Evidence: evidence/tc/TC-24_phone_boundaries.txt"),
"TC-25": ("Pass", "O'Neil, Anne-Marie, Zoë accepted (201); '<b>Testy</b>' accepted and shown as literal text in admin bookings and messages (not rendered). Note: a single emoji first name is rejected by the 3-char length rule. Script-tag payloads not tried. Evidence: evidence/tc/TC-25_special_chars.txt, TC-25_admin_messages.png, TC-25_admin_room1_bookings.png"),
"TC-26": ("Fail (BUG-20)", "Double-click on Reserve Now (3 runs): two POSTs were sent each time (one 409, one 201); only one booking stored, but the button is not disabled after the first click. Evidence: evidence/tc/TC-26_double_click.txt, TC-26_after_double_click.png"),
"TC-27": ("Pass", "2000 chars accepted (stored length 2000 via API) and shown in the admin message modal; 2001 chars rejected with 'Message must be between 20 and 2000 characters.' Evidence: evidence/tc/TC-27_long_message.txt, TC-27_admin_message_2000.png, TC-27_2001_chars_rejected.png"),
"TC-28": ("Pass", "Back then Forward mid-form: page intact, no crash, form closed (user restarts); refresh mid-flow: page intact; booking then completed once (1 POST, 201); refresh on confirmation page shows a fresh booking card, no re-submission; exactly 1 booking stored. Evidence: evidence/tc/TC-28_interrupted_flow.txt, TC-28_after_refresh.png, TC-28_after_back_forward.png, TC-28_refresh_after_confirmation.png"),
"TC-30": ("Pass", "Dates, name, room and deposit flag agree between UI POST body, 201 response and admin record (UI always sends depositpaid:false). The confirmation card itself shows dates only. Price column difference is logged under TC-12/BUG-18. Evidence: evidence/tc/TC-30_ui_api_admin_agreement.txt, TC-30_admin_room_page_booking.png"),
"TC-31": ("Fail (BUG-16)", "Admin edit (type Twin->Double, price 120->135, +TV) is saved and visible via API and reservation page; but the edited room does not appear on the public home page (only first 3 rooms). Evidence: evidence/tc/TC-31_admin_to_public.txt, TC-31_public_home_after_admin_change.png"),
"TC-33": ("Fail (BUG-23, BUG-24)", "Keyboard-only booking completed (Tab to Reserve Now, Enter, typed 4 fields, Enter on submit -> 201 and confirmation); every control tabbed showed a focus outline/shadow; reservation form inputs are labelled. BUT Lighthouse accessibility 83 (home desktop), 78 (home mobile), 89 (reservation desktop), 84 (reservation mobile) = below 90; axe: critical 'label' on home (2 date inputs + message box), 'link-name', colour contrast, heading order, no main landmark; focus is lost after Reserve Now (2 Shift+Tab needed to reach First name); calendar adds 38 tab stops and Enter/Space on a day did not change the selection. Evidence: evidence/tc/TC-33_keyboard_and_axe.txt, evidence/tc/lighthouse/lighthouse_summary.txt, TC-33_*.png"),
"TC-34": ("Fail (BUG-25)", "Lighthouse 13.7: desktop LCP 1.1 s (home) / 0.7 s (reservation), CLS 0; mobile LCP 2.3 s reservation OK but home 4.6 s (3 runs: 4.6, 4.7, 4.7 s) > 2.5 s; CLS 0 everywhere. Booking API 122-230 ms (< 1 s). Evidence: evidence/tc/lighthouse/lighthouse_summary.txt, TC-34_playwright_lcp_cls_booking_timing.txt"),
"TC-35": ("Fail (BUG-21, BUG-22)", "Admin token cookie is set by JS: HttpOnly=false, Secure=false (SameSite=Lax is the browser default). UI logout calls POST /ui-api/auth/logout with an empty body and gets 500; even a correct logout call (200) does not invalidate the token - old token still returns 200 on admin APIs and validate=true. Without token admin APIs return 401 (OK). Evidence: evidence/tc/TC-35_session_cookie.txt, TC-35_logout_does_not_invalidate_token.txt"),
}
rows = list(csv.reader(open("test-cases/test-cases.csv", encoding="utf-8", newline="")))
h = rows[0]; iS, iE, iI = h.index("Status"), h.index("Evidence / bug"), h.index("ID")
for r in rows[1:]:
    if r[iI] in R:
        r[iS] = R[r[iI]][0] + D; r[iE] = R[r[iI]][1]
csv.writer(open("test-cases/test-cases.csv", "w", encoding="utf-8", newline="")).writerows(rows)
wb = openpyxl.load_workbook("test-cases/test-cases.xlsx"); ws = wb["Test cases"]
from openpyxl.styles import PatternFill
fills = {"Pass": "C6EFCE", "Fail": "FFC7CE", "Not": "FFF2CC"}
idx = {}
for row in ws.iter_rows(min_row=2):
    i = row[iI].value
    if i in R:
        row[iE].value = R[i][1]; row[iS].value = R[i][0] + D
    st = row[iS].value; k = "Pass" if st.startswith("Pass") else "Fail" if st.startswith("Fail") else "Not"
    row[iS].fill = PatternFill("solid", fgColor=fills[k])
    idx.setdefault(k, []).append(i)
    longest = max(len(str(c.value or "")) / max(ws.column_dimensions[c.column_letter].width or 10, 5) for c in row)
    ws.row_dimensions[row[0].row].height = min(72, max(30, 15 * (int(longest) + 1)))
ws.column_dimensions["M"].width = 60
s = wb["Summary"]
for r_ in s.iter_rows(min_row=10, max_row=13):
    lab = r_[0].value
    if lab == "Pass": r_[1].value = len(idx["Pass"]); r_[2].value = ", ".join(idx["Pass"])
    elif lab == "Fail": r_[1].value = len(idx["Fail"]); r_[2].value = ", ".join(idx["Fail"])
    elif lab and lab.startswith("Not run"): r_[1].value = len(idx.get("Not", [])); r_[2].value = ", ".join(idx.get("Not", [])) or "none"
for r_ in s.iter_rows(min_row=15):
    if r_[0].value == "How status was set":
        r_[1].value = "All 35 cases were executed on 06-Dec-2026 IST: scripted runs (API requests, Newman, pytest) and headless Chromium (Playwright, Lighthouse 13.7, axe-core) from a Linux box. Pass / Fail strictly from the real result; the Evidence column names the files in evidence/tc/ (and evidence/api, evidence/web). Re-run in your own browser if you want screenshots from a headed browser."
    if r_[0].value == "Pass rows that were API-only":
        r_[0].value = "Limits"; r_[1].value = "Not covered: empty admin room list (TC-04), touch/date-picker mouse interaction on a real device, a real (headed) browser or screen reader."
wb.save("test-cases/test-cases.xlsx")
print({k: len(v) for k, v in idx.items()}, idx)
