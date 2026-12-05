import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def run(w,h,tag,stage,steps,remove=False):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
        pg = await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(300)
        await pg.evaluate(f"() => RC.bot({{steps:{steps}}})"); await pg.wait_for_timeout(3000)
        if remove:
            await pg.click("#btnRemove"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"shots/{tag}.png")
        print(tag, json.dumps({k:v for k,v in (await pg.evaluate("() => RC.G.summary()")).items() if k in ("delivered","lost","money","trains")}), errs[:2])
        await ctx.close(); await b.close()
async def main():
    await run(1280,800,"v12_1280_s6",5,900,True)
    await run(360,640,"v12_360_s8",7,900)
    await run(1280,800,"v12_1280_s2",1,900)
asyncio.run(main())
