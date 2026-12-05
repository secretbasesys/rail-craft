import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(844,390,"wide"),(740,360,"wide2")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, has_touch=True, is_mobile=False)
            pg = await ctx.new_page()
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
            await pg.evaluate("() => {"+BOT+"; return 1;}")
            await pg.evaluate("() => RC.UI.startStage(4)"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => RC.bot({steps: 700})"); await pg.wait_for_timeout(1200)
            await pg.evaluate("() => { RC.G.S.money=3000; RC.G.buyTrain(); const t=RC.G.S.trains[0]; RC.G.tapTile(RC.G.idx(t.tx,t.ty)); RC.G.upgradeExpress(t.id); }")
            await pg.evaluate("() => { const S=RC.G.S; S.rush=null; S.rushT=0; RC.G.update(0.05); }")
            await pg.wait_for_timeout(800)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v18_game_{tag}.png")
            m = await pg.evaluate("""() => { const R=(id)=>{const e=document.getElementById(id); if(!e||e.classList.contains('hidden'))return null; const r=e.getBoundingClientRect(); return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)];};
              return {card:R('trainCard'), bar:R('bottomBar'), buy:R('btnTrain'), vw:innerWidth, vh:innerHeight}; }""")
            print(tag, m)
            await ctx.close()
        await b.close()
asyncio.run(main())
