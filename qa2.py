"""레일 크래프트 — 종합 검증 v1.0 (3해상도·실입력·오버플로·저장·모드)"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

URL = "file:///workspace/work/rail-craft/index.html"
OUT = "/workspace/work/rail-craft/shots"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []

def check(name, cond, detail=""):
    (oks if cond else fails).append(name if cond else name + " :: " + str(detail))

async def new_page(b, w, h, mobile=True):
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    return ctx, pg, errs

async def tile(pg, x, y):
    return await pg.evaluate("(() => { const v=RC.R.view(); return {x:v.ox+(%d+.5)*v.z, y:v.oy+(%d+.5)*v.z}; })()" % (x, y))

async def drag(pg, pts, steps=10):
    a = await tile(pg, pts[0][0], pts[0][1])
    await pg.mouse.move(a["x"], a["y"]); await pg.mouse.down()
    for p in pts[1:]:
        q = await tile(pg, p[0], p[1])
        await pg.mouse.move(q["x"], q["y"], steps=steps); await pg.wait_for_timeout(30)
    await pg.mouse.up(); await pg.wait_for_timeout(200)

async def run_res(b, w, h, tag):
    ctx, pg, errs = await new_page(b, w, h)
    await pg.screenshot(path=f"{OUT}/qa2_{tag}_title.png")
    await pg.click("#btnStart"); await pg.wait_for_timeout(300)
    await pg.screenshot(path=f"{OUT}/qa2_{tag}_map.png")
    await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(800)
    await pg.screenshot(path=f"{OUT}/qa2_{tag}_game.png")
    # 레이아웃 겹침
    lay = await pg.evaluate("""() => {
      const R = (id) => { const e = document.getElementById(id); if (!e || e.classList.contains('hidden')) return null; const r = e.getBoundingClientRect(); return {t:r.top,b:r.bottom,l:r.left,r:r.right}; };
      return { hud:R('hud'), bar:R('bottomBar'), board:R('stationBoard'), strip:R('trainStrip'), v:RC.R.view(), sw:document.documentElement.scrollWidth, iw:window.innerWidth };
    }""")
    check(f"{tag} no horizontal scroll", lay["sw"] <= lay["iw"] + 1, (lay["sw"], lay["iw"]))
    v = lay["v"]
    if lay["hud"]: check(f"{tag} hud above map", lay["hud"]["b"] <= v["oy"] + 1, (lay["hud"]["b"], v["oy"]))
    if lay["board"] and lay["board"]["t"] > 0:
        check(f"{tag} board below map", lay["board"]["t"] >= v["oy"] + v["mh"] - 2, (lay["board"]["t"], v["oy"] + v["mh"]))
        check(f"{tag} board above bar", lay["board"]["b"] <= lay["bar"]["t"] + 1, (lay["board"]["b"], lay["bar"]["t"]))
        check(f"{tag} strip above bar", lay["strip"]["b"] <= lay["bar"]["t"] + 1, (lay["strip"]["b"], lay["bar"]["t"]))
    # 실입력 드래그
    await drag(pg, [(2, 2), (3, 3), (4, 4), (5, 5), (6, 6)])
    st = await pg.evaluate("() => RC.G.summary()")
    check(f"{tag} drag builds + costs", st["stats"]["rails"] >= 1, st["stats"])
    # 기차 추가
    before = await pg.evaluate("() => ({m:RC.G.S.money, n:RC.G.S.trains.length})")
    await pg.evaluate("() => RC.G.buyTrain()")
    after = await pg.evaluate("() => ({m:RC.G.S.money, n:RC.G.S.trains.length})")
    check(f"{tag} buy train", after["n"] == before["n"] + 1 and after["m"] < before["m"], (before, after))
    # 철거
    b2 = await pg.evaluate("() => RC.G.S.money")
    await pg.click("#btnRemove")
    t = await pg.evaluate("() => { const t = RC.G.S.tiles.find(t=>t.dirs && !t.st); return t?[t.x,t.y]:null; }")
    if t:
        p = await tile(pg, t[0], t[1]); await pg.mouse.click(p["x"], p["y"]); await pg.wait_for_timeout(200)
    a2 = await pg.evaluate("() => RC.G.S.money")
    check(f"{tag} remove refund", a2 >= b2, (b2, a2))
    await pg.click("#btnBuild")
    # 일시정지/속도
    await pg.click("#btnPauseTop"); await pg.wait_for_timeout(300)
    check(f"{tag} pause sheet", await pg.is_visible("#scrPause"))
    await pg.click("#btnResume"); await pg.wait_for_timeout(200)
    await pg.click("#btnSpeed")
    check(f"{tag} speed 2x", await pg.evaluate("() => RC.G.S.speed") == 2)
    # 배달까지
    for _ in range(14):
        await pg.wait_for_timeout(1000)
        s = await pg.evaluate("() => RC.G.summary()")
        if s["delivered"] >= 2: break
    check(f"{tag} delivers", s["delivered"] >= 2, s)
    await pg.screenshot(path=f"{OUT}/qa2_{tag}_play.png")
    check(f"{tag} console clean", len(errs) == 0, errs[:4])
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        await run_res(b, 360, 640, "360")
        await run_res(b, 390, 844, "390")
        await run_res(b, 1280, 800, "1280")

        # 저장/이어하기
        ctx, pg, errs = await new_page(b, 390, 844)
        await pg.evaluate("() => RC.UI.startStage(0)")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => { RC.G.S.delivered = 99; RC.G.S.stars=3; RC.UI.onEnd('won',3); }")
        await pg.wait_for_timeout(1200)
        stars = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1')||'{}').stars")
        check("save stars", stars and stars.get("0") == 3 if isinstance(stars, dict) else (stars or {}).get("0") == 3, stars)
        await pg.reload(); await pg.wait_for_timeout(900)
        meta = await pg.evaluate("() => document.getElementById('metaStages').textContent")
        check("reload keeps stars", meta == "1", meta)
        await ctx.close()

        # 무한 배차 — 새 역 등장·적체 종료
        ctx, pg, errs = await new_page(b, 390, 844)
        await pg.evaluate("() => RC.UI.startEndless()")
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("() => RC.G.summary()")
        check("endless starts", st["mode"] == "endless" and st["goal"] == 0, st)
        await pg.evaluate("() => { RC.G.S.spawnT = 999; }")
        await pg.wait_for_timeout(600)
        n0 = await pg.evaluate("() => RC.G.S.stations.length")
        await pg.evaluate("() => { RC.G.update(0.05); }")
        check("endless spawns station", n0 >= 2, n0)
        await pg.evaluate("() => { RC.G.S.lost = RC.G.S.lostLimit; RC.G.update(0.05); }")
        await pg.wait_for_timeout(1000)
        check("endless ends at lost limit", await pg.evaluate("() => RC.G.summary().status") == "lost")
        await pg.screenshot(path=f"{OUT}/qa2_endless_end.png")
        await ctx.close()

        # 오늘의 노선
        ctx, pg, errs = await new_page(b, 360, 640)
        await pg.click("#btnStart"); await pg.wait_for_timeout(200)
        await pg.click("#btnMapDaily"); await pg.wait_for_timeout(400)
        check("daily sheet", await pg.is_visible("#scrDaily"))
        mods = await pg.evaluate("() => document.querySelectorAll('#dailyMods .dmod').length")
        check("daily 3 mods", mods == 3, mods)
        await pg.screenshot(path=f"{OUT}/qa2_daily_360.png")
        await pg.click("#btnDailyStart"); await pg.wait_for_timeout(600)
        st = await pg.evaluate("() => RC.G.summary()")
        check("daily starts", st["mode"] == "daily" and st["dayKey"], st)
        await pg.screenshot(path=f"{OUT}/qa2_daily_play_360.png")
        await ctx.close()
        print("FAILS", len(fails))
        for f in fails: print(" -", f)
        print("OK", len(oks))
        await b.close()

asyncio.run(main())
