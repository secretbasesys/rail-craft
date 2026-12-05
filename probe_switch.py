import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(3000)
        await pg.evaluate("() => RC.bot({steps: 700})")
        js = await pg.evaluate("""() => {
          const S=RC.G.S; const js=[];
          S.tiles.forEach((t,i) => { let n=0; for(let k=0;k<8;k++) if(t.dirs&RC.ADJ[k][2]) n++; if(n>=3) js.push(i); });
          return {n:js.length, prefs: js.map(i=>{ const t=S.tiles[i]; let dirs=[]; for(let k=0;k<8;k++) if(t.dirs&RC.ADJ[k][2]) dirs.push(RC.ADJ[k][2]); t.pref=dirs[dirs.length-1]; return {x:t.x,y:t.y,pref:t.pref}; })};
        }""")
        print("junctions", js["n"], js["prefs"][:4])
        d0 = await pg.evaluate("() => RC.G.S.delivered")
        await pg.evaluate("() => RC.bot({steps: 900})")
        d1 = await pg.evaluate("() => RC.G.S.delivered")
        print("delivered", d0, "->", d1, "errs", errs[:3])
        await pg.screenshot(path="shots/v13_switch_390.png")
        await b.close()
asyncio.run(main())
