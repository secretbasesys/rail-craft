import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        errs=[]
        pg.on("pageerror", lambda e: errs.append("PE:"+str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(1000)
        await pg.evaluate(BOT)
        print("bot?", await pg.evaluate("() => typeof RC.bot"))
        await pg.evaluate("() => RC.UI.startStage(0)")
        await pg.wait_for_timeout(200)
        print("pre", await pg.evaluate("() => ({def: !!RC.G.S.def, st: RC.G.S.stations.length, money: RC.G.S.money})"))
        try:
            r = await pg.evaluate("() => RC.bot({steps: 200})")
            print("r", json.dumps(r, ensure_ascii=False))
        except Exception as e:
            print("ERR", e)
            print("post", await pg.evaluate("() => ({def: !!RC.G.S.def, st: RC.G.S.stations.length, status: RC.G.S.status, playing: RC.G.S.def && RC.G.S.def.name})"))
        print("ERRS", errs[:5])
        await b.close()
asyncio.run(main())
