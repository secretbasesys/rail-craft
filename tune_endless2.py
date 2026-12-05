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
        for k in (1.0, 1.2, 1.4, 1.6):
            await pg.evaluate(f"() => {{ RC.ENDLESS.rate = 3.0*{k}; RC.UI.startEndless(); }}"); await pg.wait_for_timeout(100)
            await pg.evaluate("() => { RC.G.S.lostLimit = 12; }")
            r = await pg.evaluate("() => RC.bot({steps: 6500})")
            st = await pg.evaluate("() => ({caps: RC.G.S.stations.map(s=>s.cap), cap:RC.G.S.capacity, ex: RC.G.S.trains.filter(t=>t.express).length, trains:RC.G.S.trains.length, ecap: RC.G.S.trains.map(t=>RC.G.trainCap(t))})")
            print("k",k, json.dumps({k2:r[k2] for k2 in ("status","delivered","lost","time","stations","money")}, ensure_ascii=False), json.dumps(st, ensure_ascii=False), flush=True)
        await b.close()
asyncio.run(main())
