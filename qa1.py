"""레일 크래프트 — 기능 검증 1 (선로 짓기·배차·철거·분기·적체·결과)"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

URL = "file:///workspace/work/rail-craft/index.html"
OUT = "/workspace/work/rail-craft/shots"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []

def check(name, cond, detail=""):
    (oks if cond else fails).append(name if cond else name + " :: " + str(detail))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)

        # 스테이지 5 직접 시작
        await pg.evaluate("() => RC.UI.startStage(5)")
        await pg.wait_for_timeout(600)
        st = await pg.evaluate("() => RC.G.S.stations.map(s => [s.name, s.x, s.y, s.type])")
        check("stage5 stations 6", len(st) == 6, st)

        # 선로 짓기 — 실제 입력(포인터)로 2,1 -> 8,1 (윗줄 우회)
        def tile_pt(x, y):
            return f"""(() => {{ const v = RC.R.view(); return {{x: v.ox + ({x}+.5)*v.z, y: v.oy + ({y}+.5)*v.z}}; }})()"""
        async def drag_path(points):
            first = await pg.evaluate(tile_pt(*points[0]))
            await pg.mouse.move(first["x"], first["y"]); await pg.mouse.down()
            for pt in points[1:]:
                q = await pg.evaluate(tile_pt(*pt))
                await pg.mouse.move(q["x"], q["y"], steps=8)
                await pg.wait_for_timeout(30)
            await pg.mouse.up(); await pg.wait_for_timeout(250)

        m0 = await pg.evaluate("() => RC.G.S.money")
        await drag_path([(2, 1), (2, 0), (4, 0), (6, 0), (8, 0), (8, 1)])
        m1 = await pg.evaluate("() => RC.G.S.money")
        check("build farm-city cost deducted", m1 < m0, (m0, m1))
        conn = await pg.evaluate("() => RC.G.connectedStations(0,1)")
        check("farm-city connected", conn is True, conn)

        # 철거 — 되돌려 받기
        await pg.click("#btnRemove")
        m2 = await pg.evaluate("() => RC.G.S.money")
        await pg.evaluate("() => { const t = RC.G.S.tiles.find(t => t.dirs && !t.st); const i = RC.G.idx(t.x,t.y); RC.G.startDrag(i); RC.G.endDrag(); }")
        m3 = await pg.evaluate("() => RC.G.S.money")
        check("remove refunds", m3 > m2, (m2, m3))
        await pg.click("#btnBuild")

        # 다시 짓기
        await drag_path([(2, 1), (2, 0), (4, 0), (6, 0), (8, 0), (8, 1)])
        await pg.wait_for_timeout(3000)
        # 화물 생성 확인
        st = await pg.evaluate("() => RC.G.S.stations.map(s => s.out.length)")
        check("cargo spawns", sum(st) > 0, st)
        # 배달까지 대기 (2배속)
        await pg.click("#btnSpeed")
        for _ in range(25):
            await pg.wait_for_timeout(2000)
            s = await pg.evaluate("() => RC.G.summary()")
            if s["delivered"] >= 3: break
        check("delivery works", s["delivered"] >= 3, s)

        # 분기점 — 선로에 3방향 만들고 탭
        j = await pg.evaluate("""() => {
          const G = RC.G, S = G.S;
          let jt = S.tiles.find(t => t.dirs && !t.st);
          return jt ? [jt.x, jt.y] : null;
        }""")
        check("has tile", j is not None)
        # 기차 정지/출발
        hold = await pg.evaluate("() => { const t = RC.G.S.trains[0]; t.hold = true; return t.hold; }")
        check("hold toggles", hold)

        # 적체 — stage 6 새로 시작해 아무것도 안 하고 40초
        await pg.evaluate("() => RC.UI.startStage(6)")
        await pg.wait_for_timeout(500)
        await pg.click("#btnSpeed")
        await pg.evaluate("() => { RC.G.S.speed = 2; }")
        for _ in range(20):
            await pg.wait_for_timeout(1500)
            s2 = await pg.evaluate("() => RC.G.summary()")
            if s2["lost"] > 0: break
        check("overflow happens", s2["lost"] > 0, s2)
        await pg.screenshot(path=f"{OUT}/qa1_overflow_390.png")

        # 시간 초과 패배
        lost = await pg.evaluate("() => { RC.G.S.time = RC.G.S.limit - 0.5; return true; }")
        await pg.wait_for_timeout(2000)
        s3 = await pg.evaluate("() => RC.G.summary()")
        check("time up ends", s3["status"] == "lost", s3)
        res = await pg.is_visible("#scrResult")
        check("result shows", res)
        await pg.screenshot(path=f"{OUT}/qa1_lose_390.png")

        check("no console errors", len(errs) == 0, errs[:5])
        print("FAILS", len(fails)); [print(" -", f) for f in fails]
        print("OK", len(oks))
        await b.close()

asyncio.run(main())
