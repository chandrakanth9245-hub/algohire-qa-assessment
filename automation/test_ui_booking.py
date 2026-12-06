"""Bonus UI test (Playwright, headless). TC-07: when the chosen dates are already taken, the guest
should see a clear message - not a crashed page. Currently fails because of BUG-01 (WEB-UI-05)."""
import os, re, datetime, random, requests, pytest
from playwright.sync_api import sync_playwright, expect

pytestmark = pytest.mark.ui


@pytest.mark.xfail(strict=True, reason="BUG-01: reservation page crashes on 409 'Failed to create booking'")
def test_tc07_booked_dates_show_clear_message(base_url, cleanup):
    start = datetime.date.today() + datetime.timedelta(days=random.randint(600, 900))
    checkin, checkout = start.isoformat(), (start + datetime.timedelta(days=2)).isoformat()
    # Arrange: occupy the dates through the API so the test owns its data
    setup = {"roomid": 2, "firstname": "Setupy", "lastname": "Qaexample", "depositpaid": False,
             "email": "setup.qa@example.com", "phone": "01234567890",
             "bookingdates": {"checkin": checkin, "checkout": checkout}}
    r = requests.post(f"{base_url}/ui-api/booking", json=setup, timeout=30)
    assert r.status_code == 201, r.text
    cleanup.append(r.json()["bookingid"])

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(f"{base_url}/reservation/2?checkin={checkin}&checkout={checkout}")
        page.get_by_role("button", name="Reserve Now").click()
        page.get_by_placeholder("Firstname").fill("Testy")
        page.get_by_placeholder("Lastname").fill("Qaexample")
        page.get_by_placeholder("Email").fill("testy.qa@example.com")
        page.get_by_placeholder("Phone").fill("01234567890")
        page.get_by_role("button", name="Reserve Now").click()
        # Expected: booking form still there with an availability message
        expect(page.get_by_text(re.compile("not available|already booked|unavailable|Failed to create booking", re.I))).to_be_visible(timeout=5000)
        expect(page.get_by_text("This page couldn’t load")).to_have_count(0)
        browser.close()
