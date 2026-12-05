import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read(); URL="file:///workspace/work/rail-craft/index.html"; OUT="/workspace/work/rail-craft/shots"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => RC.bot({steps: 500})"); await pg.wait_for_timeout(600)
        await pg.screenshot(path=f"{OUT}/v11_390_busy.png")
        # select a station via board chip
        await pg.click(".sb-chip"); await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/v11_390_station.png")
        # remove mode grid
        await pg.click("#btnRemove"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/v11_390_remove.png")
        print("errs", errs[:3], await pg.evaluate("() => RC.G.summary().delivered"))
        await ctx.close(); await b.close()
asyncio.run(main())
