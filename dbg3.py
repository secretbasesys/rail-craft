import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(7)"); await pg.wait_for_timeout(200)
        # build only, no long sim
        r = await pg.evaluate("() => RC.bot({steps: 40})")
        st = await pg.evaluate("""() => {
          const S=RC.G.S;
          return {
            money:S.money, status:S.status, lost:S.lost,
            stations:S.stations.map(s=>({n:s.name,t:s.type,x:s.x,y:s.y,dirs:S.tiles[s.tile].dirs,out:s.out.length,outD:s.out.map(c=>c.dest)})),
            trains:S.trains.map(t=>({st:t.state,tx:t.tx,ty:t.ty,cargo:t.cargo.length,target:t.target,path:(t.path||[]).length,hold:t.hold,wait:t.wait})),
            pairs: RC.G.stationPairsConnected()
          };
        }""")
        print(json.dumps(st, ensure_ascii=False, indent=1))
        print("ERR", errs[:3])
        await b.close()
asyncio.run(main())
