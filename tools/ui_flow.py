from playwright.sync_api import sync_playwright
import json, datetime
EV="/workspace/algohire-qa-kit/evidence/web/"
def ist(): return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")
out=[f"# Headless Chromium (Playwright) run on Linux box, viewport 1366x900, {ist()}"]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1366,"height":900})
    pg.on("request", lambda r: out.append(f">> {r.method} {r.url}\n   body: {r.post_data}") if "/ui-api/booking" in r.url else None)
    pg.on("response", lambda r: out.append(f"<< {r.status} {r.url}\n   body: {r.text()[:400]}") if "/ui-api/booking" in r.url else None)
    pg.goto("https://automationintesting.online/reservation/1?checkin=2027-10-05&checkout=2027-10-07", wait_until="networkidle")
    pg.get_by_role("button", name="Reserve Now").click()
    pg.wait_for_timeout(800)
    ins=pg.query_selector_all("input")
    out.append("form inputs: "+str([(i.get_attribute('name'),i.get_attribute('placeholder'),i.get_attribute('aria-label')) for i in ins]))
    pg.screenshot(path=EV+"WEB-UI-01_booking_form.png", full_page=False)
    pg.fill("input[name=firstname]","Te"); pg.fill("input[name=lastname]","Qa"); pg.fill("input[name=email]","testy.qa@example.com"); pg.fill("input[name=phone]","01234567890")
    pg.get_by_role("button", name="Reserve Now").click(); pg.wait_for_timeout(1500)
    alert=pg.query_selector(".alert")
    out.append("UI error text shown: "+(alert.inner_text() if alert else "NONE"))
    pg.screenshot(path=EV+"WEB-UI-02_short_names_errors.png", full_page=False)
    b.close()
open(EV+"WEB-UI-02_short_names_ui_run.txt","w").write("\n".join(out)+"\n"); print("\n".join(out))
