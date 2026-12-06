# Automation (bonus)

Three automated test cases from `test-cases/test-cases.xlsx` + one bonus UI test, plus the Postman/Newman collection.

| Test | Case | Layer | What it proves | Current result |
|---|---|---|---|---|
| `test_website_api.py::test_tc15_checkout_before_checkin_rejected` | TC-15 | API | reversed dates are rejected, nothing stored | PASS |
| `test_website_api.py::test_tc17_booking_for_unknown_room_rejected` | TC-17 | API | booking a room id that doesn't exist must fail | XFAIL (BUG-05 – API returns 201) |
| `test_website_api.py::test_tc22_admin_booking_list_requires_auth` | TC-22 | API | guest bookings only visible with admin cookie | PASS |
| `test_ui_booking.py::test_tc07_booked_dates_show_clear_message` (bonus) | TC-07 | UI (Playwright) | taken dates → clear message, not a crash | XFAIL (BUG-01 – page crashes) |

Known bugs are marked `xfail(strict=True)`: the suite stays green while the bug exists and turns red the day it's fixed (so we remember to remove the marker). `--runxfail` shows the real failure messages.

## Run
```bash
cd automation
pip install -r requirements.txt
python -m playwright install chromium        # only for the UI test
export RBP_ADMIN_USER=admin                   # public demo creds - set locally, never commit
export RBP_ADMIN_PASSWORD='<admin password>'
python -m pytest                              # all
python -m pytest -m "not ui"                  # API only (fast)
python -m pytest --runxfail                   # show why known-bug tests fail
```
Optional: `RBP_BASE_URL` (default https://automationintesting.online) to point at a local restful-booker-platform.

Restful-booker API (Newman):
```bash
npm install -g newman
newman run ../api/collection.json -e ../api/environment.json \
  --env-var username=$RB_USERNAME --env-var password=$RB_PASSWORD \
  --folder "01 Chained flow (token -> create -> read -> put -> patch -> search -> delete -> 404)"
```

## Design choices
- Each test creates its own data (fake guest "Testy Qaexample", random dates ~2 years ahead) and deletes it in a fixture → safe on a shared env that resets.
- Locators: roles and placeholders (`get_by_role("button", name="Reserve Now")`, `get_by_placeholder("Firstname")`) – no brittle CSS paths.
- Assertions check meaning (status + body + "not stored"), not just status codes.

## Results
`evidence/automation_pytest_run.txt` (2 passed, 2 xfailed, 6 Dec 2026 14:23 IST) and `evidence/automation_pytest_runxfail.txt`.
