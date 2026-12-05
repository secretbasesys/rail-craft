import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def run(w,h,tag,stage,steps,wait=3200):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
        pg = await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(300)
        await pg.evaluate(f"() => RC.bot({{steps:{steps}}})"); await pg.wait_for_timeout(wait)
        await pg.screenshot(path=f"shots/{tag}.png")
        print(tag, json.dumps({k:v for k,v in (await pg.evaluate("() => RC.G.summary()")).items() if k in ("delivered","lost","money","trains")}), errs[:2])
        await ctx.close(); await b.close()
async def fresh(w,h,tag,stage):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(3000)
        await pg.screenshot(path=f"shots/{tag}.png")
        print(tag, "fresh", errs[:2])
        await ctx.close(); await b.close()
async def main():
    await run(1280,800,"v11_after_1280_s6",5,900)
    await run(390,844,"v11_after_390_s6",5,900)
    await run(360,640,"v11_after_360_s8",7,900)
    await fresh(390,844,"v11_after_390_s5_fresh",4)
asyncio.run(main())
