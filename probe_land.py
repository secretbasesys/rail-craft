import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(844,390,"land"), (740,360,"land2"), (320,568,"tiny")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = await ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
            await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(900)
            lay = await pg.evaluate("""() => { const R=(id)=>{const e=document.getElementById(id); if(!e||e.classList.contains('hidden')) return null; const r=e.getBoundingClientRect(); return {t:Math.round(r.top),b:Math.round(r.bottom)};};
              return {hud:R('hud'), goal:R('goalBar'), board:R('stationBoard'), strip:R('trainStrip'), bar:R('bottomBar'), v:RC.R.view(), sw:document.documentElement.scrollWidth, iw:innerWidth, wide:document.body.classList.contains('wide')}; }""")
            print(tag, json.dumps(lay, ensure_ascii=False), errs[:2])
            await pg.screenshot(path=f"shots/v13_{tag}.png")
            await ctx.close()
        await b.close()
asyncio.run(main())
