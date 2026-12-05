import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(390,844,"390"),(1280,800,"1280")]:
            pg = await b.new_page(viewport={"width":w,"height":h}, device_scale_factor=2)
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(1200)
            await pg.screenshot(path=f"shots/final_title_{tag}.png")
            await pg.close()
        await b.close()
asyncio.run(main())
