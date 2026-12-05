import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        for i in range(3):
            await pg.goto("file:///workspace/work/rail-craft/index.html", wait_until="load")
            t = await pg.evaluate("() => { const n=performance.getEntriesByType('navigation')[0]; return {dom:n.domContentLoadedEventEnd, load:n.loadEventEnd, firstPaint: (performance.getEntriesByType('paint')[0]||{}).startTime}; }")
            print(json.dumps(t))
        await b.close()
asyncio.run(main())
