"""레일 크래프트 v1.8 — 밸런스 봇: 8지역 일반·특급 + 무한 배차"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        res = {"normal": [], "master": []}
        for master in (False, True):
            for i in range(8):
                await pg.evaluate(f"() => RC.UI.startStage({i}, {str(master).lower()})")
                await pg.wait_for_timeout(120)
                r = await pg.evaluate("() => RC.bot({steps: 8000})")
                d = {k:r[k] for k in ("status","stars","delivered","goal","lost","lostLimit","time","money","trains")}
                d["rush"] = r["rushDone"]
                res["master" if master else "normal"].append(d)
                print(("M" if master else "N"), i, json.dumps(d, ensure_ascii=False), flush=True)
        await pg.evaluate("() => RC.UI.startEndless()"); await pg.wait_for_timeout(120)
        r = await pg.evaluate("() => RC.bot({steps: 6500})")
        print("ENDLESS", json.dumps({k:r[k] for k in ("status","delivered","lost","lostLimit","time","rushDone")}, ensure_ascii=False), flush=True)
        print("ERR", errs[:3])
        json.dump(res, open("/workspace/work/rail-craft/balance_v18.json","w"), ensure_ascii=False, indent=1)
        await b.close()
asyncio.run(main())
