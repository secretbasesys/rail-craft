import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(390,844,"390"),(1280,800,"1280")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=w<600, has_touch=w<600)
            pg = await ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
            await pg.evaluate("() => {"+BOT+"; return 1;}")
            await pg.evaluate("() => RC.UI.startStage(3, true)"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const S=RC.G.S; S.delivered = S.def.goal; S.time = 70; S.lost = 0; RC.G.update(0.05); }")
            await pg.wait_for_timeout(1400)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v18_result_master_{tag}.png")
            print(tag, await pg.text_content("#resultKicker"), await pg.text_content("#resultNote"), errs[:2])
            # 업적 하단
            await pg.evaluate("() => RC.UI.showMap()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => { document.getElementById('btnMapAch').click(); }"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const b=document.getElementById('achBody'); b.scrollTop=b.scrollHeight; }"); await pg.wait_for_timeout(200)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v18_ach_bottom_{tag}.png")
            await ctx.close()
        await b.close()
asyncio.run(main())
