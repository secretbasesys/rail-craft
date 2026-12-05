import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(3000)
        await pg.evaluate("() => RC.bot({steps: 500})"); await pg.wait_for_timeout(400)
        pos = await pg.evaluate("() => { const v=RC.R.view(), t=RC.G.S.trains[0]; return {x:v.ox+(Math.floor(t.x)+.5)*v.z, y:v.oy+(Math.floor(t.y)+.5)*v.z, tx:t.tx, ty:t.ty}; }")
        await pg.mouse.click(pos["x"], pos["y"]); await pg.wait_for_timeout(350)
        st = await pg.evaluate("() => { const t=RC.G.S.trains[0]; return {hold:t.hold, info:t.showInfo}; }")
        print("TAP", st, pos)
        await pg.screenshot(path="shots/v12c_traininfo_390.png")
        await b.close()
asyncio.run(main())
