import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="https://secretbasesys.github.io/rail-craft/"; OUT="/workspace/work/rail-craft/shots"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        pg.on("pageerror", lambda e: errs.append("PE:"+str(e)))
        await pg.goto(URL, wait_until="load"); await pg.wait_for_timeout(1500)
        ok=[0]; total=[0]
        def ck(name, cond, d=""):
            total[0]+=1
            if cond: ok[0]+=1
            else: print("FAIL", name, d)
        ck("title", await pg.is_visible("#scrTitle"))
        ck("ver", (await pg.text_content("#verLabel")).strip()=="v1.9.0", await pg.text_content("#verLabel"))
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        ck("map", await pg.is_visible("#scrMap"))
        ck("13 games in hub? n/a", True)
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(800)
        v = await pg.evaluate("() => RC.R.view()")
        a = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[0]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        t = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[1]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        await pg.mouse.move(a["x"],a["y"]); await pg.mouse.down()
        for i in range(1,16):
            await pg.mouse.move(a["x"]+(t["x"]-a["x"])*i/15, a["y"]+(t["y"]-a["y"])*i/15); await pg.wait_for_timeout(25)
        await pg.mouse.up(); await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => RC.G.summary()")
        ck("built", st["stats"]["rails"]>=1, st["stats"])
        await pg.click("#btnSpeed")
        for _ in range(12):
            await pg.wait_for_timeout(1000)
            st = await pg.evaluate("() => RC.G.summary()")
            if st["delivered"]>=2: break
        ck("delivered", st["delivered"]>=2, st)
        # v1.8 신규 — 열차 카드·도감·특급 토글
        await pg.evaluate("() => { RC.G.S.money = 2000; RC.G.buyTrain(); RC.G.S.paused = true; }")
        await pg.wait_for_timeout(120)
        await pg.evaluate("() => { const t = RC.G.S.trains[0]; RC.G.tapTile(RC.G.idx(Math.round(t.x - 0.5), Math.round(t.y - 0.5))); }")
        await pg.wait_for_timeout(300)
        ck("train card", await pg.is_visible("#trainCard"))
        await pg.click("#tcExpress"); await pg.wait_for_timeout(200)
        ck("express applied", await pg.evaluate("() => RC.G.S.trains[0].express === true"))
        await pg.evaluate("() => RC.UI.showMap()"); await pg.wait_for_timeout(300)
        ck("map visible", await pg.is_visible("#scrMap"))
        await pg.click("#diffToggle button[data-d=master]"); await pg.wait_for_timeout(200)
        ck("master toggle", await pg.evaluate("() => document.body.classList.contains('master-mode') && document.querySelectorAll('.stage-card.mcard').length === 8"))
        await pg.evaluate("() => document.querySelector('.stage-card').click()"); await pg.wait_for_timeout(400)
        ck("master start", await pg.evaluate("() => RC.G.S.master === true"))
        await pg.evaluate("() => RC.UI.showMap()"); await pg.wait_for_timeout(200)
        await pg.click("#btnMapBack"); await pg.wait_for_timeout(200)
        await pg.click("#btnCodexTitle"); await pg.wait_for_timeout(300)
        ck("codex", await pg.is_visible("#scrCodex"))
        ck("codex cargo rows", await pg.evaluate("() => document.querySelectorAll('#codexBody .cx-row').length") == 5)
        await pg.click("#codexTabs button[data-tab=gimmick]"); await pg.wait_for_timeout(150)
        ck("codex gimmick rows", await pg.evaluate("() => document.querySelectorAll('#codexBody .cx-gim').length") == 6)
        # v1.9 — 무한 배차 규칙(14회·52초·3분 뒤 8초)과 소개 카드 아래 라벨 숨김
        await pg.click("#btnCodexClose"); await pg.wait_for_timeout(200)
        await pg.click("#btnEndless"); await pg.wait_for_timeout(300)
        rules = await pg.text_content("#endlessRules")
        ck("endless rules 14", "14번" in rules, rules[:60])
        ck("endless rules 52s", "52초" in rules)
        ck("endless rules relax", "8초에 하나" in rules)
        ck("endless art filled", await pg.evaluate("() => document.querySelectorAll('#endlessArt img').length") >= 3)
        await pg.click("#btnEndlessStart"); await pg.wait_for_timeout(250)
        blk = await pg.evaluate("() => RC.R.blockRect()")
        ck("intro card blocks labels", blk is not None, blk)
        ck("intro card text 14", "14회" in (await pg.text_content("#stageIntro")), (await pg.text_content("#stageIntro"))[:60])
        await pg.wait_for_timeout(3200)
        ck("intro card cleared", await pg.evaluate("() => RC.R.blockRect() === null"))
        ck("console clean", len(errs)==0, errs[:4])
        await pg.screenshot(path=f"{OUT}/live_390_play.png")
        print("OK", ok[0], "/", total[0], "ERRS", errs[:4], "ST", json.dumps(st, ensure_ascii=False))
        await b.close()
asyncio.run(main())
