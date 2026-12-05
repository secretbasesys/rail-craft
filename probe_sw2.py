import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(5)"); await pg.wait_for_timeout(3000)
        await pg.evaluate("() => RC.bot({steps: 500})"); await pg.wait_for_timeout(300)
        # find a station tile junction
        found = await pg.evaluate("""() => { const S=RC.G.S; const st=S.stations.find(s=>RC.G.junctionDirs(S.tiles[s.tile]).length>=3); if(!st) return null; S.selectedStation=st.id; return {id:st.id,x:st.x,y:st.y}; }""")
        print("junction station", found)
        await pg.evaluate("() => { document.getElementById('stationCard').classList.add('hidden'); }")
        await pg.wait_for_timeout(300)
        print("btn", await pg.is_visible("#scSw"), await pg.text_content("#scSw"))
        if await pg.is_visible("#scSw"):
            await pg.click("#scSw"); await pg.wait_for_timeout(300)
            print("after", await pg.text_content("#scSw"), await pg.evaluate("() => { const S=RC.G.S, st=S.stations[S.selectedStation]; return S.tiles[st.tile].pref; }"))
        await pg.screenshot(path="shots/v13e_switch_390.png")
        print("errs", errs[:3])
        await b.close()
asyncio.run(main())
