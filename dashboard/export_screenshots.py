"""
Export a PNG of each dashboard page and Dashboard.pdf.
Start the app first (streamlit run dashboard/app.py), then:  python dashboard/export_screenshots.py
Needs: pip install playwright && playwright install chromium (or set CHROME to a local Chrome path).
"""
import os
from pathlib import Path
import asyncio
from playwright.async_api import async_playwright
PAGES = ["Industry Overview", "Fund Performance", "Investor Analytics", "SIP & Market Trends"]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}), args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1.5)
        for i, name in enumerate(PAGES, 1):
            await pg.goto(f"http://localhost:8501/?page={name.replace(' ', '%20').replace('&','%26')}")
            await pg.wait_for_selector("text=" + name, timeout=30000)
            await pg.wait_for_timeout(6000)
            errs = await pg.locator("[data-testid='stException']").count()
            await pg.screenshot(path=str(Path(__file__).parent / f"page{i}_{name.lower().replace(' & ','_').replace(' ','_')}.png"), full_page=True)
            print(name, "errors:", errs)
        await b.close()
asyncio.run(main())

from PIL import Image
pngs = sorted(Path(__file__).parent.glob("page*.png"))
ims = [Image.open(f).convert("RGB") for f in pngs]
ims[0].save(Path(__file__).parent / "Dashboard.pdf", save_all=True, append_images=ims[1:], resolution=150)
print("Dashboard.pdf written")
