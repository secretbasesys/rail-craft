import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read(); URL="file:///workspace/work/rail-craft/index.html"; OUT="/workspace/work/rail-craft/shots"
async def run(w,h,tag,stage,steps):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(200)
        r = await pg.evaluate(f"() => RC.bot({{steps: {steps}}})")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=f"{OUT}/busy_{tag}.png")
        print(tag, json.dumps({k:r[k] for k in ["status","delivered","lost","money","trains"]}), errs[:3])
        await b.close()
async def main():
    await run(390,844,"m390_s6",5,700)
    await run(1280,800,"d1280_s6",5,700)
    await run(360,640,"m360_s8",7,900)
asyncio.run(main())
