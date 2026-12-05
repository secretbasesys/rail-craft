import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read(); URL="file:///workspace/work/rail-craft/index.html"; OUT="/workspace/work/rail-craft/shots"
async def fresh():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(360,640,"m360"),(1280,800,"d1280")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
            pg = await ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(900)
            await pg.click("#btnStart"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(900)
            await pg.screenshot(path=f"{OUT}/fresh_{tag}_start.png")
            info = await pg.evaluate("() => { const v=RC.R.view(); return RC.G.S.stations.map(s=>({x:v.ox+(s.x+.5)*v.z,y:v.oy+(s.y+.5)*v.z})); }")
            a,bt = info[0], info[1]
            await pg.mouse.move(a["x"],a["y"]); await pg.mouse.down()
            for i in range(1,18):
                await pg.mouse.move(a["x"]+(bt["x"]-a["x"])*i/17, a["y"]+(bt["y"]-a["y"])*i/17); await pg.wait_for_timeout(28)
            await pg.screenshot(path=f"{OUT}/fresh_{tag}_drag.png")
            await pg.mouse.up(); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"{OUT}/fresh_{tag}_built.png")
            print(tag, json.dumps(await pg.evaluate("() => RC.G.summary()"), ensure_ascii=False), errs[:2])
            await ctx.close()
        await b.close()
async def busy(stage, steps, tag):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":360,"height":640}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(200)
        await pg.evaluate(f"() => RC.bot({{steps:{steps}}})"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/{tag}.png")
        print(tag, json.dumps(await pg.evaluate("() => RC.G.summary()"), ensure_ascii=False), errs[:2])
        await ctx.close(); await b.close()
async def main():
    await fresh()
    await busy(7, 900, "busy2_m360_s8")
    await busy(1, 900, "busy2_m360_s2")
asyncio.run(main())
