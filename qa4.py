"""레일 크래프트 v1.2 — 상태·엣지케이스·성능"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"; CH="/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []
def check(n,c,d=""): (oks if c else fails).append(n if c else n+" :: "+str(d))
BOT=open("bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        pg.on("pageerror", lambda e: errs.append("PE:"+str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(300)
        v = await pg.evaluate("() => RC.R.view()")
        a = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[0]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        t = await pg.evaluate("() => { const v=RC.R.view(), s=RC.G.S.stations[1]; return {x:v.ox+(s.x+.5)*v.z, y:v.oy+(s.y+.5)*v.z}; }")
        # 드래그 중 일시정지 → drag 취소
        await pg.mouse.move(a["x"], a["y"]); await pg.mouse.down()
        await pg.mouse.move((a["x"]+t["x"])/2, (a["y"]+t["y"])/2, steps=6)
        await pg.keyboard.press("Space")
        check("pause cancels drag", await pg.evaluate("() => RC.G.S.drag === null && RC.G.S.paused === true"))
        await pg.keyboard.press("Space")
        await pg.mouse.up()
        # 철거가 기차 밑에서 일어나도 기차가 살아남음
        await pg.evaluate("() => RC.UI.startStage(2)"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => RC.bot({steps: 260})")
        n_train = await pg.evaluate("() => RC.G.S.trains.length")
        await pg.evaluate("""() => {
          const S=RC.G.S; let n=0;
          S.tiles.forEach((t,i) => { if (t.dirs && !t.st) { RC.G.startDrag(i); RC.G.endDrag(); n++; } });
          return n;
        }""")
        await pg.wait_for_timeout(300)
        alive = await pg.evaluate("() => RC.G.S.trains.every(t => { const i=RC.G.idx(t.tx,t.ty); const tl=RC.G.S.tiles[i]; return tl.dirs || tl.st!=null; })")
        check("trains survive demolition", alive, n_train)
        # 결과 후 카드 숨김
        await pg.evaluate("() => { RC.G.S.delivered = 99; RC.G.S.time = RC.G.S.limit; RC.G.update(0.05); }")
        await pg.wait_for_timeout(1500)
        check("result shows", await pg.is_visible("#scrResult"))
        check("station card hidden at end", await pg.evaluate("() => document.getElementById('stationCard').classList.contains('hidden')"))
        # 다시 시작 초기화
        await pg.click("#btnRetry"); await pg.wait_for_timeout(400)
        st = await pg.evaluate("() => RC.G.summary()")
        check("retry resets", st["delivered"] == 0 and st["status"] == "play" and st["time"] < 5, st)
        # 무한 역 등장
        await pg.evaluate("() => RC.UI.startEndless()"); await pg.wait_for_timeout(300)
        n0 = await pg.evaluate("() => RC.G.S.stations.length")
        for _ in range(3):
            await pg.evaluate("() => { RC.G.S.spawnT = 30; RC.G.update(0.05); }")
            await pg.wait_for_timeout(100)
        n1 = await pg.evaluate("() => RC.G.S.stations.length")
        check("endless spawns", n1 > n0, (n0, n1))
        # 오늘의 노선 모디파이어
        await pg.evaluate("() => RC.UI.startDaily()"); await pg.wait_for_timeout(300)
        d = await pg.evaluate("() => ({mods:RC.G.S.mods.length, day:RC.G.S.dayKey, budget:RC.G.S.money, cap:RC.G.S.cap})")
        check("daily mods", d["mods"] == 3 and d["day"], d)
        # 성능
        fps = await pg.evaluate("""() => new Promise(res => { let n=0; const t0=performance.now();
          const f=()=>{ n++; if (performance.now()-t0 < 3000) requestAnimationFrame(f); else res(Math.round(n*1000/(performance.now()-t0))); };
          requestAnimationFrame(f); })""")
        check("fps 390 >= 45", fps >= 45, fps)
        print("FPS390", fps)
        check("no console errors", len(errs)==0, errs[:4])
        print("FAILS", len(fails)); [print(" -", f) for f in fails]
        print("OK", len(oks))
        await b.close()
asyncio.run(main())
