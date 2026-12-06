"""Booking-form / contact / security cases: TC-08, 13, 23, 24, 25, 26, 27, 28, 35.
All bookings use obviously fake data on room 1 with random dates 2-4 years out and are deleted in the finally block."""
import json, re, requests
from playwright.sync_api import sync_playwright
from tc_common import *

res = {}
def dates(n=1):
    s = datetime.date.today() + datetime.timedelta(days=random.randint(800, 1700)); return s.isoformat(), (s + datetime.timedelta(days=n)).isoformat()
def url(ci, co, room=1): return f"{W}/reservation/{room}?checkin={ci}&checkout={co}"
def short(r): return f"POST {[(x['status']) for x in r['posts']]} confirmed={r['confirmed']} crashed={r['crashed']} body={[x['body'][:110] for x in r['posts']]}"

try:
  with sync_playwright() as p:
    b = p.chromium.launch(); ck_ = lambda: {"token": admin_token()}  # fresh login each time: the shared site resets without warning and invalidates tokens
    def newpg(): return b.new_page(viewport={"width": 1366, "height": 900})

    # ---------------- TC-08 recovering from an error ----------------
    pg = newpg(); ci, co = dates(2); posts = []
    pg.on("response", lambda r: posts.append((r.status, r.request.post_data, r.text()[:200])) if r.url.endswith("/ui-api/booking") and r.request.method == "POST" else None)
    pg.goto(url(ci, co), wait_until="networkidle"); pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(500)
    vals = {"firstname": "Testy", "lastname": "Qaexample", "email": "testy.qa@", "phone": "01234567890"}
    for k, v in vals.items(): pg.fill(f"input[name={k}]", v)
    track("names", "Testy Qaexample")
    email_type = pg.get_attribute("input[name=email]", "type")
    pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(2000)
    err = pg.locator(".alert").all_inner_texts(); kept = {k: pg.input_value(f"input[name={k}]") for k in vals} if pg.locator("input[name=firstname]").count() else None
    validity = pg.evaluate("document.querySelector('input[name=email]') && document.querySelector('input[name=email]').validationMessage")
    pg.screenshot(path=str(EV / "TC-08_after_invalid_email.png"))
    n_after_first = len(posts)
    pg.fill("input[name=email]", "testy.qa@example.com"); pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(2500)
    for s_, req_, body_ in posts:
        if s_ == 201:
            try: track("bookings", json.loads(body_)["bookingid"])
            except Exception: pass
    conf = "Booking Confirmed" in pg.inner_text("body"); pg.screenshot(path=str(EV / "TC-08_after_fix_submit.png"))
    lines = [f"email field type attr: {email_type!r}; browser validationMessage: {validity!r}", f"submit with email 'testy.qa@': POSTs sent={n_after_first}; responses={[(s_, b_) for s_, _, b_ in posts[:n_after_first]]}; alert text={err}",
             f"other fields kept their values after the error: {kept}", f"after fixing email and submitting again: POST statuses={[s_ for s_, _, _ in posts]}; Booking Confirmed shown: {conf}"]
    # did error clear?
    ok08 = bool(err or validity) and kept == vals | {"email": "testy.qa@"} and conf
    log("TC-08_error_recovery.txt", lines + [f"RESULT: {'PASS' if ok08 else 'FAIL'}"]); res["TC-08"] = (ok08, lines); pg.close()

    # ---------------- TC-13 back-to-back bookings ----------------
    ci, co = dates(2); d3 = (datetime.date.fromisoformat(co) + datetime.timedelta(days=2)).isoformat()
    A = {"roomid": 1, "firstname": "Testy", "lastname": "Qaexample", "depositpaid": False, "email": "testy.qa@example.com", "phone": "01234567890", "bookingdates": {"checkin": ci, "checkout": co}}
    ra = requests.post(W + "/ui-api/booking", json=A, timeout=30); track("names", "Testy Qaexample")
    if ra.status_code == 201: track("bookings", ra.json()["bookingid"])
    pg = newpg(); rb = submit_booking(pg, "Testy", "Qaexample", "testy.qa@example.com", "01234567890", url(co, d3)); pg.screenshot(path=str(EV / "TC-13_back_to_back_B.png"))
    rep = requests.get(f"{W}/ui-api/report/room/1", timeout=30).json()
    lines = [f"A (API setup): {ci} -> {co}: {ra.status_code} {ra.text[:120]}", f"B (UI): check-in {co} (A's checkout day) -> {d3}: {short(rb)}", f"card text: {rb['card'][:150]}", f"report API has A and B as separate ranges: {[(x['start'], x['end']) for x in rep if x['start'] in (ci, co)]}"]
    ok13 = ra.status_code == 201 and rb["confirmed"]
    log("TC-13_back_to_back.txt", lines + [f"RESULT: {'PASS' if ok13 else 'FAIL'}"]); res["TC-13"] = (ok13, lines); pg.close()

    # ---------------- TC-23 name boundaries ----------------
    lines = []; ok23 = True
    cases = [("Te", "Qaexample", False), ("Tes", "Qaexample", True), ("T" * 18, "Qaexample", True), ("T" * 19, "Qaexample", False),
             ("Testy", "Qa", False), ("Testy", "Qaa", True), ("Testy", "Q" * 30, True), ("Testy", "Q" * 31, False)]
    for f, l, should in cases:
        ci, co = dates(1); pg = newpg(); r = submit_booking(pg, f, l, "testy.qa@example.com", "01234567890", url(ci, co)); got = r["confirmed"]
        lines.append(f"first={len(f)} chars, last={len(l)} chars -> expected {'accept' if should else 'reject'}; got {'accepted' if got else 'rejected'}: {short(r)}"); ok23 &= (got == should); pg.close()
    log("TC-23_name_boundaries.txt", lines + [f"RESULT: {'PASS' if ok23 else 'FAIL'}"]); res["TC-23"] = (ok23, lines)

    # ---------------- TC-24 phone boundaries ----------------
    lines = []; ok24 = True
    for ph, should in (("0123456789", False), ("01234567890", True), ("0" * 21, True), ("0" * 22, False), ("abcdefghijk", False)):
        ci, co = dates(1); pg = newpg(); r = submit_booking(pg, "Testy", "Qaexample", "testy.qa@example.com", ph, url(ci, co)); got = r["confirmed"]
        lines.append(f"phone={ph!r} ({len(ph)} chars) -> expected {'accept' if should else 'reject'}; got {'accepted' if got else 'rejected'}: {short(r)}"); ok24 &= (got == should); pg.close()
    log("TC-24_phone_boundaries.txt", lines + [f"RESULT: {'PASS' if ok24 else 'FAIL'}"]); res["TC-24"] = (ok24, lines)

    # ---------------- TC-25 special characters ----------------
    lines = []; ok25 = True; accepted = []
    for f in ("O'Neil", "Anne-Marie", "Zoë", "🙂", "<b>Testy</b>"):
        ci, co = dates(1); pg = newpg(); r = submit_booking(pg, f, "Qaexample", "testy.qa@example.com", "01234567890", url(ci, co)); got = r["confirmed"]
        if got: accepted.append(f)
        real_name = f in ("O'Neil", "Anne-Marie", "Zoë")
        lines.append(f"firstname={f!r} (len {len(f)}, {len(f.encode('utf-16-le'))//2} UTF-16 units): {'accepted' if got else 'rejected'}: {short(r)}")
        if real_name: ok25 &= got
        pg.close()
    # admin display: room 1 bookings table + message list render names as text?
    ap = newpg(); admin_login_ui(ap); ap.goto(W + "/admin/room/1", wait_until="networkidle"); ap.wait_for_timeout(1500)
    html_check = ap.evaluate("""()=>({boldTags:[...document.querySelectorAll('b')].filter(e=>/Testy/.test(e.innerText)).length, literal:document.body.innerText.includes('<b>Testy</b>')})""")
    ap.screenshot(path=str(EV / "TC-25_admin_room1_bookings.png"), full_page=True)
    ap.goto(W + "/admin/message", wait_until="networkidle"); ap.wait_for_timeout(1500)
    html_check2 = ap.evaluate("""()=>({boldTags:[...document.querySelectorAll('b')].filter(e=>/Testy/.test(e.innerText)).length, literal:document.body.innerText.includes('<b>Testy</b>')})""")
    ap.screenshot(path=str(EV / "TC-25_admin_messages.png"))
    lines += [f"admin room-1 bookings page: <b> element rendered from name? {html_check['boldTags']>0}; literal '<b>Testy</b>' shown as text: {html_check['literal']}", f"admin messages page: <b> rendered? {html_check2['boldTags']>0}; literal text shown: {html_check2['literal']}",
              "note: confirmation screen shows dates only (no name), so the guest-side display of names was not applicable"]
    if "<b>Testy</b>" in accepted: ok25 &= html_check["boldTags"] == 0 and html_check2["boldTags"] == 0
    log("TC-25_special_chars.txt", lines + [f"RESULT: {'PASS' if ok25 else 'FAIL'}"]); res["TC-25"] = (ok25, lines); ap.close()

    # ---------------- TC-26 double click ----------------
    lines = []; ok26 = True
    for i in range(3):
        ci, co = dates(1); pg = newpg(); r = submit_booking(pg, "Testy", "Qaexample", "testy.qa@example.com", "01234567890", url(ci, co), wait=3000, dbl=True)
        lst = requests.get(f"{W}/ui-api/booking?roomid=1", cookies=ck_(), timeout=30).json()["bookings"]; mine = [x for x in lst if x["bookingdates"]["checkin"] == ci]
        lines.append(f"run {i+1}: POSTs sent={len(r['posts'])} statuses={[x['status'] for x in r['posts']]} bookings stored for those dates={len(mine)} page crashed={r['crashed']} confirmation shown={r['confirmed']}")
        ok26 &= (len(r["posts"]) == 1 and len(mine) == 1 and not r["crashed"]); 
        if i == 0: pg.screenshot(path=str(EV / "TC-26_after_double_click.png"))
        pg.close()
    log("TC-26_double_click.txt", lines + ["expected: exactly one POST/booking and the button disabled after the first click", f"RESULT: {'PASS' if ok26 else 'FAIL'}"]); res["TC-26"] = (ok26, lines)

    # ---------------- TC-27 very long contact message ----------------
    lines = []; ok27 = True; ap = newpg(); admin_login_ui(ap)
    for n, should in ((2000, True), (2001, False)):
        cp = newpg(); posts = []
        cp.on("response", lambda r: posts.append((r.status, r.text()[:200])) if r.url.endswith("/ui-api/message") and r.request.method == "POST" else None)
        cp.goto(W + "/", wait_until="networkidle"); subj = f"TC-27 Testy subject {n}"
        cp.fill("#name", "Testy QA"); cp.fill("#email", "testy.qa@example.com"); cp.fill("#phone", "01234567890"); cp.fill("#subject", subj); cp.fill("#description", "a" * n)
        track("names", "Testy QA"); cp.get_by_role("button", name="Submit").click(); cp.wait_for_timeout(2000)
        accepted_ = any(s_ == 200 for s_, _ in posts); alert = cp.locator(".alert").all_inner_texts()
        lines.append(f"{n} chars: POST {posts} -> {'accepted' if accepted_ else 'rejected'}; alert={alert}")
        if n == 2001: cp.screenshot(path=str(EV / "TC-27_2001_chars_rejected.png"))
        ok27 &= (accepted_ == should)
        if accepted_:
            msgs = requests.get(W + "/ui-api/message", cookies=ck_(), timeout=30).json()["messages"]; mid = next(m["id"] for m in msgs if m["subject"] == subj)
            full = requests.get(f"{W}/ui-api/message/{mid}", cookies=ck_(), timeout=30).json(); stored = len(full.get("message", full.get("description", "")))
            ap.route("**/ui-api/message/*", lambda route: route.continue_() if route.request.url.rstrip("/").endswith(f"/{mid}") or not re.search(r"/ui-api/message/\d+", route.request.url) else route.abort())
            ap.goto(W + "/admin/message", wait_until="networkidle"); ap.wait_for_timeout(1000)
            ap.locator(".row.detail", has_text=subj).first.locator("p").first.click(); ap.wait_for_timeout(2000)
            shown = ap.evaluate("""()=>Math.max(...[...document.querySelectorAll('.modal *, [class*=modal] *, p, div')].map(e=>e.children.length===0?(e.textContent.match(/a{50,}/)||[''])[0].length:0))""")
            ap.screenshot(path=str(EV / "TC-27_admin_message_2000.png")); ap.unroute("**/ui-api/message/*")
            lines.append(f"stored by API: {stored} chars (GET /ui-api/message/{mid}); admin modal shows a run of {shown} 'a' characters (page text, not truncated visually if == {n})")
            ok27 &= (stored == n and shown == n)
        cp.close()
    log("TC-27_long_message.txt", lines + [f"RESULT: {'PASS' if ok27 else 'FAIL'}"]); res["TC-27"] = (ok27, lines); ap.close()

    # ---------------- TC-28 interrupted flow ----------------
    ci, co = dates(2); pg = newpg(); posts = []
    pg.on("response", lambda r: posts.append((r.status, r.text()[:160])) if r.url.endswith("/ui-api/booking") and r.request.method == "POST" else None)
    pg.goto(W + "/", wait_until="networkidle"); pg.goto(url(ci, co), wait_until="networkidle")
    pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(500)
    pg.fill("input[name=firstname]", "Testy"); pg.fill("input[name=lastname]", "Qaexample")
    pg.go_back(wait_until="networkidle"); s1 = pg.url; pg.go_forward(wait_until="networkidle"); pg.wait_for_timeout(1000)
    t1 = pg.inner_text("body"); form_after_fwd = pg.locator("input[name=firstname]").count(); card_ok1 = "Price Summary" in t1 and "Reserve Now" in t1 and "This page couldn" not in t1
    pg.screenshot(path=str(EV / "TC-28_after_back_forward.png"))
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(1000); t2 = pg.inner_text("body"); card_ok2 = "Price Summary" in t2 and "Reserve Now" in t2 and "This page couldn" not in t2
    pg.screenshot(path=str(EV / "TC-28_after_refresh.png"))
    pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(500)
    for k, v in {"firstname": "Testy", "lastname": "Qaexample", "email": "testy.qa@example.com", "phone": "01234567890"}.items(): pg.fill(f"input[name={k}]", v)
    track("names", "Testy Qaexample"); pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(2500)
    for s_, b_ in posts:
        if s_ == 201: track("bookings", json.loads(b_)["bookingid"])
    conf = "Booking Confirmed" in pg.inner_text("body")
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(1000); t3 = pg.inner_text("body"); pg.screenshot(path=str(EV / "TC-28_refresh_after_confirmation.png"))
    lst = requests.get(f"{W}/ui-api/booking?roomid=1", cookies=ck_(), timeout=30).json()["bookings"]; mine = [x for x in lst if x["bookingdates"]["checkin"] == ci]
    lines = [f"history: home -> reservation; filled 2 fields; Back -> {s1}; Forward -> page intact (card+Reserve Now, no crash): {card_ok1}; form input still open after Forward: {form_after_fwd>0}", f"Refresh mid-flow -> page intact: {card_ok2}",
             f"then completed booking once: POSTs={[s_ for s_, _ in posts]}; Booking Confirmed: {conf}", f"refresh on confirmation page -> shows fresh booking card (no re-submission): {'Reserve Now' in t3 and 'Booking Confirmed' not in t3}; POST count after refresh still {len(posts)}",
             f"bookings stored for {ci} (admin API): {len(mine)}"]
    ok28 = card_ok1 and card_ok2 and conf and len(posts) == 1 and len(mine) == 1
    log("TC-28_interrupted_flow.txt", lines + [f"RESULT: {'PASS' if ok28 else 'FAIL'}"]); res["TC-28"] = (ok28, lines); pg.close()

    # ---------------- TC-35 admin session / cookie basics ----------------
    lines = []; ctx = b.new_context(viewport={"width": 1366, "height": 900}); pg = ctx.new_page(); admin_login_ui(pg)
    ck = [c for c in ctx.cookies() if c["name"] == "token"]; jsvis = pg.evaluate("document.cookie.includes('token=')")
    flags = {k: ck[0].get(k) for k in ("httpOnly", "secure", "sameSite", "path", "expires")} if ck else None
    old = ck[0]["value"] if ck else None
    # sanity: token works now
    now_ok = requests.get(W + "/ui-api/message/count", cookies={"token": old}, timeout=30).status_code
    with pg.expect_response(lambda r: "/ui-api/auth/logout" in r.url) as lo: pg.get_by_role("button", name="Logout").first.click()
    lo_status = lo.value.status; pg.wait_for_timeout(1500); url_after = pg.url
    ck2 = [c for c in ctx.cookies() if c["name"] == "token"]
    replay = requests.get(W + "/ui-api/booking?roomid=1", cookies={"token": old}, timeout=30); replay2 = requests.get(W + "/ui-api/message/count", cookies={"token": old}, timeout=30)
    noauth = requests.get(W + "/ui-api/booking?roomid=1", timeout=30)
    pg.goto(W + "/admin/rooms", wait_until="networkidle"); pg.wait_for_timeout(1000); direct = pg.inner_text("body")[:80].replace("\n", " | ")
    lines = [f"token cookie flags after admin login (Chromium): {flags} (value not stored here)", f"cookie readable by page JavaScript (document.cookie contains token): {jsvis}", f"token valid before logout: GET /ui-api/message/count -> {now_ok}",
             f"Logout click -> POST /ui-api/auth/logout {lo_status}; url after: {url_after}; token cookie still present in browser: {bool(ck2)}",
             f"replay OLD token after logout: GET /ui-api/booking?roomid=1 -> {replay.status_code} {replay.text[:80]}; GET /ui-api/message/count -> {replay2.status_code} {replay2.text[:60]}",
             f"no token at all: GET /ui-api/booking?roomid=1 -> {noauth.status_code} {noauth.text[:60]}", f"opening /admin/rooms after logout shows: {direct}"]
    ok35 = bool(flags) and flags["secure"] and flags["sameSite"] in ("Lax", "Strict") and replay.status_code == 401
    log("TC-35_session_cookie.txt", lines + ["expected: Secure + SameSite set, HttpOnly ideally; old token rejected after logout; admin API never works without token", f"RESULT: {'PASS' if ok35 else 'FAIL'} (httpOnly={flags and flags['httpOnly']}, secure={flags and flags['secure']}, sameSite={flags and flags['sameSite']}, old token after logout -> {replay.status_code})"])
    res["TC-35"] = (ok35, lines); b.close()
finally:
    cleanup("batch3")
print(json.dumps({k: v[0] for k, v in res.items()}))
for k in res: print("=====", k); print("\n".join(open(EV / [f for f in sorted(os.listdir(EV)) if f.startswith(k + "_") and f.endswith(".txt")][0]).read().splitlines()[1:])[:1800])
