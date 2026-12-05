import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(3500)
        print("direct", await pg.evaluate("() => { RC.G.tapTile(RC.G.S.stations[0].tile); return RC.G.S.selectedStation; }"))
        print("card", await pg.evaluate("() => !document.getElementById('stationCard').classList.contains('hidden')"))
        # now real click
        await pg.evaluate("() => { RC.G.S.selectedStation = -1; }")
        pos = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[0]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        await pg.mouse.click(pos["x"], pos["y"]); await pg.wait_for_timeout(300)
        print("click sel", await pg.evaluate("() => RC.G.S.selectedStation"))
        # check event path
        print("events", await pg.evaluate("""() => {
          const cv=document.getElementById('cv'); let log=[];
          cv.addEventListener('pointerdown', ()=>log.push('down'), {once:true});
          cv.addEventListener('pointerup', ()=>log.push('up'), {once:true});
          return new Promise(r => setTimeout(()=>r(log), 50));
        }"""))
        await pg.mouse.click(pos["x"], pos["y"]); await pg.wait_for_timeout(200)
        print("click2 sel", await pg.evaluate("() => RC.G.S.selectedStation"))
        await b.close()
asyncio.run(main())
