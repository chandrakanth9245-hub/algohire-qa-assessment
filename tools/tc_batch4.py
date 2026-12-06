"""TC-33 (keyboard-only booking + axe-core) and TC-34 (booking API timing + Playwright LCP/CLS).
Lighthouse runs are done separately with tools/run_lighthouse.sh (see evidence/tc/lighthouse/)."""
import json, time, pathlib, requests, os
from playwright.sync_api import sync_playwright
from tc_common import *
AXE = pathlib.Path(os.getenv("AXE_JS", "/workspace/algohire-work/a11y/node_modules/axe-core/axe.min.js")).read_text()
a, b = far_dates(2); URL = f"{W}/reservation/1?checkin={a}&checkout={b}"
FOCUS_JS = """() => { const e=document.activeElement; if(!e||e===document.body) return null; const cs=getComputedStyle(e);
 const vis=(cs.outlineStyle!=='none'&&parseFloat(cs.outlineWidth)>0)||(cs.boxShadow&&cs.boxShadow!=='none');
 let name=(e.getAttribute('aria-label')||e.innerText||e.value||'').trim().slice(0,40);
 const lab=e.labels&&e.labels.length?e.labels[0].innerText.trim():null;
 return {tag:e.tagName.toLowerCase(), id:e.id, name:e.getAttribute('name'), type:e.getAttribute('type'), text:name, label:lab, placeholder:e.getAttribute('placeholder'), visible_focus:!!vis, outline:cs.outlineStyle+' '+cs.outlineWidth, shadow:(cs.boxShadow||'').slice(0,40), in_calendar:!!e.closest('.rbc-calendar'), href:e.getAttribute('href')} }"""
L33 = []; res = {}
def foc():
    pg.wait_for_timeout(300); return pg.evaluate(FOCUS_JS)  # wait for bootstrap focus transition before reading styles
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
    posts = []
    def onresp(r):
        if r.url.endswith("/ui-api/booking") and r.request.method == "POST":
            t = r.request.timing; body = ""
            try: body = r.text()
            except Exception: pass
            posts.append({"status": r.status, "ms": round(t["responseEnd"]) if t["responseEnd"] > 0 else None, "body": body[:200]})
            if r.status == 201:
                try: track("bookings", json.loads(body)["bookingid"])
                except Exception: pass
    pg.on("response", onresp)
    pg.goto(URL, wait_until="networkidle"); pg.mouse.click(5, 5)  # neutral focus start
    pg.evaluate("document.activeElement && document.activeElement.blur()")
    L33.append(f"URL (keyboard-only; mouse never used after page load): {URL}")
    L33.append("--- Phase 1: Tab order before pressing Reserve Now ---")
    reached_reserve = False; seq = []
    for i in range(1, 121):
        pg.keyboard.press("Tab"); f = foc(); seq.append(f)
        L33.append(f"Tab {i:02d}: {f}")
        if f and f["tag"] == "button" and "Reserve Now" in f["text"]: reached_reserve = True; break
    cal_focus = any(f and f["in_calendar"] for f in seq)
    L33.append(f"Reserve Now button reached by Tab: {reached_reserve}; any calendar element reached by Tab: {cal_focus}")
    if reached_reserve:
        pg.keyboard.press("Enter"); pg.wait_for_timeout(600)
        L33.append("--- Phase 2: form after Enter on Reserve Now ---")
        first_in = pg.evaluate("!!document.querySelector('input[name=firstname]')"); L33.append(f"form visible: {first_in}")
        vals = ["Testy", "QA-Keyboard", "testy.qa.kb@example.com", "07700900123"]
        f0 = foc(); L33.append(f"focus right after Enter on Reserve Now: {f0}"); res["focus_moved_to_form"] = bool(f0 and f0["name"] == "firstname")
        back = 0
        while back < 8:
            f = foc()
            if f and f["name"] == "firstname": break
            pg.keyboard.press("Shift+Tab"); back += 1; L33.append(f"Shift+Tab {back} -> {foc()}")
        res["shift_tabs_needed"] = back
        fields_ok = []
        for k, v in enumerate(vals):
            f = foc(); L33.append(f"field {k+1}: focused {f}")
            fields_ok.append(bool(f and f["tag"] == "input"))
            if f and f["tag"] == "input": pg.keyboard.type(v)
            pg.keyboard.press("Tab")
        track("names", "Testy QA-Keyboard")
        f = foc(); L33.append(f"after last field Tab -> {f}")
        pg.screenshot(path=str(EV / "TC-33_keyboard_form_filled.png"))
        if f and f["tag"] == "button": pg.keyboard.press("Enter"); pg.wait_for_timeout(2500)
        res["browser_post_ms"] = pg.evaluate("performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/ui-api/booking')&&e.initiatorType==='fetch').map(e=>Math.round(e.duration))"); L33.append(f"browser-measured duration of POST /ui-api/booking (Resource Timing, ms): {res['browser_post_ms']}")
        txt = pg.inner_text("body"); confirmed = "Booking Confirmed" in txt
        L33.append(f"inputs reachable+typable by keyboard: {fields_ok}; submit via Enter -> booking POSTs: {posts}; 'Booking Confirmed' shown: {confirmed}")
        pg.screenshot(path=str(EV / "TC-33_keyboard_confirmation.png"))
        res.update(kb_reserve=True, fields_ok=all(fields_ok), confirmed=confirmed)
    else: res.update(kb_reserve=False)
    res["cal_focus"] = cal_focus
    n_cal = sum(1 for f in seq if f and f["in_calendar"]); L33.append(f"calendar tab stops before the Reserve Now button: {n_cal} (tab stops in total: {len(seq)})"); res["tab_stops"] = len(seq); res["cal_stops"] = n_cal
    vis_all = [f for f in seq if f]; novis = [f for f in vis_all if not f["visible_focus"]]
    L33.append(f"elements focused before form: {len(vis_all)}; without a detectable focus indicator (outline/box-shadow): {len(novis)}")
    for f in novis: L33.append(f"   no visible focus style: {f}")
    res["novis"] = len(novis)
    # Date picker via keyboard: does Enter/Space on a calendar day button change the selected dates?
    pg.goto(URL, wait_until="networkidle"); before = pg.inner_text("body")
    days = pg.locator(".rbc-calendar .rbc-date-cell button"); n = days.count()
    days.nth(min(14, n - 1)).focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(500); mid = pg.inner_text("body")
    days.nth(min(16, n - 1)).focus(); pg.keyboard.press("Space"); pg.wait_for_timeout(500); after = pg.inner_text("body")
    L33.append(f"--- Date picker by keyboard: {n} day buttons; Enter on one + Space on another; page text/selection changed: {before != mid or mid != after} ; url now: {pg.url.replace(W, '')}")
    pg.screenshot(path=str(EV / "TC-33_calendar_keyboard_enter_space.png")); res["cal_kb_changed"] = (before != mid or mid != after)
    # axe-core on rendered pages
    L33.append("--- Phase 3: axe-core (WCAG 2 A/AA + best-practice tags) ---")
    axe_all = {}
    for label, u in [("home", W + "/"), ("reservation", URL)]:
        pg.goto(u, wait_until="networkidle"); pg.add_script_tag(content=AXE)
        r = pg.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}}).then(r=>({v:r.violations.map(v=>({id:v.id,impact:v.impact,help:v.help,count:v.nodes.length,sample:v.nodes.slice(0,2).map(n=>n.target.join(' '))})),passes:r.passes.length}))")
        axe_all[label] = r; L33.append(f"[{label}] {u}: {len(r['v'])} violated rules, {r['passes']} passed rules")
        for v in r["v"]: L33.append(f"   - {v['id']} ({v['impact']}): {v['help']} | nodes={v['count']} e.g. {v['sample']}")
    res["axe"] = {k: [v["id"] for v in x["v"]] for k, x in axe_all.items()}
    # label check on home contact form
    pg.goto(W + "/", wait_until="networkidle")
    unl = pg.evaluate("[...document.querySelectorAll('input,textarea,select')].filter(e=>!(e.labels&&e.labels.length)&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')).map(e=>e.id||e.name||e.tagName)")
    L33.append(f"home page inputs with no <label>/aria-label (placeholder only): {unl}")
    pg.goto(URL, wait_until="networkidle"); pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(400)
    unl2 = pg.evaluate("[...document.querySelectorAll('input,textarea,select')].filter(e=>!(e.labels&&e.labels.length)&&!e.getAttribute('aria-label')).map(e=>e.name||e.id)")
    L33.append(f"reservation form inputs with no <label>/aria-label (placeholder only): {unl2}")
    pg.screenshot(path=str(EV / "TC-33_reservation_form_no_labels.png"))
    # TC-34 extras: Playwright LCP/CLS (no throttling) on both pages, desktop + mobile viewport
    L34 = []
    for vp, nm in [({"width": 1280, "height": 800}, "desktop"), ({"width": 375, "height": 812}, "mobile")]:
        c2 = br.new_context(viewport=vp); p2 = c2.new_page()
        for label, u in [("home", W + "/"), ("reservation", URL)]:
            p2.add_init_script("window.__m={lcp:0,cls:0};new PerformanceObserver(l=>{for(const e of l.getEntries())window.__m.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__m.cls+=e.value}).observe({type:'layout-shift',buffered:true});")
            p2.goto(u, wait_until="networkidle"); p2.wait_for_timeout(1500)
            m = p2.evaluate("window.__m"); L34.append(f"[Playwright, unthrottled, {nm} {vp['width']}px] {label}: LCP={m['lcp']:.0f} ms, CLS={m['cls']:.4f}")
        c2.close()
    br.close()
log("TC-33_keyboard_and_axe.txt", L33)
# booking API timings (3 direct POSTs, own fake data far future, tracked for cleanup) + browser POST above
tms = []
for i in range(3):
    s, e = far_dates(2); t0 = time.time()
    r = requests.post(W + "/ui-api/booking", json={"roomid": 1, "firstname": "Testy", "lastname": f"QA-Perf{i}", "depositpaid": False, "email": "testy.qa.perf@example.com", "phone": "07700900124", "bookingdates": {"checkin": s, "checkout": e}}, timeout=30)
    ms = (time.time() - t0) * 1000; tms.append((r.status_code, round(ms)))
    if r.status_code == 201: track("bookings", r.json()["bookingid"])
    track("names", f"Testy QA-Perf{i}")
L34.append(f"Booking POST /ui-api/booking duration measured in the browser (Resource Timing API, TC-33 keyboard booking, ms): {res.get('browser_post_ms')}")
L34.append(f"Booking POST timings from the box via requests (status, ms incl. TLS): {tms}")
log("TC-34_playwright_lcp_cls_booking_timing.txt", L34)
print("\n".join(L34)); print(json.dumps(res, indent=1)); 
cleanup("after TC-33/34")
