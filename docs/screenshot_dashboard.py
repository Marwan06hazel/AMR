"""Dashboard screenshots for the report and slides. Start the app first:
    streamlit run app/app.py --server.port 8765 --server.headless true
then:  python docs/screenshot_dashboard.py"""
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "figures"
URL = "http://localhost:8765/?example=1"


def wait_done(page):
    page.wait_for_selector("[data-testid='stSidebar']", timeout=120000)
    page.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=180000)
    page.wait_for_timeout(1500)


with sync_playwright() as p:
    try:
        browser = p.chromium.launch()
    except Exception:
        browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 1150}, device_scale_factor=1.5)
    page.goto(URL)
    wait_done(page)
    page.screenshot(path=str(OUT / "dashboard_patient.png"))
    page.get_by_role("tab", name="Resistance statistics").click()
    page.wait_for_timeout(2500)
    page.screenshot(path=str(OUT / "dashboard_stats.png"))
    page.get_by_role("tab", name="About the model").click()
    page.wait_for_timeout(2500)
    page.screenshot(path=str(OUT / "dashboard_model.png"))
    browser.close()
print("screenshots saved in", OUT)
