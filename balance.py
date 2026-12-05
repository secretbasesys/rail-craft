import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(800)
        await pg.evaluate("() => {" + BOT + "; return 1;}")
        for i in range(8):
            await pg.evaluate(f"() => RC.UI.startStage({i})")
            await pg.wait_for_timeout(150)
            r = await pg.evaluate("() => RC.bot({steps: 7000})")
            print(i, json.dumps({k:r[k] for k in ['status','stars','delivered','lost','goal','time','left','money','trains','capacity','stats']}, ensure_ascii=False), flush=True)
        print("ERR", errs[:5])
        await b.close()
asyncio.run(main())
