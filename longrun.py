import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"; OUT="/workspace/work/rail-craft/shots"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":360,"height":640}, device_scale_factor=2)
        errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERROR: "+str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        await pg.click('.stage-card[data-stage="0"]'); await pg.wait_for_timeout(800)
        info = await pg.evaluate("() => { const v=RC.R.view(); return RC.G.S.stations.map(s=>({x:v.ox+(s.x+.5)*v.z,y:v.oy+(s.y+.5)*v.z})); }")
        a,bt=info[0],info[1]
        await pg.mouse.move(a["x"],a["y"]); await pg.mouse.down()
        for i in range(1,15):
            await pg.mouse.move(a["x"]+(bt["x"]-a["x"])*i/14, a["y"]+(bt["y"]-a["y"])*i/14); await pg.wait_for_timeout(25)
        await pg.mouse.up(); await pg.wait_for_timeout(300)
        await pg.click("#btnSpeed")
        for i in range(20):
            await pg.wait_for_timeout(2000)
            st = await pg.evaluate("() => RC.G.summary()")
            if st["status"]!="play": break
        await pg.screenshot(path=f"{OUT}/l1_state360.png")
        st = await pg.evaluate("() => RC.G.summary()")
        print("STATE", json.dumps(st, ensure_ascii=False))
        print("result visible", await pg.is_visible("#scrResult"))
        if await pg.is_visible("#scrResult"):
            await pg.wait_for_timeout(400); await pg.screenshot(path=f"{OUT}/l2_result360.png")
        print("ERRS", errs[:10])
        await b.close()
asyncio.run(main())
