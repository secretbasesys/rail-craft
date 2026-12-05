"""레일 크래프트 v1.8 — 도감·업적 20·특급 난이도 검증"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"; CH="/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []
def check(n,c,d=""): (oks if c else fails).append(n if c else n+" :: "+str(d))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for w,h,tag in [(390,844,"390"),(360,640,"360"),(320,568,"320"),(1280,800,"1280"),(844,390,"wide")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=w<600 and h>w, has_touch=w<600)
            pg = await ctx.new_page(); errs=[]
            pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
            pg.on("pageerror", lambda e: errs.append("PE:"+str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(900)
            check(f"{tag} ach 20 in data", await pg.evaluate("() => RC.ACH.length") == 20)
            # 타이틀 → 도감
            await pg.click("#btnCodexTitle"); await pg.wait_for_timeout(300)
            check(f"{tag} codex opens", await pg.is_visible("#scrCodex"))
            tabs = await pg.evaluate("() => RC.CODEX.cargo.length")
            check(f"{tag} cargo 5", tabs == 5, tabs)
            rows = await pg.evaluate("() => document.querySelectorAll('#codexBody .cx-row').length")
            check(f"{tag} cargo rows", rows == 5, rows)
            for tab, exp in [("stations",6),("terrain",4),("gimmick",6)]:
                await pg.click(f"#codexTabs button[data-tab={tab}]"); await pg.wait_for_timeout(150)
                n = await pg.evaluate("() => document.querySelectorAll('#codexBody .cx-row, #codexBody .cx-gim').length")
                check(f"{tag} {tab} rows {exp}", n == exp, n)
            # 넘침
            ovf = await pg.evaluate("() => { const b=document.getElementById('codexBody'); return b.scrollWidth > b.clientWidth + 1; }")
            check(f"{tag} codex no h-overflow", not ovf)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v18_codex_{tag}.png")
            # 도감 열람 업적
            ach = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1')).ach")
            check(f"{tag} codex ach unlocked", "codex" in ach, ach)
            await pg.click("#btnCodexClose"); await pg.wait_for_timeout(200)
            check(f"{tag} codex closes to title", await pg.is_visible("#scrTitle"))
            # 맵 → 특급 토글
            await pg.click("#btnStart"); await pg.wait_for_timeout(300)
            check(f"{tag} map", await pg.is_visible("#scrMap"))
            await pg.click("#diffToggle button[data-d=master]"); await pg.wait_for_timeout(200)
            m = await pg.evaluate("""() => ({on: document.querySelector('#diffToggle button[data-d=master]').classList.contains('on'),
               cls: document.body.classList.contains('master-mode'), cards: document.querySelectorAll('.stage-card.mcard').length,
               note: document.getElementById('diffNote').textContent})""")
            check(f"{tag} master toggle", m["on"] and m["cls"] and m["cards"] == 8, m)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v18_map_master_{tag}.png")
            # 특급 시작
            await pg.evaluate("() => document.querySelector('.stage-card').click()"); await pg.wait_for_timeout(600)
            st = await pg.evaluate("() => ({master:RC.G.S.master, goal:RC.G.S.def.goal, budget:RC.G.S.startMoney, time:RC.G.S.limit, rate:RC.G.S.def.rate})")
            base = await pg.evaluate("() => ({goal:RC.STAGES[0].goal, budget:RC.STAGES[0].budget, time:RC.STAGES[0].time, rate:RC.STAGES[0].rate})")
            check(f"{tag} master def scaled", st["master"] and st["goal"] > base["goal"] and st["budget"] < base["budget"] and st["time"] < base["time"] and st["rate"] < base["rate"], (st, base))
            check(f"{tag} master lostLimit lower", await pg.evaluate("() => RC.G.S.lostLimit") == round(9 + 1.8 * await pg.evaluate("() => RC.G.S.stations.length")) and await pg.evaluate("() => RC.G.S.lostLimit") < await pg.evaluate("() => 10 + 2*RC.G.S.stations.length"))
            # 결과 → 특급 별 저장
            await pg.evaluate("() => { const S=RC.G.S; S.delivered = S.def.goal; RC.G.update(0.05); }")
            await pg.wait_for_timeout(1300)
            check(f"{tag} result visible", await pg.is_visible("#scrResult"))
            kick = await pg.text_content("#resultKicker")
            check(f"{tag} MASTER CLEAR kicker", "MASTER" in kick, kick)
            sm = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1')).starsM")
            check(f"{tag} master stars saved", sm and sm.get("0") if isinstance(sm, dict) else False, sm)
            sn = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1')).stars")
            check(f"{tag} normal stars untouched", not sn or not sn.get("0"), sn)
            # 새로고침 후 특급 별 유지 + 맵 별 합계
            await pg.reload(); await pg.wait_for_timeout(800)
            await pg.click("#btnStart"); await pg.wait_for_timeout(250)
            await pg.click("#diffToggle button[data-d=master]"); await pg.wait_for_timeout(200)
            ms = await pg.text_content("#mapStars")
            check(f"{tag} map master stars persisted", int(ms.strip()) >= 1, ms)
            await pg.click("#diffToggle button[data-d=normal]"); await pg.wait_for_timeout(150)
            ns = await pg.text_content("#mapStars")
            check(f"{tag} map normal stars separate", ns.strip() == "0", ns)
            check(f"{tag} console clean", len(errs)==0, errs[:3])
            await ctx.close()
        await b.close()
    print("PASS", len(oks), "/", len(oks)+len(fails))
    for f in fails: print("FAIL", f)
asyncio.run(main())
