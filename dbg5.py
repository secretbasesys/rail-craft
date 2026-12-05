import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("https://secretbasesys.github.io/rail-craft/", wait_until="load"); await pg.wait_for_timeout(1200)
        print(repr(await pg.text_content("#verLabel")), await pg.evaluate("() => RC.VERSION"))
        await b.close()
asyncio.run(main())
