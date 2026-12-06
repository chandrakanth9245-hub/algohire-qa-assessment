"""Shared helpers for the TC-xx execution scripts (headless Playwright + requests).
Env: RBP_ADMIN_USER (default admin), RBP_ADMIN_PASSWORD (required, never stored).
Only data created by these scripts is ever deleted (tracked ids + exact fake names)."""
import os, json, time, datetime, random, requests, pathlib
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
_orig_init = requests.Session.__init__
def _init(self, *a, **k):  # retry transient TLS/connection errors (the shared host drops connections now and then)
    _orig_init(self, *a, **k); self.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1, allowed_methods=None, status_forcelist=[502, 503])))
requests.Session.__init__ = _init
W = os.getenv("RBP_BASE_URL", "https://automationintesting.online")
EV = pathlib.Path(__file__).resolve().parent.parent / "evidence" / "tc"
EV.mkdir(parents=True, exist_ok=True)
STATE = pathlib.Path(os.getenv("TC_STATE", "/tmp/tc_created.json"))
CLEAN_LOG = EV.parent / "cleanup_log.txt"

def now_ist():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")

def far_dates(nights=2):
    s = datetime.date.today() + datetime.timedelta(days=random.randint(700, 1500))
    return s.isoformat(), (s + datetime.timedelta(days=nights)).isoformat()

def admin_token():
    r = requests.post(W + "/ui-api/auth/login", json={"username": os.getenv("RBP_ADMIN_USER", "admin"), "password": os.environ["RBP_ADMIN_PASSWORD"]}, timeout=30)
    r.raise_for_status(); return r.json()["token"]

def _load():
    return json.loads(STATE.read_text()) if STATE.exists() else {"bookings": [], "rooms": [], "names": []}
def track(kind, value):
    s = _load(); s[kind].append(value); STATE.write_text(json.dumps(s))

def log(path, lines):
    with open(EV / path, "w") as f:
        f.write(f"# {path} - captured {now_ist()} - headless Chromium (Playwright) / requests on Linux box\n")
        f.write("\n".join(str(l) for l in lines) + "\n")

def cleanup(label=""):
    """Delete only what we created: tracked booking ids, tracked room ids, messages whose name is one of our fake names."""
    s = _load(); tok = admin_token(); C = {"token": tok}; out = []
    for b in s["bookings"]:
        r = requests.delete(f"{W}/ui-api/booking/{b}", cookies=C, timeout=30); out.append(f"DELETE {W}/ui-api/booking/{b} -> {r.status_code}")
    for rid in s["rooms"]:
        r = requests.delete(f"{W}/ui-api/room/{rid}", cookies=C, timeout=30); out.append(f"DELETE {W}/ui-api/room/{rid} -> {r.status_code}")
    msgs = requests.get(W + "/ui-api/message", cookies=C, timeout=30).json().get("messages", [])
    names = set(s["names"])
    for m in msgs:
        if m["name"] in names:
            r = requests.delete(f"{W}/ui-api/message/{m['id']}", cookies=C, timeout=30); out.append(f"DELETE {W}/ui-api/message/{m['id']} ({m['name']!r}, {m['subject']!r}) -> {r.status_code}")
    with open(CLEAN_LOG, "a") as f:
        f.write(f"\n# TC cleanup {label} {now_ist()}\n" + "\n".join(out) + "\n")
    STATE.write_text(json.dumps({"bookings": [], "rooms": [], "names": s["names"]}))
    print("\n".join(out)); return out

def submit_booking(page, first, last, email, phone, url, wait=2000, dbl=False):
    """Open reservation URL, press Reserve Now, fill form, submit; returns dict with POST status/body and card text."""
    res = {"posts": []}
    def on_resp(r):
        if r.url.endswith("/ui-api/booking") and r.request.method == "POST":
            try: body = r.text()
            except Exception: body = ""
            res["posts"].append({"status": r.status, "req": r.request.post_data, "body": body[:400]})
            if r.status == 201:
                try: track("bookings", json.loads(body)["bookingid"])
                except Exception: pass
    page.on("response", on_resp)
    page.goto(url, wait_until="networkidle")
    page.get_by_role("button", name="Reserve Now").first.click(); page.wait_for_timeout(500)
    page.fill("input[name=firstname]", first); page.fill("input[name=lastname]", last)
    page.fill("input[name=email]", email); page.fill("input[name=phone]", phone)
    track("names", f"{first} {last}")
    btn = page.get_by_role("button", name="Reserve Now").first
    if dbl: btn.dblclick()
    else: btn.click()
    page.wait_for_timeout(wait)
    t = page.inner_text("body"); i = t.find("Book This Room"); j = t.find("Booking Confirmed")
    res["card"] = (t[j:j + 200] if j >= 0 else t[i:i + 600] if i >= 0 else t[:300]).replace("\n", " | ")
    res["confirmed"] = "Booking Confirmed" in t
    res["crashed"] = "This page couldn" in t
    page.remove_listener("response", on_resp)
    return res

def admin_login_ui(page):
    page.goto(W + "/admin", wait_until="networkidle")
    page.fill("#username", os.getenv("RBP_ADMIN_USER", "admin")); page.fill("#password", os.environ["RBP_ADMIN_PASSWORD"])
    page.click("button:has-text('Login')"); page.wait_for_url("**/admin/rooms"); page.wait_for_load_state("networkidle")

def create_room_ui(page, name="901", rtype="Twin", price="120", accessible="false", features=("wifiCheckbox",)):
    """Create a room through the admin UI form; returns (room_id, post_response). Room is tracked for cleanup."""
    before = {r["roomid"] for r in requests.get(W + "/ui-api/room", timeout=30).json()["rooms"]}
    page.goto(W + "/admin/rooms", wait_until="networkidle")
    page.fill("#roomName", name); page.select_option("#type", rtype); page.select_option("#accessible", accessible); page.fill("#roomPrice", price)
    for f in features: page.check("#" + f)
    with page.expect_response(lambda r: r.url.endswith("/ui-api/room") and r.request.method == "POST") as ri:
        page.click("button:has-text('Create')")
    r_ = ri.value
    try: body_ = r_.text()
    except Exception: body_ = ""
    resp = {"status": r_.status, "text": body_, "req": r_.request.post_data}; page.wait_for_timeout(1500)
    rooms = requests.get(W + "/ui-api/room", timeout=30).json()["rooms"]
    mine = [r for r in rooms if r["roomName"] == name and r["roomid"] not in before]
    rid = mine[0]["roomid"] if mine else None
    if rid: track("rooms", rid)
    return rid, resp
