import asyncio, os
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
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => RC.bot({steps: 300})"); await pg.wait_for_timeout(500)
        await pg.click(".sb-chip"); await pg.wait_for_timeout(300)
        info = await pg.evaluate("""() => { const c=document.getElementById('stationCard'); const r=c.getBoundingClientRect(); return {sel:RC.G.S.selectedStation, cls:c.className, style:c.getAttribute('style'), rect:{t:r.top,b:r.bottom,l:r.left,r:r.right}, disp:getComputedStyle(c).display, intro:document.getElementById('stageIntro').className}; }""")
        print(info, errs[:3])
        await b.close()
asyncio.run(main())
