from playwright.sync_api import sync_playwright
import datetime, requests, json
EV="/workspace/algohire-qa-kit/evidence/web/"
ist=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")
name="WEB-UI-05_already_booked_dates_crash"
out=[f"# {name} - headless Chromium (Playwright) on Linux box, 1366x900, {ist}"]
W="https://automationintesting.online"
setup={"roomid":3,"firstname":"Setupy","lastname":"Qaexample","depositpaid":False,"email":"setup.qa@example.com","phone":"01234567890","bookingdates":{"checkin":"2027-11-02","checkout":"2027-11-04"}}
r=requests.post(W+"/ui-api/booking",json=setup,timeout=30); out.append(f"SETUP via API: POST /ui-api/booking {json.dumps(setup)}\n -> {r.status_code} {r.text}")
url=W+"/reservation/3?checkin=2027-11-02&checkout=2027-11-04"; out.append("URL: "+url)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1366,"height":900})
    pg.on("console", lambda m: out.append(f"console.{m.type}: {m.text[:300]}") if m.type in ("error",) else None)
    pg.on("pageerror", lambda e: out.append(f"pageerror: {str(e)[:300]}"))
    pg.on("request", lambda r: out.append(f">> {r.method} {r.url}\n   body: {r.post_data}") if "/ui-api/booking" in r.url else None)
    pg.on("response", lambda r: out.append(f"<< {r.status} {r.url}\n   body: {r.text()[:300]}") if "/ui-api/booking" in r.url else None)
    pg.goto(url, wait_until="networkidle")
    pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(600)
    pg.fill("input[name=firstname]","Testy"); pg.fill("input[name=lastname]","Qaexample"); pg.fill("input[name=email]","testy.qa@example.com"); pg.fill("input[name=phone]","01234567890")
    pg.screenshot(path=EV+name+"_before_submit.png")
    pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(2500)
    out.append("Page text after submit: "+pg.inner_text("body")[:300].replace("\n"," | "))
    pg.screenshot(path=EV+name+"_after_submit.png")
    b.close()
open(EV+name+".txt","w").write("\n".join(out)+"\n"); print("\n".join(out))
