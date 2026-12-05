import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def run(w,h,tag):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => RC.bot({steps: 700})")
        fps = await pg.evaluate("""() => new Promise(res => { let n=0; const t0=performance.now();
          const f=()=>{ n++; if (performance.now()-t0 < 3000) requestAnimationFrame(f); else res(Math.round(n*1000/(performance.now()-t0))); };
          requestAnimationFrame(f); })""")
        # tap a train → info pill
        tr = await pg.evaluate("() => { const v=RC.R.view(), t=RC.G.S.trains[0]; if(!t) return null; return {x:v.ox+t.x*v.z, y:v.oy+t.y*v.z}; }")
        if tr:
            await pg.mouse.click(tr["x"], tr["y"]); await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"shots/v12_{tag}_traininfo.png")
        print(tag, "FPS", fps, "errs", errs[:2])
        await ctx.close(); await b.close()
async def main():
    await run(390,844,"390")
    await run(1280,800,"1280")
asyncio.run(main())
