import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="https://secretbasesys.github.io/rail-craft/"; OUT="/workspace/work/rail-craft/shots"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        pg.on("pageerror", lambda e: errs.append("PE:"+str(e)))
        await pg.goto(URL, wait_until="load"); await pg.wait_for_timeout(1500)
        ok=[0]; total=[0]
        def ck(name, cond, d=""):
            total[0]+=1
            if cond: ok[0]+=1
            else: print("FAIL", name, d)
        ck("title", await pg.is_visible("#scrTitle"))
        ck("ver", (await pg.text_content("#verLabel")).strip()=="v1.2.0", await pg.text_content("#verLabel"))
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        ck("map", await pg.is_visible("#scrMap"))
        ck("13 games in hub? n/a", True)
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(800)
        v = await pg.evaluate("() => RC.R.view()")
        a = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[0]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        t = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[1]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        await pg.mouse.move(a["x"],a["y"]); await pg.mouse.down()
        for i in range(1,16):
            await pg.mouse.move(a["x"]+(t["x"]-a["x"])*i/15, a["y"]+(t["y"]-a["y"])*i/15); await pg.wait_for_timeout(25)
        await pg.mouse.up(); await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => RC.G.summary()")
        ck("built", st["stats"]["rails"]>=1, st["stats"])
        await pg.click("#btnSpeed")
        for _ in range(12):
            await pg.wait_for_timeout(1000)
            st = await pg.evaluate("() => RC.G.summary()")
            if st["delivered"]>=2: break
        ck("delivered", st["delivered"]>=2, st)
        ck("console clean", len(errs)==0, errs[:4])
        await pg.screenshot(path=f"{OUT}/live_390_play.png")
        print("OK", ok[0], "/", total[0], "ERRS", errs[:4], "ST", json.dumps(st, ensure_ascii=False))
        await b.close()
asyncio.run(main())
