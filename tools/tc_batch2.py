"""Admin + integration cases: TC-04, 12, 18, 19, 20, 21, 30, 31. Creates ONE test room ('901', Twin) and a few bookings/messages
with obviously fake names; everything is deleted in the finally block (see evidence/cleanup_log.txt)."""
import json, re, requests
from playwright.sync_api import sync_playwright
from tc_common import *

res = {}
def ui_calendar_unavailable(page):
    return page.evaluate("""()=>[...document.querySelectorAll('.rbc-event, [class*=event]')].filter(e=>/Unavailable/i.test(e.innerText)).length""")

try:
  with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1366, "height": 900})
    admin_login_ui(pg); C = {"token": admin_token()}

    # ---------------- TC-04 admin rooms list layout/consistency ----------------
    pg.goto(W + "/admin/rooms", wait_until="networkidle")
    bt = pg.inner_text("body"); head = bt[bt.find("Room #"):bt.find("Room #") + 60].replace("\n", " ").replace("  ", " ")
    first = pg.locator("[data-testid=roomlisting]").first.inner_text().replace("\n", " | ")
    pg.screenshot(path=str(EV / "TC-04_admin_rooms_list.png"), full_page=True)
    pg.locator("[data-testid=roomlisting]").first.click(); pg.wait_for_selector("button:has-text('Edit')"); detail = pg.inner_text("body"); 
    pg.screenshot(path=str(EV / "TC-04_admin_room_detail.png"), full_page=True)
    pub = requests.get(W + "/ui-api/room/1", timeout=30).json()
    lines = [f"admin list header: {head}", f"admin list first row: {first}", f"public API room 1 roomPrice={pub['roomPrice']}; public site shows '£{pub['roomPrice']} per night' (TC-01 evidence)",
             f"admin detail page text (excerpt): {detail[detail.find('Room:'):detail.find('Room:')+260].replace(chr(10),' | ')}",
             f"currency symbol '£' present in admin list row: {'£' in first}; in admin detail page: {'£' in detail}",
             f"accessible shown as raw '{'true' if 'true' in first else 'false'}' (not Yes/No or icon)",
             "empty-list state: NOT tested (would need deleting other testers' rooms)"]
    log("TC-04_admin_list_consistency.txt", lines); res["TC-04"] = lines

    # ---------------- TC-19 create room ----------------
    rid, resp = create_room_ui(pg, "901", "Twin", "120", "false", ("wifiCheckbox",))
    api = requests.get(f"{W}/ui-api/room/{rid}", timeout=30).json()
    pg.goto(W + "/admin/rooms", wait_until="networkidle")
    rowtxt = pg.locator("[data-testid=roomlisting]", has_text="901").first.inner_text().replace("\n", " | ")
    pg.screenshot(path=str(EV / "TC-19_admin_list_after_create.png"), full_page=True)
    pub = b.new_page(viewport={"width": 1366, "height": 900}); pub.goto(W + "/", wait_until="networkidle")
    home_cards = pub.evaluate("""()=>[...document.querySelectorAll('.card')].filter(c=>c.querySelector('img')&&/Book now/i.test(c.innerText)).map(c=>c.innerText.replace(/\\n+/g,' | ').slice(0,60))""")
    pub.screenshot(path=str(EV / "TC-19_public_home_after_create.png"), full_page=True)
    rpage = b.new_page(viewport={"width": 1366, "height": 900}); rpage.goto(f"{W}/reservation/{rid}?checkin=2031-01-10&checkout=2031-01-12", wait_until="networkidle")
    rtxt = rpage.inner_text("body")
    on_home = any("Twin" in c for c in home_cards)
    lines = [f"POST /ui-api/room -> {resp["status"]} body={resp["text"]} (no room id returned)", f"request body: {resp["req"]}",
             f"new room id (found via GET /ui-api/room): {rid}", f"GET /ui-api/room/{rid}: {json.dumps(api)}", f"admin list row: {rowtxt}",
             f"public home page cards ({len(home_cards)}): {home_cards}", f"new Twin £120 room on public HOME page: {on_home}",
             f"direct URL /reservation/{rid}: shows 'Twin'/'£120'? {'Twin' in rtxt or '901' in rtxt} / {'£120' in rtxt}; title text: {rtxt[rtxt.find('Single Room') if 'Single Room' in rtxt else 0:][:0]}"]
    rpage.screenshot(path=str(EV / "TC-19_public_reservation_page_new_room.png"))
    log("TC-19_admin_create_room.txt", lines); res["TC-19"] = (rid, on_home, api, rowtxt, lines)

    # ---------------- TC-20 edit price, TC-31 admin change reaches public ----------------
    pg.goto(W + "/admin/rooms", wait_until="networkidle"); pg.locator("[data-testid=roomlisting]", has_text="901").first.click(); pg.wait_for_selector("button:has-text('Edit')")
    pg.get_by_role("button", name="Edit").click(); pg.wait_for_timeout(500)
    pg.fill("#roomPrice", "135"); pg.check("#tvCheckbox"); pg.select_option("#type", "Double")
    with pg.expect_response(lambda r: f"/ui-api/room/{rid}" in r.url and r.request.method == "PUT") as ri: pg.get_by_role("button", name="Update").click()
    pr = ri.value; put = {"status": pr.status, "text": pr.text(), "req": pr.request.post_data}; pg.wait_for_timeout(1500)
    detail = pg.inner_text("body"); pg.screenshot(path=str(EV / "TC-20_admin_detail_after_edit.png"))
    api2 = requests.get(f"{W}/ui-api/room/{rid}", timeout=30).json()
    rpage.goto(f"{W}/reservation/{rid}?checkin=2031-01-10&checkout=2031-01-12", wait_until="networkidle"); rtxt = rpage.inner_text("body")
    m = re.search(r"£(\d+) x (\d+) nights\s*£(\d+)", rtxt); summ = m.groups() if m else None
    rpage.screenshot(path=str(EV / "TC-20_public_reservation_after_edit.png"))
    lines = [f"PUT /ui-api/room/{rid} -> {put["status"]} req={put["req"][:300]} resp={put["text"][:100]}", f"admin detail after edit: {detail[detail.find('Room:'):detail.find('Room:')+260].replace(chr(10),' | ')}",
             f"GET /ui-api/room/{rid}: {json.dumps(api2)}", f"public reservation summary (price, nights, subtotal): {summ} full: {rtxt[rtxt.find('Price Summary'):rtxt.find('Price Summary')+120].replace(chr(10),' | ')}"]
    ok20 = put["status"] == 200 and api2["roomPrice"] == 135 and "135" in detail and summ == ("135", "2", "270")
    log("TC-20_admin_edit_price.txt", lines + [f"RESULT: {'PASS' if ok20 else 'FAIL'}"]); res["TC-20"] = (ok20, lines)
    pub.goto(W + "/", wait_until="networkidle")
    home_cards2 = pub.evaluate("""()=>[...document.querySelectorAll('.card')].filter(c=>c.querySelector('img')&&/Book now/i.test(c.innerText)).map(c=>c.innerText.replace(/\\n+/g,' | ').slice(0,40)+' '+(c.innerText.match(/£\\d+/)||[''])[0])""")
    pub.reload(wait_until="networkidle"); pub.screenshot(path=str(EV / "TC-31_public_home_after_admin_change.png"), full_page=True)
    on_home2 = len(home_cards2) > 3 or any("135" in c for c in home_cards2)
    lines = [f"edited in admin: type Twin->Double, price 120->135, +TV (PUT {put["status"]})", f"GET /ui-api/room/{rid} shows: type={api2['type']} price={api2['roomPrice']} features={api2['features']}",
             f"public reservation page summary shows £135: {summ}", f"public HOME page cards after reload: {home_cards2}", f"edited room visible on home page: {on_home2}"]
    ok31 = api2["type"] == "Double" and api2["roomPrice"] == 135 and on_home2
    log("TC-31_admin_to_public.txt", lines + [f"RESULT: {'PASS' if ok31 else 'FAIL'}"]); res["TC-31"] = (ok31, lines)

    # ---------------- TC-21 + TC-30 (bookings on my room) ----------------
    ci, co = far_dates(2)
    before_posts = None
    cpg = b.new_page(viewport={"width": 1366, "height": 900}); cpg.goto(f"{W}/reservation/{rid}?checkin={ci}&checkout={co}", wait_until="networkidle")
    ptxt = cpg.inner_text("body"); psum = ptxt[ptxt.find("Price Summary"):ptxt.find("Reserve Now")].replace("\n", " | "); public_total = int(re.findall(r"Total \| £(\d+)", psum)[-1]); cpg.close()
    r1 = submit_booking(b.new_page(viewport={"width": 1366, "height": 900}), "Testy", "Qaexample", "testy.qa@example.com", "01234567890", f"{W}/reservation/{rid}?checkin={ci}&checkout={co}")
    post = r1["posts"][0] if r1["posts"] else {}
    bid = json.loads(post["body"])["bookingid"] if post.get("status") == 201 else None
    admin_list = requests.get(f"{W}/ui-api/booking?roomid={rid}", cookies=C, timeout=30).json().get("bookings", [])
    rec = next((x for x in admin_list if x["bookingid"] == bid), None)
    pg.goto(f"{W}/admin/room/{rid}", wait_until="networkidle"); pg.wait_for_timeout(1000)
    roompage = pg.inner_text("body"); pg.screenshot(path=str(EV / "TC-30_admin_room_page_booking.png"), full_page=True)
    rep = requests.get(f"{W}/ui-api/report/room/{rid}", timeout=30).json()
    adm_price = re.search(r"Testy\s+Qaexample\s+(\d+)", roompage); adm_price = int(adm_price.group(1)) if adm_price else None
    lines = [f"public price summary shown to guest before booking: {psum}", f"admin room page 'Price' column for the same booking: {adm_price} (public Total was £{public_total})", f"UI POST body: {post.get('req')}", f"UI POST response: {post.get('status')} {post.get('body')}", f"confirmation screen text: {r1['card']}",
             f"admin record (GET /ui-api/booking?roomid={rid}, admin cookie): {json.dumps(rec)}", f"admin room page booking table text: {roompage[roompage.find('First name'):roompage.find('First name')+260].replace(chr(10),' | ')}",
             f"public report API for room: {json.dumps(rep)}"]
    sent = json.loads(post["req"]) if post.get("req") else {}
    same = rec and all(rec[k] == sent[k] for k in ("firstname", "lastname", "roomid", "depositpaid")) and rec["bookingdates"] == sent["bookingdates"]
    conf_dates = ci in r1["card"] and co in r1["card"]
    ok30 = bool(same) and conf_dates and post.get("status") == 201 and any(x["start"] == ci and x["end"] == co for x in rep)
    log("TC-30_ui_api_admin_agreement.txt", lines + [f"dates on confirmation == POST == admin record: {conf_dates} / {bool(same)}; depositpaid stored={rec and rec['depositpaid']}", f"RESULT: {'PASS' if ok30 else 'FAIL'}"]); res["TC-30"] = (ok30, lines)

    # TC-21: delete booking in admin UI, check dates free
    cal = b.new_page(viewport={"width": 1366, "height": 900})
    unav_before = any(x["start"] == ci for x in requests.get(f"{W}/ui-api/report/room/{rid}", timeout=30).json())
    # find delete control on admin room page
    delctl = pg.evaluate("""()=>[...document.querySelectorAll('.fa-remove, [class*=delete], [class*=Delete], [data-testid*=elete]')].map(e=>e.className+'|'+(e.getAttribute('data-testid')||'')+'|'+e.id)""")
    used = "UI"
    pg.screenshot(path=str(EV / "TC-21_admin_room_page_before_delete.png"), full_page=True)
    try:
        pg.goto(f"{W}/admin/room/{rid}", wait_until="networkidle"); pg.wait_for_selector(".bookingDelete", timeout=8000)
        with pg.expect_response(lambda r: "/ui-api/booking/" in r.url and r.request.method == "DELETE", timeout=8000) as di: pg.locator(".bookingDelete").first.click()
        dstatus = di.value.status; pg.screenshot(path=str(EV / "TC-21_admin_room_page_after_delete.png"), full_page=True)
    except Exception as e:
        used = f"UI control not found/failed ({str(e)[:80]}) -> admin API fallback"
        d = requests.delete(f"{W}/ui-api/booking/{bid}", cookies=C, timeout=30); dstatus = d.status_code
    pg.wait_for_timeout(1000)
    after = requests.get(f"{W}/ui-api/report/room/{rid}", timeout=30).json()
    free = not any(x["start"] == ci for x in after)
    cal.goto(f"{W}/reservation/{rid}?checkin={ci}&checkout={co}", wait_until="networkidle")
    gone_admin = not any(x["bookingid"] == bid for x in requests.get(f"{W}/ui-api/booking?roomid={rid}", cookies=C, timeout=30).json().get("bookings", []))
    lines = [f"delete controls found on admin room page: {delctl}", f"dates {ci}->{co} Unavailable before delete: {unav_before}", f"delete route used: {used}; DELETE status {dstatus}",
             f"booking still in admin list: {not gone_admin}; dates still Unavailable in report API after delete: {not free}"]
    ok21 = unav_before and dstatus == 200 and gone_admin and free
    log("TC-21_admin_delete_booking.txt", lines + [f"RESULT: {'PASS' if ok21 else 'FAIL'}"]); res["TC-21"] = (ok21, lines, used)

    # ---------------- TC-12 price summary (public, room 1 + room 2) ----------------
    lines = []; ok12 = True
    for room, price in ((1, 100), (2, 150)):
        for nights in (1, 3):
            d0 = datetime.date.today() + datetime.timedelta(days=900)
            u = f"{W}/reservation/{room}?checkin={d0}&checkout={d0 + datetime.timedelta(days=nights)}"
            cal.goto(u, wait_until="networkidle"); t = cal.inner_text("body"); s = t[t.find("Price Summary"):t.find("Reserve Now")].replace("\n", " | ")
            nums = re.findall(r"£(-?\d+)", s); exp_sub = price * nights
            good = f"£{price} x {nights} night" in s and str(exp_sub) in nums and "Cleaning fee" in s and "Service fee" in s and nums[-1] == str(exp_sub + 25 + 15)
            ok12 = ok12 and good; lines.append(f"room {room} {nights} night(s): '{s}' -> subtotal expected £{exp_sub}, total expected £{exp_sub+40}: {'OK' if good else 'MISMATCH'}")
            if room == 1 and nights == 3: cal.screenshot(path=str(EV / "TC-12_price_summary_3_nights.png"))
    lines.append(f"stored booking record fields (admin API): {sorted(rec.keys()) if rec else None} -> no price field in the booking record")
    lines.append(f"guest-facing Total for the TC-30 booking (room {rid}, 2 nights x £135): £{public_total}; admin room page 'Price' for that same booking: {adm_price} -> {'MATCH' if adm_price == public_total else 'MISMATCH (cleaning £25 + service £15 missing in admin)'}")
    ok12 = ok12 and adm_price == public_total
    log("TC-12_price_summary.txt", lines + [f"RESULT: {'PASS' if ok12 else 'FAIL (summary arithmetic OK; total shown to guest != price stored/shown in admin)'}"]); res["TC-12"] = (ok12, lines)

    # ---------------- TC-18 message reaches admin inbox unread ----------------
    def snap():
        m = requests.get(W + "/ui-api/message", cookies=C, timeout=30).json()["messages"]; c = requests.get(W + "/ui-api/message/count", cookies=C, timeout=30).json()["count"]
        return m, c
    m0, c0 = snap()
    cp = b.new_page(viewport={"width": 1366, "height": 900}); cp.goto(W + "/", wait_until="networkidle")
    subj = f"TC-18 Testy subject {random.randint(100,999)}"
    cp.fill("#name", "Testy QA"); cp.fill("#email", "testy.qa@example.com"); cp.fill("#phone", "01234567890"); cp.fill("#subject", subj); cp.fill("#description", "TC-18 test message from Testy QA, please ignore it.")
    track("names", "Testy QA"); cp.get_by_role("button", name="Submit").click(); cp.wait_for_timeout(2000)
    m1, c1 = snap()
    mine = next((x for x in m1 if x["subject"] == subj), None)
    reqs = []
    def guard(route):
        u = route.request.url; reqs.append((route.request.method, u.replace(W, "")))
        if route.request.method in ("GET", "PUT", "POST", "DELETE") and not u.rstrip("/").endswith(f"/{mine['id']}") and re.search(r"/ui-api/message/\d+", u):
            reqs.append(("ABORTED (not my message id)", u.replace(W, ""))); route.abort()
        else: route.continue_()
    pg.route("**/ui-api/message/*", guard)
    pg.goto(W + "/admin/message", wait_until="networkidle"); pg.wait_for_timeout(1500)
    row = pg.locator(".row.detail", has_text=subj).first; cls = row.get_attribute("class"); weight = row.locator("p").first.evaluate("e=>getComputedStyle(e).fontWeight"); dom_id = row.get_attribute("id")
    nav = pg.locator("a", has_text="Messages").first.inner_text().replace("\n", " ")
    pg.screenshot(path=str(EV / "TC-18_admin_inbox_unread.png"))
    row.locator("p").first.click(); pg.wait_for_timeout(2000)
    modal = pg.inner_text("body"); pg.screenshot(path=str(EV / "TC-18_admin_message_opened.png"))
    m2, c2 = snap(); mine2 = next((x for x in m2 if x["id"] == mine["id"]), None)
    unread_list_1 = sum(1 for x in m1 if not x["read"]); unread_list_2 = sum(1 for x in m2 if not x["read"])
    lines = [f"before send: list unread={sum(1 for x in m0 if not x['read'])}, count API={c0}", f"after send: my message id={mine['id']} read={mine['read']}; list unread={unread_list_1}, count API={c1}", f"admin inbox row DOM id={dom_id!r} (my real message id is {mine['id']}: the UI uses the list index as element id), class={cls!r} (read-false = unread), first cell font-weight={weight}, nav label: {nav!r}",
             f"after opening my message in admin: read={mine2 and mine2['read']}; list unread={unread_list_2}, count API={c2}", f"requests the UI sent when I opened it: {reqs}", f"opened message text shows subject+body: {subj in modal and 'TC-18 test message' in modal}",
             "note: other testers use this shared admin concurrently, so the global counter can move for reasons other than my message; the per-message read flag is the reliable signal"]
    ok18 = mine and not mine["read"] and "read-false" in cls and mine2 and mine2["read"] and (c1 >= c0 + 1 or unread_list_1 == unread_list_2 + 1)
    log("TC-18_message_to_admin.txt", lines + [f"RESULT: {'PASS' if ok18 else 'FAIL'}"]); res["TC-18"] = (bool(ok18), lines)
    b.close()
finally:
    cleanup("batch2")
print(json.dumps({k: (v[0] if isinstance(v, tuple) else None) for k, v in res.items()}, default=str))
for k in ("TC-04", "TC-19", "TC-31", "TC-21", "TC-12", "TC-18", "TC-30", "TC-20"):
    print("=====", k); print("\n".join(open(EV / [f for f in os.listdir(EV) if f.startswith(k) and f.endswith(".txt")][0]).read().splitlines()[1:]))
