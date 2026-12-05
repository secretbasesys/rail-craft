import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"; OUT="/workspace/work/rail-craft/shots"
async def shot(pg, name): await pg.screenshot(path=f"{OUT}/{name}.png")
async def run(w,h,tag,mobile,stage):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
        pg = await ctx.new_page()
        errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERROR: "+str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await shot(pg, f"{tag}_title")
        await pg.click("#btnStart"); await pg.wait_for_timeout(400)
        await shot(pg, f"{tag}_map")
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(900)
        await shot(pg, f"{tag}_game")
        info = await pg.evaluate("() => { const v=RC.R.view(); return {v, st: RC.G.S.stations.map(s=>({n:s.name,t:s.type,x:v.ox+(s.x+.5)*v.z,y:v.oy+(s.y+.5)*v.z})), money: RC.G.S.money}; }")
        print(tag, json.dumps(info, ensure_ascii=False))
        print(tag, "ERRS", errs[:6])
        await b.close()
async def main():
    await run(360,640,"m360",True,0)
    await run(390,844,"m390",True,4)
    await run(1280,800,"d1280",False,5)
asyncio.run(main())
