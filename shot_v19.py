"""레일 크래프트 v1.9 — 증거 스크린샷: 소개 카드 겹침 수정(전/후) · 실플레이 결과창(번 돈)"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT = open("/workspace/work/rail-craft/bot.js").read()
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for (w, h, tag) in [(390, 844, "390"), (1280, 800, "1280")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 600, has_touch=w < 600)
            pg = await ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(800)
            await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('rc_save_v1')||'{}'); s.tipSeen = true; localStorage.setItem('rc_save_v1', JSON.stringify(s)); }""")
            await pg.reload(); await pg.wait_for_timeout(700)
            # STAGE 5 안개 항구 — 소개 카드가 떠 있는 동안 목적지 말풍선이 카드 뒤로 들어가던 화면
            await pg.evaluate("() => RC.UI.startStage(4, false)")
            await pg.wait_for_timeout(220)
            await pg.evaluate("""() => {
              const S = RC.G.S; const tr = S.trains[0];
              tr.x = 6.5; tr.y = 0.6; tr.showInfo = 99; tr.state = 'hold';
              tr.cargo = [{kind:'fish', dest: S.stations[1].id, from: S.stations[2].id}];
              RC.R.draw(0.016);
            }""")
            await pg.wait_for_timeout(120)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_intro_fix_{tag}.png")
            await pg.wait_for_timeout(3000)
            await pg.evaluate("() => { RC.G.S.trains[0].showInfo = 3; }")
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_intro_after_{tag}.png")
            # 실플레이 결과창 — 봇이 실제로 배달하며 완주
            await pg.evaluate("() => {" + BOT + "; return 1;}")
            await pg.evaluate("() => RC.UI.startStage(3, true)")
            await pg.wait_for_timeout(120)
            sm = await pg.evaluate("() => { const r = RC.bot({steps: 8000}); return RC.G.summary(); }")
            await pg.wait_for_timeout(1600)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_result_real_{tag}.png")
            g = (await pg.text_content("#rGold")).strip()
            print(tag, "earned", sm["stats"]["earned"], "rGold", g, "delivered", sm["delivered"], "money", sm["money"], "spent", sm["stats"]["spent"], "start", await pg.evaluate("() => RC.G.S.startMoney"), errs[:2])
            await ctx.close()
        await b.close()
asyncio.run(main())
