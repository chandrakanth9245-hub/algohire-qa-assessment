from playwright.sync_api import sync_playwright
import datetime
EV="/workspace/algohire-qa-kit/evidence/web/"
ist=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")
name="WEB-UI-04_reversed_dates_via_url"; url="https://automationintesting.online/reservation/2?checkin=2027-10-20&checkout=2027-10-18"
out=[f"# {name} - headless Chromium (Playwright) on Linux box, 1366x900, {ist}", f"URL: {url}"]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1366,"height":900})
    pg.on("console", lambda m: out.append(f"console.{m.type}: {m.text[:200]}") if m.type in ("error","warning") else None)
    pg.on("request", lambda r: out.append(f">> {r.method} {r.url}\n   body: {r.post_data}") if "/ui-api/booking" in r.url else None)
    pg.on("response", lambda r: out.append(f"<< {r.status} {r.url}\n   body: {r.text()[:400]}") if "/ui-api/booking" in r.url else None)
    pg.goto(url, wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.screenshot(path=EV+name+"_page.png")
    t=pg.inner_text("body"); i=t.find("Book This Room")
    out.append("Booking card text:\n"+t[i:i+400] if i>=0 else "Booking card text not found. Body start:\n"+t[:600])
    btn=pg.get_by_role("button", name="Reserve Now")
    out.append(f"Reserve Now buttons: {btn.count()}")
    if btn.count():
        btn.first.click(); pg.wait_for_timeout(600)
        pg.fill("input[name=firstname]","Testy"); pg.fill("input[name=lastname]","Qaexample"); pg.fill("input[name=email]","testy.qa@example.com"); pg.fill("input[name=phone]","01234567890")
        pg.get_by_role("button", name="Reserve Now").first.click(); pg.wait_for_timeout(2000)
        t=pg.inner_text("body"); i=t.find("Book This Room"); out.append("After submit:\n"+t[i:i+500])
        pg.screenshot(path=EV+name+"_after.png")
    b.close()
open(EV+name+".txt","w").write("\n".join(out)+"\n"); print("\n".join(out))
