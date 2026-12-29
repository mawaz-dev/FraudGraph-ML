"""Capture a real browser walkthrough and check interactive research dashboard."""
from pathlib import Path
import os
from fraudgraph.data import generate
from fraudgraph.communities import community_report
from threading import Thread
from playwright.sync_api import sync_playwright
from fraudgraph.web import make_server

def main():
    out=Path("output/browser")
    out.mkdir(parents=True,exist_ok=True)
    with make_server(0) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("FG_CHROMIUM"))
                context=browser.new_context(viewport={"width":1280,"height":900},record_video_dir=str(out),record_video_size={"width":1280,"height":900})
                page=context.new_page()
                errors=[]
                page.on("pageerror",lambda error:errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}")
                page.wait_for_function("document.getElementById('total').textContent === '240'")
                assert page.locator(".case-row").count()==240
                assert page.locator("#graph circle").count()>=2
                page.screenshot(path=str(out/"dashboard.png"),full_page=True)
                page.locator("#flags").check()
                assert 0<page.locator(".case-row").count()<=240
                page.locator("#flags").uncheck()
                page.locator(".case-row").nth(1).click()
                assert page.locator(".case-row").nth(1).get_attribute("aria-pressed")=="true"
                page.locator("#search").fill("not-a-real-id")
                assert page.locator(".case-row").count()==0
                page.locator("#search").clear()
                assert page.locator(".case-row").count()==240
                page.wait_for_timeout(500)
                from playwright.sync_api import expect
                expected=community_report(generate(1200,80,42),generate(1200,80,42)[-1].minute,1440)
                expect(page.locator("#group-count")).to_have_text(str(len(expected["communities"])))
                expect(page.locator("#window-count")).to_have_text(str(expected["window_transaction_count"]))
                page.locator("#community-title").scroll_into_view_if_needed()
                page.screenshot(path=str(out/"communities.png"))
                page.locator("#cutoff").fill("0")
                page.locator("#community-apply").click()
                expect(page.locator("#community-status")).to_contain_text("0 groups")
                expect(page.locator("#community-rows")).to_contain_text("No multi-account groups")
                page.locator("#cutoff").fill(str(expected["cutoff_minute"]))
                page.locator("#community-apply").click()
                expect(page.locator("#group-count")).to_have_text(str(len(expected["communities"])))
                if expected["communities"]:
                    page.locator("#community-rows summary").first.click()
                    expect(page.locator("#community-rows details").first).to_have_attribute("open","")
                page.wait_for_timeout(650)
                mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
                mobile.goto(f"http://127.0.0.1:{server.server_port}")
                expect(mobile.locator("#group-count")).to_have_text(str(len(expected["communities"])))
                assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                mobile.locator("#community-title").scroll_into_view_if_needed()
                mobile.screenshot(path=str(out/"communities-mobile.png"))
                mobile.close()
                assert not errors,errors
                context.close()
                browser.close()
                assert list(out.glob("*.webm")),"Missing browser recording"
        finally:
            server.shutdown()
            thread.join()
    print("Browser interaction checks and capture complete")

if __name__=="__main__": main()
