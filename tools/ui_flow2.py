from playwright.sync_api import sync_playwright
import datetime
EV="/workspace/algohire-qa-kit/evidence/web/"
def ist(): return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")
def run(name, url, submit=True):
    out=[f"# {name} - headless Chromium (Playwright) on Linux box, 1366x900, {ist()}", f"URL: {url}"]
    with sync_playwright() as p:
        b=p.chromium.launch(); pg=b.new_page(viewport={"width":1366,"height":900})
        pg.on("request", lambda r: out.append(f">> {r.method} {r.url}\n   body: {r.post_data}") if "/ui-api/booking" in r.url else None)
        pg.on("response", lambda r: out.append(f"<< {r.status} {r.url}\n   body: {r.text()[:400]}") if "/ui-api/booking" in r.url else None)
        pg.goto(url, wait_until="networkidle")
        summ=pg.locator("text=Price Summary").locator("..").inner_text()
        out.append("Price summary shown:\n"+summ)
        pg.screenshot(path=EV+name+"_before.png")
        if submit:
            pg.get_by_role("button", name="Reserve Now").click(); pg.wait_for_timeout(600)
            pg.fill("input[name=firstname]","Testy"); pg.fill("input[name=lastname]","Qaexample"); pg.fill("input[name=email]","testy.qa@example.com"); pg.fill("input[name=phone]","01234567890")
            pg.get_by_role("button", name="Reserve Now").click(); pg.wait_for_timeout(2000)
            out.append("Card text after submit:\n"+pg.locator(".booking-card").first.inner_text()[:500])
            pg.screenshot(path=EV+name+"_after.png")
        b.close()
    open(EV+name+".txt","w").write("\n".join(out)+"\n"); print("\n".join(out)); print("-----")
run("WEB-UI-03_past_dates_via_url","https://automationintesting.online/reservation/2?checkin=2020-03-10&checkout=2020-03-12")
run("WEB-UI-04_reversed_dates_via_url","https://automationintesting.online/reservation/2?checkin=2027-10-20&checkout=2027-10-18")
