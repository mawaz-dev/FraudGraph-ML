"""Capture a real browser walkthrough and check interactive research dashboard."""
from pathlib import Path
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
                browser=p.chromium.launch()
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
                assert not errors,errors
                context.close()
                browser.close()
                assert list(out.glob("*.webm")),"Missing browser recording"
        finally:
            server.shutdown()
            thread.join()
    print("Browser interaction checks and capture complete")

if __name__=="__main__": main()
