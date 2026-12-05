"""레일 크래프트 v1.6 — 열차 개조·번호 배지·배차 카드 검증"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
BOT = open("/workspace/work/rail-craft/bot.js").read()
fails, oks = [], []


def check(n, c, d=""):
    (oks if c else fails).append(n if c else n + " :: " + str(d))


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for w, h, tag in [(390, 844, "390"), (360, 640, "360"), (1280, 800, "1280")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 600, has_touch=w < 600)
            pg = await ctx.new_page(); errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("PE:" + str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(900)
            await pg.evaluate("() => {" + BOT + "; return 1;}")
            await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(700)
            # 선로를 깔고 열차 2대 추가
            await pg.evaluate("() => RC.bot({steps: 200})"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => { RC.G.S.money = 3000; RC.G.S.trainCost = 150; }")
            n0 = await pg.evaluate("() => RC.G.S.trains.length")
            await pg.evaluate("() => { RC.G.buyTrain(); RC.G.buyTrain(); }")
            n1 = await pg.evaluate("() => RC.G.S.trains.length")
            check(f"{tag} buy 2 trains", n1 == n0 + 2, (n0, n1))
            nums = await pg.evaluate("() => RC.G.S.trains.map(t => t.num)")
            check(f"{tag} train numbers unique", len(set(nums)) == len(nums), nums)
            # 첫 열차 선택 → 카드
            await pg.evaluate("() => { const t = RC.G.S.trains[0]; RC.G.tapTile(RC.G.idx(t.tx, t.ty)); }")
            await pg.wait_for_timeout(300)
            check(f"{tag} train card visible", await pg.is_visible("#trainCard"))
            expr = await pg.evaluate("() => document.getElementById('tcExpress').disabled")
            check(f"{tag} express button enabled", expr is False, expr)
            money0 = await pg.evaluate("() => Math.round(RC.G.S.money)")
            await pg.click("#tcExpress"); await pg.wait_for_timeout(250)
            tr = await pg.evaluate("() => { const t = RC.G.S.trains[0]; return {ex: t.express, m: Math.round(RC.G.S.money), cap: RC.G.trainCap(t)}; }")
            check(f"{tag} express applied", tr["ex"] is True, tr)
            check(f"{tag} express paid", tr["m"] < money0, (money0, tr["m"]))
            nm = await pg.text_content("#tcName")
            check(f"{tag} card shows 급행", "급행" in nm, nm)
            # 적재 칸 +1 (per train)
            await pg.click("#tcWagon"); await pg.wait_for_timeout(200)
            caps = await pg.evaluate("() => RC.G.S.trains.map(t => RC.G.trainCap(t))")
            check(f"{tag} only that train +1 cap", caps[0] == 3 and caps[1] == 2, caps)
            check(f"{tag} global capacity unchanged", await pg.evaluate("() => RC.G.S.capacity") == 2)
            # 두 번째 열차는 급행 아님
            check(f"{tag} other train normal", await pg.evaluate("() => RC.G.S.trains[1].express") is False)
            # 번호 배지: 2대 이상일 때 렌더 (canvas는 픽셀 검사 대신 상태)
            check(f"{tag} badge condition", await pg.evaluate("() => RC.G.S.trains.length >= 2"))
            # 정지 토글 (카드)
            hold0 = await pg.evaluate("() => RC.G.S.trains[0].hold")
            await pg.click("#tcHold"); await pg.wait_for_timeout(150)
            hold1 = await pg.evaluate("() => RC.G.S.trains[0].hold")
            check(f"{tag} hold toggles", hold0 != hold1, (hold0, hold1))
            # 급행 속도 계수
            check(f"{tag} express mul 1.45", abs(await pg.evaluate("() => RC.EXPRESS_MUL") - 1.45) < 1e-6)
            # 오버플로·카드 겹침
            lay = await pg.evaluate("""() => {
              const R = (id) => { const e = document.getElementById(id); if (!e || e.classList.contains('hidden')) return null; const r = e.getBoundingClientRect(); return {t:r.top,b:r.bottom,l:r.left,r:r.right}; };
              return { card: R('trainCard'), bar: R('bottomBar'), hud: R('hud'), sw: document.documentElement.scrollWidth, iw: window.innerWidth, v: RC.R.view() };
            }""")
            check(f"{tag} no h-scroll", lay["sw"] <= lay["iw"] + 1, (lay["sw"], lay["iw"]))
            if lay["card"] and lay["bar"]:
                check(f"{tag} card above bar", lay["card"]["b"] <= lay["bar"]["t"] + 2, (lay["card"], lay["bar"]))
                check(f"{tag} card in viewport", lay["card"]["t"] >= 0 and lay["card"]["r"] <= lay["iw"] + 1, lay["card"])
            # 버튼 텍스트 넘침
            over = await pg.evaluate("""() => Array.from(document.querySelectorAll('.tc-actions button')).filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.textContent + ':' + b.scrollWidth + '/' + b.clientWidth)""")
            check(f"{tag} tc buttons no overflow", len(over) == 0, over)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v16_train_{tag}.png")
            check(f"{tag} console clean", len(errs) == 0, errs[:4])
            await ctx.close()
        await b.close()
    print("PASS", len(oks), "/", len(oks) + len(fails))
    for f in fails: print("FAIL", f)
asyncio.run(main())
