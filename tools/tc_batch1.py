"""TC-01, 02, 03, 05, 09, 10 - public pages (no admin data changed except 1 contact message, deleted by cleanup)."""
import json, requests
from playwright.sync_api import sync_playwright
from tc_common import *

out = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- TC-01 room cards vs API ----------
    pg = b.new_page(viewport={"width": 1366, "height": 768})
    pg.goto(W + "/", wait_until="networkidle")
    rooms = requests.get(W + "/ui-api/room", timeout=30).json()["rooms"]
    pg.locator("text=Our Rooms").first.scroll_into_view_if_needed()
    cards = pg.evaluate("""()=>[...document.querySelectorAll('.card, [class*=room-card], [class*=card]')].filter(c=>c.querySelector('img') && /Book now/i.test(c.innerText)).map(c=>({text:c.innerText.replace(/\\n+/g,' | '), imgOk:(()=>{const i=c.querySelector('img');return i.complete&&i.naturalWidth>0})(), btn:/Book now/i.test(c.innerText)}))""")
    lines = [f"API rooms ({len(rooms)}): " + json.dumps([{k: r[k] for k in ("roomid", "roomName", "type", "roomPrice", "features")} for r in rooms]), f"cards found: {len(cards)}"]
    ok = len(cards) == len(rooms)
    lines.append(f"cards on home page = {len(cards)}, rooms in API = {len(rooms)} -> {'match' if ok else 'MISMATCH (home page JS does rooms.slice(0,3), see evidence/web/WEB-JS-source_excerpts.txt)'}")
    for idx, r in enumerate(rooms):
        card = cards[idx] if idx < len(cards) else None
        if card and r["type"] not in card["text"][:15]: card = None
        has_price = card and f"£{r['roomPrice']}" in card["text"]
        has_feat = card and all(f in card["text"] for f in r["features"])
        has_night = card and "per night" in card["text"]
        lines.append(f"room {r['roomid']} {r['type']}: card={'yes' if card else 'NO'} price£{r['roomPrice']}={'yes' if has_price else 'NO'} features{r['features']}={'yes' if has_feat else 'NO(not shown as text)'} 'per night'={'yes' if has_night else 'NO'} img_loaded={card and card['imgOk']} book_btn={card and card['btn']}")
        lines.append("   card text: " + (card["text"][:200] if card else "-"))
        ok = ok and bool(card) and has_price and has_night and card["imgOk"] and card["btn"]
    pg.screenshot(path=str(EV / "TC-01_home_room_cards.png"), full_page=True)
    log("TC-01_room_cards.txt", lines + [f"RESULT: {'PASS' if ok else 'CHECK'}"]); out["TC-01"] = (ok, lines)
    pg.close()

    # ---------- TC-02 responsive 375 / 768 / 1280 ----------
    lines = []; ok2 = True
    for w, h in ((375, 667), (768, 1024), (1280, 800)):
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.goto(W + "/", wait_until="networkidle")
        m = pg.evaluate("""()=>({sw:document.documentElement.scrollWidth, iw:window.innerWidth,
          toggler: !!document.querySelector('.navbar-toggler') && getComputedStyle(document.querySelector('.navbar-toggler')).display!=='none',
          navLinksVisible: [...document.querySelectorAll('nav a')].filter(a=>a.offsetParent!==null && a.getBoundingClientRect().width>0).length,
          cardLefts:[...document.querySelectorAll('.card')].filter(c=>c.querySelector('img')&&/Book now/i.test(c.innerText)).map(c=>Math.round(c.getBoundingClientRect().left)),
          cardTops:[...document.querySelectorAll('.card')].filter(c=>c.querySelector('img')&&/Book now/i.test(c.innerText)).map(c=>Math.round(c.getBoundingClientRect().top)),
          formFieldW:[...document.querySelectorAll('#name,#email,#phone,#subject,#description')].map(e=>Math.round(e.getBoundingClientRect().width))})""")
        stacked = len(set(m["cardLefts"])) == 1 and len(m["cardLefts"]) > 1
        hscroll = m["sw"] > m["iw"]
        lines.append(f"{w}x{h}: scrollWidth={m['sw']} innerWidth={m['iw']} horizontalScroll={hscroll} hamburger_visible={m['toggler']} visible_nav_links={m['navLinksVisible']} cards_stacked_one_per_row={stacked} card_lefts={m['cardLefts']} form_field_widths={m['formFieldW']}")
        pg.screenshot(path=str(EV / f"TC-02_home_{w}.png"), full_page=True)
        if w == 375:
            ok2 = ok2 and (not hscroll) and m["toggler"] and stacked and all(x > 250 for x in m["formFieldW"])
            pg2 = b.new_page(viewport={"width": w, "height": h}); pg2.goto(W + "/reservation/1?checkin=2027-10-05&checkout=2027-10-07", wait_until="networkidle")
            sw = pg2.evaluate("document.documentElement.scrollWidth"); lines.append(f"375 reservation page: scrollWidth={sw} (horizontal scroll={sw > 375})"); ok2 = ok2 and sw <= 375
            pg2.screenshot(path=str(EV / "TC-02_reservation_375.png"), full_page=True); pg2.close()
        if w == 768:
            ok2 = ok2 and not hscroll
        pg.close()
    log("TC-02_responsive.txt", lines + [f"RESULT: {'PASS' if ok2 else 'CHECK'}"]); out["TC-02"] = (ok2, lines)

    # ---------- TC-03 loading / error state of reservation page ----------
    lines = []; ok3 = True
    for scenario in ("slow report API (4 s delay)", "report API fails (500)", "no dates in URL (View Details without dates)"):
        pg = b.new_page(viewport={"width": 1366, "height": 800})
        if scenario.startswith("slow"):
            def slow(route): time.sleep(4); route.continue_()
            pg.route("**/ui-api/report/room/1", slow)
            pg.goto(W + "/reservation/1?checkin=2027-10-05&checkout=2027-10-07", wait_until="commit")
            pg.wait_for_timeout(1500)
            spin = pg.locator(".spinner-border").count(); body1 = pg.inner_text("body")[:0]
            pg.screenshot(path=str(EV / "TC-03_slow_during.png"))
            pg.wait_for_timeout(8000); pg.wait_for_load_state("networkidle")
            txt = pg.inner_text("body"); has_cal = "Price Summary" in txt
            lines.append(f"[{scenario}] spinner while loading: {spin>0}; after load price summary present: {has_cal}")
            pg.screenshot(path=str(EV / "TC-03_slow_after.png"))
            ok3 = ok3 and has_cal
        elif "fails" in scenario:
            pg.route("**/ui-api/report/room/1", lambda route: route.fulfill(status=500, body="{}"))
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
            pg.goto(W + "/reservation/1?checkin=2027-10-05&checkout=2027-10-07", wait_until="networkidle"); pg.wait_for_timeout(1500)
            txt = pg.inner_text("body"); blank = "Price Summary" not in txt; crashed = "This page couldn" in txt
            lines.append(f"[{scenario}] page crashed: {crashed}; booking card missing/blank: {blank}; pageerrors: {errs}")
            pg.screenshot(path=str(EV / "TC-03_report_api_500.png"))
            ok3 = ok3 and (not crashed) and (not blank)
        else:
            cdp = pg.context.new_cdp_session(pg)
            cdp.send("Network.enable"); cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 400, "downloadThroughput": 50 * 1024, "uploadThroughput": 25 * 1024})
            pg.goto(W + "/reservation/1", wait_until="commit")
            pg.wait_for_timeout(3000); early_spin = pg.locator(".spinner-border").count()
            pg.screenshot(path=str(EV / "TC-03_reservation_no_dates_slow3g_early.png"))
            pg.wait_for_timeout(30000)
            spin = pg.locator(".spinner-border").count(); txt = pg.inner_text("body")
            lines.append(f"[literal step: open /reservation/1 (no dates) on throttled Slow-3G-like link] spinner at 3 s: {early_spin>0}; spinner still showing after 33 s: {spin>0}; 'Reserve Now' present: {'Reserve Now' in txt}; 'Price Summary' present: {'Price Summary' in txt}")
            pg.screenshot(path=str(EV / "TC-03_reservation_no_dates_slow3g_after_33s.png"))
            out["TC-03_nodates"] = (spin > 0 and "Reserve Now" not in txt)
            ok3 = ok3 and not (spin > 0 and "Reserve Now" not in txt)
        pg.close()
    log("TC-03_loading_states.txt", lines + [f"RESULT: {'PASS' if ok3 else 'FAIL'}"]); out["TC-03"] = (ok3, lines)

    # ---------- TC-05 / TC-09 contact form ----------
    pg = b.new_page(viewport={"width": 1366, "height": 900})
    posts = []
    pg.on("response", lambda r: posts.append((r.status, r.request.post_data, r.text()[:300])) if r.url.endswith("/ui-api/message") and r.request.method == "POST" else None)
    pg.goto(W + "/", wait_until="networkidle")
    sub = pg.get_by_role("button", name="Submit")
    # TC-09 empty
    sub.click(); pg.wait_for_timeout(1500)
    alert_empty = pg.locator(".alert").all_inner_texts()
    pg.screenshot(path=str(EV / "TC-09_contact_empty.png"))
    # TC-09 10-char message with otherwise valid fields
    pg.fill("#name", "Testy QA"); pg.fill("#email", "testy.qa@example.com"); pg.fill("#phone", "01234567890"); pg.fill("#subject", "TC-09 Testy subject"); pg.fill("#description", "too short.")
    sub.click(); pg.wait_for_timeout(1500)
    alert_short = pg.locator(".alert").all_inner_texts()
    pg.screenshot(path=str(EV / "TC-09_contact_short_message.png"))
    track("names", "Testy QA")
    lines = [f"empty submit -> POSTs {[(s, d) for s, d, _ in posts]}", f"empty submit alert text: {alert_empty}", f"10-char message alert text: {alert_short}", f"all POSTs: {[(s, b_) for s, _, b_ in posts]}"]
    log("TC-09_contact_errors.txt", lines); out["TC-09"] = (alert_empty, alert_short, posts[:2])
    # TC-05 valid
    pg.fill("#description", "This is a test message from Testy QA, please ignore it.")
    pg.fill("#subject", "TC-05 Testy subject")
    sub.click(); pg.wait_for_timeout(2000)
    after = pg.inner_text("body"); i = after.find("Thanks for getting in touch"); form_still = pg.locator("#name").count()
    pg.screenshot(path=str(EV / "TC-05_contact_success.png"))
    lines = [f"final POST: {posts[-1][0]} body={posts[-1][2]}", f"success text: {after[i:i+200].replace(chr(10),' | ') if i>=0 else 'NOT FOUND'}", f"contact form fields still present: {form_still>0}"]
    log("TC-05_contact_success.txt", lines); out["TC-05"] = (i >= 0, form_still == 0, after[i:i + 200] if i >= 0 else "", posts[-1])
    pg.close()

    # ---------- TC-10 admin login failure feedback ----------
    pg = b.new_page(viewport={"width": 1366, "height": 800})
    resp = []
    pg.on("response", lambda r: resp.append((r.status, r.url.replace(W, ""))) if "/ui-api/auth/login" in r.url else None)
    pg.goto(W + "/admin", wait_until="networkidle")
    pg.fill("#username", "admin"); pg.fill("#password", "wrongpass1"); pg.click("button:has-text('Login')"); pg.wait_for_timeout(1500)
    txt = pg.inner_text("body"); alerts = pg.locator(".alert").all_inner_texts()
    still_form = pg.locator("#username").count() > 0
    usable = pg.locator("#password").is_enabled() and pg.locator("#username").is_enabled()
    pg.screenshot(path=str(EV / "TC-10_admin_login_failed.png"))
    lines = [f"login POST: {resp}", f"url after: {pg.url}", f"alert texts: {alerts}", f"visible page text (first 200): {txt[:200].replace(chr(10),' | ')}", f"fields still usable: {usable}; form still shown: {still_form}"]
    log("TC-10_admin_login_failure.txt", lines); out["TC-10"] = (alerts, resp, usable, txt[:300])
    pg.close(); b.close()

print(json.dumps({k: (v if k != "TC-03_nodates" else v) for k, v in out.items()}, default=str, indent=1)[:6000])
