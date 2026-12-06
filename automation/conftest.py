import os, pytest, requests

BASE_URL = os.getenv("RBP_BASE_URL", "https://automationintesting.online")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def admin_token(base_url):
    """Logs in to the admin API with credentials from env vars (never hard-coded)."""
    user, pwd = os.getenv("RBP_ADMIN_USER"), os.getenv("RBP_ADMIN_PASSWORD")
    if not user or not pwd:
        pytest.skip("Set RBP_ADMIN_USER and RBP_ADMIN_PASSWORD to run admin tests")
    r = requests.post(f"{base_url}/ui-api/auth/login", json={"username": user, "password": pwd}, timeout=30)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture
def cleanup(base_url, admin_token):
    """Collects booking ids created by a test and deletes them afterwards (shared env stays clean)."""
    ids = []
    yield ids
    for booking_id in ids:
        requests.delete(f"{base_url}/ui-api/booking/{booking_id}", cookies={"token": admin_token}, timeout=30)
