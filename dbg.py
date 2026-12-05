import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        errs=[]
        pg.on("pageerror", lambda e: errs.append("PE:"+str(e)))
        pg.on("console", lambda m: errs.append(m.type+":"+m.text) if m.type in ("error","warning") else None)
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(1000)
        print("UI?", await pg.evaluate("() => typeof RC.UI"))
        try:
            print(await pg.evaluate("() => { RC.UI.startStage(0); return {def: !!RC.G.S.def, n: RC.G.S.stations.length, playing: document.getElementById('hud').className}; }"))
        except Exception as e:
            print("EVAL ERR", e)
        await pg.wait_for_timeout(500)
        print("state", await pg.evaluate("() => ({def: !!RC.G.S.def, st: RC.G.S.stations.length, status: RC.G.S.status})"))
        print("ERRS", errs[:8])
        await b.close()
asyncio.run(main())
