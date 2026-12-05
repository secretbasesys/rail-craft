import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(390,844,"390"),(1280,800,"1280"),(320,568,"320"),(844,390,"wide")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=w<600 and h>w, has_touch=w<600)
            pg = await ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
            await pg.evaluate("() => {"+BOT+"; return 1;}")
            await pg.evaluate("() => RC.UI.startStage(3)"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => RC.bot({steps: 900})"); await pg.wait_for_timeout(2500)
            # 특송 강제
            await pg.evaluate("() => { const S=RC.G.S; S.rushT=0; RC.G.update(0.05); }"); await pg.wait_for_timeout(1200)
            st = await pg.evaluate("() => RC.G.summary()")
            print(tag, json.dumps({k:st[k] for k in ("delivered","lost","money","rush")}, ensure_ascii=False), errs[:2])
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v16_s4_{tag}.png")
            await ctx.close()
        await b.close()
asyncio.run(main())
