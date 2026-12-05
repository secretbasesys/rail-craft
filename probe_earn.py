"""레일 크래프트 v1.9 — 결과창 '번 돈' 실플레이 검증
실제 봇이 배달을 하며 earned가 배달마다 오르는지, 결과창 번 돈이 실제 수익과 같은지 확인합니다.
(이전 스크린샷의 '번 돈 0'은 S.delivered를 직접 주입한 테스트 하네스의 부작용이었는지 판정)
"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT = open("/workspace/work/rail-craft/bot.js").read()
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []
def check(n, c, d=""):
    (oks if c else fails).append(n if c else n + " :: " + str(d))

async def run(pg, setup_js, steps=8000):
    """봇을 조금씩 돌리며 (delivered, earned, money, spent) 표본을 모읍니다."""
    await pg.evaluate("() => { window.__samples = []; }")
    await pg.evaluate("() => {" + setup_js + "}")
    await pg.wait_for_timeout(150)
    # 봇을 200스텝씩 쪼개 돌리며 표본 수집 (봇 내부 상태 유지 불가 → 단일 실행 + update 훅)
    await pg.evaluate("""() => {
      const G = RC.G, S = G.S;
      window.__samples = [];
      const orig = G.update;
      window.__hook = (dt) => { window.__samples.push([S.delivered, S.stats.earned, Math.round(S.money), S.stats.spent]); };
      window.__log = [];
      const m = document.createElement('div'); m.id='__probe';
    }""")
    r = await pg.evaluate("""(steps) => {
      const G = RC.G, S = G.S;
      const out = [];
      const origUpdate = G.update;
      // 봇이 내부에서 G.update를 직접 호출하므로, 봇 실행 전후 표본만 남기고
      // 대신 봇을 400스텝 조각으로 여러 번 호출합니다 (봇은 매 호출마다 새로 시작하지만
      // 실제 배달·수익은 누적됩니다 — 같은 판 위에서 이어서 돕니다).
      let n = 0;
      while (n < steps) {
        const before = { d: S.delivered, e: S.stats.earned, m: Math.round(S.money), s: S.stats.spent };
        const res = RC.bot({ steps: 400, maxBuild: n === 0 ? 2 : 0 });
        if (n > 0) { /* 봇이 connectSome(0)으로 시작해도 기존 선로를 다시 깔지 않습니다 */ }
        out.push({ before, after: { d: S.delivered, e: S.stats.earned, m: Math.round(S.money), s: S.stats.spent }, status: res.status });
        n += 400;
        if (res.status !== 'play') break;
        // 봇은 스스로 400스텝만 돌고 끝납니다. 이후 0.05초 스텝 40회로 게임을 이어 돌립니다.
        for (let i = 0; i < 40; i++) G.update(0.05);
      }
      return { segs: out, summary: G.summary() };
    }""", steps)
    return r

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("C:" + m.text) if m.type == "error" else None)
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.evaluate("() => {" + BOT + "; return 1;}")

        for stage in range(8):
            await pg.evaluate(f"() => RC.UI.startStage({stage}, false)")
            await pg.wait_for_timeout(120)
            # 표본 훅: 게임 update를 감싸 배달 수·수익을 기록
            r = await pg.evaluate("""(steps) => {
              const G = RC.G, S = G.S;
              const samples = [];
              let tick = 0;
              const wrap = () => {
                const u = G.update;
                G.update = (dt) => { u(dt); if ((++tick % 10) === 0) samples.push([S.delivered, S.stats.earned, Math.round(S.money), S.stats.spent]); };
                return () => { G.update = u; };
              };
              const restore = wrap();
              let res = RC.bot({ steps: steps });
              restore();
              return { res: RC.G.summary(), samples, start: S.startMoney };
            }""", 8000)
            sm = r["res"]; samples = r["samples"]; start = r["start"]
            bad = [s for s in samples if s[2] != start + s[1] - s[3]]
            grew = [s for s in samples if s[1] > 0]
            check(f"S{stage+1} earned>0 at end", sm["stats"]["earned"] > 0, sm["stats"])
            check(f"S{stage+1} delivered>0", sm["delivered"] > 0, sm["delivered"])
            check(f"S{stage+1} money==start+earned-spent all samples", not bad, bad[:3])
            check(f"S{stage+1} earned monotonic", all(samples[i][1] <= samples[i+1][1] for i in range(len(samples)-1)))
            # 배달 수가 늘 때 수익도 늘어남 (표본 쌍)
            pairs = [(a, b2) for a, b2 in zip(samples, samples[1:]) if b2[0] > a[0]]
            check(f"S{stage+1} earned rises on delivery", all(b2[1] > a[1] for a, b2 in pairs), len(pairs))
            # 결과창
            await pg.wait_for_timeout(1500)
            vis = await pg.is_visible("#scrResult")
            check(f"S{stage+1} result shown", vis)
            if vis:
                shown = (await pg.text_content("#rGold")).strip()
                live = str(round(sm["stats"]["earned"]))
                check(f"S{stage+1} rGold == earned", shown == live, (shown, live))
                check(f"S{stage+1} rGold > 0", int(shown) > 0, shown)
                dshow = (await pg.text_content("#rDelivered")).strip()
                check(f"S{stage+1} rDelivered == delivered", dshow == str(sm["delivered"]), (dshow, sm["delivered"]))
        check("console clean", not errs, errs[:3])
        await b.close()
    print("PASS", len(oks), "/", len(oks) + len(fails))
    for f in fails: print("FAIL", f)
asyncio.run(main())
