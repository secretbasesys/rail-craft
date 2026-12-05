import asyncio, sys, os, json
import os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

URL = "file:///workspace/work/rail-craft/index.html"
OUT = "/workspace/work/rail-craft/shots"

async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await br.new_page(viewport={"width": 360, "height": 640}, device_scale_factor=2)
        errors = []
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("PAGEERROR: " + str(e)))
        await pg.goto(URL)
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=f"{OUT}/s0_title_360.png")
        await pg.click("#btnStart")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/s1_map_360.png")
        await pg.click('.stage-card[data-stage="0"]')
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=f"{OUT}/s2_game_360.png")
        info = await pg.evaluate("""() => {
          const v = RC.R.view();
          const s = RC.G.S.stations.map(x => ({name:x.name, x:v.ox+(x.x+.5)*v.z, y:v.oy+(x.y+.5)*v.z, type:x.type}));
          return {v, s, money: RC.G.S.money, err: window.__err||null};
        }""")
        print("INFO", json.dumps(info, ensure_ascii=False))
        # drag farm -> town
        a, b = info["s"][0], info["s"][1]
        await pg.mouse.move(a["x"], a["y"])
        await pg.mouse.down()
        steps = 14
        for i in range(1, steps + 1):
            await pg.mouse.move(a["x"] + (b["x"] - a["x"]) * i / steps, a["y"] + (b["y"] - a["y"]) * i / steps)
            await pg.wait_for_timeout(30)
        await pg.screenshot(path=f"{OUT}/s3_drag_360.png")
        await pg.mouse.up()
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=f"{OUT}/s4_built_360.png")
        st = await pg.evaluate("() => RC.G.summary()")
        print("AFTER BUILD", json.dumps(st, ensure_ascii=False))
        await pg.wait_for_timeout(6000)
        await pg.screenshot(path=f"{OUT}/s5_run_360.png")
        st2 = await pg.evaluate("() => RC.G.summary()")
        print("AFTER RUN", json.dumps(st2, ensure_ascii=False))
        print("ERRORS", errors[:20])
        await br.close()

asyncio.run(main())
