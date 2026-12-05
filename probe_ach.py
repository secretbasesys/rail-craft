import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        await pg.click("#btnMapAch"); await pg.wait_for_timeout(400)
        print("ach rows", await pg.evaluate("() => document.querySelectorAll('#achBody .ach').length"), await pg.text_content("#achSub"))
        await pg.screenshot(path="shots/v14_ach_390.png")
        await pg.click("#btnAchClose"); await pg.wait_for_timeout(200)
        # win stage 0 via bot and check achievements
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => RC.bot({steps: 4000})")
        await pg.wait_for_timeout(1500)
        print("result", r["status"], r["stars"], r["delivered"])
        save = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1'))")
        print("total", json.dumps(save.get("total"), ensure_ascii=False), "ach", save.get("ach"))
        await pg.screenshot(path="shots/v14_result_390.png")
        print("errs", errs[:4])
        await b.close()
asyncio.run(main())
