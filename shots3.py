import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read(); URL="file:///workspace/work/rail-craft/index.html"; OUT="/workspace/work/rail-craft/shots"
async def busy(stage, steps, tag, w=360,h=640):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=(w<600), has_touch=(w<600))
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate(f"() => RC.UI.startStage({stage})"); await pg.wait_for_timeout(200)
        await pg.evaluate(f"() => RC.bot({{steps:{steps}}})"); await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/{tag}.png")
        print(tag, json.dumps({k:v for k,v in (await pg.evaluate("() => RC.G.summary()")).items() if k in ("delivered","lost","money","trains","status")}), errs[:2])
        await ctx.close(); await b.close()
async def main():
    await busy(7, 900, "v3_s8_360")
    await busy(5, 900, "v3_s6_1280", 1280, 800)
    await busy(1, 900, "v3_s2_390", 390, 844)
asyncio.run(main())
