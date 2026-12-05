import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        for lim in (12, 16):
            for seed in (0,):
                await pg.evaluate("() => RC.UI.startEndless()"); await pg.wait_for_timeout(100)
                await pg.evaluate(f"() => {{ RC.G.S.lostLimit = {lim}; }}")
                r = await pg.evaluate("() => RC.bot({steps: 6500})")
                print("limit", lim, json.dumps({k:r[k] for k in ("status","delivered","lost","time","stations","money")}, ensure_ascii=False), flush=True)
        await b.close()
asyncio.run(main())
