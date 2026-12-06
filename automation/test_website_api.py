"""API-level checks for the B&B website (same endpoint the browser calls: POST /ui-api/booking).
Each test maps to a test case ID in test-cases/test-cases.xlsx."""
import random, datetime, requests, pytest


def guest_booking(room_id, checkin, checkout):
    # obviously fake test data only
    return {"roomid": room_id, "firstname": "Testy", "lastname": "Qaexample", "depositpaid": False,
            "email": "testy.qa@example.com", "phone": "01234567890",
            "bookingdates": {"checkin": checkin, "checkout": checkout}}


def far_future_dates(nights=2):
    """Random dates ~2 years out so reruns and other testers don't collide."""
    start = datetime.date.today() + datetime.timedelta(days=random.randint(600, 900))
    return start.isoformat(), (start + datetime.timedelta(days=nights)).isoformat()


def test_tc15_checkout_before_checkin_rejected(base_url):
    """TC-15: a booking whose checkout is before checkin must be rejected and not stored."""
    checkin, checkout = far_future_dates()
    r = requests.post(f"{base_url}/ui-api/booking", json=guest_booking(1, checkout, checkin), timeout=30)
    assert 400 <= r.status_code < 500, f"expected 4xx, got {r.status_code}: {r.text}"
    assert "bookingid" not in r.text


@pytest.mark.xfail(strict=True, reason="BUG-05: API creates bookings for room ids that do not exist (WEB-05)")
def test_tc17_booking_for_unknown_room_rejected(base_url, cleanup):
    """TC-17: booking a room id that is not in GET /ui-api/room must fail."""
    rooms = requests.get(f"{base_url}/ui-api/room", timeout=30).json()["rooms"]
    unknown_id = max(room["roomid"] for room in rooms) + 1000
    checkin, checkout = far_future_dates()
    r = requests.post(f"{base_url}/ui-api/booking", json=guest_booking(unknown_id, checkin, checkout), timeout=30)
    if r.status_code == 201:
        cleanup.append(r.json()["bookingid"])
    assert r.status_code in (400, 404), f"room {unknown_id} does not exist but API returned {r.status_code}: {r.text}"


def test_tc22_admin_booking_list_requires_auth(base_url, admin_token):
    """TC-22: guest booking data (names, dates) is only visible to a logged-in admin."""
    anon = requests.get(f"{base_url}/ui-api/booking", params={"roomid": 1}, timeout=30)
    assert anon.status_code == 401
    assert "bookings" not in anon.text
    admin = requests.get(f"{base_url}/ui-api/booking", params={"roomid": 1}, cookies={"token": admin_token}, timeout=30)
    assert admin.status_code == 200
    assert isinstance(admin.json()["bookings"], list)
