"""레일 크래프트 v1.9 — 화면별 증거 스크린샷(도감·업적·지역 선택·열차 카드·무한 규칙·소개 카드)"""
import asyncio, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT = open("/workspace/work/rail-craft/bot.js").read()
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for (w, h, tag) in [(320, 568, "320"), (390, 844, "390"), (1280, 800, "1280")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 900, has_touch=w < 900)
            pg = await ctx.new_page()
            await pg.goto(URL); await pg.wait_for_timeout(800)
            await pg.evaluate("() => {" + BOT + "; return 1;}")
            await pg.click("#btnCodexTitle"); await pg.wait_for_timeout(250)
            for tab in ["cargo", "stations", "terrain", "gimmick"]:
                await pg.click(f"#codexTabs button[data-tab={tab}]"); await pg.wait_for_timeout(150)
                await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_codex_{tab}_{tag}.png")
            await pg.click("#btnCodexClose"); await pg.wait_for_timeout(150)
            await pg.click("#btnAchTitle"); await pg.wait_for_timeout(250)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_ach_{tag}.png")
            await pg.click("#btnAchClose"); await pg.wait_for_timeout(150)
            await pg.click("#btnStart"); await pg.wait_for_timeout(250)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_map_{tag}.png")
            await pg.click("#btnMapEndless"); await pg.wait_for_timeout(250)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_endless_{tag}.png")
            await pg.click("#btnEndlessStart"); await pg.wait_for_timeout(400)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_endless_intro_{tag}.png")
            # 열차 카드
            await pg.evaluate("() => RC.UI.startStage(2, false)"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const tr = RC.G.S.trains[0]; RC.G.tapTile(RC.G.idx(tr.tx, tr.ty)); }")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_traincard_{tag}.png")
            # 지역 선택 카드 아래쪽(스크롤 끝)
            await pg.evaluate("() => { RC.UI.showMap(); }"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => { const g = document.getElementById('stageGrid'); g.scrollTop = g.scrollHeight; }")
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_map_bottom_{tag}.png")
            await ctx.close()
        await b.close()
asyncio.run(main())
