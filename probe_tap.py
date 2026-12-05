import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(3000)
        await pg.evaluate("() => RC.bot({steps: 400})"); await pg.wait_for_timeout(300)
        tr = await pg.evaluate("() => { const v=RC.R.view(), t=RC.G.S.trains[0]; return t?{x:v.ox+t.x*v.z, y:v.oy+t.y*v.z, id:t.id}:null; }")
        await pg.mouse.click(tr["x"], tr["y"]); await pg.wait_for_timeout(400)
        st = await pg.evaluate("() => { const t=RC.G.S.trains[0]; return {hold:t.hold, info:t.showInfo, sel:RC.G.S.selectedTrain}; }")
        print("TRAIN TAP", st, errs[:3])
        await pg.screenshot(path="shots/v12b_traininfo_390.png")
        # 역 탭 → 선택 카드
        s0 = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[0]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        await pg.mouse.click(s0["x"], s0["y"]); await pg.wait_for_timeout(400)
        print("STATION TAP", await pg.evaluate("() => ({sel:RC.G.S.selectedStation, card:!document.getElementById('stationCard').classList.contains('hidden')})"))
        await pg.screenshot(path="shots/v12b_station_390.png")
        await b.close()
asyncio.run(main())
